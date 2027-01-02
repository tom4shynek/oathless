"""Lairs and small places of the Gloamfields: where the animals of the fog sleep, the old barrows (howe_*) and what people left behind (lorn_*).
  tools/blender/blend.sh tools/blender/gloam_lairs.py [only=hound_,howe_mound]
-> assets/source_models/gloam (see gloam.py, docs/gloam/GLOAM_PLAN.md). The parts at the top are shared with gloam_threshing.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gloam as P  # noqa: E402
from gloam import *  # noqa: E402,F403
from gloam import C, FF, G, GREEN, I, L, PUMPKIN, R, W, WIND, X, Y, _bm_cyl  # noqa: E402,F401
import gloam_fields as GF  # noqa: E402
import gloam_wood as GW  # noqa: E402
import numpy as np  # noqa: E402

V = Vector
ID = Matrix.Identity(3)
into = FF.into
OLD, BLACK, STONE, HEMP, RUST, MUD = "#a39a8e", "#70675e", "#b6b2a6", "#94876c", "#75584a", "#a8947e"
CLOTH, LINEN, PALEBONE = "#a49c90", "#bcb29c", "#d2caB4".lower()
MOSS, TURF = "#5c7444", "#41552c"

# ================================================================ parts


def tube(m, pts, *a, _tube=W.tube, **k):  # noqa: F811
    return _tube(m, [V(p) for p in pts], *a, **k)


def limb(m, rng, pts, *a, _limb=P.limb, **k):  # noqa: F811
    return _limb(m, rng, [V(p) for p in pts], *a, **k)


def nz(co, f=1.0, s=0.0):
    return noise.noise(V(co) * f + V((s, s * 0.7, s * 0.3)))


_means = {}


def mean(mat):
    if mat not in _means:
        tex = R.OWN[mat][0] if mat in R.OWN else W.MATERIALS[mat][0]
        P._load(tex)
        im = bpy.data.images.get(tex + ".png")
        if im is None:
            _means[mat] = (0.35,) * 3
        else:
            a = np.empty(len(im.pixels), np.float32)
            im.pixels.foreach_get(a)
            _means[mat] = tuple(max(0.004, float(x)) for x in (a.reshape(-1, 4)[::37, :3] ** 2.2).mean(axis=0))
    return _means[mat]


def fit(m, most=6):
    """At most six materials: near kin are joined, the brightness is kept."""
    for a, b in (("wood_end", "bark_dead"), ("metal_iron", "metal_rust"), ("metal_brass", "metal_rust"), ("bark_thorn", "bark_dead"), ("bark_oak", "bark_dead"), ("gloss_horn", "bone"), ("homespun", "detail"), ("sack", "canvas"), ("straw", "stalks"), ("hide", "detail"),
                 ("metal_rust", "detail"), ("metal_brass", "detail"), ("bone", "detail"), ("gloss_horn", "detail"), ("bark_dead", "planks"), ("stone_block", "granite"), ("rind", "detail"), ("grass_tall", "grass_short"), ("wicker", "straw"), ("soil", "detail"), ("glow_wisp", "detail"), ("canvas", "detail"), ("straw", "detail"), ("stalks", "detail"), ("planks", "detail")):
        have = {f[3] for f in m.faces}
        if len(have) <= most:
            break
        if a in have and b in have:
            k = [min(2.2, max(0.12, x / y)) for x, y in zip(mean(a), mean(b))]
            m.faces = [(f[0], f[1], tuple(tuple(min(1.0, x * q) for x, q in zip(c, k)) for c in f[2]), b, f[4]) if f[3] == a else f for f in m.faces]
    return m


def fitted(sets):
    def one(fn):
        old = GW.old_cuts(fn)
        return lambda rng, v: fit(old(rng, v))
    return [(n, one(fn), k, *more) for n, fn, k, *more in sets]


def wood(rng, tint=OLD, moss=0.4, k=1.0):
    """Weathered timber: blotched, black at the foot, moss on top."""
    c, s, g = mulc(C(tint), k * rng.uniform(0.8, 1.05)), rng.uniform(0, 90), C(MOSS)

    def f(co, n):
        a = (0.62 + 0.38 * min(1, max(0, co.z / 0.7))) * (0.9 + 0.3 * nz(co, 2.1, s))
        return mixc(mulc(c, a), g, moss * smooth01((n.z - 0.35) * 1.6 + nz(co, 1.7, s) * 1.5 - 0.15))
    return f


def quad(m, pts, n, col, mat="detail", uv=0.6):
    n, pts = V(n).normalized(), [V(p) for p in pts]
    if (pts[1] - pts[0]).cross(pts[2] - pts[0]).dot(n) < 0:
        pts = pts[::-1]
    a = max(range(3), key=lambda i: abs(n[i]))
    u, w = [(1, 2), (0, 2), (0, 1)][a]
    m.face([m.v(p) for p in pts], [(p[u] * uv, p[w] * uv) for p in pts], [col(p, n) if callable(col) else (C(col) if isinstance(col, str) else col) for p in pts], mat, [n] * len(pts))


def board(m, rng, a, b, w=0.2, t=0.035, up=UP, tint=OLD, col=None, jag=0.0, segs=1, bow=0.0, thin=1.0, mat="planks", moss=0.4):
    """A plank or squared beam from a to b, t thick along up. jag = how far the end b is splintered."""
    a, b = V(a), V(b)
    d = (b - a)
    ln = d.length
    d.normalize()
    s = V(up).cross(d)
    s = (s if s.length > 1e-3 else d.orthogonal()).normalized()
    u = d.cross(s).normalized()
    col = col or wood(rng, tint, moss)
    segs = max(segs, 2 if jag else 1)
    rows, o = [], rng.random()
    cut = [rng.uniform(-1, 0.4) * jag for _ in range(4)]
    for i in range(segs + 1):
        f = i / segs
        k = 1 + (thin - 1) * f
        c = a + d * ln * f + u * bow * math.sin(math.pi * f)
        rows.append([c + s * x * w * k / 2 + u * z * t / 2 + (d * cut[j] if i == segs else V()) for j, (x, z) in enumerate(((-1, 1), (1, 1), (1, -1), (-1, -1)))])
    ns = [u, s, -u, -s]
    for r0, r1, f0, f1 in zip(rows, rows[1:], range(segs), range(1, segs + 1)):
        for j in range(4):
            q = [r0[j], r0[(j + 1) % 4], r1[(j + 1) % 4], r1[j]]
            wd = (w if j % 2 == 0 else t) * 0.45
            uv = [(o, f0 / segs * ln / 1.6), (o + wd, f0 / segs * ln / 1.6), (o + wd, f1 / segs * ln / 1.6), (o, f1 / segs * ln / 1.6)]
            if (q[1] - q[0]).cross(q[3] - q[0]).dot(ns[j]) < 0:
                q, uv = q[::-1], uv[::-1]
            m.face([m.v(p) for p in q], uv, [col(p, ns[j]) for p in q], mat, [ns[j]] * 4)
    for r, n in ((rows[0], -d), (rows[-1], d)):
        q = r if (r[1] - r[0]).cross(r[2] - r[0]).dot(n) > 0 else r[::-1]
        m.face([m.v(p) for p in q], [(o, 0), (o + 0.06, 0), (o + 0.06, 0.04), (o, 0.04)], [mulc(col(p, V((0, 0, 0))), 0.75) for p in q], mat, [n] * 4)


def pole(m, rng, a, b, r=0.06, tint=OLD, sides=7, segs=3, sag=0.04, caps=("flat", "flat"), moss=0.4, thin=1.0):
    c, s, g = C(tint, rng.uniform(0.8, 1.0)), rng.uniform(0, 90), C(MOSS)
    a, b = V(a), V(b)
    w = rand_unit(rng) * sag
    pts = [a.lerp(b, i / segs) + w * math.sin(math.pi * i / segs) for i in range(segs + 1)]
    tube(m, pts, [r * (1 + (thin - 1) * i / segs) for i in range(segs + 1)], "bark_dead", sides=sides, cap0=caps[0], cap1=caps[1], rng=rng,
         colfn=lambda f, th, co: mixc(mulc(c, (0.6 + 0.4 * min(1, max(0, co.z / 0.7))) * (0.95 + 0.25 * nz(co, 2.3, s))), g, moss * smooth01(0.7 - co.z * 1.4 + nz(co, 1.6, s) * 1.6)))
    return pts


def line(m, pts, r=0.014, col=HEMP, sides=4, mat="detail"):
    c = C(col) if isinstance(col, str) else col
    tube(m, [V(p) for p in pts], [r] * len(pts), mat, sides=sides, colfn=lambda f, th, co: mulc(c, 0.82 + 0.22 * math.sin(f * 70 + th * 2)))


def sagline(m, a, b, sag=0.1, r=0.014, col=HEMP, n=6):
    a, b = V(a), V(b)
    pts = [a.lerp(b, k / n) - UP * sag * math.sin(math.pi * k / n) for k in range(n + 1)]
    line(m, pts, r, col)
    return pts


def lash(m, at, axis, r, turns=2, thick=0.014, col=HEMP):
    axis = V(axis).normalized()
    s = axis.orthogonal().normalized()
    line(m, [V(at) + axis * (k / 7 - turns / 2) * thick * 2 + (Matrix.Rotation(k * math.tau / 7, 3, axis) @ s) * (r + thick * 0.4) for k in range(turns * 7 + 1)], thick, col, 3)


def chain(m, rng, pts, size=0.06, col=RUST):
    pts = [V(p) for p in pts]
    n = max(2, int(sum((b - a).length for a, b in zip(pts, pts[1:])) / (size * 1.55)))
    for k in range(n):
        p, d = point_on(pts, (k + 0.5) / n)
        s = d.orthogonal().normalized()
        s = Matrix.Rotation(k * math.pi / 2 + 0.4, 3, d) @ s
        c = C(col, rng.uniform(0.75, 1.1))
        tube(m, [p + d * math.cos(a) * size + s * math.sin(a) * size * 0.6 for a in [i * math.tau / 7 for i in range(8)]], [size * 0.18] * 8, "metal_rust", sides=3, colfn=lambda f, th, co: c)


def dome(m, rng, at, size, col, mat="soil", wob=0.14, sub=3, power=1.0, freq=2.0, uv=1.2, r=ID):
    """Half an ellipsoid with a lumpy skin (heaps of earth, chaff, wool)."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    sd = V((rng.uniform(0, 50), rng.uniform(0, 50), 0))
    for v in bm.verts:
        k = 1 + wob * noise.noise(v.co * freq + sd) * 1.6 + wob * 0.6 * noise.noise(v.co * freq * 3.2 + sd)
        z = max(v.co.z, -0.15)
        v.co = V(at) + r @ V((v.co.x * size[0] * k, v.co.y * size[1] * k, abs(z) ** power * (1 if z > 0 else -1) * size[2] * k))
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -0.9 and f.calc_center_median().z < at[2] - 0.05], context="FACES")
    bm.normal_update()
    m.add_bm(bm, mat, box_uv(uv), col if callable(col) else (lambda co, n, c=C(col) if isinstance(col, str) else col: mulc(c, 0.75 + 0.3 * n.z + 0.35 * nz(co, 4, sd.x))))
    bm.free()


def earthy(rng, col=MUD, k=1.0):
    c, s = C(col, k), rng.uniform(0, 60)
    return lambda co, n: mulc(c, 0.72 + 0.28 * n.z + 0.5 * nz(co, 2.6, s) + 0.25 * nz(co, 8, s))


def land(m, rng, h, R_, rings=9, sect=30, bare=None, tufts=0, tall=(0.25, 0.5), oval=(1, 1), at=(0, 0), grass=TURF, wob=0.07, mat="detail"):
    """Ground that rises: height h(x, y) over a round of radius R_, its rim sunk under the grass. bare(x, y) 0..1 = open earth."""
    s = rng.uniform(0, 90)
    so, gr = C("#544538"), C(grass)
    ids, ps = [], []
    for i in range(rings + 1):
        q = (i / rings) ** 0.9
        row, pr = [], []
        for j in range(sect if i else 1):
            a = j * math.tau / sect
            k = q * R_ * (1 + wob * 1.6 * nz((math.cos(a) * 1.4, math.sin(a) * 1.4, 0), 1, s))
            x, y = math.cos(a) * k * oval[0], math.sin(a) * k * oval[1]
            z = h(x, y) + 0.07 * nz((x, y, 0), 1.7, s) * (1 if 0 < i < rings else 0)
            p = V((at[0] + x, at[1] + y, z if i < rings else -0.12))
            row.append(m.v(p)), pr.append((p, x, y))
        ids.append(row), ps.append(pr)

    def col(i, j):
        p, x, y = ps[i][j % len(ps[i])]
        e = 0.12
        st = math.hypot(h(x + e, y) - h(x - e, y), h(x, y + e) - h(x, y - e)) / (2 * e)
        b = max(bare(x, y) if bare else 0, smooth01((st - 1.5) * 1.2)) + 0.5 * nz(p, 2.2, s)
        return mulc(mixc(gr, so, smooth01(b)), 0.85 + 0.5 * nz(p, 3.1, s) + 0.2 * nz(p, 9, s))
    uv = lambda p: (p.x / 1.5, (p.y + p.z) / 1.5)  # noqa: E731
    for i in range(rings):
        for j in range(sect):
            k = ((0, 0), (1, j), (1, j + 1)) if i == 0 else ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            m.face([ids[a][b % len(ids[a])] for a, b in k], [uv(ps[a][b % len(ps[a])][0]) for a, b in k], [col(a, b) for a, b in k], mat)
    for _ in range(tufts):
        a, q = rng.uniform(0, math.tau), math.sqrt(rng.random()) * 0.96
        x, y = math.cos(a) * R_ * q * oval[0], math.sin(a) * R_ * q * oval[1]
        if bare and bare(x, y) > 0.35:
            continue
        tuft(m, rng, (at[0] + x, at[1] + y, max(0, h(x, y)) - 0.02), rng.uniform(*tall), 2, tone=rng.choice(["grass", "deep", "green"]))


def patch(m, rng, at, rx, ry, col=MUD, z=0.03, wob=0.25, n=22, mat="soil"):
    """Trodden ground: flat, a hand's breadth raised, its edge sunk under the grass."""
    at, s = V(at), rng.uniform(0, 60)
    c = C(col) if isinstance(col, str) else col
    ks = [1 + wob * 1.5 * nz((math.cos(k * math.tau / n) * 1.3, math.sin(k * math.tau / n) * 1.3, 0), 1, s) for k in range(n)]
    rows = [[at + V((math.cos(k * math.tau / n) * rx * q * ks[k], math.sin(k * math.tau / n) * ry * q * ks[k], h)) for k in range(n)] for q, h in ((1.0, -0.12), (0.86, z), (0.45, z + 0.004))]
    cc = lambda p: mulc(c, 0.85 + 0.6 * nz(p, 1.7, s) + 0.25 * nz(p, 6, s))  # noqa: E731
    mid = at + UP * (z + 0.004)
    ids, c0 = [[m.v(p) for p in r] for r in rows], m.v(mid)
    uv = lambda p: (p.x / 1.3, p.y / 1.3)  # noqa: E731
    for k in range(n):
        j = (k + 1) % n
        for a in (0, 1):
            q = [(a, k), (a, j), (a + 1, j), (a + 1, k)]
            m.face([ids[x][y] for x, y in q], [uv(rows[x][y]) for x, y in q], [cc(rows[x][y]) for x, y in q], mat, [UP] * 4)
        m.face([ids[2][k], ids[2][j], c0], [uv(rows[2][k]), uv(rows[2][j]), uv(mid)], [cc(rows[2][k]), cc(rows[2][j]), cc(mid)], mat, [UP] * 3)


def pool(m, rng, at, rx, ry, z=0.05, bank="#6c5c4c", deep="#1c211d", edge="#363a30", wob=0.22, lip=0.12, n=24):
    """Standing water in a lip of trampled mud; z = its surface."""
    at, s = V(at), rng.uniform(0, 60)
    ks = [1 + wob * 1.5 * nz((math.cos(k * math.tau / n) * 1.3, math.sin(k * math.tau / n) * 1.3, 0), 1, s) for k in range(n)]
    ring_ = lambda q, h, j=0.0: [at + V((math.cos(k * math.tau / n) * rx * q * ks[k], math.sin(k * math.tau / n) * ry * q * ks[k], h + j * nz((k * 0.9, h, q), 1, s))) for k in range(n)]  # noqa: E731
    uv = lambda p: (p.x / 1.3, p.y / 1.3)  # noqa: E731
    b_ = C(bank)

    def band(a, b, ca, cb, mat, slope):
        for k in range(n):
            j = (k + 1) % n
            q = [a[k], a[j], b[j], b[k]]
            m.face([m.v(p) for p in q], [uv(p) for p in q], [ca(q[0]), ca(q[1]), cb(q[2]), cb(q[3])], mat, [(UP + V((p.x - at.x, p.y - at.y, 0)).normalized() * slope).normalized() for p in q])
    mud = lambda k: (lambda p: mulc(b_, k * (1 + 0.6 * nz(p, 2.2, s))))  # noqa: E731
    r0, r1, r2 = ring_(1.5, -0.14), ring_(1.14, z + lip * 0.6, lip), ring_(0.95, z - 0.04)
    band(r0, r1, mud(0.9), mud(1.1), "soil", 0.5)
    band(r1, r2, mud(1.05), mud(0.5), "soil", -0.5)
    w0, w1, w2 = ring_(1.02, z), ring_(0.7, z), ring_(0.02, z)
    e, d = C(edge), C(deep)
    band(w0, w1, lambda p: e, lambda p: mixc(e, d, 0.7), "gloss_water", 0)
    band(w1, w2, lambda p: mixc(e, d, 0.7), lambda p: d, "gloss_water", 0)


def mark(m, pts, z, col="#2a221c"):
    c = C(col) if isinstance(col, str) else col
    m.face([m.v(V((p[0], p[1], z))) for p in pts], [(p[0], p[1]) for p in pts], [c] * len(pts), "soil", [UP] * len(pts))


def oval_(x, y, a, b, n=6, t=0.0):
    return [(x + math.cos(k * math.tau / n) * a * math.cos(t) - math.sin(k * math.tau / n) * b * math.sin(t), y + math.cos(k * math.tau / n) * a * math.sin(t) + math.sin(k * math.tau / n) * b * math.cos(t)) for k in range(n)]


def prints(m, rng, spots, kind="paw", s=1.0, z=0.042):
    """Tracks pressed into mud: (x, y, heading), heading 0 = -Y. paw, hoof (split) or foot (a bare man's)."""
    for x, y, a in spots:
        tr = lambda pts: [(x + (p * math.cos(a) - q * math.sin(a)) * s, y + (p * math.sin(a) + q * math.cos(a)) * s) for p, q in pts]  # noqa: E731,B023
        if kind == "paw":
            mark(m, tr(oval_(0, 0.03, 0.07, 0.055)), z)
            for tx, ty in ((-0.075, -0.045), (-0.03, -0.095), (0.03, -0.095), (0.075, -0.045)):
                mark(m, tr(oval_(tx, ty, 0.024, 0.032, 5)), z)
        elif kind == "hoof":
            for sx in (-1, 1):
                mark(m, tr(oval_(sx * 0.055, 0, 0.045, 0.095, 6, sx * 0.12)), z)


def trail(rng, a, b, step=0.42, width=0.13):
    a, b = V((*a, 0)), V((*b, 0))
    d = (b - a).normalized()
    s = V((-d.y, d.x, 0))
    h = math.atan2(d.x, -d.y)
    return [(*(a + d * step * i + s * width * (-1) ** i)[:2], h + rng.uniform(-0.12, 0.12)) for i in range(int((b - a).length / step) + 1)]


def boned(rng, k=1.0, stain=0.5):
    """Old bone: grey-white above, green and dark where it goes into the ground."""
    c, s = C(PALEBONE, k), rng.uniform(0, 90)
    return lambda f, th, co: mixc(mulc(c, 0.85 + 0.25 * nz(co, 2.2, s)), C("#6c6a50"), stain * (0.7 * smooth01(1 - co.z / 0.35) + 0.4 * smooth01(nz(co, 1.5, s) * 2)))


def bone(m, rng, a, b, r=0.022, col=None, sides=5):
    """A long bone with knobbed ends, about 60 triangles."""
    a, b = V(a), V(b)
    col = col or boned(rng)
    d = (b - a).normalized()
    s = d.cross(UP)
    s = (s if s.length > 0.05 else d.orthogonal()).normalized()
    tube(m, [a, a.lerp(b, 0.1), a.lerp(b, 0.28), a.lerp(b, 0.72), a.lerp(b, 0.9), b], [r * 0.8, r * 1.7, r, r * 0.92, r * 1.6, r * 0.7], "bone", sides=sides, colfn=col, cap0="flat", cap1="flat", cap_mat="bone",
         rfn=lambda i, th: 1 + (0.25 * math.cos(2 * th) if i in (1, 4) else 0))


def bones(m, rng, n, cx, cy, sx, sy, r=(0.014, 0.026), ln=(0.22, 0.5), z=0.05):
    for _ in range(n):
        p, a = V((cx + rng.uniform(-sx, sx), cy + rng.uniform(-sy, sy), z)), rng.uniform(0, 6.28)
        bone(m, rng, p, p + flat(a, rng.uniform(-0.03, 0.12)) * rng.uniform(*ln), rng.uniform(*r))


def carcass(m, rng, at, yaw, s=1.0, n=7, wide=0.3, tall=0.5, broken=0.25, legs=True, lie=0.0):
    """A picked skeleton lying on its belly along its own Y (head at -Y), spine sagging."""
    tr = lambda p: V(at) + (rot(z=yaw) @ (rot(y=lie) @ V(p))) * s  # noqa: E731
    col = boned(rng)
    k = 9
    sp = [(0.05 * math.sin(i * 0.9), -0.9 + 1.9 * i / k, tall * (0.75 + 0.3 * math.sin(math.pi * i / k))) for i in range(k + 1)]
    tube(m, [tr(p) for p in sp], [0.045 * s * (1 + 0.35 * (i % 2)) * (0.6 if i in (0, k) else 1) for i in range(k + 1)], "bone", sides=6, colfn=col, cap0="flat", cap1="flat", cap_mat="bone")
    for i in range(n):
        y = -0.55 + i * 0.95 / n
        w = wide * (0.75 + 0.45 * math.sin(math.pi * (i + 0.5) / n))
        z0 = tall * (0.75 + 0.3 * math.sin(math.pi * (y + 0.9) / 1.9))
        for sx in (-1, 1):
            e = 1.0 if rng.random() > broken else rng.uniform(0.35, 0.6)
            tube(m, [tr((sx * w * math.sin(math.pi * 0.8 * t * e), y + 0.12 * t, z0 * (1 - (1 - math.cos(math.pi * 0.5 * t * e))) - 0.02 * t)) for t in (0, 0.25, 0.5, 0.75, 1)], [0.02 * s, 0.022 * s, 0.02 * s, 0.015 * s, 0.007 * s], "bone", sides=4, colfn=col)
    if legs:
        for sx in (-1, 1):
            for y, o in ((-0.75, -0.1), (0.95, 0.15)):
                a, b = tr((sx * 0.1, y, tall * 0.55)), tr((sx * 0.45, y + o, 0.05))
                bone(m, rng, a, b, 0.024 * s, col)
                bone(m, rng, b, tr((sx * (0.45 + rng.uniform(-0.1, 0.35)), y + o - 0.4, 0.03)), 0.017 * s, col)
    return tr(sp[0])


def headbone(m, rng, at, r=ID, s=1.0, kind="bull", stain=0.35, horns=(1.0, 1.0), curl=None, jaw=False):
    """A beast's skull, its nose towards -Y of r, resting on its teeth at z = 0. kind = bull, horse, sheep, hound."""
    prof, eye, nose = {
        "bull": (((0.2, 0.13, 0.05, 0.05), (0.17, 0.13, 0.16, 0.1), (0.08, 0.14, 0.2, 0.125), (-0.02, 0.13, 0.19, 0.125), (-0.12, 0.11, 0.145, 0.105), (-0.26, 0.08, 0.1, 0.078), (-0.42, 0.055, 0.08, 0.055), (-0.52, 0.05, 0.095, 0.045), (-0.56, 0.045, 0.05, 0.025)), (0.175, -0.04, 0.16, 0.05), (-0.5, 0.045)),
        "horse": (((0.22, 0.16, 0.04, 0.04), (0.18, 0.17, 0.095, 0.09), (0.08, 0.165, 0.125, 0.12), (-0.03, 0.15, 0.13, 0.13), (-0.16, 0.125, 0.095, 0.115), (-0.32, 0.09, 0.062, 0.085), (-0.5, 0.06, 0.055, 0.06), (-0.62, 0.05, 0.062, 0.05), (-0.68, 0.045, 0.035, 0.03)), (0.115, -0.03, 0.2, 0.042), (-0.56, 0.035)),
        "sheep": (((0.13, 0.09, 0.03, 0.03), (0.1, 0.1, 0.075, 0.07), (0.03, 0.105, 0.095, 0.085), (-0.04, 0.09, 0.085, 0.08), (-0.12, 0.065, 0.055, 0.06), (-0.22, 0.045, 0.04, 0.042), (-0.28, 0.035, 0.022, 0.022)), (0.088, -0.02, 0.115, 0.03), (-0.23, 0.022)),
        "hound": (((0.15, 0.09, 0.03, 0.035), (0.12, 0.1, 0.075, 0.075), (0.04, 0.1, 0.1, 0.088), (-0.04, 0.085, 0.1, 0.078), (-0.1, 0.065, 0.065, 0.06), (-0.18, 0.05, 0.045, 0.045), (-0.27, 0.042, 0.04, 0.036), (-0.3, 0.038, 0.02, 0.02)), (0.085, -0.06, 0.115, 0.03), (-0.27, 0.02))}[kind]
    tr = lambda p: V(at) + r @ (V(p) * s)  # noqa: E731
    sd, n, rings = rng.uniform(0, 50), 12, []
    base = C(PALEBONE)
    for y, z, w, h in prof:
        row = []
        for k in range(n):
            a = k * math.tau / n + math.tau / n / 2
            p = V((math.cos(a) * w, y, z + math.sin(a) * h * (1 if math.sin(a) > 0 else 0.8)))
            e = math.exp(-(((abs(p.x) - eye[0]) / (eye[3] * 1.2)) ** 2 + ((y - eye[1]) / eye[3]) ** 2 + ((p.z - eye[2]) / eye[3]) ** 2))
            q = math.exp(-((p.x / (nose[1] * 1.1)) ** 2 + ((y - nose[0]) / (nose[1] * 1.6)) ** 2)) * (p.z > z)
            p.x *= 1 - 0.32 * e
            p.z -= 0.35 * h * q
            c = mixc(mulc(base, 0.62 + 0.35 * smooth01((p.z - z) / h * 0.5 + 0.5) + 0.2 * nz(p, 9, sd)), C("#5e6246"), stain * smooth01(nz(p, 6, sd) * 2 + 0.2))
            c = mixc(c, C("#17120e"), min(1, 1.35 * e + 1.1 * q))
            row.append((m.v(tr(p)), (r @ V((math.cos(a) * h, 0, math.sin(a) * w))).normalized(), (k / n * 0.6, y * 0.7), c))
        rings.append(row)
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            j = (k + 1) % n
            q = (a[k], a[j], b[j], b[k])
            m.face([x[0] for x in q], [x[2] for x in q], [x[3] for x in q], "bone", [x[1] for x in q])
    # the eye holes and the nostrils, cut clean so that they read from afar
    for sx in (-1, 1):
        c = V((sx * eye[0] * 0.93, eye[1], eye[2]))
        o = V((sx * 1.0, -0.25, 0.35)).normalized()
        u = o.cross(UP).normalized()
        w = u.cross(o)
        pts = [c + o * eye[3] * 0.3 + (u * math.cos(t) + w * math.sin(t)) * eye[3] * 0.75 for t in [i * math.tau / 7 for i in range(7)]]
        quad(m, [tr(p) for p in pts], r @ o, "#14100c")
        cheek = [(sx * eye[0] * 0.9, eye[1] + eye[3] * 2, eye[2] - eye[3]), (sx * eye[0] * 1.12, eye[1], eye[2] - eye[3] * 1.15), (sx * eye[0] * 0.75, eye[1] - eye[3] * 2, eye[2] - eye[3] * 1.4)]
        tube(m, [tr(p) for p in cheek], [0.02 * s] * 3, "bone", sides=4, colfn=plain(mulc(base, 0.8)))
        for t in range(4):  # teeth
            y = prof[-3][0] + 0.02 + t * 0.045
            tube(m, [tr((sx * prof[-3][2] * 0.6, y, prof[-3][1] - 0.02)), tr((sx * prof[-3][2] * 0.6, y, 0.0))], [0.014 * s, 0.009 * s], "bone", sides=3, colfn=plain(mulc(base, 0.7)))
        if kind == "hound":
            tube(m, [tr((sx * 0.03, -0.27, 0.03)), tr((sx * 0.034, -0.285, 0.0)), tr((sx * 0.03, -0.27, -0.035))], [0.012 * s, 0.009 * s, 0.001], "bone", sides=4, colfn=plain("#dcd4bc"))
    if kind == "bull":
        for sx, ln in ((-1, horns[0]), (1, horns[1])):
            pts = [V(p) for p in ((sx * 0.14, 0.12, 0.2), (sx * 0.3, 0.13, 0.22), (sx * 0.46, 0.08, 0.24), (sx * 0.56, -0.02, 0.32), (sx * 0.57, -0.1, 0.45), (sx * 0.52, -0.12, 0.56))]
            j = max(3, round(6 * ln))
            c0, c1 = C("#8c8270"), C("#3c3632")
            tube(m, [tr(p) for p in pts[:j]], [s * x for x in (0.058, 0.052, 0.043, 0.032, 0.019, 0.003)[:j]], "gloss_horn", sides=7, colfn=lambda f, th, co: mulc(mixc(c0, c1, smooth01(f * 1.6 - 0.1)), 0.85 + 0.25 * nz(co, 14, sd)), cap1="flat" if ln < 1 else None, cap_mat="bone")
    if kind == "sheep" and curl:
        for sx in (-1, 1):
            pts = [V((sx * (0.07 + 0.1 * t), 0.06 + 0.13 * math.sin(t * 4.6) * (1 - 0.25 * t), 0.16 - 0.13 * (1 - math.cos(t * 4.6)) * (1 - 0.3 * t))) for t in [i / 9 for i in range(10)]]
            tube(m, [tr(p) for p in pts], [curl * s * 0.042 * (1 - 0.88 * i / 9) for i in range(10)], "gloss_horn", sides=6, colfn=lambda f, th, co: mulc(C("#847a68"), 0.75 + 0.35 * (math.sin(f * 60) > 0)))
    if jaw:
        for sx in (-1, 1):
            tube(m, [tr((sx * prof[2][2] * 0.8, 0.12, 0.05)), tr((sx * prof[2][2] * 0.75, 0.0, -0.03)), tr((sx * 0.02, prof[-2][0], -0.02))], [0.02 * s, 0.024 * s, 0.014 * s], "bone", sides=4, colfn=boned(rng))


def stone(m, rng, c, half, yaw=0.0, r=None, tint=STONE, moss=0.45, mat="granite", jit=0.1, k=1.0):
    """A field stone for walls: eighteen triangles, no underside."""
    r = r or rot(rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), yaw)
    s, g = rng.uniform(0, 90), C(MOSS)
    base = mulc(C(tint), k * rng.uniform(0.72, 1.04))
    a, b, h = half
    rows = []
    for z, q in ((-1.0, 0.92), (0.35, 1.0), (1.0, 0.7)):
        rows.append([V(c) + r @ V(((x * q + rng.uniform(-jit, jit)) * a, (y * q + rng.uniform(-jit, jit)) * b, (z + (rng.uniform(-jit, jit) if z > -1 else 0)) * h)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])

    def put(q):
        n = (q[1] - q[0]).cross(q[2] - q[0]).normalized()
        ax = max(range(3), key=lambda i: abs(n[i]))
        u, w = [(1, 2), (0, 2), (0, 1)][ax]
        cc = [mixc(mulc(base, (0.7 + 0.3 * smooth01(p.z * 1.4 + 0.2)) * (0.8 + 0.2 * max(0, n.z)) * (0.92 + 0.3 * nz(p, 2, s))), g, moss * smooth01((n.z - 0.4) * 2 + nz(p, 1.5, s) * 1.4)) for p in q]
        m.face([m.v(p) for p in q], [(p[u] / 1.9 + s, p[w] / 1.9) for p in q], cc, mat, [n] * 4)
    for lo, hi in zip(rows, rows[1:]):
        for j in range(4):
            put([lo[j], lo[(j + 1) % 4], hi[(j + 1) % 4], hi[j]])
    put(rows[-1])


def drywall(m, rng, pts, top, thick=0.26, course=0.2, wide=(0.28, 0.6), z0=-0.1, tint=STONE, moss=0.45, cope=True, core=True):
    """Dry stone wall along a line of points; top(d) = its height d metres from its start (0 = a gap)."""
    pts = [V((p[0], p[1], 0)) for p in pts]
    ds = [0.0]
    for a, b in zip(pts, pts[1:]):
        ds.append(ds[-1] + (b - a).length)

    def on(d):
        for a, b, d0, d1 in zip(pts, pts[1:], ds, ds[1:]):
            if d <= d1 or d1 == ds[-1]:
                return a.lerp(b, (d - d0) / (d1 - d0)), (b - a).normalized()
    j, hi = 0, max(top(ds[-1] * k / 60) for k in range(61))
    while z0 + j * course < hi:
        z, d = z0 + (j + 0.5) * course, -rng.uniform(0, 0.25)
        batter = 1 - 0.28 * z / max(0.6, hi)
        while d < ds[-1]:
            w = rng.uniform(*wide)
            c = d + w / 2
            if 0 <= c <= ds[-1]:
                t = top(c)
                if z < t:
                    p, u = on(c)
                    last = cope and z + course >= t
                    n = V((-u.y, u.x, 0))
                    stone(m, rng, p + UP * z + n * rng.uniform(-0.03, 0.03), (w / 2 * 1.01, thick * batter * rng.uniform(0.92, 1.1) * (1.12 if last else 1), course / 2 * (1.25 if last else 1.08)), math.atan2(u.y, u.x) + rng.uniform(-0.05, 0.05), None, tint, moss + 0.3 * last)
            d += w
        j += 1
    if core:  # the dark inside, seen between the stones
        dk = C("#2a2822")
        n = max(2, int(ds[-1] / 0.4))
        for i in range(n):
            t = min(top(ds[-1] * i / n), top(ds[-1] * (i + 1) / n), top(ds[-1] * (i + 0.5) / n)) - course * 1.1
            if t < 0.15:
                continue
            (p, u), (q, w) = on(ds[-1] * i / n), on(ds[-1] * (i + 1) / n)
            for sg in (-1, 1):
                o = V((-u.y, u.x, 0)) * sg * thick * 0.6
                quad(m, [p + o - UP * 0.1, q + o - UP * 0.1, q + o * 0.8 + UP * t, p + o * 0.8 + UP * t], o, dk, "granite")


def scatter(m, rng, n, cx, cy, sx, sy, s=0.12, moss=0.5):
    for _ in range(n):
        k = s * rng.uniform(0.6, 1.4)
        stone(m, rng, (cx + rng.uniform(-sx, sx), cy + rng.uniform(-sy, sy), k * 0.35), (k * 1.25, k * 0.9, k * 0.7), rng.uniform(0, 3.1), rot(rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(0, 3.1)), moss=moss)


def wheel(m, rng, c, r=ID, rad=0.55, n=16, spokes=10, lost=(), gap=None, tint=OLD):
    """A cart wheel in its own XZ plane; lost = spokes that are gone, gap = (first, last) felloe missing."""
    col = wood(rng, tint, 0.3)
    c = V(c)
    at = lambda a, q, y: c + r @ V((math.cos(a) * q, y, math.sin(a) * q))  # noqa: E731
    for i in range(n):
        if gap and gap[0] <= i < gap[1]:
            continue
        a, b = i * math.tau / n, (i + 1) * math.tau / n
        for (q0, y0), (q1, y1), o, k in (((1, -1), (1, 1), "r", 0.6), ((0.84, 1), (0.84, -1), "-r", 0.8), ((0.84, -1), (1, -1), "-y", 1), ((1, 1), (0.84, 1), "y", 1)):
            h = 0.04 * rad / 0.55
            q = [at(a, q0 * rad, y0 * h), at(b, q0 * rad, y0 * h), at(b, q1 * rad, y1 * h), at(a, q1 * rad, y1 * h)]
            mid = (a + b) / 2
            nn = r @ {"r": V((math.cos(mid), 0, math.sin(mid))), "-r": -V((math.cos(mid), 0, math.sin(mid))), "y": Y, "-y": -Y}[o]
            uv = [(0.1, a * rad), (0.1, b * rad), (0.16, b * rad), (0.16, a * rad)]
            if (q[1] - q[0]).cross(q[3] - q[0]).dot(nn) < 0:
                q, uv = q[::-1], uv[::-1]
            cc = [mulc(col(p, nn), k * (0.75 if (o in "y-y" and i % 4 == 0) else 1)) for p in q]
            m.face([m.v(p) for p in q], uv, cc, "planks", [nn] * 4)
    for k in range(spokes):
        if k in lost:
            continue
        a = (k + 0.4) * math.tau / spokes
        board(m, rng, at(a, 0.05, 0), at(a, rad * 0.86, 0), 0.045, 0.03, r @ Y, tint, col, thin=0.75)
    ax = r @ Y
    tube(m, [c - ax * 0.15, c - ax * 0.07, c + ax * 0.07, c + ax * 0.15], [0.05, 0.09, 0.09, 0.05], "planks", sides=8, colfn=lambda f, th, co: col(co, V()), cap0="flat", cap1="flat")


def wagon(m, rng, ln=3.2, w=1.5, side=0.4, wheels=(1, 1, 1, 1), rad=0.55, gone=(), rails=(1, 1), tint=OLD, shaft=True, wz=-0.18):
    """A farm wagon along X, the top of its floor at z = 0 (into() puts and turns it). gone = floor boards left out, rails = sides at -Y and +Y."""
    n = 6
    for k in range(n):
        y = (k + 0.5) / n * w - w / 2
        if k not in gone:
            board(m, rng, (-ln / 2 + rng.uniform(-0.05, 0.02), y, -0.02), (ln / 2 + rng.uniform(-0.04, 0.05), y, -0.02), w / n * 0.94, 0.035, UP, tint)
    for x in (-ln * 0.42, 0, ln * 0.42):
        board(m, rng, (x, -w / 2 - 0.05, -0.09), (x, w / 2 + 0.05, -0.09), 0.09, 0.09, UP, BLACK)
    for sg, on in ((-1, rails[0]), (1, rails[1])):
        y = sg * (w / 2 + 0.02)
        if not on:
            continue
        for k in range(5):
            x = -ln / 2 + 0.1 + k * (ln - 0.2) / 4
            board(m, rng, (x, y, -0.1), (x, y + sg * 0.08, side + 0.05), 0.06, 0.05, Y, BLACK)
        for z in (0.12, side * 0.9):
            board(m, rng, (-ln / 2, y + sg * 0.05 * z / side, z), (ln / 2, y + sg * 0.05 * z / side, z), 0.14, 0.03, Y, tint, jag=0.2 if rng.random() < 0.4 else 0)
    for k, on in enumerate(wheels):
        sx, sy = (-1, 1)[k // 2], (-1, 1)[k % 2]
        if on:
            wheel(m, rng, (sx * ln * 0.32, sy * (w / 2 + 0.16), wz), rot(z=rng.uniform(-0.05, 0.05)), rad * (0.9 if sx < 0 else 1), spokes=8, lost=() if on == 1 else (2, 5), gap=None if on == 1 else (4, 7))
    for sx in (-1, 1):
        board(m, rng, (sx * ln * 0.32, -w / 2 - 0.2, wz), (sx * ln * 0.32, w / 2 + 0.2, wz), 0.08, 0.08, UP, BLACK)
    if shaft:
        pole(m, rng, (-ln / 2 + 0.2, 0, -0.14), (-ln / 2 - 1.7, 0.05, -0.22), 0.05, BLACK)


def harrow(m, rng, at, r=ID, w=1.5, d=1.2, gone=(), tint=BLACK):
    """A wooden harrow with iron teeth (teeth towards -z of r)."""
    s = M()
    for k in range(4):
        x = (k / 3 - 0.5) * w
        board(s, rng, (x * 0.75, -d / 2, 0), (x, d / 2, 0), 0.08, 0.07, UP, tint, jag=0.3 if k in gone else 0)
    for y in (-0.36, 0.0, 0.36):
        board(s, rng, (-w * (0.46 + y * 0.12), y * d, 0.05), (w * (0.46 + y * 0.12), y * d, 0.05), 0.07, 0.05, UP, tint)
        for k in range(4):
            if k in gone and y < 0.2:
                continue
            x = (k / 3 - 0.5) * w * (0.875 + y * 0.3)
            tube(s, [(x, y * d, 0.05), (x, y * d, -0.12), (x, y * d - 0.03, -0.24)], [0.016, 0.014, 0.003], "metal_rust", sides=4, colfn=plain(RUST))
    into(m, s, at, r)


def twig(m, rng, a, b, r=0.014, tint=None, sides=3):
    a, b = V(a), V(b)
    c = C(tint or rng.choice(["#80766a", "#968c7e", "#685e54", "#a49a8a"]), rng.uniform(0.8, 1.1))
    tube(m, [a, a.lerp(b, 0.5) + rand_unit(rng) * (b - a).length * 0.07, b], [r, r * 0.9, r * 0.5], "bark_dead", sides=sides, colfn=lambda f, th, co: mulc(c, 0.75 + 0.3 * f))


def nest(m, rng, at, r=0.5, h=0.3, n=55, wild=0.5, thick=0.014):
    """Sticks woven into a bowl, ragged ends standing out."""
    at = V(at)
    I.lathe(m, at, [(0, -0.02), (r * 0.7, 0), (r * 0.98, h * 0.45), (r * 0.95, h * 0.8), (r * 0.72, h * 0.78), (r * 0.55, h * 0.45), (0, h * 0.35)], lambda co, nn: mulc(C("#5e5446"), 0.75 + 0.6 * nz(co, 9)), "straw", n=12, bump=0.1, seed=at.x)
    for k in range(n):
        a, t = rng.uniform(0, math.tau), rng.random()
        q, z, d = r * (0.88 + 0.22 * t) * rng.uniform(0.95, 1.05), h * (0.02 + 0.95 * t), rng.uniform(0.35, 0.65)
        if rng.random() < wild * 0.5:
            p, e = flat(a) * q + UP * z, flat(a + rng.uniform(0.3, 0.8)) * q * rng.uniform(1.2, 1.55) + UP * (z + h * rng.uniform(-0.2, 0.6))
        else:
            p, e = flat(a - d) * q * 1.05 + UP * z, flat(a + d) * q * 1.05 + UP * (z + rng.uniform(-0.1, 0.25) * h)
        twig(m, rng, at + p, at + e, thick * rng.uniform(0.7, 1.4))


def egg(m, at, r=0.05, axis=UP, base="#7c9088", spot="#3c443c"):
    b, s = C(base), C(spot)
    I.lathe(m, at, [(a * r, z * r) for a, z in ((0, -1), (0.7, -0.75), (1, 0), (0.72, 0.8), (0, 1.3))], lambda co, nn: mixc(mulc(b, 0.75 + 0.3 * nn.z), s, 0.7 * smooth01(nz(co / r, 2.6, at[0]) * 4 - 0.6)), "detail", n=8, axis=axis)


def feather(m, rng, at, d=None, ln=0.3, col="#34343a", face=UP):
    d = d or flat(rng.uniform(0, 6.28), rng.uniform(0.02, 0.2))
    c = C(col, rng.uniform(0.8, 1.2))
    R.blade(m, V(at), d, face, ln, ln * 0.42, "feather", c, mulc(c, 1.3), rng.uniform(-0.2, 0.3), 0.2, 2)


def boot(m, rng, at, yaw=0.0, k=1.0, col="#5c4c3e", r=None, slump=0.0):
    """An old boot, toe towards -Y."""
    r = r or rot(z=yaw)
    tr = lambda p: V(at) + r @ (V(p) * k)  # noqa: E731
    c, s = C(col), rng.uniform(0, 50)
    cf = lambda f, th, co: mulc(c, 0.75 + 0.3 * nz(co, 12, s) + 0.2 * f)  # noqa: E731
    tube(m, [tr(p) for p in ((0, 0.055, 0.03), (0, 0.03, 0.08), (0.0, 0.03 + slump * 0.2, 0.16), (slump * 0.3, 0.035 + slump * 0.4, 0.25 - slump * 0.1))], [0.05 * k, 0.052 * k, 0.048 * k, 0.06 * k], "hide", sides=8, colfn=cf)
    top = tr((slump * 0.3, 0.035 + slump * 0.4, 0.245 - slump * 0.1))
    tube(m, [top, top - r @ UP * 0.05 * k], [0.058 * k, 0.045 * k], "hide", sides=8, colfn=plain("#1c1612"), rfn=lambda i, th: -1)
    tube(m, [tr(p) for p in ((0, 0.09, 0.045), (0, 0.02, 0.05), (0, -0.07, 0.045), (0, -0.14, 0.036), (0, -0.175, 0.03))], [0.035 * k, 0.05 * k, 0.05 * k, 0.045 * k, 0.018 * k], "hide", sides=8, colfn=cf, cap0="flat", cap1="flat", cap_mat="hide")
    for a, b in (((0, 0.1, 0.006), (0, 0.02, 0.006)), ((0, 0.0, 0.004), (0, -0.18, 0.004))):
        board(m, rng, tr(a), tr(b), 0.088 * k, 0.014 * k, r @ UP, "#4a3e34", mat="hide", moss=0)


def thornlet(m, rng, at, h=1.2, r=0.7, dens=1.5, n=4, tone=("thorn", "hedge", "deep")):
    """A small hawthorn sitting on something."""
    at = V(at)
    lobes = []
    for k in range(n):
        e = at + flat(k * 2.4 + rng.uniform(-0.3, 0.3)) * r * rng.uniform(0.3, 0.7) + WIND * h * 0.15 + UP * h * rng.uniform(0.6, 0.95)
        limb(m, rng, crook(rng, at - UP * 0.1, e, 4, 0.1), 0.05 * h, 0.012, "bark_thorn", GW.THORN, 5)
        lobes.append((e, r * rng.uniform(0.5, 0.7), r * 0.42))
    GW.leafmass(m, rng, lobes, "hawthorn", tones(rng, *tone), (0.4, 0.6), dens, under=0.4, fill=0.1)


def briar(m, rng, a, b, lift=0.6, r=0.016, leaves=6, thorns=8, tone="thorn", size=0.24, start=None):
    """One long arching bramble."""
    pts = curve(rng, a, b, lift, 9, 0.04, start)
    limb(m, rng, pts, r, r * 0.5, "bark_thorn", "#7c665c", 4)
    for k in range(thorns):
        p, d = point_on(pts, (k + rng.random()) / thorns)
        o = (rand_unit(rng) + UP * 0.3).normalized()
        tube(m, [p, p + o * r * 3.4], [r * 0.7, 0.001], "bark_thorn", sides=3, colfn=plain("#8c7a68"))
    for k in range(leaves):
        p, d = point_on(pts, (k + rng.random()) / leaves)
        s = size * rng.uniform(0.7, 1.2)
        card(m, p, (rand_unit(rng) + UP * 0.4).normalized(), rand_unit(rng), s, s, "hawthorn", leafc(tone, rng), normal=UP, segs=1, face=UP + rand_unit(rng) * 0.4)
    return pts


def grasses(m, rng, spots, h=(0.3, 0.55), n=2, tone=("grass", "deep")):
    for p in spots:
        tuft(m, rng, (p[0], p[1], p[2] if len(p) > 2 else 0), rng.uniform(*h), n, tone=rng.choice(tone))


def rim(rng, n, r, sy=1.0, c=(0, 0), a0=0.0, a1=math.tau, jit=0.15):
    """Places round an oval."""
    return [(c[0] + math.cos(a) * r * k, c[1] + math.sin(a) * r * k * sy) for a, k in ((a0 + (a1 - a0) * (i + rng.uniform(0.1, 0.9)) / n, rng.uniform(1 - jit, 1 + jit)) for i in range(n))]


def loosen(m, k0, k=0.35):
    """The weave of what was added after face k0 is made coarser: at 0.4 m it only flickers."""
    m.faces[k0:] = [(f[0], tuple((u * k, w * k) for u, w in f[1]), *f[2:]) for f in m.faces[k0:]]


def bag(m, rng, at, k=1.0, lie=False, tint="#857f70", r=None, tied=True):
    """A full sack of grain."""
    q = 0.23 * k
    c, sd = C(tint, rng.uniform(0.8, 1.05)), rng.uniform(0, 50)
    ax = (r @ UP) if r else (flat(rng.uniform(0, 6.28), 0.12).normalized() if lie else (UP + rand_unit(rng) * 0.12).normalized())
    prof = [(0, 0), (q * 0.85, 0.02 * k), (q * 1.12, q * 0.6), (q * 1.05, q * 1.5), (q * 0.75, q * 2.2), (q * 0.24, q * 2.6)] + ([(q * 0.5, q * 3.0), (0, q * 2.8)] if tied else [(0, q * 2.7)])
    k0 = len(m.faces)
    I.lathe(m, V(at) + (UP * q * 0.85 if lie else V()), prof, lambda co, n: mulc(c, (0.62 + 0.38 * min(1, max(0, co.z / 0.4))) * (0.85 + 0.15 * n.z) * (0.95 + 0.45 * nz(co, 4, sd))), "canvas", n=9, axis=ax, bump=0.12, seed=sd)
    loosen(m, k0)


def lock(m, at, d, ln, col):
    """A clump of wool: a knot of soft lumps drawn out along d."""
    d = V(d).normalized()
    s = d.orthogonal().normalized()
    for t, r, o in ((0.05, 0.3, 0.12), (0.5, 0.19, -0.16)):
        R.ball(m, V(at) + d * ln * t + s * ln * o * math.sin(at[0] * 40 + t * 9), ln * r, mulc(col, 0.85 + 0.25 * t), "detail", 0.8, 1)


def wool(m, rng, at, s=0.12, n=5, col="#8e897a"):
    """A tuft of caught fleece."""
    c = C(col, rng.uniform(0.8, 1.0))
    for _ in range(n):
        d = (rand_unit(rng) + WIND * 0.7 - UP * 0.5).normalized()
        k = s * rng.uniform(0.8, 1.6)
        lock(m, V(at) + rand_unit(rng) * s * 0.2, d, k, mulc(c, rng.uniform(0.85, 1.1)))
    R.ball(m, V(at), s * 0.3, c, "detail", 0.8, 1)


def fleece(m, rng, at, size, col="#868071", r=ID, tufts=14):
    """A mat of old wool: lumpy, dirty below."""
    c, s = C(col), rng.uniform(0, 50)
    dome(m, rng, at, size, lambda co, n: mixc(mulc(c, 0.6 + 0.35 * n.z + 0.7 * nz(co, 5, s)), C("#5c5a40"), 0.7 * smooth01(0.8 - (co.z - at[2]) / size[2] * 1.6 + nz(co, 3, s))), "detail", 0.3, 3, 0.8, 3.4, 0.7, r)
    for _ in range(tufts):
        a, z = rng.uniform(0, 6.28), rng.uniform(0.1, 1)
        q = math.sqrt(1 - z * z)
        o = V((math.cos(a) * q, math.sin(a) * q, z))
        p = V(at) + r @ V((o.x * size[0], o.y * size[1], o.z * size[2]))
        k = rng.uniform(0.14, 0.26)
        lock(m, p - o * 0.03, (r @ o * 0.7 - UP * 0.6 + rand_unit(rng) * 0.4), k, mulc(c, rng.uniform(0.7, 1.05)))


def drape(m, rng, grid, tint=CLOTH, mat="homespun", out=None, back=0.5, skip=None, uv=0.8):
    c, s = C(tint), rng.uniform(0, 60)
    k0 = len(m.faces)
    sheet(m, grid, mat, lambda co, t: mulc(c, (0.65 + 0.35 * min(1, max(0, co.z / 0.5))) * (0.92 + 0.35 * nz(co, 1.8, s))), uv, outward=out, back=mulc(c, back), skip=skip)
    if mat == "canvas":
        loosen(m, k0)


def gleam(m, at, r=0.02, glow="glow_wisp", col="#eef4e4"):
    R.ball(m, V(at), r, C(col), glow, 1.0, 1)


def wax(m, rng, at, h=0.12, r=0.028, lit=True):
    at = V(at)
    I.lathe(m, at, [(r * 1.5, -0.01), (r * 1.1, 0.015), (r, h * 0.5), (r * 0.9, h), (0, h * 0.94)], lambda co, n: mixc(C("#7c725c"), C("#c4bba0"), smooth01((co.z - at.z) / h)), "detail", n=7, bump=0.08, seed=at.x)
    if lit:
        R.ball(m, at + UP * (h + 0.03), 0.014, C("#ffd890"), "glow_candle", 2.0, 1)
        tube(m, [at + UP * h * 0.9, at + UP * (h + 0.015)], [0.003, 0.003], "detail", sides=3, colfn=plain("#14100c"))


# ================================================================ hounds


def gen_hound_den(rng, v):
    """1 dug under an overturned hay wagon, 2 the old kennel, long since grown into the bank: they went on digging behind it."""
    m = M()
    if v == 0:
        s = M()
        wagon(s, rng, 3.4, 1.6, 0.42, (1, 1, 0, 2), gone=(4,), rails=(1, 0), shaft=True)
        a = 0.52
        into(m, s, (0.1, 0.35, 0.72), rot(z=-0.12) @ rot(y=0.06) @ rot(x=math.pi - a))
        land(m, rng, lambda x, y: 0.62 * math.exp(-((x / 1.5) ** 2 + ((y - 0.35) / 0.55) ** 2)), 1.0, 6, 22, lambda x, y: 0.9 if y < 0.1 else 0.2, 7, oval=(2.1, 1.0), at=(0.1, 0.95))
        quad(m, [(-1.5, 0.75, -0.05), (1.5, 0.6, -0.05), (1.5, 0.35, 0.85), (-1.5, 0.45, 0.95)], (0, -1, 0.1), "#120e0b", "soil")
        patch(m, rng, (0, -0.9, 0), 1.9, 1.35, MUD)
        dome(m, rng, (1.1, -0.75, -0.04), (0.7, 0.55, 0.26), earthy(rng), sub=2)
        prints(m, rng, trail(rng, (-0.2, -0.4), (-0.9, -2.0), 0.4))
        c = (-0.6, -0.95)
    else:
        h = lambda x, y: 1.35 * (1 - smooth01((math.hypot(x / 1.25, y / 1.05) - 0.35) / 1.75)) * smooth01((y + 1.0) * 1.7 + 0.25 * abs(x))  # noqa: E731
        land(m, rng, h, 2.35, 10, 32, lambda x, y: 0.95 if y < -0.35 and abs(x) < 1.5 else 0.1, 20, (0.25, 0.5), at=(0, 0.45))
        for sx in (-1, 1):  # kennel front: gable of old boards
            board(m, rng, (sx * 0.62, -0.62, -0.1), (sx * 0.6, -0.6, 0.78), 0.1, 0.08, Y, BLACK)
            board(m, rng, (sx * 0.92, -0.42, 0.52), (-sx * 0.02, -0.46, 1.32), 0.75, 0.05, V((sx * 0.8, 0, 1)), OLD, segs=2, bow=-0.04, moss=0.8)
            board(m, rng, (sx * 0.92, -0.86, 0.5), (0, -0.88, 1.28), 0.12, 0.04, Y, BLACK)
        for k in range(5):
            x = -0.48 + k * 0.24
            z = 0.62 if k in (1, 2, 3) else -0.1
            board(m, rng, (x, -0.66, z), (x + rng.uniform(-0.01, 0.01), -0.66, 1.2 - abs(x) * 0.95), 0.22, 0.03, Y, OLD)
        quad(m, [(-0.6, -0.5, -0.05), (0.6, -0.5, -0.05), (0.5, -0.5, 0.75), (-0.5, -0.5, 0.75)], (0, -1, 0), "#0e0b09", "soil")
        board(m, rng, (-0.24, -0.7, 0.84), (0.26, -0.7, 0.8), 0.15, 0.025, Y, "#b8ac98", moss=0.1)  # the name is scratched out
        for k in range(4):
            line(m, [(-0.16 + k * 0.1, -0.718, 0.77), (-0.1 + k * 0.1, -0.718, 0.88)], 0.006, "#3a2c22", 3)
        for sx in (-0.09, 0.09):
            gleam(m, (sx - 0.1, -0.52, 0.32), 0.019)
        patch(m, rng, (0, -1.45, 0), 1.35, 1.0, MUD)
        chain(m, rng, [(0.62, -0.68, 0.4), (0.68, -0.85, 0.1), (0.8, -1.2, 0.05), (1.15, -1.45, 0.05), (1.2, -1.8, 0.05)], 0.055)
        thornlet(m, rng, (0.3, 0.85, 1.05), 1.5, 0.95)
        dome(m, rng, (-0.95, -1.15, -0.04), (0.5, 0.45, 0.22), earthy(rng), sub=2)
        prints(m, rng, trail(rng, (0.05, -0.95), (0.25, -2.2), 0.36))
        c = (-0.35, -1.7)
    bones(m, rng, 6, *c, 0.6, 0.4)
    headbone(m, rng, (c[0] + 0.55, c[1] - 0.15, 0.04), rot(z=0.8), 1.0, "sheep", curl=1.0)
    boot(m, rng, (c[0] - 0.45, c[1] - 0.35, 0.04), 0.9, 1.1, r=rot(0, 1.4, 0.9))
    grasses(m, rng, rim(rng, 9, 2.1, 0.9, (0, -0.4), math.pi * 0.95, math.pi * 2.05) + rim(rng, 7, 2.3, 0.8, (0, 0.8), 0, math.pi))
    return m


def gen_hound_bones(rng, v):
    """1 a sheep pulled down here, scraps of its fleece in the grass; 2 the hounds' larder: a pit of buried bones, a wooden leg among them."""
    m = M()
    if v == 0:
        patch(m, rng, (0, 0, 0), 1.1, 1.4, MUD, wob=0.4)
        n = carcass(m, rng, (0, 0.1, 0), 0.25, 1.05, 8, 0.3, 0.52)
        headbone(m, rng, (n.x + 0.05, n.y - 0.3, 0.05), rot(0.1, 0.35, 0.5), 1.25, "sheep", curl=1.1)
        for _ in range(9):
            a = rng.uniform(0, 6.28)
            wool(m, rng, flat(a) * rng.uniform(0.7, 1.4) + UP * 0.08, 0.14)
        fleece(m, rng, (0.75, 0.65, 0), (0.42, 0.3, 0.16), tufts=8)
        prints(m, rng, trail(rng, (-0.7, 0.8), (-0.5, -1.1), 0.4))
    else:
        h = lambda x, y: 0.42 * math.exp(-((math.hypot(x, y * 1.1) - 0.85) / 0.3) ** 2) * (1 - 0.6 * smooth01(-y * 1.5 - 0.3)) + 0.02  # noqa: E731
        land(m, rng, h, 1.55, 9, 26, lambda x, y: 1.0, at=(0, 0), wob=0.12, mat="soil")
        dome(m, rng, (0.95, 0.65, 0), (0.7, 0.55, 0.42), earthy(rng), sub=2)
        for k in range(15):
            a = rng.uniform(0, 6.28)
            p = flat(a) * rng.uniform(0.0, 0.55)
            up = rng.uniform(0.0, 0.7)
            bone(m, rng, p + UP * 0.02, p + (flat(rng.uniform(0, 6.28)) + UP * up).normalized() * rng.uniform(0.3, 0.55), rng.uniform(0.017, 0.028))
        headbone(m, rng, (-0.3, -0.35, 0.1), rot(-0.3, 0.2, -0.4), 1.0, "horse")
        headbone(m, rng, (0.35, 0.25, 0.12), rot(-0.5, -0.4, 1.0), 1.1, "sheep")
        # a wooden leg, its strap still buckled
        tube(m, [V(p) for p in ((0.25, -0.75, 0.24), (0.42, -0.95, 0.2), (0.62, -1.2, 0.1), (0.75, -1.36, 0.06))], [0.085, 0.06, 0.035, 0.03], "planks", sides=8, colfn=plain("#a08c74"), cap0="flat", cap1="flat")
        lash(m, (0.3, -0.81, 0.23), (0.17, -0.2, -0.05), 0.08, 1, 0.018, "#4c3c30")
        boot(m, rng, (-0.75, -0.95, 0.02), 0.4, 1.1)
        prints(m, rng, [(0.1, -0.85, 0.3), (-0.2, -1.05, 0.1)], z=0.2)
    grasses(m, rng, rim(rng, 11, 1.55))
    return m


def gen_hound_chain(rng, v):
    """The stake of a yard dog: a ring walked bare to the length of its chain, the bowl it was never brought again; the collar lies open."""
    m = M()
    patch(m, rng, (0, 0, 0), 2.1, 2.0, "#8c7a68", 0.025, 0.08, 28)
    s = rng.uniform(0, 9)
    n = 30
    c0 = C("#54463a")
    for k in range(n):  # the groove the feet have worn
        q = []
        for a, r in ((k, 1.45), (k, 1.8), (k + 1, 1.8), (k + 1, 1.45)):
            t = (a % n) * math.tau / n
            q.append(flat(t) * r * (1 + 0.06 * nz((math.cos(t), math.sin(t), 0), 1.5, s)) + UP * 0.034)
        quad(m, q, UP, lambda p, nn: mulc(c0, 0.85 + 0.5 * nz(p, 3)), "soil")
    grass = [flat(rng.uniform(0, 6.28)) * rng.uniform(0.1, 1.2) for _ in range(8)]
    grasses(m, rng, [p for p in grass if p.length > 0.3], (0.18, 0.35))
    pole(m, rng, (0, 0, -0.3), (0.12, 0.05, 1.15), 0.09, BLACK, 8)
    I.lathe(m, (0.055, 0.02, 0.62), [(0.1, -0.03), (0.115, -0.03), (0.115, 0.03), (0.1, 0.03)], lambda co, nn: C(RUST), "metal_rust", n=10, axis=(0.1, 0.04, 1))
    chain(m, rng, [(0.15, -0.02, 0.58), (0.3, -0.15, 0.12), (0.6, -0.35, 0.06), (0.75, -0.8, 0.06), (1.2, -0.95, 0.06), (1.45, -1.3, 0.06)], 0.062)
    a0 = V((1.62, -1.42, 0.06))  # the collar, burst open
    for k in range(9):
        a, b = 0.5 + k * 0.56, 0.5 + (k + 1) * 0.56
        p, q = [a0 + flat(t) * 0.13 * (1 + 0.25 * (t > 4.5)) for t in (a, b)]
        o = flat((a + b) / 2)
        for sg in (1, -1):
            quad(m, [p - UP * 0.035, q - UP * 0.035, q + UP * 0.035, p + UP * 0.035], o * sg, mulc(C("#5a4234"), 1.0 if sg > 0 else 0.6), "hide")
        if k % 2:
            tube(m, [p + o * 0.005, p + o * 0.05], [0.014, 0.001], "metal_rust", sides=4, colfn=plain(IRON))
    I.lathe(m, (-1.15, -1.2, 0.02), [(0, 0.0), (0.17, 0), (0.2, 0.11), (0.17, 0.11), (0.14, 0.03), (0, 0.03)], lambda co, nn: mulc(C("#a49c8c"), 0.7 + 0.4 * nn.z), "stone_block", n=12)
    for _ in range(3):
        R.ball(m, V((-1.15, -1.2, 0.055)) + flat(rng.uniform(0, 6)) * 0.07, 0.03, C("#6c7a4c"), "detail", 0.4, 1)
    bone(m, rng, (-0.7, -1.35, 0.05), (-0.42, -1.2, 0.05), 0.024)
    prints(m, rng, [(1.6 * math.cos(t), 1.6 * math.sin(t), t) for t in (2.2, 2.55, 2.9, 3.3, 5.3, 0.5)])
    grasses(m, rng, rim(rng, 18, 2.15, jit=0.06), (0.35, 0.6))
    return m


# ================================================================ bull


def heavy_fence(m, rng, a, b, posts=3, h=1.35, rails=3, out=None, broken=(), tint=OLD):
    """Strong pen: thick posts, whole split trunks as rails. broken = bays burst outwards."""
    a, b = V((*a, 0)), V((*b, 0))
    d = (b - a).normalized()
    o = V(out) if out else V((d.y, -d.x, 0))
    ps = [a.lerp(b, k / (posts - 1)) for k in range(posts)]
    for k, p in enumerate(ps):
        t = o * 0.45 if (k in broken or k - 1 in broken) and 0 < k < posts - 1 else rand_unit(rng) * 0.05
        pole(m, rng, p - UP * 0.4, V((p.x + t.x, p.y + t.y, h * rng.uniform(1.0, 1.12))), 0.11, BLACK, 7, 2)
    for k in range(posts - 1):
        for j in range(rails):
            z = h * (0.28 + 0.62 * j / max(1, rails - 1))
            p, q = ps[k] + o * -0.12 - d * 0.18 + UP * z, ps[k + 1] - o * 0.12 + d * 0.18 + UP * (z + rng.uniform(-0.05, 0.05))
            if k in broken:
                f = rng.uniform(0.25, 0.4)
                pole(m, rng, p, p.lerp(q, f) + o * 0.35, 0.065, tint, 6, 2, caps=("flat", "broken"))
                pole(m, rng, q, q.lerp(p, f * 0.9) + o * 0.45 - UP * 0.2, 0.065, tint, 6, 2, caps=("flat", "broken"))
                e = p.lerp(q, 0.5) + o * rng.uniform(0.9, 1.9)
                e.z = 0.07
                w = flat(rng.uniform(0, 6.28)) * 0.55
                pole(m, rng, e - w, e + w, 0.06, tint, 6, 2, caps=("broken", "broken"))
            else:
                pole(m, rng, p, q, 0.065, tint, 6, 2)


def gen_bull_pen(rng, v):
    """The bull's pen with the side burst out from within. The ring post stands, the rope of it is snapped; the piece missing from the harrow on the gate went with him on his horns."""
    m = M()
    patch(m, rng, (0, 0, 0), 3.3, 2.8, MUD, 0.03, 0.1, 30)
    heavy_fence(m, rng, (-2.9, 2.4), (2.9, 2.4), 4, out=(0, 1, 0))
    heavy_fence(m, rng, (-2.9, 2.4), (-2.9, -2.4), 3, out=(-1, 0, 0))
    heavy_fence(m, rng, (2.9, 2.4), (2.9, -2.4), 3, out=(1, 0, 0))
    heavy_fence(m, rng, (-2.9, -2.4), (0.95, -2.4), 3, out=(0, -1, 0), broken=(1,))
    harrow(m, rng, (2.0, -2.5, 0.78), rot(z=0.06) @ rot(x=math.pi / 2 + 0.12), 1.7, 1.35, gone=(0,))
    for x in (-0.35, 0.35, 1.05):
        for k in range(1):
            line(m, [(x, -1.35, 0.036), (x + 0.12, -1.8, 0.036), (x + 0.05, -2.2, 0.036)], 0.03, "#3a3026", 3, "soil")  # furrows of hooves
    pole(m, rng, (-0.7, 0.9, -0.4), (-0.62, 0.88, 1.25), 0.16, BLACK, 9)
    tube(m, [V((-0.5, 0.75, 0.75)) + V((math.sin(t) * 0.1, -math.sin(t) * 0.05, -math.cos(t) * 0.12 - 0.1)) for t in [k * math.tau / 10 for k in range(11)]], [0.017] * 11, "metal_rust", sides=4, colfn=plain(IRON))
    line(m, [(-0.5, 0.72, 0.54), (-0.42, 0.62, 0.3), (-0.3, 0.45, 0.05), (0.05, 0.2, 0.05), (0.15, -0.1, 0.05)], 0.028, HEMP, 5)
    for k in range(3):
        d = flat(rng.uniform(3.6, 5.2), 0.1)
        line(m, [(0.15, -0.1, 0.05), V((0.15, -0.1, 0.05)) + d * 0.16], 0.01, HEMP, 3)
    # stone trough, a heap of hay gone to moss
    for c, hf in (((1.75, 1.75, 0.08), (0.75, 0.32, 0.12)), ((1.75, 1.47, 0.3), (0.75, 0.07, 0.17)), ((1.75, 2.03, 0.3), (0.75, 0.07, 0.17)), ((1.06, 1.75, 0.3), (0.07, 0.3, 0.17)), ((2.44, 1.75, 0.3), (0.07, 0.3, 0.17))):
        stone(m, rng, c, hf, jit=0.03, mat="granite")
    quad(m, [(1.1, 1.5, 0.34), (2.4, 1.5, 0.34), (2.4, 2.0, 0.34), (1.1, 2.0, 0.34)], UP, "#222820", "gloss_water")
    dome(m, rng, (-1.9, 1.5, -0.03), (0.75, 0.6, 0.45), lambda co, n: mulc(C("#8c8c70"), 0.6 + 0.4 * n.z + 0.4 * nz(co, 4)), "straw", 0.2, 2)
    prints(m, rng, trail(rng, (-0.3, 0.3), (0.1, -4.2), 0.55, 0.22), "hoof", 1.15)
    briar(m, rng, (-3.1, 1.2, 0), (-2.4, -0.9, 0.9), 0.55)
    briar(m, rng, (-3.2, 0.4, 0), (-3.4, -1.6, 0.6), 0.6)
    grasses(m, rng, [(x, y) for x, y in rim(rng, 34, 3.6, 0.85, jit=0.05) if not (-1.2 < x < 1 and y < 0)], (0.35, 0.65))
    return m


def gen_bull_wallow(rng, v):
    """Black mud the bull stands in by day, a post he has rubbed thin, tufts of his hair on it, brambles all round."""
    m = M()
    patch(m, rng, (0, 0, 0), 2.7, 2.2, MUD, 0.02, 0.2, 28)
    pool(m, rng, (-0.3, 0.1, 0), 1.45, 1.05, 0.05, lip=0.16)
    pts = [V((1.75, 0.75, -0.3)), V((1.77, 0.74, 0.35)), V((1.82, 0.72, 0.85)), V((1.86, 0.7, 1.25)), V((1.95, 0.68, 1.75))]
    tube(m, pts, [0.16, 0.14, 0.085, 0.09, 0.14], "bark_dead", sides=9, colfn=lambda f, th, co: mulc(mixc(C("#8a8076"), C("#c4b8a4"), math.exp(-((co.z - 0.95) / 0.35) ** 2)), 0.7 + 0.3 * min(1, max(0, co.z))), cap1="broken", rng=rng)
    for k in range(9):
        a = k * 0.7
        wool(m, rng, V((1.82, 0.72, 0.55 + k * 0.08)) + flat(a) * 0.1, 0.09, 3, "#3c3834")
    boulder(m, rng, (0.55, 0.45, 0.5), (-1.95, 1.05, 0), 0.6, 2, tint=STONE)
    prints(m, rng, trail(rng, (0.7, -0.9), (1.2, -2.3), 0.42, 0.2) + trail(rng, (1.3, 0.2), (0.9, -0.6), 0.4, 0.16), "hoof", 1.1)
    for a, b in (((-2.5, 0.2, 0), (-1.2, -1.5, 0.05)), ((-2.3, 1.5, 0), (-0.4, 1.7, 0.4)), ((2.4, 0.9, 0), (2.0, -0.6, 0.05)), ((2.5, 1.2, 0), (1.0, 1.75, 0.3))):
        briar(m, rng, a, b, 0.65, 0.02, 9, 9)
    grasses(m, rng, rim(rng, 22, 2.75, 0.82, jit=0.07), (0.35, 0.7))
    grasses(m, rng, [(-0.6, 1.25), (0.5, 1.2), (-1.7, -0.5)], (0.6, 0.9), 3, ("reed",))
    return m


def gen_bull_skull(rng, v):
    """1 in the grass, one horn broken, brambles have grown out of its eyes; 2 on a gatepost, a wreath of green barley round the horns: it is thanked, or asked."""
    m = M()
    if v == 0:
        headbone(m, rng, (0, 0, -0.02), rot(-0.12, 0.14, 0.35), 1.7, "bull", 0.75, (1.0, 0.55))
        e = rot(-0.12, 0.14, 0.35) @ V((0.28, -0.08, 0.28))
        briar(m, rng, e, (0.95, -0.75, 0.02), 0.8, 0.013, 7, 7, start=(0.6, -0.3, 1))
        briar(m, rng, V((-e.x * 0.9, e.y - 0.15, e.z)), (-1.0, 0.35, 0.05), 0.75, 0.013, 7, 7, start=(-0.8, -0.2, 1))
        briar(m, rng, (0.1, 0.5, 0), (0.0, -0.85, 0.05), 0.75, 0.015, 8, 8)
        for k in range(3):
            bone(m, rng, (0.6 + k * 0.12, 0.55 - k * 0.2, 0.05), (0.95, 0.6 - k * 0.24, 0.05), 0.03)
        grasses(m, rng, rim(rng, 10, 0.8), (0.25, 0.5))
        return m
    pole(m, rng, (0, 0, -0.4), (0.07, 0.03, 1.75), 0.13, BLACK, 9)
    for z in (0.55, 1.05):
        pole(m, rng, (-0.05, -0.12, z), (0.85, -0.05, z - 0.12), 0.05, OLD, 6, 2, caps=("flat", "broken"))
    headbone(m, rng, (0.06, -0.02, 1.62), rot(0.95, 0.05, 0.08), 1.25, "bull", 0.4)
    n = 16
    c = V((0.07, 0.02, 1.86))
    ring_ = [c + V((math.cos(t) * 0.36, -0.06, math.sin(t) * 0.24)) for t in [k * math.tau / n for k in range(n + 1)]]
    tube(m, ring_, [0.04] * (n + 1), "stalks", sides=5, colfn=plain("#8c9a70"))
    for k in range(20):
        t = k * math.tau / 20
        o = V((math.cos(t), -0.35, math.sin(t))).normalized()
        d = (o + V((-math.sin(t), 0, math.cos(t))) * 0.8 - UP * 0.25).normalized()
        card(m, c + V((math.cos(t) * 0.35, -0.08, math.sin(t) * 0.23)), d, rand_unit(rng), 0.32, 0.28, "barley", leafc("barley", rng), normal=o + UP * 0.4, segs=1, face=V((0, -1, 0.4)))
    for sx in (-1, 1):
        ribbon(m, rng, c + V((sx * 0.3, -0.1, -0.1)), 0.5, 0.05, "#6e3a34", 1.4)
    for k in range(3):
        wax(m, rng, (-0.25 + k * 0.2, -0.32 - 0.07 * (k % 2), 0), 0.08 + 0.05 * k, lit=k == 1)
    grasses(m, rng, rim(rng, 8, 0.45), (0.3, 0.55))
    return m


# ================================================================ hogs


def turnip_(m, rng, at, r=0.09, bitten=False, leaves=3):
    s = M()
    GF.turnip(s, rng, (0, 0, 0), r, leaves=leaves)
    into(m, s, at, rot(rng.uniform(0.9, 1.8), 0, rng.uniform(0, 6.28)))


def gen_hog_wallow(rng, v):
    """1 a churned hollow by a gnawed fence, half eaten pumpkins floating in it; 2 the farm's own stone trough, turned over and made a bath."""
    m = M()
    if v == 0:
        patch(m, rng, (0, 0, 0), 2.1, 1.7, MUD, 0.02, 0.2, 26)
        pool(m, rng, (0, 0, 0), 1.3, 0.95, 0.04, lip=0.22, bank="#7a6654")
        GF.pumpkin(m, rng, (0.35, 0.2, -0.08), 0.26, PUMPKIN[2], hole=(4.4, 1.0, 0.75, 0.6), sides=30, rings=10)
        GF.pumpkin(m, rng, (-1.35, -0.75, 0), 0.22, PUMPKIN[0], hole=(5.0, 0.9, 0.9, 0.7), sides=30, rings=10)
        for x, z in ((-1.7, 0.95), (-0.55, 0.8), (0.6, 1.0), (1.75, 0.6)):
            pole(m, rng, (x, 1.45, -0.3), (x + rng.uniform(-0.12, 0.12), 1.5, z), 0.06, BLACK, 6, 2, caps=("flat", "broken" if z < 0.7 else "flat"))
        pole(m, rng, (-1.9, 1.38, 0.62), (0.7, 1.4, 0.72), 0.045, OLD, 6)
        pole(m, rng, (0.5, 1.38, 0.68), (2.0, 1.15, 0.05), 0.045, OLD, 6, caps=("flat", "broken"))
        prints(m, rng, trail(rng, (0.4, -1.1), (0.9, -2.0), 0.3, 0.12) + [(-0.9, -1.1, 0.4), (-0.6, -1.25, 0.7)], "hoof", 0.75)
        grasses(m, rng, rim(rng, 18, 2.15, 0.8, jit=0.08), (0.3, 0.6))
    else:
        patch(m, rng, (0, 0, 0), 1.9, 1.6, MUD, 0.02, 0.25, 26)
        pool(m, rng, (0.1, -0.25, 0), 1.05, 0.8, 0.03, lip=0.2, bank="#7a6654")
        s = M()
        for c, hf in (((0, 0, 0.09), (0.85, 0.36, 0.1)), ((0, -0.31, 0.32), (0.85, 0.06, 0.17)), ((0, 0.31, 0.32), (0.85, 0.06, 0.17)), ((-0.8, 0, 0.32), (0.06, 0.3, 0.17)), ((0.8, 0, 0.32), (0.06, 0.3, 0.17))):
            stone(s, rng, c, hf, r=ID, jit=0.03)
        quad(s, [(-0.85, -0.36, 0), (0.85, -0.36, 0), (0.85, 0.36, 0), (-0.85, 0.36, 0)], -UP, "#8c887c", "granite")
        into(m, s, (-0.1, 0.85, 0.42), rot(z=0.12) @ rot(x=1.25))
        for k in range(4):
            turnip_(m, rng, (rng.uniform(-1.3, 1.3), rng.uniform(-1.3, -0.8), 0.08), 0.08)
        for k in range(3):
            board(m, rng, (1.1 + 0.1 * k, 0.4 + k * 0.25, 0.05 + 0.04 * k), (1.75, -0.3 + k * 0.5, 0.05), 0.16, 0.03, UP, OLD, jag=0.2)
        prints(m, rng, trail(rng, (-0.3, -1.05), (-0.9, -1.9), 0.3, 0.12), "hoof", 0.75)
        boulder(m, rng, (0.32, 0.28, 0.3), (-1.45, 0.75, 0), 0.6, 2, tint=STONE)
        grasses(m, rng, rim(rng, 18, 1.95, 0.85, jit=0.08), (0.3, 0.6))
    return m


def sod(m, rng, at, yaw, w=0.45, ln=0.6, roll=1.6):
    """A strip of turf rolled up by a snout: grass outside at first, earth and roots inside."""
    r = rot(z=yaw)
    n, k = 6, 3
    rows, back = [], []
    for i in range(n + 1):
        t = i / n
        a = roll * t
        rr = ln / roll
        for g, d in ((rows, 0.0), (back, 0.07)):
            g.append([V(at) + r @ V(((j / k - 0.5) * w * (1 - 0.15 * t) + 0.03 * rng.uniform(-1, 1), -(rr - d) * math.sin(a), rr - (rr - d) * math.cos(a) + rng.uniform(-0.015, 0.015))) for j in range(k + 1)])
    gr, so = C(TURF, 1.1), C("#6c5a48")
    sheet(m, rows, "soil", lambda co, t: mixc(so, gr, 0.75 + 0.5 * nz(co, 5)), 1.0, outward=lambda c: r @ V((0, -1, -0.6)))
    sheet(m, back, "soil", lambda co, t: mulc(so, 0.8 + 0.5 * nz(co, 6)), 1.0, outward=lambda c: r @ V((0, 1, 0.8)))
    for i, j0, sg in ((None, 0, -1), (None, k, 1)):
        for a_ in range(n):
            quad(m, [rows[a_][j0], rows[a_ + 1][j0], back[a_ + 1][j0], back[a_][j0]], r @ (X * sg), so, "soil")
    quad(m, [rows[n][0], rows[n][k], back[n][k], back[n][0]], rows[n][1] - rows[n - 1][1], so, "soil")
    for _ in range(3):
        p = rng.choice(rows[n - 2])
        tuft(m, rng, p, 0.28, 1)
    for _ in range(5):
        p = rng.choice(back[rng.randint(2, n)])
        twig(m, rng, p, p + r @ V((rng.uniform(-0.05, 0.05), 0.14, -0.05)), 0.006, "#a09484")


def gen_hog_rooting(rng, v):
    """1 the meadow turned up in rolls round a stump, 2 a row of turnips dug out by snouts, each bitten once."""
    m = M()
    if v == 0:
        patch(m, rng, (0, 0, 0), 1.7, 1.35, MUD, 0.02, 0.35, 26)
        for k, (x, y, a) in enumerate(((-0.9, 0.5, 0.4), (-0.3, -0.75, -0.5), (0.75, -0.45, 0.9), (1.05, 0.6, 2.4), (-1.2, -0.45, 1.4))):
            sod(m, rng, (x, y, 0.02), a, rng.uniform(0.32, 0.5), rng.uniform(0.5, 0.75), rng.uniform(2.3, 3.4))
        tube(m, [V((0.1, 0.35, -0.2)), V((0.1, 0.35, 0.25)), V((0.12, 0.36, 0.5))], [0.36, 0.27, 0.25], "bark_oak", sides=11, colfn=bark_col(rng, GW.OAK, 0.6, MOSS, height=4), rfn=GW.flute(rng, 4, 0.1, 0.4, 2), cap1="flat")
        GW.rooted(m, rng, 0.3, 6, 2.6, at=(0.1, 0.35, 0), rise=0.6)
        for _ in range(11):
            p = flat(rng.uniform(0, 6.28)) * rng.uniform(0.4, 1.5)
            R.ball(m, V((p.x, p.y * 0.8, 0.03)), rng.uniform(0.04, 0.1), C("#74624e"), "soil", 0.7, 1)
        prints(m, rng, trail(rng, (0.2, -0.6), (0.3, -1.6), 0.3, 0.12), "hoof", 0.75)
    else:
        z = GF.ridge(m, rng, 0.17, 0.45, 3.0, 14, damage=lambda x, y: 0.22 * max(0, math.sin(x * 3.1 + 1.0)) ** 2)
        patch(m, rng, (0.2, -0.55, 0), 1.3, 0.5, MUD, 0.02, 0.4)
        for x in (-1.25, 1.2):
            GF.turnip(m, rng, (x, 0, 0.17), 0.08)
        for k in range(6):
            x, y = rng.uniform(-1.2, 1.3), rng.uniform(-0.85, -0.4)
            turnip_(m, rng, (x, y, 0.09), 0.085, leaves=3 if k % 2 else 1)
            c = V((x, y - 0.05, 0.13))
        for x, a in ((-0.55, 0.2), (0.6, -0.4)):
            sod(m, rng, (x, 0.35, 0.05), math.pi + a, 0.38, 0.55, 2.8)
        for k in range(9):
            p = V((rng.uniform(-1.4, 1.4), rng.uniform(-0.9, 0.6), 0.03))
            R.ball(m, p, rng.uniform(0.035, 0.08), C("#74624e"), "soil", 0.7, 1)
        prints(m, rng, trail(rng, (-1.2, -0.75), (1.4, -0.8), 0.34, 0.09), "hoof", 0.7)
    grasses(m, rng, rim(rng, 13, 1.7, 0.75, jit=0.1), (0.25, 0.5))
    return m


# ================================================================ ravens


def trinkets(m, rng, at, r=0.25):
    """What a raven thinks beautiful: a spoon, a ring, a key, a child's marble."""
    at = V(at)
    br = lambda f, th, co: C("#a49468")  # noqa: E731
    p = at + flat(1.0) * r * 0.5
    tube(m, [p, p + V((0.12, -0.12, 0.09))], [0.009, 0.007], "metal_brass", sides=4, colfn=br)
    R.ball(m, p + V((0.14, -0.14, 0.105)), 0.03, C("#a49468"), "metal_brass", 0.5, 1)
    c = at + flat(3.4) * r * 0.45 + UP * 0.03
    tube(m, [c + flat(t) * 0.03 for t in [k * math.tau / 8 for k in range(9)]], [0.007] * 9, "metal_brass", sides=4, colfn=br)
    q = at + flat(5) * r * 0.5 + UP * 0.02
    tube(m, [q, q + V((-0.11, -0.05, 0.05))], [0.008, 0.008], "metal_rust", sides=4, colfn=plain(IRON))


def gen_raven_nest(rng, v):
    """1 on a cart wheel somebody once set on a pole for storks, 2 on the last chimney of a house, 3 where the scarecrow's head was."""
    m = M()
    if v == 0:
        pts = pole(m, rng, (0, 0, -0.5), (0.22, 0.05, 3.5), 0.12, BLACK, 9, 5, 0.1)
        top = pts[-1]
        r = rot(0.12, 0.1, 0) @ rot(x=math.pi / 2)
        wheel(m, rng, top + UP * 0.03, r, 0.72, lost=(3,), gap=(4, 6))
        for k in range(4):
            a = k * math.pi / 2 + 0.5
            pole(m, rng, top - UP * 0.65 + flat(a) * 0.08, top + flat(a) * 0.5 - UP * 0.03, 0.035, BLACK, 5, 1, 0)
        nest(m, rng, top + UP * 0.08, 0.62, 0.42, 75)
        g = top + UP * 0.3
        for k in range(3):
            egg(m, g + flat(k * 2.1) * 0.12, 0.055, UP + flat(k) * 0.5)
        trinkets(m, rng, g, 0.45)
        ribbon(m, rng, top + V((0.55, -0.2, 0.2)), 0.7, 0.07, "#6e3a34", 1.0)
        line(m, [top + V((-0.4, -0.35, 0)), top + V((-0.42, -0.37, -0.5))], 0.008)
        headbone(m, rng, top + V((-0.42, -0.35, -0.72)), rot(0.9, 0, 0.3), 0.8, "sheep")
        fl = [(rng.uniform(-0.8, 0.8), rng.uniform(-0.9, 0.5)) for _ in range(5)]
        grasses(m, rng, rim(rng, 9, 0.5), (0.3, 0.6))
    elif v == 1:
        w = 0.62
        for j in range(9):
            z = 0.12 + j * 0.25
            q = w * (1.25 if j < 2 else 1 - 0.02 * j)
            for k in range(4):
                if j == 8 and k in (0,):
                    continue
                r = rot(z=k * math.pi / 2)
                for sx in (-1, 1):
                    if j < 4 and k == 0 and sx * (1 if j % 2 else 1) and z < 0.85 and True:
                        if sx == -1 or sx == 1:
                            pass
                    f = 0.33 if (j + k) % 2 else 0.5
                    x0, x1 = (-q, -q + 2 * q * f) if sx < 0 else (-q + 2 * q * f, q)
                    if k == 0 and z < 0.95:  # the hearth's mouth
                        x0, x1 = (-q, -0.36) if sx < 0 else (0.36, q)
                    stone(m, rng, r @ V(((x0 + x1) / 2, -q + 0.17, z)), ((x1 - x0) / 2 * 1.02, 0.18, 0.135), r=r @ rot(rng.uniform(-0.03, 0.03), 0, rng.uniform(-0.04, 0.04)))
        stone(m, rng, (0, -0.62, 0.98), (0.55, 0.2, 0.11), jit=0.04)
        quad(m, [(-0.42, -0.3, 0), (0.42, -0.3, 0), (0.42, -0.3, 1.0), (-0.42, -0.3, 1.0)], (0, -1, 0), "#14110e", "granite")
        top = V((0, 0, 2.28))
        quad(m, [(-0.5, -0.5, 2.1), (0.5, -0.5, 2.1), (0.5, 0.5, 2.1), (-0.5, 0.5, 2.1)], UP, "#14110e", "granite")
        nest(m, rng, top, 0.6, 0.4, 75)
        for k in range(2):
            egg(m, top + UP * 0.2 + flat(k * 2.4) * 0.12, 0.055, UP + flat(k) * 0.5)
        trinkets(m, rng, top + UP * 0.2, 0.42)
        # the pot hook still hangs, the hearthstone is swept
        patch(m, rng, (0, -1.25, 0), 0.9, 0.65, "#908478", 0.02)
        line(m, [(0.05, -0.42, 0.9), (0.05, -0.42, 0.55), (0.1, -0.42, 0.48), (0.05, -0.42, 0.43), (0.0, -0.42, 0.48)], 0.012, IRON, 4, "metal_rust")
        scatter(m, rng, 10, 0.3, 0, 1.5, 0.9, 0.16)
        GW.ivied(m, rng, [V((0.55, 0.45, 0)), V((0.5, 0.4, 2.1))], 0.35, 14, 0.0, 0.95)
        fl = [(rng.uniform(-1, 1), rng.uniform(-1.5, -0.8)) for _ in range(5)]
        grasses(m, rng, rim(rng, 12, 1.05), (0.3, 0.65))
    else:
        pole(m, rng, (0, 0, -0.4), (0.12, 0.05, 1.95), 0.06, BLACK, 7)
        pole(m, rng, (-0.95, 0.03, 1.5), (1.1, 0.03, 1.66), 0.045, OLD, 6)
        # the coat, still buttoned
        n = 14
        rows = []
        for z, a, b in ((1.72, 0.17, 0.12), (1.58, 0.33, 0.17), (1.3, 0.3, 0.2), (1.0, 0.27, 0.2), (0.72, 0.36, 0.27), (0.45, 0.44, 0.33)):
            rows.append([V((0.09 + math.cos(t) * a * (1 + 0.08 * math.sin(t * 5 + z * 3)), 0.04 + math.sin(t) * b * (1 + 0.08 * math.sin(t * 5 + z * 3)), z + (0.08 * math.sin(t * 4) if z < 0.5 else 0))) for t in [k * math.tau / n for k in range(n + 1)]])
        drape(m, rng, rows, "#7c7a74", out=lambda c: V((c.x - 0.09, c.y - 0.04, 0)), skip=lambda i, j: j == 4 and i in (4, 9, 10))
        for sx, a, b in ((-1, (-0.2, 0.03, 1.57), (-0.82, 0.03, 1.52)), (1, (0.35, 0.03, 1.6), (0.98, 0.03, 1.65))):
            a, b = V(a), V(b)
            sl = [[a.lerp(b, t) + V((0, math.cos(u), math.sin(u))) * (0.13 + 0.05 * t) - UP * (0.12 * t + (0.16 * t if math.sin(u) < -0.5 else 0)) for u in [k * math.tau / 8 for k in range(9)]] for t in (0, 0.35, 0.7, 1.0)]
            drape(m, rng, sl, "#76746e", out=lambda c, a=a, b=b: V((0, c.y - 0.03, c.z - a.lerp(b, 0.5).z + 0.06)))
            for _ in range(7):
                twig(m, rng, b - UP * 0.1, b + V((sx * rng.uniform(0.15, 0.32), rng.uniform(-0.12, 0.12), rng.uniform(-0.3, -0.02))), 0.009, "#a09c80")
        for k in range(3):
            R.ball(m, (0.09, -0.17 - 0.02 * (k == 0), 1.36 - k * 0.17), 0.018, C("#a49468"), "metal_brass", 1, 1)
        top = V((0.11, 0.04, 1.8))
        nest(m, rng, top, 0.42, 0.34, 60)
        for k in range(3):
            egg(m, top + UP * 0.2 + flat(k * 2.1) * 0.09, 0.05, UP + flat(k) * 0.5)
        for a in (4.4, 5.0):  # two buttons it chose for itself look out in front
            R.ball(m, top + flat(a) * 0.43 + UP * 0.17, 0.035, C("#1c1a18"), "detail", 1, 1)
        for k in range(6):
            twig(m, rng, (0.05, 0, 0.5), V((0.05, 0, 0.2)) + flat(k) * 0.15, 0.01, "#a09c80")
        fl = [(rng.uniform(-0.8, 0.8), rng.uniform(-0.8, 0.4)) for _ in range(5)]
        grasses(m, rng, rim(rng, 9, 0.5), (0.35, 0.7))
    for x, y in fl:
        feather(m, rng, (x, y, 0.04), ln=0.32)
    return m


def gen_raven_post(rng, v):
    """1 a finger post without a word left on it, every arm worn by claws; 2 a gatepost where they bring what they find: small bones on strings, a spoon, a child's shoe."""
    m = M()
    if v == 0:
        pole(m, rng, (0, 0, -0.4), (0.28, 0.05, 2.75), 0.1, BLACK, 8, 4, 0.05)
        for z, a, ln in ((2.35, 0.15, 1.05), (2.02, 2.7, 0.95), (1.7, -0.9, 0.8)):
            d = flat(a, -0.08 if a < 1 else 0.03)
            p = V((0.09 * z / 1.0 * 0.9, 0.04, z)) - d * 0.12
            q = p + d * ln
            n = V((-d.y, d.x, 0))
            board(m, rng, p, q, 0.19, 0.035, n, "#aca290", segs=2, bow=0.02, jag=0.12, moss=0.25)
        top = V((0.28, 0.05, 2.75))
        headbone(m, rng, top + V((0.0, 0.03, 0.0)), rot(0.05, 0.1, 0.5), 0.9, "horse")
        for k in range(10):  # white streaks below
            x = rng.uniform(-0.08, 0.1)
            z = rng.uniform(1.2, 2.5)
            c = 0.1 * z / 1.0 * 0.95
            line(m, [(c + x, -0.075, z), (c + x - 0.03, -0.09, z - rng.uniform(0.15, 0.4))], 0.009, "#c8c8bc", 3)
        for k in range(5):
            feather(m, rng, (rng.uniform(-0.6, 0.8), rng.uniform(-0.7, 0.3), 0.04), ln=0.3)
        bones(m, rng, 4, 0.2, -0.45, 0.4, 0.25, (0.008, 0.013), (0.1, 0.22), 0.03)
        ribbon(m, rng, (0.95, 0.1, 2.2), 0.55, 0.06, "#54504a", 1.2)
    else:
        for x, h, t in ((0, 1.55, 0.1), (1.5, 1.2, -0.12)):
            pole(m, rng, (x, 0, -0.4), (x + t, 0.03, h), 0.12, BLACK, 9, 3)
        board(m, rng, (-0.45, 0, 1.6), (2.1, 0.04, 1.27), 0.12, 0.1, UP, OLD, jag=0.25)
        board(m, rng, (0.0, -0.1, 1.05), (0.9, -0.15, 0.62), 0.1, 0.03, Y, OLD, jag=0.3)
        for k in range(7):
            x = -0.3 + k * 0.34
            z = 1.52 - 0.13 * (x + 0.45)
            ln = rng.uniform(0.25, 0.55)
            e = V((x + 0.03, -0.02, z - ln))
            line(m, [(x, -0.02, z), e], 0.005, HEMP, 3)
            if k in (0, 4):
                headbone(m, rng, e - UP * 0.13, rot(1.1, 0, rng.uniform(-0.4, 0.4)), 0.55, "hound")
            elif k == 2:
                boot(m, rng, e - UP * 0.1, 0.4, 0.5, r=rot(0.6, 0, 0.5))
            elif k == 5:
                tube(m, [e, e - UP * 0.13], [0.006, 0.005], "metal_brass", sides=4, colfn=plain("#a49468"))
                R.ball(m, e - UP * 0.15, 0.028, C("#a49468"), "metal_brass", 1.3, 1)
            else:
                for q in range(2):
                    bone(m, rng, e + V((0.015 * q, 0, 0)), e + V((0.03 * q - 0.02, 0, -0.2)), 0.009)
        for k in range(6):
            feather(m, rng, (rng.uniform(-0.4, 1.8), rng.uniform(-0.6, 0.3), 0.04), ln=0.3)
        feather(m, rng, (0.12, 0.0, 1.55), V((0.3, -0.1, 1)), 0.35, face=-Y)
        feather(m, rng, (0.08, 0.02, 1.55), V((-0.2, -0.1, 1)), 0.32, face=-Y)
    grasses(m, rng, rim(rng, 8, 0.45) + (rim(rng, 5, 0.4, c=(1.5, 0)) if v else []), (0.3, 0.6))
    return m


def gen_raven_tree(rng, v):
    """The roost: a dead elm split by lightning, four nests in it, rags and white streaks; below, everything they have dropped in a hundred years."""
    m = M()
    pts = GW.stem(rng, 4.6, 0.1, 0.08, 0.05, 7)
    GW.trunk(m, rng, pts, 0.46, 0.24, "bark_dead", "#8c867e", 11, 4, 0.12, 0.7, 7, 2.4, 0.5)
    tips, nests = [], []
    for a, z, ln, up in ((0.3, 0.97, 2.6, 0.75), (2.5, 0.95, 2.4, 0.9), (4.3, 0.85, 2.1, 0.55), (5.5, 0.72, 1.8, 0.35), (1.5, 0.62, 1.5, 0.3)):
        p, d = point_on(pts, z)
        bp = GW.grow(m, rng, p, flat(a, up).normalized(), ln, 0.17, 2, "bark_dead", "#8c867e", tips, up=0.12, wob=0.16)
        nests.append((bp[-1], a))
    GW.twigged(m, rng, tips, (0.5, 0.85), 0.35)
    top = pts[-1]
    tube(m, [top - UP * 0.1, top + V((0.05, 0, 0.5)), top + V((0.02, 0.05, 1.1))], [0.24, 0.15, 0.03], "bark_dead", sides=8, colfn=plain("#5a5048"), cap1="point", rng=rng)
    for (p, a), r in zip(nests[:4], (0.52, 0.42, 0.46, 0.34)):
        nest(m, rng, p + UP * 0.02, r, r * 0.7, 40)
        egg(m, p + UP * r * 0.35, 0.05)
    for p, d in tips[::4]:
        ribbon(m, rng, p, rng.uniform(0.5, 0.9), 0.07, rng.choice(["#6e3a34", "#5c5a54", "#76706a"]), 1.3)
    p, _ = point_on(pts, 0.55)
    line(m, [nests[3][0], nests[3][0] - UP * 0.7], 0.008)
    headbone(m, rng, nests[3][0] - UP * 0.95, rot(0.9, 0, 0.4), 0.9, "sheep", curl=1.0)
    bones(m, rng, 9, 0.2, -0.9, 1.1, 0.5, (0.01, 0.02), (0.15, 0.35), 0.04)
    for k in range(9):
        q = flat(rng.uniform(0, 6.28)) * rng.uniform(0.8, 1.9)
        feather(m, rng, (q.x, q.y, 0.04), ln=0.34)
    patch(m, rng, (0.1, -0.5, 0), 1.7, 1.3, "#887a6a", 0.02, 0.3)
    grasses(m, rng, rim(rng, 12, 1.6), (0.3, 0.6))
    return m


# ================================================================ hares and the fog fox


def burrow(m, rng, at, n, r=0.24, spill=True, col=MUD):
    """The mouth of a burrow in a bank: a rolled lip, darkness, a fan of thrown-out earth."""
    n, at, s = V(n).normalized(), V(at), rng.uniform(0, 9)
    if spill:
        p, _ = L.hit(m, at + V((n.x, n.y, 0)).normalized() * 3, -V((n.x, n.y, 0)).normalized())
        at = (p or at) + n * 0.03
    c = C(col)
    I.lathe(m, at - n * 0.03, [(r * 1.75, -0.1), (r * 1.35, 0.05), (r * 1.08, 0.09), (r * 0.92, 0.04)], lambda co, nn: mulc(c, 0.75 + 0.6 * nz(co, 6, s)), "soil", n=13, axis=n, bump=0.12, seed=s)
    I.lathe(m, at - n * 0.03, [(r * 1.0, 0.055), (0, 0.055)], lambda co, nn: C("#0d0a08"), "soil", n=13, axis=n)
    if spill:
        o = V((n.x, n.y, 0)).normalized()
        q = at + o * r * 1.7
        dome(m, rng, (q.x, q.y, -0.04), (r * 1.6, r * 1.9, max(0.12, at.z * 0.5)), earthy(rng, col), sub=2, wob=0.2)
    return at


def gen_hareform(rng, v):
    """1 a form pressed into the long grass, still warm; 2 under a tilted slab, a door of bent barley before it."""
    m = M()
    if v == 0:
        patch(m, rng, (0, 0, 0), 0.5, 0.36, "#8c8060", 0.015, 0.1, 18, "straw")
        for k in range(26):
            a = k * 2.4
            r = rng.uniform(0.42, 0.85)
            p = flat(a) * r
            d = (flat(a) * rng.uniform(0.25, 0.7) + UP).normalized()
            h = rng.uniform(0.45, 0.75) if math.sin(a) > -0.5 else rng.uniform(0.25, 0.4)
            blade_card(m, p - UP * 0.04, d, UP.cross(flat(a)), h, h * 0.9, "grass_tall", leafc(rng.choice(["grass", "deep", "grass"]), rng), normal=UP * 0.8 + d * 0.3, segs=2, ao_tip=0.5, sag=flat(a) * 0.4 - UP * 0.25)
        wool(m, rng, (0.15, 0.05, 0.05), 0.07, 3, "#54504c")
        for k in range(9):
            R.ball(m, flat(rng.uniform(4, 5.4)) * rng.uniform(0.45, 0.7) + UP * 0.02, 0.013, C("#4c4030"), "detail", 1, 0)
        GF.turnip(m, rng, (0.62, -0.42, 0.05), 0.05)
    else:
        boulder(m, rng, (0.75, 0.55, 0.16), (0.05, 0.15, 0.42), 0.8, 3, tint=STONE, sink=0.0, turn=False)
        boulder(m, rng, (0.28, 0.25, 0.34), (-0.6, 0.3, 0), 0.5, 2, tint=STONE)
        boulder(m, rng, (0.3, 0.25, 0.3), (0.62, 0.35, 0), 0.5, 2, tint=STONE)
        dome(m, rng, (0.0, 0.6, -0.05), (0.9, 0.42, 0.5), lambda co, n: mixc(C("#54453a"), C(TURF, 1.1), smooth01(n.z * 1.5)), sub=2)
        patch(m, rng, (0, -0.1, 0), 0.62, 0.5, "#8c8060", 0.015, 0.1, 18, "straw")
        for k in range(8):
            x = -0.55 + k * 0.16
            card(m, (x, -0.45, -0.03), (0.35, 0.25, 1), X, 0.55, 0.42, "barley", leafc("barley", rng), normal=UP - Y * 0.4, segs=2, sag=(0.4, 0.1, -0.3))
        grasses(m, rng, [(-0.4, 0.75, 0.38), (0.3, 0.7, 0.38), (0, 0.9, 0.2)] + rim(rng, 7, 0.95), (0.25, 0.45))
    return m


def gen_fox_earth(rng, v):
    """1 under the roots of a felled thorn: goose feathers, a white glove; 2 beneath the boundary stone, a child's things laid out in a row before the door. The fog's own small light stands in each."""
    m = M()
    h = (lambda x, y: 1.0 * (1 - smooth01((math.hypot(x / 1.3, y) - 0.25) / 1.5)) * smooth01((y + 1.05) * 1.6 + 0.3 * abs(x))) if v == 0 else (lambda x, y: 0.75 * (1 - smooth01((math.hypot(x / 1.2, y) - 0.3) / 1.3)))  # noqa: E731
    land(m, rng, h, 2.0, 10, 30, lambda x, y: 0.95 if y < -0.3 and abs(x) < 1.0 else 0.15, 15, (0.22, 0.45), at=(0, 0.3))
    if v == 0:
        tube(m, [V((0.15, 0.45, 0.6)), V((0.14, 0.44, 1.1)), V((0.17, 0.44, 1.32))], [0.4, 0.27, 0.25], "bark_thorn", sides=11, colfn=bark_col(rng, "#8a8076", 0.6, MOSS, height=5), rfn=GW.flute(rng, 4, 0.12, 0.4, 2), cap1="flat")
        for k, (a, ln) in enumerate(((3.9, 1.3), (4.5, 1.05), (5.1, 1.2), (5.7, 1.4), (0.3, 1.2), (2.6, 1.3), (1.5, 1.0))):
            o = flat(a)
            q = [V((0.15, 0.45, 0.95)) + o * 0.2]
            for t in (0.3, 0.55, 0.8, 1.0):
                p = V((0.15, 0.45, 0)) + o * (0.2 + ln * t) + flat(a + 1.57) * 0.12 * math.sin(t * 5 + k)
                q.append(V((p.x, p.y, max(-0.05, h(p.x, p.y - 0.3)) + 0.1 * (1 - t))))
            limb(m, rng, q, 0.1, 0.03, "bark_thorn", "#80766c", 6)
        q0 = burrow(m, rng, (-0.32, -0.62, 0.32), (0, -1, 0.35), 0.27)
        burrow(m, rng, (0.75, -0.42, 0.42), (0.35, -1, 0.4), 0.19)
        gleam(m, q0 + V((0.02, -0.07, 0.02)), 0.032)
        for _ in range(12):
            feather(m, rng, (rng.uniform(-1.1, 0.9), rng.uniform(-1.8, -0.9), rng.uniform(0.04, 0.12)), ln=rng.uniform(0.16, 0.3), col="#c8c8bc")
        for k in range(5):  # the glove
            f = V((0.55, -1.35, 0.05))
            tube(m, [f, f + flat(4.0 + k * 0.32) * (0.13 if k else 0.09) + UP * 0.02], [0.02, 0.011], "homespun", sides=5, colfn=plain("#d0ccc0"), cap1="flat", cap_mat="homespun")
        tube(m, [V((0.6, -1.22, 0.05)), V((0.55, -1.38, 0.05))], [0.045, 0.042], "homespun", sides=7, colfn=plain("#d0ccc0"), cap0="flat", cap_mat="homespun")
        bones(m, rng, 4, -0.7, -1.4, 0.4, 0.25, (0.008, 0.013), (0.1, 0.22), 0.04)
    else:
        mega(m, rng, (0.1, 0.3, 0.35), 0.42, 0.2, 1.75, rot(-0.12, 0.2, 0.1), 0.6, "sheaf")
        boulder(m, rng, (0.4, 0.3, 0.3), (-0.75, 0.15, 0.3), 0.7, 2, tint=STONE)
        q0 = burrow(m, rng, (0.0, -0.55, 0.3), (0.05, -1, 0.4), 0.27)
        gleam(m, q0 + V((0.02, -0.07, 0.02)), 0.032)
        y = -1.45
        doll(m, rng, (-0.75, y, 0.03), rot(z=0.1) @ rot(x=-1.5), 0.8, "#7c6e6c")
        boot(m, rng, (-0.4, y + 0.05, 0.02), 0.15, 0.62, "#6c4c3c")
        R.ball(m, (-0.12, y, 0.07), 0.065, C("#6e4a40"), "detail", 1, 2)
        wheel(m, rng, (0.15, y, 0.04), rot(x=1.5), 0.1, 10, 4)
        tube(m, [V((0.45, y - 0.08, 0.03)), V((0.45, y + 0.1, 0.04))], [0.009, 0.007], "detail", sides=4, colfn=plain("#988c74"))
        R.ball(m, (0.45, y - 0.11, 0.035), 0.028, C("#988c74"), "detail", 0.5, 1)
        for k in range(5):
            feather(m, rng, (rng.uniform(-0.9, 1.1), rng.uniform(-1.3, -0.95), 0.05), ln=0.2, col="#b8b8b0")
        prints(m, rng, [(-0.75 + k * 0.3, y - 0.32 + 0.05 * (k % 2), 1.57) for k in range(5)], s=0.7, z=0.02)
        patch(m, rng, (-0.1, y, 0), 1.1, 0.5, MUD, 0.014, 0.2)
    grasses(m, rng, rim(rng, 9, 1.95, 1, (0, 0.4), -0.4, 3.5, 0.06), (0.3, 0.55))
    return m


# ================================================================ sheep and goats


def hurdle(m, rng, at, yaw=0.0, w=1.3, h=1.05, lean=0.0, gone=()):
    """A split-wood sheep hurdle."""
    s = M()
    for x in (-w / 2, w / 2):
        pole(s, rng, (x, 0, -0.12), (x, 0, h), 0.035, BLACK, 6, 1, 0)
    for k in range(5):
        if k in gone:
            continue
        z = 0.14 + k * (h - 0.25) / 4
        board(s, rng, (-w / 2 - 0.04, 0, z), (w / 2 + 0.04, 0, z + rng.uniform(-0.03, 0.03)), 0.07, 0.03, Y, OLD)
    board(s, rng, (-w / 2, -0.03, 0.1), (0, -0.03, h - 0.08), 0.06, 0.025, Y, OLD)
    board(s, rng, (w / 2, -0.03, 0.1), (0, -0.03, h - 0.08), 0.06, 0.025, Y, OLD)
    into(m, s, at, rot(z=yaw) @ rot(x=lean))


def bell(m, at, r=0.09, col="#7c6a50", axis=UP, mat="metal_brass"):
    c = C(col)
    I.lathe(m, at, [(r * 0.75, -r * 1.55), (r, -r * 1.6), (r * 0.82, -r * 0.9), (r * 0.66, -r * 0.35), (r * 0.42, -r * 0.05), (0, 0)], lambda co, n: mulc(c, 0.7 + 0.35 * nz(co / r, 1.5) + 0.2 * n.z), mat, n=12, axis=axis)
    I.lathe(m, at, [(0, -r * 0.7), (r * 0.74, -r * 1.5)], lambda co, n: C("#15110d"), mat, n=12, axis=axis)


def gen_sheepfold(rng, v):
    """1 a round fold on the hill, its hurdle still tied shut although the wall behind has fallen; 2 a corner with a turf roof where the shepherd slept, crook by the door."""
    m = M()
    if v == 0:
        R0 = 2.75
        pts = [flat(-math.pi / 2 + 0.24 + k * (math.tau - 0.48) / 26) * R0 * (1 + 0.04 * math.sin(k)) for k in range(27)]
        ln = R0 * (math.tau - 0.48)
        gap = ln * 0.62
        top = lambda d: 1.15 + 0.08 * math.sin(d * 1.7) - 0.95 * math.exp(-((d - gap) / 0.75) ** 4)  # noqa: E731
        drywall(m, rng, pts, top, 0.27, 0.2)
        patch(m, rng, (0, 0, 0), 2.4, 2.4, "#80725f", 0.015, 0.06, 26)
        g, _ = point_on(pts, 0.62)
        o = V((g.x, g.y, 0)).normalized()
        q = g + o * 0.75
        scatter(m, rng, 16, q.x, q.y, 0.75, 0.6, 0.17)
        hurdle(m, rng, (0, -R0 + 0.02, 0), 0.04, 1.35)
        for x in (-0.68, 0.7):
            lash(m, (x, -R0 + 0.02, 0.8), UP, 0.05, 2)
        pole(m, rng, (0.9, 0.5, -0.3), (0.95, 0.5, 1.5), 0.055, BLACK, 7)
        pole(m, rng, (0.93, 0.5, 1.42), (0.62, 0.45, 1.5), 0.03, BLACK, 5, 1, 0)
        line(m, [(0.64, 0.45, 1.49), (0.64, 0.45, 1.38)], 0.008)
        bell(m, (0.64, 0.45, 1.39), 0.085)
        for c, hf in (((-1.0, 0.7, 0.13), (0.6, 0.25, 0.14)),):
            stone(m, rng, c, hf, 0.3, jit=0.05)
        for k in range(7):
            p, _ = point_on(pts, rng.uniform(0.05, 0.95))
            wool(m, rng, p * 0.93 + UP * rng.uniform(0.5, 0.95), 0.1, 4)
        fleece(m, rng, (-0.55, -0.7, 0), (0.42, 0.3, 0.2), tufts=9)
        prints(m, rng, trail(rng, (0.1, -2.1), (0.4, 0.8), 0.32, 0.1), "hoof", 0.6)
        grasses(m, rng, rim(rng, 24, 3.15, jit=0.03), (0.3, 0.6))
        grasses(m, rng, rim(rng, 6, 1.9), (0.2, 0.35))
    else:
        drywall(m, rng, [(-2.4, -1.6), (-2.4, 1.3), (1.9, 1.3)], lambda d: 1.25 + 0.1 * math.sin(d * 2) - (0.75 * smooth01((d - 6.2) / 0.9) if d > 6.2 else 0), 0.27, 0.2)
        scatter(m, rng, 9, 2.2, 1.0, 0.6, 0.6, 0.16)
        for x in (-2.0, 0.1):  # the roof: poles, boards, turf
            pole(m, rng, (x, -0.4, -0.3), (x + 0.05, -0.4, 1.75), 0.07, BLACK, 7, 2)
        pole(m, rng, (-2.5, -0.42, 1.75), (0.6, -0.4, 1.66), 0.065, BLACK, 7, 3)
        for k in range(5):
            x = -2.4 + k * 0.7
            pole(m, rng, (x, -0.8, 1.72), (x, 1.5, 1.33), 0.045, BLACK, 5, 1)
        n, k_ = 8, 5
        sd = rng.uniform(0, 50)
        gr, so = C(TURF, 1.15), C("#6a5844")
        f = lambda i, j, up: V((-2.65 + 3.4 * i / n, -0.95 + 2.6 * j / k_, 1.84 - 0.42 * j / k_ + up + 0.1 * nz((i * 0.6, j * 0.6, 0), 1, sd) - 0.14 * math.sin(math.pi * i / n) * (1 - abs(2 * j / k_ - 1))))  # noqa: E731
        up_, lo_ = [[f(i, j, 0.14) for i in range(n + 1)] for j in range(k_ + 1)], [[f(i, j, -0.06) for i in range(n + 1)] for j in range(k_ + 1)]
        sheet(m, up_, "soil", lambda co, t: mixc(so, gr, 0.85 + 0.5 * nz(co, 3)), 1.2, outward=lambda c: UP)
        sheet(m, lo_, "planks", lambda co, t: mulc(C(BLACK), 0.6), 1.2, outward=lambda c: -UP)
        edge = [(up_[0], lo_[0], -Y), (up_[-1], lo_[-1], Y), ([r[0] for r in up_], [r[0] for r in lo_], -X), ([r[-1] for r in up_], [r[-1] for r in lo_], X)]
        for a, b, nn in edge:
            for q in range(len(a) - 1):
                quad(m, [a[q], a[q + 1], b[q + 1], b[q]], nn, lambda p, _n: mulc(so, 0.75 + 0.5 * nz(p, 4)), "soil")
        for _ in range(26):
            p = rng.choice(rng.choice(up_))
            tuft(m, rng, p, rng.uniform(0.2, 0.42), 1, tone=rng.choice(["grass", "deep"]))
        patch(m, rng, (-1.0, 0.2, 0), 1.5, 1.0, "#80725f", 0.015, 0.1)
        blanket(m, rng, (-1.75, 0.55, 0.02), 0.05, 0.75, 1.5, "#7a7870")
        for k in range(8):  # the hay rack
            x = 0.55 + k * 0.15
            pole(m, rng, (x, 0.95, 0.55), (x, 0.55, 1.15), 0.014, OLD, 4, 1, 0)
        for y, z in ((0.96, 0.53), (0.55, 1.16)):
            pole(m, rng, (0.45, y, z), (1.75, y, z), 0.03, OLD, 5, 1, 0)
        for k in range(7):
            blade_card(m, (0.65 + k * 0.15, 0.85, 0.7), (rng.uniform(-0.3, 0.3), -0.2, 1), X, 0.45, 0.4, "grass_tall", leafc("straw", rng), normal=UP - Y, segs=1)
        ck = [V((0.32, -0.5, 0.0)), V((0.3, -0.45, 0.8)), V((0.28, -0.42, 1.55))] + [V((0.28 - 0.1 + 0.1 * math.cos(t), -0.42, 1.55 + 0.13 * math.sin(t))) for t in (0.7, 1.4, 2.2, 3.0, 3.8)]
        tube(m, ck, [0.017] * 8, "bark_dead", sides=5, colfn=plain("#a89a84"))
        for k in range(4):
            wool(m, rng, (-2.2 + rng.uniform(0, 3.5), 1.02, rng.uniform(0.6, 1.1)), 0.1, 4)
        grasses(m, rng, [(x, 1.7) for x in np.linspace(-2.5, 2.0, 9)] + [(-2.8, y) for y in np.linspace(-1.6, 1.5, 6)] + [(0.7, -0.6), (1.9, 0.2), (-2.2, -1.9)], (0.3, 0.6))
    return m


def shears(m, at, r=ID, k=1.0):
    s = M()
    for sx in (-1, 1):
        tube(s, [(sx * 0.02, 0.19, 0.01), (sx * 0.045, 0.1, 0.01), (sx * 0.02, 0.0, 0.01)], [0.009] * 3, "metal_rust", sides=4, colfn=plain(IRON))
        quad(s, [(sx * 0.03, 0, 0.012), (sx * 0.004, 0, 0.012), (-sx * 0.004, -0.2, 0.012), (sx * 0.018, -0.12, 0.012)], UP, "#8a8884", "metal_rust")
    tube(s, [(0.02 * math.cos(t), 0.19 + 0.03 * math.sin(t), 0.01) for t in (0, 0.8, 1.6, 2.4, 3.14)], [0.009] * 5, "metal_rust", sides=4, colfn=plain(IRON))
    into(m, s, at, r, k)


def gen_sheep_wool(rng, v):
    """1 a whole fleece left hanging in the thorns, the sheep walked on without it; 2 the shearing nobody finished: a stool, shears, fleeces rolled and one half off."""
    m = M()
    if v == 0:
        tops = []
        for a, b in (((-1.0, 0.25, 0), (-0.1, -0.1, 1.15)), ((0.95, 0.3, 0), (0.05, 0.05, 1.25)), ((0.3, 0.7, 0), (-0.5, 0.1, 1.0)), ((-0.5, 0.6, 0), (0.7, -0.15, 0.95)), ((-0.1, 0.5, 0), (0.25, -0.5, 0.85)), ((0.6, 0.55, 0), (1.35, -0.2, 0.55))):
            tops.append(briar(m, rng, a, b, 0.7, 0.026, 7, 9))
        g = []
        for j in range(8):
            t = j / 7
            g.append([V(((i / 7 - 0.5) * (1.35 - 0.35 * abs(2 * t - 1) ** 2) * (1 + 0.12 * nz((i, j, 0), 0.9)), -0.42 + 0.75 * t + 0.05 * nz((i, j, 3), 0.8), 1.12 - 0.85 * abs(t - 0.45) ** 1.25 * 1.3 - 0.4 * (abs(i / 7 - 0.5) * 2) ** 2.2 + 0.1 * nz((i, j, 7), 0.8))) for i in range(8)])
        c = C("#88826f")
        sheet(m, g, "detail", lambda co, t: mulc(c, 0.7 + 0.8 * nz(co, 6)), 0.6, outward=lambda q: UP, back=mulc(c, 0.4), skip=lambda i, j: (i, j) in ((0, 0), (6, 6), (0, 6)))
        for j in range(8):
            for i in range(8):
                p = g[j][i]
                if rng.random() < 0.7 and 0 < i < 7:
                    o = (UP * 0.4 + V((p.x, p.y, 0))).normalized()
                    r = rng.uniform(0.07, 0.13)
                    R.ball(m, p - o * r * 0.3, r, mulc(c, rng.uniform(0.8, 1.05)), "detail", 0.55, 1 if r < 0.1 else 2)
        for k in range(5):
            twig(m, rng, rng.choice(rng.choice(g)), rng.choice(rng.choice(g)) + UP * 0.08, 0.008)
        prints(m, rng, trail(rng, (0.1, -0.3), (0.5, -1.7), 0.3, 0.1), "hoof", 0.6, 0.02)
        patch(m, rng, (0.2, -0.75, 0), 0.7, 0.9, MUD, 0.012, 0.3)
        grasses(m, rng, rim(rng, 9, 1.1, 0.7, (0, 0.3), -0.3, 3.4), (0.3, 0.6))
    else:
        patch(m, rng, (0, 0, 0), 1.35, 1.1, "#80725f", 0.015, 0.2)
        fleece(m, rng, (0.45, 0.2, 0.0), (0.7, 0.5, 0.18), tufts=22)
        for x, y, z in ((-0.75, 0.55, 0.0), (-0.35, 0.68, 0.0), (-0.55, 0.6, 0.3)):
            fleece(m, rng, (x, y, z + 0.02), (0.27, 0.22, 0.33), "#7c7666", tufts=7)
            line(m, [(x + math.cos(t) * 0.27, y + math.sin(t) * 0.23, z + 0.17) for t in [k * math.tau / 9 for k in range(10)]], 0.011)
        I.lathe(m, (-0.25, -0.25, 0.36), [(0, 0), (0.17, 0), (0.175, 0.04), (0, 0.045)], wood(rng, "#a49680"), "planks", n=11)
        for k in range(3):
            o = flat(k * 2.1 + 0.4)
            pole(m, rng, V((-0.25, -0.25, 0.37)) + o * 0.09, V((-0.25, -0.25, 0)) + o * 0.2, 0.02, OLD, 5, 1, 0)
        shears(m, (0.25, -0.35, 0.03), rot(z=0.7), 1.5)
        hurdle(m, rng, (-0.2, 1.05, 0), 0.05, 1.7, 1.0, 0.08, gone=(3,))
        line(m, [(-0.95, 1.0, 0.75), (-1.0, 0.85, 0.5), (-0.98, 0.8, 0.2)], 0.012)
        for k in range(8):
            wool(m, rng, flat(rng.uniform(0, 6.28)) * rng.uniform(0.6, 1.4) + UP * 0.04, 0.09, 4)
        grasses(m, rng, rim(rng, 13, 1.4, 0.85), (0.25, 0.5))
    return m


def gen_goat_rock(rng, v):
    """The witches' goat stands up there against the sky: ledges polished by hooves, a thorn that grew sideways, cabbages somebody still brings."""
    m = M()
    z = 0.0
    tops = []
    for k, (x, y, sx, sy, sz) in enumerate(((0, 0.2, 2.1, 1.6, 0.8), (0.55, 0.5, 1.45, 1.15, 0.85), (0.95, 0.65, 0.95, 0.85, 0.95), (0.55, 0.75, 0.62, 0.6, 0.8))):
        boulder(m, rng, (sx, sy, sz), (x, y, z), 0.35 + 0.1 * (3 - k), 3, tint=STONE, cuts=7, turn=False, sink=0.12, stain=lambda co, n, z=z, sz=sz: (C("#c8c2b0"), 0.55 * smooth01((n.z - 0.75) * 5)))
        z += sz * 1.08
        tops.append(z)
    top, _ = L.hit(m, (0.6, 0.7, 9), (0, 0, -1))
    pts = [top + V(p) for p in ((0.25, 0.15, -0.35), (0.3, 0.1, 0.25), (0.7, 0.0, 0.6), (1.2, -0.05, 0.75), (1.65, 0.1, 1.05))]
    limb(m, rng, pts, 0.11, 0.035, "bark_thorn", "#8a8076", 7)
    tips = []
    for f, a in ((0.55, 0.9), (0.7, -0.6), (0.85, 0.5), (0.99, 0.0)):
        p, d = point_on(pts, f)
        GW.grow(m, rng, p, (d + flat(a) * 0.5 + UP * 0.5).normalized(), 0.6, 0.032, 1, "bark_thorn", "#8a8076", tips)
    GW.twigged(m, rng, tips, (0.4, 0.6), 0.9)
    GW.leafmass(m, rng, [(pts[-1] + UP * 0.1, 0.5, 0.25), (pts[3] + UP * 0.35, 0.4, 0.2)], "hawthorn", tones(rng, "thorn", "deep"), (0.35, 0.5), 1.2)
    p, _ = point_on(pts, 0.7)
    line(m, [p, p - UP * 0.35], 0.008)
    bell(m, p - UP * 0.34, 0.09)
    ribbon(m, rng, pts[-1], 0.6, 0.06, "#6e3a34", 1.1)
    # a shed horn, cabbages laid at the foot, candles
    for q, r_ in (((-0.6, -1.65, 0.12), 0.15), ((-0.25, -1.8, 0.1), 0.13)):
        s = M()
        GF.cabbage(s, rng, (0, 0, 0), r_)
        into(m, s, (q[0], q[1], 0))
    hp = [V((0.45, -1.7, 0.05)) + V((0.42 * t, -0.18 * math.sin(t * 3), 0.05 + 0.18 * math.sin(t * 2.6))) for t in [k / 7 for k in range(8)]]
    tube(m, hp, [0.05 * (1 - 0.9 * k / 7) for k in range(8)], "gloss_horn", sides=6, colfn=lambda f, th, co: mulc(C("#5c5448"), 0.75 + 0.4 * (math.sin(f * 50) > 0)), cap0="flat", cap_mat="gloss_horn")
    for a in (4.1, 5.4, 0.2, 2.7):
        boulder(m, rng, (0.35, 0.3, 0.3), flat(a) * 2.1, 0.6, 1, tint=STONE)
    grasses(m, rng, rim(rng, 16, 2.1, 0.85, (0, 0.15)), (0.3, 0.6))
    return m


# ================================================================ gourd crawlers and mandrakes


def gourdling(m, rng, at, r, col, legs=6, curled=False, open_=False, sides=30, axis=None):
    """A wart-ribbed gourd on root legs; open_ = split into a toothed mouth towards -Y."""
    at = V(at)
    s = M()
    GF.pumpkin(s, rng, (0, 0, 0), r, col, 0.85, 10, 0.05, sides=sides, rings=10, hole=(math.pi * 1.5, 1.5, 0.85, 0.42) if open_ else None, flesh="#6c5048")
    if open_:
        for sg in (-1, 1):
            for k in range(7):
                a = -math.pi / 2 + (k - 3) * 0.2
                b = flat(a) * r * 0.93 + UP * (r * 0.83 + sg * r * 0.33 * (1 - ((k - 3) / 4) ** 2) + 0.0)
                tube(s, [b, b + flat(a) * r * 0.1 - UP * sg * r * 0.24], [r * 0.06, 0.002], "bone", sides=4, colfn=plain("#c8bea0"))
    for _ in range(9):
        a, z = rng.uniform(0, 6.28), rng.uniform(0.3, 1.35)
        q = math.sqrt(max(0.05, 1 - (z - 0.8) ** 2))
        if open_ and abs((a - 1.5 * math.pi + math.pi) % math.tau - math.pi) < 1.0:
            continue
        R.ball(s, flat(a) * r * 0.9 * q + UP * z * r, r * rng.uniform(0.05, 0.09), mulc(C(col), 0.9), "rind", 0.8, 1)
    for k in range(legs):
        a = k * math.tau / legs + 0.4
        o = flat(a)
        p = o * r * 0.55 + UP * r * 0.3
        q = [p, p + o * r * 0.6 + UP * r * 0.35, p + o * r * 1.0 - UP * r * 0.05, p + o * r * 1.25 - UP * r * 0.55] if not curled else [p - UP * r * 0.1, p + o * r * 0.35 - UP * r * 0.35, p + o * r * 0.05 - UP * r * 0.75, p - o * r * 0.4 - UP * r * 0.7]
        limb(s, rng, q, r * 0.11, r * 0.02, "bark_dead", "#a09078", 5)
    into(m, s, at, axis or ID)


def gen_gourd_nest(rng, v):
    """The gourd crawlers' clutch. 1 five in a bed of roots, one has hatched; 2 the old one asleep with its mouth a little open, what it ate before it; 3 three hang from a bean frame, legs folded, waiting."""
    m = M()
    if v == 0:
        patch(m, rng, (0, 0, 0), 1.25, 1.1, MUD, 0.02)
        for k in range(22):
            a = rng.uniform(0, 6.28)
            d = rng.uniform(0.5, 0.9)
            r = rng.uniform(0.62, 0.85)
            z = rng.uniform(0.05, 0.28)
            limb(m, rng, [flat(a + d * t) * r * (1 + 0.1 * math.sin(t * 5 + k)) + UP * (z + 0.12 * math.sin(t * 3.1)) for t in (0, 0.33, 0.66, 1, 1.3)], rng.uniform(0.025, 0.05), 0.012, "bark_dead", "#a09078", 5)
        for k, (a, r, c) in enumerate(((0.4, 0.24, 0), (1.9, 0.21, 1), (3.3, 0.26, 2), (4.6, 0.2, 0))):
            GF.pumpkin(m, rng, flat(a) * 0.34 + UP * 0.03, r, PUMPKIN[c], sides=30, rings=10, tilt=0.3, hole=(4.2, 1.0, 1.1, 0.75) if k == 3 else None)
        GF.pumpkin(m, rng, (0, 0, 0.2), 0.22, PUMPKIN[3], sides=20, rings=9)
        for a, b in (((0.8, 0.3, 0), (1.7, 0.7, 0)), ((-0.7, 0.4, 0), (-1.6, 0.6, 0)), ((-0.6, -0.5, 0), (-1.3, -1.1, 0))):
            GF.vine(m, rng, a, b, 4, 0.36)
        for k in range(6):  # the first small tracks lead away
            prints(m, rng, [(0.35 + k * 0.2, -0.85 - k * 0.09, 1.2)], s=0.35, z=0.026)
    elif v == 1:
        patch(m, rng, (0, 0, 0), 1.35, 1.2, MUD, 0.02)
        gourdling(m, rng, (0.05, 0.2, 0.1), 0.6, PUMPKIN[1], 6, open_=True, sides=40)
        dome(m, rng, (0.1, 0.8, -0.05), (1.0, 0.6, 0.42), earthy(rng), sub=2)
        bones(m, rng, 7, 0, -0.75, 0.6, 0.25)
        headbone(m, rng, (0.55, -0.8, 0.04), rot(0, 0.2, 0.6), 1.0, "hound", jaw=True)
        boot(m, rng, (-0.55, -0.75, 0.03), 0.5, 1.1)
        hatpts = [(0.33, 0.0), (0.2, 0.03), (0.14, 0.05), (0.13, 0.16), (0.1, 0.19), (0, 0.18)]
        I.lathe(m, (-0.15, -1.1, 0.03), hatpts, lambda co, n: mulc(C("#a49c80"), 0.8 + 0.5 * nz(co, 8)), "straw", n=14, bump=0.06, axis=(0.15, -0.1, 1))
        for a, b in (((0.6, 0.6, 0), (1.6, 0.9, 0)), ((-0.6, 0.6, 0), (-1.6, 0.5, 0))):
            GF.vine(m, rng, a, b, 5, 0.45)
    else:
        for x in (-1.1, 1.1):
            for s in (-1, 1):
                pole(m, rng, (x, s * 0.55, -0.2), (x * 0.98, -s * 0.12, 2.15), 0.035, OLD, 6, 2)
            lash(m, (x * 0.98, 0, 1.98), X, 0.07)
        pole(m, rng, (-1.5, 0, 2.05), (1.5, 0, 1.98), 0.038, OLD, 6, 3)
        for x, z, r, c in ((-0.65, 1.25, 0.24, 0), (0.1, 0.95, 0.3, 2), (0.75, 1.4, 0.19, 1)):
            q = [V((x + 0.2, 0, 2.05)), V((x + 0.05, 0.02, 1.95)), V((x, 0, z + r * 1.6)), V((x, 0, z + r * 1.0))]
            limb(m, rng, q, 0.02, 0.028, "bark_dead", "#6c7a50", 5)
            gourdling(m, rng, (x, 0, z - r * 0.7), r, PUMPKIN[c], 6, curled=True)
        for a, b in (((-1.35, 0.35, 0), (-1.05, 0, 2.0)), ((1.2, -0.45, 0), (1.05, 0, 2.0))):
            pts = [V(a).lerp(V(b), t) + flat(t * 9) * 0.07 for t in [k / 9 for k in range(10)]]
            limb(m, rng, pts, 0.018, 0.012, "bark_dead", "#6c7a50", 4)
            for k in range(1, 10):
                GF.leaf(m, rng, pts[k], rng.uniform(0.25, 0.4))
        for x in np.linspace(-1.2, 1.2, 9):
            GF.leaf(m, rng, (x, 0.02, 2.03), rng.uniform(0.28, 0.42), out=(rng.uniform(-0.4, 0.4), rng.choice([-1, 1]), 0))
        grasses(m, rng, rim(rng, 8, 1.2, 0.5), (0.3, 0.5))
    return m


def mandrake(m, rng, at, r=ID, k=1.0, face="sleep", legs=True, leaves=6, tint="#a8967c"):
    """A root like a small man, about 0.45 m long from crown to heel; its crown at the origin, the body hangs down -z."""
    s = M()
    c, sd = C(tint), rng.uniform(0, 50)
    col = lambda f, th, co: mulc(c, 0.75 + 0.45 * nz(co, 11, sd) + 0.12 * math.sin(co.z * 90))  # noqa: E731
    tube(s, [(0, 0, 0.02), (0, 0, -0.03), (0, 0, -0.09), (0, 0, -0.145), (0, 0.005, -0.2), (0.01, 0, -0.27), (0, 0, -0.32)], [0.03, 0.07, 0.085, 0.065, 0.085, 0.08, 0.05], "bark_dead", sides=9, colfn=col, cap0="flat", cap1="flat", cap_mat="bark_dead", rfn=lambda i, th: 1 + 0.1 * math.sin(th * 3 + i * 2))
    for sx in (-1, 1):
        limb(s, rng, [(sx * 0.06, 0, -0.19), (sx * 0.14, -0.02, -0.22), (sx * 0.17, -0.06, -0.3), (sx * (0.15 + rng.uniform(0, 0.08)), -0.09, -0.38)], 0.03, 0.006, "bark_dead", tint, 5)
        if legs:
            limb(s, rng, [(sx * 0.03, 0, -0.29), (sx * 0.06, -0.02, -0.38), (sx * 0.05, 0.02, -0.47), (sx * 0.09, -0.02, -0.56)], 0.04, 0.006, "bark_dead", tint, 5)
    dk = "#1c140e"
    y = -0.088
    for sx in (-1, 1):
        a, b = (0.02, 0.007) if face == "sleep" else (0.018, 0.02)
        quad(s, [(sx * 0.032 + a * math.cos(t), y + 0.012, -0.075 + b * math.sin(t) - (0.006 * abs(math.cos(t)) if face == "sleep" else 0)) for t in [i * math.tau / 7 for i in range(7)]], -Y, dk, "bark_dead")
    a, b = (0.022, 0.006) if face == "sleep" else (0.026, 0.034)
    quad(s, [(a * math.cos(t), y + 0.012, -0.12 + b * math.sin(t)) for t in [i * math.tau / 8 for i in range(8)]], -Y, dk, "bark_dead")
    a0 = rng.uniform(0, 6)
    for q in range(leaves):
        o = flat(a0 + q * 2.4)
        GF.bl(s, (0, 0, 0.0), (o * rng.uniform(0.5, 1.1) + UP).normalized(), rng.uniform(0.28, 0.4), 0.13, "broad", GF.shade(rng, "#48684a"), GF.shade(rng, "#789468"), 0.9)
    into(m, s, at, r, k)


def gen_mandrake_bed(rng, v):
    """1 a sown row, some have worked themselves half out and sleep; 2 the old way to pull one: a dog's collar, a taut rope, and the thing on the grass with its mouth open."""
    m = M()
    if v == 0:
        z = GF.ridge(m, rng, 0.2, 0.5, 3.0, 14)
        for x, up, f, t in ((-1.2, 0.05, "sleep", 0.1), (-0.62, 0.2, "sleep", -0.12), (0.0, 0.3, "sleep", 0.14), (0.58, 0.1, "sleep", 0.0), (1.15, 0.36, "scream", -0.25)):
            mandrake(m, rng, (x, -0.06, 0.2 + up), rot(-0.1, t, rng.uniform(-0.3, 0.3)), 1.25, f, legs=False, leaves=7)
            if up > 0.15:
                for k in range(4):
                    R.ball(m, V((x, -0.05, 0.17)) + flat(k * 1.6 + x) * 0.15, rng.uniform(0.03, 0.055), C("#74624e"), "soil", 0.7, 1)
        pole(m, rng, (-1.5, 0.12, -0.2), (-1.52, 0.1, 0.75), 0.022, OLD, 5, 1)
        board(m, rng, (-1.68, 0.08, 0.68), (-1.34, 0.08, 0.7), 0.16, 0.02, Y, "#b8ac98", moss=0.1)
        for sx in (-1, 1):  # a small ear drawn on the sign, struck through
            line(m, [(-1.51 + sx * 0.07, 0.065, 0.69 - 0.05), (-1.51 - sx * 0.07, 0.065, 0.69 + 0.05)], 0.006, "#5c2c26", 3)
        for x, a in ((1.45, 0.0), (-1.1, 0.4)):
            stone(m, rng, (x, -0.45, 0.05), (0.13, 0.1, 0.09), a)
        grasses(m, rng, rim(rng, 9, 1.4, 0.45), (0.2, 0.4))
    else:
        patch(m, rng, (0, 0, 0), 0.95, 0.85, MUD, 0.02)
        for k in range(11):
            a = k * math.tau / 11
            stone(m, rng, flat(a) * 0.95 + UP * 0.06, (0.16, 0.11, 0.1), a + 1.57)
        burrow(m, rng, (0.15, 0.15, 0.06), (0, 0, 1), 0.16, spill=False)
        for x, y, f in ((-0.42, 0.35, 0), (-0.45, -0.2, 0), (0.5, 0.45, 0)):
            mandrake(m, rng, (x, y, 0.09), rot(z=rng.uniform(-1, 1)), 1.2, "sleep", legs=False, leaves=6)
        r = rot(0, 0, 0.95) @ rot(x=-1.42)
        mandrake(m, rng, (0.98, -1.15, 0.12), rot(0, 0, -0.6) @ rot(x=1.45), 1.35, "scream", leaves=7)
        e = V((1.0, -1.18, 0.14))
        line(m, [e, (1.25, -1.35, 0.1), (1.7, -1.5, 0.04), (2.0, -1.75, 0.03), (2.35, -1.7, 0.04)], 0.014)
        lash(m, e - V((0.02, -0.05, 0)), (0.6, 0.6, 0), 0.05, 2)
        c0 = V((2.5, -1.7, 0.03))
        for k in range(9):
            p, q = c0 + flat(k * 0.7) * 0.12, c0 + flat((k + 1) * 0.7) * 0.12
            o = flat(k * 0.7 + 0.35)
            for sg in (1, -1):
                quad(m, [p, q, q + UP * 0.05, p + UP * 0.05], o * sg, mulc(C("#6c4a38"), 1.0 if sg > 0 else 0.55), "hide")
        R.ball(m, c0 + V((0.13, -0.02, 0.0)), 0.025, C("#a49468"), "metal_brass", 0.4, 1)
        prints(m, rng, trail(rng, (1.4, -1.35), (2.3, -1.5), 0.28, 0.1), z=0.018)
        patch(m, rng, (1.85, -1.5, 0), 0.8, 0.4, MUD, 0.01, 0.2)
        # wax for the ears, left on a stone
        stone(m, rng, (-1.15, -0.75, 0.13), (0.2, 0.17, 0.15))
        wax(m, rng, (-1.12, -0.77, 0.27), 0.05, lit=False)
        grasses(m, rng, rim(rng, 10, 1.15), (0.2, 0.42))
    return m


# ================================================================ howe_*  the old barrows


def carve(s, rng, strokes, w=0.03, col="#35332c", lift=0.012):
    """Grooves cut into the front (-Y) of a stone still standing upright in s: strokes = lines of (x, z)."""
    from mathutils.bvhtree import BVHTree
    t = BVHTree.FromPolygons(s.verts, [f[0] for f in s.faces])
    c = C(col)
    for st in strokes:
        pts = []
        for x, z in st:
            at, n, *_ = t.ray_cast(V((x, -9, z)), Y)
            if at:
                pts.append(at - Y * lift)
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            d = (b - a).normalized()
            o = d.cross(Y).normalized() * w / 2
            k0, k1 = (0.3 if i == 0 else 1), (0.3 if i == len(pts) - 2 else 1)
            quad(s, [a - o * k0, a + o * k0, b + o * k1, b - o * k1], -Y, c, "granite")


def spiral_(cx, cz, r, turns=2.6, n=30, sg=1):
    return [(cx + math.cos(sg * t * turns * math.tau) * r * t, cz + math.sin(sg * t * turns * math.tau) * r * t) for t in [0.08 + 0.92 * i / n for i in range(n + 1)]]


def circle_(cx, cz, r, n=12):
    return [(cx + math.cos(i * math.tau / n) * r, cz + math.sin(i * math.tau / n) * r) for i in range(n + 1)]


def sheaf_(cx, cz, k):
    """The sign of the last sheaf: five stalks bound in the middle, each with an ear."""
    out = []
    for a in (-1, -0.5, 0, 0.5, 1):
        tip = (cx + a * k * 0.55, cz + k * (0.62 - 0.16 * abs(a)))
        out.append([(cx + a * k * 0.24, cz - k * 0.6), (cx + a * k * 0.12, cz - k * 0.08), (cx + a * k * 0.2, cz + k * 0.18), tip])
        for q in (0.0, 0.12, 0.24):
            p = (tip[0] - a * k * 0.3 * q, tip[1] - k * q)
            out += [[p, (p[0] + sg * k * 0.08, p[1] + k * 0.07)] for sg in (-1, 1)]
    return out + [[(cx - k * 0.2, cz - k * 0.06), (cx + k * 0.2, cz - k * 0.1)], [(cx - k * 0.2, cz - k * 0.0), (cx + k * 0.2, cz - k * 0.04)]]


def mega(m, rng, at, w, d, h, lean=ID, moss=0.5, sign=None, tint=STONE, cuts=6, tip=0.25, hole=False, broken=False):
    """An old standing stone (half width w, half depth d, height h), its front to -Y, sunk 0.4 m. sign = sheaf, spiral, cups, count or a list of strokes."""
    s = M()
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    sd = V((rng.uniform(0, 50), rng.uniform(0, 50), 0))
    sl = rng.uniform(-0.18, 0.18)
    for q in bm.verts:
        c = q.co.copy()
        z = (c.z + 1) / 2
        r = 1 - 0.17 * abs(c.x * c.y) ** 1.6
        wide = (0.9 + 0.12 * math.sin(z * 4 + sd.x) - 0.24 * z ** 2.5) * r
        top = 1 - tip * abs(c.x) ** 2 + sl * c.x + (0.22 * noise.noise(V((c.x * 3, c.y * 2, 1)) + sd) if broken else 0) * z
        p = V((c.x * w * wide, c.y * d * r * (1 - 0.2 * z * (c.y > 0)), z * top * (h + 0.4) - 0.4))
        n = noise.noise(p * 1.9 + sd) * 0.1 + noise.noise(p * 5 + sd) * 0.04
        q.co = p + V((c.x, c.y, 0.3 * c.z)).normalized() * n * min(1.4, w * 1.8) * (0.45 if c.y < -0.9 else 1)
    bm.normal_update()
    base, g, li = C(tint, rng.uniform(0.85, 1.0)), C(MOSS), C("#c4c2b0")
    up = lean.inverted() @ UP

    def col(co, n):
        c = mulc(base, (0.6 + 0.4 * min(1, max(0, (co.z + at[2]) / 0.8))) * (0.92 + 0.3 * nz(co, 1.3, sd.x)))
        c = mixc(c, li, 0.45 * smooth01(nz(co, 2.6, sd.y) * 4 - 1.1))
        return mixc(c, g, moss * smooth01((n.dot(up) - 0.35) * 2 + nz(co, 1.5, sd.x) * 1.5 + 0.5 * (co.z < 0.4)))
    s.add_bm(bm, "granite", box_uv(1.9), col, sharp=math.radians(32))
    bm.free()
    if sign:
        k = min(w * 1.15, h * 0.4)
        st = {"sheaf": lambda: sheaf_(0, h * 0.58, k), "spiral": lambda: [spiral_(0, h * 0.62, k * 0.55), spiral_(0, h * 0.62 - k * 1.0, k * 0.3, 2, 20, -1)],
              "cups": lambda: [circle_(0, h * 0.62, k * q) for q in (0.15, 0.34, 0.53)] + [circle_(x * k, h * 0.62 + z * k, k * 0.08, 7) for x, z in ((-0.5, -0.75), (0.1, -0.85), (0.5, -0.6))] + [[(0, h * 0.62 - k * 0.12), (0.03, h * 0.62 - k * 0.8)]],
              "count": lambda: [[(-k * 0.55 + q % 6 * k * 0.18, h * (0.72 - 0.13 * (q // 6))), (-k * 0.55 + q % 6 * k * 0.18 + 0.01, h * (0.65 - 0.13 * (q // 6)))] for q in range(22)]}[sign]() if isinstance(sign, str) else sign
        carve(s, rng, st, max(0.018, 0.034 * min(1.2, k * 1.6)))
    into(m, s, at, lean)


def sheaf(m, rng, a, d=UP, h=0.9, r=0.13, ears=5, tone=None):
    GF.sheaf(m, rng, a, d, h, r, ears, tone=tone or GF.STRAW)


def millstone(m, rng, at, r=ID, R_=0.6, h=0.2, tint="#b4b0a4", hole=True, furrows=8, chip=None):
    """A millstone lying flat (its dressed face up)."""
    s = M()
    c, sd = C(tint), rng.uniform(0, 50)
    n = 22
    rad = lambda t: R_ * (1 + 0.02 * math.sin(t * 5 + sd) - (0.22 * math.exp(-(((t - chip + math.pi) % math.tau - math.pi) / 0.3) ** 2) if chip is not None else 0))  # noqa: E731
    cf = lambda p, k=1.0: mulc(mixc(c, C(MOSS), 0.35 * smooth01(nz(p, 2.5, sd) * 3)), k * (0.85 + 0.35 * nz(p, 3, sd)))  # noqa: E731
    hr = R_ * 0.17 if hole else 0.001
    for i in range(n):
        a, b = i * math.tau / n, (i + 1) * math.tau / n
        rows = [[(rad(t), 0), (rad(t), h * 0.88), (rad(t) - h * 0.12, h), (hr, h), (hr, 0)] for t in (a, b)]
        for j in range(4 if r is ID else 5):
            rows = [x + x[:1] for x in rows] if j == 4 else rows
            q = [flat(a) * rows[0][j][0] + UP * rows[0][j][1], flat(b) * rows[1][j][0] + UP * rows[1][j][1], flat(b) * rows[1][j + 1][0] + UP * rows[1][j + 1][1], flat(a) * rows[0][j + 1][0] + UP * rows[0][j + 1][1]]
            o = flat((a + b) / 2)
            quad(s, q, [o, o + UP, UP, -o, -UP][j], lambda p, nn, k=(0.8, 0.95, 1, 0.3, 0.7)[j]: cf(p, k), "granite", 0.7)
    for k in range(furrows):
        t = k * math.tau / furrows
        for off, ln in ((0.0, 0.93), (0.3, 0.9)):
            a, b = flat(t + off + 0.55) * (hr + 0.05 + off * R_ * 0.8), flat(t + off) * R_ * ln * 0.97
            o = UP.cross(b - a).normalized() * R_ * 0.022
            quad(s, [a - o + UP * (h + 0.004), a + o + UP * (h + 0.004), b + o + UP * (h + 0.004), b - o + UP * (h + 0.004)], UP, mulc(c, 0.42), "granite")
    into(m, s, at, r)


def gen_howe_mound(rng, v):
    """1 a round barrow the plough went round for a thousand years: kerb, low door, a thorn on top; 2 a long one that grave robbers opened from above, their ladder and lantern still there, they are not."""
    m = M()
    if v == 0:
        h = lambda x, y: 2.5 * (1 - smooth01((math.hypot(x, y) - 0.7) / 3.7)) ** 0.8 * (1 - 0.97 * smooth01((1.25 - abs(x)) * 3) * smooth01((-y - 2.55) * 3))  # noqa: E731
        land(m, rng, h, 4.6, 13, 44, lambda x, y: 0.85 if abs(x) < 1.0 and y < -2.4 else 0.0, 46, (0.25, 0.55))
        for k in range(30):
            a = -math.pi / 2 + 0.3 + k * (math.tau - 0.6) / 29
            hh = rng.uniform(0.28, 0.5)
            stone(m, rng, flat(a) * 4.35 + UP * hh * 0.35, (rng.uniform(0.34, 0.48), 0.18, hh), a + math.pi / 2, moss=0.6)
        mega(m, rng, (-0.82, -2.95, 0), 0.32, 0.22, 1.5, rot(0, 0.05, 0.15), 0.5, "spiral", cuts=4)
        mega(m, rng, (0.82, -2.95, 0), 0.32, 0.22, 1.55, rot(0, -0.04, -0.12), 0.5, "sheaf", cuts=4)
        boulder(m, rng, (1.5, 0.55, 0.3), (0.0, -2.85, 1.42), 0.8, 3, tint=STONE, turn=False, sink=0.05)
        quad(m, [(-0.7, -2.6, -0.1), (0.7, -2.6, -0.1), (0.7, -2.6, 1.6), (-0.7, -2.6, 1.6)], (0, -1, 0), "#0c0a08", "soil")
        gleam(m, (0.1, -2.63, 0.75), 0.03)
        for sx in (-1, 1):
            for k in range(3):
                stone(m, rng, (sx * (1.15 + 0.1 * k), -3.3 - k * 0.45, 0.35 - 0.1 * k), (0.2, 0.25, 0.5 - 0.12 * k), sx * 0.1, moss=0.6)
        patch(m, rng, (0, -3.8, 0), 0.95, 1.2, MUD, 0.02)
        thornlet(m, rng, (0.3, 0.4, 2.35), 1.9, 1.15, 1.4)
        sheaf(m, rng, (-0.38, -3.45, 0.0), (0.12, 0.35, 1), 0.85)
        wax(m, rng, (0.4, -3.4, 0.02), 0.1)
        wax(m, rng, (0.52, -3.5, 0.02), 0.06, lit=False)
        grasses(m, rng, rim(rng, 24, 4.65, jit=0.02, a0=-1.3, a1=4.45), (0.3, 0.6))
    else:
        h0 = lambda x, y: 1.9 * (1 - smooth01((math.hypot(x / 2.0, y) - 0.45) / 2.0)) ** 0.85  # noqa: E731
        cut = lambda x, y: smooth01(1.7 - math.hypot((x - 0.8) / 1.05, (y + 0.25) / 0.9) * 1.1)  # noqa: E731
        h = lambda x, y: h0(x, y) * (1 - 0.93 * cut(x, y)) + 0.25 * math.exp(-((math.hypot((x - 0.8) / 1.05, (y + 0.25) / 0.9) - 1.75) / 0.3) ** 2) * (h0(x, y) > 0.3)  # noqa: E731
        s0 = M()
        land(s0, rng, lambda x, y: h(x * 1.0, y), 2.7, 17, 52, lambda x, y: 1.4 * smooth01(1.9 - math.hypot((x - 0.8) / 1.05, (y + 0.25) / 0.9)), 30, (0.25, 0.5), oval=(1.95, 1.0))
        into(m, s0)
        for k, (x, y, a) in enumerate(((-0.15, 0.3, 0.2), (0.75, 0.72, 0.0), (1.6, 0.35, -0.4))):
            mega(m, rng, (x, y, 0.0), 0.42, 0.16, 1.35, rot(-0.1, 0.05 * (k - 1), a), 0.3, "count" if k == 1 else None, cuts=4)
        boulder(m, rng, (0.95, 0.65, 0.17), (2.75, -1.1, 0.75), 0.5, 3, tint=STONE, sink=0.0)
        # the ladder, a spade in the heap, their lantern burnt out, a sack with nobody to carry it
        a, b = V((0.55, -0.55, 0.05)), V((0.15, -1.95, 2.05))
        sd_ = X * 0.22
        for sg in (-1, 1):
            pole(m, rng, a + sd_ * sg, b + sd_ * sg, 0.032, "#b0a48e", 6, 2)
        for k in range(7):
            p = a.lerp(b, (k + 0.6) / 7.4)
            if k != 4:
                pole(m, rng, p - sd_, p + sd_, 0.018, "#b0a48e", 5, 1, 0)
        dome(m, rng, (-1.5, -2.2, 0.1), (1.0, 0.75, 0.5), earthy(rng), sub=2)
        spade(m, rng, (-1.45, -2.2, 0.42), rot(0.25, 0.15, 0.4))
        L.lantern(m, rng, (-0.55, -2.6, 0.2), 1.0, "detail", "#2c2a26")
        bag(m, rng, (0.95, -2.75, 0), 1.2)
        for k in range(4):
            bone(m, rng, (0.7 + k * 0.2, -0.1 + 0.1 * (k % 2), 0.2), (0.85 + k * 0.22, 0.25, 0.22), 0.022)
        headbone(m, rng, (2.05, -1.8, 0.45), rot(0.2, 0.3, 0.7), 0.9, "horse")
        for k in range(20):
            a = k * math.tau / 20
            if rng.random() < 0.75:
                stone(m, rng, (math.cos(a) * 5.05, math.sin(a) * 2.6, 0.1), (rng.uniform(0.3, 0.42), 0.18, rng.uniform(0.2, 0.36)), a + 1.57, moss=0.65)
        grasses(m, rng, [(math.cos(a) * 5.4, math.sin(a) * 2.85) for a in [k * math.tau / 22 for k in range(22)]], (0.3, 0.6))
    return m


def spade(m, rng, at, r=ID, k=1.0):
    """Standing on its blade: tip at the origin, handle up."""
    s = M()
    pole(s, rng, (0, 0, 0.25), (0, 0, 1.12), 0.017, "#b0a48e", 5, 1, 0)
    pole(s, rng, (-0.08, 0, 1.12), (0.08, 0, 1.12), 0.015, "#b0a48e", 5, 1, 0)
    for sg in (-1, 1):
        quad(s, [(-0.1, 0.008 * sg, 0.3), (0.1, 0.008 * sg, 0.3), (0.085, 0.004 * sg, 0.03), (0, 0, -0.02), (-0.085, 0.004 * sg, 0.03)], Y * sg, IRON, "metal_rust")
    into(m, s, at, r, k)


def gen_howe_stone(rng, v):
    """1 the counting stone, a stroke for each harvest; 2 leaning, the sheaf cut into it; 3 holed, ribbons drawn through; 4 broken over, rings on what still stands."""
    m = M()
    if v == 0:
        mega(m, rng, (0, 0, 0), 0.48, 0.26, 2.5, rot(-0.04, 0.04, 0.1), 0.45, "count", tip=0.35)
        for k in range(4):
            stone(m, rng, flat(k * 1.6 + 0.5) * 0.65 + UP * 0.06, (0.17, 0.13, 0.12), k)
    elif v == 1:
        mega(m, rng, (0, 0, 0), 0.62, 0.24, 2.1, rot(-0.1, 0.3, -0.12), 0.65, "sheaf", tip=0.1)
        boulder(m, rng, (0.4, 0.35, 0.35), (0.85, 0.1, 0), 0.7, 2, tint=STONE)
        for k in range(3):  # worn hands of barley tied and left
            sheaf(m, rng, (-0.45 + k * 0.28, -0.5 - 0.08 * (k % 2), 0.02), (0.1, 0.45, 1), 0.45, 0.055, 3, tone="#a8b098")
    elif v == 2:
        n = 14
        s, sd = M(), rng.uniform(0, 50)
        base, g = C(STONE, 0.95), C(MOSS)
        rings = []  # a ring of stone, thicker below: made as a tube round the hole
        cz = 1.35
        for i in range(n):
            t = i * math.tau / n
            o = V((math.cos(t), 0, math.sin(t)))
            low = smooth01(-math.sin(t) * 1.4)
            Ro, Ri = 0.6 + 0.12 * nz(o, 1.6, sd) + 0.95 * low ** 2 * (0.8 + 0.2 * abs(math.sin(t))), 0.2 + 0.02 * nz(o, 3, sd)
            r_ = []
            for q, y in ((Ri, -0.1), (Ri + 0.07, -0.19), (Ro * 0.85, -0.23), (Ro, -0.12), (Ro, 0.12), (Ro * 0.85, 0.22), (Ri + 0.07, 0.18), (Ri, 0.09)):
                r_.append(V((o.x * q * (1 if q < 0.5 else (1 - 0.35 * low)), y * (1 + 0.35 * low) + 0.03 * nz((t, q, y), 3, sd), cz + o.z * q)))
            rings.append(r_)
        bm = bmesh.new()
        vs = [[bm.verts.new(p) for p in r_] for r_ in rings]
        for a, b in zip(vs, vs[1:] + vs[:1]):
            for j in range(8):
                bm.faces.new((a[j], a[(j + 1) % 8], b[(j + 1) % 8], b[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
        for q in bm.verts:
            q.co += rand_unit(rng) * 0.012 + V((0, 0.05 * nz(q.co, 3, sd), 0))
        bm.normal_update()
        s.add_bm(bm, "granite", box_uv(1.9), lambda co, nn: mixc(mulc(base, (0.65 + 0.35 * min(1, max(0, co.z))) * (0.9 + 0.35 * nz(co, 1.6, sd))), g, 0.55 * smooth01((nn.z - 0.3) * 2 + nz(co, 1.7, sd) * 1.5)), sharp=math.radians(35))
        bm.free()
        into(m, s, (0, 0, 0), rot(-0.05, -0.06, 0.15))
        for k, c in enumerate(("#6e3a34", "#8c8674", "#5c6870", "#6e3a34")):
            ribbon(m, rng, (-0.1 + 0.07 * k, -0.24, 1.17 + 0.03 * (k % 2)), rng.uniform(0.5, 0.75), 0.05, c, 2.2)
        bone(m, rng, (0.4, -0.45, 0.04), (0.62, -0.5, 0.04), 0.018)
    else:
        mega(m, rng, (0, 0.1, 0), 0.5, 0.27, 1.25, rot(0.04, -0.05, 0.0), 0.5, "cups", tip=0.05, broken=True)
        s = M()
        mega(s, rng, (0, 0, 0), 0.46, 0.25, 1.35, ID, 0.6, "spiral", tip=0.35, broken=True)
        into(m, s, (0.55, -0.75, 0.28), rot(z=0.75) @ rot(x=-1.42))
        scatter(m, rng, 6, 0.2, -0.4, 0.5, 0.4, 0.11)
        GW.ferns(m, rng, (-0.55, -0.25, 0), 0.45, 5)
    grasses(m, rng, rim(rng, 12, 0.85), (0.25, 0.55))
    return m


def gen_howe_ring(rng, v):
    """Nine stones on a hilltop, one was taken for the mill and never came back: they set a cracked millstone in its place. In the middle the grass does not grow."""
    m = M()
    patch(m, rng, (0, 0, 0), 1.5, 1.4, "#807262", 0.02, 0.15, 26)
    signs = ["spiral", None, "sheaf", None, "cups", None, "count", None]
    for k in range(9):
        a = -math.pi / 2 + 0.35 + k * math.tau / 9
        p = flat(a) * 3.6 * rng.uniform(0.96, 1.04)
        yaw = a - math.pi / 2  # the worked face looks inwards
        if k == 0:
            millstone(m, rng, (p.x, p.y, 0.62), rot(z=yaw) @ rot(x=math.pi / 2 - 0.22), 0.72, 0.22, chip=1.0)
            stone(m, rng, p + flat(a) * 0.35 + UP * 0.1, (0.25, 0.2, 0.2), a)
            continue
        h = rng.uniform(1.05, 1.9) * (1.15 if k in (4, 5) else 1)
        mega(m, rng, (p.x, p.y, 0), rng.uniform(0.34, 0.5), 0.22, h, rot(z=yaw) @ rot(rng.uniform(-0.12, 0.12), rng.uniform(-0.16, 0.16), 0), 0.55, signs[k - 1], cuts=4)
        grasses(m, rng, rim(rng, 4, 0.55, c=(p.x, p.y)), (0.25, 0.5))
    stone(m, rng, (0, 0, 0.1), (0.6, 0.42, 0.16), 0.3, jit=0.05)
    sheaf(m, rng, (0.35, 0.08, 0.32), (-1, 0.1, 0.06), 0.75, 0.1, 4)
    for q in ((-0.45, -0.32, 0.02), (0.2, -0.5, 0.02), (0.55, 0.42, 0.02)):
        wax(m, rng, q, rng.uniform(0.06, 0.13), lit=q[0] < 0)
    n = 40  # a ring trodden by dancers, or by one who walked alone
    c = C("#6e6050")
    for k in range(n):
        a, b = k * math.tau / n, (k + 1) * math.tau / n
        w = lambda t: 0.2 + 0.05 * math.sin(t * 3)  # noqa: E731
        quad(m, [flat(a) * (2.45 - w(a)) + UP * 0.016, flat(b) * (2.45 - w(b)) + UP * 0.016, flat(b) * (2.45 + w(b)) + UP * 0.016, flat(a) * (2.45 + w(a)) + UP * 0.016], UP, lambda p, nn: mulc(c, 0.85 + 0.5 * nz(p, 3)), "soil")
    return m


def gen_howe_door(rng, v):
    """A door into the hill. The farmers barred it from outside with plough beams and chain; the slab has cracked, and it is light in there."""
    m = M()
    h = lambda x, y: 2.35 * (1 - smooth01((math.hypot(x / 1.5, (y - 1.6) / 1.1) - 0.5) / 1.9)) * smooth01((y + 0.2) * 3.5 + 0.0)  # noqa: E731
    land(m, rng, h, 3.4, 12, 40, lambda x, y: 0.8 if y < 0.25 and abs(x) < 1.6 else 0.0, 26, (0.25, 0.5), at=(0, 0), oval=(1.15, 1.0))
    mega(m, rng, (-1.0, -0.15, 0), 0.4, 0.32, 2.2, rot(0, 0.05, 0.08), 0.5, "spiral", tip=0.05)
    mega(m, rng, (1.0, -0.15, 0), 0.4, 0.32, 2.15, rot(0, -0.06, -0.08), 0.5, "spiral", tip=0.05)
    s = M()
    mega(s, rng, (0, 0, 0), 0.36, 0.38, 2.9, ID, 0.75, None, tip=0.1)
    into(m, s, (1.35, -0.15, 2.38), rot(z=0.02) @ rot(y=-math.pi / 2 - 0.03))
    quad(m, [(-0.8, 0.15, -0.1), (0.8, 0.15, -0.1), (0.8, 0.15, 2.2), (-0.8, 0.15, 2.2)], (0, -1, 0), "#0c0a08", "soil")
    # the slab in two pieces, a zigzag between them
    zig = [(0.05, 0.0), (-0.06, 0.45), (0.1, 0.85), (-0.03, 1.25), (0.12, 1.65), (0.05, 2.02)]
    c, sd = C("#a4a094"), rng.uniform(0, 50)
    for sg, off, dy in ((-1, -0.022, 0.0), (1, 0.03, 0.05)):
        for (x0, z0), (x1, z1) in zip(zig, zig[1:]):
            q = [(sg * 0.66, dy, z0), (x0 + off, dy, z0), (x1 + off, dy, z1), (sg * 0.66, dy, z1)]
            quad(m, q, (0, -1, 0), lambda p, n: mixc(mulc(c, 0.75 + 0.45 * nz(p, 2, sd)), C(MOSS), 0.5 * smooth01(0.7 - p.z * 1.3 + nz(p, 2, sd))), "granite", 0.55)
            quad(m, [(x0 + off, dy, z0), (x1 + off, dy, z1), (x1 + off, dy + 0.13, z1), (x0 + off, dy + 0.13, z0)], (-sg, 0, 0), mulc(c, 0.4), "granite")
    for (x0, z0), (x1, z1) in zip(zig[1:4], zig[2:5]):  # the light behind
        quad(m, [(x0 - 0.02, 0.1, z0), (x0 + 0.03, 0.1, z0), (x1 + 0.03, 0.1, z1), (x1 - 0.02, 0.1, z1)], (0, -1, 0), "#cfdcc4", "glow_wisp")
    for a, b in (((-1.35, -0.62, 0.75), (1.35, -0.58, 0.95)), ((-1.3, -0.6, 1.55), (1.3, -0.62, 1.4))):
        board(m, rng, a, b, 0.17, 0.12, Y, OLD, segs=3, bow=0.03, moss=0.3)
    board(m, rng, (-0.55, -1.85, 0.0), (-0.1, -0.62, 1.3), 0.14, 0.12, Y, BLACK)
    board(m, rng, (0.75, -1.7, 0.0), (0.4, -0.62, 1.0), 0.14, 0.12, Y, BLACK)
    chain(m, rng, [(-1.25, -0.72, 0.85), (-0.6, -0.74, 1.2), (0.0, -0.76, 1.08), (0.6, -0.74, 1.35), (1.2, -0.72, 1.3)], 0.07)
    chain(m, rng, [(-1.2, -0.72, 1.5), (-0.5, -0.76, 1.05), (0.2, -0.76, 0.85), (1.2, -0.7, 0.9)], 0.07)
    patch(m, rng, (0, -1.5, 0), 1.5, 1.1, MUD, 0.02)
    for x, y, hh, li in ((-0.95, -1.15, 0.12, True), (-1.08, -1.3, 0.07, False), (1.05, -1.2, 0.09, True), (1.2, -1.05, 0.14, False)):
        wax(m, rng, (x, y, 0.03), hh, lit=li)
    sheaf(m, rng, (1.15, -1.55, 0.1), (-0.9, -0.2, 0.05), 0.75, 0.1, 4)
    grasses(m, rng, rim(rng, 9, 3.3, 0.95, (0, 0), 0.1, 3.0, 0.03) + [(-1.6, -0.6), (1.65, -0.6), (-1.9, -0.9), (1.95, -0.8)], (0.3, 0.6))
    return m


def urn(m, rng, at, h=0.5, tint="#8c7c6c", grain=False, r=ID, broken=False):
    s = M()
    c, sd = C(tint), rng.uniform(0, 50)
    prof = [(0, 0), (0.17, 0), (0.33, 0.28), (0.36, 0.5), (0.27, 0.75), (0.17, 0.86), (0.21, 0.97), (0.17, 0.97), (0.14, 0.84), (0, 0.8)]
    I.lathe(s, (0, 0, 0), [(a * h, z * h) for a, z in prof[:5 if broken else 10]], lambda co, n: mulc(mixc(c, C("#5c6250"), 0.6 * smooth01(0.6 - co.z / h * 2)), (0.75 + 0.4 * nz(co, 5, sd)) * (0.7 if 0.5 < co.z / h < 0.56 else 1)), "detail", n=13, bump=0.04, seed=sd)
    if grain:
        dome(s, rng, (0, 0, h * 0.86), (h * 0.16, h * 0.16, h * 0.12), "#8e9070", "detail", 0.1, 1)
    into(m, s, at, r)


def gen_howe_chamber(rng, v):
    """The room in the hill, its front and most of its roof gone: slabs, a stone bed, one who lies there under a farmer's blanket, jars of barley that never went bad."""
    m = M()
    patch(m, rng, (0, 0, 0), 2.6, 2.2, "#7c6e60", 0.02, 0.08, 28)
    n = 9
    for k in range(n):
        a = -0.42 + k * (math.pi + 0.84) / (n - 1)
        p = V((math.cos(a) * 2.35, math.sin(a) * 1.85 + 0.1, 0))
        yaw = math.atan2(math.sin(a) * 1.0, math.cos(a)) - math.pi / 2
        mega(m, rng, (p.x, p.y, 0), 0.44, 0.17, (1.35, 1.7, 1.9, 2.05, 2.1, 2.0, 1.95, 1.6, 1.2)[k], rot(z=yaw) @ rot(x=0.1), 0.4, {2: "spiral", 4: "sheaf", 6: "cups"}.get(k), cuts=4, tip=0.08)
    for x, y, z, sx, yaw in ((-0.85, 1.75, 2.12, 1.0, 0.25), (0.75, 1.78, 2.16, 0.95, -0.2)):  # corbels and what is left of the roof
        stone(m, rng, (x, y, z), (sx, 0.5, 0.15), yaw, moss=0.75, jit=0.08)
    boulder(m, rng, (1.35, 0.72, 0.2), (0.05, 1.4, 2.27), 0.85, 3, tint=STONE, turn=False, sink=0)
    s = M()
    mega(s, rng, (0, 0, 0), 0.6, 0.14, 1.5, ID, 0.7, None, cuts=4, broken=True)
    into(m, s, (2.1, -1.55, 0.25), rot(z=0.5) @ rot(x=-1.2))
    # the bed
    for x in (-0.75, 0.75):
        stone(m, rng, (x, 0.72, 0.18), (0.2, 0.42, 0.24), jit=0.05)
    stone(m, rng, (0, 0.72, 0.5), (1.12, 0.5, 0.1), 0.02, jit=0.03, moss=0.15)
    headbone_human(m, rng, (-0.82, 0.7, 0.68), rot(z=1.4) @ rot(x=-1.25), 1.0)
    g = []
    for j in range(8):
        t = j / 7
        x = -0.62 + 1.72 * t
        g.append([V((x, 0.72 + yy, 0.62 + 0.17 * math.exp(-(yy / 0.2) ** 2) * (0.75 + 0.35 * math.cos(t * 5)) - (0.34 if abs(yy) > 0.5 else 0.0) * (1 + 0.2 * math.sin(j * 1.7)))) for yy in (-0.56, -0.5, -0.3, -0.12, 0.05, 0.2, 0.36, 0.5)])
    drape(m, rng, g, "#7e8288", out=lambda c: UP - Y * 0.6)
    bone(m, rng, (-0.5, 0.42, 0.68), (-0.2, 0.35, 0.68), 0.016)
    for x, y, h, gr, br in ((-1.55, 0.6, 0.62, True, False), (-1.35, 0.15, 0.45, True, False), (1.6, 0.5, 0.6, False, True), (1.4, 0.1, 0.42, True, False), (-1.75, 0.1, 0.35, False, False)):
        urn(m, rng, (x, y, 0.02), h, grain=gr, broken=br)
    dome(m, rng, (1.62, 0.3, 0.0), (0.4, 0.32, 0.12), "#8e9070", "detail", 0.15, 2)
    for x, li in ((-0.4, True), (0.05, False), (0.35, True)):
        wax(m, rng, (x, 0.1 - 0.08 * abs(x), 0.03), rng.uniform(0.07, 0.15), lit=li)
    sheaf(m, rng, (0.5, 0.0, 0.1), (-1, -0.12, 0.05), 0.6, 0.075, 3)
    grasses(m, rng, rim(rng, 13, 2.75, 0.85, (0, 0.1), -0.3, 3.5, 0.04), (0.3, 0.6))
    return m


def headbone_human(m, rng, at, r=ID, s=1.0):
    """A man's skull, 0.2 m, face to -Y of r."""
    c, sd = C(PALEBONE), rng.uniform(0, 50)
    tr = lambda p: V(at) + r @ (V(p) * s)  # noqa: E731
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
    for q in bm.verts:
        o = q.co.copy()
        p = V((o.x * 0.078, o.y * 0.098, o.z * 0.085))
        if o.z < -0.2 and o.y < 0.1:
            p.z -= 0.035 * smooth01((-o.z - 0.2) * 2)
            p.x *= 0.78
        for e, rr in ((V((0.033, -0.09, -0.012)), 0.027), (V((-0.033, -0.09, -0.012)), 0.027), (V((0, -0.096, -0.045)), 0.014)):
            d = (p - e).length
            p.y += 0.035 * smooth01(1.3 - d / rr)
        q.co = p
    cols = {}
    for q in bm.verts:
        k = max(smooth01(1.45 - (q.co - V((sx * 0.033, -0.075, -0.012))).length / 0.027) for sx in (-1, 1))
        k = max(k, smooth01(1.5 - (q.co - V((0, -0.085, -0.045))).length / 0.013))
        cols[tuple(round(x, 5) for x in tr(q.co))] = mixc(mulc(c, 0.8 + 0.3 * nz(q.co, 20, sd)), C("#15100c"), k)
        q.co = tr(q.co)
    bm.normal_update()
    m.add_bm(bm, "bone", box_uv(0.3), lambda co, n: mulc(cols[tuple(round(x, 5) for x in co)], 0.8 + 0.2 * n.z))
    bm.free()
    for k in range(5):
        x = (k - 2) * 0.011
        quad(m, [tr((x - 0.005, -0.083, -0.092)), tr((x + 0.005, -0.083, -0.092)), tr((x + 0.004, -0.083, -0.076)), tr((x - 0.004, -0.083, -0.076))], r @ -Y, "#d8d0b8", "bone")


def cornfolk(m, rng, at, r=ID, h=0.35, skirt=True):
    """A figure plaited of barley straw."""
    s = M()
    c = lambda f, th, co: mulc(C("#b0b092"), 0.8 + 0.25 * math.sin(co.z * 160 / h * 0.35 + th * 2))  # noqa: E731
    tube(s, [(0, 0, 0), (0, 0, 0.3 * h), (0, 0, 0.5 * h), (0, 0, 0.68 * h), (0, 0, 0.75 * h)], [0.22 * h if skirt else 0.08 * h, 0.13 * h, 0.06 * h, 0.09 * h, 0.035 * h], "stalks", sides=8, tex_w=0.3, tex_h=0.4, colfn=c)
    I.lathe(s, (0, 0, 0.75 * h), [(0.03 * h, 0), (0.085 * h, 0.07 * h), (0.07 * h, 0.17 * h), (0, 0.2 * h)], lambda co, n: C("#b0b092"), "stalks", n=8)
    tube(s, [(-0.32 * h, 0, 0.5 * h), (-0.1 * h, 0, 0.63 * h), (0.1 * h, 0, 0.63 * h), (0.32 * h, 0, 0.5 * h)], [0.03 * h, 0.04 * h, 0.04 * h, 0.03 * h], "stalks", sides=5, tex_w=0.3, tex_h=0.4, colfn=c)
    line(s, [V((math.cos(t) * 0.065 * h, math.sin(t) * 0.065 * h, 0.5 * h)) for t in [k * math.tau / 7 for k in range(8)]], 0.016 * h, "#6e3a34", 3)
    for k in range(3):
        card(s, (0, 0, 0.9 * h), flat(k * 2.1 + 0.4) * 0.5 + UP, rand_unit(rng), 0.4 * h, 0.3 * h, "barley", leafc("barley_pale", rng), normal=UP, segs=1)
    into(m, s, at, r)


def gen_howe_offering(rng, v):
    """1 a bowl worn into a boulder, bread and candles; 2 straw people, one for each year, the old ones rotting under the new; 3 a cairn everybody adds a stone to, names scratched on some."""
    m = M()
    if v == 0:
        boulder(m, rng, (0.8, 0.65, 0.5), (0, 0, -0.17), 0.35, 3, tint=STONE, cuts=5)
        top, _ = L.hit(m, (0, 0, 5), (0, 0, -1))
        I.lathe(m, top - UP * 0.02, [(0.3, 0.0), (0.27, 0.035), (0.21, 0.02), (0.12, -0.0), (0, -0.0)], lambda co, n: mulc(C(STONE), 0.6 + 0.35 * n.z), "granite", n=14, bump=0.04)
        I.lathe(m, top, [(0.2, 0.004), (0, 0.004)], lambda co, n: C("#2c3a34"), "gloss_water", n=12)
        for a, z in ((0.6, 0.12), (2.2, 0.08), (3.7, 0.15), (5.0, 0.06)):
            p, _ = L.hit(m, top + flat(a) * 0.38 + UP, (0, 0, -1))
            wax(m, rng, p, z, lit=a in (0.6, 3.7))
        for x, k in ((-0.45, 0.13), (-0.2, 0.11)):  # loaves
            dome(m, rng, (x, -0.72, 0.0), (k, k * 0.8, k * 0.75), lambda co, n: mulc(C("#8a6c50"), 0.75 + 0.35 * n.z), "detail", 0.06, 2)
        sheaf(m, rng, (0.5, -0.55, 0.06), (0.1, -1, 0.05), 0.55, 0.07, 3)
        cornfolk(m, rng, (0.15, -0.72, 0), rot(z=-0.1), 0.32)
    elif v == 1:
        stone(m, rng, (0, 0.15, 0.13), (0.85, 0.42, 0.17), 0.05, jit=0.05)
        for k in range(13):
            row = k // 5
            x = -0.62 + (k % 5) * 0.31 + 0.12 * row
            y = -0.02 + 0.2 * row - 0.02
            cornfolk(m, rng, (x + rng.uniform(-0.04, 0.04), y, 0.27), rot(rng.uniform(-0.12, 0.12), rng.uniform(-0.15, 0.15), rng.uniform(-0.3, 0.3)), rng.uniform(0.28, 0.5), skirt=k % 3 != 0)
        for k in range(5):
            p = V((rng.uniform(-0.8, 0.8), rng.uniform(-0.65, -0.4), 0.04))
            cornfolk(m, rng, p, rot(z=rng.uniform(0, 6)) @ rot(x=-1.45), 0.3)
        wax(m, rng, (-0.75, -0.42, 0), 0.1)
    else:
        n = 0
        for ring_, r, z, kk in ((13, 0.85, 0.12, 0.24), (10, 0.6, 0.38, 0.23), (7, 0.38, 0.63, 0.21), (4, 0.2, 0.86, 0.19), (1, 0, 1.08, 0.2)):
            for k in range(ring_):
                a = k * math.tau / ring_ + z * 3
                q = kk * rng.uniform(0.85, 1.15)
                stone(m, rng, flat(a) * r * rng.uniform(0.92, 1.06) + UP * z, (q, q * 0.8, q * 0.62), a + 1.57, rot(0, 0, a + 1.57) @ rot(x=rng.uniform(-0.25, 0.1)), moss=0.5 - 0.35 * z, jit=0.13)
        for k in range(8):  # small names, scratched pale
            a = 4.71 + (k - 3.5) * 0.24
            z = 0.2 + 0.24 * (k % 3)
            p, nn = L.hit(m, flat(a) * 3 + UP * z, -flat(a))
            sgn = nn.cross(UP).normalized()
            for q in range(rng.randint(3, 5)):
                c0 = p + nn * 0.006 + sgn * (q - 2) * 0.028
                line(m, [c0 - UP * 0.025, c0 + UP * 0.025 + sgn * rng.uniform(-0.015, 0.015)], 0.0035, "#d0ccb8", 3)
        for k in range(6):  # flowers pushed between
            a = rng.uniform(3.5, 6.0)
            p, nn = L.hit(m, flat(a) * 3 + UP * rng.uniform(0.3, 0.9), -flat(a))
            e = p + nn * 0.1 + UP * 0.06
            tube(m, [p, e], [0.005, 0.004], "detail", sides=3, colfn=plain("#5c7450"))
            petal_flower(m, rng, e, (nn + UP * 0.4).normalized(), 0.035, C(rng.choice(["#dfe4d8", "#8c7488", "#6c88a0"])), C("#5c5844"), n=5, cup=0.3)
        wax(m, rng, (-0.35, -1.1, 0), 0.09)
    grasses(m, rng, rim(rng, 10, 1.05, 0.85), (0.25, 0.5))
    return m


# ================================================================ lorn_*  what people left


def blanket(m, rng, at, yaw=0.0, w=0.8, ln=1.7, tint=CLOTH, lump_=0.1, pillow=True, turned=False):
    """A bed on the ground: blanket along local Y, head at +Y."""
    r = rot(z=yaw)
    s = rng.uniform(0, 50)
    n, k = 7, 6
    g = [[V(at) + r @ V(((i / k - 0.5) * w * (1 + 0.06 * nz((j, i, 0), 0.7, s)), -ln / 2 + ln * 0.78 * j / n, 0.015 + (0.05 + lump_ * (0.6 + 0.6 * nz((i * 0.5, j * 0.5, 0), 1, s))) * math.sin(math.pi * i / k) ** 0.7)) for i in range(k + 1)] for j in range(n + 1)]
    if turned:  # the corner thrown back, as somebody gets up
        for j in (5, 6, 7):
            for i in (4, 5, 6):
                q = (j - 4) + (i - 3)
                g[j][i] = g[j][i] + r @ V((-0.05 * q, -0.045 * q, 0.012 * q))
    drape(m, rng, g, tint, out=lambda c: UP)
    if pillow:
        q = V(at) + r @ V((0, ln * 0.4, 0.05))
        dome(m, rng, q - UP * 0.05, (w * 0.36, w * 0.2, 0.11), lambda co, nn: mulc(C(LINEN), 0.7 + 0.3 * nn.z + 0.4 * nz(co, 6)), "sack", 0.1, 2, r=r)


def pot(m, rng, at, r=0.15, tint=IRON, lid=False, soup="#4a4438", axis=UP):
    I.lathe(m, at, [(0, 0), (r * 0.75, 0.01), (r, r * 0.55), (r * 0.96, r * 1.1), (r * 1.06, r * 1.2), (r * 0.96, r * 1.2), (r * 0.88, r * 0.9), (0, r * 0.88)], lambda co, n: mulc(C(tint), 0.7 + 0.35 * n.z + 0.3 * nz(co, 9)), "metal_rust", n=12, axis=axis)
    I.lathe(m, at, [(r * 0.9, r * 0.92), (0, r * 0.92)], lambda co, n: C(soup), "detail", n=10, axis=axis)


def firering(m, rng, at, r=0.42):
    at = V(at)
    patch(m, rng, at, r * 1.25, r * 1.2, "#3a3430", 0.02, 0.15, 18)
    for k in range(10):
        a = k * math.tau / 10
        stone(m, rng, at + flat(a) * r + UP * 0.06, (0.11, 0.08, 0.1), a + 1.57, moss=0.3)
    for k in range(5):
        a = k * 1.3
        GW.log_between(m, rng, at + flat(a) * 0.27 + UP * 0.05, at + flat(a + 2.9) * 0.1 + UP * 0.13, 0.03, "bark_dead", lambda f, th, co: mixc(C("#54483e"), C("#1c1815"), smooth01(f * 2)), 2, 0.02, sides=5)


def doll(m, rng, at, r=ID, k=1.0, dress="#7a6c74", hair="#6c5a44", sit=False, eye=(1, 1)):
    """A rag doll, 0.42 m; standing on its feet at the origin (sit: on its bottom), face to -Y."""
    s = M()
    sk = C("#c4b69c")
    z0 = 0.0 if sit else 0.16
    dc, sd = C(dress), rng.uniform(0, 50)
    tube(s, [(0, 0, z0), (0, 0, z0 + 0.03), (0, 0, z0 + 0.1), (0, 0, z0 + 0.155), (0, 0, z0 + 0.175)], [0.085, 0.08, 0.052, 0.045, 0.018], "homespun", sides=10, colfn=lambda f, th, co: mulc(dc, 0.8 + 0.3 * math.sin(th * 5) * (1 - f) + 0.3 * nz(co, 14, sd)), cap0="flat", cap_mat="homespun")
    for sx in (-1, 1):
        tube(s, [(sx * 0.03, 0, z0 + 0.15), (sx * 0.085, -0.02, z0 + 0.1), (sx * 0.1, -0.05, z0 + 0.045)], [0.02, 0.019, 0.017], "homespun", sides=6, colfn=lambda f, th, co: dc if f < 0.7 else sk, cap1="flat", cap_mat="homespun")
        lg = [(sx * 0.033, -0.03, 0.03), (sx * 0.04, -0.1, 0.03), (sx * 0.045, -0.17, 0.025), (sx * 0.05, -0.18, 0.055)] if sit else [(sx * 0.033, 0, 0.18), (sx * 0.035, 0, 0.09), (sx * 0.035, 0, 0.015), (sx * 0.037, -0.035, 0.012)]
        tube(s, lg, [0.02, 0.019, 0.019, 0.016], "homespun", sides=6, colfn=lambda f, th, co: mulc(sk, 0.9) if f < 0.6 else C("#4c4038"), cap1="flat", cap_mat="homespun")
    c = V((0, 0, z0 + 0.235))
    I.lathe(s, c, [(0, -0.07), (0.045, -0.055), (0.063, -0.005), (0.055, 0.042), (0, 0.068)], lambda co, n: mulc(sk, 0.85 + 0.15 * n.z - 0.1 * (n.y > 0)), "homespun", n=11)
    hc = C(hair)
    for q in range(11):
        a = 0.35 + q * (math.pi - 0.7) / 10
        o = flat(a)
        tube(s, [c + UP * 0.068, c + o * 0.055 + UP * 0.035, c + o * 0.07 - UP * 0.03, c + o * 0.075 - UP * rng.uniform(0.08, 0.12)], [0.014, 0.016, 0.013, 0.007], "homespun", sides=3, colfn=plain(mulc(hc, rng.uniform(0.8, 1.15))))
    tube(s, [c + V((-0.05, -0.03, 0.045)), c + V((0, -0.045, 0.055)), c + V((0.05, -0.03, 0.045))], [0.014, 0.016, 0.014], "homespun", sides=4, colfn=plain(hc))
    for sx, on in zip((-1, 1), eye):
        p = c + V((sx * 0.024, -0.058, 0.005))
        if on:
            R.ball(s, p, 0.009, C("#1c1814"), "homespun", 1, 1)
        else:  # only the thread is left
            for g in (-1, 1):
                line(s, [p + V((-0.007, -0.003, -0.007 * g)), p + V((0.007, -0.003, 0.007 * g))], 0.0018, "#2a221c", 3, "homespun")
    line(s, [c + V((-0.018, -0.057, -0.027)), c + V((0, -0.06, -0.031)), c + V((0.018, -0.057, -0.027))], 0.0025, "#6e3a34", 3, "homespun")
    into(m, s, at, r, k)


def paper(m, at, yaw=0.0, w=0.12, h=0.17, r=None, seal=False, tint="#c8c0a8", words=True):
    r = r or rot(z=yaw)
    tr = lambda x, y, z=0.0: V(at) + r @ V((x, y, z))  # noqa: E731
    n = r @ UP
    q = [tr(-w / 2, -h / 2), tr(w / 2, -h / 2), tr(w / 2, h / 2, 0.01), tr(-w / 2, h / 2)]
    quad(m, q, n, tint)
    quad(m, q[::-1], -n, mulc(C(tint), 0.6))
    if seal:
        R.ball(m, tr(0, 0, 0.004), 0.014, C("#6e2c26"), "detail", 0.4, 1)
    elif words:
        for k in range(4):
            y = h * (0.3 - k * 0.17)
            quad(m, [tr(-w * 0.36, y - 0.004, 0.005), tr(w * (0.36 - 0.12 * (k == 3)), y - 0.004, 0.005), tr(w * (0.36 - 0.12 * (k == 3)), y + 0.004, 0.008), tr(-w * 0.36, y + 0.004, 0.008)], n, "#6c6252")


def gen_lorn_camp(rng, v):
    """1 a family's last camp: two beds slept in, the small one between them made up neatly and never used; 2 two stools, a game half played on a log, one player's coat still on his seat."""
    m = M()
    patch(m, rng, (0, 0, 0), 2.1, 1.7, "#84765f", 0.015, 0.2, 24)
    if v == 0:
        firering(m, rng, (0, -0.95, 0.01))
        blanket(m, rng, (-0.95, 0.5, 0.02), 0.12, 0.8, 1.75, "#7c8078", turned=True)
        blanket(m, rng, (0.95, 0.5, 0.02), -0.1, 0.8, 1.75, "#8a7a70", turned=True)
        blanket(m, rng, (0.02, 0.72, 0.02), 0.02, 0.5, 0.95, "#8c7488", lump_=0.02)
        doll(m, rng, (0.02, 0.92, 0.07), rot(x=-1.45), 0.72, "#6c7c88")
        for x in (-0.55, 0.55):
            pole(m, rng, (x, -0.95, -0.15), (x * 0.96, -0.95, 0.85), 0.022, OLD, 5, 1)
        pole(m, rng, (-0.68, -0.95, 0.83), (0.66, -0.95, 0.85), 0.02, OLD, 5, 1)
        line(m, [(0.05, -0.95, 0.83), (0.05, -0.95, 0.55)], 0.007, IRON, 3, "metal_rust")
        pot(m, rng, (0.05, -0.95, 0.32), 0.15)
        for k, (x, y) in enumerate(((-0.75, -0.65), (0.78, -0.7), (0.62, -0.45))):
            I.lathe(m, (x, y, 0.03), [(0, 0), (0.07, 0), (0.11, 0.045), (0.09, 0.04), (0, 0.018)], lambda co, n: mulc(C("#9a8a72"), 0.75 + 0.3 * n.z), "planks", n=10)
        boot(m, rng, (-1.45, -0.1, 0.02), 0.2)
        boot(m, rng, (-1.3, -0.12, 0.02), 0.1)
        bag(m, rng, (1.7, 0.2, 0), 1.1)
        pole(m, rng, (1.75, -0.35, 0.03), (1.5, 0.5, 0.95), 0.02, OLD, 5, 1)  # his staff, leant on the sack
    else:
        GW.lying(m, rng, [V((-0.85, 0, 0.25)), V((-0.2, 0.03, 0.27)), V((0.4, 0, 0.25)), V((0.9, 0.02, 0.24))], 0.25, 0.22, moss=0.35, ends=("flat", "flat"))
        board(m, rng, (-0.32, 0, 0.53), (0.32, 0, 0.53), 0.5, 0.03, UP, "#a89a80", moss=0)
        for i in range(6):
            for j in range(5):
                if (i + j) % 2:
                    x, y = -0.25 + i * 0.1, -0.2 + j * 0.1
                    quad(m, [(x - 0.05, y - 0.05, 0.547), (x + 0.05, y - 0.05, 0.547), (x + 0.05, y + 0.05, 0.547), (x - 0.05, y + 0.05, 0.547)], UP, "#4c4238")
        for i, j, c in ((0, 1, 0), (1, 3, 0), (2, 2, 0), (3, 1, 1), (4, 3, 1), (5, 0, 1), (5, 2, 1), (1, 0, 0)):
            I.lathe(m, (-0.25 + i * 0.1, -0.2 + j * 0.1, 0.547), [(0.032, 0), (0.032, 0.018), (0, 0.02)], lambda co, n, c=c: C(("#c8bca0", "#6e3a34")[c]), "detail", n=8)
        for x, y in ((-0.05, -0.75), (0.1, 0.8)):
            I.lathe(m, (x, y, 0.38), [(0, 0), (0.17, 0), (0.175, 0.04), (0, 0.045)], wood(rng, OLD), "planks", n=11)
            for k in range(3):
                o = flat(k * 2.1 + 0.3)
                pole(m, rng, V((x, y, 0.39)) + o * 0.09, V((x, y, 0)) + o * 0.19, 0.02, OLD, 5, 1, 0)
        g = []
        for j in range(7):  # the coat over the stool
            t = j / 6
            g.append([V((0.1 + (i / 6 - 0.5) * (0.42 + 0.16 * abs(t - 0.4)), 0.8 + (t - 0.4) * 0.42 * (1 if abs(t - 0.4) < 0.45 else 0.9), 0.445 - max(0, abs(t - 0.4) * 1.1 - 0.2) * 0.75 - max(0, abs(i / 6 - 0.5) - 0.32) * 0.9)) for i in range(7)])
        drape(m, rng, g, "#6a6e72", out=lambda c: UP + V((0, c.y - 0.8, 0)))
        firering(m, rng, (1.35, -0.7, 0.01), 0.36)
        pot(m, rng, (1.38, -0.68, 0.17), 0.11)
        for x, y in ((-0.5, -0.12), (0.5, 0.15)):
            I.lathe(m, (x, y, 0.49), [(0.03, 0), (0.036, 0.075), (0.03, 0.075), (0.025, 0.05), (0, 0.05)], lambda co, n: C("#8c8474"), "detail", n=9)
        wax(m, rng, (0.45, -0.1, 0.49), 0.03, lit=False)
        bag(m, rng, (-1.35, 0.55, 0), 1.1, lie=True)
        blanket(m, rng, (-1.25, -0.55, 0.02), 1.2, 0.75, 1.5, "#7c7a6c")
        grasses(m, rng, [(-0.4, 0.45), (0.6, 0.42), (0.3, -0.4)], (0.25, 0.45))
    grasses(m, rng, rim(rng, 15, 2.15, 0.8, jit=0.08), (0.3, 0.55))
    return m


def chair_(m, rng, at, r=ID, tint=OLD):
    s = M()
    board(s, rng, (-0.2, 0, 0.44), (0.2, 0, 0.44), 0.38, 0.035, UP, tint)
    for sx in (-1, 1):
        for sy, h in ((-1, 0.43), (1, 0.95)):
            board(s, rng, (sx * 0.18, sy * 0.16, 0), (sx * 0.18, sy * (0.16 + 0.05 * (h > 0.5)), h), 0.035, 0.035, Y, tint)
    for z in (0.62, 0.86):
        board(s, rng, (-0.19, 0.2, z), (0.19, 0.2, z), 0.09, 0.02, Y, tint)
    into(m, s, at, r)


def longclock(m, rng, at, r=ID, tint="#7c6a5a"):
    """A tall clock, 1.7 m, stopped."""
    s = M()
    for z0, z1, w, d in ((0, 0.35, 0.22, 0.14), (0.35, 1.25, 0.16, 0.11), (1.25, 1.68, 0.21, 0.14)):
        c = wood(rng, tint, 0.2)
        p = [V((x * w, y * d, z)) for z in (z0, z1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for q, n in (((0, 1, 5, 4), -Y), ((1, 2, 6, 5), X), ((2, 3, 7, 6), Y), ((3, 0, 4, 7), -X), ((4, 5, 6, 7), UP), ((0, 1, 2, 3), -UP)):
            quad(s, [p[i] for i in q], n, c, "planks")
    I.lathe(s, (0, -0.142, 1.46), [(0.16, 0), (0.15, 0.012), (0, 0.012)], lambda co, n: C("#c0b89c"), "detail", n=14, axis=-Y)
    for a, ln in ((0.35, 0.12), (2.2, 0.08)):
        line(s, [(0, -0.158, 1.46), (math.sin(a) * ln, -0.158, 1.46 + math.cos(a) * ln)], 0.005, "#1c1814", 3)
    board(s, rng, (-0.24, 0, 1.7), (0.24, 0, 1.7), 0.32, 0.04, UP, tint, moss=0.2)
    into(m, s, at, r)


def cradle(m, rng, at, r=ID, tint="#a4947c", cloth_="#8c96a0"):
    s = M()
    for sy in (-1, 1):
        board(s, rng, (-0.4, sy * 0.22, 0.3), (0.4, sy * 0.22, 0.3), 0.3, 0.025, Y - UP * 0.25 * sy, tint)
    for x, h in ((-0.4, 0.62), (0.4, 0.42)):
        board(s, rng, (x, 0, 0.12), (x, 0, h), 0.46, 0.03, X, tint)
        pts = [V((x * 0.9, math.sin(t) * 0.36, 0.38 - math.cos(t) * 0.38)) for t in (-0.75, -0.4, 0, 0.4, 0.75)]
        tube(s, pts, [0.022] * 5, "planks", sides=4, colfn=plain(tint))
    dome(s, rng, (0.03, 0, 0.24), (0.38, 0.2, 0.15), lambda co, n: mulc(C(cloth_), 0.75 + 0.3 * n.z + 0.3 * nz(co, 7)), "homespun", 0.12, 2)
    dome(s, rng, (-0.27, 0, 0.32), (0.1, 0.16, 0.07), lambda co, n: mulc(C(LINEN), 0.8 + 0.3 * n.z), "homespun", 0.1, 1)
    into(m, s, at, r)


def gen_lorn_wagon(rng, v):
    """1 a covered wagon with a broken axle; they took the horse and left the clock; 2 a handcart: cradle, chair, everything they could push, and here they could not any more."""
    m = M()
    if v == 0:
        s = M()
        wagon(s, rng, 3.4, 1.55, 0.45, (2, 1, 1, 1), 0.62, wz=-0.22, shaft=True)
        n, k = 9, 9
        tint = C("#86847c")
        sd = rng.uniform(0, 50)
        hoop = lambda x, a, q=1.0: V((x, math.cos(a) * 0.8 * q, 0.42 + math.sin(a) * 1.0 * q))  # noqa: E731
        for i in range(5):
            x = -1.6 + i * 0.8
            tube(s, [hoop(x, a, 0.985) for a in np.linspace(0, math.pi, 10)], [0.02] * 10, "planks", sides=4, colfn=plain(OLD))
        g = [[hoop(-1.62 + 3.24 * i / k, math.pi * j / n) + V((0, 0, -0.1 * abs(math.sin(i / k * math.pi * 4)) * math.sin(math.pi * j / n) + 0.03 * nz((i, j, 0), 1, sd))) for i in range(k + 1)] for j in range(n + 1)]
        holes = {(6, 1), (6, 2), (7, 2), (7, 1), (8, 2), (7, 3), (2, 7), (3, 7), (2, 6), (8, 0), (8, 1), (5, 1)}
        k0 = len(s.faces)
        sheet(s, g, "canvas", lambda co, t: mulc(tint, 0.8 + 0.4 * nz(co, 1.7, sd)), 1.0, outward=lambda c: V((0, c.y, c.z - 0.4)), back=mulc(tint, 0.4), skip=lambda i, j: (i, j) in holes)
        loosen(s, k0)
        for i, j in ((6, 3), (7, 4), (2, 8)):
            ribbon(s, rng, g[j][i], 0.5, 0.12, "#98907c", 1.5, "canvas")
        into(m, s, (0, 0, 0.72), rot(z=0.1) @ rot(x=0.16, y=-0.05))
        wheel(m, rng, (-1.75, -1.55, 0.07), rot(z=0.5) @ rot(x=1.5), 0.56, spokes=8, gap=(9, 12), lost=(6,))
        longclock(m, rng, (1.0, -1.65, 0.0), rot(z=-0.35) @ rot(x=0.05, y=0.06))
        FF.crate(m, rng, (0.2, -1.55, 0), 0.24, 0.3)
        chair_(m, rng, (0.25, -2.35, 0.2), rot(z=1.0) @ rot(x=1.5))
        for q in range(3):
            paper(m, (0.5 + q * 0.25, -2.1 + 0.15 * q, 0.03), q * 1.1)
        patch(m, rng, (0, -0.2, 0), 2.2, 1.2, MUD, 0.012, 0.2)
        for y in (-1.0, 0.75):  # its tracks behind
            for q in range(6):
                quad(m, [(1.8 + q * 0.35, y - 0.06 + 0.02 * q, 0.02), (2.15 + q * 0.35, y - 0.04 + 0.02 * q, 0.02), (2.15 + q * 0.35, y + 0.08 + 0.02 * q, 0.02), (1.8 + q * 0.35, y + 0.06 + 0.02 * q, 0.02)], UP, mulc(C("#54483c"), 1 + 0.12 * q), "soil")
        prints(m, rng, trail(rng, (-2.6, -0.2), (-3.7, -0.5), 0.45, 0.16), "hoof", 0.9, 0.015)
        grasses(m, rng, rim(rng, 18, 2.3, 0.62), (0.35, 0.65))
    else:
        s = M()
        wagon(s, rng, 1.7, 1.0, 0.28, (0, 0, 0, 0), shaft=False)
        for sy in (-1, 1):
            wheel(s, rng, (0.1, sy * 0.68, -0.12), ID, 0.48, spokes=8)
            pole(s, rng, (-0.8, sy * 0.42, -0.1), (-1.9, sy * 0.34, 0.02), 0.028, OLD, 6, 2)
        board(s, rng, (0.1, -0.75, -0.12), (0.1, 0.75, -0.12), 0.07, 0.07, UP, BLACK)
        pole(s, rng, (-1.85, -0.4, 0.02), (-1.85, 0.4, 0.02), 0.022, OLD, 5, 1)
        cradle(s, rng, (-0.35, -0.05, 0.22), rot(z=0.15))
        chair_(s, rng, (0.45, 0.18, 1.12), rot(z=0.5) @ rot(x=2.7))
        blanket(s, rng, (0.4, 0, 0.26), 1.57, 0.85, 1.1, "#8a7a70", 0.28, pillow=False)
        line(s, [(-0.8, -0.52, 0.25), (-0.1, -0.3, 0.62), (0.4, 0.0, 0.62), (0.8, 0.52, 0.25)], 0.013)
        line(s, [(-0.8, 0.52, 0.25), (0.0, 0.3, 0.6), (0.4, 0.0, 0.64), (0.8, -0.52, 0.25)], 0.013)
        I.lathe(s, (0.7, -0.35, 0.02), [(0, 0), (0.13, 0), (0.15, 0.2), (0.14, 0.2), (0.12, 0.03), (0, 0.03)], wood(rng, OLD), "planks", n=10)
        into(m, s, (0, 0, 0.62), rot(z=-0.15) @ rot(y=-0.27))
        pot(m, rng, (0.95, -0.95, 0.12), 0.14, axis=(0.6, -0.5, 0.5))
        boot(m, rng, (-1.6, -0.75, 0.0), 1.2, 0.95)  # one shoe lost in the mud
        patch(m, rng, (-0.3, -0.1, 0), 1.6, 1.1, MUD, 0.012, 0.2)
        paper(m, (-0.7, -0.95, 0.03), 0.5)
        grasses(m, rng, rim(rng, 15, 1.7, 0.75), (0.3, 0.6))
        grasses(m, rng, [(0.1, -0.7), (0.15, 0.75)], (0.4, 0.6))
    return m


def gen_lorn_tent(rng, v):
    """One pole has given way. The boots stand before the door, the bed is made, the back is slit open with a knife from inside."""
    m = M()
    patch(m, rng, (0, -1.3, 0), 1.3, 0.85, "#84765f", 0.015, 0.2)
    A, B = V((0, -1.25, 1.75)), V((0.1, 1.25, 1.05))
    pole(m, rng, (0.02, -1.25, -0.2), (0, -1.25, 1.85), 0.035, OLD, 6, 2)
    pole(m, rng, (0.1, 1.3, -0.2), (0.12, 1.28, 0.62), 0.035, OLD, 6, 2, caps=("flat", "broken"))
    pole(m, rng, (0.2, 1.4, 0.1), (0.12, 1.2, 1.02), 0.033, OLD, 6, 2, caps=("broken", "flat"))
    s = rng.uniform(0, 50)
    n, k = 8, 6
    for sx in (-1, 1):
        g = []
        for j in range(n + 1):
            t = j / n
            top = A.lerp(B, t) - UP * 0.24 * math.sin(math.pi * t)
            w = 1.15 + 0.1 * math.sin(t * 5)
            foot_ = V((sx * w, -1.4 + 2.85 * t, 0.02))
            g.append([top.lerp(foot_, i / k) - UP * 0.2 * math.sin(math.pi * i / k) * (0.6 + 0.8 * t) - V((sx, 0, 0)) * 0.13 * math.sin(math.pi * i / k) + V((0, 0, 0.05 * nz((i, j, sx), 0.9, s))) for i in range(k + 1)])
        drape(m, rng, g, "#8a887e", "canvas", out=lambda c, sx=sx: V((sx, 0, 0.7)), back=0.45, skip=(lambda i, j: j == 6 and 1 <= i <= 4) if sx > 0 else (lambda i, j: (i, j) in ((5, 2),)))
    line(m, [A.lerp(B, t) - UP * 0.24 * math.sin(math.pi * t) + UP * 0.012 for t in np.linspace(0, 1, 9)], 0.016)
    for sx in (-1, 1):  # door flaps
        g = [[V((sx * (0.05 + 0.85 * i / 4) * (1 - 0.9 * (1 - j / 5)) + sx * 0.02, -1.28 - 0.28 * (4 - i) / 4 * (j / 5) - 0.04 * i, 1.72 - 1.68 * j / 5)) for i in range(5)] for j in range(6)]
        g = [[p + V((sx * 0.42 * (j / 5) * (1 - i / 4), 0, 0)) for i, p in enumerate(row)] for j, row in enumerate(g)]
        drape(m, rng, g, "#83817a", "canvas", out=lambda c: -Y, back=0.45)
    for p, q in (((0, -1.25, 1.8), (-0.25, -2.35, 0)), ((0.1, 1.25, 1.05), (0.3, 2.25, 0)), ((-1.2, -1.3, 0.1), (-1.6, -1.6, 0)), ((1.2, -1.3, 0.1), (1.6, -1.6, 0)), ((1.2, 1.4, 0.1), (1.55, 1.7, 0)), ((-1.2, 1.4, 0.1), (-1.55, 1.7, 0))):
        sagline(m, p, q, 0.05, 0.009)
        pole(m, rng, V(q) - UP * 0.15, V(q) + V((0, 0, 0.16)), 0.016, OLD, 5, 1, 0)
    blanket(m, rng, (-0.3, 0.05, 0.02), 0.0, 0.8, 1.8, "#7c8078", 0.03)
    boot(m, rng, (0.28, -1.5, 0.02), 0.1)
    boot(m, rng, (0.42, -1.51, 0.02), -0.05)
    L.lantern(m, rng, (-0.45, -1.65, 0.19), 1.0, "detail", "#383530")
    paper(m, (0.75, -1.75, 0.03), 0.4)
    knife = V((1.35, 0.8, 0.03))
    quad(m, [knife, knife + V((0.18, 0.04, 0.0)), knife + V((0.15, 0.07, 0.0)), knife + V((0, 0.035, 0))], UP, "#a4a4a0", "metal_rust")
    tube(m, [knife + V((0, 0.017, 0)), knife + V((-0.11, -0.01, 0))], [0.014, 0.014], "planks", sides=5, colfn=plain("#6c5a48"))
    grasses(m, rng, [(-1.35, y) for y in np.linspace(-1.2, 1.4, 6)] + [(1.35, y) for y in np.linspace(-1.2, 1.4, 6)] + [(0.0, 1.7), (0.6, 1.6)], (0.3, 0.55))
    return m


def gen_lorn_doll(rng, v):
    """1 set on a milestone to wait, a bunch of flowers in her lap, long dry; 2 put to bed under a dock leaf, a candle stub by her."""
    m = M()
    if v == 0:
        mega(m, rng, (0, 0.1, 0), 0.24, 0.17, 0.72, rot(0.03, 0.06, 0), 0.6, [[(-0.05, 0.42), (0, 0.52), (0.05, 0.42)], [(0, 0.52), (0, 0.24)]], cuts=5, tip=0.12)
        top, _ = L.hit(m, (0.02, 0.05, 3), (0, 0, -1))
        doll(m, rng, top - UP * 0.01 - Y * 0.03, rot(0.1, -0.1, 0.1), 1.05, "#707c84", sit=True, eye=(1, 0))
        for k in range(5):
            b = top + V((0.0, -0.13, 0.06))
            e = b + V((0.05 + 0.02 * k, -0.05 + 0.02 * k, 0.03 * (k % 2) + 0.03)) * 1.3
            tube(m, [b, e], [0.004, 0.003], "detail", sides=3, colfn=plain("#6c6a50"))
            petal_flower(m, rng, e, (UP * 0.5 + X * 0.6 - Y * 0.4).normalized(), 0.028, C("#a49c8c"), C("#5c5440"), n=5, cup=0.4)
        for k in range(3):
            p = V((-0.3 + 0.22 * k, -0.28, 0))
            tube(m, [p, p + UP * 0.16], [0.004, 0.003], "detail", sides=3, colfn=plain("#5c7450"))
            petal_flower(m, rng, p + UP * 0.16, UP, 0.03, C("#dfe4d8"), C("#a49c60"), n=6, cup=0.2)
        grasses(m, rng, rim(rng, 8, 0.4), (0.2, 0.42))
    else:
        patch(m, rng, (0, 0, 0), 0.42, 0.5, "#7c7058", 0.012, 0.15, 16)
        for x, y, a in ((-0.17, 0, 1.57), (0.17, 0, 1.57), (0, -0.27, 0)):  # a bed frame of sticks
            twig(m, rng, V((x, y, 0.03)) - flat(a) * 0.27, V((x, y, 0.03)) + flat(a) * 0.27, 0.014, sides=5)
        board(m, rng, (-0.15, 0.27, 0.0), (0.15, 0.27, 0.0), 0.22, 0.02, UP, OLD)
        dome(m, rng, (0, 0.17, 0.0), (0.11, 0.07, 0.05), lambda co, n: mulc(C(LINEN), 0.8 + 0.3 * n.z), "homespun", 0.08, 1)
        doll(m, rng, (0, -0.2, 0.045), rot(x=-1.5), 0.95, "#7a6470")
        for k in range(3):  # leaves for a blanket
            GF.bl(m, V((-0.08 + 0.08 * k, -0.27, 0.09)), V((0.05 * (k - 1), 1, 0.28)), 0.3, 0.17, "broad", GF.shade(rng, "#486448"), GF.shade(rng, "#6e8c60"), 0.35, 3)
        wax(m, rng, (0.27, 0.16, 0.0), 0.05, lit=True)
        I.lathe(m, (0.27, -0.02, 0.0), [(0.02, 0), (0.028, 0.035), (0.022, 0.035), (0, 0.012)], lambda co, n: C("#b8b0a0"), "detail", n=8)
        boulder(m, rng, (0.17, 0.13, 0.13), (-0.32, 0.25, 0), 0.6, 2, tint=STONE)
        grasses(m, rng, rim(rng, 9, 0.52, 1.0, (0, 0.05), 0.0, math.pi * 1.1), (0.2, 0.4))
    return m


def gen_lorn_boots(rng, v):
    """At the edge of the still water: boots side by side, a coat folded with care, spectacles on it, a letter under a stone."""
    m = M()
    patch(m, rng, (0, 0.2, 0), 1.7, 1.3, MUD, 0.015, 0.15, 24)
    pool(m, rng, (0.15, 0.65, 0), 1.15, 0.7, 0.035, lip=0.07)
    boot(m, rng, (-0.35, -0.42, 0.03), math.pi - 0.05, 1.15, "#64503e")
    boot(m, rng, (-0.18, -0.41, 0.03), math.pi + 0.04, 1.15, "#64503e")
    p = V((0.3, -0.52, 0.03))
    for k, (w, d, c) in enumerate(((0.25, 0.19, "#6a6c74"), (0.245, 0.185, "#666870"), (0.24, 0.18, "#6e7078"))):
        dome(m, rng, p + UP * (0.045 * k), (w, d, 0.065), lambda co, n, c=c: mulc(C(c), 0.7 + 0.35 * n.z + 0.2 * nz(co, 9)), "homespun", 0.05, 2, 0.6)
    q = p + V((0, -0.02, 0.165))
    for sx in (-1, 1):
        line(m, [q + V((sx * 0.035 + math.cos(t) * 0.025, math.sin(t) * 0.022, 0)) for t in [i * math.tau / 9 for i in range(10)]], 0.0035, "#a49468", 3, "metal_brass")
        line(m, [q + V((sx * 0.06, 0, 0)), q + V((sx * 0.055, 0.09, 0.004))], 0.003, "#a49468", 3, "metal_brass")
    line(m, [q - X * 0.011, q + X * 0.011], 0.003, "#a49468", 3, "metal_brass")
    paper(m, (0.72, -0.55, 0.035), 0.25, 0.17, 0.22)
    stone(m, rng, (0.74, -0.5, 0.075), (0.055, 0.045, 0.04), 0.4, moss=0.1)
    for k in range(3):  # bare feet went in; none came out
        x, y = -0.24 + 0.1 * k, -0.18 + 0.13 * k
        mark(m, oval_(x + 0.05 * (-1) ** k, y, 0.035, 0.08), 0.03 + 0.01 * k, "#3a3026")
    for x, y in ((-1.0, 0.8), (-0.7, 1.35), (0.9, 1.35), (1.4, 0.7), (0.3, 1.5)):
        GF.blades(m, rng, (x, y, 0), 4, 1.0, tone=("reed", "deep"), out=0.12)
    grasses(m, rng, rim(rng, 11, 1.65, 0.8, (0, 0.2)), (0.25, 0.5))
    return m


def gen_lorn_swing(rng, v):
    """A swing on an old tree. Notches on the trunk, a new one each harvest, a little higher; they stop at the height of a child of seven."""
    m = M()
    pts = [V(p) for p in ((-1.7, 0.2, -0.3), (-1.72, 0.2, 0.7), (-1.6, 0.18, 1.7), (-1.55, 0.2, 2.7), (-1.7, 0.25, 3.7))]
    GW.trunk(m, rng, pts, 0.36, 0.2, "bark_oak", GW.OAK, 12, 4, 0.08, 0.6, 7, 2.3, 0.7)
    bough = [V(p) for p in ((-1.6, 0.2, 2.75), (-1.0, 0.1, 3.05), (-0.2, 0.0, 3.1), (0.7, 0.0, 3.2), (1.5, 0.05, 3.55), (2.1, 0.1, 3.95))]
    limb(m, rng, bough, 0.17, 0.05, "bark_oak", GW.OAK, 8)
    lobes = [(V((2.1, 0.1, 4.2)), 0.85, 0.5), (V((1.2, -0.5, 4.1)), 0.7, 0.42), (V((-1.8, 0.4, 4.9)), 1.2, 0.8), (V((-2.7, 0.0, 4.2)), 0.95, 0.6), (V((-0.8, 0.5, 4.6)), 0.95, 0.6), (V((0.4, 0.5, 4.15)), 0.75, 0.42)]
    GW.lobed(m, rng, pts, 0.3, lobes[2:5], subs=2)
    for a, b in ((0.5, lobes[5][0]), (0.7, lobes[1][0])):
        p, d = point_on(bough, a)
        limb(m, rng, crook(rng, p, b, 4, 0.08), 0.06, 0.02, "bark_oak", GW.OAK, 5)
    GW.leafmass(m, rng, lobes, "broadleaf", tones(rng, "deep", "gloom", "green"), (0.5, 0.75), 1.35)
    xs, seat = (-0.22, 0.42), V((0.3, 0.12, 0.62))
    for x, dz in zip(xs, (0.0, -0.07)):
        top = V((x, 0, 3.02))
        e = V((x + 0.2, 0.12, 0.62 + dz))
        line(m, [top, top.lerp(e, 0.35) + V((0.012, 0, 0)), top.lerp(e, 0.7), e, e - UP * 0.07], 0.016, HEMP, 5)
        lash(m, (x, 0, 3.12), (1, 0, 0.1), 0.15, 3, 0.018)
    board(m, rng, (-0.12, 0.12, 0.6), (0.72, 0.12, 0.52), 0.2, 0.035, UP, "#a89c88", moss=0.6)
    patch(m, rng, (0.25, 0.1, 0), 0.6, 0.45, "#84765f", 0.015, 0.15, 18)
    for k in range(9):  # flowers have come up in the worn place
        p = V((0.25 + rng.uniform(-0.5, 0.5), 0.1 + rng.uniform(-0.35, 0.35), 0))
        h = rng.uniform(0.1, 0.2)
        tube(m, [p, p + UP * h], [0.004, 0.003], "detail", sides=3, colfn=plain("#5c7450"))
        petal_flower(m, rng, p + UP * h, UP, 0.032, C("#dfe4d8"), C("#a49c60"), n=6, cup=0.2)
    for k in range(6):
        z = 0.72 + k * 0.095
        p, nn = L.hit(m, (-1.6, -3, z), Y)
        s = nn.cross(UP).normalized()
        line(m, [p + nn * 0.01 - s * 0.09, p + nn * 0.012, p + nn * 0.01 + s * 0.09], 0.011, "#c4b698", 4)
    doll(m, rng, (-1.35, -0.42, 0.0), rot(-0.15, 0.1, 0.3), 0.85, "#7a6470", sit=True)
    grasses(m, rng, rim(rng, 8, 0.75, c=(-1.7, 0.2)) + rim(rng, 7, 0.8, 0.7, (0.25, 0.1)), (0.25, 0.5))
    return m


def gen_lorn_boat(rng, v):
    """A boat tied up in the middle of a meadow. The water went away one spring; the grass has come aboard, the rod is still out."""
    m = M()
    s = M()
    sec = ((-1.75, 0.3, 0.34, 0.16), (-1.2, 0.46, 0.26, 0.04), (-0.4, 0.55, 0.25, 0.0), (0.5, 0.55, 0.25, 0.0), (1.2, 0.46, 0.27, 0.05), (1.8, 0.3, 0.36, 0.18))  # x, half width, height, rise of the bottom
    c = wood(rng, "#8c948c", 0.35)
    for i, (a, b) in enumerate(zip(sec, sec[1:])):
        for sg in (-1, 1):
            for q0, q1 in ((0.0, 0.5), (0.5, 1.0)):
                if (i, sg, q0) == (2, -1, 0.5):
                    continue
                p = lambda e, q: V((e[0], sg * e[1] * (0.82 + 0.18 * q), e[3] + e[2] * q))  # noqa: E731,B023
                pts = [p(a, q0), p(b, q0), p(b, q1), p(a, q1)]
                quad(s, pts, (0, sg, 0), lambda x, n, k=1 - 0.12 * (q0 > 0): mulc(c(x + UP * 0.3, n), k), "planks", 0.6)
                quad(s, [x - Y * sg * 0.025 for x in pts], (0, -sg, 0), lambda x, n: mulc(c(x + UP * 0.3, n), 0.6), "planks", 0.6)
            board(s, rng, V((a[0], sg * a[1], a[3] + a[2])), V((b[0], sg * b[1], b[3] + b[2])), 0.06, 0.03, UP, OLD)
        q = [V((a[0], -a[1] * 0.82, a[3])), V((b[0], -b[1] * 0.82, b[3])), V((b[0], b[1] * 0.82, b[3])), V((a[0], a[1] * 0.82, a[3]))]
        quad(s, q, UP, lambda x, n: mulc(c(x + UP * 0.3, n), 0.65), "planks", 0.6)
        quad(s, q, -UP, "#3a3630", "planks", 0.6)
    for e, sg in ((sec[0], -1), (sec[-1], 1)):
        q = [V((e[0], -e[1] * 0.82, e[3])), V((e[0], e[1] * 0.82, e[3])), V((e[0] + sg * 0.05, e[1], e[3] + e[2])), V((e[0] + sg * 0.05, -e[1], e[3] + e[2]))]
        for g in (1, -1):
            quad(s, q, (sg * g, 0, 0), lambda x, n, g=g: mulc(c(x + UP * 0.3, n), 1 if g > 0 else 0.6), "planks", 0.6)
    for x in (-0.75, 0.75):
        board(s, rng, (x, -0.52, 0.21), (x, 0.52, 0.21), 0.24, 0.035, UP, OLD)
    into(m, s, (0, 0, 0.0), rot(z=0.12) @ rot(x=0.1, y=0.03))
    patch(m, rng, (0, 0, 0), 2.0, 0.95, "#74705c", 0.012, 0.12, 24)
    for p in ((-1.1, 0.05, 0.05), (-0.35, 0.15, 0.03), (0.15, -0.15, 0.03), (0.35, 0.2, 0.03), (1.2, 0.05, 0.08)):
        GF.blades(m, rng, p, 3, 0.75, tone=("grass", "deep"), out=0.15)
    for x, y in ((-1.9, 0.5), (-1.5, 0.85), (1.6, 0.85), (2.0, 0.3), (0.3, 0.85)):
        GF.blades(m, rng, (x, y, 0), 4, 0.95, tone=("reed", "grass"), out=0.12)
    pole(m, rng, (2.35, -0.1, -0.3), (2.4, -0.08, 0.95), 0.055, BLACK, 7, 2)
    sagline(m, (2.38, -0.1, 0.7), (1.85, 0.2, 0.5), 0.12, 0.014)
    lash(m, (2.38, -0.1, 0.7), UP, 0.055)
    pole(m, rng, (-0.55, -0.3, 0.12), (-0.2, -2.0, 0.85), 0.014, "#a49a80", 5, 2, 0.05, thin=0.4)
    line(m, [(-0.2, -2.0, 0.85), (-0.19, -2.08, 0.4), (-0.18, -2.1, 0.03)], 0.003, "#b8b4a4", 3)
    R.ball(m, (-0.18, -2.1, 0.05), 0.035, C("#6e3a34"), "detail", 1.2, 1)
    pole(m, rng, (0.7, -0.85, 0.05), (-1.0, -1.15, 0.06), 0.025, OLD, 6, 2)
    board(m, rng, (-0.95, -1.14, 0.06), (-1.5, -1.24, 0.06), 0.15, 0.025, UP, OLD)
    I.lathe(m, (0.78, -0.02, 0.27), [(0.27, 0.0), (0.16, 0.02), (0.12, 0.03), (0.11, 0.12), (0.08, 0.14), (0, 0.13)], lambda co, n: mulc(C("#a49c80"), 0.8 + 0.4 * nz(co, 8)), "straw", n=14, bump=0.04)
    I.lathe(m, (-0.1, -0.05, 0.05), [(0, 0), (0.12, 0), (0.15, 0.22), (0.14, 0.22), (0.11, 0.02), (0, 0.02)], wood(rng, OLD), "planks", n=10)
    grasses(m, rng, rim(rng, 14, 2.05, 0.5), (0.3, 0.55))
    return m


def gen_lorn_letterbox(rng, v):
    """Somebody still writes. Nobody fetches them: the box is full, they lie in the grass, the newest is held by a stone, its seal unbroken."""
    m = M()
    pts = pole(m, rng, (0, 0.03, -0.35), (0.13, 0.05, 1.12), 0.055, BLACK, 7, 3)
    s = M()
    w, d, h = 0.2, 0.13, 0.26
    c = wood(rng, "#8c948c", 0.5)
    for q, n in (([(-w, -d, 0), (w, -d, 0), (w, -d, h), (-w, -d, h)], -Y), ([(-w, d, 0), (w, d, 0), (w, d, h), (-w, d, h)], Y), ([(-w, -d, 0), (-w, d, 0), (-w, d, h), (-w, 0, h + 0.1), (-w, -d, h)], -X), ([(w, -d, 0), (w, d, 0), (w, d, h), (w, 0, h + 0.1), (w, -d, h)], X), ([(-w, -d, 0), (w, -d, 0), (w, d, 0), (-w, d, 0)], -UP)):
        quad(s, q, n, lambda p, nn: c(p + UP, nn), "planks", 1.2)
    for sy in (-1, 1):
        board(s, rng, (-w - 0.05, sy * 0.08, h + 0.055), (w + 0.05, sy * 0.08, h + 0.055), 0.22, 0.022, V((0, sy * 0.75, 1)), OLD, moss=0.8)
    quad(s, [(-0.14, -d - 0.003, 0.16), (0.14, -d - 0.003, 0.16), (0.14, -d - 0.003, 0.215), (-0.14, -d - 0.003, 0.215)], -Y, "#14100c")
    for k, (x, a, t) in enumerate(((-0.085, -0.75, 0.2), (0.0, -0.3, -0.25), (0.085, -0.95, 0.12))):  # they stick out of the slot
        paper(s, (x, -d - 0.045, 0.19 - 0.05 * abs(a)), 0, 0.085, 0.16, r=rot(-a, 0, t), seal=k == 1, words=False, tint=("#a89f88", "#c8c0a8", "#8f8873")[k])
    line(s, [(w + 0.01, -0.05, 0.05), (w + 0.03, -0.05, 0.12), (w + 0.03, -0.05, 0.3)], 0.007, RUST, 4, "metal_rust")
    quad(s, [(w + 0.03, -0.05, 0.24), (w + 0.03, 0.07, 0.26), (w + 0.03, 0.06, 0.31), (w + 0.03, -0.05, 0.31)], X, "#6e3a34", "metal_rust")
    quad(s, [(w + 0.028, -0.05, 0.24), (w + 0.028, 0.07, 0.26), (w + 0.028, 0.06, 0.31), (w + 0.028, -0.05, 0.31)], -X, "#6e3a34", "metal_rust")
    into(m, s, (0.13, 0.04, 1.08), rot(0.04, 0.12, 0.12))
    for k in range(17):
        a, q = rng.uniform(3.2, 6.4), rng.uniform(0.2, 0.75) ** 0.8
        old = rng.random()
        paper(m, V((0.1, 0, 0)) + flat(a) * q + UP * (0.03 + 0.006 * (k % 4)), r=rot(rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), rng.uniform(0, 6.28)), seal=k % 3 == 0, words=k % 3 == 1, tint="#%02x%02x%02x" % tuple(int(x * (0.6 + 0.45 * old)) for x in (200, 192, 168)))
    paper(m, (-0.42, -0.42, 0.035), 0.3, 0.14, 0.19, tint="#d4ccb4", seal=True)
    stone(m, rng, (-0.45, -0.36, 0.07), (0.06, 0.05, 0.045), 0.4, moss=0.1)
    wax(m, rng, (-0.62, -0.32, 0), 0.07)
    card(m, (0.12, 0.05, 0.05), UP, X, 0.75, 0.55, "ivy", leafc("ivy", rng), normal=-Y + UP * 0.4, segs=2, face=-Y)
    card(m, (0.1, 0.0, 0.5), UP + X * 0.15, X, 0.6, 0.4, "ivy", leafc("ivy", rng), normal=-Y + UP * 0.4, segs=2, face=-Y - X)
    grasses(m, rng, rim(rng, 10, 0.42, 1, (0, 0.12), 0, math.pi) + rim(rng, 6, 0.85, 0.9), (0.25, 0.5))
    return m


SETS = [("hound_den", gen_hound_den, 2), ("hound_bones", gen_hound_bones, 2), ("hound_chain", gen_hound_chain, 1), ("bull_pen", gen_bull_pen, 1), ("bull_wallow", gen_bull_wallow, 1), ("bull_skull", gen_bull_skull, 2),
        ("hog_wallow", gen_hog_wallow, 2), ("hog_rooting", gen_hog_rooting, 2), ("raven_nest", gen_raven_nest, 3), ("raven_post", gen_raven_post, 2), ("raven_tree", gen_raven_tree, 1),
        ("hareform", gen_hareform, 2), ("fox_earth", gen_fox_earth, 2), ("sheepfold", gen_sheepfold, 2), ("sheep_wool", gen_sheep_wool, 2), ("goat_rock", gen_goat_rock, 1), ("gourd_nest", gen_gourd_nest, 3), ("mandrake_bed", gen_mandrake_bed, 2),
        ("howe_mound", gen_howe_mound, 2), ("howe_stone", gen_howe_stone, 4), ("howe_ring", gen_howe_ring, 1), ("howe_door", gen_howe_door, 1), ("howe_chamber", gen_howe_chamber, 1), ("howe_offering", gen_howe_offering, 3),
        ("lorn_camp", gen_lorn_camp, 2), ("lorn_wagon", gen_lorn_wagon, 2), ("lorn_tent", gen_lorn_tent, 1), ("lorn_doll", gen_lorn_doll, 2), ("lorn_boots", gen_lorn_boots, 1), ("lorn_swing", gen_lorn_swing, 1), ("lorn_boat", gen_lorn_boat, 1),
        ("lorn_letterbox", gen_lorn_letterbox, 1)]

if __name__ == "__main__":
    P.run(fitted(SETS))

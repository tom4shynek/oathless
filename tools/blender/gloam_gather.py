"""Gloamfields: what the player gathers here, seven plain ores, eight herbs, six crops and two fibres, three of each.

  ore_*    to be told apart from 15 m by shape and colour: bogiron = a rusty crust on a black hummock, lead = grey shining cubes in a white seam,
           slate = blue-grey leaves standing on edge like books, chalk = a white round back with a row of black flints, salt = a pale rose
           pillar licked hollow, clay = a bank with clean spade cuts, jet = a shining black tree trunk in split shale
  herb_*, food_*, fibre_*   each a clear shape with one sign no wild plant of gloam_fields.py has (named in its generator)

  tools/blender/blend.sh tools/blender/gloam_gather.py [only=ore_,herb_mandrake]   (see gloam.py, docs/gloam/GLOAM_PLAN.md)"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gloam as P  # noqa: E402
from gloam import *  # noqa: E402,F403
from gloam import C, GREEN, I, PUMPKIN, R, W, WIND, _bm_box  # noqa: E402,F401
from gloam_fields import bl, cabbage, plain_log, pumpkin, rosette, shade, sheaf, stalk, tuber, turnip, vine, weeds, wind_up, leaf  # noqa: E402

V = Vector
R.OWN.update({"metal_galena": ("detail", False, 0.55, 0.38, None, 0), "gloss_salt": ("detail", False, 0.0, 0.42, None, 0), "gloss_jet": ("detail", False, 0.0, 0.2, None, 0), "gloss_clay": ("detail", False, 0.0, 0.42, None, 0)})
nz = lambda p, k=1.0, s=0.0: noise.noise(V(p) * k + V((s, s * 0.7, s * 0.3)))  # noqa: E731


# ================================================================ shared parts

def foot(m, rng, r=1.0, n=6, h=(0.28, 0.5)):
    for k in range(n):
        tuft(m, rng, flat(k * math.tau / n + rng.uniform(-0.3, 0.3)) * r * rng.uniform(0.9, 1.1), rng.uniform(*h), 2, spread=0.06)


def frame(z, yaw=0.0):
    """Rotation whose Z looks along z."""
    return V(z).normalized().to_track_quat("Z", "Y").to_matrix() @ Matrix.Rotation(yaw, 3, "Z")


def block(m, rng, at, q, half, mat, col, jag=0.12, bev=0.1, uv=0.8, sharp=25):
    """A broken block: a box with pushed corners. q = 3x3 rotation, col(co, n)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    for p in bm.verts:
        p.co = V([p.co[i] * half[i] * (1 + rng.uniform(-jag, jag)) for i in range(3)])
    if bev:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(half) * bev, segments=1, affect="EDGES")
    bmesh.ops.transform(bm, matrix=Matrix.Translation(V(at)) @ q.to_4x4(), verts=bm.verts)
    bm.normal_update()
    m.add_bm(bm, mat, box_uv(uv), col, sharp=math.radians(sharp))
    bm.free()


def plate(m, rng, at, q, rx, ry, th, mat, col, n=7, uv=0.9):
    """A split leaf of stone with a crooked, broken outline lying in the plane of q."""
    bm = bmesh.new()
    a0 = rng.uniform(0, 6)
    pts = []
    for k in range(n):
        a = a0 + (k + rng.uniform(-0.28, 0.28)) * math.tau / n
        r = rng.uniform(0.82, 1.08)
        c, s = math.cos(a), math.sin(a)
        e = (abs(c) ** 3 + abs(s) ** 3) ** (-1 / 3)  # rather square than round
        pts.append(V((c * e * rx * r, s * e * ry * r, 0)))
    lo = [bm.verts.new(p * rng.uniform(0.95, 1.03) - UP * th / 2) for p in pts]
    hi = [bm.verts.new(p * rng.uniform(0.93, 1.0) + UP * th / 2 * rng.uniform(0.75, 1.2)) for p in pts]
    bm.faces.new(lo[::-1])
    bm.faces.new(hi)
    for k in range(n):
        bm.faces.new((lo[k], lo[(k + 1) % n], hi[(k + 1) % n], hi[k]))
    bmesh.ops.transform(bm, matrix=Matrix.Translation(V(at)) @ q.to_4x4(), verts=bm.verts)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.normal_update()
    m.add_bm(bm, mat, box_uv(uv), col, sharp=math.radians(20))
    bm.free()


def mass(m, size, at, shape, mat, col, sub=3, uv=0.9, sharp=None):
    """A lump whose surface is moved by shape(unit direction) -> factor."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    for p in bm.verts:
        d = p.co.normalized()
        k = shape(d)
        p.co = V(at) + V((d.x * size[0] * k, d.y * size[1] * k, d.z * size[2] * k))
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(p.co.z < -0.12 for p in f.verts)], context="FACES")
    bm.normal_update()
    m.add_bm(bm, mat, box_uv(uv), col, sharp=sharp)
    faces = [(f.calc_center_median(), f.normal.copy(), f.calc_area()) for f in bm.faces]
    bm.free()
    return faces


def trumpet(m, at, d, prof, out, inn, n=7, mat="detail"):
    """A flower's bell or funnel, seen from both sides. prof = [(radius, height)]; out, inn = (foot, rim) colours."""
    d, at = V(d).normalized(), V(at)
    z1 = prof[-1][1]
    for pr, (a, b) in ((prof, out), ([(r * 0.93, z) for r, z in prof[::-1]], inn)):
        a, b = GREEN(a) if isinstance(a, str) else a, GREEN(b) if isinstance(b, str) else b
        I.lathe(m, at, pr, lambda co, nn, a=a, b=b: mixc(a, b, smooth01(max(0, (co - at).dot(d)) / z1)), mat, n=n, axis=d, bump=0.05)


# ================================================================ ores

def gen_ore_bogiron(rng, v):
    """Sign: a rust-red knobbly crust growing out of a black hummock, red water at its foot."""
    m = M()
    s = rng.uniform(0, 50)
    peat, rust, dark, ochre = GREEN("#7c746c"), GREEN("#5e3a2c"), GREEN("#2c201c"), GREEN("#7c573c")
    hs = [[((0, 0.1, 0), (0.95, 0.75, 0.42))], [((-0.35, 0.15, 0), (0.68, 0.6, 0.5)), ((0.6, -0.15, 0), (0.48, 0.42, 0.3))], [((0, 0.1, 0), (1.15, 0.5, 0.34))]][v]
    fc = []
    for c, sz in hs:
        fc += mass(m, sz, c, lambda d: 1 + 0.22 * nz(d, 1.7, s), "soil", lambda co, n: mixc(mulc(peat, 0.55 + 0.5 * max(0, n.z)), GREEN("#5c7444", 1.3), 0.75 * smooth01((n.z - 0.6) * 2 + nz(co, 2.5, s) * 2 - 0.35)), uv=1.3)
    want = lambda c, n: max(0.0, 0.25 + n.z * 0.3 - n.y * 0.9)  # noqa: E731
    big = R.seats(rng, fc, (11, 12, 13)[v], 0.2, want)
    for i, (p, n, _) in enumerate(big):  # the crust: clustered nodules, each a small cauliflower
        r = rng.uniform(0.1, 0.17) * (1.45 if i < 3 else 1)
        for j in range(4):
            o = rand_unit(rng)
            o = (o - n * min(0, o.dot(n))) * r * (0.0 if j == 0 else 0.85)
            base = mixc(rust, rng.choice((dark, ochre, dark)), rng.uniform(0.1, 0.7))
            q = rng.uniform(0, 40)
            rr = r * (1.0 if j == 0 else rng.uniform(0.45, 0.7))
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=2 if j == 0 else 1, radius=rr)
            for p_ in bm.verts:
                d = p_.co.normalized()
                p_.co = V(p) + o + d * rr * (1 + 0.34 * nz(d, 2.3, q))
            bm.normal_update()
            m.add_bm(bm, "gloss_clay" if j == 0 else "detail", box_uv(0.5), lambda co, nn: mulc(mixc(base, dark, smooth01(nz(co, 11, q) * 2.4 + 0.1)), 0.6 + 0.55 * max(0, nn.z)), sharp=math.radians(48))
            bm.free()
    a0 = (-1.4, -1.0, -1.9)[v]
    w = flat(a0) * (0.95, 1.0, 0.75)[v] + UP * 0.012
    ring_ = [w + V((math.cos(a) * 0.5 * (1 + 0.25 * nz(flat(a), 1.5, s)), math.sin(a) * 0.27 * (1 + 0.25 * nz(flat(a), 1.5, s)), 0)) for a in [i * math.tau / 14 for i in range(14)]]
    for k in range(14):  # iron water with its skin
        a, b = ring_[k], ring_[(k + 1) % 14]
        m.face([m.v(w), m.v(a), m.v(b)], [(0, 0), (0.2, 0), (0.2, 0.2)], [GREEN("#181412"), GREEN("#40281e"), GREEN("#40281e")], "gloss_water", [UP] * 3)
    for k in range(4):
        q = flat(k * 1.6 + 0.4) * 0.85
        for j in range(7):
            bl(m, q + flat(j) * 0.03, flat(j * 2.4) * 0.4 + UP, rng.uniform(0.35, 0.55), 0.03, "strap", "#3c5838", "#74906c", 0.9, 2)
    return m


def outcrop(m, rng, v, moss=0.45, tint="#ffffff", k=1.0, stain=None):
    """Mother rock: a broad back (1), a standing stone (2), two together (3) -> faces, seam(co) 0..1"""
    n = V([(0.75, 0.2, 0.6), (0.9, 0.2, 0.35), (-0.55, 0.3, 0.75)][v % 3]).normalized()
    c = V([(0, -0.1, 0.45), (0, -0.1, 0.7), (0.05, -0.2, 0.36)][v % 3]) * k
    s = rng.uniform(0, 50)
    seam = lambda co, w=0.3: max(0.0, 1 - abs((V(co) - c).dot(n) + 0.15 * nz(co, 1.6, s)) / (w * k))  # noqa: E731
    st = (lambda co, nn: (stain(co), 1.3 * smooth01(seam(co, 0.34) * 1.6))) if stain else None
    big = [((1.05, 0.85, 0.66), (0, 0, 0)), ((0.72, 0.62, 1.02), (0, 0, 0)), ((0.78, 0.68, 0.56), (-0.42, 0.05, 0))][v % 3]
    small = [((0.36, 0.3, 0.24), (-1.0, -0.5, 0)), ((0.42, 0.38, 0.3), (0.82, -0.32, 0)), ((0.58, 0.5, 0.38), (0.72, -0.25, 0))][v % 3]
    f = boulder(m, rng, V(big[0]) * k, V(big[1]) * k, moss, 3, tint=tint, stain=st, turn=False)
    g = boulder(m, rng, V(small[0]) * k, V(small[1]) * k, moss, 2, tint=tint, stain=st if v % 3 == 2 else None, turn=False)
    return f + (g if v % 3 == 2 else []), seam


def on_seam(rng, f, seam, n, gap, w=0.3, front=0.6):
    return R.seats(rng, f, n, gap, lambda c, nn: seam(c, w) ** 1.5 * max(0.05, 0.35 + nn.z * 0.5 - nn.y * front))


def gen_ore_lead(rng, v):
    """Sign: a white seam of spar through mossy stone, heavy blue-grey cubes in it that shine like a knife."""
    m = M()
    f, seam = outcrop(m, rng, v, 0.5, stain=lambda co: mixc(GREEN("#d8d8d0"), GREEN("#a8a49c"), 0.5 + nz(co, 5)))
    for i, (p, n, _) in enumerate(on_seam(rng, f, seam, 11, 0.17, 0.26)):  # the spar stands out a little
        R.lump(m, rng, p, n, rng.uniform(0.1, 0.17), "gloss_salt", lambda co, nn: mulc(GREEN("#c4c4bc"), 0.62 + 0.4 * max(0, nn.z) + 0.3 * nz(co, 9)), cuts=6, sub=1, stretch=(1.4, 0.9, 0.6), sink=0.3)
    lo, hi = GREEN("#343a42"), GREEN("#7c8692")
    for i, (p, n, _) in enumerate(on_seam(rng, f, seam, (9, 9, 10)[v], 0.23, 0.26)):
        q = frame(V(n) + UP * 0.3 + rand_unit(rng) * 0.2, rng.uniform(0, 1.5))
        s = rng.uniform(0.05, 0.1) * (1.7 if i < 3 else 1)
        for j in range(3 if i < 6 else 2):  # one grown through the other
            o = V(((0, 0, 0.0), (0.75, 0.5, 0.45), (-0.55, 0.65, 0.7))[j]) * s
            g = rng.uniform(0.85, 1.15)
            block(m, rng, V(p) + q @ o, q, V((1, 1, 1)) * s * (1, 0.62, 0.5)[j], "metal_galena", lambda co, nn, g=g: mulc(mixc(lo, hi, smooth01(0.35 + 0.65 * nn.z)), g), 0.04, 0.08)
    for i in range(4):
        block(m, rng, flat(-2.2 + i * 0.7) * 1.05 + UP * 0.03, frame(rand_unit(rng)), V((1, 1, 1)) * rng.uniform(0.035, 0.055), "metal_galena", lambda co, nn: mixc(lo, hi, 0.4 + 0.5 * max(0, nn.z)), 0.05, 0.08)
    foot(m, rng, 1.0)
    return m


def gen_ore_slate(rng, v):
    """Sign: blue-grey leaves of stone standing on edge like a shelf of books pushed over. 1 leaning fan, 2 upright and split open, 3 lying in steps."""
    m = M()
    s = rng.uniform(0, 40)
    tone = lambda g: (lambda co, n: mixc(mulc(mixc(GREEN("#58646e"), GREEN("#8a949a"), smooth01(0.45 + nz(co, 2.2, s) + 0.35 * n.z)), g * (0.55 + 0.45 * smooth01(co.z * 2.5 + 0.2))), GREEN("#587048", 1.25), 0.55 * smooth01((n.z - 0.55) * 2 + nz(co, 3, s) * 1.6 - 0.35)))  # noqa: E731
    if v < 2:
        n = 11 if v == 0 else 9
        for k in range(n):
            t = k / (n - 1)
            lean = (0.95 - 0.5 * t) if v == 0 else (0.3 - 0.75 * t + 0.12 * (k % 2))  # from upright
            nrm = V((math.cos(lean), rng.uniform(-0.06, 0.06), math.sin(lean)))
            if v == 1:
                nrm = V((math.cos(lean), -0.18, math.sin(lean)))
            q = frame(nrm, 0)
            q = Matrix((q @ Y, nrm.normalized().cross(q @ Y), nrm.normalized())).transposed()  # x = level edge
            up = nrm.normalized().cross(V((0, 1, 0))).normalized()
            up = up if up.z > 0 else -up
            q = Matrix((nrm.normalized().cross(up) * -1, up, nrm.normalized())).transposed()
            h = (0.75 + 0.5 * math.sin(math.pi * (0.2 + 0.7 * t))) * rng.uniform(0.82, 1.12) * (1.0 if v == 0 else 1.22)
            x = (-0.75 + 1.45 * t) if v == 0 else (-0.55 + 1.1 * t)
            plate(m, rng, V((x, rng.uniform(-0.07, 0.07) + (0.12 if v else 0), -0.12)) + up * h * 0.5, q, rng.uniform(0.42, 0.6) * (1 - 0.3 * abs(t - 0.45)), h * 0.55, rng.uniform(0.06, 0.12), "greystone", tone(rng.uniform(0.82, 1.15)), 8)
    else:
        for k in range(10):
            t = k / 9
            q = Matrix.Rotation(0.18 + rng.uniform(-0.04, 0.04), 3, "Y") @ Matrix.Rotation(0.12, 3, "X") @ Matrix.Rotation(rng.uniform(-0.3, 0.3), 3, "Z")
            sz = 1.05 - 0.62 * t
            plate(m, rng, V((-0.2 * t + rng.uniform(-0.1, 0.1), 0.35 * t, 0.02 + 0.78 * t)), q, sz * rng.uniform(0.85, 1.1), sz * 0.72, rng.uniform(0.07, 0.12), "greystone", tone(rng.uniform(0.82, 1.15)), 8)
    for k in range(6):  # split off, lying about
        a = -2.7 + k * 0.5
        plate(m, rng, flat(a) * rng.uniform(0.95, 1.25) + UP * 0.03, frame(UP + rand_unit(rng) * 0.25, rng.uniform(0, 3)), rng.uniform(0.12, 0.24), rng.uniform(0.1, 0.16), 0.035, "greystone", tone(1.12), 6)
    foot(m, rng, 1.0)
    return m


def gen_ore_chalk(rng, v):
    """Sign: a soft white back, a string of black flints through it, white lumps broken off."""
    m = M()
    s = rng.uniform(0, 50)
    white, grey, moss = GREEN("#a8a89e"), GREEN("#6c6c62"), GREEN("#6c8454")

    def tone(co, n):
        c = mixc(white, grey, smooth01(0.1 + 1.1 * nz(co, 2.4, s) + 0.5 * (0.22 - co.z) + 0.7 * max(0, math.sin(co.z * 26 + 3 * nz(co, 2, s)) - 0.75)))
        c = mulc(c, 0.62 + 0.38 * smooth01(co.z * 2.4 + 0.25))
        return mixc(c, moss, 0.8 * smooth01((n.z - 0.72) * 3 + nz(co, 1.8, s + 9) * 1.8 - 0.3))
    bs = [[((1.1, 0.85, 0.7), (0, 0.05, 0.12))], [((0.7, 0.62, 1.0), (-0.1, 0.05, 0.2)), ((0.5, 0.45, 0.42), (0.75, -0.2, 0.05))], [((0.75, 0.65, 0.55), (-0.5, 0.1, 0.1)), ((0.68, 0.6, 0.72), (0.5, 0.1, 0.12))]][v]
    fc = []
    for i, (sz, at) in enumerate(bs):
        front = 0.62  # a bite taken out of the front with a pick
        fc += mass(m, sz, at, lambda d, i=i: (1 + 0.3 * nz(d, 1.7, s + i * 7) + 0.12 * nz(d, 4.5, s) + 0.035 * (1 if math.sin(d.z * 15 + 2 * nz(d, 1.5, s)) > 0 else -1)) * min(1.0, 0.72 / max(0.01, -d.y * 0.92 + d.x * (0.35 if i == 0 else -0.3)), 0.8 / max(0.01, d.z * 0.9 + 0.35 * d.x)), "detail", tone, sub=4, uv=0.7, sharp=math.radians(30))
    z0 = (0.42, 0.62, 0.38)[v]
    fl = [f for f in fc if abs(f[0].z - z0 - 0.1 * f[0].x) < 0.1]
    for p, n, _ in R.seats(rng, fl, (11, 9, 12)[v], 0.15, lambda c, nn: max(0.02, 0.3 - nn.y)):  # flints, bone-white skin where they are broken
        R.lump(m, rng, p, n, rng.uniform(0.06, 0.1), "gloss_flint", lambda co, nn: mulc(GREEN("#2c2c2e"), 0.7 + 0.7 * max(0, nn.z)), cuts=4, sub=1, stretch=(1.3, 0.9, 0.9), sink=0.25)
    for k in range(6):
        p = flat(-2.6 + k * 0.42) * rng.uniform(0.95, 1.3)
        r = rng.uniform(0.07, 0.16)
        R.lump(m, rng, V((p.x, p.y, 0.0)), UP, r, "detail", lambda co, nn: mulc(white, 0.62 + 0.38 * max(0, nn.z)), cuts=6, sub=1, stretch=(1.2, 1, 0.8), sink=0.1)
    foot(m, rng, 1.05)
    return m


def gen_ore_salt(rng, v):
    """Sign: a pale rose pillar in soft bands, licked into waves and hollows by the beasts, small clear cubes at its foot. 1 one pillar, 2 with a hole through, 3 three low stumps."""
    m = M()
    s = rng.uniform(0, 50)
    rose, white, grey = GREEN("#94807c"), GREEN("#b0aaa4"), GREEN("#6c6462")
    band = lambda co: mixc(mixc(rose, white, smooth01(0.5 + 0.75 * math.sin(co.z * 24 + 2.5 * nz(co, 1.6, s)))), grey, 0.7 * smooth01(0.25 - co.z * 1.2 + nz(co, 3, s) * 0.5))  # noqa: E731
    tone = lambda co, n: mulc(band(co), 0.68 + 0.36 * max(0, n.z))  # noqa: E731

    def pillar(at, r, h, seed, n=16, rows=11):
        at = V(at)
        g = []
        for i in range(rows + 1):
            t = i / rows
            w = 1.12 - 0.42 * math.sin(math.pi * min(1, t * 1.15)) ** 1.4 if t < 0.8 else 0.0
            w = 0.98 - 0.36 * math.exp(-((t - 0.5) / 0.2) ** 2) + (0.18 * (1 - t) ** 3)
            w *= math.sqrt(max(0.0, 1 - max(0, (t - 0.66) / 0.34) ** 2.2))
            row = []
            for j in range(n):
                o = flat(j * math.tau / n)
                k = w * (1 + 0.24 * nz(o * 0.9 + UP * t * 1.6, 1.4, seed) - 0.3 * max(0, nz(o * 1.4 + UP * t * 2.2, 1.7, seed + 5)))
                row.append(at + o * r * k + V((0.16 * h * nz((t * 1.3, seed, 0), 1), 0, t * h - 0.08)))
            g.append(row + [row[0]])
        c = lambda q: V((at.x, at.y, q.z))  # noqa: E731
        G.sheet(m, g[:-1], "gloss_salt", lambda co, t: tone(co, UP * 0.6), 0.8, outward=lambda q: q - c(q) + UP * 0.1)
        top = sum(g[-1], V()) / len(g[-1])
        for a, b in zip(g[-2], g[-2][1:]):
            m.face([m.v(a), m.v(b), m.v(top)], [(0, 0), (0.1, 0), (0, 0.1)], [tone(a, UP), tone(b, UP), white], "gloss_salt", [((a - top) * 0.6 + UP).normalized(), ((b - top) * 0.6 + UP).normalized(), UP])
    if v == 0:
        boulder(m, rng, (0.95, 0.75, 0.3), (0.05, 0.1, 0), 0.5, 2)
        pillar((-0.05, 0, 0.1), 0.5, 1.25, s)
        pillar((0.62, -0.15, 0.0), 0.3, 0.62, s + 3, 12, 8)
    elif v == 1:  # two that lean together and have grown into an arch
        boulder(m, rng, (1.0, 0.65, 0.26), (0, 0.1, 0), 0.5, 2)
        n = 14
        pts = [V((0.62 * math.cos(math.pi * (1 - i / n)), 0.05 * math.sin(i), 0.02 + 1.08 * math.sin(math.pi * i / n) ** 0.8)) for i in range(n + 1)]
        tube(m, pts, [0.36 - 0.13 * math.sin(math.pi * i / n) ** 0.6 + 0.03 * math.sin(i * 1.9) for i in range(n + 1)], "gloss_salt", sides=11, colfn=lambda f, th, co: tone(co, UP * math.sin(th) * 0.8), rfn=lambda i, th: 1 + 0.12 * math.sin(th * 3 + i * 0.7) + 0.08 * math.sin(th * 2 - i))
    else:
        boulder(m, rng, (1.05, 0.7, 0.24), (0, 0.15, 0), 0.5, 2)
        for x, y, r, h in ((-0.55, 0.05, 0.34, 0.82), (0.1, 0.12, 0.38, 0.6), (0.68, -0.05, 0.3, 0.92)):
            pillar((x, y, 0.05), r, h, s + x * 9, 13, 8)
    for k in range(9):
        p = flat(-2.7 + k * 0.29) * rng.uniform(0.6, 1.1)
        r = rng.uniform(0.05, 0.1)
        block(m, rng, p + UP * r * 0.7, frame(UP + rand_unit(rng) * 0.4, rng.uniform(0, 3)), V((r, r, r)), "gloss_salt", lambda co, n: mulc(white, 0.7 + 0.35 * max(0, n.z)), 0.06, 0.1)
    foot(m, rng, 1.05, 5)
    return m


def spade(m, rng, a, d, ln=1.05):
    a, d = V(a), V(d).normalized()
    c = C("#94887a")
    tube(m, [a, a + d * ln * 0.5, a + d * ln], [0.019, 0.017, 0.018], "bark_dead", sides=6, colfn=lambda f, th, co: c)
    sd = d.cross(Y).normalized()
    tube(m, [a + d * ln - sd * 0.075, a + d * ln + sd * 0.075], [0.017, 0.017], "bark_dead", sides=6, colfn=lambda f, th, co: c, cap0="flat", cap1="flat", cap_mat="bark_dead")
    q = Matrix((sd, d.cross(sd), d)).transposed()
    block(m, rng, a - d * 0.1, q, (0.085, 0.011, 0.15), "metal_rust", lambda co, n: mixc(GREEN("#5c5048"), GREEN("#7c4c38"), smooth01(0.4 + nz(co, 12))), 0.02, 0.2)


def gen_ore_clay(rng, v):
    """Sign: a bank opened with a spade: straight cuts, smooth wet steps, the cut blocks lying before it."""
    m = M()
    s = rng.uniform(0, 50)
    W_, D, H = [(1.15, 0.85, 0.72), (0.95, 0.9, 0.95), (1.35, 0.8, 0.52)][v]
    wet, pale = GREEN(("#5c483c", "#605648", "#584840")[v]), GREEN(("#806854", "#807664", "#7c6456")[v])
    cx0, cx1 = [(-0.55, 0.6), (-0.5, 0.45), (-0.85, 0.35)][v]
    steps = [[(-0.75, 0.05), (-0.42, 0.26), (-0.1, 0.48)], [(-0.8, 0.04), (-0.5, 0.3), (-0.2, 0.58)], [(-0.7, 0.03), (-0.3, 0.24)]][v]
    xs = sorted([-W_ + 2 * W_ * i / 14 for i in range(15) if all(abs(-W_ + 2 * W_ * i / 14 - c) > 0.06 for c in (cx0, cx1))] + [c + e for c in (cx0, cx1) for e in (-0.012, 0.012)])
    ys = sorted([-D + 2 * D * i / 11 for i in range(12) if all(abs(-D + 2 * D * i / 11 - (y + 0.0)) > 0.05 for y, _ in steps + [(steps[-1][0] + 0.32, 0)])] + [y + e for y, _ in steps + [(steps[-1][0] + 0.32, 0)] for e in (-0.012, 0.012)])
    yb = steps[-1][0] + 0.32

    def mound(x, y):
        r = min(1.0, math.hypot(x / W_, (y - 0.05) / D))
        return H * (math.cos(math.pi * r) * 0.5 + 0.5) ** 0.62 * (1 + 0.28 * nz((x, y, 0), 1.9, s)) - 0.1 * r ** 3

    def z(x, y):
        h = mound(x, y)
        if cx0 < x < cx1 and y < yb:
            lv = -0.02
            for y0, zz in steps:
                if y > y0:
                    lv = zz + 0.05 * nz((x, y0 * 9, 0), 2.2, s)
            return min(h, lv + 0.012 * nz((x, y, 0), 5, s)), h > lv + 0.02
        return h, False
    def rim(x, y):  # what lies outside is drawn in to the round foot
        q = math.hypot(x / W_, (y - 0.05) / D) / (0.94 + 0.07 * math.sin(math.atan2(y, x) * 5 + s))
        return (x / q, 0.05 + (y - 0.05) / q) if q > 1 else (x, y)
    g = [[(V((*rim(x, y), 0)), *z(*rim(x, y))) for x in xs] for y in ys]
    for a, b in zip(g, g[1:]):
        for i in range(len(xs) - 1):
            q = [a[i], a[i + 1], b[i + 1], b[i]]
            pts = [V((p.x, p.y, h)) for p, h, _ in q]
            n = (pts[2] - pts[0]).cross(pts[3] - pts[1])
            if n.length < 1e-5:
                continue
            n.normalize()
            cut = sum(c for *_, c in q) >= 1 or n.z < 0.35
            if cut:
                cc = [mulc(mixc(wet, pale, smooth01(0.35 + nz(p, 6, s) + 0.4 * n.z)), (0.75 + 0.35 * max(0, n.z)) * (0.9 + 0.1 * math.sin(p.z * 60))) for p in pts]
            else:
                cc = [mixc(mulc(GREEN("#8c8478"), 0.6 + 0.4 * n.z), GREEN("#5c7444", 1.35), 0.85 * smooth01(0.55 + nz(p, 2.2, s) * 1.6)) for p in pts]
            m.face([m.v(p) for p in pts], [(p.x * 0.8, (p.y + p.z) * 0.8) for p in pts], cc, "gloss_clay" if cut else "soil", [n] * 4)
    tone = lambda co, n: mulc(mixc(wet, pale, 0.5 + nz(co, 6, s)), 0.7 + 0.4 * max(0, n.z))  # noqa: E731
    k_ = (6, 5, 7)[v]
    for k in range(k_):
        if v == 1 or k < 3:
            at = V((-0.35 + 0.33 * (k % 3) + (0.16 if k > 2 else 0), -D - 0.12 + 0.02 * k, 0.085 + 0.165 * (k // 3)))
            yaw = rng.uniform(-0.15, 0.15)
        else:
            at, yaw = V((0.45 + 0.28 * (k - 3), -D + 0.2 - 0.22 * (k % 2), 0.08)), rng.uniform(0, 3)
        block(m, rng, at, Matrix.Rotation(yaw, 3, "Z"), (0.15, 0.1, 0.08), "gloss_clay", tone, 0.07, 0.16)
    if v < 2:
        spade(m, rng, V((cx1 - 0.18, steps[0][0] + 0.2, steps[0][1] + 0.12)), V((0.18, -0.1, 1)))
    for k in range(6):
        a = 0.2 + k * 0.52
        tuft(m, rng, flat(a) * 0.62 * W_ + UP * mound(math.cos(a) * 0.62 * W_, math.sin(a) * 0.62 * W_), rng.uniform(0.28, 0.45), 2, spread=0.08)
    return m


def gen_ore_jet(rng, v):
    """Sign: a tree turned to shining black, lying in split pale shale. 1 a trunk across, 2 a standing stump, 3 broken in three."""
    m = M()
    s = rng.uniform(0, 50)
    shale = lambda g: (lambda co, n: mixc(mulc(GREEN("#908a80"), g * (0.55 + 0.45 * smooth01(co.z * 3 + 0.3)) * (0.8 + 0.25 * max(0, n.z))), GREEN("#587048", 1.2), 0.5 * smooth01((n.z - 0.6) * 2 + nz(co, 3, s) * 1.8 - 0.4)))  # noqa: E731
    for k in range(9):
        t = k / 8
        sz = (1.08 - 0.42 * t) * (1 if v != 1 else 0.85)
        q = Matrix.Rotation(-0.14 + rng.uniform(-0.05, 0.05), 3, "Y") @ Matrix.Rotation(0.16, 3, "X") @ Matrix.Rotation(rng.uniform(-0.35, 0.35), 3, "Z")
        plate(m, rng, V((0.1 * math.sin(k * 2.1), 0.05 + 0.22 * t, 0.0 + 0.4 * t)), q, sz * rng.uniform(0.85, 1.08), sz * 0.68, rng.uniform(0.05, 0.085), "greystone", shale(rng.uniform(0.8, 1.15)), 8)
    lo, hi = GREEN("#0c0c10"), GREEN("#3c4048")

    def trunk(pts, r0, r1, n=9):
        pts = [V(p) for p in pts]
        N_ = 9
        rows = []
        for i in range(N_ + 1):
            p, d = point_on(pts, min(0.9999, i / N_))
            x = d.orthogonal().normalized()
            y = d.cross(x)
            r = r0 + (r1 - r0) * i / N_
            rows.append([p + (x * math.cos(j * math.tau / n) + y * math.sin(j * math.tau / n)) * r * (1 + 0.3 * nz((j * 1.7, i * 0.55, 0), 1.0, s)) for j in range(n)])
        for i in range(N_):
            for j in range(n):
                q = [rows[i][j], rows[i][(j + 1) % n], rows[i + 1][(j + 1) % n], rows[i + 1][j]]
                nn = (q[1] - q[0]).cross(q[2] - q[0]).normalized()
                c0 = sum(rows[i], V()) / n
                if nn.dot(q[0] - c0) < 0:
                    q, nn = q[::-1], -nn
                g = (0.0, 0.5, 0.15, 0.35, 0.05, 0.45, 0.2, 0.6, 0.1, 0.3)[j % 10] + 0.12 * nz((i * 0.9, j, 0), 1, s) + 0.3 * max(0, nn.z)
                m.face([m.v(p) for p in q], [(p.x, p.z) for p in q], [mixc(lo, hi, g)] * 4, "gloss_jet", [nn] * 4)
        for row, sg in ((rows[0], -1), (rows[-1], 1)):  # broken like glass, the year rings still to be seen
            d = (sum(rows[-1], V()) - sum(rows[0], V())).normalized() * sg
            c = sum(row, V()) / n
            prev = row
            for q, h, col in ((0.72, 0.02, hi), (0.68, 0.05, lo), (0.36, 0.03, hi), (0.0, 0.06, lo)):
                cur = [c.lerp(p, q) + d * h for p in row]
                for j in range(n):
                    f = [prev[j], prev[(j + 1) % n], cur[(j + 1) % n], cur[j]] if q else [prev[j], prev[(j + 1) % n], cur[j]]
                    nn = (f[1] - f[0]).cross(f[2] - f[0])
                    nn = nn.normalized() if nn.length > 1e-9 else d
                    if nn.dot(d) < 0:
                        f, nn = f[::-1], -nn
                    m.face([m.v(p) for p in f], [(p.x, p.z) for p in f], [mulc(col, rng.uniform(0.7, 1.3))] * len(f), "gloss_jet", [nn] * len(f))
                prev = cur
    if v == 0:
        trunk([(-1.0, -0.2, 0.34), (-0.3, -0.18, 0.5), (0.4, -0.08, 0.52), (1.02, 0.05, 0.4)], 0.25, 0.19)
        trunk([(0.25, -0.15, 0.55), (0.42, -0.4, 0.78), (0.5, -0.5, 0.92)], 0.11, 0.07, 6)
    elif v == 1:
        trunk([(0, 0, 0.1), (0.03, 0, 0.6), (-0.06, -0.02, 1.25)], 0.36, 0.24, 10)
        for a in (-2.6, -1.3, -0.3, 1.2):
            trunk([flat(a) * 0.2 + UP * 0.42, flat(a) * 0.5 + UP * 0.28, flat(a + 0.2) * 0.85 + UP * 0.12], 0.13, 0.06, 6)
    else:
        trunk([(-1.0, -0.05, 0.3), (-0.7, -0.08, 0.42), (-0.38, -0.12, 0.46)], 0.24, 0.23)
        trunk([(-0.2, -0.22, 0.52), (0.1, -0.2, 0.56), (0.36, -0.12, 0.52)], 0.22, 0.2)
        trunk([(0.62, -0.28, 0.3), (0.8, -0.05, 0.36), (0.98, 0.2, 0.36)], 0.19, 0.17)
    for k in range(6):
        p = flat(-2.6 + k * 0.42) * rng.uniform(0.95, 1.2)
        R.lump(m, rng, V((p.x, p.y, 0)), UP, rng.uniform(0.05, 0.09), "gloss_jet", lambda co, nn: mixc(lo, hi, 0.2 + 0.7 * max(0, nn.z)), cuts=8, sub=1, stretch=(1.4, 0.9, 0.7), sink=0.1)
    foot(m, rng, 1.05)
    return m


# ================================================================ herbs

def gen_herb_henbane(rng, v):
    """Sign: a one-sided row of sallow funnels with a black-violet throat, sticky grey notched leaves. 1 two stems, 2 a bush, 3 in seed: a row of small urns."""
    m = M()
    for s in range((2, 4, 2)[v]):
        a = s * 2.4 + 0.5
        o = flat(a)
        h = rng.uniform(0.62, 0.78) * (1.0, 0.82, 1.1)[v]
        b = o * 0.07 * (1 + s * 0.4)
        pts = [b - UP * 0.04, b + UP * h * 0.45 + o * 0.03, b + UP * h * 0.85 + o * 0.14, b + UP * h + o * 0.36]
        tube(m, pts, [0.018, 0.015, 0.011, 0.006], "detail", sides=5, colfn=grade("#5c6c50", "#7c8c6c"))
        for k in range(9):
            t = 0.12 + 0.09 * k
            p, d = point_on(pts, t)
            e = flat(a + k * 2.4)
            ln = 0.34 * (1.15 - 0.75 * t)
            bl(m, p, e + UP * 0.45, ln, ln * 0.6, "thorny", shade(rng, "#4c6450"), shade(rng, "#8ca08c"), 0.9, 2)
        for k in range(6):
            t = 0.52 + 0.088 * k
            p, d = point_on(pts, min(0.99, t))
            e = (flat(a + (0.5 if k % 2 else -0.5)) * 0.8 + UP * 0.75).normalized()
            r = 0.07 * (1.15 - 0.35 * (t - 0.5))
            if v == 2:
                trumpet(m, p, e, [(r * 0.25, 0), (r * 0.62, r * 0.35), (r * 0.42, r * 1.0), (r * 0.66, r * 1.35)], ("#6c7058", "#a8a084"), ("#2c2820", "#8c8468"), 7)
            else:
                trumpet(m, p, e, [(r * 0.2, 0), (r * 0.4, r * 0.7), (r * 0.8, r * 1.25), (r * 1.25, r * 1.5)], ("#6c7c58", "#c0b8a0"), ("#1c1018", "#c8bca4"), 8)
                for j in range(5):  # dark veins
                    q = j * math.tau / 5
                    x = e.orthogonal().normalized()
                    y = e.cross(x)
                    w = x * math.cos(q) + y * math.sin(q)
                    tube(m, [p + e * r * 0.95 + w * r * 0.5, p + e * r * 1.47 + w * r * 1.05], [0.004, 0.002], "detail", sides=3, colfn=plain(GREEN("#4c2c40")))
    rosette(m, rng, (0, 0, 0), 9, 0.42, 0.24, "thorny", "#486048", "#84987c", (0.2, 0.7), 0.7, 2)
    return m


def gen_herb_wormwood(rng, v):
    """Sign: a silver-grey feathery cushion, pale as if the moon were on it. 1 round, 2 tall spires, 3 two low domes."""
    m = M()
    lo, hi = GREEN("#64746c"), GREEN("#b8c4ba")
    for c, r, h in [[((0, 0, 0), 0.4, 0.62)], [((0, 0, 0), 0.26, 0.95)], [((-0.22, 0.05, 0), 0.3, 0.42), ((0.28, -0.12, 0), 0.25, 0.36)]][v]:
        n = int(52 * (r / 0.4) + 8)
        for k in range(n):
            q = math.sqrt((k + 0.5) / n)
            o = flat(k * 2.4)
            d = (UP * (1.15 - 0.75 * q) + o * q * (1.0 if v != 1 else 0.45)).normalized()
            ln = h * (0.75 - 0.18 * q) * rng.uniform(0.85, 1.15)
            b = V(c) + o * r * q * 0.45 + UP * h * 0.12
            g = rng.uniform(0.8, 1.1)
            R.blade(m, b, d, (UP - o * 0.3) if q > 0.4 else -Y, ln, ln * 0.27, "frost", mulc(lo, g), mulc(hi, g), 0.2, 0.3, 2)
            if k % 3 == 0:  # beads of dull flowers along the spires
                for j in range(5):
                    p = b + d * ln * (0.62 + 0.09 * j) + flat(j * 2.4) * 0.018
                    ball(m, p - UP * 0.012, 0.0135, GREEN("#8c8c64"), sub=0, top=GREEN("#c0bc98"))
        for k in range(5):
            o = flat(k * 1.3)
            tube(m, [V(c) - UP * 0.03, V(c) + o * r * 0.3 + UP * h * 0.35], [0.014, 0.008], "detail", sides=4, colfn=plain("#6c6454"))
    return m


def gen_herb_yarrow(rng, v):
    """Sign: closed flat white tables of flowers at several heights, a breath of dull rose in some. 1 five stems, 2 a tall few, 3 rose, low."""
    m = M()
    n, h = ((6, 0.68), (4, 0.95), (8, 0.48))[v]
    for s in range(n):
        o = flat(s * 2.4 + 0.4)
        b = o * 0.11 * math.sqrt(s)
        hh = h * rng.uniform(0.75, 1.1)
        pts = curve(rng, b - UP * 0.03, b + o * 0.13 * hh + WIND * 0.05 + UP * hh, 0.6, 4, 0.01)
        tube(m, pts, taper(5, 0.011, 0.007), "detail", sides=4, colfn=grade("#4c6444", "#84947c"))
        r = rng.uniform(0.1, 0.135) * (1.0, 1.15, 0.85)[v]
        d = (UP + o * 0.18).normalized()
        x = d.orthogonal().normalized()
        y = d.cross(x)
        c0 = GREEN("#84686e") if v == 2 or s == 1 else GREEN("#c4c4ba")
        for k in range(17):  # small round heads packed into a table
            q = r * math.sqrt((k + 0.3) / 17)
            p = pts[-1] + d * (0.05 - 1.2 * q * q) + (x * math.cos(k * 2.4) + y * math.sin(k * 2.4)) * q
            ball(m, p, r * 0.27, mulc(c0, rng.uniform(0.7, 0.85)), squash=0.62, sub=1 if k < 9 and s < 2 else 0, top=mulc(c0, rng.uniform(1.0, 1.15)))
            if k % 4 == 0:
                tube(m, [pts[-1] - d * 0.05, p], [0.004, 0.003], "detail", sides=3, colfn=plain("#6c7c5c"))
        for k in range(5):
            p, _ = point_on(pts, 0.12 + 0.15 * k)
            e = flat(s + k * 2.4)
            ln = 0.24 * (1.15 - 0.13 * k)
            bl(m, p, e + UP * 0.7, ln, ln * 0.42, "frost", "#4c6c44", "#8ca47c", 0.7, 2)
    for k in range(9):
        o = flat(k * 2.4)
        bl(m, o * 0.05, o + UP * 0.4, 0.34, 0.14, "frost", "#40603c", "#84a074", 0.6, 2)
    return m


def gen_herb_nettle(rng, v):
    """Sign: man-made neat pairs of big toothed leaves in a cross up dark red stems, long pale tassels under every pair. 1 five stems, 2 tall, 3 young, violet tops."""
    m = M()
    n, h, L_ = ((5, 0.95, 0.22), (4, 1.35, 0.25), (8, 0.52, 0.19))[v]
    for s in range(n):
        o = flat(s * 2.4 + 0.3)
        b = o * 0.13 * math.sqrt(s)
        hh = h * rng.uniform(0.8, 1.08)
        pts = curve(rng, b - UP * 0.04, b + (o * 0.1 + WIND * 0.08) * hh + UP * hh, 0.6, 5, 0.008)
        tube(m, pts, taper(6, 0.013, 0.007), "detail", sides=4, colfn=grade("#5c3c38", "#6c6448"))
        k_ = (6, 7, 4)[v]
        for k in range(k_):
            t = 0.2 + 0.8 * k / (k_ - 1)
            p, _ = point_on(pts, min(0.999, t))
            ln = L_ * (1.12 - 0.62 * t ** 2)
            a0 = s + (k % 2) * math.pi / 2
            top = v == 2 and k >= k_ - 1
            for j in range(2):
                e = flat(a0 + j * math.pi)
                bl(m, p, e + UP * (0.5 + 0.35 * t), ln, ln * 0.78, "jagged", shade(rng, "#345838" if not top else "#4c3c50"), shade(rng, "#6c9060" if not top else "#806c84"), 0.85, 2)
                if k and v < 2:
                    f = flat(a0 + j * math.pi + 1.57)
                    q = [p, p + f * 0.055 + UP * 0.01, p + f * 0.085 - UP * 0.06, p + f * 0.09 - UP * 0.13]
                    tube(m, q, [0.005, 0.01, 0.011, 0.003], "detail", sides=3, colfn=plain(GREEN("#747c60")))
    return m


def gen_herb_comfrey(rng, v):
    """Sign: a fountain of huge rough leaves, over it curled sprays of hanging bells, mauve and dull red. 1 one plant, 2 two, 3 pale bells."""
    m = M()
    pal = [("#5c4054", "#947890"), ("#643c40", "#94646a"), ("#8c8c80", "#c4c0b4")][v]
    for c, k_ in [[((0, 0, 0), 1.0)], [((-0.2, 0.1, 0), 0.9), ((0.28, -0.15, 0), 0.72)], [((0, 0, 0), 1.1)]][v]:
        c = V(c)
        for k in range(12):
            o = flat(k * 2.4)
            ln = rng.uniform(0.44, 0.6) * k_ * (1 if k < 8 else 0.7)
            bl(m, c + o * 0.04, o * (0.8 if k < 8 else 0.4) + UP * rng.uniform(0.7, 1.0), ln, ln * 0.42, "broad", shade(rng, "#2c4432"), shade(rng, "#587454"), 1.25, 3, 0.35)
        for s in range((3, 2, 4)[v]):
            o = flat(s * 2.2 + 0.6)
            h = rng.uniform(0.62, 0.78) * k_
            pts = [c - UP * 0.03, c + o * 0.08 + UP * h * 0.6, c + o * 0.18 + UP * h, c + o * 0.31 + UP * h * 1.04, c + o * 0.4 + UP * h * 0.93, c + o * 0.39 + UP * h * 0.82]
            tube(m, pts, [0.018, 0.015, 0.012, 0.009, 0.007, 0.004], "detail", sides=5, colfn=grade("#4c6044", "#74846c"))
            for k in range(2):
                p, _ = point_on(pts, 0.15 + 0.15 * k)
                bl(m, p, flat(s * 2.2 + 2.2 * k + 1.2) + UP * 0.4, 0.27 * k_, 0.11 * k_, "broad", "#365238", "#6c8c60", 1.0, 2)
            for k in range(8):
                t = 0.42 + 0.075 * k
                p, _ = point_on(pts, min(0.999, t))
                e = flat(s * 2.2 + 0.6 + (0.75 if k % 2 else -0.75))
                d = (e * 0.45 - UP).normalized()
                r = 0.026 * (1.15 - 0.07 * k) * k_
                q = p + e * 0.035
                tube(m, [p, q], [0.004, 0.004], "detail", sides=3, colfn=plain("#5c6c50"))
                trumpet(m, q, d, [(r * 0.5, 0), (r * 0.7, r * 0.8), (r * 1.05, r * 1.9), (r * 1.2, r * 2.5)], pal, ("#2c2028", pal[0]), 6)
    return m


def gen_herb_mandrake(rng, v):
    """Sign: a flat star of crumpled leaves, and between them pale shoulders and a brow pushing out of the earth. 1 violet flowers, 2 waxy fruits, 3 half climbed out."""
    m = M()
    s = rng.uniform(0, 40)
    skin = lambda f, th, co: mulc(mixc(GREEN("#6c5c48"), GREEN("#30261e"), smooth01(0.4 + 1.3 * nz(co, 14, s) + 0.55 * math.sin(co.z * 170 + 5 * nz(co, 9, s)))), 0.55 + 0.5 * smooth01(co.z * 6))  # noqa: E731
    bm_h = 0.05
    mass(m, (0.42, 0.36, 0.1) if v < 2 else (0.5, 0.48, 0.12), (0, -0.06 * (v == 2), 0.0), lambda d: 1 + 0.2 * nz(d, 2, s), "soil", lambda co, n: mulc(GREEN("#a49c94"), 0.6 + 0.4 * n.z), 2, 1.0)
    out = (0.0, 0.02, 0.24)[v]
    at = V((0, -0.04 if v < 2 else -0.02, bm_h + out))
    lathe_ = lambda prof, c, ax=UP: I.lathe(m, c, prof, lambda co, n: skin(0, 0, co), "detail", n=9, axis=ax, bump=0.16, seed=s)  # noqa: E731
    lathe_([(0.05, -0.2 - out), (0.105, -0.08), (0.12, 0.02), (0.1, 0.1), (0.05, 0.15), (0, 0.16)], at)
    for sx in (-1, 1):  # shoulders and arms
        tube(m, [at + V((sx * 0.06, 0, 0.02)), at + V((sx * 0.15, -0.05 + 0.03 * sx, 0.0 - out * 0.1)), at + V((sx * 0.2, -0.13, -0.03 - out * 0.55)), at + V((sx * 0.3, -0.19, -0.1 - out))], [0.05, 0.036, 0.028, 0.012], "detail", sides=7, colfn=skin)
        if v == 2:
            for j in range(3):  # fingers of root in the soil
                e = at + V((sx * 0.3, -0.19, -0.1 - out))
                tube(m, [at + V((sx * 0.27, -0.13, -0.06 - out * 0.75)), e + V((sx * 0.05 * (j - 1) , -0.05, 0.03)), e + V((sx * 0.08 * (j - 1), -0.1, -0.03))], [0.014, 0.01, 0.003], "detail", sides=4, colfn=skin)
    for k in range(9 if v == 2 else 4):  # rootlets, so that it stays a root
        a = k * 2.4 + 0.6
        p = at + flat(a) * 0.1 + UP * (0.05 - (0.03 + 0.24 * (v == 2)) * k / 9)
        tube(m, [p, p + flat(a) * 0.06 - UP * 0.01, p + flat(a + 0.3) * 0.11 - UP * 0.07], [0.012, 0.007, 0.002], "detail", sides=4, colfn=skin)
    for e, w in ((V((-0.045, -0.108, 0.05)), 0.02), (V((0.04, -0.11, 0.035)), 0.015), (V((0.006, -0.115, -0.02)), 0.026)):  # three hollows that may be a face
        tube(m, [at + e + V((-w, 0.006, 0.003)), at + e, at + e + V((w, 0.006, -0.004))], [0.003, 0.009, 0.003], "detail", sides=4, colfn=plain(GREEN("#16100c")))
    top = at + UP * 0.12
    for k in range(13):
        o = flat(k * 2.4 + 0.3)
        if o.y < -0.75 and k < 9:
            o = V((o.x * 1.6 + 0.25, o.y * 0.5, 0)).normalized()
        ln = rng.uniform(0.38, 0.5) * (1.0 if k < 9 else 0.6)
        bl(m, top + o * 0.03, o + UP * (0.35 if k < 9 else 1.0), ln, ln * 0.52, "broad" if k % 3 else "ragged", shade(rng, "#2f4c34"), shade(rng, "#64865c"), 0.95, 3, 0.45)
    for k in range(6):
        o = flat(k * 1.05 + 0.2)
        p = top + o * 0.06 + UP * 0.02
        q = p + o * 0.05 + UP * rng.uniform(0.06, 0.1)
        tube(m, [p, q], [0.006, 0.005], "detail", sides=3, colfn=plain("#5c7450"))
        if v == 1:
            ball(m, q + UP * 0.022, 0.036, GREEN("#6c7448"), "gloss_berry", sub=1, top=GREEN("#b0ac70"))
        else:
            trumpet(m, q, UP + o * 0.5, [(0.012, 0), (0.034, 0.03), (0.055, 0.062)], ("#4c5c44", "#786890"), ("#2c1c34", "#8878a0"), 6)
    weeds(m, rng, 3, (0.4, 0.4), (0.2, 0.3))
    return m


def gen_herb_ghostpipe(rng, v):
    """Sign: no leaf, no green: a crowd of wax-white pipes with bowed heads on rotten wood. 1 a cluster, 2 on a log, 3 a long bowing row."""
    m = M()
    wh, gr, bk = GREEN("#d0d2cc"), GREEN("#8c8e90"), GREEN("#3c3838")
    if v == 1:
        log_between(m, rng, (-0.55, 0.05, 0.08), (0.55, 0.0, 0.1), 0.12, "bark_dead", bark_col(rng, "#8a8074", 0.6, "#6c8454", height=1), segs=4, sides=9, caps=("broken", "broken"))
    else:
        mass(m, (0.38, 0.32, 0.09), (0, 0, 0), lambda d: 1 + 0.25 * nz(d, 2, v), "soil", lambda co, n: mixc(mulc(GREEN("#a49c94"), 0.7), GREEN("#5c7444"), 0.6 * smooth01(nz(co, 6) * 2)), 2, 1.0)
        for k in range(9):  # leaf litter
            o = flat(k * 2.4) * 0.1 * math.sqrt(k)
            bl(m, o + UP * 0.07, flat(k * 1.7) + UP * 0.1, 0.15, 0.08, "broad", "#5c5048", "#7c7064", 0.3, 1)
    n = (13, 11, 12)[v]
    for k in range(n):
        if v == 0:
            b, h = flat(k * 2.4) * 0.062 * math.sqrt(k) + UP * 0.05, rng.uniform(0.2, 0.42) * (1.15 - 0.02 * k)
        elif v == 1:
            b, h = V((-0.38 + 0.076 * k, rng.uniform(-0.06, 0.06), 0.17)), rng.uniform(0.14, 0.34)
        else:
            b, h = V((-0.33 + 0.06 * k, 0.06 * math.sin(k * 0.9), 0.04)), 0.2 + 0.3 * math.sin(math.pi * (k + 0.5) / n)
        a = rng.uniform(-2.4, -0.7) if k % 3 else rng.uniform(0, 6)
        o = flat(a)
        r = 0.028 * (0.8 + 0.8 * h)
        pts = [b, b + UP * h * 0.55, b + UP * h * 0.9 + o * 0.015, b + UP * h * 1.02 + o * 0.05, b + UP * h * 0.97 + o * 0.085]
        tube(m, pts, [r * 0.36, r * 0.42, r * 0.44, r * 0.42, r * 0.5], "gloss_salt", sides=6, colfn=lambda f, th, co: mixc(gr, wh, smooth01(f * 1.6)))
        d = (o * 0.45 - UP).normalized()
        trumpet(m, pts[-1] + UP * 0.008, d, [(r * 0.45, 0), (r * 0.95, r * 0.5), (r * 1.0, r * 1.5), (r * 1.25, r * 2.4)], ("#c8cac6", "#dcdcd6"), ("#3c3438", "#8c8488"), 6, "gloss_salt")
        for j in range(3):  # scales on the stem
            p, _ = point_on(pts, 0.12 + 0.16 * j)
            bl(m, p, flat(j * 2.4 + k) * 0.35 + UP, 0.045, 0.022, "petal", wh, wh, 0.0, 1, mat="foliage_herbs")
    if v < 2:
        weeds(m, rng, 2, (0.3, 0.25), (0.18, 0.26))
    return m


def gen_herb_wildgarlic(rng, v):
    """Sign: a lush low carpet of broad blades, over it round heads of white stars. 1 a patch, 2 long strip, 3 few and tall."""
    m = M()
    n, sx, sy, h = ((26, 0.42, 0.36, 0.34), (32, 0.8, 0.24, 0.32), (14, 0.22, 0.2, 0.42))[v]
    for k in range(n):
        q = math.sqrt((k + 0.5) / n)
        o = flat(k * 2.4)
        p = V((o.x * q * sx, o.y * q * sy, 0))
        ln = h * rng.uniform(0.85, 1.15)
        bl(m, p, o * (0.35 + 0.4 * q) + UP + WIND * 0.15 + rand_unit(rng) * 0.25, ln, ln * 0.4, "broad", shade(rng, "#2c4a34"), shade(rng, "#5c8254"), 0.9, 2, 0.35)
    for k in range((8, 10, 6)[v]):
        q = math.sqrt((k + 0.4) / 10)
        o = flat(k * 2.4 + 1)
        p = V((o.x * q * sx, o.y * q * sy, 0))
        t, d = stalk(m, rng, p - UP * 0.02, h * rng.uniform(1.15, 1.45), "#6c8c5c", 0.006, 0.08)
        c = t[-1]
        for j in range(11):  # a ball of stars
            z = 1 - 1.55 * (j + 0.5) / 11
            e = V((math.cos(j * 2.4) * math.sqrt(1 - z * z), math.sin(j * 2.4) * math.sqrt(1 - z * z), z))
            s = 0.056
            petal_flower_(m, c + e * s, e, 0.036)
    return m


def petal_flower_(m, c, up, r, col="#ccd0c6"):
    """A small six-pointed star, cheap."""
    x = up.orthogonal().normalized()
    y = up.cross(x)
    w = GREEN(col)
    for k in range(3):
        a = k * math.pi / 3
        d, e = x * math.cos(a) + y * math.sin(a), y * math.cos(a) - x * math.sin(a)
        q = [c - d * r + up * r * 0.25, c + e * r * 0.24, c + d * r + up * r * 0.25, c - e * r * 0.24]
        nn = [(up + UP * 0.6).normalized()] * 4
        cc = [w, mulc(w, 0.75), w, mulc(w, 0.75)]
        m.face([m.v(p) for p in q[::-1]], [(0, 0), (0.1, 0), (0.1, 0.1), (0, 0.1)], cc, "detail", nn)


# ================================================================ crops ready to be picked

def soilbed(m, rng, r=0.4, h=0.1, sx=1.0):
    s = rng.uniform(0, 50)
    mass(m, (r * sx, r * 0.85, h), (0, 0, 0), lambda d: 1 + 0.25 * nz(d, 2, s), "soil", lambda co, n: mixc(mulc(GREEN("#a8a098"), 0.6 + 0.35 * n.z), GREEN("#5c7444", 1.2), 0.5 * smooth01(nz(co, 4, s) * 2)), 2, 1.0)


def gen_food_turnip(rng, v):
    """Sign: big round violet shoulders sitting on the earth. 1 three standing, 2 one very great one, 3 pulled and left in a heap."""
    m = M()
    soilbed(m, rng, 0.45, 0.09)
    if v == 0:
        for k in range(3):
            turnip(m, rng, flat(k * 2.1 - 1.5) * 0.23 + UP * 0.13, 0.115 + 0.015 * k, UP + flat(k * 2.1) * 0.2, 8)
    elif v == 1:
        turnip(m, rng, (0, 0, 0.18), 0.2, UP + X * 0.08, 11)
        turnip(m, rng, (0.32, -0.2, 0.1), 0.08, UP, 5)
    else:
        turnip(m, rng, (0.1, 0.15, 0.13), 0.12, UP, 7)
        for k, (x, y, z, a) in enumerate(((-0.2, -0.1, 0.13, 2.8), (0.05, -0.25, 0.12, 3.6), (0.3, -0.12, 0.12, 2.2), (0.06, -0.12, 0.27, 3.1))):
            turnip(m, rng, (x, y, z), rng.uniform(0.09, 0.115), flat(a, 0.12), 5)
    weeds(m, rng, 3, (0.45, 0.4), (0.18, 0.3))
    return m


def heart(m, at, r, col):
    tuber(m, V(at) + UP * r * 0.1, [(r * 0.75, 0), (r * 0.98, r * 0.6), (r * 0.66, r * 1.3), (0, r * 1.56)], mulc(C(col), 0.55), mulc(C(col), 1.0), n=9, bump=0.06)


def gen_food_cabbage(rng, v):
    """Sign: a tight pale head in a wide open collar. 1 green, 2 blue-grey, 3 two."""
    m = M()
    soilbed(m, rng, 0.42, 0.07)
    if v < 2:
        cabbage(m, rng, (0, 0, 0.04), (0.235, 0.26)[v], ("cabbage", "cabbage_blue")[v], 11, open_=0.0)
        heart(m, (0, 0, 0.04), (0.235, 0.26)[v], ("#56704e", "#546c5c")[v])
    else:
        cabbage(m, rng, (-0.2, 0.08, 0.04), 0.2, "cabbage", 9)
        heart(m, (-0.2, 0.08, 0.04), 0.2, "#56704e")
        cabbage(m, rng, (0.24, -0.14, 0.03), 0.155, "cabbage_blue", 8)
        heart(m, (0.24, -0.14, 0.03), 0.155, "#546c5c")
    weeds(m, rng, 3, (0.5, 0.45), (0.16, 0.28))
    return m


def ear(m, rng, p, d, ln, col):
    """One heavy bearded ear, bowed."""
    d = V(d).normalized()
    pts = [p]
    for k in range(4):
        d = (d - UP * 0.2 + WIND * 0.1).normalized()
        pts.append(pts[-1] + d * ln / 4)
    lo, hi = mulc(col, 0.62), mulc(col, 1.12)
    tube(m, pts, [ln * 0.04, ln * 0.085, ln * 0.085, ln * 0.07, ln * 0.02], "detail", sides=5, colfn=lambda f, th, co: mixc(lo, hi, 0.5 + 0.5 * math.sin(f * 38 + round(th) * 3)), rfn=lambda i, th: 1 - 0.3 * abs(math.sin(th)))
    s = d.cross(UP).normalized()
    for k in range(8):
        q = pts[1 + k // 3]
        e = (d + s * (0.35 if k % 2 else -0.35) + UP * 0.15).normalized()
        R.blade(m, q, e, UP, ln * 1.05, ln * 0.09, "strap", lo, hi, 0.15, 0.0, 1)


def gen_food_barley(rng, v):
    """Sign: a thick stand with heavy bowed ears, paler than the green field round it. 1 a clump, 2 leaning in the wind, 3 a cut and bound sheaf set down."""
    m = M()
    pale = GREEN("#94946e")
    if v == 2:
        sheaf(m, rng, (0, 0, -0.02), UP + X * 0.12, 1.0, 0.2, 7, 11)
        for k in range(13):
            o = flat(k * 2.4)
            q = 0.05 + 0.03 * math.sqrt(k)
            ear(m, rng, V((0.1, 0, 0.82)) + o * q, UP + o * 0.7, 0.17, mulc(pale, rng.uniform(0.85, 1.1)))
        weeds(m, rng, 4, (0.35, 0.35), (0.2, 0.35))
        return m
    lean = (0.12, 0.5)[v]
    n = (20, 18)[v]
    for k in range(n):
        q = math.sqrt((k + 0.4) / n)
        o = flat(k * 2.4)
        b = o * 0.27 * q
        h = rng.uniform(0.78, 0.98) * (1 - 0.15 * q)
        e = b + UP * h + (o * 0.12 * q + WIND * lean) * h
        pts = curve(rng, b - UP * 0.03, e, 0.55, 4, 0.008)
        c = mulc(pale, rng.uniform(0.85, 1.1))
        tube(m, pts, taper(5, 0.0065, 0.004), "detail", sides=3, colfn=lambda f, th, co: mixc(GREEN("#5c7448"), c, f))
        ear(m, rng, pts[-1], pts[-1] - pts[-2], 0.16, c)
        for j in range(2):
            p, d = point_on(pts, 0.25 + 0.25 * j)
            bl(m, p, flat(k + j * 2.5) * 0.7 + UP, 0.27, 0.022, "strap", "#56704a", "#98a880", 1.2, 2)
    for k in range(8):
        tuft(m, rng, flat(k * 2.4) * 0.09 * math.sqrt(k), 0.85, 1, "barley", "greenbarley_pale", 0.8, lean * 1.2, 0.03)
    weeds(m, rng, 3, (0.35, 0.35), (0.25, 0.4))
    return m


def tendril(m, a, d, r=0.03, turns=2.5):
    """A spring of a vine."""
    a, d = V(a), V(d).normalized()
    x = d.orthogonal().normalized()
    y = d.cross(x)
    n = int(turns * 7)
    tube(m, [a + d * 0.2 * i / n + (x * math.cos(i * 0.9) + y * math.sin(i * 0.9)) * r * (1 - 0.6 * i / n) for i in range(n + 1)], taper(n + 1, 0.007, 0.003), "detail", sides=3, colfn=plain("#64784c"))


def gen_food_pumpkin(rng, v):
    """Sign: hand-sized fruit lying clean on a mat of straw, a pale star of a blossom by it. 1 one bone-white, 2 two long-necked gourds, 3 three small ones."""
    m = M()
    for k in range(16):  # the farmer's straw under them
        a = rng.uniform(0, 3.14)
        c = flat(k * 2.4) * 0.08 * math.sqrt(k) + UP * 0.02
        d = flat(a) * rng.uniform(0.12, 0.22)
        tube(m, [c - d, c + UP * 0.015, c + d], [0.007, 0.008, 0.006], "detail", sides=3, colfn=plain(GREEN("#8c866c")))
    if v == 0:
        pumpkin(m, rng, (0, 0, 0.02), 0.25, PUMPKIN[3], squash=0.72, ribs=9, sides=36, rings=9)
    elif v == 1:
        for (x, y), yaw, c, s in (((-0.12, 0.04), 0.3, PUMPKIN[1], 1.0), ((0.17, -0.16), 2.6, PUMPKIN[3], 0.85)):
            ax = flat(yaw, 0.12).normalized()
            pts = [V((x, y, 0.125 * s)) + ax * t * s for t in (-0.14, -0.12, -0.05, 0.04, 0.12, 0.2, 0.27)] + [V((x, y, 0.125 * s)) + (ax * 0.32 + UP * 0.05) * s]
            co_ = GREEN(c)
            tube(m, pts, [0.01, 0.075 * s, 0.125 * s, 0.12 * s, 0.075 * s, 0.05 * s, 0.045 * s, 0.03 * s], "rind", sides=20, tex_w=0.4, tex_h=0.4, colfn=lambda f, th, co: mulc(co_, (0.68 + 0.32 * abs(math.sin(th * 5))) * (0.7 + 0.35 * smooth01(co.z * 6))), rfn=lambda i, th: 1 + 0.035 * abs(math.sin(th * 5)))
            tube(m, [pts[-1] - ax * 0.02, pts[-1] + (ax * 0.05 + UP * 0.04) * s], [0.02 * s, 0.013 * s], "bark_dead", sides=5, colfn=plain("#8a8a60"), cap1="flat")
    else:
        for k, (x, y, r, c) in enumerate(((-0.17, 0.08, 0.16, 0), (0.15, 0.1, 0.145, 2), (0.02, -0.17, 0.13, 4))):
            pumpkin(m, rng, (x, y, 0.02), r, PUMPKIN[c], squash=(0.7, 0.85, 0.65)[k], ribs=8, sides=24, rings=7)
    r0 = (0.3, 0.36, 0.36)[v]
    for k in range(6):
        o = flat(1.0 + k * 0.85)
        leaf(m, rng, o * r0, rng.uniform(0.34, 0.44), out=o)
    pts = vine(m, rng, (0.05, 0.12, 0.02), flat(0.5 + v) * 0.75, 2, 0.36)
    p = flat(-2.4) * (r0 + 0.02)
    for k in range(5):
        bl(m, p + UP * 0.05, flat(k * math.tau / 5) + UP * 0.8, 0.12, 0.075, "petal", GREEN("#848c5c"), GREEN("#bcb88c"), 0.5, 2)
    tube(m, [p - UP * 0.02, p + UP * 0.05], [0.01, 0.014], "detail", sides=5, colfn=plain("#64784c"))
    tendril(m, pts[3] + UP * 0.02, UP + X * 0.4)
    return m


def apple(m, rng, p, r=0.035):
    c = GREEN(rng.choice(("#5c2824", "#6c342c", "#646c3c", "#54241f")))
    ball(m, p - UP * r * 0.9, r, mulc(c, 0.9), "gloss_berry", squash=0.92, sub=1, top=mixc(c, GREEN("#7c7448"), 0.25))
    tube(m, [p - UP * r * 0.15, p + UP * r * 0.7], [0.004, 0.003], "detail", sides=3, colfn=plain(GREEN("#4c4034")))


def gen_food_crabapple(rng, v):
    """Sign: a low crooked bush, small hard red apples in bunches at the tips, some in the grass. 1 leaning, 2 forked, 3 one broken bough on the ground."""
    m = M()
    ends = []
    if v < 2:
        base = [V((0, 0, -0.1)), V((0.06, 0, 0.35)), V(((0.2, 0, 0.68), (0.02, 0, 0.55))[v])]
        limb(m, rng, base, 0.075, 0.05)
        n = (6, 7)[v]
        for k in range(n):
            a = k * 2.4 + 0.4
            o = flat(a)
            e = base[-1] + (o * rng.uniform(0.42, 0.62) + UP * rng.uniform(0.2, 0.62)) * (1.0, 1.1)[v]
            pts = crook(rng, base[-1], e, 5, 0.14, o * 0.6 + UP)
            limb(m, rng, pts, 0.035, 0.011, sides=5)
            ends += [(point_on(pts, 0.62)[0], o), (pts[-1], o)]
    else:
        pts = crook(rng, V((-0.8, 0.1, 0.1)), V((0.55, -0.05, 0.28)), 7, 0.08, X)
        limb(m, rng, pts, 0.065, 0.02)
        for k in range(7):
            p, d = point_on(pts, 0.3 + 0.1 * k)
            o = V((0.55, 0.8 if k % 2 else -0.8, rng.uniform(0.35, 0.9)))
            q = crook(rng, p, p + o * rng.uniform(0.3, 0.45), 4, 0.12, o)
            limb(m, rng, q, 0.022, 0.008, sides=4)
            ends += [(point_on(q, 0.6)[0], o), (q[-1], o)]
    for k, (p, o) in enumerate(ends):
        o = V(o)
        for j in range(4):  # leaves
            q = flat(j * 1.6 + k) * 0.6 + o * 0.3 + UP * rng.uniform(0.1, 0.8)
            card(m, p - q.normalized() * 0.06, q, rand_unit(rng), 0.3, 0.28, "hawthorn", mulc(leafc(rng.choice(("hedge", "thorn")), rng), rng.uniform(0.85, 1.1)), normal=(UP * 0.8 + q * 0.5), segs=1)
        for j in range(3):
            apple(m, rng, p + flat(j * 2.1 + k) * 0.05 - UP * rng.uniform(0.02, 0.07), rng.uniform(0.033, 0.045))
    for k in range(5):
        apple(m, rng, flat(k * 2.4) * rng.uniform(0.25, 0.6) + UP * 0.066, 0.036)
    foot(m, rng, 0.3, 4, (0.22, 0.4))
    return m


def hopcone(m, rng, p, s, col):
    """A hanging cone of overlapping scales."""
    lo, hi = mulc(col, 0.55), mulc(col, 1.1)
    I.lathe(m, p, [(0, 0.02 * s), (0.3 * s, -0.05 * s), (0.4 * s, -0.4 * s), (0.27 * s, -0.8 * s), (0, -1.05 * s)][::-1], lambda co, n: mixc(lo, hi, smooth01(0.5 + 0.5 * math.sin((p.z - co.z) / s * 20))), "detail", n=6)
    for j in range(8):
        t = 0.05 + 0.1 * j
        o = flat(j * 2.4)
        R.blade(m, p - UP * s * t + o * s * 0.22, o * 0.75 - UP, o + UP * 0.2, s * 0.42, s * 0.38, "petal", lo, hi, -0.5, 0.3, 1)


def gen_food_hops(rng, v):
    """Sign: hanging bunches of fat pale-green cones. 1 round one pole, 2 on a wigwam, 3 over a leaning stake down to the ground."""
    m = M()
    lines = [[(V((0.0, 0.0, 0)), V((0.05, 0, 1.75)))], [(flat(k * 2.1) * 0.42, V((0, 0, 1.45)) + flat(k * 2.1 + 3) * 0.08) for k in range(3)], [(V((-0.5, 0, 0)), V((0.45, -0.05, 1.05)))]][v]
    for a, b in lines:
        log_between(m, rng, a - (b - a).normalized() * 0.15, b + (b - a) * 0.05, 0.032 if v == 1 else 0.042, col=plain_log("#a89e90"), segs=3, sides=6)
        ln = (b - a).length
        pts = wind_up(rng, a, b, 0.07, ln * 1.4, 14)
        if v == 2:
            pts += [b + V((0.18, 0, 0.0)), b + V((0.34, -0.05, -0.35)), b + V((0.4, -0.08, -0.75)), V((b.x + 0.6, -0.1, 0.05))]
        tube(m, pts, [0.01] * len(pts), "detail", sides=3, colfn=plain("#5c6c44"))
        n = int(ln * (17 if v != 1 else 10)) + (9 if v == 2 else 0)
        for k in range(n):
            p, _ = point_on(pts, min(0.995, 0.05 + 0.95 * (k + 0.5) / n))
            o = flat(k * 2.4)
            s = rng.uniform(0.17, 0.26)
            bl(m, p, o + UP * 0.35, s, s * 0.95, "lobed", shade(rng, "#3f6440"), shade(rng, "#7a9c60"), 1.0, 2)
            if k > n * 0.25 and k % 2:
                for j in range(3):
                    q = p + flat(k * 2.4 + 1.3 + j * 0.7) * (0.09 + 0.045 * j) - UP * 0.05 * j
                    tube(m, [p, q + UP * 0.015], [0.004, 0.003], "detail", sides=3, colfn=plain("#6c7c50"))
                    hopcone(m, rng, q, rng.uniform(0.075, 0.1), mulc(GREEN("#75895a"), rng.uniform(0.85, 1.08)))
    foot(m, rng, 0.28, 4, (0.25, 0.45))
    return m


# ================================================================ fibres

def gen_fibre_hemp(rng, v):
    """Sign: man-high straight canes with spread hands of leaves. 1 seven canes, 2 four with heavy tops, 3 cut and leaned together."""
    m = M()
    n, h = ((7, 1.75), (4, 2.1), (6, 1.55))[v]
    for s in range(n):
        o = flat(s * 2.4 + 0.2)
        hh = h * rng.uniform(0.82, 1.06)
        if v == 2:
            b, e = o * 0.42, V((0, 0, hh)) + flat(s * 2.4 + 3.3) * 0.12
        else:
            b = o * 0.13 * math.sqrt(s)
            e = b + (o * 0.07 + WIND * 0.07) * hh + UP * hh
        pts = curve(rng, b - UP * 0.04, e, 0.5, 5, 0.006, e - b)
        tube(m, pts, taper(6, 0.016, 0.007), "detail", sides=5, colfn=grade("#5c6c44", "#84986c"), cap0="flat", cap_mat="detail")
        k_ = 8 if v < 2 else 6
        for k in range(k_):
            t = 0.26 + 0.7 * k / (k_ - 1)
            p, d = point_on(pts, t)
            for j in range(2):
                a = s + k * 1.57 + j * math.pi
                f = flat(a)
                q = p + f * 0.09 * (1.2 - 0.7 * t) + UP * 0.04
                tube(m, [p, q], [0.004, 0.003], "detail", sides=3, colfn=plain("#6c7c50"))
                sz = 0.32 * (1.2 - 0.62 * t)
                side = UP.cross(f)
                for w in (-1.0, -0.5, 0, 0.5, 1.0):  # the hand
                    if abs(w) == 1.0 and t > 0.7:
                        continue
                    l_ = sz * (1.0 - 0.35 * abs(w))
                    bl(m, q, f * math.cos(w) + side * math.sin(w) + UP * 0.12, l_, l_ * 0.34, "lance", "#3a5c3a", "#789c62", 0.85, 1 if t > 0.6 else 2, 0.25)
        for k in range(7 if v == 1 else 4):  # the crowded top
            o_ = flat(k * 2.4)
            bl(m, pts[-1] - UP * 0.035 * k, o_ * 0.5 + UP, 0.17, 0.05, "lance", "#56744a", "#a0b080", 0.4, 1)
            if v == 1:
                ball(m, pts[-1] - UP * 0.04 * k + o_ * 0.025, 0.026, GREEN("#64784c"), sub=0, top=GREEN("#a0a880"))
    if v == 2:
        P.I.cord(m, (0, 0, h * 0.72), UP, 0.11, 3, 0.012, "#7c7058")
    foot(m, rng, 0.28, 4, (0.25, 0.45))
    return m


def gen_fibre_flax(rng, v):
    """Sign: a hundred hair-thin stems bowing together, round brown seed beads and a few slate-blue stars. 1 upright, 2 combed over by the wind, 3 pulled, bound at the waist."""
    m = M()
    n = (32, 34, 40)[v]
    for k in range(n):
        q = math.sqrt((k + 0.5) / n)
        o = flat(k * 2.4) * q
        h = (0.82, 0.86, 0.78)[v] * rng.uniform(0.88, 1.08)
        if v == 2:  # an hourglass
            pts = [o * 0.17 + UP * 0.005, o * 0.05 + UP * h * 0.45, o * 0.13 + UP * h * 0.8, o * 0.24 + UP * h]
        else:
            w = WIND * (0.14, 0.62)[v]
            pts = [o * 0.13 - UP * 0.03, o * 0.17 + UP * h * 0.5 + w * h * 0.2, o * 0.24 + UP * h * 0.85 + w * h * 0.62, o * 0.29 + UP * h * (1.0, 0.94)[v] + w * h]
        g = rng.uniform(0.85, 1.12)
        tube(m, pts, [0.006, 0.0055, 0.0045, 0.003], "detail", sides=3, colfn=lambda f, th, co, g=g: mulc(mixc(GREEN("#50684c"), GREEN("#8c9c78") if v < 2 else GREEN("#9c9a7c"), f), g))
        d = (pts[-1] - pts[-2]).normalized()
        if k % 4 == 0 and v < 2:
            for j in range(5):
                x = d.orthogonal().normalized()
                e = (Matrix.Rotation(j * math.tau / 5, 3, d) @ x + d * 0.3)
                bl(m, pts[-1], e, 0.04, 0.036, "petal", GREEN("#4c5c80"), GREEN("#8094b4"), 0.2, 1)
        else:
            ball(m, pts[-1], 0.017, GREEN("#6c5c44"), sub=1 if k % 2 else 0, top=GREEN("#a49470"))
            p, _ = point_on(pts, 0.82)
            e = p + rand_unit(rng) * 0.04 + UP * 0.05
            tube(m, [p, e], [0.003, 0.002], "detail", sides=3, colfn=plain("#84946c"))
            ball(m, e, 0.014, GREEN("#6c5c44"), sub=0, top=GREEN("#a49470"))
        for j in range(2):
            p, dd = point_on(pts, 0.35 + 0.22 * j)
            bl(m, p, dd + flat(k * 2.4 + j * 2.5) * 0.4, 0.09, 0.016, "lance", "#4c6c4c", "#8ca080", 0.2, 1)
    if v == 2:
        P.I.cord(m, (0, 0, 0.35), UP, 0.062, 4, 0.009, "#7c7058")
    weeds(m, rng, 3, (0.25, 0.25), (0.22, 0.35))
    return m


ORES = ("bogiron", "lead", "slate", "chalk", "salt", "clay", "jet")
HERBS = ("henbane", "wormwood", "yarrow", "nettle", "comfrey", "mandrake", "ghostpipe", "wildgarlic")
FOOD = ("turnip", "cabbage", "barley", "pumpkin", "crabapple", "hops")
SETS = [("ore_" + n, globals()["gen_ore_" + n], 3, "rock") for n in ORES] + [("herb_" + n, globals()["gen_herb_" + n], 3, "plant") for n in HERBS] + [
    ("food_" + n, globals()["gen_food_" + n], 3, "plant") for n in FOOD] + [("fibre_" + n, globals()["gen_fibre_" + n], 3, "plant") for n in ("hemp", "flax")]

if __name__ == "__main__":
    P.run(SETS)

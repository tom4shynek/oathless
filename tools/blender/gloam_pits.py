"""Where the Gloamfields were dug: peat cuttings, a clay pit with its kiln, a small slate quarry, and the root cellar under a farm.
Everything was left in the middle of a day's work: the spade still in the clay, the slab half split, the lamp burning.
Rails: 3 m along x, wooden, 0.7 m apart; the curve (quarry_rails_02) turns 45 degrees to the left on a 3.8 m radius.
Cellar pieces: wall, arch and stairs are 3 m wide and end in one and the same cross-section at x = +-1.5 (face y -0.3, back 0.95, 2.5 m high),
so any of them stand end to end; open to the south, no ceilings. A corner = two pieces at right angles, their ends overlapping.
  tools/blender/blend.sh tools/blender/gloam_pits.py [only=peat_,cellar_wall]      (textures = repaint its own three: pit_earth, pit_brick, pit_turf)
-> assets/source_models/gloam (see gloam.py, docs/gloam/GLOAM_PLAN.md)"""
import os
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gloam as P  # noqa: E402
from gloam import *  # noqa: E402,F403
from gloam import C, GREEN, W, WIND, _bm_box, blade_card  # noqa: E402,F401
from mathutils.bvhtree import BVHTree  # noqa: E402
from forest_finds import into  # noqa: E402
from items3d import lathe  # noqa: E402
from locations import rot  # noqa: E402

V = Vector
ID = Matrix.Identity(3)
PEAT, PEAT_DRY, CLAY, SLATE = "#7c6450", "#8c7a68", "#a4a090", "#98a2ac"
WOODS, OLDWOOD, IRONC, HEMP = "#a09688", "#6e665c", "#6c6460", "#645a48"
TURF, TURF_DARK = "#6a8448", "#4a6038"
BRICK, RAW = "#80584a", "#8c8674"


W.MATERIALS.update({"pit_earth": ("pit_earth", False), "pit_brick": ("pit_brick", False), "pit_turf": ("pit_turf", False)})


def paint_textures():
    """pit_earth: cut earth, nearly neutral, coloured by the vertices (peat, clay, raw brick); pit_brick: courses of handmade brick, 2 x 2 m; pit_turf: matted short grass."""
    import numpy as np
    from wildwood_tex import F, Canvas, fbm, lerp, relief, rgb, smooth
    n = 1024
    rng = np.random.default_rng(71)
    big, mid, fine = fbm(n, n, 4, rng, octaves=5), fbm(n, n, 22, rng, octaves=4), fbm(n, n, 90, rng, octaves=2)
    smear = fbm(n, n, 9, rng, octaves=4, aspect=(3.0, 0.5))
    c = Canvas(n, n, wrap=True)
    c.rgb[:] = lerp(rgb("#8c8880"), rgb("#cac6bc"), np.clip(big * 0.4 + mid * 0.25 + smear * 0.35, 0, 1))
    c.a[:] = 1
    c.height[:] = mid * 0.4 + smear * 0.3 + fine * 0.2
    for _ in range(420):  # threads of root
        x, y, a = rng.random() * n, rng.random() * n, rng.normal(0, 0.7)
        pts = [(x + math.cos(a + rng.normal(0, 0.3)) * 9 * k, y + math.sin(a + rng.normal(0, 0.3)) * 9 * k) for k in range(4)]
        t = rng.random()
        c.stroke(pts, 1.3, 0.6, lerp(rgb("#5c5850"), rgb("#d8d4c8"), t), hgt=0.3 + 0.5 * t)
    W.save_png(os.path.join(P.TEX, "pit_earth.png"), T.to_image_array(relief(c.rgb, c.height, 1.5, ao=0.25)))
    rows, cols = 24, 8
    y, x = np.mgrid[0:n, 0:n].astype(F) / n
    wob = (fbm(n, n, 10, rng, octaves=3) - 0.5) * 0.18
    fy = y * rows + wob
    j = np.floor(fy).astype(int) % rows
    fx = x * cols + 0.5 * (j % 2) + wob * 0.5
    i = np.floor(fx).astype(int) % cols
    tone = rng.random((rows, cols)).astype(F)[j, i]
    kind = rng.random((rows, cols)).astype(F)[j, i]
    dx, dy = np.minimum(fx % 1, 1 - fx % 1) / 1.0 * 0.25, np.minimum(fy % 1, 1 - fy % 1) * 0.083
    e = smooth(0.004, 0.013, np.minimum(dx, dy) + (fbm(n, n, 60, rng, octaves=2) - 0.5) * 0.006)
    col = lerp(rgb("#a88a7c"), rgb("#d0b4a4"), tone)
    col = lerp(col, rgb("#8c8684"), (kind > 0.86).astype(F) * 0.8)  # burnt ones
    col = lerp(col, rgb("#d0c4ac"), (kind < 0.1).astype(F) * 0.7)
    grit = fbm(n, n, 80, rng, octaves=3)
    col = col * (0.8 + 0.35 * grit)[..., None] * (0.86 + 0.26 * fbm(n, n, 5, rng, octaves=4))[..., None]
    col = lerp(rgb("#7c766c") * (0.75 + 0.4 * grit)[..., None], col, e)
    W.save_png(os.path.join(P.TEX, "pit_brick.png"), T.to_image_array(relief(col, e * 0.8 + 0.2 * grit + 0.15 * tone, 1.5, ao=0.35)))
    n = 512
    c = Canvas(n, n, wrap=True)
    c.rgb[:] = rgb("#6c7060")
    c.a[:] = 1
    for _ in range(9000):
        x, y, a, t = rng.random() * n, rng.random() * n, rng.random() * 6.28, rng.random()
        ln = rng.uniform(9, 26)
        q = lerp(rgb("#7c826c"), rgb("#a2a890"), t) if rng.random() > 0.12 else rgb("#a09a80")
        c.stroke([(x, y), (x + math.cos(a) * ln * 0.5, y + math.sin(a) * ln * 0.5), (x + math.cos(a + 0.4) * ln, y + math.sin(a + 0.4) * ln)], 1.3, 0.5, q * 0.7, col1=q, hgt=0.3 + 0.7 * t)
    W.save_png(os.path.join(P.TEX, "pit_turf.png"), T.to_image_array(relief(c.rgb * (0.8 + 0.35 * fbm(n, n, 5, rng, octaves=4))[..., None], c.height, 0.6, ao=0.3)))


def NO(p, k=1.0, s=0.0):
    return noise.noise(V((p[0] * k + s, p[1] * k - s, p[2] * k + s * 0.5)))


KIN = (("wood_end", "bark_dead", 1), ("wood_end", "planks", 1), ("gloss_horn", "detail", 1), ("bone", "detail", 1), ("bark_oak", "bark_dead", 1), ("canvas", "homespun", 1), ("homespun", "detail", 0.6), ("wicker", "planks", 1),
       ("stone_block", "greystone", 1), ("greystone", "granite", 1), ("bark_dead", "planks", 0.6), ("metal_rust", "detail", 0.8), ("soil", "detail", 0.35), ("foliage_grass", "foliage", 1), ("planks", "detail", 0.4), ("rind", "detail", 0.7), ("detail", "planks", 1.2))


def few(gen):
    """At most six materials: the smallest neighbours join."""
    def f(rng, v):
        m = gen(rng, v)
        g = C("#5c6a72")  # cut ends are grey here, never fresh
        m.faces = [(x[0], x[1], [mixc(c, g, 0.8) for c in x[2]], *x[3:]) if x[3] == "wood_end" else x for x in m.faces]
        for a, b, k in KIN:
            have = {x[3] for x in m.faces}
            if len(have) <= 6:
                break
            if a in have and b in have and not (a == "foliage_grass"):
                m.faces = [(x[0], x[1], [mulc(c, k) for c in x[2]], b, x[4]) if x[3] == a else x for x in m.faces]
        if len({x[3] for x in m.faces}) > 6:  # then without the ferns
            m.faces = [x for x in m.faces if x[3] != "foliage"]
        return m
    f.__doc__ = gen.__doc__
    return f


# ================================================================ surfaces

def skin(m, bm, matfn, colfn, uv=2.0, sharp=35):
    """A bmesh into the model, each face with its own material: matfn(centre, normal) -> name, colfn(point, normal, material) -> colour."""
    bm.normal_update()
    bm.verts.index_update()
    base, k0, sh = len(m.verts), len(m.faces), math.radians(sharp)
    m.verts.extend(q.co.copy() for q in bm.verts)
    buv = box_uv(uv)
    for f in bm.faces:
        mat = matfn(f.calc_center_median(), f.normal)
        m.face([base + l.vert.index for l in f.loops], [buv(f, l) for l in f.loops], [colfn(l.vert.co, l.vert.normal, mat) for l in f.loops], mat,
               [f.normal.copy() if l.vert.normal.angle(f.normal, 0) > sh else (l.vert.normal * 0.65 + f.normal * 0.35).normalized() for l in f.loops])
    bm.free()
    return BVHTree.FromPolygons(m.verts, [f[0] for f in m.faces[k0:]])


def sweep(rows, close=False, ends=False):
    """Points in rows -> bmesh; rows run along +x, points from the front foot over the top to the back."""
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in r] for r in rows]
    n = len(rows[0])
    for a, b in zip(vs, vs[1:]):
        for j in range(n if close else n - 1):
            bm.faces.new((a[j], b[j], b[(j + 1) % n], a[(j + 1) % n]))
    if ends:
        bm.faces.new(vs[0])
        bm.faces.new(vs[-1][::-1])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return bm


def cast(tree, p, d=-UP):
    at, n, _, _ = tree.ray_cast(V(p), V(d).normalized())
    return (at, n) if at else None


def drop(tree, x, y, z=0.0):
    q = cast(tree, (x, y, 40))
    return q[0].z if q else z


def turf(p, n, sd=0.0, k=1.0):
    c = mixc(GREEN(TURF_DARK), GREEN(TURF), smooth01(0.5 + 1.3 * NO(p, 1.1, sd)))
    return mulc(mixc(c, C("#4a4234"), 0.45 * smooth01(NO(p, 2.3, sd + 9) * 3 - 0.5)), k * (0.85 + 0.5 * NO(p, 6, sd)))


def quad(m, pts, n, col, mat="detail"):
    n, pts = V(n), [V(p) for p in pts]
    if (pts[1] - pts[0]).cross(pts[2] - pts[0]).dot(n) < 0:
        pts = pts[::-1]
    cc = col if isinstance(col, list) else [C(col) if isinstance(col, str) else col] * 4
    m.face([m.v(p) for p in pts], [(p.x * 0.5, p.y * 0.5 + p.z * 0.5) for p in pts], cc[:len(pts)], mat, [n] * len(pts))


def water(m, rng, at, rx, ry, deep="#100f0c", rim="#2c2a20", n=22, wob=0.18, edge=None):
    """Standing water, black with peat or milky with clay; edge(a) = its outline."""
    at, sd = V(at), rng.uniform(0, 50)
    a_, b_ = C(deep), C(rim)
    e = edge or (lambda a: 1 + wob * noise.noise(V((math.cos(a) * 1.6 + sd, math.sin(a) * 1.6, 0))))
    ring_ = [[m.v(at + V((math.cos(a) * rx * e(a), math.sin(a) * ry * e(a), 0)) * k) for a in [i * math.tau / n for i in range(n)]] for k in (0.6, 1.0)]
    mid, c1 = m.v(at), mixc(a_, b_, 0.3)
    uv = lambda ix: [(m.verts[i].x * 0.4, m.verts[i].y * 0.4) for i in ix]  # noqa: E731
    for k in range(n):
        q = (k + 1) % n
        f = (mid, ring_[0][k], ring_[0][q])
        m.face(f, uv(f), (a_, c1, c1), "gloss_water", [UP] * 3)
        f = (ring_[0][k], ring_[1][k], ring_[1][q], ring_[0][q])
        m.face(f, uv(f), (c1, b_, b_, c1), "gloss_water", [UP] * 4)


# ================================================================ timber, rope, stone pieces

def slat(m, rng, a, b, w, t, up=UP, tint=WOODS, mat="planks", col=None, skew=0.0):
    """A plain board (or slab) from a to b: twelve triangles, darker where it touches the ground."""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    s = V(up).cross(d)
    s = (s if s.length > 1e-3 else X.cross(d)).normalized()
    u = d.cross(s)
    c = mulc(C(tint), rng.uniform(0.72, 1.05))
    o, L_, r0 = rng.random(), (b - a).length, rng.random()
    j1, j2 = rng.uniform(-skew, skew), rng.uniform(-skew, skew)
    p = lambda e, i, j: (b + d * (j1 * i) if e else a + d * (j2 * i)) + s * i * w / 2 + u * j * t / 2  # noqa: E731
    for n, f in ((u, [(0, -1, 1), (1, -1, 1), (1, 1, 1), (0, 1, 1)]), (-u, [(0, -1, -1), (0, 1, -1), (1, 1, -1), (1, -1, -1)]), (s, [(0, 1, -1), (0, 1, 1), (1, 1, 1), (1, 1, -1)]), (-s, [(0, -1, -1), (1, -1, -1), (1, -1, 1), (0, -1, 1)]),
                 (d, [(1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)]), (-d, [(0, -1, -1), (0, -1, 1), (0, 1, 1), (0, 1, -1)])):
        q = [p(*k) for k in f]
        if (q[1] - q[0]).cross(q[2] - q[0]).dot(n) < 0:
            q, f = q[::-1], f[::-1]
        if mat == "planks":
            uv = [(o + (k[1] if abs(n.dot(u)) > 0.5 else k[2] * 0.4) * 0.09, r0 + L_ * k[0] / 1.7) for k in f]
        else:
            uv = [(o + (k[1] * w if abs(n.dot(s)) < 0.5 else k[2] * t) / 2.4, r0 + (L_ * k[0] if abs(n.dot(d)) < 0.5 else k[2] * t) / 1.2) for k in f]
        m.face([m.v(v) for v in q], uv, [mulc(col(v, n) if col else c, (0.86 + 0.24 * NO(v, 2.3)) * (0.7 + 0.3 * min(1, max(0, v.z / 0.5)))) for v in q], mat, [n] * 4)


def pole(m, rng, a, b, r=0.08, tint=OLDWOOD, sides=7, moss=0.4, sag=0.03, segs=2):
    c, g = mulc(C(tint), rng.uniform(1.0, 1.35)), GREEN("#4c5e34")
    log_between(m, rng, a, b, r, "bark_dead", lambda f, th, co: mixc(mulc(c, 0.65 + 0.35 * min(1, max(0, co.z / 0.7))), g, moss * smooth01(0.6 - co.z * 1.5 + NO(co, 1.4))), segs=segs, sag=sag, sides=sides)


def line(m, pts, r=0.018, col=HEMP, sides=4, mat="detail"):
    c = C(col)
    tube(m, [V(p) for p in pts], [r] * len(pts), mat, sides=sides, colfn=lambda f, th, co: mulc(c, 0.8 + 0.3 * math.sin(f * 40 + th)))


def sagline(m, a, b, r=0.018, sag=0.1, col=HEMP, n=6):
    a, b = V(a), V(b)
    line(m, [a.lerp(b, k / n) - UP * sag * math.sin(math.pi * k / n) for k in range(n + 1)], r, col)


def lash(m, at, axis, r, turns=3, thick=0.018, col=HEMP):
    axis = V(axis).normalized()
    s, n = axis.orthogonal().normalized(), 7
    line(m, [V(at) + axis * (k / n - turns / 2) * thick * 1.9 + (Matrix.Rotation(k * math.tau / n, 3, axis) @ s) * (r + thick * 0.5) for k in range(turns * n + 1)], thick, col, 3)


def iron(f=0, th=0, co=(0, 0, 0)):
    return mixc(C(IRONC), C("#5c4638"), 0.5 + 0.5 * NO(co, 5))


def ironc(co, n=None):
    return iron(0, 0, co)


def rod(m, pts, r=0.02, sides=5, r1=None):
    pts = [V(p) for p in pts]
    tube(m, pts, taper(len(pts), r, r1 or r), "metal_rust", sides=sides, colfn=iron, cap0="flat", cap1="flat", cap_mat="metal_rust")


def stone_col(rng, tint="#d4d0c4", moss=0.5, foot=0.5):
    """Tint of a stone: damp at the foot, moss where it looks up."""
    c, sd, mc = C(tint, rng.uniform(0.75, 1.02)), rng.uniform(0, 90), GREEN(P.MOSS_GREEN, rng.uniform(1.0, 1.2))
    return lambda co, n: mixc(mulc(c, (1 - foot + foot * min(1, max(0, co.z / 0.8))) * (0.92 + 0.3 * NO(co, 1.3, sd))), mc, moss * smooth01((n.z - 0.5) * 2.5 + NO(co, 1.5, sd) * 1.2))


def hewn(m, rng, c, half, r=ID, col=None, bevel=0.03, wear=0.02, mat="granite", uv=1.6, sharp=40):
    """One stone, turned by r; bevel 0 = twelve triangles."""
    bm = _bm_box(half, min(bevel, min(half) * 0.4), 1, wear, rng)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(V(c)) @ r.to_4x4(), verts=bm.verts)
    bm.normal_update()
    o, base = (rng.random(), rng.random()), box_uv(uv)
    m.add_bm(bm, mat, lambda f, l: tuple(a + b for a, b in zip(base(f, l), o)), col or stone_col(rng), sharp=math.radians(sharp))
    bm.free()


def drystone(m, rng, a, b, top, thick=0.4, course=0.3, wide=(0.35, 0.65), hole=None, tint="#d4d0c4", moss=0.45, mat="granite", bevel=0.0, wear=0.035, both=False):
    """Wall of laid stones from a to b, one stone thick; top(x), hole(x, z) as along the wall."""
    a, b = V(a), V(b)
    ln = (b - a).length
    r = rot(z=math.atan2(b.y - a.y, b.x - a.x))
    z = -0.06
    while z < 6:
        x, any_, h = 0.0, False, course * rng.uniform(0.85, 1.15)
        while x < ln - 0.02:
            w = min(rng.uniform(*wide), ln - x)
            if ln - x - w < wide[0] * 0.5:
                w = ln - x
            xm = x + w / 2
            if z + h * 0.6 < top(xm):
                any_ = True
                if not (hole and hole(xm, z + h / 2)):
                    hewn(m, rng, a.lerp(b, xm / ln) + V((0, 0, z + h / 2)) + r @ V((0, rng.uniform(-0.03, 0.03), 0)), (w / 2 + 0.005, thick / 2 * rng.uniform(0.9, 1.1), h / 2 + 0.008), r @ rot(rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), rng.uniform(-0.05, 0.05)), stone_col(rng, tint, moss), bevel, wear, mat)
            x += w
        z += h
        if not any_:
            break


def roof(m, rng, a, b, c, d, thick=0.18, sag=0.12, nx=8, ny=5, mat="thatch", col=None, rag=0.12, uv=1.6, bump=0.35):
    """A thick covering over the field a-b (eaves) up to d-c (top): sagging, its eaves ragged."""
    a, b, c, d = (V(p) for p in (a, b, c, d))
    n = (b - a).cross(d - a).normalized()
    n = -n if n.z < 0 else n
    sd = rng.uniform(0, 50)
    g = []
    for lay in (1, 0):
        rows = []
        for j in range(ny + 1):
            v, row = j / ny, []
            for i in range(nx + 1):
                u = i / nx
                p = a.lerp(b, u).lerp(d.lerp(c, u), v) - n * sag * math.sin(math.pi * u) * math.sin(math.pi * (0.2 + 0.6 * v))
                p += n * (lay * thick * (1 + bump * noise.noise(V((u * 5, v * 4, sd)))) + 0.03 * noise.noise(V((u * 3, v * 3, sd))))
                if j == 0:
                    p += (a - d).normalized() * rag * (noise.noise(V((u * 14, lay * 3, sd))) + 0.4)
                row.append(p)
            rows.append(row)
        g.append(rows)
    base, gr = C("#a8a294"), GREEN("#52663a")
    col = col or (lambda p: mixc(mulc(base, 0.84 + 0.4 * NO(p, 2.2, sd)), gr, 0.7 * smooth01(NO(p, 0.8, sd) * 2.6 - 0.1)))
    top, bot = g
    L_, S_ = (b - a).normalized(), (d - a).normalized()

    def face(q, nn, k=1.0):
        if (q[1] - q[0]).cross(q[2] - q[0]).dot(nn) < 0:
            q = q[::-1]
        m.face([m.v(p) for p in q], [((p - a).dot(L_) / uv, ((p - a).dot(S_) + (p - a).dot(n)) / uv) for p in q], [mulc(col(p), k) for p in q], mat, [V(nn).normalized()] * 4 if k < 1 else None)
    for j in range(ny):
        for i in range(nx):
            face([top[j][i], top[j][i + 1], top[j + 1][i + 1], top[j + 1][i]], n)
            face([bot[j][i], bot[j][i + 1], bot[j + 1][i + 1], bot[j + 1][i]], -n, 0.4)
    for i in range(nx):
        face([top[0][i], top[0][i + 1], bot[0][i + 1], bot[0][i]], a - d, 0.75)
        face([top[ny][i], top[ny][i + 1], bot[ny][i + 1], bot[ny][i]], d - a, 0.75)
    for j in range(ny):
        face([top[j][0], top[j + 1][0], bot[j + 1][0], bot[j][0]], a - b, 0.75)
        face([top[j][nx], top[j + 1][nx], bot[j + 1][nx], bot[j][nx]], b - a, 0.75)
    return top


def ladder(m, rng, a, b, side=X, w=0.4, n=7, r=0.032):
    a, b, s = V(a), V(b), V(side).normalized() * w / 2
    for q in (-1, 1):
        pole(m, rng, a + s * q, b + s * q * 0.9, r, WOODS, 5)
    for k in range(n):
        p = a.lerp(b, (k + 0.7) / (n + 0.4))
        slat(m, rng, p - s * 1.05, p + s * 1.05, 0.045, 0.035, UP, WOODS)


# ================================================================ things people put down

def spade(m, rng, a, b, wing=False, w=0.12, tint="#b0a494"):
    """a = grip, b = point; wing = the slane of the peat cutters, a narrow blade with a second one at right angles."""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    s = d.cross(Y if abs(d.y) < 0.8 else X).normalized()
    n = s.cross(d)
    g = b - d * 0.34
    w = 0.075 if wing else w
    tube(m, [a, g + d * 0.08], [0.022, 0.02], "planks", sides=6, colfn=plain(tint), cap0="flat", cap_mat="planks")
    tube(m, [a - s * 0.08, a + s * 0.08], [0.02, 0.02], "planks", sides=5, colfn=plain(tint), cap0="flat", cap1="flat", cap_mat="planks")
    for sg in (1, -1):
        quad(m, [g - s * w + n * 0.01 * sg, g + s * w + n * 0.01 * sg, b + s * w * 0.8 + n * 0.012 * sg, b - s * w * 0.8 + n * 0.012 * sg], n * sg, iron(0, 0, b), "metal_rust")
        if wing:
            quad(m, [g + s * (w + 0.008 * sg) + d * 0.04, g + s * (w + 0.008 * sg) + n * 0.12 + d * 0.1, b + s * (w * 0.8 + 0.008 * sg) + n * 0.1, b + s * (w * 0.8 + 0.008 * sg)], s * sg, iron(0, 0, b), "metal_rust")


def pick(m, a, b, s=1.0, side=None):
    a, b = V(a), V(b)
    tube(m, [a, b], [0.026, 0.026], "planks", sides=6, colfn=plain("#a89c8c"), cap0="flat", cap1="flat", cap_mat="planks")
    d = (b - a).normalized()
    e = V(side).normalized() if side else d.cross(Y if abs(d.y) < 0.8 else X).normalized()
    tube(m, [b - e * 0.36 * s - d * 0.1, b - e * 0.17 * s, b, b + e * 0.17 * s, b + e * 0.36 * s - d * 0.1], [0.005, 0.026, 0.038, 0.026, 0.005], "metal_rust", sides=5, colfn=iron)


def hammer(m, rng, a, b, head=(0.05, 0.05, 0.11), wood=False):
    """a = grip, b = head."""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    tube(m, [a, b], [0.018, 0.02], "planks", sides=5, colfn=plain("#a89c8c"), cap0="flat", cap_mat="planks")
    e = d.cross(Y if abs(d.y) < 0.8 else X).normalized()
    slat(m, rng, b - e * head[2], b + e * head[2], head[0] * 2, head[1] * 2, d, "#a89c8c" if wood else IRONC, "planks" if wood else "metal_rust")


def bucket(m, rng, at, r=0.16, h=0.29, fill=None, tilt=ID):
    s = M()
    lathe(s, (0, 0, 0), [(0, 0.0), (r * 0.8, 0.0), (r, h), (r * 0.9, h), (r * 0.76, 0.06), (0, 0.06)], lambda co, n: mulc(C(WOODS), 0.6 + 0.4 * (math.sin(math.atan2(co.y, co.x) * 11) > -0.75) * (0.5 if co.xy.length < r * 0.76 else 1)), "planks", n=11)
    for z in (0.2, 0.78):
        q = r * (0.8 + 0.2 * z)
        lathe(s, (0, 0, h * z), [(q, -0.018), (q + 0.012, -0.018), (q + 0.012, 0.018), (q, 0.018)], ironc, "metal_rust", n=11)
    rod(s, [V((math.cos(a) * r, 0, h + math.sin(a) * r * 0.95)) for a in [i * math.pi / 6 for i in range(7)]], 0.01, 4)
    if fill:
        ball(s, V((0, 0, h * 0.82)), r * 0.88, C(fill), "detail", 0.35, 1)
    into(m, s, at, tilt)


def boot(m, rng, at, yaw=0.0, lie=False, tint="#4c4238"):
    s, c = M(), C(tint)
    f = lambda t, th, co: mulc(c, 0.7 + 0.5 * NO(co, 9))  # noqa: E731
    tube(s, [V((0, 0.02, 0.05)), V((0, 0.01, 0.14)), V((0.005, 0.02, 0.26)), V((0.02, 0.03, 0.33))], [0.055, 0.052, 0.065, 0.075], "detail", sides=8, colfn=f)
    tube(s, [V((0.02, 0.03, 0.325)), V((0.0, 0.02, 0.2))], [0.068, 0.05], "detail", sides=8, colfn=plain("#0c0a08"))
    tube(s, [V((0, 0.08, 0.045)), V((0, 0.0, 0.06)), V((0, -0.1, 0.045)), V((0, -0.19, 0.035))], [0.03, 0.055, 0.05, 0.02], "detail", sides=7, colfn=f, cap0="flat", cap1="flat", cap_mat="detail")
    into(m, s, at, rot(z=yaw) @ (rot(y=1.45) if lie else ID))


def cap(m, rng, at, tint="#5c5648"):
    """A flat cap laid down."""
    lathe(m, at, [(0.125, 0), (0.135, 0.03), (0.13, 0.07), (0.07, 0.095), (0, 0.095)], lambda co, n: mulc(C(tint), 0.8 + 0.3 * NO(co, 12)), "homespun", n=10, bump=0.1)
    slat(m, rng, V(at) + V((-0.07, -0.14, 0.012)), V(at) + V((0.07, -0.14, 0.012)), 0.08, 0.015, UP, tint, "homespun")


def coat(m, rng, at, ln=0.8, w=0.42, tint="#646050", yaw=0.0):
    """A coat hung up by its collar: folds, empty sleeves."""
    s, sd = M(), rng.uniform(0, 50)
    rows = []
    for j in range(7):
        t = j / 6
        half = w * (0.18 + 0.34 * smooth01(t * 3) + 0.12 * t)
        rows.append([V((math.cos(a) * half, math.sin(a) * (0.07 + 0.06 * t) * (1 + 0.5 * math.sin(a * 5 + sd)), -ln * t + 0.02 * math.sin(a * 3 + sd) * t)) for a in [k * math.tau / 14 for k in range(15)]])
    c = C(tint)
    sheet(s, rows, "homespun", lambda co, t: mulc(c, 0.75 + 0.5 * NO(co, 5, sd)), 0.8, outward=lambda p: V((p.x, p.y, 0)), back=mulc(c, 0.35))
    for q in (-1, 1):
        tube(s, [V((q * w * 0.42, 0, -0.1)), V((q * w * 0.62, -0.03, -0.3)), V((q * w * 0.6, -0.08, -0.62))], [0.06, 0.06, 0.055], "homespun", sides=7, colfn=lambda f, th, co: mulc(c, 0.75 + 0.5 * NO(co, 5, sd)), cap1="flat", cap_mat="homespun")
    into(m, s, at, rot(z=yaw))


def flame(m, rng, at, h=0.1, r=0.026, lit=True, k=1.0):
    """A candle in its own wax."""
    at = V(at)
    lathe(m, at, [(r * 2.2, 0), (r * 1.3, 0.012), (r, 0.02), (r * 0.9, h), (0, h - 0.004)], lambda co, n: C("#b8b098", 0.7 + 0.3 * smooth01((co.z - at.z) / h)), "detail", n=7)
    if lit:
        lathe(m, at + UP * h, [(0, 0), (0.013 * k, 0.018 * k), (0, 0.055 * k)], lambda co, n: C("#ffd890"), "glow_candle", n=5)


def lamp(m, rng, at, s=1.0, lit=True):
    """The diggers' lamp: iron cage, small flame."""
    at = V(at)
    ball(m, at, 0.07 * s, C("#ffcf80") if lit else C("#34383a"), "glow_candle" if lit else "detail", 1.35, 1)
    for k in range(4):
        o = flat(k * math.pi / 2 + 0.5) * 0.105 * s
        rod(m, [at + o * 0.95 - UP * 0.14 * s, at + o * 1.05, at + o * 0.95 + UP * 0.14 * s], 0.011 * s, 4)
    lathe(m, at - UP * 0.17 * s, [(0, 0), (0.12 * s, 0), (0.12 * s, 0.035 * s), (0, 0.035 * s)], ironc, "metal_rust", n=8)
    lathe(m, at + UP * 0.13 * s, [(0.13 * s, 0), (0.14 * s, 0.02 * s), (0.05 * s, 0.1 * s), (0.03 * s, 0.14 * s), (0, 0.14 * s)], ironc, "metal_rust", n=8)
    rod(m, [at + UP * 0.25 * s + V((math.cos(a), 0, math.sin(a))) * 0.045 * s for a in [i * math.tau / 7 for i in range(8)]], 0.009 * s, 4)


def smallwheel(m, c, r, w=0.07, axis=Y, spokes=5):
    c, axis = V(c), V(axis).normalized()
    u = axis.orthogonal().normalized()
    v = axis.cross(u)
    rim = [c + (u * math.cos(k * math.tau / 12) + v * math.sin(k * math.tau / 12)) * r * 0.88 for k in range(13)]
    tube(m, rim, [r * 0.12] * 13, "metal_rust", sides=5, colfn=iron)
    for k in range(spokes):
        o = u * math.cos(k * math.tau / spokes + 0.3) + v * math.sin(k * math.tau / spokes + 0.3)
        tube(m, [c + o * r * 0.1, c + o * r * 0.85], [r * 0.08, r * 0.06], "metal_rust", sides=4, colfn=iron)
    tube(m, [c - axis * w * 0.7, c + axis * w * 0.7], [r * 0.2, r * 0.2], "metal_rust", sides=7, colfn=iron, cap0="flat", cap1="flat", cap_mat="metal_rust")


# ================================================================ peat

def peat(m, rng, c, r=ID, dry=0.6, s=1.0):
    """One cut peat: a crumbly brick, black when wet, brown when dry."""
    k = rng.uniform(0.7, 1.1)
    col = mulc(mixc(C("#32281f"), C("#6c5646"), dry), k)
    bm = _bm_box((0.19 * s, 0.075 * s, 0.06 * s), 0, 1, 0.012 * s, rng)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(V(c)) @ r.to_4x4(), verts=bm.verts)
    bm.normal_update()
    m.add_bm(bm, "pit_earth", box_uv(1.1), lambda co, n: mulc(col, 1.05 + 0.5 * n.z if n.z > 0 else 0.9), sharp=0.1)
    bm.free()


def footing(m, rng, at, n=5, dry=0.5):
    """Peats leant together to dry, one on top."""
    a0 = rng.uniform(0, 6)
    for k in range(n):
        a = a0 + k * math.tau / n
        peat(m, rng, V(at) + flat(a) * 0.11 + UP * 0.15, rot(z=a) @ rot(y=1.18), dry)
    peat(m, rng, V(at) + UP * 0.36, rot(rng.uniform(-0.1, 0.1), 0.1, rng.uniform(0, 3)), dry)


def peat_face(rng, ln, h=1.25, steps=((0.0, 0.62), (0.3, 1.0)), back=2.0, path_=None, cut=0.1, wild=0.0, dip=None):
    """The cutting: a bank of peat whose face still shows every spade. steps = (how far back, up to which part of the height).
    -> bmesh, its paint. path_(s) = (point on the ground at the face, direction to the back)."""
    sd, bw = rng.uniform(0, 90), 0.23
    n = round(ln / bw)
    path_ = path_ or (lambda s: (V((s, 0, 0)), V((0, 1, 0))))
    rows = []
    for k in range(n):
        off = [rng.choice([0, 0, 0, cut, cut * 1.5]) for _ in steps]
        for e in (0.015, 0.985):
            s = -ln / 2 + (k + e) * ln / n
            t = min(1, (ln / 2 - abs(s)) / 1.1)
            t = smooth01(t) ** 0.7
            hh = h * t * (1 + 0.12 * noise.noise(V((s * 0.6, sd, 0)))) * (dip(s) if dip else 1)
            pr = [(-0.12, -0.08)]
            z0 = -0.02
            for (y, z), o in zip(steps, off):
                w = wild * noise.noise(V((s * 1.1, z * 3, sd)))
                pr += [(y + o + w, z0 + 0.02), (y + o * 0.8 + w + 0.02, z * hh - 0.14 * t), (y + w + 0.03 + o * 0.6, z * hh)]
                z0 = z * hh
            y1 = steps[-1][0]
            pr += [(y1 - 0.04 + wild * noise.noise(V((s * 1.1, 3, sd))), hh + 0.02), (y1 + 0.02, hh + 0.1 * t), (y1 + 0.35, hh + 0.13 * t), (y1 + back * 0.5, hh * 0.92), (y1 + back * 0.8, hh * 0.45), (y1 + back, -0.08)]
            o, d = path_(s)
            rows.append([o + d * (y + 0.12 * noise.noise(V((s * 0.7, y, sd))) * (j > len(pr) - 6)) + UP * (z + 0.05 * noise.noise(V((s * 1.7, y * 2, sd))) * (0 < z) * (j > len(pr) - 6)) for j, (y, z) in enumerate(pr)])
    nf = len(steps) * 3 + 1
    return sweep(rows), sd, nf


def peat_skin(m, bm, sd, h):
    top = lambda c, n: n.z > 0.35 and c.z > h * 0.72  # noqa: E731

    def mat(c, n):
        return "pit_turf" if n.y > 0.15 or top(c, n) else "pit_earth"

    def col(p, n, mt):
        if mt == "pit_turf":
            return turf(p, n, sd)
        z = p.z / h
        c = mixc(C("#30261f"), C("#604a3a"), smooth01(z * 1.1 + 0.25 * NO(p, 2, sd)))  # black below, brown and full of roots above
        return mulc(c, 0.75 + 0.5 * NO((p.x * 3, p.y, p.z), 1.5, sd) + 0.35 * max(0, n.z))
    return skin(m, bm, mat, col, 1.6, 25)


def rim_grass(m, rng, tree, spots, h=(0.3, 0.55), n=2):
    for x, y in spots:
        q = cast(tree, (x, y, 30))
        if q and q[0].z > 0.1:
            tuft(m, rng, q[0], rng.uniform(*h), n, rng.choice(["grass_tall", "grass_short"]), tone=rng.choice(["grass", "deep"]))


def gen_peat_bank(rng, v):
    """1 a long cutting, the day's peats laid out along its top, the slane left standing; 2 a corner with a plank up to it; 3 an old face that slumped and gave something back."""
    m = M()
    if v == 0:
        bm, sd, _ = peat_face(rng, 6.4, 1.3, ((0.0, 0.5), (0.42, 1.0)))
        tree = peat_skin(m, bm, sd, 1.3)
        water(m, rng, (-0.5, -0.95, 0.035), 2.5, 0.7)
        for k in range(15):
            x = -2.2 + 0.31 * k
            if k not in (9, 10):
                peat(m, rng, (x, 0.78 + rng.uniform(-0.05, 0.05), drop(tree, x, 0.78) + 0.06), rot(z=1.57 + rng.uniform(-0.25, 0.25)), 0.15)
        for k in range(5):
            x = -1.9 + 0.33 * k
            peat(m, rng, (x, 0.2, drop(tree, x, 0.2) + 0.05), rot(z=rng.uniform(1.2, 1.9)), 0.0)
        for k in range(5):
            footing(m, rng, (-1.6 + 0.85 * k, 1.5 + 0.2 * (k % 2), drop(tree, -1.6 + 0.85 * k, 1.5 + 0.2 * (k % 2)) - 0.03))
        z = drop(tree, 0.9, 0.2)
        spade(m, rng, (1.02, 0.05, z + 1.12), (0.9, 0.2, z - 0.16), wing=True)
        slat(m, rng, (-0.2, -1.75, 0.07), (0.9, 0.0, 0.1), 0.26, 0.05)
        rim_grass(m, rng, tree, [(rng.uniform(-2.9, 2.9), 0.5 + rng.random() ** 2 * 1.5) for _ in range(26)])
        P.grass_foot(m, rng, [(-3.1, -0.4, 0), (3.0, -0.4, 0), (-2.0, -1.7, 0), (2.3, -1.4, 0)], 8, 0.3)
    elif v == 1:
        r_, a_ = 0.7, 3.0

        def path_(s):  # north along the left leg, round the corner, east along the back one
            q = r_ * math.pi / 2
            if s < -q / 2:
                return V((-1.7, -r_ + s + q / 2 + 0.9, 0)), V((-1, 0, 0))
            if s > q / 2:
                return V((-1.7 + r_ + s - q / 2, 0.9, 0)), V((0, 1, 0))
            a = math.pi - (s + q / 2) / r_
            return V((-1.7 + r_ + math.cos(a) * r_, 0.9 - r_ + math.sin(a) * r_, 0)), V((math.cos(a), math.sin(a), 0))
        bm, sd, _ = peat_face(rng, 7.6, 1.5, ((0.0, 0.36), (0.3, 0.7), (0.6, 1.0)), 1.7, path_, 0.09)
        tree = peat_skin_corner(m, bm, sd, 1.5)
        water(m, rng, (0.4, -0.75, 0.035), 1.75, 1.1)
        slat(m, rng, (2.0, -1.4, 0.06), (0.75, 1.3, 1.12), 0.3, 0.05)  # up to the first bench and on
        for k in range(4):
            p = V((2.0, -1.4, 0.1)).lerp(V((0.75, 1.3, 1.16)), 0.18 + 0.2 * k)
            slat(m, rng, p - V((0.15, 0.06, 0)), p + V((0.15, 0.06, 0)), 0.05, 0.03, UP, OLDWOOD)
        for k in range(8):
            x, y = -0.2 + 0.32 * k, 2.0
            peat(m, rng, (x, y, drop(tree, x, y) + 0.05), rot(z=1.57 + rng.uniform(-0.3, 0.3)), 0.2)
        bucket(m, rng, (2.4, -0.7, 0), fill="#1c1814")
        z = drop(tree, -1.85, -0.6)
        spade(m, rng, (-1.75, -0.75, z + 1.1), (-1.88, -0.6, z - 0.15), wing=True)
        coat(m, rng, (-1.72, -0.78, z + 1.13), 0.75, 0.42, "#5c5a4e", 1.2)
        rim_grass(m, rng, tree, [(-1.7 - 0.8 - rng.random() ** 2 * 0.9, rng.uniform(-2.3, 1.4)) for _ in range(12)] + [(rng.uniform(-1.9, 2.9), 1.6 + rng.random() ** 2 * 1.1) for _ in range(14)])
        for k in range(4):
            tuft(m, rng, (rng.uniform(1.9, 2.4), rng.uniform(-0.3, 0.2), 0), 0.9, 3, tone="reed", lean=0.1)
        P.grass_foot(m, rng, [(-1.6, -2.4, 0), (3.2, 0.7, 0), (0.6, -2.0, 0)], 8, 0.3)
    else:
        bm, sd, _ = peat_face(rng, 5.8, 1.45, ((0.0, 0.42), (0.32, 1.0)), 2.1, None, 0.05, 0.75, lambda s: 1 - 0.55 * math.exp(-((s - 1.1) / 0.7) ** 2))
        tree = peat_skin(m, bm, sd, 1.45)
        bm = bmesh.new()  # what slid down
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
        for q in bm.verts:
            k = 1 + 0.35 * NO(q.co, 1.8, sd)
            q.co = V((1.15 + q.co.x * 1.0 * k, -0.25 + q.co.y * 1.05 * k, max(-0.08, q.co.z * 0.5 * k)))
        skin(m, bm, lambda c, n: "pit_earth", lambda p, n, mt: mulc(mixc(C("#382c24"), GREEN(TURF_DARK), 0.5 * smooth01(NO(p, 1.6, sd) * 3)), 0.8 + 0.3 * n.z), 1.6)
        water(m, rng, (-0.9, -0.85, 0.035), 1.6, 0.65)
        crook_ = [(-2.5, 0.9, 0.62), (-1.6, 0.1, 0.72), (-0.7, -0.6, 0.62), (0.1, -1.4, 0.42), (0.5, -2.0, 0.5)]  # bog oak, black as the water
        tube(m, [V(p) for p in crook_], [0.17, 0.2, 0.17, 0.13, 0.03], "bark_oak", sides=9, colfn=plain("#3c3630"))
        for a, b in (((-0.7, -0.6, 0.66), (-0.9, -1.4, 1.05)), ((0.0, -1.3, 0.45), (0.65, -1.35, 0.8))):
            tube(m, [V(a), V(a).lerp(V(b), 0.6) + UP * 0.06, V(b)], [0.09, 0.05, 0.012], "bark_oak", sides=6, colfn=plain("#3c3630"))
        # a post older than the fields, with a face: it has been looking out of the peat since the bank came down
        s = M()
        n_ = 9
        for i in range(n_):
            pass
        carved(s, rng, 1.35, 0.17)
        into(m, s, (0.85, 0.0, 0.05), rot(-0.12, 0.2, -0.15))
        rim_grass(m, rng, tree, [(rng.uniform(-2.6, 2.6), 0.6 + rng.random() ** 2 * 1.4) for _ in range(26)], (0.35, 0.65))
        for k in range(5):
            tuft(m, rng, (rng.uniform(-2.6, -1.9), rng.uniform(-1.3, -0.5), 0), 0.9, 3, tone="reed", lean=0.12)
        P.grass_foot(m, rng, [(-2.8, 0, 0), (2.7, -0.3, 0), (2.0, -1.1, 0)], 8, 0.3)
    return m


def peat_skin_corner(m, bm, sd, h):
    def mat(c, n):
        return "pit_turf" if (n.z > 0.3 and c.z > h * 0.78) or c.y > 2.0 or c.x < -2.75 else "pit_earth"

    def col(p, n, mt):
        if mt == "pit_turf":
            return turf(p, n, sd)
        c = mixc(C("#30261f"), C("#604a3a"), smooth01(p.z / h * 1.1 + 0.25 * NO(p, 2, sd)))
        return mulc(c, 0.75 + 0.5 * NO((p.x * 3, p.y * 3, p.z), 1.5, sd) + 0.35 * max(0, n.z))
    return skin(m, bm, mat, col, 1.6, 25)


def carved(m, rng, h, r, tint="#584c40"):
    """A post with a long plain face: brow, nose, two holes, a mouth. Front -Y."""
    n, k = 26, 16
    rows = []
    g = lambda x, z, cx, cz, sx, sz: math.exp(-((x - cx) / sx) ** 2 - ((z - cz) / sz) ** 2)  # noqa: E731
    sd = rng.uniform(0, 50)
    zf = h - 0.42
    for i in range(k + 1):
        pass
    bm = bmesh.new()
    for i in range(n + 1):
        z = h * i / n
        row = []
        rr = r * (1.0 - 0.12 * z / h) * (1 if i < n else 0.55) * (1 - 0.18 * math.exp(-((z - zf + 0.24) / 0.06) ** 2))
        for j in range(k):
            a = j * math.tau / k - math.pi / 2
            x, y = math.cos(a) * rr, math.sin(a) * rr
            if y < 0:
                y *= 0.8
                q = z - zf
                y -= r * (0.35 * g(x, q, 0, 0.0, 0.025, 0.09) + 0.3 * g(x, q, 0, 0.13, 0.12, 0.03) - 0.45 * (g(x, q, 0.06, 0.06, 0.035, 0.035) + g(x, q, -0.06, 0.06, 0.035, 0.035)) - 0.3 * g(x, q, 0, -0.14, 0.055, 0.018))
            row.append(bm.verts.new(V((x + 0.01 * noise.noise(V((z * 4, a, sd))), y, z))))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for j in range(k):
            bm.faces.new((a[j], a[(j + 1) % k], b[(j + 1) % k], b[j]))
    bm.faces.new(rows[-1])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    c = C(tint)

    def col(p, nn, mt):
        q = p.z - zf
        dark = max(g(abs(p.x), q, 0.06, 0.06, 0.03, 0.03), g(p.x, q, 0, -0.14, 0.05, 0.016)) if p.y < 0 else 0
        return mulc(c, (1 - 0.85 * dark) * (0.85 + 0.4 * noise.noise(V((p.x * 14, p.y * 14, p.z * 2)))))
    skin(m, bm, lambda c_, nn: "bark_dead", col, 0.9, 40)


def gen_peat_stack(rng, v):
    """1 the round stack thatched with turf; 2 the long rick, herringbone, one end carried off; 3 a field of footings, a creel among them."""
    m = M()
    if v == 0:
        n = 13
        for j in range(n):
            z = 0.07 + 0.122 * j
            r = 1.0 * (1 - 0.1 * j / n) if j < 8 else 0.95 * math.cos((j - 7.6) / 6.4 * math.pi / 2) ** 0.8
            k_ = max(4, int(math.tau * r / 0.2))
            for k in range(k_):
                a = (k + 0.5 * (j % 2)) * math.tau / k_
                if j < 7 and abs(a - 5.0) < 0.42 - 0.05 * j and j > 0:  # the hole they took from
                    continue
                peat(m, rng, flat(a) * (r - 0.12) + UP * z, rot(rng.uniform(-0.05, 0.05), 0.08, a + rng.uniform(-0.12, 0.12)), 0.85)
        lathe(m, (0, 0, 0), [(0.76, 0), (0.72, 1.0), (0.4, 1.45), (0, 1.55)], lambda co, nn: C("#1c1612"), "pit_earth", n=12)
        sd = rng.uniform(0, 50)
        bm = bmesh.new()  # sods on top
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
        bmesh.ops.delete(bm, geom=[q for q in bm.verts if q.co.z < -0.1], context="VERTS")
        for q in bm.verts:
            a = math.atan2(q.co.y, q.co.x)
            k = 1 + 0.18 * noise.noise(V((math.cos(a) * 2.2, math.sin(a) * 2.2, sd)))
            q.co = V((q.co.x * 0.95 * k, q.co.y * 0.95 * k, 1.08 + q.co.z * 0.72 - 0.1 * abs(math.sin(a * 4)) * (q.co.z < 0.3)))
        skin(m, bm, lambda c, nn: "pit_turf", lambda p, nn, mt: turf(p, nn, sd, 0.95))
        for a in (0.4, 2.0, 3.5, 5.3):  # held by ropes with stones
            pts = [flat(a) * 0.1 + UP * 1.86, flat(a) * 0.6 + UP * 1.68, flat(a) * 0.98 + UP * 1.2, flat(a) * 1.06 + UP * 0.8]
            line(m, pts, 0.016)
            hewn(m, rng, pts[-1] - UP * 0.07, (0.09, 0.07, 0.1), rot(z=a), bevel=0.03)
        for k in range(9):
            peat(m, rng, flat(5.0 + rng.uniform(-0.4, 0.5)) * rng.uniform(1.15, 1.6) + UP * 0.06, rot(z=rng.uniform(0, 3)), 0.8)
        for k in range(6):
            tuft(m, rng, flat(rng.uniform(0, 6)) * rng.uniform(0, 0.5) + UP * 1.75, 0.35, 2)
        P.grass_foot(m, rng, [flat(k) * 1.1 for k in range(6)], 8, 0.15)
    elif v == 1:
        ln = 3.6
        for j in range(9):
            z = 0.07 + 0.125 * j
            w = 0.62 * (1 - 0.055 * j) if j < 6 else 0.62 * (0.67 - 0.24 * (j - 5))
            end = ln / 2 - 0.11 * j - (0.85 * smooth01(j / 5) if j else 0)
            x = -ln / 2 + 0.05 * j
            while x < end:
                lean_ = 0.5 if j % 2 else -0.5
                for s in (-1, 1):
                    if j < 8 or s < 0:
                        peat(m, rng, (x, s * (w - 0.1 if j < 8 else 0.0), z), rot(z=1.57 + lean_ * s) @ rot(y=rng.uniform(-0.05, 0.05)), 0.75)
                x += 0.185
        slat(m, rng, (-1.6, 0, 0.42), (0.35, 0, 0.42), 0.7, 0.8, UP, "#241c16", "pit_earth")
        for s in (-1, 1):  # old thatch laid over what is left
            roof(m, rng, (-1.85, s * 0.78, 0.86), (0.35, s * 0.74, 0.84), (0.3, 0, 1.24), (-1.85, 0, 1.24), 0.1, 0.05, 8, 3)
        for x in (-1.45, -0.7, 0.05):
            line(m, [(x, -0.88, 0.62), (x, -0.8, 1.0), (x, 0, 1.4), (x, 0.8, 1.0), (x, 0.88, 0.62)], 0.017)
            for s in (-1, 1):
                hewn(m, rng, (x, s * 0.9, 0.53), (0.09, 0.07, 0.1), rot(z=x), bevel=0.03)
        for k in range(12):
            peat(m, rng, (rng.uniform(1.1, 2.2), rng.uniform(-0.6, 0.5), 0.06), rot(z=rng.uniform(0, 3)), 0.7)
        creel(m, rng, (1.75, -0.95, 0), 0.6, rot(z=0.4))
        P.grass_foot(m, rng, [(-1.9, -0.6, 0), (-1.9, 0.6, 0), (0, 0.85, 0), (-0.8, -0.95, 0)], 9, 0.25)
    else:
        for i in range(5):
            for j in range(4):
                if (i, j) in ((2, 1), (4, 0)):
                    continue
                footing(m, rng, (-1.8 + 0.9 * i + rng.uniform(-0.12, 0.12) + 0.2 * j, -1.3 + 0.85 * j + rng.uniform(-0.12, 0.12), 0), rng.choice([4, 5]), rng.uniform(0.35, 0.75))
        creel(m, rng, (0.2, -0.45, 0.0), 0.75, rot(z=0.4))
        for k in range(6):
            peat(m, rng, (2.0 + rng.uniform(-0.3, 0.3), -1.3 + rng.uniform(-0.25, 0.25), 0.06), rot(z=rng.uniform(0, 3)), 0.5)
        P.grass_foot(m, rng, [(rng.uniform(-2, 2.2), rng.uniform(-1.5, 1.5), 0) for _ in range(12)], 13, 0.2, (0.25, 0.5))
    return m


def creel(m, rng, at, fill=0.6, r=ID, s=1.0):
    """Wicker back-basket with its rope, some peats in it."""
    t = M()
    col = lambda co, n: mulc(C("#a09080"), 0.62 + 0.38 * min(1, max(0, co.z / 0.4)) if math.hypot(co.x, co.y) > 0.17 + 0.17 * co.z else 0.3)  # noqa: E731
    lathe(t, (0, 0, 0), [(0, 0.0), (0.2, 0.0), (0.24, 0.25), (0.3, 0.56), (0.275, 0.56), (0.21, 0.25), (0.17, 0.05), (0, 0.05)], col, "wicker", n=12, bump=0.03)
    tube(t, [flat(k * math.tau / 12) * 0.29 + UP * 0.56 for k in range(13)], [0.024] * 13, "wicker", sides=5, colfn=plain("#8c8070"))
    line(t, [(-0.2, 0.22, 0.45), (-0.24, 0.4, 0.3), (-0.1, 0.45, 0.08), (0.1, 0.46, 0.06), (0.24, 0.4, 0.3), (0.2, 0.22, 0.45)], 0.018)
    for k in range(int(9 * fill)):
        peat(t, rng, (rng.uniform(-0.11, 0.11), rng.uniform(-0.11, 0.11), 0.3 + 0.35 * fill * k / 6), rot(rng.uniform(-0.3, 0.3), rng.uniform(-0.6, 0.6), rng.uniform(0, 3)), 0.6, 0.9)
    into(m, t, at, r, s)


def gen_peat_hut(rng, v):
    """The cutters' bothy: walls of sods, a turf roof on crooked boughs, smoke hole, a sack for a door, the candle in it still lit."""
    m = M()
    w, d, sd = 1.9, 1.55, rng.uniform(0, 50)
    for j in range(8):  # sods laid like bricks, leaning in
        z, k = 0.1 + 0.2 * j, 1 - 0.022 * j
        for a, b, ax in (((-w, -d), (w, -d), 0), ((w, -d), (w, d), 1), ((w, d), (-w, d), 0), ((-w, d), (-w, -d), 1)):
            a, b = V((*a, 0)) * k, V((*b, 0)) * k
            n = round((b - a).length / 0.48)
            yaw = math.atan2(b.y - a.y, b.x - a.x)
            for i in range(n):
                p = a.lerp(b, (i + (0.5 if j % 2 else 0.25)) / n)
                if ax == 0 and p.y < 0 and -0.2 < p.x < 0.95 and z < 1.5:
                    continue
                bm = _bm_box((0.27, 0.2, 0.108), 0, 1, 0.028, rng)
                bmesh.ops.transform(bm, matrix=Matrix.Translation(p + UP * z) @ Matrix.Rotation(yaw + rng.uniform(-0.06, 0.06), 4, "Z"), verts=bm.verts)
                k_ = rng.uniform(0.7, 1.1)
                skin(m, bm, lambda c, nn: "pit_earth", lambda q, nn, mt: mulc(mixc(C("#5c4c3e"), GREEN("#4c5e34"), 0.75 * smooth01(nn.z * 1.5 - 0.3 + NO(q, 1.5, sd)) + 0.35 * smooth01(NO(q, 1.0, sd + 5) * 3)), k_ * (0.6 + 0.4 * min(1, q.z / 0.6))), 1.2)
    for x in (-0.3, 1.05):
        pole(m, rng, (x, -d - 0.12, -0.1), (x + 0.03, -d - 0.05, 1.62), 0.075)
    pole(m, rng, (-0.65, -d - 0.1, 1.47), (1.45, -d - 0.1, 1.45), 0.09)
    quad(m, [(-0.3, -d + 0.22, 0), (1.05, -d + 0.22, 0), (1.05, -d + 0.22, 1.65), (-0.3, -d + 0.22, 1.65)], -Y, "#070605")
    for x in (-1.75, -0.6, 0.6, 1.75):  # boughs
        for s in (-1, 1):
            pole(m, rng, (x, s * (d + 0.5), 1.33), (x + rng.uniform(-0.1, 0.1), 0, 2.5), 0.06, sag=0.04)
    pole(m, rng, (-2.25, 0, 2.62), (2.35, 0, 2.68), 0.08)
    sc = lambda p: turf(p, UP, sd, 0.95)  # noqa: E731
    for s in (-1, 1):
        t_ = roof(m, rng, (-2.2, s * (d + 0.42), 1.52), (2.2, s * (d + 0.42), 1.5), (2.15, -s * 0.03, 2.7), (-2.15, -s * 0.03, 2.7), 0.24, 0.2, 14, 6, "pit_turf", sc, 0.2, bump=0.5)
        for _ in range(17):
            j, i = rng.randrange(6), rng.randrange(14)
            tuft(m, rng, t_[j][i], rng.uniform(0.25, 0.5), 2, rng.choice(["grass_tall", "grass_short"]))
    for sx in (-1, 1):  # gables of turf
        pts = [(sx * w * 0.9, -d * 0.95, 1.5), (sx * w * 0.9, d * 0.95, 1.5), (sx * w * 0.9, 0, 2.62)]
        quad(m, pts, X * sx, "#50463a", "pit_earth")
    lathe(m, (-0.9, 0.12, 2.55), [(0.2, 0), (0.24, 0.35), (0.15, 0.42), (0.13, 0.1)], lambda co, nn: mulc(C("#9c8c78"), 0.35 if nn.z > 0.5 else 0.8), "wicker", n=10, bump=0.06)
    g = [[V((-0.28 + 0.13 * i * (0.45 + 0.1 * j / 6) + 0.05 * math.sin(i * 2.1), -d - 0.2 + 0.05 * math.sin(i * 2.3 + j * 0.4), 1.58 - 0.24 * j + 0.05 * math.sin(i))) for i in range(9)] for j in range(7)]  # a sack drawn aside
    c = C("#847864")
    sheet(m, g, "homespun", lambda p, t: mulc(c, 0.7 + 0.5 * NO(p, 4) + 0.2 * t), 0.8, outward=lambda q: -Y, back=mulc(c, 0.4))
    hewn(m, rng, (0.35, -d - 0.45, 0.02), (0.55, 0.28, 0.07), rot(z=0.1), bevel=0.05)
    lamp(m, rng, (1.32, -d - 0.3, 1.22), 1.15)
    pole(m, rng, (1.32, -d, 1.52), (1.32, -d - 0.4, 1.56), 0.03, sides=5)
    for k in range(3):  # peats for the fire, and a bench with the noon meal
        for i in range(5):
            peat(m, rng, (-1.75 + 0.17 * i, -d - 0.42, 0.06 + 0.12 * k), rot(z=1.57 + rng.uniform(-0.1, 0.1)), 0.9)
    slat(m, rng, (-0.95, -d - 0.45, 0.42), (-0.4, -d - 0.5, 0.42), 0.3, 0.05)
    for x in (-0.88, -0.48):
        slat(m, rng, (x, -d - 0.47, 0), (x, -d - 0.47, 0.4), 0.24, 0.05, X, OLDWOOD)
    lathe(m, (-0.55, -d - 0.5, 0.445), [(0, 0), (0.045, 0), (0.05, 0.1), (0.042, 0.1), (0.035, 0.03), (0, 0.03)], lambda co, nn: C("#8c8474"), "detail", n=8)
    ball(m, V((-0.78, -d - 0.45, 0.49)), 0.085, C("#74604a"), "detail", 0.6, 1)
    boot(m, rng, (1.35, -d - 0.62, 0), 0.4)
    boot(m, rng, (1.52, -d - 0.55, 0), 0.2)
    spade(m, rng, (1.85, -d - 0.05, 1.25), (1.9, -d - 0.5, 0.0), wing=True)
    P.grass_foot(m, rng, [(-2.1, -1.3, 0), (2.1, -1.2, 0), (2.1, 1.2, 0), (-2.1, 1.3, 0), (0, 1.8, 0)], 14, 0.3)
    return m


def gen_peat_tools(rng, v):
    """The low slatted barrow of the peat cutters, half loaded; two slanes, a coat, a pail, a bite of bread on a cloth."""
    m = M()
    s = M()
    for q in (-1, 1):
        slat(s, rng, (-1.0, q * 0.42, 0.42), (0.95, q * 0.3, 0.33), 0.07, 0.07, UP, OLDWOOD)
        slat(s, rng, (-1.65, q * 0.36, 0.5), (-0.95, q * 0.42, 0.42), 0.055, 0.055, UP, WOODS)
        slat(s, rng, (-0.55, q * 0.38, 0.0), (-0.6, q * 0.38, 0.4), 0.07, 0.07, X, OLDWOOD)
    for k in range(8):
        slat(s, rng, (-0.95 + 0.21 * k, -0.45, 0.46 - 0.01 * k), (-0.95 + 0.21 * k, 0.45, 0.46 - 0.01 * k), 0.13, 0.03, UP, WOODS)
    for k in range(5):
        slat(s, rng, (0.78, -0.36 + 0.18 * k, 0.38), (0.88, -0.36 + 0.18 * k, 0.98), 0.09, 0.03, X, WOODS)
    slat(s, rng, (0.88, -0.45, 0.93), (0.88, 0.45, 0.93), 0.08, 0.04, X, OLDWOOD)
    tube(s, [V((1.05, 0, 0.24)) + V((math.cos(a), 0, math.sin(a))) * 0.2 for a in [k * math.tau / 12 for k in range(13)]], [0.045] * 13, "planks", sides=5, colfn=plain(OLDWOOD))
    for k in range(3):
        o = V((math.cos(k * 1.05), 0, math.sin(k * 1.05))) * 0.19
        slat(s, rng, V((1.05, 0, 0.24)) - o, V((1.05, 0, 0.24)) + o, 0.05, 0.04, Y, WOODS)
    rod(s, [(1.05, -0.3, 0.24), (1.05, 0.3, 0.24)], 0.02)
    for i in range(3):
        for k in range(7 - 2 * i):
            for q in (-1, 1):
                if k + i < 6 or q > 0:
                    peat(s, rng, (0.68 - 0.17 * k - 0.05 * i, q * 0.2, 0.53 + 0.125 * i), rot(z=1.57 + rng.uniform(-0.06, 0.06)), 0.3)
    into(m, s, (0, 0, 0), rot(z=0.25))
    spade(m, rng, (-0.55, 1.0, 1.2), (-0.5, 0.95, -0.12), wing=True)
    spade(m, rng, (1.7, -0.35, 0.05), (0.7, -0.95, 0.05), wing=True)
    pole(m, rng, (1.45, 0.75, -0.2), (1.5, 0.75, 1.55), 0.045, sides=6)
    slat(m, rng, (1.25, 0.75, 1.42), (1.75, 0.75, 1.42), 0.05, 0.04)
    coat(m, rng, (1.5, 0.7, 1.5), 0.85, 0.5, "#6c6250")
    cap(m, rng, (1.5, 0.74, 1.53))
    bucket(m, rng, (-0.35, -1.0, 0), fill="#241e18")
    g = [[V((0.05 + 0.4 * i / 4, -1.35 + 0.35 * j / 4, 0.02 + 0.015 * math.sin(i * 2 + j))) for i in range(5)] for j in range(5)]
    sheet(m, g, "homespun", lambda p, t: C("#a09a88"), 0.5, outward=lambda c: UP)
    ball(m, V((0.22, -1.18, 0.06)), 0.09, C("#74604a"), "detail", 0.6, 1)
    for k in range(5):
        peat(m, rng, (rng.uniform(0.9, 1.6), rng.uniform(-0.3, 0.3), 0.06), rot(z=rng.uniform(0, 3)), 0.3)
    P.grass_foot(m, rng, [(1.5, 0.75, 0), (-0.5, 1.0, 0), (-1.2, 0, 0)], 7, 0.2)
    return m


# ================================================================ clay

def gen_clay_pit(rng, v):
    """The clay hole behind its ring of spoil: grey steps cut into the bank, milky water, planks, a pair of boots the clay did not give back."""
    m = M()
    sd = rng.uniform(0, 90)
    na, rows = 60, []
    H = lambda a: 1.35 * (0.35 + 0.65 * smooth01((1 + math.sin(a - 0.25)) * 0.62)) * (1 - 0.93 * math.exp(-((math.atan2(math.sin(a + 1.75), math.cos(a + 1.75))) / 0.36) ** 2)) * (1 + 0.3 * noise.noise(V((math.cos(a) * 1.5, math.sin(a) * 1.5, sd))))  # noqa: E731
    for i in range(na + 1):
        a = i * math.tau / na
        a_ = -a  # clockwise: the front (first points) is the inside
        h = H(a_)
        cut = 0.11 * ((i // 2) % 3 == 0) + 0.05 * ((i // 2) % 2)
        r0 = 2.05 * (1 + 0.1 * noise.noise(V((math.cos(a_), math.sin(a_), sd + 7))))
        pr = [(r0 - 0.35, -0.02), (r0 + 0.05 + cut, 0.04), (r0 + 0.12 + cut, h * 0.48), (r0 + 0.45 + cut, h * 0.54), (r0 + 0.55 + cut * 0.6, h * 0.96), (r0 + 0.85, h * 1.06), (r0 + 1.35, h * 0.9), (r0 + 1.95, h * 0.42), (r0 + 2.5, -0.1)]
        rows.append([V((math.cos(a_) * r * 1.22, math.sin(a_) * r * 0.98, z + (0.06 * NO((math.cos(a_) * r, math.sin(a_) * r, z), 1.6, sd) if z > 0.1 else 0))) for r, z in pr])
    bm = sweep(rows)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    rad = lambda p: math.hypot(p.x / 1.22, p.y / 0.98)  # noqa: E731

    def mat(c, n):
        return "pit_turf" if rad(c) > 3.05 + 0.5 * NO(c, 1.2, sd) and H(math.atan2(c.y / 0.98, c.x / 1.22)) > 0.3 else "pit_earth"

    def col(p, n, mt):
        if mt == "pit_turf":
            return turf(p, n, sd)
        c = mixc(C("#7c807c"), C("#8c7e68"), smooth01(p.z * 0.9 - 0.1 + 0.6 * NO(p, 1.0, sd)))
        c = mixc(c, C("#6c5c48"), 0.5 * smooth01((rad(p) - 2.75) * 2))
        return mulc(c, (0.62 + 0.38 * min(1, p.z / 0.5)) * (0.85 + 0.35 * NO((p.x * 4, p.y * 4, p.z), 1, sd)))
    tree = skin(m, bm, mat, col, 1.9, 28)
    water(m, rng, (0, 0, 0.06), 2.42, 1.98, "#565c54", "#7c8070", 28, 0.05)
    slat(m, rng, (-0.35, -3.5, 0.16), (0.25, -0.55, 0.2), 0.3, 0.05)  # out over the water
    slat(m, rng, (0.0, -3.4, 0.17), (0.62, -0.75, 0.21), 0.28, 0.05)
    for x, y in ((-0.05, -1.6), (0.35, -1.5), (0.1, -0.75), (0.6, -0.95)):
        pole(m, rng, (x, y, -0.1), (x, y, 0.3), 0.05, sides=6)
    bm = bmesh.new()  # the heap they were digging out
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
    for q in bm.verts:
        k = 1 + 0.4 * NO(q.co, 1.7, sd)
        q.co = V((1.1 + q.co.x * 0.8 * k, 0.25 + q.co.y * 0.65 * k, max(-0.06, q.co.z * 0.55 * k)))
    skin(m, bm, lambda c, n: "pit_earth", lambda p, n, mt: mulc(C("#848a88"), 0.7 + 0.35 * n.z), 1.9)
    spade(m, rng, (0.95, -0.05, 1.42), (1.05, 0.2, 0.3), w=0.11)
    boot(m, rng, (0.52, -0.02, 0.02), 0.5, tint="#5c5a50")
    boot(m, rng, (0.32, 0.22, -0.02), 0.2, tint="#5c5a50")
    for k in range(9):  # lumps thrown on the planks and the rim
        x, y, z = [(0.1, -1.1, 0.24), (0.35, -1.9, 0.22), (0.3, -1.65, 0.22)][k] if k < 3 else (rng.uniform(-2, 2), rng.uniform(1.4, 2.0), None)
        z = drop(tree, x, y) if z is None else z
        lump(m, rng, (x, y, z), UP, rng.uniform(0.09, 0.16), "pit_earth", lambda co, n: mulc(C("#8c908a"), 0.8 + 0.25 * n.z), sub=1)
    ladder(m, rng, (-2.1, 0.95, 0.0), (-2.95, 1.5, 1.75), (0.55, 0.83, 0), 0.42, 6)
    bucket(m, rng, (-0.32, -2.7, 0.17), fill="#848a84")
    # the hoist: a pole on a fork, a stone on its tail
    pole(m, rng, (2.95, -1.0, 0), (2.9, -1.0, 2.0), 0.09)
    pole(m, rng, (4.15, -1.75, 1.15), (0.9, 0.15, 3.1), 0.075, segs=3)
    lash(m, (2.9, -1.0, 1.93), UP, 0.1, 3, 0.02)
    hewn(m, rng, (4.1, -1.72, 0.92), (0.16, 0.14, 0.18), rot(z=0.5), bevel=0.06)
    line(m, [(4.1, -1.72, 1.24), (4.1, -1.72, 0.75)], 0.02)
    line(m, [(0.9, 0.15, 3.08), (0.92, 0.12, 2.0), (0.95, 0.1, 1.62)], 0.015)
    bucket(m, rng, (0.95, 0.1, 1.2), fill="#848a84")
    rim_grass(m, rng, tree, [(math.cos(a) * r * 1.22, math.sin(a) * r * 0.98) for a, r in [(rng.uniform(-0.6, 3.9), 2.9 + rng.random() * 1.2) for _ in range(30)]], (0.3, 0.6))
    for k in range(6):
        a = 2.8 + 0.12 * k
        tuft(m, rng, (math.cos(a) * 2.25, math.sin(a) * 1.8, 0.05), 0.9, 2, tone="reed", lean=0.1)
    P.grass_foot(m, rng, [(math.cos(a) * 5.4, math.sin(a) * 4.3, 0) for a in [0.5 * k for k in range(13)]], 14, 0.3)
    return m


def brick(m, rng, c, r=ID, tint=BRICK, s=1.0, k=None):
    """25 x 12 x 7 cm, made by hand, no two of one colour."""
    cc = mulc(C(tint), k or rng.uniform(0.62, 1.12))
    bm = _bm_box((0.135 * s, 0.065 * s, 0.04 * s), 0, 1, 0.004, rng)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(V(c)) @ r.to_4x4(), verts=bm.verts)
    bm.normal_update()
    m.add_bm(bm, "pit_earth", box_uv(1.3), lambda co, n: mulc(cc, 0.95 + 0.3 * max(0, n.z)), sharp=0.1)
    bm.free()


def gen_clay_kiln(rng, v):
    """A bottle kiln of its own bricks, held together by iron bands and long out of plumb. The wicket is half bricked up; the fire was never drawn, it only sank."""
    m = M()
    sd = rng.uniform(0, 50)
    prof = [(1.62, -0.1), (1.6, 0.3), (1.58, 0.9), (1.55, 1.5), (1.46, 2.0), (1.2, 2.55), (0.88, 3.05), (0.66, 3.5), (0.56, 4.0), (0.52, 4.5), (0.6, 4.6), (0.6, 4.75)]
    lean_ = lambda z: V((0.085 * max(0, z - 1), 0.02 * z, 0))  # noqa: E731
    n = 40
    door = lambda a, z: abs(math.atan2(math.sin(a + 1.57 + 0.62), math.cos(a + 1.57 + 0.62))) < 0.27 and z < 1.75  # wicket, to the left  # noqa: E731
    mouth = lambda a, z: abs(math.atan2(math.sin(a + 1.57 - 0.45), math.cos(a + 1.57 - 0.45))) < 0.24 and z < 0.75  # fire hole, to the right  # noqa: E731
    zs = [-0.1 + 0.17 * k for k in range(29)]

    def rad(z):
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            if z <= z1:
                return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
        return prof[-1][0]
    bm = bmesh.new()
    grid = []
    for j, z in enumerate(zs):
        row = []
        for i in range(n):
            a = (i + 0.5 * (j % 2)) * math.tau / n
            r = rad(z) * (1 + 0.012 * math.sin(i * 2.4 + j * 1.3) + 0.03 * noise.noise(V((math.cos(a) * 1.5, math.sin(a) * 1.5, z * 0.7 + sd))))
            if j > 25 and math.sin(a * 2 + 1) > 0.5 - 0.35 * (j - 26):  # the rim has lost bricks
                r *= 0.93
            row.append(bm.verts.new(flat(a) * r + UP * (z + (0.02 * math.sin(i * 1.7)) - (0.28 * (j == 28) * smooth01(math.sin(a + 0.6))) ) + lean_(z)))
        grid.append(row)
    hole = lambda i, j: door((i + 0.5) * math.tau / n, zs[j] + 0.08) or mouth((i + 0.5) * math.tau / n, zs[j] + 0.08)  # noqa: E731
    for j in range(len(zs) - 1):
        for i in range(n):
            if not hole(i, j):
                bm.faces.new((grid[j][i], grid[j][(i + 1) % n], grid[j + 1][(i + 1) % n], grid[j + 1][i]))
    top = grid[-1]
    inn = [bm.verts.new(q.co * 1.0 + (lean_(4.7) - V((q.co.x, q.co.y, 0))) * 0.28 - UP * 0.02) for q in top]
    dn = [bm.verts.new(q.co - UP * 0.7) for q in inn]
    for i in range(n):
        bm.faces.new((top[i], top[(i + 1) % n], inn[(i + 1) % n], inn[i]))
        bm.faces.new((inn[i], inn[(i + 1) % n], dn[(i + 1) % n], dn[i]))
    bm.faces.new(dn)

    def col(p, nn, mt):
        q = p - lean_(p.z)
        course = 0.9 + 0.2 * noise.noise(V((math.floor(math.atan2(q.y, q.x) * n / math.tau * 0.5 + 0.5) * 1.7, math.floor(p.z / 0.17) * 1.3, sd)))
        c = mulc(mixc(C("#9c7468"), C("#a09488"), 0.35 + 0.5 * NO(p, 0.7, sd)), course)
        c = mixc(c, C("#1c1816"), 0.85 * smooth01((p.z - 3.7) / 1.2))
        c = mixc(c, C("#1a1512"), 0.8 * smooth01(1.2 - (p - V((0.7, -1.4, 0.9))).length * 1.1))
        inside = q.xy.length < rad(p.z) * 0.85
        c = mixc(c, GREEN("#48583a"), 0.7 * smooth01(1.0 - p.z * 1.6 + 1.2 * NO(p, 1.3, sd)))
        return C("#0c0a09") if inside else c
    k0 = len(m.faces)
    skin(m, bm, lambda c, nn: "pit_brick", col, 2.0, 40)
    for i in range(k0, len(m.faces)):  # courses run round
        idx = m.faces[i][0]
        an = [math.atan2(m.verts[q].y - lean_(m.verts[q].z).y, m.verts[q].x - lean_(m.verts[q].z).x) for q in idx]
        an = [a + math.tau if max(an) - a > math.pi else a for a in an]
        m.faces[i] = (idx, [(a / math.tau * 5, m.verts[q].z / 2.0) for a, q in zip(an, idx)], *m.faces[i][2:])
    lathe(m, (0, 0, 0), [(1.3, 0), (1.28, 1.6), (1.0, 2.3)], lambda co, nn: C("#0a0807"), "detail", n=20)
    # joints: thin rows of single bricks standing proud make the round wall read as masonry
    for k in range(26):
        a, z = rng.uniform(0, math.tau), rng.uniform(0.1, 3.4)
        if door(a, z - 0.1) or mouth(a, z - 0.1):
            continue
        sl = -(rad(z + 0.1) - rad(z - 0.1)) / 0.2
        brick(m, rng, flat(a) * (rad(z) - 0.035) + UP * z + lean_(z), rot(z=a) @ rot(y=-math.atan(sl)) @ rot(z=1.57), rng.choice([BRICK, BRICK, "#6c5650", "#94806c"]))
    for ang, half, zt in ((-1.57 - 0.62, 0.27, 1.75), (-1.57 + 0.45, 0.24, 0.75)):  # arches over the two holes
        for k in range(9):
            t = k / 8 * math.pi
            a = ang + math.cos(t) * (half + 0.03)
            brick(m, rng, flat(a) * 1.55 + UP * (zt - 0.1 + math.sin(t) * 0.22), rot(z=a) @ rot(x=-(t - 1.57)), "#7c5c50")
    for z in range(1, 6):  # wicket, bricked up to the waist
        for k in range(3):
            a = -1.57 - 0.62 + (k - 1 + 0.25 * (z % 2)) * 0.17
            brick(m, rng, flat(a) * 1.5 + UP * (0.09 * 2 * z - 0.12 + 0.06), rot(z=a + 1.57), "#a09080", 1.15)
            brick(m, rng, flat(a) * 1.5 + UP * (0.09 * 2 * z - 0.03 + 0.06), rot(z=a + 1.57 + 0.05), "#948470", 1.15)
    for j in range(5):  # ware inside, stacked open
        for k in range(4):
            a = -1.57 - 0.62 + (k - 1.5) * 0.14
            brick(m, rng, flat(a) * 1.32 + UP * (1.08 + 0.12 * j), rot(z=a + (0.5 if j % 2 else -0.5)), "#8c7a68", k=0.45)
    for k in range(9):  # the embers
        a = -1.57 + 0.45 + rng.uniform(-0.17, 0.17)
        lump(m, rng, flat(a) * rng.uniform(1.32, 1.6) + UP * 0.05, UP, rng.uniform(0.05, 0.09), "glow_ember" if k % 3 == 0 else "detail", lambda co, nn, k=k: C("#ff7a2c") if k % 3 == 0 else C("#1c1816"), sub=1)
    for z in (0.95, 1.95):  # bands
        q = rad(z) + 0.035
        lathe(m, V((0, 0, z)) + lean_(z), [(q, -0.045), (q + 0.02, -0.045), (q + 0.02, 0.045), (q, 0.045)], ironc, "metal_rust", n=30) if z > 1.8 else tube(m, [flat(a) * q + UP * z for a in [-1.57 - 0.62 + 0.3 + k * (math.tau - 0.6) / 28 for k in range(29)]], [0.03] * 29, "metal_rust", sides=4, colfn=iron)
    # a crack from the wicket up, stitched with two cramps
    pts = [(-2.05, 1.95), (-1.95, 2.2), (-2.02, 2.45), (-1.9, 2.75), (-1.95, 3.05)]
    for (a0, z0), (a1, z1) in zip(pts, pts[1:]):
        p, q = flat(a0) * (rad(z0) + 0.015) + UP * z0 + lean_(z0), flat(a1) * (rad(z1) + 0.015) + UP * z1 + lean_(z1)
        tube(m, [p, q], [0.028, 0.022], "detail", sides=4, colfn=plain("#0c0a09"))
    for z in (2.32, 2.62):
        rod(m, [flat(-1.97 + t) * (rad(z) + 0.04) + UP * z + lean_(z) for t in (-0.2, 0, 0.2)], 0.018, 4)
    # firewood under a slab, rake, a barrow's worth of bricks waiting
    for j in range(3):
        for k in range(6 - j):
            a = V((1.75 + 0.15 * k + 0.07 * j, -1.35 + rng.uniform(-0.05, 0.05), 0.08 + 0.13 * j))
            pole(m, rng, a, a + V((0.06, 0.95, 0)), 0.07, "#80766a", 6, 0.2, 0.01, 1)
    rod(m, [(0.55, -1.75, 1.7), (0.72, -2.35, 0.06)], 0.014)
    rod(m, [(0.52, -2.35, 0.05), (0.92, -2.35, 0.05)], 0.018)
    for j in range(5):
        for k in range(4):
            for i in range(2):
                if j < 4 or k < 2:
                    brick(m, rng, (-1.95 + 0.14 * k + rng.uniform(-0.01, 0.01), -1.75 + 0.28 * i, 0.04 + 0.082 * j), rot(z=1.57 + rng.uniform(-0.04, 0.04)), RAW)
    for k in range(9):
        brick(m, rng, (rng.uniform(-1.4, -0.4), rng.uniform(-2.5, -1.9), 0.035), rot(z=rng.uniform(0, 3)))
    for k in range(5):  # grass in the crown, fern in the crack
        a = rng.uniform(0, 6)
        z = 2.35
        tuft(m, rng, flat(a) * rad(z) + UP * z + lean_(z), 0.35, 2)
    P.grass_foot(m, rng, [flat(a) * 1.75 for a in (0.3, 0.9, 1.6, 2.3, 3.0, 3.5, 5.6)], 13, 0.2)
    return m


def gen_clay_bricks(rng, v):
    """1 the hack: raw bricks drying in open rows under a long lid of straw; 2 a fired stack, sold, never fetched; 3 the waster heap, bricks run together in the fire, one with a child's hand in it."""
    m = M()
    if v == 0:
        slat(m, rng, (-1.75, 0, 0.05), (1.75, 0, 0.05), 0.5, 0.09)
        for j in range(6):
            for k in range(20 if j < 5 else 13):
                if j == 4 and k in (14, 15):
                    continue
                brick(m, rng, (-1.62 + 0.17 * k + rng.uniform(-0.01, 0.01), 0, 0.17 + 0.135 * j), rot(z=1.57 + (0.35 if j % 2 else -0.35)) @ rot(x=1.57), RAW, 1.3)
        for x in (-1.85, 0, 1.85):
            for y in (-0.42, 0.42):
                pole(m, rng, (x, y, -0.15), (x, y * 0.9, 1.12), 0.045, sides=5)
            pole(m, rng, (x, 0, 0.9), (x, 0, 1.46), 0.045, sides=5)
        for s in (-1, 1):
            roof(m, rng, (-2.1, s * 0.75, 1.02), (2.1 if s > 0 else 0.6, s * 0.75, 1.0), (2.1 if s > 0 else 0.75, 0, 1.45), (-2.1, 0, 1.45), 0.11, 0.08, 10, 3)
        for k in range(5):  # one lid slid off
            slat(m, rng, (0.95 + 0.24 * k, -1.35, 0.05), (1.0 + 0.24 * k + rng.uniform(-0.04, 0.04), -0.5, 0.82), 0.2, 0.03)
        for k in range(7):
            brick(m, rng, (rng.uniform(0.2, 0.9), rng.uniform(-1.0, -0.5), 0.05), rot(z=rng.uniform(0, 3)), RAW, 1.3)
        P.grass_foot(m, rng, [(-1.9, -0.4, 0), (0, 0.5, 0), (1.9, 0.4, 0), (-0.8, -0.5, 0)], 10, 0.25)
    elif v == 1:
        for x in (-0.55, 0.0, 0.55):
            slat(m, rng, (x, -0.5, 0.05), (x, 0.5, 0.05), 0.1, 0.1, UP, OLDWOOD)
        for j in range(9):
            for i in range(8 if j < 8 else 4):
                for k in range(3):
                    if j % 2:
                        x, y, r = -0.56 + 0.16 * i, -0.3 + 0.3 * k, 1.57
                    else:
                        x, y, r = -0.42 + 0.3 * (i % 4) + 0.0, -0.4 + 0.14 * (k * 2 + i // 4), 0.0
                    if (j > 6 and x > 0.25) or (j == 6 and x > 0.42) or abs(y) > 0.42:
                        continue
                    edge = j >= 6 or abs(x) > 0.35 or abs(y) > 0.25  # nobody sees the core
                    if edge:
                        brick(m, rng, (x + rng.uniform(-0.01, 0.01), y, 0.145 + 0.083 * j), rot(z=r + rng.uniform(-0.05, 0.05)))
        for k in range(12):
            brick(m, rng, (rng.uniform(0.75, 1.35), rng.uniform(-0.6, 0.5), 0.04 + 0.07 * (k > 8)), rot(rng.uniform(-0.2, 0.2) * (k > 8), 0, rng.uniform(0, 3)))
        g = [[V((-0.68 + 0.95 * i / 7, -0.62 + 1.2 * j / 6, 0.95 + 0.02 * math.sin(i * 2 + j) - (0.45 * smooth01((abs(j - 3) - 2) * 1.0) if abs(j - 3) > 2 else 0))) for i in range(8)] for j in range(7)]
        c = C("#847a64")
        sheet(m, g, "homespun", lambda p, t: mulc(c, 0.8 + 0.4 * NO(p, 3)), 0.8, outward=lambda q: UP + V((0, q.y, 0)), back=mulc(c, 0.4))
        hewn(m, rng, (-0.4, 0.05, 1.02), (0.13, 0.1, 0.07), rot(z=0.4), bevel=0.04)
        slat(m, rng, (-0.35, -0.72, 0.2), (-0.35, -0.6, 0.62), 0.3, 0.025, Y, WOODS)  # the tally board: twelve strokes
        for k in range(12):
            x = -0.46 + 0.04 * (k % 6)
            slat(m, rng, (x, -0.71 + 0.05 * (k // 6), 0.28 + 0.16 * (k // 6)), (x, -0.685 + 0.05 * (k // 6), 0.38 + 0.16 * (k // 6)), 0.008, 0.006, Y, "#dcd8cc", "detail")
        P.grass_foot(m, rng, [(-0.7, -0.5, 0), (0.7, 0.5, 0), (-0.6, 0.6, 0), (1.3, -0.3, 0)], 8, 0.2)
    else:
        sd = rng.uniform(0, 50)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
        for q in bm.verts:
            k = 1 + 0.3 * NO(q.co, 1.7, sd)
            q.co = V((q.co.x * 1.2 * k, q.co.y * 0.95 * k, max(-0.08, q.co.z * 0.62 * k)))
        tree = skin(m, bm, lambda c, nn: "pit_earth", lambda p, nn, mt: mulc(mixc(C("#5c4a42"), GREEN(TURF), 0.5 * smooth01(NO(p, 1.4, sd) * 3)), 0.85), 1.1)
        for k in range(95):
            a, r = rng.uniform(0, 6.28), rng.random() ** 0.6
            x, y = math.cos(a) * r * 1.35, math.sin(a) * r * 1.05
            q = cast(tree, (x, y, 9))
            z, nn = (q[0].z, q[1]) if q else (0, UP)
            brick(m, rng, (x, y, max(0.03, z + 0.02)), rot(rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), rng.uniform(0, 3)), rng.choice([BRICK, "#5c4a46", "#94806c", "#3c3634"]), rng.uniform(0.7, 1.0))
        for at, n, yaw in (((-0.55, -0.35, 0.55), 9, 0.4), ((0.6, 0.15, 0.55), 7, 1.3)):  # run together like loaves
            for k in range(n):
                brick(m, rng, V(at) + rot(z=yaw) @ V((0.02 * math.sin(k * 2), (k - n / 2) * 0.095, 0.05 * math.sin(k * 0.9))), rot(z=yaw) @ rot(0.2 * math.sin(k), 0.1 * math.cos(k * 2), 0) @ rot(x=1.57), "#4c403e", 1.15)
        c, r = V((0.15, -1.15, 0.07)), rot(0.25, 0, 0.15)
        hewn(m, rng, c, (0.2, 0.14, 0.05), r, lambda co, nn: C("#a08c78", 0.9), 0.015, 0.004, "pit_earth", 1.3)
        o, dk = c + r @ V((0, -0.02, 0.0525)), C("#3c302a")
        ball(m, o, 0.036, dk, "detail", 0.12, 1)
        for k in range(5):
            a = 1.57 + (k - 1.5) * 0.42 if k else 1.57 - 1.35
            ln = 0.075 if k else 0.055
            p = o + r @ V((math.cos(a), math.sin(a), 0)) * 0.028
            tube(m, [p, p + r @ V((math.cos(a), math.sin(a), 0)) * ln], [0.011, 0.009], "detail", sides=5, colfn=plain(dk))
        P.grass_foot(m, rng, [flat(k * 0.7) * 1.3 for k in range(9)], 11, 0.2)
        for k in range(4):
            x, y = rng.uniform(-0.8, 0.8), rng.uniform(-0.5, 0.6)
            tuft(m, rng, (x, y, drop(tree, x, y)), 0.45, 2)
    return m


def gen_clay_shed(rng, v):
    """The moulding shed: slates on crooked posts, the bench with its mould and the last brick in it; beside it the pug mill a horse walked round."""
    m = M()
    sd = rng.uniform(0, 50)
    for x in (-2.0, 0, 2.0):
        pole(m, rng, (x, -1.2, -0.25), (x + 0.12, -1.15, 2.4), 0.1)
        pole(m, rng, (x, 1.2, -0.25), (x + 0.08, 1.2, 1.75), 0.1)
        pole(m, rng, (x + 0.12, -1.65, 2.6), (x + 0.05, 1.6, 1.68), 0.07)
    for y, z in ((-1.15, 2.42), (1.2, 1.76)):
        pole(m, rng, (-2.4, y, z), (2.45, y, z + 0.03), 0.085, segs=3, sag=0.08)
    for x, q in ((-2.0, 1), (2.0, -1)):
        pole(m, rng, (x + 0.05, -1.18, 1.75), (x + 0.1 + q * 0.6, -1.15, 2.4), 0.05, sides=5)
    f = lambda x, t: V((x, -1.75 + 3.45 * t, 2.72 - 1.02 * t - 0.13 * math.sin(math.pi * (x + 2.5) / 5) - 0.05 * math.sin(t * 3)))  # noqa: E731
    slates(m, rng, f, -2.5, 2.55, 10, 13, lambda x, t: (x - 1.35) ** 2 + ((t - 0.35) * 2.6) ** 2 < 0.3)
    boards(m, f, -2.45, 2.5, 6, 4, "#2c2824", "planks", False)
    for k in range(7):
        t = 0.04 + 0.15 * k
        for i in range(4):
            a, b = -2.45 + 1.24 * i, -2.45 + 1.24 * (i + 1)
            slat(m, rng, f(a, t) - UP * 0.06, f(b, t) - UP * 0.06, 0.09, 0.035, UP, OLDWOOD)
    for k in range(16):
        x = -2.0 + 0.265 * k
        if k not in (4, 11):
            slat(m, rng, (x, 1.3, 0.0), (x + rng.uniform(-0.03, 0.05), 1.3, 1.72 - rng.uniform(0, 0.15)), 0.25, 0.035, Y)
    for y in (-0.62, -0.32, -0.02):
        slat(m, rng, (-1.6, y, 0.84), (1.0, y, 0.84), 0.29, 0.06)
    for x in (-1.45, 0.85):
        for y in (-0.6, -0.05):
            slat(m, rng, (x, y, 0), (x, y, 0.82), 0.1, 0.1, Y, OLDWOOD)
    clay = lambda p, n, mt=None: mulc(C("#8c908a"), 0.75 + 0.3 * n.z + 0.3 * NO(p, 3))  # noqa: E731
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
    for q in bm.verts:
        k = 1 + 0.35 * NO(q.co, 1.7, sd)
        q.co = V((-1.15 + q.co.x * 0.36 * k, -0.28 + q.co.y * 0.3 * k, 0.9 + q.co.z * 0.32 * k))
    skin(m, bm, lambda c, n: "pit_earth", clay)
    for s in (-1, 1):  # the mould
        slat(m, rng, (-0.35, -0.35 + s * 0.09, 0.915), (0.05, -0.35 + s * 0.09, 0.915), 0.09, 0.02, Y)
        slat(m, rng, (-0.15 + s * 0.15, -0.44, 0.915), (-0.15 + s * 0.15, -0.26, 0.915), 0.09, 0.02, X)
    brick(m, rng, (-0.15, -0.35, 0.91), ID, "#8c908a")
    slat(m, rng, (-0.45, -0.6, 0.89), (0.0, -0.66, 0.89), 0.07, 0.02)
    for k in range(10):
        brick(m, rng, (0.4 + 0.18 * (k % 3), -0.5 + 0.17 * (k // 3), 0.91), rot(z=1.57 + 0.05 * k), RAW)
    for j in range(5):
        for k in range(7):
            brick(m, rng, (-1.6 + 0.19 * k, 0.95, 0.06 + 0.13 * j), rot(z=1.57 + (0.3 if j % 2 else -0.3)) @ rot(x=1.57), RAW, 1.25)
    coat(m, rng, (0.1, -1.0, 1.95), 0.85, 0.4, "#847a68", 0.2)  # the apron
    lamp(m, rng, (-0.95, -1.05, 1.95), 1.1)
    line(m, [(-0.95, -1.05, 2.2), (-0.95, -1.1, 2.38)], 0.01)
    # pug mill
    o = V((3.55, -0.9, 0))
    lathe(m, o, [(0.0, 0), (0.62, 0.0), (0.6, 0.5), (0.52, 1.15), (0.46, 1.15), (0.5, 0.85), (0, 0.85)], lambda co, n: mulc(C(WOODS), (0.55 + 0.45 * min(1, co.z / 0.5)) * (0.65 + 0.35 * (math.sin(math.atan2(co.y - o.y, co.x - o.x) * 15) > -0.8))) if (co - o).xy.length > 0.51 or co.z > 1.1 else C("#74786f"), "planks", n=20)
    for z, r in ((0.2, 0.62), (0.62, 0.59), (1.0, 0.55)):
        lathe(m, o + UP * z, [(r, -0.03), (r + 0.015, -0.03), (r + 0.015, 0.03), (r, 0.03)], ironc, "metal_rust", n=16)
    pole(m, rng, o + UP * 0.6, o + UP * 1.75, 0.08)
    pole(m, rng, o + V((-0.5, 0.3, 1.72)), o + V((1.75, -1.15, 1.35)), 0.065, segs=3)
    line(m, [o + V((1.7, -1.12, 1.33)), o + V((1.72, -1.2, 0.9)), o + V((1.6, -1.4, 0.4)), o + V((1.35, -1.5, 0.03)), o + V((1.0, -1.45, 0.02))], 0.02)
    quad(m, [o + V((-0.25, -0.615, 0.02)), o + V((0.2, -0.615, 0.02)), o + V((0.2, -0.61, 0.32)), o + V((-0.25, -0.61, 0.32))], -Y, "#14120f")
    lump(m, rng, o + V((-0.05, -0.75, 0.05)), UP, 0.27, "pit_earth", clay, sub=2)
    bucket(m, rng, (2.45, -1.35, 0), fill="#848a84")
    P.grass_foot(m, rng, [(-2.1, -1.2, 0), (2.1, 1.2, 0), (-2.1, 1.3, 0), (0, 1.5, 0), (3.6, -0.2, 0), (3.0, -1.0, 0)], 13, 0.3)
    return m


def boards(m, f, x0, x1, n=8, k=4, tint="#1e1b18", mat="planks", both=True):
    """The dark lining of a roof f(x, t); it follows the sag."""
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        for j in range(k):
            q = [f(a, j / k), f(b, j / k), f(b, (j + 1) / k), f(a, (j + 1) / k)]
            if both:
                quad(m, [p - UP * 0.015 for p in q], UP, tint, mat)
            quad(m, [p - UP * 0.03 for p in q], -UP, tint, mat)


def slates(m, rng, f, x0, x1, rows, cols, gone=None, tint="#a8b0b4", thick=0.03, moss=0.5):
    """Roofing slates one by one; f(x, t) = the roof, t 0 at the eaves .. 1 at the top."""
    sd = rng.uniform(0, 50)
    for j in range(rows):
        for i in range(cols + j % 2):
            a = x0 + (x1 - x0) * (i - 0.5 * (j % 2)) / cols
            b = min(x1, a + (x1 - x0) / cols)
            a = max(x0, a)
            t0, t1 = j / rows, min(1.0, (j + 1.25) / rows)
            xm = (a + b) / 2
            if (gone and gone(xm, t0 + 0.5 / rows)) or rng.random() < 0.02:
                continue
            tw = rng.gauss(0, 0.012) + (rng.uniform(-0.12, 0.12) if rng.random() < 0.06 else 0)
            q = [f(a, t0), f(b, t0), f(b, t1), f(a, t1)]
            n = (q[1] - q[0]).cross(q[3] - q[0]).normalized()
            n = -n if n.z < 0 else n
            s = (q[1] - q[0]).normalized()
            g = (q[3] - q[0]).normalized()
            q = [q[0] + s * 0.008 + n * (thick + 0.02) - g * (0.03 + rng.uniform(0, 0.03) + tw), q[1] - s * 0.008 + n * (thick + 0.02) - g * (0.03 + rng.uniform(0, 0.03) - tw), q[2] - s * 0.008 + n * 0.012, q[3] + s * 0.008 + n * 0.012]
            c = mixc(mulc(C(tint), rng.uniform(0.62, 1.08)), GREEN("#56693c"), moss * smooth01(NO(q[0], 0.7, sd) * 2.4 + rng.uniform(-0.2, 0.3)))
            o = (rng.random(), rng.random())
            uv = [(o[0] + p[0] * 0.2, o[1] + p[1] * 0.2) for p in ((0, 0), (1, 0), (1, 1), (0, 1))]
            m.face([m.v(p) for p in q], uv, [c, c, mulc(c, 0.7), mulc(c, 0.7)], "greystone", [n] * 4)
            e = [q[0], q[0] - n * thick, q[1] - n * thick, q[1]]
            m.face([m.v(p) for p in e], uv, [mulc(c, 0.6)] * 4, "greystone", [-g] * 4)


# ================================================================ slate

def minus(a, b):
    """a with b cut out of it (both closed)."""
    obs = []
    for bm in (a, b):
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new("cut")
        bm.to_mesh(me)
        ob = bpy.data.objects.new("cut", me)
        bpy.context.scene.collection.objects.link(ob)
        obs.append(ob)
    md = obs[0].modifiers.new("cut", "BOOLEAN")
    md.operation, md.solver, md.object = "DIFFERENCE", "EXACT", obs[1]
    dg = bpy.context.evaluated_depsgraph_get()
    out = bmesh.new()
    out.from_mesh(obs[0].evaluated_get(dg).to_mesh())
    for ob in obs:
        me = ob.data
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
    bmesh.ops.triangulate(out, faces=out.faces)
    a.free()
    b.free()
    return out


def bore(rng, w, h, y0, y1, x=0.0, z=-0.7, wob=0.08, segs=4, square=False):
    """The body of a tunnel along y: half width w, height h."""
    sd = rng.uniform(0, 50)
    sec = [(-1, z / h), (-1.02, 0.45), (-0.95, 0.94), (0, 1.0), (0.95, 0.94), (1.02, 0.45), (1, z / h)] if square else [(-1, z / h), (-1.0, 0.45), (-0.93, 0.68), (-0.6, 0.92), (0, 1.0), (0.6, 0.92), (0.93, 0.68), (1.0, 0.45), (1, z / h)]
    bm, rows = bmesh.new(), []
    for j in range(segs + 1):
        row = []
        for a, b in sec:
            p = V((x + a * w, y0 + (y1 - y0) * j / segs, b * h))
            if b > 0:
                p += V((noise.noise(p * 1.1 + UP * sd), 0, noise.noise(p * 1.1 - UP * sd))) * wob
            row.append(bm.verts.new(p))
        rows.append(row)
    n = len(sec)
    for a, b in zip(rows, rows[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(rows[0][::-1])
    bm.faces.new(rows[-1])
    return bm


def hash_(*k):
    return zlib.crc32(repr(k).encode()) / 4294967296.0


def slate_hill(rng, hx, hy, h, front=None, beds=11, n=64, k=1.0, dip=0.1, back=0.42, top=None, corner=0.9):
    """A hill of slate in its beds: every bed breaks off by its own joints, the whole dips to one side; the back is a green slope.
    front(x, z) = how far south the worked face may stand there. Closed, foot at z -0.4."""
    sd = rng.randrange(9999)
    per = []  # a rounded rectangle, points evenly round it
    corner = min(corner, hx * 0.9, hy * 0.9)
    m_ = 400
    for i in range(m_):
        a = i * math.tau / m_
        c, s = math.cos(a), math.sin(a)
        t = 1 / max(abs(c) / hx, abs(s) / hy)
        per.append(V((max(-hx + corner, min(hx - corner, c * t)), max(-hy + corner, min(hy - corner, s * t)), 0)))
        per[-1] += (V((c * t, s * t, 0)) - per[-1]).normalized() * corner if (V((c * t, s * t, 0)) - per[-1]).length > 1e-4 else V()
    ln = [0.0]
    for i in range(m_):
        ln.append(ln[-1] + (per[(i + 1) % m_] - per[i]).length)
    pts, j = [], 0
    for i in range(n):
        q = ln[-1] * i / n
        while ln[j + 1] < q:
            j += 1
        pts.append((per[j].lerp(per[(j + 1) % m_], (q - ln[j]) / max(1e-6, ln[j + 1] - ln[j])), q))
    zs = [0.0]
    for b in range(beds):
        zs.append(zs[-1] + rng.uniform(0.6, 1.4))
    zs = [z / zs[-1] for z in zs]
    top = top or (lambda x: 1.0)
    rings, tone = [], []
    for b in range(beds):
        for e in (0, 1):
            row = []
            for p, s in pts:
                bw = 0.75 + 0.8 * hash_(sd, b)
                j_ = math.floor(s / bw + hash_(sd, b, 1))
                o = (hash_(sd, b, j_) - 0.5) * 0.42 * k + 0.55 * k * noise.noise(V((s * 0.35, b * 0.33, sd % 50)))
                f = zs[b] if not e else zs[b + 1]
                hh = h * top(p.x) * (1 + 0.1 * noise.noise(V((p.x * 0.7, p.y * 0.7, sd % 77))))
                z = -0.4 + (hh + 0.4) * f + (0.012 if e == 0 else -0.012)
                g = smooth01((p.y + hy * 0.2) / hy)  # towards the back it is a slope
                sh = 1 - back * g * f - 0.07 * f
                d = V((p.x / hx ** 2, p.y / hy ** 2, 0)).normalized()
                q = V((p.x * sh, p.y * sh, 0)) + d * o * (1 - 0.5 * g)
                if front:
                    y = front(q.x, z + dip * q.x)
                    if y is not None and q.y < y:
                        q.y = y + ((hash_(sd, b, 7) - 0.5) * 0.3 + (hash_(sd, b, j_, 3) - 0.5) * 0.42) * k + 0.05 * noise.noise(V((q.x * 2, z, 0)))
                row.append(V((q.x, q.y, z + dip * q.x * (f > 0.03) * min(1, f * 3))))
            rings.append(row)
    c = sum(rings[-1], V()) / n
    for s, up in ((0.82, 0.08), (0.5, 0.2), (0.2, 0.26)):
        rings.append([V((c.x + (p.x - c.x) * s, c.y + (p.y - c.y) * s, p.z * s + c.z * (1 - s) + up + 0.12 * noise.noise(p + V((s * 9, 0, 0))))) for p in rings[2 * beds - 1]])
    bm = bmesh.new()
    vs = [[bm.verts.new(p) for p in r] for r in rings]
    for a, b in zip(vs, vs[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(vs[-1])
    bm.faces.new(vs[0][::-1])
    bmesh.ops.triangulate(bm, faces=bm.faces)
    return bm


def slate_skin(m, rng, bm, h, dip=0.1, dark=None, green=0.75, fresh=None):
    """dark(p) 0..1 takes the light away, fresh(p) 0..1 = newly broken, bluer and cleaner."""
    sd = rng.uniform(0, 90)

    def mat(c, n):
        return "pit_turf" if n.z > 0.55 and c.z - dip * c.x > h * 0.86 and not (dark and dark(c) > 0.2) or (c.y > 0.6 and n.z > 0.35 and NO(c, 0.9, sd) > -0.2) else "greystone"

    def col(p, n, mt):
        if mt == "pit_turf":
            return turf(p, n, sd)
        zz = p.z - dip * p.x
        c = mulc(C(SLATE), 0.8 + 0.5 * noise.noise(V((sd, zz * 3.1, 0))) + 0.2 * NO(p, 0.9, sd))
        c = mixc(c, C("#7c6c5c"), 0.55 * smooth01(noise.noise(V((p.x * 1.6 + sd, p.y * 1.6, zz * 0.3))) * 3 - 0.7))  # iron weeping out of the joints
        if fresh:
            c = mixc(c, C("#a8b4c4"), 0.75 * fresh(p))
        gm = green * smooth01((n.z - 0.4) * 2.2 + NO(p, 1.3, sd) * 1.2 + 0.25 * smooth01(p.y))
        c = mixc(c, GREEN(P.MOSS_GREEN), gm * (1 - 0.8 * (fresh(p) if fresh else 0)))
        c = mulc(c, 0.6 + 0.4 * min(1, max(0, (p.z + 0.1) / 0.9)))
        return mulc(c, 1 - dark(p)) if dark else c
    return skin(m, bm, mat, col, 2.4, 26)


def shard(m, rng, at, s, n=UP, tint=SLATE, flatness=0.5, k=None):
    """A broken piece of slate lying where it fell: a thin five-cornered plate."""
    n = (V(n) + rand_unit(rng) * flatness).normalized()
    a = n.orthogonal().normalized()
    b = n.cross(a)
    c = mulc(C(tint), k or rng.uniform(0.6, 1.1))
    c = mixc(c, GREEN(P.MOSS_GREEN), 0.45 * (rng.random() < 0.22))
    t, k0, q = s * rng.uniform(0.07, 0.14), rng.uniform(0, 6), []
    cn = rng.choice([4, 5, 5])
    for i in range(cn):
        w = k0 + i * math.tau / cn + rng.uniform(-0.35, 0.35)
        q.append(a * math.cos(w) * s * rng.uniform(0.7, 1.1) + b * math.sin(w) * s * rng.uniform(0.45, 0.8))
    o = (rng.random(), rng.random())
    uv = [(o[0] + p.dot(a) * 0.5, o[1] + p.dot(b) * 0.5) for p in q]
    at = V(at)
    m.face([m.v(at + p + n * t) for p in q], uv, [c] * cn, "greystone", [n] * cn)
    for i in range(cn):
        p, r = q[i], q[(i + 1) % cn]
        d = (p + r).normalized()
        e = [at + p - n * t, at + r - n * t, at + r + n * t, at + p + n * t]
        if (e[1] - e[0]).cross(e[2] - e[0]).dot(d) < 0:
            e = e[::-1]
        m.face([m.v(x) for x in e], [(o[0], o[1]), (o[0] + 0.2, o[1]), (o[0] + 0.2, o[1] + 0.04), (o[0], o[1] + 0.04)], [mulc(c, 0.72)] * 4, "greystone", [d] * 4)


def shards(m, rng, n, cx, cy, sx, sy, s=(0.1, 0.24), z=0.02):
    for _ in range(n):
        shard(m, rng, (cx + rng.gauss(0, sx * 0.55), cy + rng.gauss(0, sy * 0.55), z + rng.uniform(0, 0.04)), rng.uniform(*s), UP, flatness=0.3)


def slab(m, rng, c, half, r=ID, tint=SLATE, k=None, bevel=0.02, moss=0.0, wear=0.012):
    cc, g, sd = mulc(C(tint), k or rng.uniform(0.75, 1.05)), GREEN(P.MOSS_GREEN), rng.uniform(0, 50)
    hewn(m, rng, c, half, r, lambda co, n: mixc(mulc(cc, 0.8 + 0.22 * max(0, n.z) + 0.2 * NO(co, 2.5, sd)), g, moss * smooth01((n.z - 0.5) * 2 + NO(co, 2, sd))), bevel, wear, "greystone", 1.3)


def on_edge(m, rng, a, b, size, n=None, t=0.016, lean=0.12, up=UP, gap=0.4, r=ID, drop_=0.0, tint=SLATE):
    """Roofing slates standing on edge like books from a to b; size = (width, height)."""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    s = V(up).cross(d).normalized()
    n = n or int((b - a).length / (t * (1 + gap)))
    for k in range(n):
        if rng.random() < drop_:
            continue
        p = a.lerp(b, (k + 0.5) / n)
        l_ = d * (lean + rng.uniform(-0.03, 0.03)) + V(up)
        w, h = size[0] * rng.uniform(0.96, 1.03), size[1] * rng.uniform(0.95, 1.02)
        slat(m, rng, p, p + l_.normalized() * h, w, t, d, tint, "greystone")


def track(m, rng, at=(0, 0, 0), yaw=0.0, length=3.0, curve=0.0, miss=(), warp_=None):
    """Sleepers and wooden rails with a strip of iron on them, along x, 0.7 m apart; curve = turn over the length."""
    r, at = rot(z=yaw), V(at)
    n = max(2, round(length / 0.6))
    wf = warp_ or (lambda t, y: 0)

    def p(t, y, h):
        if not curve:
            return at + r @ V((length * (t - 0.5), y, h + wf(t, y)))
        q, a = length / curve, curve * t
        return at + r @ V((math.sin(a) * (q - y) - length / 2, q - math.cos(a) * (q - y), h + wf(t, y)))
    for k in range(n):
        if k in miss:
            continue
        t = (k + 0.5) / n
        pole(m, rng, p(t, -0.62 + rng.uniform(-0.06, 0.06), 0.03), p(t + rng.uniform(-0.01, 0.01), 0.62, 0.03), 0.075, OLDWOOD, 6, 0.7, 0.01, 1)
    segs = 6 if curve or warp_ else 1
    for y in (-0.35, 0.35):
        for k in range(segs):
            a, b = p(k / segs, y, 0.135), p((k + 1) / segs, y, 0.135)
            slat(m, rng, a, b, 0.09, 0.09, UP, WOODS)
            slat(m, rng, a + UP * 0.052, b + UP * 0.052, 0.05, 0.016, UP, IRONC, "metal_rust")
    return p


def wedge(m, rng, at, d, s=0.12):
    at, d = V(at), V(d).normalized()
    rod(m, [at - d * s, at + d * s * 0.6], s * 0.13, 4, s * 0.24)


def bar(m, a, b):
    """A crowbar."""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    rod(m, [a, b, b + d * 0.05 + UP * 0.04], 0.018, 5)


def gen_quarry_face(rng, v):
    """1 benches with ladders between them; 2 the tall face, a slab as high as a house door half split off and held by a rope; 3 the flooded corner."""
    m = M()
    if v == 0:
        def front(x, z):
            if abs(x) > 3.2:
                return None
            return -1.75 if z < 1.35 else -0.75 if z < 2.75 else 0.2
        bm = slate_hill(rng, 4.1, 2.5, 4.1, front, 12, 70, 0.8, 0.09)
        fresh = lambda p: smooth01((3.0 - abs(p.x)) * 2) * smooth01((0.5 - p.y) * 3) * smooth01(0.6 + NO(p, 0.8) * 2)  # noqa: E731
        tree = slate_skin(m, rng, bm, 4.1, 0.09, green=0.5, fresh=fresh)
        for x, y, z1 in ((1.9, -1.75, 1.5), (-0.9, -0.7, 2.95)):
            z0 = drop(tree, x, y - 0.55)
            ladder(m, rng, (x, y - 0.5, z0 - 0.02), (x, y + 0.12, z1 + 0.55), X, 0.42, 7)
        z = drop(tree, -0.3, -1.2)
        slab(m, rng, (-0.4, -1.25, z + 0.2), (0.62, 0.33, 0.13), rot(0.0, -0.13, 0.12), k=1.05)
        slab(m, rng, (-0.95, -1.3, z + 0.05), (0.09, 0.2, 0.06), rot(z=0.3))
        bar(m, (0.75, -1.5, z + 0.95), (0.15, -1.3, z + 0.12))
        bucket(m, rng, (1.0, -1.2, drop(tree, 1.0, -1.2)))
        pick(m, (-1.7, -1.35, drop(tree, -1.7, -1.35)), (-1.75, -0.95, drop(tree, -1.7, -1.35) + 0.85), side=X)
        shards(m, rng, 26, -0.6, -2.5, 2.6, 0.5)
        for k in range(3):
            slab(m, rng, (-2.3 + 0.1 * k, -2.6, 0.08 + 0.13 * k), (0.42, 0.3, 0.06), rot(z=rng.uniform(-0.3, 0.3)))
        pts = [(-3.6, -2.4, 0), (3.6, -2.4, 0), (4.3, -0.6, 0), (-4.3, -0.6, 0)]
    elif v == 1:
        H = 5.0
        front = lambda x, z: None if abs(x) > 2.7 else -1.35 + 0.02 * z  # noqa: E731
        bm = slate_hill(rng, 3.7, 2.4, H, front, 13, 66, 0.75, -0.1, top=lambda x: 1 - 0.12 * smooth01(abs(x) - 1.5))
        fresh = lambda p: smooth01((2.5 - abs(p.x)) * 2) * smooth01((-0.6 - p.y) * 3) * smooth01(0.7 + NO(p, 0.8) * 2)  # noqa: E731
        tree = slate_skin(m, rng, bm, H, -0.1, green=0.5, fresh=fresh)
        r = rot(x=0.13, z=0.05)
        bm = _bm_box((1.1, 0.17, 1.95), 0.03, 1)
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True)
        for q in bm.verts:
            q.co += V((0.12 * noise.noise(q.co * 1.4), 0.025 * noise.noise(q.co * 3), 0.16 * noise.noise(V((q.co.x * 1.6, 0, 5))) * (q.co.z > 0.5)))
        c = V((0.35, -2.02, 1.93))
        bmesh.ops.transform(bm, matrix=Matrix.Translation(c) @ r.to_4x4(), verts=bm.verts)
        skin(m, bm, lambda q, n: "greystone", lambda p, n, mt: mulc(C("#a8b4c4"), 0.72 + 0.3 * max(0, n.z) + 0.25 * NO(p, 1.5)), 2.2)
        for x in (-0.35, 0.3, 0.95):  # wedges in the crack
            wedge(m, rng, (x, -1.62, 3.88), (0, 0.1, -1), 0.16)
        for x, z in ((-0.55, 4.6), (1.3, 4.45)):
            q = cast(tree, (x, -8, z), Y)
            p = q[0] if q else V((x, -1.3, z))
            rod(m, [p + Y * 0.1, p - Y * 0.22 + UP * 0.05], 0.022)
            line(m, [p - Y * 0.17, (x * 0.8 + 0.1, -1.85, 3.98), (x * 0.8 + 0.1, -2.15, 3.2), (0.35 + (x - 0.35) * 0.3, -2.3, 2.6)], 0.022)
        lash(m, (0.35, -2.02, 2.55), r @ UP, 0.01, 1)
        band = [c + r @ V(q) for q in ((-1.14, -0.2, 0.62), (1.14, -0.2, 0.62), (1.14, 0.2, 0.62))]
        line(m, band, 0.022)
        hammer(m, rng, (1.75, -2.55, 0.05), (2.1, -2.35, 0.1), (0.06, 0.06, 0.14))
        cap(m, rng, (0.1, -2.62, 0.02))  # whoever went under to fetch it
        for x in (-0.55, 1.35):
            pole(m, rng, (x, -3.0, 0), (x + 0.05, -2.33, 1.35), 0.07)
        shards(m, rng, 24, 0.0, -2.8, 2.6, 0.5)
        slab(m, rng, (-1.75, -2.3, 0.35), (0.5, 0.05, 0.4), rot(x=-0.25, z=0.2))
        slab(m, rng, (-1.8, -2.45, 0.32), (0.44, 0.045, 0.36), rot(x=-0.3, z=0.1))
        pts = [(-3.3, -2.3, 0), (3.3, -2.3, 0), (3.9, -0.4, 0), (-3.9, -0.4, 0)]
    else:
        def front(x, z):
            if x < -2.4 + 0.12 * z:
                return None
            if x > 3.0:
                return None
            return 0.55 if z > 1.1 or x < 0.9 else -0.5
        bm = slate_hill(rng, 4.0, 2.9, 3.3, front, 10, 74, 0.8, 0.12, top=lambda x: 1.12 - 0.09 * x)
        tree = slate_skin(m, rng, bm, 3.3, 0.12, green=0.75)
        water(m, rng, (0.35, -1.25, 0.05), 2.75, 1.75, "#141a1c", "#333c3a", 26, 0.12)
        for k in range(13):  # a kerb of waste keeps the water in
            a = -2.9 + 0.215 * k
            slab(m, rng, (0.35 + math.cos(a) * 2.8, -1.2 + math.sin(a) * 1.75, 0.08), (0.36, 0.2, 0.1), rot(rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), a + 1.57), moss=0.8, bevel=0.03)
        ladder(m, rng, (-0.4, -0.8, -0.05), (-0.55, 0.55, 2.55), X, 0.44, 8)
        for k in range(3):
            slat(m, rng, (0.7 + 0.32 * k, -2.0, 0.1), (0.85 + 0.32 * k, 0.0, 0.13), 0.3, 0.05)  # a raft of planks
        pole(m, rng, (0.6, -1.6, 0.17), (1.7, -1.55, 0.17), 0.05)
        pole(m, rng, (0.65, -0.5, 0.17), (1.75, -0.45, 0.17), 0.05)
        lamp(m, rng, (1.2, -1.0, 0.36), 1.0)
        boot(m, rng, (0.95, -1.15, 0.14), 2.4, True)
        z = drop(tree, 1.8, -0.15)
        for k in range(4):
            slab(m, rng, (1.9, -0.1, z + 0.07 + 0.11 * k), (0.4, 0.26, 0.05), rot(z=rng.uniform(-0.2, 0.2)))
        for k in range(6):
            tuft(m, rng, (-1.9 + rng.uniform(-0.25, 0.4), -1.6 + rng.uniform(-0.4, 0.6), 0.03), 0.95, 3, tone="reed", lean=0.1)
        shards(m, rng, 14, 2.6, -2.2, 0.8, 0.6)
        pts = [(-3.2, -2.7, 0), (3.4, -2.2, 0), (4.2, -0.4, 0), (0.4, -3.2, 0)]
    rim_grass(m, rng, tree, [(rng.uniform(-3.4, 3.4), rng.uniform(0.3, 2.2)) for _ in range(30)], (0.3, 0.65))
    for k in range(5):
        x, y = rng.uniform(-3, 3), rng.uniform(0.3, 0.9)
        q = cast(tree, (x, y, 30))
        if q:
            p = q[0]
            for i in range(5):
                card(m, p, (flat(i * 1.26 + k, 0.7)).normalized(), rand_unit(rng), 0.55, 0.4, "fern", leafc("fern", rng), normal=UP, segs=2, sag=-UP * 0.35)
    P.grass_foot(m, rng, pts, 10, 0.35)
    return m


def gen_quarry_crane(rng, v):
    """The treadwheel crane: two crooked legs leaning over the pit and a great wheel a man walked in. The slab still hangs; the wheel is worn hollow on one side."""
    m = M()
    head = V((-0.1, -2.1, 4.75))
    legs = [V((-1.75, -0.35, 0)), V((1.45, -0.35, 0))]
    for k, a in enumerate(legs):
        slab(m, rng, a + UP * 0.05, (0.38, 0.34, 0.1), rot(z=0.3 * k), bevel=0.04)
        pole(m, rng, a + UP * 0.1, head + V((0.12 - 0.24 * k, 0.05, 0.25)), 0.13, "#8c8478", 8, segs=4, sag=0.07)
    for t, r in ((0.42, 0.075), (0.72, 0.06)):
        pole(m, rng, legs[0].lerp(head, t) - X * 0.2, legs[1].lerp(head, t) + X * 0.2, r)
    lash(m, head + UP * 0.12, (head - legs[0] - legs[1]).normalized(), 0.17, 5, 0.022)
    tail = V((-0.15, 4.1, 0.0))
    for q in (-0.12, 0.12):  # stays to a rock
        sagline(m, head + V((q, 0.1, 0.1)), tail + V((q * 3, -0.3, 0.55)), 0.024, 0.22, n=7)
    boulder(m, rng, (0.7, 0.55, 0.6), tail, moss=0.7, sub=2)
    rod(m, [tail + V((-0.5, -0.32, 0.5)), tail + V((0.5, -0.32, 0.5))], 0.03)
    smallwheel(m, head - UP * 0.32, 0.18, 0.08, X)
    for s in (-1, 1):
        slat(m, rng, head + V((s * 0.09, 0, -0.55)), head + V((s * 0.09, 0, 0.1)), 0.14, 0.035, X, OLDWOOD)
    c, R_, w = V((0.35, 1.35, 1.55)), 1.38, 0.42  # the wheel
    for s in (-1, 1):
        x = c.x + s * w
        ringp = [V((x, c.y + math.cos(a) * R_ * 0.96, c.z + math.sin(a) * R_ * 0.96)) for a in [k * math.tau / 14 for k in range(15)]]
        for p, q in zip(ringp, ringp[1:]):
            slat(m, rng, p, q + (q - p).normalized() * 0.04, 0.2, 0.05, X, WOODS)
        for k in range(4):
            a = 0.3 + k * math.pi / 4
            o = V((0, math.cos(a), math.sin(a))) * R_ * 0.93
            if k % 2 == 0:
                for q in (-0.2, 0.2):
                    e = V((0, -math.sin(a), math.cos(a))) * q
                    slat(m, rng, V((x + s * 0.03, c.y, c.z)) - o + e, V((x + s * 0.03, c.y, c.z)) + o + e, 0.09, 0.05, X, OLDWOOD)
    for k in range(26):  # treads; three broken out
        a = k * math.tau / 26
        if k in (7, 8, 15):
            continue
        o = V((0, math.cos(a), math.sin(a)))
        slat(m, rng, c + o * R_ * 0.9 - X * (w - 0.02), c + o * R_ * 0.9 + X * (w - 0.02), 0.26, 0.035, o, WOODS)
    tube(m, [c - X * 1.75, c - X * 0.5, c + X * 0.95], [0.12, 0.12, 0.1], "bark_dead", sides=10, colfn=plain("#8c8478"), cap0="flat", cap1="flat")
    lash(m, c - X * 1.15, X, 0.12, 9, 0.022)
    for x in (c.x - 1.62, c.x + 0.78):  # its trestles
        for s in (-1, 1):
            pole(m, rng, (x, c.y + s * 0.75, -0.1), (x, c.y + s * 0.02, c.z + 0.18), 0.08)
        pole(m, rng, (x, c.y - 0.5, 0.45), (x, c.y + 0.5, 0.5), 0.05)
    line(m, [c + V((-1.1, -0.1, 0.1)), V((-0.55, -0.5, 3.35)), head + V((0, 0.17, -0.25)), head + V((0, 0, -0.13)), head + V((0, -0.18, -0.35)), head + V((0, -0.19, -1.6))], 0.022)
    h = head + V((0, -0.19, -1.62))
    rod(m, [h + UP * 0.05, h - UP * 0.06, h + V((0.07, 0, -0.13)), h + V((0, 0, -0.2)), h + V((-0.06, 0, -0.13))], 0.018)
    r, o = rot(0.05, 0.07, 0.45), h - UP * 1.42
    slab(m, rng, o, (0.72, 0.16, 0.55), r, "#a8b4c4", 0.95, 0.04, wear=0.03)
    for x in (-0.4, 0.4):
        rod(m, [h - UP * 0.15, o + r @ V((x, -0.19, 0.55)), o + r @ V((x, -0.18, -0.58)), o + r @ V((x, 0.18, -0.58)), o + r @ V((x, 0.19, 0.55)), h - UP * 0.15], 0.016, 4)
    for k in range(3):
        slab(m, rng, (-0.6 + 0.1 * k, -2.5, 0.07 + 0.12 * k), (0.55, 0.36, 0.055), rot(z=rng.uniform(-0.2, 0.3)))
    lamp(m, rng, (-1.25, -0.6, 1.55), 1.1)
    rod(m, [(-1.25, -0.6, 1.82), (-1.33, -0.75, 1.95)], 0.012)
    coat(m, rng, (c.x + 0.86, c.y - 0.35, 1.05), 0.7, 0.4, "#5c5a4e", 1.57)
    shards(m, rng, 14, -0.3, -2.9, 1.2, 0.5)
    P.grass_foot(m, rng, [(-1.8, -0.4, 0), (1.5, -0.4, 0), (-1.2, 1.9, 0), (1.1, 1.9, 0), tail, (0.3, 1.35, 0)], 13, 0.4)
    return m


def gen_quarry_blocks(rng, v):
    """1 roofing slates on edge, sorted by size between posts; 2 sawn blocks on bearers, one split with its wedges still in; 3 headstones, cut ahead of need. The last one has a name begun."""
    m = M()
    if v == 0:
        x0 = -1.75
        for j, (size, n, y) in enumerate((((0.55, 0.78), 26, 0.55), ((0.42, 0.6), 34, 0.0), ((0.32, 0.45), 38, -0.5))):
            for yy in (-0.13, 0.13):
                pole(m, rng, (x0, y + yy, 0.04), (1.75, y + yy, 0.04), 0.045, sides=5)
            end = [1.55, 1.3, 0.85][j]
            on_edge(m, rng, (x0 + 0.1, y, 0.08), (end, y, 0.08), size, n, 0.026, 0.16, drop_=0.03)
            pole(m, rng, (x0, y, -0.2), (x0 - 0.05, y, size[1] + 0.25), 0.045, sides=6)
            slat(m, rng, (x0 - 0.08, y - 0.1, size[1] + 0.12), (x0 - 0.08, y + 0.1, size[1] + 0.12), 0.14, 0.02, X)
            for q in range(3 - j):
                slat(m, rng, (x0 - 0.092, y - 0.04 + 0.04 * q, size[1] + 0.08), (x0 - 0.092, y - 0.04 + 0.04 * q, size[1] + 0.17), 0.01, 0.006, X, "#dcd8cc", "detail")
        for k in range(6):
            slat(m, rng, (0.98 + 0.05 * k, -0.5, 0.03 + 0.02 * k), (1.38 + 0.05 * k, -0.52, 0.03 + 0.014 * k), 0.3, 0.022, UP, SLATE, "greystone")
        shards(m, rng, 10, 1.4, -0.8, 0.5, 0.25, (0.07, 0.15))
        P.grass_foot(m, rng, [(-1.8, 0.5, 0), (-1.8, -0.5, 0), (1.8, 0.4, 0), (0, 0.9, 0)], 9, 0.2)
    elif v == 1:
        for x in (-0.95, 0.75):
            pole(m, rng, (x, -0.65, 0.08), (x + 0.05, 0.75, 0.08), 0.09)
        slab(m, rng, (-0.1, 0.05, 0.42), (1.3, 0.6, 0.26), rot(z=0.02), bevel=0.04, moss=0.3, wear=0.03)
        for x in (-0.8, 0.5):
            slat(m, rng, (x, -0.5, 0.71), (x, 0.55, 0.71), 0.08, 0.05, UP, OLDWOOD)
        slab(m, rng, (-0.4, 0.06, 0.93), (0.92, 0.5, 0.19), rot(z=-0.07), bevel=0.04, moss=0.5, wear=0.03)
        slab(m, rng, (-0.55, 0.12, 1.24), (0.5, 0.38, 0.12), rot(z=0.25), bevel=0.04, moss=0.7, wear=0.03)
        o, r = V((1.95, -0.55, 0.0)), rot(z=-0.35)  # being split
        for q, th in ((-0.095, 0.075), (0.075, 0.07)):
            slab(m, rng, o + r @ V((q * 1.0, 0, 0.42)), (th, 0.5, 0.42), r @ rot(y=(-0.03 if q < 0 else 0.06)), "#a4b0c0", 1.0, 0.012)
        for y in (-0.32, 0.0, 0.32):
            wedge(m, rng, o + r @ V((0.0, y, 0.87)), (0, 0, -1), 0.13)
        hammer(m, rng, o + V((0.35, -0.55, 0.04)), o + V((0.72, -0.3, 0.08)), (0.06, 0.06, 0.13))
        slab(m, rng, o + V((-0.35, 0.1, 0.1)), (0.13, 0.3, 0.1), r)
        for k in range(5):  # chalk: a count and a cross
            x = -1.05 + 0.09 * k
            slat(m, rng, (x, -0.565, 0.3), (x + 0.02, -0.565, 0.52), 0.014, 0.006, Y, "#d8d8d0", "detail")
        slat(m, rng, (-1.1, -0.57, 0.32), (-0.62, -0.57, 0.5), 0.014, 0.006, Y, "#d8d8d0", "detail")
        shards(m, rng, 14, 1.7, -1.0, 0.7, 0.4, (0.07, 0.17))
        P.grass_foot(m, rng, [(-1.4, -0.4, 0), (-1.3, 0.7, 0), (0.6, 0.8, 0), (1.3, 0.2, 0)], 9, 0.2)
    else:
        def head(c, w, h, r, kind, k, t=0.055):
            prof = {0: [(-1, 0), (1, 0), (1, 0.8), (0.75, 0.93), (0.35, 0.99), (0, 1.0), (-0.35, 0.99), (-0.75, 0.93), (-1, 0.8)], 1: [(-1, 0), (1, 0), (1, 0.78), (0.72, 0.8), (0.6, 0.92), (0, 1.0), (-0.6, 0.92), (-0.72, 0.8), (-1, 0.78)],
                    2: [(-1, 0), (1, 0), (1, 0.82), (0, 1.0), (-1, 0.82)]}[kind]
            bm = bmesh.new()
            f, b = ([bm.verts.new(V((x * w / 2, y, z * h))) for x, z in prof] for y in (-t, t))
            bm.faces.new(f)
            bm.faces.new(b[::-1])
            for i in range(len(prof)):
                bm.faces.new((f[(i + 1) % len(prof)], f[i], b[i], b[(i + 1) % len(prof)]))
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.012, segments=1, affect="EDGES")
            bmesh.ops.transform(bm, matrix=Matrix.Translation(V(c)) @ r.to_4x4(), verts=bm.verts)
            cc = C(SLATE, k)
            skin(m, bm, lambda q, n: "greystone", lambda p, n, mt: mixc(mulc(cc, 0.8 + 0.2 * max(0, n.z) + 0.25 * NO(p, 2)), GREEN(P.MOSS_GREEN), 0.5 * smooth01((n.z - 0.5) * 2 + NO(p, 2))), 1.3, 30)
        pole(m, rng, (-1.8, 0.75, 1.02), (1.55, 0.78, 0.98), 0.06)
        for x in (-1.7, -0.1, 1.45):
            pole(m, rng, (x, 0.78, -0.2), (x, 0.78, 1.15), 0.06)
        for k in range(9):
            x = -1.5 + 0.34 * k
            head((x, 0.1 + 0.03 * (k % 2) + 0.05 * (k % 3), 0.0), rng.uniform(0.46, 0.6), rng.uniform(0.85, 1.15), rot(x=-0.42 - 0.04 * (k % 3), z=rng.uniform(-0.06, 0.06)), k % 3, rng.uniform(0.75, 1.05))
        for k in range(3):  # small ones
            head((1.72 + 0.09 * k, 0.1 - 0.12 * k, 0), 0.3, 0.5, rot(x=-0.3, z=-0.7), 0, 0.9)
        for q in (-1, 1):  # the mason's trestle
            for s in (-1, 1):
                pole(m, rng, (-0.3 + q * 0.42, -0.95 + s * 0.26, 0), (-0.3 + q * 0.42, -0.95 + s * 0.05, 0.52), 0.035, sides=5)
            slat(m, rng, (-0.3 + q * 0.42, -1.15, 0.54), (-0.3 + q * 0.42, -0.72, 0.54), 0.08, 0.06, UP, OLDWOOD)
        r = rot(z=1.57 + 0.08) @ rot(x=-1.57 + 0.09)
        o = V((0.28, -0.95, 0.63))
        head(o, 0.56, 1.05, r, 0, 1.0)
        LET = {"A": [(0, 0, .5, 1), (.5, 1, 1, 0), (.25, .4, .75, .4)], "N": [(0, 0, 0, 1), (0, 1, 1, 0), (1, 0, 1, 1)], "E": [(0, 0, 0, 1), (0, 1, .8, 1), (0, .5, .7, .5), (0, 0, .8, 0)], "H": [(0, 0, 0, 1), (1, 0, 1, 1), (0, .5, 1, .5)], "R": [(0, 0, 0, 1), (0, 1, .8, .85), (.8, .85, .7, .5), (.7, .5, 0, .5), (.3, .5, .9, 0)]}
        def text(word, z, s):
            x = -(len(word) - 1) * s * 0.62
            for ch in word:
                for x0, z0, x1, z1 in LET[ch]:
                    p, q = (o + r @ V((x + (a - 0.5) * s * 0.8, -0.0585, z + b * s)) for a, b in ((x0, z0), (x1, z1)))
                    slat(m, rng, p, q, 0.014, 0.004, r @ -Y, "#dce0e0", "detail")
                x += s * 1.24
        text("HERE", 0.72, 0.075)
        text("ANN", 0.5, 0.095)
        rod(m, [o + r @ V((0.2, -0.075, 0.48)), o + r @ V((0.08, -0.075, 0.6))], 0.011)
        hammer(m, rng, o + r @ V((0.18, -0.09, 0.2)), o + r @ V((-0.08, -0.12, 0.26)), (0.045, 0.045, 0.08), True)
        shards(m, rng, 12, -0.2, -1.2, 0.6, 0.25, (0.04, 0.1))
        P.grass_foot(m, rng, [(-1.7, 0.7, 0), (1.5, 0.8, 0), (-1.8, 0, 0), (0.9, -0.9, 0)], 9, 0.2)
    return m


def gen_quarry_cart(rng, v):
    """1 the slate wagon: a flat bed with end frames, slates standing in it; 2 the stone sledge, a block chained on, one runner gone through."""
    m = M()
    if v == 0:
        track(m, rng, (0, 0, 0))
        for x in (-0.62, 0.62):
            rod(m, [(x, -0.46, 0.39), (x, 0.46, 0.39)], 0.03, 6)
            for y in (-0.36, 0.36):
                smallwheel(m, (x, y, 0.39), 0.2, 0.07)
        for y in (-0.33, 0.33):
            slat(m, rng, (-1.15, y, 0.6), (1.15, y, 0.6), 0.12, 0.16, UP, OLDWOOD)
        for k in range(9):
            slat(m, rng, (-1.05 + 0.262 * k, -0.6, 0.71), (-1.05 + 0.262 * k, 0.6, 0.71), 0.245, 0.05, UP, WOODS)
        for x in (-1.1, 1.1):
            for y in (-0.52, 0, 0.52):
                slat(m, rng, (x, y, 0.62), (x * 1.03, y, 1.42), 0.09, 0.07, X, OLDWOOD)
            for z in (1.0, 1.36):
                slat(m, rng, (x * 1.06, -0.62, z), (x * 1.06, 0.62, z), 0.12, 0.035, X, WOODS)
        on_edge(m, rng, (-1.0, -0.3, 0.74), (0.95, -0.3, 0.74), (0.5, 0.62), 36, 0.03, 0.14)
        on_edge(m, rng, (-1.0, 0.3, 0.74), (0.35, 0.3, 0.74), (0.5, 0.58), 25, 0.03, 0.14)
        for k in range(3):
            slat(m, rng, (0.45, 0.32, 0.755 + 0.03 * k), (0.95, 0.3 + 0.02 * k, 0.755 + 0.03 * k), 0.42, 0.025, UP, SLATE, "greystone")
        rod(m, [(1.15, 0, 0.6), (1.35, 0, 0.55)] + [(1.4 + 0.06 * k, 0.03 * (k % 2), 0.5 - 0.075 * k) for k in range(5)], 0.02)
        rod(m, [(-0.62 - 0.32, 0.5, 0.45), (-0.2, 0.53, 0.5), (0.15, 0.55, 0.95)], 0.025)
        slat(m, rng, (-1.1, 0.42, 0.4), (-0.86, 0.42, 0.5), 0.1, 0.12, UP, OLDWOOD)
        P.grass_foot(m, rng, [(-1.3, 0.5, 0), (1.2, -0.5, 0), (0, 0, 0), (0.4, 0.6, 0)], 9, 0.25)
    else:
        for y, br in ((-0.45, False), (0.45, True)):
            pts = [(-1.45, y, 0.07), (0.2, y, 0.07), (0.95, y, 0.1), (1.35, y, 0.28), (1.5, y, 0.52)]
            if br:
                pts = [(-1.45, y + 0.05, 0.1), (-0.3, y, 0.05)], [(-0.05, y + 0.12, 0.03), (0.95, y, 0.1), (1.35, y, 0.28), (1.5, y, 0.52)]
            for q in (pts if br else [pts]):
                for a, b in zip(q, q[1:]):
                    slat(m, rng, a, b, 0.11, 0.13, UP, OLDWOOD)
        for x in (-1.1, -0.35, 0.4, 1.05):
            pole(m, rng, (x, -0.62, 0.21), (x, 0.62, 0.19 if x < 0.8 else 0.24), 0.065, WOODS, 6)
        pole(m, rng, (1.48, -0.6, 0.52), (1.48, 0.6, 0.52), 0.05, WOODS, 6)
        r = rot(0.0, -0.02, 0.06)
        o = V((-0.3, 0.02, 0.55))
        slab(m, rng, o, (0.85, 0.42, 0.27), r, "#a4b0c0", 0.95, 0.05, wear=0.035, moss=0.35)
        for x in (-0.5, 0.45):
            rod(m, [o + r @ V(p) for p in ((x, -0.6, -0.33), (x, -0.45, 0.24), (x, -0.4, 0.29), (x, 0.4, 0.29), (x, 0.45, 0.24), (x, 0.6, -0.33))], 0.022, 5)
        for y in (-0.4, 0.4):
            sagline(m, (1.48, y, 0.52), (2.9, y * 0.35 - 0.25, 0.05), 0.024, 0.08)
        slat(m, rng, (2.95, -0.7, 0.05), (2.85, 0.2, 0.05), 0.09, 0.07, UP, WOODS)  # the swingle tree; the horse has gone home
        bar(m, (0.1, 1.0, 0.75), (-0.2, 0.55, 0.12))
        slab(m, rng, (0.0, 0.72, 0.07), (0.16, 0.12, 0.07))
        shards(m, rng, 8, -0.8, -0.8, 0.8, 0.2, (0.07, 0.16))
        P.grass_foot(m, rng, [(-1.5, -0.4, 0), (-1.3, 0.6, 0), (1.2, -0.6, 0), (0.8, 0.8, 0)], 9, 0.25)
    return m


def gen_quarry_adit(rng, v):
    """1 the way in under one great lintel, rails, a niche with a candle over it; 2 the old level, boarded up long ago. The boards were broken from the inside."""
    m = M()
    if v == 0:
        w, h, y0 = 1.0, 2.1, -2.2
        front = lambda x, z: -1.75 if abs(x) < 2.3 else None  # noqa: E731
        bm = slate_hill(rng, 3.9, 2.7, 3.7, front, 11, 62, 0.85, 0.07)
        bm = minus(bm, bore(rng, w, h, -4, 1.4, square=True))
        dark = lambda p: 0.98 * smooth01((p.y + 1.75) / 1.7) if abs(p.x) < w * 1.12 and p.z < h * 1.06 and p.y < 1.6 else 0  # noqa: E731
        tree = slate_skin(m, rng, bm, 3.7, 0.07, dark)
        slab(m, rng, (0.03, -2.12, 2.24), (1.6, 0.36, 0.2), rot(0, 0.02, 0.01), "#a4b0bc", 0.95, 0.05, 0.5, 0.03)
        for s in (-1, 1):  # jambs of laid slate and props behind them
            for j in range(8):
                slab(m, rng, (s * 1.2 + rng.uniform(-0.04, 0.04), -2.15 + rng.uniform(-0.03, 0.03), 0.12 + 0.255 * j), (0.27 * rng.uniform(0.85, 1.1), 0.32, 0.125), rot(z=rng.uniform(-0.06, 0.06)), moss=0.35)
            for y in (-1.3, -0.3):
                pole(m, rng, (s * 0.88, y, -0.1), (s * 0.84, y, 1.95), 0.09)
        for y in (-1.3, -0.3):
            pole(m, rng, (-1.0, y, 2.0), (1.0, y, 2.0), 0.1)
        for s in (-1, 1):  # low wings hold the bank back
            top = lambda x: 1.35 - 0.35 * x  # noqa: E731
            drystone(m, rng, (s * 1.55, -2.3, 0), (s * 3.3, -3.0, 0), top, 0.42, 0.17, (0.35, 0.75), None, SLATE, 0.5, "greystone")
        slab(m, rng, (0.05, -2.3, 2.56), (0.26, 0.17, 0.035), k=1.0)  # the niche: a shelf, a candle, a doll of straw for whoever goes in
        slab(m, rng, (0.05, -2.22, 3.02), (0.34, 0.24, 0.045), rot(x=0.12), k=0.8)
        for s in (-1, 1):
            slab(m, rng, (0.05 + s * 0.24, -2.22, 2.78), (0.035, 0.16, 0.19), k=0.85)
        flame(m, rng, (-0.04, -2.36, 2.59), 0.1)
        lathe(m, (0.14, -2.33, 2.59), [(0.05, 0), (0.025, 0.1), (0.04, 0.14), (0.028, 0.2), (0, 0.21)], plain("#8c826c") and (lambda co, n: C("#8c826c")), "detail", n=7)
        slat(m, rng, (0.07, -2.33, 2.71), (0.21, -2.33, 2.71), 0.02, 0.02, UP, "#8c826c", "detail")
        track(m, rng, (0, -2.6, 0), math.pi / 2, 3.0)
        track(m, rng, (0, 0.2, 0), math.pi / 2, 2.4)
        lamp(m, rng, (0.72, -2.55, 1.72), 1.05)
        rod(m, [(0.72, -2.55, 1.98), (0.8, -2.45, 2.06)], 0.012)
        pick(m, (-1.5, -2.95, 0.0), (-1.32, -2.52, 0.9), side=X)
        shards(m, rng, 14, 1.8, -3.1, 0.8, 0.4)
        shards(m, rng, 10, -2.4, -3.2, 0.7, 0.3)
        pts = [(-3.0, -3.0, 0), (3.0, -3.0, 0), (4.0, -1.0, 0), (-4.0, -1.0, 0)]
    else:
        w, h = 0.95, 1.85
        front = lambda x, z: -1.2 if -1.9 < x < 1.7 else None  # noqa: E731
        bm = slate_hill(rng, 3.2, 2.2, 2.9, front, 9, 58, 0.9, -0.12)
        bm = minus(bm, bore(rng, w, h, -4, 1.1, wob=0.25))
        dark = lambda p: 0.99 * smooth01((p.y + 1.35) / 1.1) if abs(p.x) < w * 1.2 and p.z < h * 1.12 and p.y < 1.4 else 0  # noqa: E731
        tree = slate_skin(m, rng, bm, 2.9, -0.12, dark, 1.0)
        for s, dx in ((-1, 0.12), (1, 0.04)):
            pole(m, rng, (s * 1.0, -1.5, -0.1), (s * 0.95 + dx, -1.48, 1.82), 0.12, moss=0.8)
        pole(m, rng, (-1.25, -1.52, 1.95), (1.35, -1.48, 1.78), 0.14, moss=0.6)
        zs = [0.25, 0.58, 0.92, 1.26, 1.58]
        for k, z in enumerate(zs):  # boards: the middle ones burst outwards
            t = rng.uniform(-0.05, 0.05)
            if k in (0, 4):
                slat(m, rng, (-1.2, -1.64, z), (1.2, -1.64, z + t), 0.24, 0.04, Y, OLDWOOD)
            else:
                a, b = -0.28 - 0.1 * (k % 2), 0.3 + 0.12 * (k % 3)
                slat(m, rng, (-1.22, -1.64, z), (a, -1.64 - 0.38 - 0.1 * k, z + t), 0.24, 0.04, Y, OLDWOOD)
                slat(m, rng, (1.22, -1.64, z), (b, -1.64 - 0.3 - 0.08 * k, z - t), 0.24, 0.04, Y, OLDWOOD)
                for x, s in ((a, 1), (b, -1)):
                    for q in range(3):  # splinters
                        y = -1.64 - 0.36 - 0.09 * k
                        slat(m, rng, (x, y, z - 0.08 + 0.08 * q), (x + s * rng.uniform(0.1, 0.26), y - 0.08, z - 0.08 + 0.08 * q + rng.uniform(-0.03, 0.03)), 0.05, 0.02, Y, "#a89880")
        for k in range(4):
            slat(m, rng, (rng.uniform(-0.8, 0.5), -2.5 - 0.2 * k, 0.03), (rng.uniform(-0.3, 0.9), -2.3 - 0.25 * k, 0.05), rng.uniform(0.1, 0.22), 0.035, UP, OLDWOOD)
        rod(m, [(-0.95, -1.68, 1.45), (-0.6, -1.95, 1.15), (-0.45, -2.1, 0.8), (-0.42, -2.12, 0.4), (-0.35, -2.2, 0.03), (0.1, -2.45, 0.02)], 0.022)
        ribbon(m, rng, (1.05, -1.65, 1.7), 0.5, 0.1, "#6e3a34", 0.8)
        for k in range(6):  # the water that runs out of it
            y0, y1 = 0.3 - 0.62 * k, 0.3 - 0.62 * (k + 1)
            x0, x1 = (0.35 + 0.18 * math.sin(y * 1.6) for y in (y0, y1))
            ww = 0.24 + 0.05 * k
            quad(m, [(x0 - ww, y0, 0.035), (x0 + ww, y0, 0.035), (x1 + ww + 0.05, y1, 0.035), (x1 - ww - 0.05, y1, 0.035)], UP, "#2e2822" if k > 2 else "#141210", "gloss_water")
        for k in range(7):
            q = cast(tree, (-1.5 + 0.5 * k, -8, 2.15 + 0.1 * math.sin(k)), Y)
            if q:
                curtain(m, rng, q[0] - Y * 0.05, -Y, rng.uniform(0.5, 0.9), "ivy", leafc("ivy", rng))
        for k in range(4):
            tuft(m, rng, (0.95, -2.0 - 0.35 * k, 0), 0.75, 3, tone="reed", lean=0.1)
        shards(m, rng, 12, -1.6, -2.1, 0.6, 0.4)
        pts = [(-2.6, -1.9, 0), (2.6, -1.8, 0), (3.2, -0.5, 0), (-3.3, -0.5, 0)]
    rim_grass(m, rng, tree, [(rng.uniform(-2.9, 2.9), rng.uniform(-1.2, 1.9)) for _ in range(28)], (0.3, 0.6))
    P.grass_foot(m, rng, pts, 10, 0.35)
    return m


def gen_quarry_props(rng, v):
    """1 a roof of slate left standing on props: headboards, wedges, one leg bent under it; 2 the sawing horse with a prop half cut."""
    m = M()
    if v == 0:
        slab(m, rng, (0.05, 0, 2.42), (1.7, 0.95, 0.16), rot(0.02, 0.035, 0.03), k=0.95, bevel=0.05, moss=0.8, wear=0.05)
        slab(m, rng, (-0.35, 0.12, 2.68), (1.1, 0.75, 0.12), rot(-0.03, 0.02, 0.2), k=0.85, bevel=0.05, moss=0.9, wear=0.05)
        for x in (-1.3, 0.0, 1.3):
            z = 2.12 - 0.035 * x
            slat(m, rng, (x, -0.9, z + 0.06), (x, 0.9, z + 0.08), 0.28, 0.1, UP, OLDWOOD)
            for y in (-0.62, 0.62):
                if (x, y) == (1.3, -0.62):  # the one that is giving way
                    tube(m, [V((1.45, -0.62, -0.1)), V((1.3, -0.72, 0.8)), V((1.12, -0.85, 1.12))], [0.11, 0.115, 0.1], "bark_dead", sides=8, colfn=plain(WOODS), cap1="broken", rng=rng)
                    tube(m, [V((1.2, -0.7, 1.0)), V((1.28, -0.66, 1.5)), V((1.3, -0.62, z))], [0.09, 0.11, 0.105], "bark_dead", sides=8, colfn=plain(WOODS), cap0="broken", rng=rng)
                else:
                    pole(m, rng, (x, y, -0.15), (x + rng.uniform(-0.05, 0.05), y, z), 0.11, "#80766a", 8)
                    wedge(m, rng, (x + 0.1, y, z + 0.0), (-1, 0, 0), 0.09)
        pole(m, rng, (1.62, -1.05, 0), (1.35, -0.75, 2.05), 0.075, WOODS)
        lamp(m, rng, (0, -0.8, 1.78), 1.1)
        line(m, [(0, -0.8, 2.04), (0, -0.8, 2.12)], 0.012)
        for k in range(4):
            slab(m, rng, (-0.55, 0.2, 0.07 + 0.13 * k), (0.34, 0.26, 0.06), rot(z=rng.uniform(-0.3, 0.3)))
        shards(m, rng, 14, 0.9, -0.5, 0.7, 0.6)
        P.grass_foot(m, rng, [(-1.4, -0.7, 0), (1.5, 0.7, 0), (-1.4, 0.7, 0), (0, 0.8, 0)], 9, 0.25)
        for k in range(8):
            tuft(m, rng, (rng.uniform(-1.4, 0.7), rng.uniform(-0.5, 0.7), 2.74 if k % 2 else 2.55), 0.4, 2)
    else:
        for x in (-0.65, 0.5):
            for s in (-1, 1):
                pole(m, rng, (x, s * 0.45, -0.05), (x, -s * 0.22, 0.98), 0.055, sides=6)
            lash(m, (x, 0, 0.68), X, 0.08, 2)
        pole(m, rng, (-0.65, 0, 0.4), (0.5, 0, 0.4), 0.04)
        pole(m, rng, (-1.45, 0, 0.88), (1.35, 0.03, 0.9), 0.13, "#80766a", 9)
        s = V((0.85, 0.02, 0.92))  # the two-man saw, standing in its cut
        quad(m, [s + V((0.006, -0.75, 0.06)), s + V((0.006, 0.75, 0.06)), s + V((0.006, 0.7, 0.2)), s + V((0.006, -0.7, 0.2))], X, "#7c7874", "metal_rust")
        quad(m, [s + V((-0.006, -0.75, 0.06)), s + V((-0.006, 0.75, 0.06)), s + V((-0.006, 0.7, 0.2)), s + V((-0.006, -0.7, 0.2))], -X, "#7c7874", "metal_rust")
        for q in (-0.74, 0.74):
            pole(m, rng, s + V((0, q, 0.0)), s + V((0, q, 0.34)), 0.022, WOODS, 5)
        for j in range(3):  # props ready, thick ends together
            for k in range(6 - j):
                y = 0.95 + 0.25 * k + 0.125 * j
                pole(m, rng, (-1.25 + rng.uniform(-0.1, 0.1), y, 0.12 + 0.2 * j), (1.1 + rng.uniform(-0.1, 0.1), y + rng.uniform(-0.03, 0.03), 0.12 + 0.2 * j), 0.115, "#80766a", 8, 0.5, 0.015)
        for x in (-0.8, 0.75):
            pole(m, rng, (x, 0.76, -0.2), (x, 0.74, 0.85), 0.05, sides=6)
        for x, y in ((0.95, -0.35), (0.7, -0.5), (1.2, -0.1)):
            tube(m, [V((x, y, 0.0)), V((x + 0.02, y, 0.16))], [0.12, 0.12], "bark_dead", sides=9, colfn=plain(WOODS), cap1="flat")
        lathe(m, (0.88, 0.05, 0), [(0.42, 0.0), (0.2, 0.05), (0, 0.08)], lambda co, n: mulc(C("#a09480"), 0.8 + 0.3 * NO(co, 9)), "detail", n=11, bump=0.2)
        FF.axe(m, rng, (-0.95, -0.55, 0.05), (1, 0.3, 0.02), (0, 0, 1))
        P.grass_foot(m, rng, [(-1.4, 0.9, 0), (1.3, 1.5, 0), (-0.7, -0.4, 0), (0, 2.2, 0)], 9, 0.25)
    return m


def gen_quarry_rails(rng, v):
    """1 straight, a sleeper gone; 2 the curve; 3 the end of the line: a stop of laid slate, the last rail heaved up."""
    m = M()
    if v == 0:
        track(m, rng, miss=(3,))
        shards(m, rng, 12, 0, 0, 1.2, 0.25, (0.06, 0.13))
        spots = [(-1.0, 0.1, 0), (0.55, -0.1, 0), (0.6, 0.65, 0), (1.2, 0, 0), (-0.4, -0.65, 0)]
    elif v == 1:
        track(m, rng, curve=math.pi / 4)
        shards(m, rng, 12, 0.1, 0.4, 1.0, 0.4, (0.06, 0.13))
        spots = [(-1.0, 0.1, 0), (0.3, 0.3, 0), (1.0, 1.2, 0), (-0.2, 0.9, 0)]
    else:
        track(m, rng, (0, 0, 0), warp_=lambda t, y: (0.42 * smooth01((t - 0.55) * 2.6) if y > 0.2 else 0.05 * smooth01((t - 0.7) * 3) if y < -0.2 else 0.0))
        for j in range(6):
            for k in range(2):
                slab(m, rng, (1.75 + 0.03 * j, -0.32 + 0.64 * k + 0.12 * (j % 2), 0.09 + 0.155 * j), (0.3, 0.34, 0.075), rot(z=rng.uniform(-0.1, 0.1)), moss=0.5)
        pole(m, rng, (1.4, -0.75, 0.62), (1.42, 0.8, 0.6), 0.1)
        for y in (-0.6, 0.65):
            pole(m, rng, (1.45, y, -0.1), (1.5, y, 0.95), 0.08)
        shards(m, rng, 12, 1.3, 0, 0.5, 0.7, (0.07, 0.17))
        for k in range(4):  # what lifted it: a root as thick as an arm
            pass
        tube(m, [V((0.6, 1.2, -0.05)), V((0.75, 0.7, 0.16)), V((0.95, 0.35, 0.36)), V((1.1, 0.0, 0.2)), V((1.15, -0.4, -0.05))], [0.07, 0.085, 0.085, 0.06, 0.03], "bark_dead", sides=7, colfn=plain("#6c6256"))
        spots = [(-1.0, 0.1, 0), (0.4, -0.2, 0), (0.7, 0.8, 0), (1.9, 0.6, 0)]
    P.grass_foot(m, rng, spots, 9, 0.2, (0.22, 0.45))
    return m


def gen_quarry_tools(rng, v):
    """1 the tool rack; 2 the splitter's place: a low seat, the block between the knees, mallet, broad chisel, and his noon meal."""
    m = M()
    if v == 0:
        for x in (-0.95, 0.95):
            pole(m, rng, (x, 0, -0.25), (x + 0.04, 0.03, 1.62), 0.07)
            pole(m, rng, (x, 0.75, 0), (x, 0.06, 1.25), 0.05)
        for z in (0.55, 1.35):
            slat(m, rng, (-1.15, -0.06, z), (1.15, -0.06, z), 0.13, 0.05, Y, OLDWOOD)
        for k in range(5):
            rod(m, [(-0.85 + 0.42 * k, -0.08, 1.4), (-0.85 + 0.42 * k, -0.17, 1.44)], 0.012, 4)
        pick(m, (-0.72, -0.32, 0.02), (-0.75, -0.14, 1.08), side=X)
        hammer(m, rng, (-0.35, -0.3, 0.02), (-0.36, -0.14, 0.95), (0.07, 0.07, 0.15))
        bar(m, (-0.05, -0.35, 0.0), (-0.02, -0.12, 1.5))
        bar(m, (0.1, -0.33, 0.0), (0.12, -0.12, 1.25))
        spade(m, rng, (0.42, -0.16, 1.3), (0.4, -0.38, 0.0), w=0.13)
        line(m, [V((0.82 + math.cos(a) * 0.13, -0.15 - 0.015 * (k % 3), 1.18 + math.sin(a) * 0.2)) for k, a in enumerate([i * math.tau / 9 for i in range(28)])], 0.02)
        slat(m, rng, (-0.95, -0.55, 0.16), (0.1, -0.6, 0.16), 0.3, 0.26, UP, WOODS)
        slat(m, rng, (-0.9, -0.56, 0.293), (0.05, -0.6, 0.293), 0.23, 0.02, UP, "#1c1816")
        for k in range(9):
            x = -0.82 + 0.1 * k
            rod(m, [(x, -0.64, 0.31), (x + rng.uniform(-0.05, 0.05), -0.5, 0.35)], 0.014, 4, 0.02)
        cap(m, rng, (0.98, 0.03, 1.6))
        P.grass_foot(m, rng, [(-1, 0, 0), (1, 0, 0), (0, 0.6, 0), (0.5, -0.4, 0)], 9, 0.2)
        shards(m, rng, 7, 0.4, -0.6, 0.4, 0.2, (0.05, 0.12))
    else:
        for y in (-0.03, 0.03):  # seat: a slab on two blocks
            pass
        slab(m, rng, (0, 0.4, 0.18), (0.16, 0.2, 0.18))
        slab(m, rng, (0.55, 0.42, 0.18), (0.15, 0.2, 0.18))
        slab(m, rng, (0.27, 0.4, 0.4), (0.55, 0.25, 0.045))
        s, c = M(), C("#7c7460")
        g = [[V((-0.22 + 0.075 * i, -0.2 + 0.08 * j, 0.012 * math.sin(i * 2 + j) - 0.16 * smooth01(abs(j - 2.5) - 1.6))) for i in range(7)] for j in range(6)]
        sheet(s, g, "homespun", lambda p, t: mulc(c, 0.8 + 0.4 * NO(p, 6)), 0.6, outward=lambda q: UP, back=mulc(c, 0.5))
        into(m, s, (0.25, 0.4, 0.47))
        for k in range(5):  # the block opened like a book
            slat(m, rng, (0.1 + 0.05 * k + 0.012 * k * k, -0.12, 0.0), (0.06 + 0.075 * k + 0.02 * k * k, -0.1, 0.55 - 0.01 * k), 0.46, 0.03, X, "#a4b0c0", "greystone")
        slat(m, rng, (0.2, -0.1, 0.5), (0.19, -0.1, 0.76), 0.1, 0.012, X, IRONC, "metal_rust")  # the broad chisel in the split
        rod(m, [(0.19, -0.1, 0.74), (0.19, -0.1, 0.86)], 0.017)
        hammer(m, rng, (0.95, 0.0, 0.05), (0.72, -0.25, 0.08), (0.06, 0.06, 0.11), True)
        on_edge(m, rng, (-1.15, 0.45, 0.02), (-0.4, 0.5, 0.02), (0.34, 0.46), 24, 0.022, 0.17)
        slab(m, rng, (-1.2, 0.45, 0.2), (0.05, 0.2, 0.2), rot(y=-0.1))
        on_edge(m, rng, (-0.95, -0.25, 0.02), (-0.5, -0.2, 0.02), (0.26, 0.34), 13, 0.022, 0.2)
        shards(m, rng, 46, 0.35, -0.55, 0.65, 0.35, (0.05, 0.14))
        slab(m, rng, (1.25, 0.5, 0.14), (0.24, 0.2, 0.14), rot(z=0.3))  # table: mug, half a loaf, candle, and a small bird cut in slate
        lathe(m, (1.15, 0.45, 0.28), [(0, 0), (0.045, 0), (0.05, 0.1), (0.042, 0.1), (0.035, 0.03), (0, 0.03)], lambda co, n: C("#8c8474"), "detail", n=8)
        ball(m, V((1.33, 0.42, 0.32)), 0.08, C("#74604a"), "detail", 0.6, 1)
        flame(m, rng, (1.3, 0.6, 0.28), 0.12)
        cap(m, rng, (0.7, 0.42, 0.44))
        P.grass_foot(m, rng, [(-1.2, 0.6, 0), (1.4, 0.7, 0), (0.3, 0.8, 0)], 7, 0.2)
    return m


def gen_quarry_lamp(rng, v):
    """1 a lamp in a pillar of laid slates; 2 a lamp on three drill steels, a tally of the days scratched on the slate hung under it."""
    m = M()
    if v == 0:
        z = 0.0
        for j in range(11):
            h = rng.uniform(0.045, 0.075)
            s = 0.36 - 0.011 * j
            slab(m, rng, (rng.uniform(-0.02, 0.02), rng.uniform(-0.02, 0.02), z + h), (s * rng.uniform(0.92, 1.05), s * rng.uniform(0.8, 1.0), h), rot(rng.uniform(-0.02, 0.02), rng.uniform(-0.02, 0.02), rng.uniform(-0.25, 0.25)), moss=0.5)
            z += 2 * h
        for a in range(4):
            slab(m, rng, V((0, 0, z + 0.2)) + flat(a * 1.57 + 0.78) * 0.27, (0.055, 0.055, 0.2), rot(z=a * 1.57 + 0.78 + rng.uniform(-0.1, 0.1)))
        slab(m, rng, (0, 0, z + 0.44), (0.42, 0.38, 0.045), rot(0.04, -0.05, 0.12), moss=0.9)
        slab(m, rng, (0.02, 0, z + 0.52), (0.26, 0.24, 0.035), rot(0.02, 0.03, 0.5), moss=0.9)
        lathe(m, (0, 0, z), [(0.13, 0), (0.15, 0.05), (0.13, 0.05), (0, 0.02)], ironc, "metal_rust", n=10)
        flame(m, rng, (0.02, -0.03, z + 0.03), 0.1, 0.04, True, 2.6)
        flame(m, rng, (-0.06, 0.03, z + 0.03), 0.07, 0.03, False)
        shards(m, rng, 8, 0, 0, 0.6, 0.6, (0.07, 0.16))
        P.grass_foot(m, rng, [flat(k * 1.3) * 0.42 for k in range(5)], 7, 0.1)
    else:
        top = V((0.05, 0, 2.15))
        for k in range(3):
            a = 0.6 + k * 2.09
            rod(m, [flat(a) * 0.62 - UP * 0.1, top + flat(a + 3.14) * 0.12 + UP * 0.12], 0.024, 6)
        lash(m, top - UP * 0.03, UP, 0.05, 5, 0.02)
        line(m, [top - UP * 0.05, top - UP * 0.35], 0.012)
        lamp(m, rng, top - UP * 0.62, 1.35)
        for x in (-0.09, 0.09):
            line(m, [top + V((x, 0, -0.8)), top + V((x, 0, -1.02))], 0.008)
        o = top + V((0, 0, -1.2))
        slat(m, rng, o - UP * 0.2, o + UP * 0.2, 0.32, 0.022, Y, "#98a4b0", "greystone")
        for k in range(17):
            r_, i = divmod(k, 6)
            slat(m, rng, o + V((-0.12 + 0.045 * i, -0.0125, 0.07 - 0.11 * r_)), o + V((-0.115 + 0.045 * i, -0.0125, 0.15 - 0.11 * r_)), 0.008, 0.003, Y, "#dcdcd4", "detail")
        slab(m, rng, (0.1, 0.05, 0.1), (0.22, 0.18, 0.1), rot(z=0.4), moss=0.6)
        shards(m, rng, 8, 0, 0, 0.6, 0.6, (0.07, 0.16))
        P.grass_foot(m, rng, [flat(k * 1.3) * 0.55 for k in range(5)], 7, 0.1)
    return m


def tip_bm(rng, f, x0, x1, y0, y1, nx, ny):
    f0 = f
    f = lambda x, y: (lambda z: z - 0.13 * (1 - smooth01(z / 0.3)))(f0(x, y))  # the rim goes under the ground  # noqa: E731
    bm = bmesh.new()
    g = [[bm.verts.new(V((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, f(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny)))) for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            q = (g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i])
            if max(p.co.z for p in q) > -0.08:
                bm.faces.new(q)
    bmesh.ops.delete(bm, geom=[p for p in bm.verts if not p.link_faces], context="VERTS")
    return bm


def gen_quarry_heap(rng, v):
    """Waste: for one slate that covers a roof nine are thrown away. 1 the cone; 2 the long tip with its plank run; 3 the old tip behind its wall, green again."""
    m = M()
    sd = rng.uniform(0, 90)
    if v == 0:
        f = lambda x, y: 1.75 * max(0, 1 - math.hypot(x / 2.0, y / 1.8)) ** 0.85 - 0.1 + 0.12 * NO((x, y, 0), 1.5, sd)  # noqa: E731
        dims, n, s, gm = (-2.2, 2.2, -2.0, 2.0, 16, 15), 210, (0.12, 0.34), 0.12
    elif v == 1:
        def f(x, y):
            k = smooth01((x + 2.7) / 1.0)
            top = 1.55 - 0.9 * smooth01((-x - 0.6) / 2.2)
            w = 0.5 + max(0, x - 1.2) * -0.5
            r = max(0, abs(y) - w)
            r = math.hypot(r, max(0, x - 1.5) * 1.0)
            return max(-0.15, top - r * 1.05) * k - 0.12 * (1 - k) + 0.1 * NO((x, y, 0), 1.5, sd)
        dims, n, s, gm = (-3.0, 3.2, -2.1, 2.1, 22, 14), 290, (0.12, 0.32), 0.15
    else:
        f = lambda x, y: (1.25 + 0.25 * NO((x, y, 0), 0.8, sd)) * smooth01((y + 0.95) / 0.12) * (1 - smooth01((y - 0.4) / 1.6)) * smooth01((2.4 - abs(x)) / 0.9) + 0.35 * math.exp(-((x + 0.3) / 0.9) ** 2 - (y / 0.7) ** 2) - 0.1  # noqa: E731
        dims, n, s, gm = (-2.6, 2.6, -1.1, 2.2, 20, 16), 95, (0.12, 0.3), 0.85
    bm = tip_bm(rng, f, *dims)
    tree = skin(m, bm, lambda c, nn: "pit_turf" if gm > 0.5 and NO(c, 0.9, sd) > -0.25 and nn.z > 0.4 else "greystone", lambda p, nn, mt: turf(p, nn, sd) if mt == "pit_turf" else mulc(C("#6c747c"), 0.65 + 0.4 * NO(p, 2, sd)), 1.4)
    k = 0
    while k < n:
        x, y = rng.uniform(dims[0], dims[1]), rng.uniform(dims[2] - 0.1, dims[3])
        q = cast(tree, (x, y, 9))
        if not q or q[0].z < 0.0:
            if rng.random() < 0.05:
                shard(m, rng, (x, y, 0.02), rng.uniform(*s) * 0.8, UP, flatness=0.3)
                k += 1
            continue
        shard(m, rng, q[0] + q[1] * 0.02, rng.uniform(*s) * (1.25 - 0.4 * q[0].z), q[1], flatness=0.45, k=rng.uniform(0.6, 1.15))
        k += 1
    if v == 0:
        for k in range(5):
            a = rng.uniform(3.6, 5.6)
            slab(m, rng, flat(a) * 1.8 + UP * 0.12, (0.38, 0.05, 0.28), rot(rng.uniform(0.3, 1.2), 0, a + 1.57))
        P.grass_foot(m, rng, [flat(k * 0.63) * 2.0 for k in range(10)], 12, 0.2)
    elif v == 1:
        slat(m, rng, (-3.1, 0.0, 0.05), (-0.4, 0.05, 1.62), 0.32, 0.05)
        slat(m, rng, (-0.5, 0.05, 1.63), (1.75, 0.0, 1.66), 0.32, 0.05)
        s_ = M()  # the barrow, where it was let go
        slat(s_, rng, (-0.5, 0, 0.02), (0.35, 0, 0.02), 0.5, 0.04, UP, WOODS)
        for q in (-1, 1):
            slat(s_, rng, (-0.5, q * 0.27, 0.13), (0.42, q * 0.27, 0.13), 0.26, 0.03, Y, WOODS)
            slat(s_, rng, (-1.15, q * 0.27, -0.02), (0.75, q * 0.1, -0.05), 0.06, 0.06, UP, OLDWOOD)
        slat(s_, rng, (0.38, -0.27, 0.13), (0.38, 0.27, 0.13), 0.26, 0.03, X, WOODS)
        smallwheel(s_, (0.8, 0, -0.06), 0.2, 0.06)
        into(m, s_, (2.0, 0.45, 1.35), rot(1.25, 0.75, 0.5))
        P.grass_foot(m, rng, [(-2.7, -0.5, 0), (-2.0, 1.3, 0), (0, 2.0, 0), (0, -1.9, 0), (2.4, 1.3, 0), (2.6, -1.2, 0)], 12, 0.3)
    else:
        top = lambda x: 1.1 * smooth01(min(x, 4.6 - x) * 1.8 + 0.35) - (0.55 * math.exp(-((x - 3.3) / 0.35) ** 2))  # noqa: E731
        drystone(m, rng, (-2.3, -1.05, 0), (2.3, -1.05, 0), top, 0.38, 0.16, (0.35, 0.8), None, SLATE, 0.65, "greystone")
        for k in range(12):
            shard(m, rng, (1.0 + rng.uniform(-0.4, 0.5), -1.45 + rng.uniform(-0.25, 0.2), 0.05 + rng.uniform(0, 0.2)), rng.uniform(0.15, 0.3), (0, -0.5, 1))
        for k in range(16):
            x, y = rng.uniform(-2, 2), rng.uniform(-0.6, 1.2)
            z = drop(tree, x, y)
            if k % 3:
                tuft(m, rng, (x, y, z), rng.uniform(0.35, 0.65), 3)
            else:
                for i in range(5):
                    card(m, V((x, y, z)), flat(i * 1.26 + k, 0.7).normalized(), rand_unit(rng), 0.6, 0.42, "fern", leafc("fern", rng), normal=UP, segs=2, sag=-UP * 0.35)
        for x in (-1.2, 0.2, 1.7):
            for i in range(3):
                curtain(m, rng, (x + 0.2 * i, -1.28, 1.12), -Y, rng.uniform(0.5, 0.85), "ivy", leafc("ivy", rng), 0.7)
        P.grass_foot(m, rng, [(-2.3, -1.2, 0), (0, -1.3, 0), (2.3, -1.1, 0), (0, 1.8, 0)], 10, 0.3)
    return m


def gen_quarry_shed(rng, v):
    """The splitters' shelter: three walls of waste slate, open to the south, big slabs on the roof weighed down with stones; the seats, the blocks and forty years of tallies."""
    m = M()
    tint = "#8c96a0"
    drystone(m, rng, (-2.2, 1.35, 0), (2.2, 1.35, 0), lambda x: 1.75, 0.5, 0.19, (0.45, 0.95), None, tint, 0.35, "greystone")
    for s in (-1, 1):
        drystone(m, rng, (s * 2.1, -1.35, 0), (s * 2.1, 1.2, 0), lambda x: 2.35 - 0.2 * x, 0.46, 0.19, (0.4, 0.85), None, tint, 0.35, "greystone")
    drystone(m, rng, (-0.28, -1.4, 0), (0.28, -1.4, 0), lambda x: 2.35, 0.42, 0.19, (0.56, 0.6), None, tint, 0.35, "greystone")
    f = lambda x, t: V((x, -1.95 + 3.8 * t, 2.62 - 0.78 * t - 0.12 * math.sin(math.pi * (x + 2.7) / 5.4) - 0.06 * math.exp(-((x - 1.2) / 0.6) ** 2)))  # noqa: E731
    pole(m, rng, (-2.4, -1.4, 2.42), (2.4, -1.4, 2.4), 0.12, segs=3, sag=0.06)
    pole(m, rng, (-2.4, 0.0, 2.12), (2.4, 0.0, 2.1), 0.1, segs=3, sag=0.06)
    for x in (-1.9, -0.95, 0, 0.95, 1.9):
        pole(m, rng, f(x, 0.03) - UP * 0.08, f(x, 0.98) - UP * 0.08, 0.06, sides=6)
    slates(m, rng, f, -2.65, 2.65, 5, 6, None, "#98a4ac", 0.05, 0.65)
    boards(m, f, -2.6, 2.6)
    for x, t in ((-2.0, 0.2), (-1.0, 0.75), (0.3, 0.35), (1.5, 0.7), (2.2, 0.25), (-2.2, 0.9)):
        hewn(m, rng, f(x, t) + UP * 0.12, (0.16, 0.13, 0.1), rot(z=x), bevel=0.05, col=stone_col(rng, "#c8c8c0", 0.8, 0))
    for x in (-1.2, 1.1):  # two places
        slab(m, rng, (x, 0.35, 0.16), (0.4, 0.2, 0.16), k=0.8)
        slab(m, rng, (x, 0.35, 0.36), (0.48, 0.24, 0.045), k=0.9)
        for k in range(4 if x < 0 else 3):
            slat(m, rng, (x - 0.1 + 0.07 * k, -0.2, 0.0), (x - 0.14 + 0.09 * k, -0.18, 0.5), 0.42, 0.035, X, "#a4b0c0", "greystone")
    hammer(m, rng, (-0.75, -0.4, 0.05), (-0.55, -0.6, 0.08), (0.06, 0.06, 0.11), True)
    on_edge(m, rng, (-1.75, 0.95, 0.02), (-0.2, 0.95, 0.02), (0.38, 0.55), 40, 0.026, 0.15)
    on_edge(m, rng, (0.3, 0.95, 0.02), (1.3, 0.95, 0.02), (0.38, 0.5), 26, 0.026, 0.15)
    lamp(m, rng, (0.0, -1.72, 1.92), 1.1)
    line(m, [(0, -1.72, 2.18), (0, -1.72, 2.42)], 0.012)
    coat(m, rng, (1.72, -1.68, 1.75), 0.8, 0.4, "#5c5a4e", 0.1)
    for k in range(5):  # tallies on the pier
        slat(m, rng, (-0.14 + 0.055 * k, -1.62, 1.2), (-0.135 + 0.055 * k, -1.62, 1.36), 0.012, 0.012, Y, "#d8d8d0", "detail")
    slat(m, rng, (-0.17, -1.625, 1.22), (0.12, -1.625, 1.34), 0.012, 0.012, Y, "#d8d8d0", "detail")
    shards(m, rng, 34, -0.8, -1.1, 1.1, 0.7, (0.06, 0.16))
    on_edge(m, rng, (2.55, -1.0, 0.02), (2.6, 0.4, 0.02), (0.5, 0.75), 30, 0.03, 0.16)
    P.grass_foot(m, rng, [(-2.4, -1.3, 0), (2.4, 0.9, 0), (-2.4, 1.2, 0), (0, 1.75, 0), (1.5, 1.7, 0)], 13, 0.25)
    for k in range(7):
        tuft(m, rng, f(rng.uniform(-2.3, 2.3), rng.uniform(0.5, 0.95)) + UP * 0.04, 0.35, 2)
    return m


# ================================================================ the root cellar

_SEC = [(-0.22, -0.12), (-0.24, 0.55), (-0.25, 1.15), (-0.22, 1.75), (-0.17, 2.2), (-0.05, 2.44), (0.25, 2.52), (0.65, 2.47), (0.93, 2.25), (1.0, 1.3), (1.0, -0.12)]
EARTH, EARTH_TOP = "#5c4c3e", "#463a30"
COURSE = 0.29


def cellar_bm(rng, w=3.0, front=None, top=None, nu=14, k=1.0):
    """A closed length of earth wall, x -w/2 .. w/2, its face to -Y; both ends are the same section for every piece.
    front(x, z) = how much further out (+) or in (-) the face stands, top(x) = factor of the height."""
    sd, rows = rng.uniform(0, 90), []
    for i in range(nu + 1):
        x = (i / nu - 0.5) * w
        e = smooth01((w / 2 - abs(x)) / 0.5)
        row = []
        for j, (y, z) in enumerate(_SEC):
            p = V((x, y, z))
            q = V((x + 0.05 * e * NO(p, 2, sd), y, z * (1 + ((top(x) if top else 1) - 1) * e if z > 0 else 1)))
            q.y += e * k * 0.13 * NO(p, 1.4, sd) * (1 if j < 5 else 0.6)
            q.z += e * k * 0.12 * NO(p, 1.7, sd + 5) * (z > 2)
            if front:
                q.y -= e * front(x, z) * smooth01((0.5 - y) / 0.5)
            row.append(q)
        rows.append(row)
    bm = sweep(rows, True, True)
    return bm


def cellar_skin(m, rng, bm, dark=None):
    sd = rng.uniform(0, 90)
    lo, hi, tp = C("#40362c"), C(EARTH), C(EARTH_TOP)

    def col(p, n, mt):
        c = mixc(lo, hi, smooth01(p.z / 1.8 + 0.6 * NO(p, 1.2, sd)))
        c = mixc(c, mixc(tp, GREEN("#43502f"), 0.55 * smooth01(NO(p, 1.1, sd) * 3)), smooth01((n.z - 0.4) * 3))
        c = mulc(c, 1.0 + 0.5 * NO(p, 3, sd))
        if p.y > 0.6:
            c = mulc(c, 0.7)
        return mulc(c, 1 - dark(p)) if dark else c
    return skin(m, bm, lambda c, n: "pit_earth", col, 1.6, 32)


def courses(m, rng, x0, x1, n, top=None, hole=None, y=-0.26, tint="#ccc6b8", moss=0.3, r=ID, at=(0, 0, 0), depth=0.13, wide=(0.32, 0.68)):
    """n courses of fieldstone on the face from x0 to x1; the courses lie at the same heights in every piece."""
    for j in range(n):
        z, x = -0.03 + COURSE * j, x0
        while x < x1 - 0.01:
            w = min(rng.uniform(*wide), x1 - x)
            if x1 - x - w < wide[0] * 0.6:
                w = x1 - x
            xm = x + w / 2
            edge = x < x0 + 0.01 or x + w > x1 - 0.01
            if (not top or z + COURSE * 0.5 < top(xm)) and not (hole and hole(xm, z + COURSE / 2, w / 2)):
                hw = w / 2 + 0.004
                hewn(m, rng, V(at) + r @ V((xm, y + (0 if edge else rng.uniform(-0.035, 0.03)), z + COURSE / 2)), (hw, depth * (1 if edge else rng.uniform(0.85, 1.15)), COURSE / 2 + 0.006), r @ (ID if edge else rot(rng.uniform(-0.04, 0.04), rng.uniform(-0.03, 0.03), rng.uniform(-0.04, 0.04))), stone_col(rng, tint, moss, 0.45), 0.035, 0.0 if edge else 0.02, "granite", 1.5)
            x += w


def rootlet(m, rng, a, d, ln, r, kids=2, tint="#7c6c5a", grav=0.5, sides=6, segs=6, floor=0.0):
    """A root from a along d: it wavers, hangs, forks into threads, and creeps when it meets the floor."""
    a, d = V(a), V(d).normalized()
    pts, dd = [a], d
    for k in range(segs):
        dd = (dd + rand_unit(rng) * 0.42 - UP * grav * 0.4).normalized()
        q = pts[-1] + dd * ln / segs
        if floor is not None and q.z < floor + r * 0.5:
            q.z = floor + r * 0.4
            dd = V((dd.x, dd.y, 0.05)).normalized() if dd.xy.length > 0.05 else flat(rng.uniform(0, 6))
        pts.append(q)
    c = mulc(C(tint), rng.uniform(0.75, 1.1))
    tube(m, pts, taper(len(pts), r, r * 0.18), "bark_dead", sides=sides, colfn=lambda f, th, co: mulc(c, 0.75 + 0.3 * f))
    if kids:
        for k in range(kids):
            p, pd = point_on(pts, rng.uniform(0.25, 0.85))
            rootlet(m, rng, p, (pd + rand_unit(rng) * 0.8), ln * rng.uniform(0.35, 0.6), r * 0.42, kids - 2, tint, grav, 4 if r > 0.02 else 3, 4, floor)
    return pts


def web(m, rng, at, s, n, up=UP, tone="#a4a8a0"):
    n = V(n).normalized()
    u = V(up) - n * V(up).dot(n)
    card(m, V(at) - u.normalized() * s / 2, u, u.cross(n), s, s, "cobweb", C(tone), normal=n, segs=1)


def thread(m, a, b, sag=0.05, r=0.004):
    sagline(m, a, b, r, sag, "#a8aca4", 4)


def jar(m, rng, at, h=0.2, r=0.07, tint="#4c5244", lid=0, mat="gloss_wet", tilt=ID, n=9):
    """Crocks and jars: lid 0 = cloth tied over, 1 = wax, 2 = open."""
    s, c = M(), C(tint)
    lathe(s, (0, 0, 0), [(0, 0), (r * 0.85, 0), (r, h * 0.12), (r, h * 0.66), (r * 0.66, h * 0.84), (r * 0.66, h * 0.95), (r * 0.74, h), (r * 0.5, h), (0, h * (0.5 if lid == 2 else 1))], lambda co, nn: mulc(c, 0.75 + 0.45 * max(0, nn.z) + 0.2 * NO(co, 9)), mat, n=n)
    if lid == 0:
        lathe(s, (0, 0, h), [(r * 0.98, -h * 0.17), (r * 0.8, 0.0), (r * 0.55, 0.018), (0, 0.018)], lambda co, nn: mulc(C("#8c8270"), 0.8 + 0.3 * NO(co, 15)), "detail", n=n)
    elif lid == 1:
        lathe(s, (0, 0, h), [(r * 0.8, -0.015), (r * 0.8, 0.012), (0, 0.016)], lambda co, nn: C("#7c3c34") if False else C("#a09478"), "detail", n=n)
    into(m, s, at, tilt)


def turnip(m, rng, at, r=0.07, tint="#a89ca0", shoot=0.0):
    at = V(at)
    c, w = C(tint, rng.uniform(0.75, 1.05)), C("#8c866e")
    d = (rand_unit(rng) + UP * 0.2).normalized()
    lathe(m, at, [(0, -r * 1.5), (r * 0.25, -r * 1.0), (r * 0.85, -r * 0.4), (r, 0.1 * r), (r * 0.6, r * 0.65), (0, r * 0.75)], lambda co, n: mixc(w, c, smooth01((co - at).dot(d) / r + 0.5)), "detail", n=7, axis=d)
    if shoot:
        for k in range(3):
            tube(m, [at + UP * r * 0.4, at + flat(k * 2 + 1) * shoot * 0.3 + UP * shoot * 0.6, at + flat(k * 2 + 1.5) * shoot * 0.35 + UP * shoot * 1.15], [0.011, 0.009, 0.004], "detail", sides=4, colfn=plain("#8c9470"))


def gen_cellar_mouth(rng, v):
    """A low swell of turf with two plank leaves lying on it. One is thrown open; on the other somebody has piled stones."""
    m = M()
    sd = rng.uniform(0, 50)
    f = lambda x, y: 1.75 * max(0, 1 - (x / 3.4) ** 2 - ((y - 0.9) / 3.0) ** 2) ** 0.8 * smooth01((y + 1.9) / 1.0) * (1 + 0.15 * NO((x, y, 0), 1.1, sd)) - 0.1 - 0.5 * max(0, (x / 3.4) ** 2 + ((y - 0.9) / 3.0) ** 2 - 1)  # noqa: E731
    slope = lambda y: 0.42 + 0.62 * (y + 1.75)  # the leaves lie on this line, y -1.75 .. 0.15  # noqa: E731
    hole = lambda x, y: abs(x) < 0.98 and -2.4 < y < 0.35  # noqa: E731
    bm = bmesh.new()
    xs = [-3.6 + 0.29 * k for k in range(9)] + [-0.99, -0.5, 0, 0.5, 0.99] + [1.28 + 0.29 * k for k in range(9)]
    ys = [-2.36 + 0.34 * k for k in range(8)] + [0.36] + [0.7 + 0.34 * k for k in range(11)]
    g = [[bm.verts.new(V((x, y, f(x, y) if abs(x) > 1 or y > 0.3 else 0))) for x in xs] for y in ys]
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            q = (g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i])
            if not hole((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2) and max(p.co.z for p in q) > -0.13:
                bm.faces.new(q)
    bmesh.ops.delete(bm, geom=[p for p in bm.verts if not p.link_faces], context="VERTS")
    tree = skin(m, bm, lambda c, n: "pit_turf", lambda p, n, mt: turf(p, n, sd), 2.0, 60)
    for s in (-1, 1):  # cheeks of fieldstone, stepping up the slope
        for j in range(6):
            y = -2.0
            while y < 0.35:
                w = rng.uniform(0.3, 0.6)
                ym, z = y + w / 2, 0.14 + COURSE * j
                if z < slope(ym) + 0.1:
                    hewn(m, rng, (s * 1.12, ym, z), (0.21 * rng.uniform(0.9, 1.1), w / 2, COURSE / 2 + 0.005), rot(rng.uniform(-0.04, 0.04), 0, rng.uniform(-0.05, 0.05)), stone_col(rng, "#ccc6b8", 0.5), 0.04, 0.025)
                y += w
    for x in (-0.8, -0.25, 0.3, 0.82):  # back wall under the upper sill
        for j in range(5):
            hewn(m, rng, (x + 0.1 * (j % 2), 0.38, 0.15 + COURSE * j), (0.28, 0.16, COURSE / 2 + 0.005), ID, stone_col(rng, "#ccc6b8", 0.4), 0.04, 0.025)
    slat(m, rng, (-1.1, 0.28, slope(0.15) + 0.02), (1.1, 0.28, slope(0.15) + 0.02), 0.24, 0.14, UP, OLDWOOD)
    slat(m, rng, (-1.05, -1.95, 0.3), (1.05, -1.95, 0.3), 0.26, 0.16, UP, OLDWOOD)
    for k in range(3):  # and down into the dark
        slab(m, rng, (0, -1.6 + 0.34 * k, 0.22 - 0.085 * k), (0.92, 0.2, 0.05), rot(z=rng.uniform(-0.03, 0.03)), "#a8a49a", 0.75 - 0.25 * k)
    quad(m, [(-1, -2.0, 0.015), (1, -2.0, 0.015), (1, 0.35, 0.015), (-1, 0.35, 0.015)], UP, "#050504")
    quad(m, [(-0.95, 0.2, 0), (0.95, 0.2, 0), (0.95, 0.2, 1.55), (-0.95, 0.2, 1.55)], -Y, "#0c0a08")
    for s in (-1, 1):
        quad(m, [(s * 0.93, -1.9, 0), (s * 0.93, 0.2, 0), (s * 0.93, 0.2, 1.5), (s * 0.93, -1.9, 0.3)], -X * s, "#100e0b")

    def leaf_(s, r, at):
        t = M()  # hinge edge at x = 0, planks towards +x
        for k in range(4):
            slat(t, rng, (0.12 + 0.235 * k, 0.0, 0), (0.12 + 0.235 * k, 2.2 + rng.uniform(-0.03, 0.03), 0), 0.225, 0.05, UP, WOODS)
        for y in (0.35, 1.85):
            slat(t, rng, (0.02, y, 0.045), (0.94, y, 0.045), 0.15, 0.045, UP, OLDWOOD)
            slat(t, rng, (-0.12, y, 0.075), (0.6, y, 0.075), 0.06, 0.014, UP, IRONC, "metal_rust")
        rod(t, [V((0.8 + 0.07 * math.cos(a), 1.1 + 0.07 * math.sin(a), 0.045)) for a in [k * math.tau / 8 for k in range(9)]], 0.013, 4)
        into(m, t, at, r)
    a = math.atan(0.62)
    sl = rot(x=a)
    leaf_(1, sl, V((-0.99, -1.88, slope(-1.88) + 0.06)))
    leaf_(-1, sl @ rot(y=0.38), V((1.02, -1.88, slope(-1.88) + 0.1)))  # thrown right over, its underside to the sky
    n = sl @ UP
    for k in range(8):  # the stones
        p = V((-0.55 + rng.uniform(-0.3, 0.3), 0, 0))
        y = -1.45 + 0.2 * k
        p = V((p.x, y, slope(y) + 0.13)) + n * 0.07
        hewn(m, rng, p, (rng.uniform(0.15, 0.24), rng.uniform(0.14, 0.2), rng.uniform(0.1, 0.15)), sl @ rot(0, 0, rng.uniform(0, 3)), stone_col(rng, "#ccc6b8", 0.3, 0), 0.06, 0.03)
    for x, y in ((0.4, -2.45), (0.85, -2.7), (0.15, -2.8)):  # and those that were rolled off again
        hewn(m, rng, (x, y, 0.1), (0.2, 0.16, 0.13), rot(z=x * 3), stone_col(rng, "#ccc6b8", 0.3), 0.06, 0.03)
    rod(m, [(0.98, -2.05, 0.38), (0.75, -2.2, 0.12), (0.6, -2.3, 0.03), (0.25, -2.25, 0.02), (-0.05, -2.4, 0.02)], 0.022)
    pole(m, rng, (-1.45, -2.05, -0.2), (-1.4, -2.0, 1.75), 0.06)
    pole(m, rng, (-1.41, -2.0, 1.62), (-1.0, -2.15, 1.7), 0.032, sides=5)
    lamp(m, rng, (-1.02, -2.15, 1.36), 1.15)
    for x, y, r, c in ((1.6, -2.1, 0.2, "#6d7f58"), (1.95, -1.95, 0.15, "#8c9c94")):  # two gourds never carried down
        gourd(m, rng, (x, y, 0), r, c)
    for k in range(38):
        a, r = rng.uniform(0, 6.28), rng.uniform(0.3, 0.92)
        x, y = math.cos(a) * 3.2 * r, 1.0 + math.sin(a) * 2.9 * r
        if not hole(x * 0.8, y):
            q = cast(tree, (x, y, 9))
            if q:
                tuft(m, rng, q[0], rng.uniform(0.3, 0.6), 2, rng.choice(["grass_tall", "grass_short"]), tone=rng.choice(["grass", "deep"]))
    P.grass_foot(m, rng, [(-2.3, -1.6, 0), (2.4, -1.6, 0), (-3.4, 0.5, 0), (3.4, 0.5, 0), (-1.4, -2.0, 0), (0, 3.9, 0)], 12, 0.3)
    return m


def gourd(m, rng, at, r, tint):
    c, at = C(tint), V(at)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=8, radius=1)
    for q in bm.verts:
        a = math.atan2(q.co.y, q.co.x)
        k = 1 + 0.07 * math.cos(a * 10) * math.hypot(q.co.x, q.co.y)
        q.co = at + V((q.co.x * r * k, q.co.y * r * k, r * 0.72 + q.co.z * r * 0.76 - 0.12 * r * math.exp(-(q.co.xy.length / 0.3) ** 2) * (q.co.z > 0)))
    skin(m, bm, lambda q, n: "rind", lambda p, n, mt: mulc(c, 0.65 + 0.35 * min(1, (p.z - at.z) / r) + 0.15 * NO(p, 6)), 0.5, 60)
    tube(m, [at + UP * r * 1.3, at + V((0.02, 0, r * 1.6)), at + V((0.06, 0.02, r * 1.75))], [r * 0.14, r * 0.1, r * 0.12], "bark_dead", sides=5, colfn=plain("#6c6a50"), cap1="flat")


def gen_cellar_wall(rng, v):
    """1 fieldstone to the shoulder, earth and a shoring beam above; 2 a niche with what somebody still sets out; 3 the place where the roots came in."""
    m = M()
    if v == 0:
        cellar_skin(m, rng, cellar_bm(rng))
        courses(m, rng, -1.5, 1.5, 6)
        slat(m, rng, (-1.35, -0.33, 1.86), (1.3, -0.33, 1.84), 0.2, 0.14, UP, OLDWOOD)
        for x in (-0.85, 0.8):
            pole(m, rng, (x, -0.52, -0.1), (x, -0.42, 1.8), 0.09, sides=8)
        for k in range(7):
            slat(m, rng, (-1.2 + 0.39 * k, -0.34, 1.9), (-1.2 + 0.39 * k + rng.uniform(-0.04, 0.04), -0.2, 2.34 + rng.uniform(-0.05, 0.05)), 0.33, 0.035, -Y, WOODS)
        rod(m, [(0.8, -0.5, 1.5), (0.8, -0.68, 1.52), (0.8, -0.7, 1.58)], 0.014)
        line(m, [(0.8, -0.66, 1.5), (0.8, -0.67, 1.1)], 0.014)
        for k in range(7):  # onions on their string
            a = k * 2.4
            ball(m, V((0.8 + 0.055 * math.cos(a), -0.68 + 0.05 * math.sin(a), 1.45 - 0.065 * k)), 0.05, C("#7c6848" if k % 3 else "#6c4840"), "gloss_horn", 0.95, 1)
        for x, y in ((-1.1, 0.1), (0.3, 0.3), (1.0, 0.0)):
            rootlet(m, rng, (x, y - 0.1, 2.42), (0.2, -1, 0.1), 0.85, 0.028, 2, grav=1.0)
    elif v == 1:
        cx, hw, z0, z1 = 0.1, 0.52, 0.84, 1.62
        bm = cellar_bm(rng)
        cut = _bm_box((hw, 0.42, (z1 - z0) / 2), 0)
        bmesh.ops.translate(cut, verts=cut.verts, vec=(cx, -0.1, (z0 + z1) / 2))
        cellar_skin(m, rng, minus(bm, cut), lambda p: 0.55 * (abs(p.x - cx) < hw + 0.02 and z0 - 0.02 < p.z < z1 + 0.02 and p.y > -0.15))
        courses(m, rng, -1.5, 1.5, 7, None, lambda x, z, w: abs(x - cx) < hw + w * 0.6 and z0 < z < z1)
        for s in (-1, 1):  # dressed sides, sill and lintel
            for j in range(3):
                hewn(m, rng, (cx + s * (hw + 0.1), -0.27, z0 + 0.13 + 0.262 * j), (0.13, 0.16, 0.13), rot(z=rng.uniform(-0.05, 0.05)), stone_col(rng, "#c4c0b4", 0.2, 0.2), 0.03)
        slab(m, rng, (cx, -0.2, z0 - 0.02), (hw + 0.2, 0.27, 0.05), ID, "#c0baa8", 1.0)
        slat(m, rng, (cx - hw - 0.3, -0.27, z1 + 0.06), (cx + hw + 0.3, -0.27, z1 + 0.08), 0.28, 0.16, UP, OLDWOOD)
        for x, h in ((-0.28, 0.13), (-0.16, 0.07), (0.45, 0.1)):
            flame(m, rng, (x, -0.28, z0 + 0.03), h, 0.024, h > 0.08)
        lathe(m, (0.12, -0.2, z0 + 0.03), [(0, 0), (0.09, 0.0), (0.14, 0.05), (0.13, 0.05), (0.08, 0.02), (0, 0.02)], lambda co, n: C("#7c7466"), "detail", n=10)  # a bowl, a bit of bread, a doll of straw
        ball(m, V((0.12, -0.2, z0 + 0.07)), 0.06, C("#74604a"), "detail", 0.6, 1)
        dc = lambda co, n: mulc(C("#8c8268"), 0.8 + 0.4 * NO(co, 20))  # noqa: E731
        lathe(m, (0.3, -0.12, z0 + 0.03), [(0.075, 0), (0.03, 0.15), (0.05, 0.2), (0.02, 0.255), (0.045, 0.3), (0.03, 0.36), (0, 0.37)], dc, "detail", n=8)
        slat(m, rng, (0.18, -0.12, z0 + 0.22), (0.42, -0.12, z0 + 0.22), 0.03, 0.03, UP, "#8c8268", "detail")
        ribbon(m, rng, (0.27, -0.15, z0 + 0.26), 0.14, 0.03, "#6e3a34", 1.0)
        for x in (-1.0, 1.05):
            rootlet(m, rng, (x, -0.1, 2.42), (0.2, -1, 0.1), 0.9, 0.028, 2, grav=1.0)
    else:
        fr = lambda x, z: 0.42 * math.exp(-((x - 0.25) / 0.6) ** 2) * smooth01(1.5 - abs(z - 0.9))  # noqa: E731
        cellar_skin(m, rng, cellar_bm(rng, front=fr, top=lambda x: 1 - 0.16 * math.exp(-((x - 0.25) / 0.5) ** 2)))
        courses(m, rng, -1.5, 1.5, 6, None, lambda x, z, w: abs(x - 0.25) < 0.45 + 0.2 * math.sin(z * 5) + 0.25 * (z > 0.9) and z > 0.0 and abs(x) + w < 1.45)
        for k in range(9):
            hewn(m, rng, (rng.uniform(-0.6, 1.1), -0.95 + rng.uniform(-0.3, 0.2), 0.08), (rng.uniform(0.13, 0.25), 0.14, 0.11), rot(rng.uniform(-0.5, 0.5), 0.2, rng.uniform(0, 3)), stone_col(rng, "#ccc6b8", 0.2), 0.05, 0.03)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
        for q in bm.verts:
            k = 1 + 0.4 * NO(q.co, 1.8, 3.3)
            q.co = V((0.25 + q.co.x * 0.95 * k, -0.6 + q.co.y * 0.6 * k, max(-0.05, q.co.z * 0.42 * k)))
        skin(m, bm, lambda c, n: "pit_earth", lambda p, n, mt: mulc(C(EARTH), 0.8 + 0.3 * n.z), 1.6)
        for k in range(8):
            z = 1.0 + 0.16 * k
            rootlet(m, rng, (0.25 + 0.35 * math.sin(k * 2.4), -0.5 + 0.03 * k, z), (math.sin(k * 2.4) * 0.8, -1, 0.35), rng.uniform(1.0, 1.7), rng.uniform(0.045, 0.085), 2, grav=0.9, segs=7)
        pole(m, rng, (-0.75, -1.05, 0), (-0.45, -0.42, 1.72), 0.07)
        slat(m, rng, (-1.05, -0.42, 1.72), (0.0, -0.52, 1.78), 0.22, 0.05, Y, WOODS)
    return m


def gen_cellar_arch(rng, v):
    """1 an arch of rough voussoirs between two rooms; 2 a timbered doorway, its door hanging from one hinge."""
    m = M()
    hw, h = (0.72, 2.0) if v == 0 else (0.68, 1.92)
    bm = minus(cellar_bm(rng, k=0.7), bore(rng, hw, h, -2, 2, wob=0.03, square=v == 1))
    cellar_skin(m, rng, bm, lambda p: 0.5 * smooth01((p.y + 0.1) / 0.5) if abs(p.x) < hw * 1.05 and p.z < h * 1.03 else 0)
    if v == 0:
        rise = h - hw * 0.95
        inside = lambda x, z, w: (abs(x) - w * 0.65 < hw + 0.2 and z < rise) or (z >= rise and math.hypot(max(0, abs(x) - w * 0.5), (z - rise) / 0.95) < hw + 0.26)  # noqa: E731
        courses(m, rng, -1.5, 1.5, 7, None, lambda x, z, w: inside(x, z, w) or z < rise + 0.2, wide=(0.28, 0.5))
        for x0, x1 in ((-1.5, -hw - 0.2), (hw + 0.2, 1.5)):
            courses(m, rng, x0, x1, 5, None, None, wide=(0.28, 0.6))
        for y in (-0.27, 0.98):
            for s in (-1, 1):
                z = 0.0
                j = 0
                while z < rise - 0.05:
                    q = min(0.29, rise - z)
                    hewn(m, rng, (s * (hw + 0.11), y, z + q / 2), (0.15 + 0.05 * (j % 2), 0.2, q / 2 + 0.004), rot(z=rng.uniform(-0.04, 0.04)), stone_col(rng, "#c8c4b8", 0.3, 0.4), 0.035)
                    z += q
                    j += 1
            for k in range(9):
                a = (k + 0.5) / 9 * math.pi
                r_ = hw + 0.14 + (0.04 if k == 4 else 0)
                hewn(m, rng, (math.cos(a) * r_, y - (0.03 if k == 4 else 0), rise + math.sin(a) * r_ * 0.97), (0.17 + (0.05 if k == 4 else 0), 0.2, 0.125), rot(y=-a), stone_col(rng, "#c8c4b8", 0.3, 0), 0.035, 0.022)
        for s in (-1, 1):  # reveal
            for j in range(4):
                hewn(m, rng, (s * (hw + 0.1), 0.36, 0.15 + COURSE * j), (0.13, 0.5, COURSE / 2 + 0.004), ID, stone_col(rng, "#a8a498", 0.2), 0.03)
        for k in range(3):
            q = -0.55 + 0.5 * k
            rootlet(m, rng, (q, -0.25, 2.38), (0.2, -1, 0.0), 0.8, 0.025, 2, grav=1.2)
        web(m, rng, (0.38, -0.12, 1.72), 0.62, (0, -1, 0.1), (-0.7, 0, 0.7))
    else:
        for x0, x1 in ((-1.5, -hw - 0.08), (hw + 0.08, 1.5)):
            courses(m, rng, x0, x1, 6, None, None, wide=(0.28, 0.6))
        for y in (-0.32, 1.0):
            for s in (-1, 1):
                pole(m, rng, (s * (hw + 0.04), y, -0.1), (s * (hw + 0.02), y, 2.0), 0.12, sides=9)
            pole(m, rng, (-1.15, y, 2.08), (1.15, y, 2.06), 0.14, sides=9)
        for k in range(6):
            slat(m, rng, (-1.0 + 0.4 * k, -0.36, 2.25), (-1.0 + 0.4 * k, 1.02, 2.26), 0.36, 0.05, UP, OLDWOOD)
        s = M()
        for k in range(5):
            if k != 3:
                slat(s, rng, (0.13 + 0.245 * k, 0, 0.0), (0.13 + 0.245 * k, 0, 1.78 - 0.04 * (k % 2)), 0.235, 0.045, Y, WOODS)
            else:
                slat(s, rng, (0.13 + 0.245 * k, 0, 0.75), (0.13 + 0.245 * k, 0, 1.76), 0.235, 0.045, Y, WOODS)
        for z in (0.3, 1.45):
            slat(s, rng, (0.02, -0.045, z), (1.2, -0.045, z), 0.14, 0.04, Y, OLDWOOD)
        slat(s, rng, (0.06, -0.045, 0.36), (1.14, -0.045, 1.4), 0.12, 0.04, Y, OLDWOOD)
        slat(s, rng, (0.0, -0.075, 1.45), (0.55, -0.075, 1.45), 0.055, 0.012, Y, IRONC, "metal_rust")
        for k in range(4):  # scratches low down on the inside
            slat(s, rng, (0.45 + 0.05 * k, -0.026, 0.55), (0.52 + 0.05 * k, -0.026, 0.95 + 0.05 * (k % 2)), 0.012, 0.006, Y, "#c8bca4", "detail")
        into(m, s, (-hw - 0.02, -0.46, 0.04), rot(0.05, 0.09, -1.15))
        rootlet(m, rng, (0.6, -0.2, 2.4), (0.2, -1, 0.0), 1.1, 0.035, 2, grav=1.0)
    return m


def gen_cellar_stairs(rng, v):
    """The way up: worn stones between two walls, at the top the hatch standing open on the grass."""
    m = M()
    hw, n, run, rise = 0.68, 10, 0.31, 0.245
    ye = -0.2 + n * run
    sd = rng.uniform(0, 50)
    for s in (-1, 1):
        rows = []
        ys = [-0.24 + (ye + 0.75) * k / 10 for k in range(11)]
        for y in ys:
            sec = [(hw + 0.05, -0.12), (hw + 0.05, 1.0), (hw + 0.05, 2.0), (hw + 0.1, 2.44), (1.1, 2.52), (1.42, 2.5), (1.5, 2.3), (1.5, 1.2), (1.5, -0.12)]
            rows.append([V((x * s, y + (0.06 * NO((x, y, z), 2, sd) if 0 < y < ye else 0), z + (0.08 * NO((x, y, 1), 1.6, sd) if z > 2.4 and x < 1.4 else 0))) for x, z in sec])
        bm = sweep(rows, True, True)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        skin(m, bm, lambda c, nn: "pit_turf" if nn.z > 0.5 and c.y > 1.7 else "pit_earth", lambda p, nn, mt: turf(p, nn, sd, 0.9) if mt == "pit_turf" else mulc(mixc(C("#40362c"), C(EARTH), smooth01(p.z / 1.8)), 0.95 + 0.5 * NO(p, 3, sd)), 1.6, 32)
        x0, x1 = (-1.5, -hw) if s < 0 else (hw, 1.5)
        courses(m, rng, x0, x1, 7, wide=(0.3, 0.5))
        q = rot(z=math.pi / 2)  # stones along the side of the steps
        for j in range(8):
            y = -0.12
            while y < ye:
                w = rng.uniform(0.35, 0.65)
                z = COURSE * (j + 0.5)
                if z > (y + w + 0.2) / run * rise - 0.35:
                    hewn(m, rng, (s * (hw + 0.04), y + w / 2, z), (w / 2 + 0.004, 0.1, COURSE / 2 + 0.005), q @ rot(z=rng.uniform(-0.04, 0.04)), stone_col(rng, "#c4beb0", 0.3, 0.3), 0.0, 0.025)
                y += w
    for k in range(n):
        y, z = -0.2 + run * k, rise * (k + 1)
        dip = 0.02 * math.sin(k * 2.1)
        slab(m, rng, (rng.uniform(-0.02, 0.02), y + run / 2 + 0.03, z - 0.125), (hw + 0.04, run / 2 + 0.05, 0.12), rot(dip, dip, rng.uniform(-0.02, 0.02)), "#b4aea0", 0.62 + 0.04 * k, 0.035, 0.35, 0.02)
    quad(m, [(-1.5, ye + 0.42, 2.44), (1.5, ye + 0.42, 2.44), (1.5, ye + 0.42, 0), (-1.5, ye + 0.42, 0)], Y, "#3c3228", "pit_earth")
    quad(m, [(-hw - 0.1, ye - 0.05, 2.43), (hw + 0.1, ye - 0.05, 2.43), (hw + 0.1, ye + 0.45, 2.45), (-hw - 0.1, ye + 0.45, 2.45)], UP, "#7c8a5c", "pit_turf")
    for s in (-1, 1):  # frame of the hatch, leaves thrown back
        slat(m, rng, (s * (hw + 0.08), 0.95, 2.52), (s * (hw + 0.08), ye + 0.1, 2.54), 0.16, 0.12, UP, OLDWOOD)
    slat(m, rng, (-hw - 0.15, 0.9, 2.53), (hw + 0.15, 0.9, 2.53), 0.18, 0.13, UP, OLDWOOD)
    t = M()
    for k in range(5):
        slat(t, rng, (0.0, 0.17 + 0.4 * k, 0), (1.15, 0.17 + 0.4 * k, 0), 0.385, 0.045, UP, WOODS)
    for x in (0.2, 0.95):
        slat(t, rng, (x, 0.02, 0.045), (x, 1.95, 0.045), 0.13, 0.04, UP, OLDWOOD)
    into(m, t, (hw + 0.16, 1.05, 2.58), rot(y=-1.25))
    rod(m, [(-hw + 0.02, 0.5, 1.75), (-hw + 0.06, 0.5, 1.75)], 0.02)
    sagline(m, (-hw + 0.08, 0.1, 1.15), (-hw + 0.08, ye - 0.3, 2.95), 0.022, 0.12)  # the rope one holds on to
    for y, z in ((0.1, 1.15), (ye - 0.3, 2.95)):
        rod(m, [(-hw - 0.05, y, z), (-hw + 0.1, y, z)], 0.018)
    pole(m, rng, (-hw - 0.08, ye - 0.3, 2.4), (-hw - 0.08, ye - 0.3, 3.05), 0.05)
    lamp(m, rng, (hw - 0.1, -0.5, 1.75), 1.05)
    rod(m, [(hw + 0.1, -0.3, 2.02), (hw - 0.1, -0.5, 2.05), (hw - 0.1, -0.5, 2.0)], 0.013)
    for k in range(16):
        s = rng.choice([-1, 1])
        tuft(m, rng, (s * rng.uniform(0.95, 1.42), rng.uniform(1.8, ye + 0.3), 2.46), rng.uniform(0.3, 0.55), 2)
    for k in range(5):
        tuft(m, rng, (rng.uniform(-0.6, 0.6), ye + 0.25, 2.42), 0.45, 2)
    return m


def shelfframe(m, rng, w, d, zs, h, gone=()):
    for x in (-w / 2, w / 2) + ((0,) if w > 2 else ()):
        for y in (-d / 2, d / 2):
            slat(m, rng, (x, y, 0), (x + rng.uniform(-0.02, 0.02), y, h), 0.09, 0.08, Y, OLDWOOD)
    for j, z in enumerate(zs):
        if j in gone:
            continue
        for q in (-1, 1):
            slat(m, rng, (-w / 2 - 0.05, q * d / 4, z), (w / 2 + 0.05, q * d / 4, z + rng.uniform(-0.015, 0.015)), d / 2 - 0.01, 0.04, UP, WOODS)
        for x in (-w / 2, w / 2):
            slat(m, rng, (x, -d / 2, z - 0.045), (x, d / 2, z - 0.045), 0.05, 0.05, UP, OLDWOOD)


GLASS = ("#344030", "#44342c", "#544a36", "#343c44", "#4a2e32", "#5c5c42")


def gen_cellar_shelf(rng, v):
    """1 the preserves, labelled in a careful hand; 2 bins of turnips and apples that have begun to grow in the dark; 3 the shelf that came down."""
    m = M()
    if v == 0:
        shelfframe(m, rng, 2.2, 0.5, (0.22, 0.72, 1.2, 1.66), 1.95)
        for j, z in enumerate((0.22, 0.72, 1.2, 1.66)):
            x = -0.98
            while x < 1.0:
                k = rng.random()
                big = j == 0
                r, h = (rng.uniform(0.1, 0.13), rng.uniform(0.26, 0.36)) if big else (rng.uniform(0.055, 0.08), rng.uniform(0.15, 0.25))
                if k < 0.88:
                    jar(m, rng, (x + r, rng.uniform(-0.12, 0.0), z + 0.02), h, r, "#7c7060" if big else rng.choice(GLASS), rng.choice([0, 0, 1]), "detail" if big else "gloss_wet", n=8)
                    if not big and k < 0.4:
                        slat(m, rng, (x + r - 0.03, -0.02 - r - 0.055, z + h * 0.4), (x + r + 0.03, -0.02 - r - 0.055, z + h * 0.4), 0.05, 0.004, Y, "#c8bea4", "detail") if False else None
                x += 2 * r + rng.uniform(0.015, 0.07)
        for x, z in ((0.62, 1.7), ):
            lathe(m, (x, 0.05, z), [(0, 0), (0.15, 0.0), (0.165, 0.05), (0.15, 0.1), (0, 0.105)], lambda co, n: mulc(C("#a49a78"), 0.8 + 0.3 * NO(co, 8)), "detail", n=12)
        slat(m, rng, (-1.2, -0.28, 1.95), (1.2, -0.28, 1.95), 0.09, 0.035, Y, OLDWOOD)
        for x in (-0.75, -0.55, 0.85):  # plaited garlic and herbs
            line(m, [(x, -0.31, 1.95), (x, -0.32, 1.45)], 0.014)
            for k in range(6):
                ball(m, V((x + 0.035 * (-1) ** k, -0.34, 1.82 - 0.07 * k)), 0.036, C("#b4ac98"), "detail", 0.9, 1)
        for k in range(3):
            curtain(m, rng, (0.0 + 0.2 * k, -0.32, 1.95), -Y, 0.42, "plant_leaves", leafc("gloom", rng), 0.6)
        web(m, rng, (0.93, -0.27, 1.45), 0.5, -Y, (0.7, 0, 0.7))
        flame(m, rng, (-0.35, -0.17, 1.22), 0.09)
    elif v == 1:
        w, d = 2.1, 0.75
        for x in (-w / 2, 0.0, w / 2):
            slat(m, rng, (x, d / 2, 0), (x, d / 2, 1.5), 0.1, 0.08, Y, OLDWOOD)
            slat(m, rng, (x, -d / 2, 0), (x, -d / 2, 1.05), 0.1, 0.08, Y, OLDWOOD)
        for j, (z, h) in enumerate(((0.12, 0.38), (0.72, 0.3))):
            yb = -d / 2 + 0.12 * j
            for k in range(3):
                slat(m, rng, (-w / 2, yb + 0.14 + 0.24 * k, z + 0.05 * k), (w / 2, yb + 0.14 + 0.24 * k, z + 0.05 * k), 0.235, 0.035, UP, WOODS)
            for q in range(2):
                slat(m, rng, (-w / 2 - 0.05, yb, z + 0.07 + 0.15 * q), (w / 2 + 0.05, yb, z + 0.07 + 0.15 * q + rng.uniform(-0.01, 0.01)), 0.14, 0.035, Y, WOODS)
                slat(m, rng, (-w / 2 - 0.05, d / 2, z + 0.12 + 0.17 * q), (w / 2 + 0.05, d / 2, z + 0.12 + 0.17 * q), 0.15, 0.03, Y, WOODS)
            for x in (-w / 2, 0, w / 2):
                slat(m, rng, (x, yb, z + 0.12), (x, d / 2, z + 0.2), 0.26, 0.03, X, WOODS)
            for side in (-1, 1):
                kind = (j + (side > 0)) % 2
                quad(m, [(side * 0.52 - 0.49, yb + 0.03, z + 0.2), (side * 0.52 + 0.49, yb + 0.03, z + 0.2), (side * 0.52 + 0.49, d / 2, z + 0.3), (side * 0.52 - 0.49, d / 2, z + 0.3)], UP, "#2c241c")
                for k in range(24):
                    i, l_ = k % 6, k // 6
                    x, y = side * 0.52 - 0.4 + 0.16 * i + 0.07 * (l_ % 2), yb + 0.13 + 0.155 * l_
                    zz = z + 0.24 + 0.03 * l_ + rng.uniform(-0.01, 0.03)
                    if x > side * 0.52 + 0.46 or y > d / 2 - 0.04:
                        continue
                    if kind:
                        ball(m, V((x, y, zz)), rng.uniform(0.055, 0.07), mulc(C(rng.choice(["#666c4a", "#645440", "#6a4a40"])), rng.uniform(0.6, 1)), "gloss_horn", 0.92, 1)
                    else:
                        turnip(m, rng, (x, y, zz), rng.uniform(0.065, 0.085), rng.choice(["#8c7080", "#9c8c88"]), 0.22 if (k * 7 + j) % 8 == 0 else 0)
        slat(m, rng, (-w / 2 - 0.1, d / 2, 1.42), (w / 2 + 0.1, d / 2, 1.44), 0.2, 0.04, Y, WOODS)
        slat(m, rng, (-w / 2 - 0.08, 0.2, 1.52), (w / 2 + 0.08, 0.2, 1.5), 0.42, 0.04, UP, WOODS)
        for x, h in ((-0.7, 0.3), (-0.42, 0.24)):
            jar(m, rng, (x, 0.2, 1.53), h, 0.11, "#7c7060", 0, "detail")
        gourd(m, rng, (0.45, 0.2, 1.54), 0.17, "#8c9c94")
        basket(m, rng, (1.35, -0.45, 0), 0.24, 0.26)
        for k in range(7):
            a = k * 0.9
            turnip(m, rng, V((1.35, -0.45, 0.26)) + flat(a) * 0.12 * (k > 0), 0.07, "#8c7080", 0.2 if k == 2 else 0)
        for k in range(3):
            ball(m, V((0.4 + 0.3 * k, -0.62 - 0.1 * (k % 2), 0.055)), 0.06, C("#6c5838"), "gloss_horn", 0.92, 1)
    else:
        for x, lean_ in ((-1.0, 0.28), (0.95, -0.05)):
            for y in (-0.24, 0.24):
                slat(m, rng, (x, y, 0), (x + lean_, y - 0.05, 1.85), 0.09, 0.08, Y, OLDWOOD)
        for z0, z1 in ((0.2, 0.22), (1.62, 1.58)):
            for q in (-1, 1):
                slat(m, rng, (-1.05 + 0.15 * z0, q * 0.125 - 0.03, z0), (1.0, q * 0.125 - 0.03, z1), 0.24, 0.04, UP, WOODS)
        for q in (-1, 1):  # the two in the middle have slid down
            slat(m, rng, (-0.85, q * 0.125, 1.15), (0.55, q * 0.125 - 0.25, 0.27), 0.24, 0.04, UP, WOODS)
        slat(m, rng, (-0.7, -0.5, 0.05), (0.6, -0.85, 0.32), 0.24, 0.04, UP, WOODS)
        water(m, rng, (0.45, -0.8, 0.012), 0.6, 0.35, "#2c1c18", "#3c2820", 16, 0.3)
        for k in range(13):
            jar(m, rng, (rng.uniform(-0.3, 1.2), rng.uniform(-1.15, -0.45), 0.075), rng.uniform(0.16, 0.24), rng.uniform(0.06, 0.08), rng.choice(GLASS), rng.choice([0, 1, 2]), tilt=rot(z=rng.uniform(0, 6)) @ rot(x=1.5))
        for k in range(16):  # sherds
            a, p = rng.uniform(0, 6), V((rng.uniform(-0.2, 1.2), rng.uniform(-1.25, -0.5), 0.02))
            quad(m, [p, p + flat(a) * 0.08, p + flat(a + 1.1) * 0.06 + UP * 0.04], UP, rng.choice(GLASS), "gloss_wet")
        for k in range(5):
            jar(m, rng, (-0.65 + 0.32 * k + rng.uniform(-0.04, 0.04), -0.02, 1.64 - 0.005 * k), rng.uniform(0.16, 0.24), 0.07, rng.choice(GLASS), 0)
        for k in range(4):
            jar(m, rng, (-0.7 + 0.24 * k, 0.02, 0.23), 0.3, 0.1, "#7c7060", 0, "detail")
        for k in range(7):  # pale caps on the wet wood
            x = -0.5 + 0.13 * k
            z = 1.17 - (x + 0.85) * 0.63
            h = rng.uniform(0.06, 0.13)
            p = V((x, -0.12 + 0.05 * (k % 3), z))
            tube(m, [p - UP * 0.02, p + UP * h], [0.008, 0.007], "detail", sides=4, colfn=plain("#c4c0ac"))
            lathe(m, p + UP * (h - 0.015), [(0.035, 0), (0.028, 0.02), (0, 0.032)], lambda co, n: C("#b4b09c"), "detail", n=7)
        web(m, rng, (0.7, -0.2, 1.3), 0.7, (0.2, -1, 0), (0.7, 0, 0.7))
        web(m, rng, (-0.35, -0.2, 0.55), 0.55, (0, -1, 0.2), (-0.7, 0, -0.7))
    return m


def basket(m, rng, at, r=0.24, h=0.24):
    col = lambda co, n: mulc(C("#a09080"), 0.35 if (co - V(at)).xy.length < r * 0.72 + 0.1 * (co.z - V(at).z) else 0.75 + 0.25 * min(1, (co.z - V(at).z) / h))  # noqa: E731
    lathe(m, at, [(0, 0), (r * 0.78, 0), (r, h), (r * 0.92, h), (r * 0.72, 0.03), (0, 0.03)], col, "wicker", n=12, bump=0.03)
    tube(m, [V(at) + flat(k * math.tau / 12) * r * 0.97 + UP * h for k in range(13)], [0.018] * 13, "wicker", sides=5, colfn=plain("#8c8070"))


def gen_cellar_roots(rng, v):
    """1 a beam the roots have come over like hair; 2 the great root through the floor of the room, a chair caught in it; 3 creepers over the floor, closing on a lantern still alight."""
    m = M()
    if v == 0:
        for x in (-1.25, 1.2):
            pole(m, rng, (x, 0, -0.15), (x + 0.03, 0.02, 2.25), 0.11, sides=8)
        pole(m, rng, (-1.55, 0.02, 2.36), (1.5, 0.0, 2.32), 0.15, sides=9)
        for x, s in ((-1.22, 1), (1.2, -1)):
            pole(m, rng, (x, 0.0, 1.7), (x + s * 0.5, 0.0, 2.25), 0.06, sides=6)
        for k in range(4):  # over the beam, across it
            x = -0.9 + 0.6 * k
            tube(m, [V((x - 0.1, 0.75, 1.9 - 0.2 * (k % 2))), V((x, 0.35, 2.42)), V((x + 0.05, 0.0, 2.54)), V((x + 0.1, -0.22, 2.36)), V((x + 0.12, -0.26, 1.9))], [0.03, 0.06, 0.07, 0.06, 0.04], "bark_dead", sides=7, colfn=plain("#6c5e50"))
        for k in range(17):
            x = -1.1 + 0.135 * k + rng.uniform(-0.05, 0.05)
            ln = 0.9 + 0.9 * abs(math.sin(k * 1.3))
            rootlet(m, rng, (x, -0.13 + 0.06 * (k % 3), 2.32), (rng.uniform(-0.15, 0.15), -0.12, -1), ln, rng.uniform(0.018, 0.045), 2 if k % 3 else 1, grav=1.6, sides=5, segs=6)
        for k in range(5):  # dead leaves and lichen
            curtain(m, rng, (rng.uniform(-1.0, 1.0), -0.16, 2.3), -Y, rng.uniform(0.6, 0.95), "deadtwig", leafc("dead_dark", rng), 0.7)
        lump(m, rng, (-0.4, 0.1, 2.52), UP, 0.17, "pit_earth", lambda co, n: C(EARTH_TOP), sub=2)
        lump(m, rng, (0.5, 0.05, 2.5), UP, 0.2, "pit_earth", lambda co, n: C(EARTH_TOP), sub=2)
        for k in range(6):
            lump(m, rng, (rng.uniform(-0.9, 0.9), rng.uniform(-0.35, 0.3), 0.0), UP, rng.uniform(0.06, 0.14), "pit_earth", lambda co, n: C(EARTH), sub=1)
    elif v == 1:
        sd = rng.uniform(0, 50)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
        for q in bm.verts:
            k = 1 + 0.35 * NO(q.co, 1.8, sd)
            q.co = V((q.co.x * 1.05 * k, 0.1 + q.co.y * 0.95 * k, max(-0.06, q.co.z * 0.42 * k)))
        skin(m, bm, lambda c, n: "pit_earth", lambda p, n, mt: mulc(C(EARTH), 0.75 + 0.35 * n.z + 0.3 * NO(p, 3)), 1.6)
        core = [(0.1, 0.35, 0.0), (0.0, 0.3, 0.6), (-0.12, 0.2, 1.15), (0.02, 0.22, 1.7), (0.25, 0.4, 2.2), (0.3, 0.6, 2.6)]
        fl = lambda i, th: 1 + 0.16 * math.cos(3 * th + i * 0.7) + 0.08 * math.cos(5 * th - i)  # noqa: E731
        tube(m, [V(p) for p in core], [0.42, 0.27, 0.21, 0.19, 0.22, 0.27], "bark_oak", sides=14, colfn=lambda f, th, co: mulc(C("#7c6e60"), 0.7 + 0.3 * f + 0.2 * math.cos(3 * th)), rfn=fl, cap1="broken", rng=rng)
        for k in range(9):
            a = k * math.tau / 9 + rng.uniform(-0.2, 0.2)
            z = 0.55 + 0.12 * (k % 4)
            b = flat(a) * rng.uniform(1.25, 1.75)
            pts = curve(rng, V((0.0, 0.3, z)) + flat(a) * 0.12, V((b.x, b.y + 0.2, 0.0)), 0.35, 7, 0.07, flat(a, 0.4))
            tube(m, pts, taper(len(pts), rng.uniform(0.08, 0.13), 0.02), "bark_oak", sides=7, colfn=lambda f, th, co: mulc(C("#74665a"), 0.8 + 0.25 * f))
        o, r = V((0.9, -0.88, 0.58)), rot(-0.25, 0.3, -0.35)  # the chair
        c_ = M()
        for x in (-0.2, 0.2):
            for y in (-0.19, 0.19):
                slat(c_, rng, (x, y, -0.45), (x, y, 0.55 if y > 0 else 0.0), 0.045, 0.045, Y, WOODS)
        for k in range(3):
            slat(c_, rng, (-0.23, -0.15 + 0.15 * k, 0.02), (0.23, -0.15 + 0.15 * k, 0.02), 0.14, 0.03, UP, WOODS)
        for z in (0.25, 0.48):
            slat(c_, rng, (-0.22, 0.19, z), (0.22, 0.19, z), 0.09, 0.025, Y, WOODS)
        for z in (-0.2,):
            for y in (-0.19, 0.19):
                slat(c_, rng, (-0.2, y, z), (0.2, y, z), 0.035, 0.03, Y, OLDWOOD)
        into(m, c_, o, r)
        for pts in ([(0.05, 0.1, 1.2), (0.35, -0.45, 1.3), (0.8, -0.95, 0.95), (1.1, -0.95, 0.5), (0.8, -0.5, 0.4)], [(0.0, 0.05, 0.75), (0.3, -0.75, 0.78), (0.65, -1.05, 0.62), (1.05, -0.95, 0.3), (1.3, -0.6, 0.0)]):
            tube(m, [V(p) for p in pts], [0.075, 0.06, 0.05, 0.035, 0.015], "bark_oak", sides=7, colfn=plain("#74665a"))
        for k in range(7):
            p, d = point_on([V(p) for p in core], rng.uniform(0.35, 0.95))
            a = rng.uniform(0, 6.28)
            rootlet(m, rng, p + flat(a) * 0.15, flat(a, 0.2), rng.uniform(0.7, 1.2), 0.03, 2, grav=1.1, sides=5)
    else:
        lamp(m, rng, (0.25, -0.15, 0.2), 1.35)
        starts = [(-1.6, 0.9, 0.1), (-1.7, 0.0, 0.08), (-1.2, 1.3, 0.1), (0.3, 1.5, 0.12), (1.4, 1.2, 0.1), (1.7, 0.2, 0.06), (-1.3, -0.8, 0.05)]
        for k, p in enumerate(starts):
            p = V(p)
            e = V((0.25, -0.15, 0)) + (p - V((0.25, -0.15, 0))).normalized().cross(UP) * 0.24
            pts = [p]
            n_ = 8
            side = (e - p).cross(UP).normalized()
            for i in range(1, n_ + 1):
                t = i / n_
                pts.append(p.lerp(e, t) + side * 0.16 * math.sin(t * 7 + k) * (1 - t * 0.5) + UP * (0.06 + 0.07 * math.sin(t * 9 + k * 2) ** 2))
            if k in (1, 3, 5):  # these have already reached it
                a0 = math.atan2(e.y + 0.15, e.x - 0.25)
                pts += [V((0.25, -0.15, 0.1 + 0.06 * j)) + flat(a0 + 0.55 * j) * (0.21 - 0.004 * j) for j in range(1, 6)]
            pts[0] = pts[0] - UP * 0.22
            r0 = [0.11, 0.07, 0.06, 0.12, 0.08, 0.06, 0.05][k]
            tube(m, pts, taper(len(pts), r0, 0.012), "bark_dead", sides=7, colfn=lambda f, th, co: mulc(C("#786a5c"), 0.75 + 0.3 * f))
            for q in range(3):
                b, d = point_on(pts[:n_ + 1], rng.uniform(0.15, 0.8))
                rootlet(m, rng, b, d + side * rng.choice([-1, 1]) * 0.9, rng.uniform(0.4, 0.8), r0 * 0.4, 2, grav=0.6, sides=4, segs=5)
        for k in range(8):
            a = rng.uniform(0, 6)
            hewn(m, rng, flat(a) * rng.uniform(0.7, 1.5) + UP * 0.02, (0.2, 0.15, 0.045), rot(rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), a), stone_col(rng, "#b4b0a4", 0.2), 0.03)
    return m


def cask(m, rng, at, r=0.34, h=0.85, axis=Y, tap=True, burst=False):
    at, axis = V(at), V(axis).normalized()
    s = M()
    n = 16
    prof = [(0.8, 0.0), (0.93, 0.25), (1.0, 0.5), (0.93, 0.75), (0.8, 1.0)]
    tone = [rng.uniform(0.7, 1.05) for _ in range(n)]
    for k in range(n):
        if burst and k in (2, 3, 4, 5):
            continue
        a0, a1 = (k + 0.03) * math.tau / n, (k + 0.97) * math.tau / n
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            q = [flat(a0) * r * r0 + UP * h * z0, flat(a1) * r * r0 + UP * h * z0, flat(a1) * r * r1 + UP * h * z1, flat(a0) * r * r1 + UP * h * z1]
            c = mulc(C(WOODS), tone[k])
            s.face([s.v(p) for p in q], [(k * 0.1, z0 * 0.5), (k * 0.1 + 0.08, z0 * 0.5), (k * 0.1 + 0.08, z1 * 0.5), (k * 0.1, z1 * 0.5)], [mulc(c, 0.8), mulc(c, 0.8), c, c], "planks", [flat((a0 + a1) / 2)] * 4)
            if burst:
                s.face([s.v(p * 1.0 - flat((a0 + a1) / 2) * 0.02) for p in q[::-1]], [(0, 0), (0.08, 0), (0.08, 0.2), (0, 0.2)], [mulc(c, 0.3)] * 4, "planks", [-flat((a0 + a1) / 2)] * 4)
    for z, u in ((0.04, -UP), (0.96, UP)):
        if burst and z > 0.5:
            continue
        for k in range(4):
            x0, x1 = -0.78 + 0.39 * k, -0.78 + 0.39 * (k + 1) - 0.015
            f = lambda x: math.sqrt(max(0, 0.8 ** 2 - x * x))  # noqa: E731
            q = [V((x0 * r, -f(x0) * r, h * z)), V((x1 * r, -f(x1) * r, h * z)), V((x1 * r, f(x1) * r, h * z)), V((x0 * r, f(x0) * r, h * z))]
            c = mulc(C(WOODS), rng.uniform(0.55, 0.85))
            if u.z < 0:
                q = q[::-1]
            s.face([s.v(p) for p in q], [(p.x + 0.5, p.y * 0.6 + k * 0.3) for p in q], [c] * 4, "planks", [u] * 4)
    for z in (0.07, 0.3, 0.7, 0.93):
        q = r * (0.8 + 0.2 * math.sin(math.pi * z) ** 0.9)
        if burst and z > 0.5:
            continue
        lathe(s, UP * h * z, [(q, -0.022), (q + 0.012, -0.022), (q + 0.012, 0.022), (q, 0.022)], ironc, "metal_rust", n=n)
    rq = axis.to_track_quat("Z", "Y").to_matrix()
    into(m, s, at - axis * h / 2, rq)
    if tap:
        p = at - axis * h * 0.46 - UP * r * 0.55
        rod(m, [p, p - axis * 0.15], 0.022, 6)
        rod(m, [p - axis * 0.11 + UP * 0.07, p - axis * 0.11 - UP * 0.05], 0.016, 5)


def gen_cellar_casks(rng, v):
    """1 three on their stillage, a cup under the dripping tap; 2 the pile that broke: one burst, hoops on the floor, the cider dried black."""
    m = M()
    if v == 0:
        for y in (-0.25, 0.28):
            slat(m, rng, (-1.35, y, 0.24), (1.35, y, 0.24), 0.14, 0.14, UP, OLDWOOD)
            for x in (-1.2, 0, 1.2):
                slat(m, rng, (x, y, 0), (x, y, 0.2), 0.16, 0.14, Y, OLDWOOD)
        for k, x in enumerate((-0.86, 0.0, 0.84)):
            cask(m, rng, (x, 0, 0.66), [0.36, 0.36, 0.33][k], 0.92, V((0.02 * k, 1, 0.02)))
            for s in (-1, 1):
                slat(m, rng, (x + s * 0.2, -0.3, 0.33), (x + s * 0.2, 0.33, 0.33), 0.1, 0.08, UP, OLDWOOD)
        jar(m, rng, (0.0, -0.6, 0.0), 0.12, 0.055, "#7c7466", 2, "detail")
        water(m, rng, (0.02, -0.68, 0.012), 0.42, 0.26, "#1c1410", "#2c2018", 14, 0.3)
        flame(m, rng, (-0.86, -0.1, 1.02), 0.09)
        cap(m, rng, (0.05, 0.0, 1.02))
        for k in range(3):
            slat(m, rng, (0.68 + 0.07 * k, -0.445, 0.72), (0.69 + 0.07 * k, -0.445, 0.86), 0.012, 0.008, Y, "#c8c4b4", "detail")
        web(m, rng, (-0.43, -0.2, 0.88), 0.5, (0, -1, 0.3), (0.05, 0, 1))
    else:
        cask(m, rng, (-0.78, 0.1, 0.36), 0.36, 0.92, V((0.04, 1, 0)), False)
        cask(m, rng, (0.0, 0.05, 0.36), 0.36, 0.92, V((-0.06, 1, 0)), False)
        cask(m, rng, (-0.4, 0.12, 1.0), 0.35, 0.92, V((0.1, 1, 0.03)), False)
        cask(m, rng, (0.95, -0.35, 0.33), 0.35, 0.9, V((1, 0.45, 0.02)), False, True)
        slat(m, rng, (0.34, -0.4, 0.08), (0.36, 0.45, 0.08), 0.12, 0.14, UP, OLDWOOD)
        water(m, rng, (1.0, -0.75, 0.012), 0.95, 0.5, "#181210", "#2a1e18", 18, 0.3)
        for k in range(5):
            a = rng.uniform(-0.6, 0.6)
            p = V((rng.uniform(0.7, 1.9), rng.uniform(-1.2, -0.7), 0.03))
            slat(m, rng, p - flat(a) * 0.42, p + flat(a) * 0.42 + UP * 0.02, 0.12, 0.025, UP, WOODS)
        for c, r, t in (((1.75, 0.15, 0.03), 0.34, rot(0.08, 0, 0)), ((1.5, -0.3, 0.05), 0.3, rot(0.1, 0.12, 0))):
            rod(m, [V(c) + t @ (flat(a) * r) for a in [k * math.tau / 16 for k in range(17)]], 0.014, 4)
        FF.axe(m, rng, (1.9, -0.95, 0.04), (-1, 0.15, 0.02), (0, 0, 1))
        web(m, rng, (0.08, -0.3, 0.88), 0.62, (0, -1, 0.3), (-0.5, 0, 0.8))
    return m


def bundle(m, rng, at, ln, r, axis=UP, tint="#a8a89c"):
    """Something wound in web."""
    at, axis, sd = V(at), V(axis).normalized(), rng.uniform(0, 50)
    c = C(tint)
    lathe(m, at, [(0, 0), (r * 0.45, ln * 0.06), (r * 0.95, ln * 0.25), (r, ln * 0.45), (r * 0.7, ln * 0.62), (r * 0.8, ln * 0.76), (r * 0.5, ln * 0.94), (0, ln)], lambda co, n: mulc(c, 0.62 + 0.3 * abs(math.sin((co - at).dot(axis) * 55 + 3 * NO(co, 6, sd))) + 0.2 * NO(co, 5, sd)), "homespun", n=11, axis=axis, bump=0.14, seed=sd)


def gen_cellar_webs(rng, v):
    """1 webs across a frame of old posts, a small bundle hung in them; 2 a funnel web over a heap of baskets, a boot at its mouth."""
    m = M()
    if v == 0:
        a, b = V((-1.05, 0.1, 0)), V((1.0, -0.05, 0))
        pole(m, rng, a - UP * 0.15, a + V((0.06, 0, 2.2)), 0.09, sides=7)
        pole(m, rng, b - UP * 0.15, b + V((-0.12, 0, 1.75)), 0.085, sides=7)
        pole(m, rng, a + V((0.05, 0, 2.12)), b + V((0.1, 0, 1.78)), 0.075, sides=7, segs=3)
        for p, s, n, u in (((-0.45, 0.02, 1.45), 1.3, (0.05, -1, 0.1), (-0.1, 0, 1)), ((0.5, -0.02, 1.15), 1.1, (-0.1, -1, 0.05), (0.3, 0, 1)), ((-0.6, 0.0, 0.65), 0.85, (0.2, -1, 0.1), (-0.7, 0, 0.7)), ((0.05, -0.12, 1.75), 0.7, (0, -0.6, 0.8), (0, 0.8, 0.6))):
            web(m, rng, p, s, n, u)
        for k in range(16):
            p, q = (a + UP * rng.uniform(0.3, 2.05), b + UP * rng.uniform(0.2, 1.7)) if k % 2 else ((a if k % 4 else b) + UP * rng.uniform(0.8, 1.9), V((rng.uniform(-0.9, 0.9), rng.uniform(-0.5, 0.4), 0.0)))
            thread(m, p, q, 0.08)
        thread(m, (0.1, -0.05, 1.9), (0.12, -0.08, 1.42), 0, 0.009)
        bundle(m, rng, (0.12, -0.08, 0.92), 0.52, 0.11)
        thread(m, (-0.55, -0.05, 2.0), (-0.52, -0.1, 1.72), 0, 0.007)
        bundle(m, rng, (-0.52, -0.1, 1.5), 0.23, 0.055)
        tube(m, [V((-0.52, -0.13, 1.56)), V((-0.5, -0.22, 1.47)), V((-0.47, -0.26, 1.36))], [0.02, 0.028, 0.004], "detail", sides=5, colfn=plain("#1c1c20"))  # a black feather
    else:
        basket(m, rng, (-0.45, 0.35, 0), 0.32, 0.36)
        s = M()
        basket(s, rng, (0, 0, 0), 0.3, 0.34)
        into(m, s, (0.45, 0.35, 0.28), rot(1.4, 0, 0.5))
        s = M()
        basket(s, rng, (0, 0, 0), 0.27, 0.3)
        into(m, s, (-0.1, 0.55, 0.62), rot(0.5, 0.35, 0))
        slat(m, rng, (-0.95, 0.75, 0), (-0.75, 0.55, 1.25), 0.2, 0.035, Y, WOODS)
        slat(m, rng, (0.85, 0.75, 0), (0.6, 0.6, 1.05), 0.18, 0.035, Y, WOODS)
        c0, n_, sd = V((0.0, 0.0, 0.32)), 22, rng.uniform(0, 50)
        rows = []
        for t, r_, y in ((0, 0.12, 0.34), (0.2, 0.14, 0.12), (0.45, 0.2, -0.08), (0.75, 0.3, -0.2), (1, 0.42, -0.27)):  # the funnel
            rows.append([c0 + V((math.cos(a) * r_ * (1.05 + 0.13 * math.cos(a * 5 + sd) * t), y - 0.35 * t * (math.sin(a) < 0) * abs(math.sin(a)), max(-0.31, math.sin(a) * r_ * (0.85 + 0.15 * math.cos(a * 7) * t)))) for a in [k * math.tau / n_ for k in range(n_ + 1)]])
        w_ = C("#5c5f58")
        sheet(m, rows, "detail", lambda p, t: mulc(w_, (0.25 + 0.75 * smooth01(t * 1.6)) * (0.8 + 0.25 * abs(math.sin(math.atan2(p.z - 0.32, p.x) * 11)))), 0.8, outward=lambda p: V((-p.x * 0.6, -1, 0.35 - p.z)), back=mulc(w_, 0.6), skip=lambda i, j: j == 3)
        for k in range(9):  # beyond the throat it is only threads
            a = k * math.tau / 9 + 0.2
            d_ = V((math.cos(a), 0, math.sin(a) * 0.85))
            p = c0 + d_ * 0.66 + V((0, -0.32 if math.sin(a) < 0 else -0.16, 0))
            p.z = max(0.09, p.z)
            web(m, rng, p, 0.72, -Y * (0.35 if p.z < 0.2 else 0.9) - d_ * 0.35 + UP * (0.9 if p.z < 0.2 else 0.1), d_ + V((0.01, -0.2, 0)), "#9c9f96")
        lathe(m, c0 + Y * 0.33, [(0.135, 0), (0, 0.01)], lambda co, n: C("#060606"), "detail", n=12, axis=-Y)
        for k in range(14):
            a = k * math.tau / 14
            p = c0 + V((math.cos(a) * 0.32, -0.2, math.sin(a) * 0.28))
            p.z = max(0.02, p.z)
            q = p + V((math.cos(a) * 0.85, -0.35 if math.sin(a) < 0.1 else 0.55, 0.3))
            thread(m, p, V((q.x, q.y, 0.0 if math.sin(a) < 0.1 else q.z)), 0.02)
        for p, s, n in (((-0.75, 0.25, 0.75), 0.75, (-0.4, -1, 0.4)), ((0.65, 0.35, 0.72), 0.65, (0.4, -1, 0.4)), ((0.0, 0.45, 1.05), 0.6, (0, -0.8, 0.6))):
            web(m, rng, p, s, n, (p[0], 0, 0.8))
        boot(m, rng, (0.38, -0.62, 0.0), 0.7, True)
        for k in range(3):
            bundle(m, rng, (-0.55 + 0.2 * k, -0.55 - 0.1 * (k % 2), 0.05), 0.2, 0.05, (1, 0.4 * k, 0.1))
        bone_stick(m, rng, V((-0.15, -0.82, 0.03)), V((0.12, -0.74, 0.03)), 0.014)
    return m


def gen_cellar_eggs(rng, v):
    """Egg sacs in a nest of old sacking under a web. One has opened. In one something gives a little light."""
    m = M()
    sd = rng.uniform(0, 50)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
    for q in bm.verts:
        a = math.atan2(q.co.y, q.co.x)
        r = q.co.xy.length
        k = 1 + 0.16 * math.sin(a * 5 + sd) + 0.2 * NO(q.co, 2, sd)
        q.co = V((q.co.x * 0.98 * k, q.co.y * 0.85 * k, max(-0.03, q.co.z * 0.4 * k - 0.24 * math.exp(-(r / 0.45) ** 2) * (q.co.z > 0))))
    tree = skin(m, bm, lambda c, n: "homespun", lambda p, n, mt: mulc(C("#847a68"), 0.6 + 0.4 * n.z + 0.45 * NO(p, 5, sd)), 0.8, 60)
    spots = [(0.0, 0.05, 0.27), (0.33, 0.12, 0.2), (-0.3, 0.2, 0.22), (-0.22, -0.2, 0.2), (0.16, -0.27, 0.19), (0.12, 0.38, 0.18), (0.45, -0.17, 0.14), (-0.5, -0.05, 0.15), (-0.08, -0.45, 0.12), (0.08, 0.1, 0.17), (-0.15, 0.1, 0.13)]
    for k, (x, y, r) in enumerate(spots):
        z = drop(tree, x, y) + r * 0.62 + (0.42 if k == 9 else 0.36 if k == 10 else 0)
        c = mulc(mixc(C("#8c8870"), C("#747c68"), rng.random()), rng.uniform(0.85, 1.05))
        if k == 4:  # the empty one
            lathe(m, (x, y, z - r * 0.7), [(0, 0), (r * 0.7, r * 0.15), (r, r * 0.7), (r * 0.92, r * 1.15), (r * 0.8, r * 1.1), (r * 0.6, r * 0.4), (0, r * 0.25)], lambda co, n: mulc(c, 0.3 if (co - V((x, y, 0))).xy.length < r * 0.83 and n.z > 0 else 0.95), "gloss_wet", n=12, bump=0.12, seed=sd)
            for q in range(5):
                a = q * 1.25 + 0.4
                p = V((x, y, z + r * 0.42)) + flat(a) * r * 0.93
                quad(m, [p - flat(a + 1.57) * 0.05, p + flat(a + 1.57) * 0.05, p + flat(a) * 0.06 + UP * 0.07], flat(a, 0.3), mulc(c, 0.9), "gloss_wet")
                quad(m, [p + flat(a + 1.57) * 0.05, p - flat(a + 1.57) * 0.05, p + flat(a) * 0.06 + UP * 0.07], -flat(a, 0.3), mulc(c, 0.5), "gloss_wet")
            continue
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
        for q in bm.verts:
            q.co = V((x, y, z)) + V((q.co.x, q.co.y, q.co.z * 1.12)) * (1 + 0.1 * NO(q.co, 9, sd + k))
        skin(m, bm, lambda q, n: "gloss_wet", lambda p, n, mt: mulc(c, 0.4 + 0.6 * (0.5 + 0.5 * n.z) + 0.45 * NO(p, 11, sd)), 0.6, 80)
        if k == 1:
            for q in range(4):  # veins where the light comes through
                a = 4.4 + 0.42 * q
                w = [V((x, y, z)) + V((math.cos(a + 0.15 * math.sin(i * 1.9 + q)) * math.cos(e), math.sin(a + 0.15 * math.sin(i * 1.9 + q)) * math.cos(e), math.sin(e) * 1.12)) * r * 1.02 for i, e in enumerate((-0.3, 0.05, 0.4, 0.75))]
                tube(m, w, [0.003, 0.009, 0.009, 0.003], "glow_wisp", sides=4, colfn=plain("#cfe8c4"))
    for k in range(18):
        a = k * math.tau / 18 + rng.uniform(-0.1, 0.1)
        s = rng.choice(spots[:9])
        thread(m, V((s[0], s[1], 0.3 + s[2])), flat(a) * rng.uniform(1.05, 1.4) + UP * 0.01, 0.06, 0.005)
    for p, s, n in (((-0.55, 0.45, 0.45), 0.85, (-0.5, -0.4, 0.8)), ((0.6, 0.35, 0.42), 0.75, (0.6, -0.4, 0.7)), ((0.05, -0.62, 0.25), 0.65, (0, -0.7, 0.7))):
        web(m, rng, p, s, n)
    bundle(m, rng, (0.7, -0.55, 0.05), 0.3, 0.07, (1, 0.5, 0.05))
    return m


def gen_cellar_lamp(rng, v):
    """A lantern on a forked post stuck in a tub of stones, a stool with candle ends, and the flint laid ready for the next one down."""
    m = M()
    cask_ = [(0, 0), (0.22, 0.0), (0.25, 0.3), (0.225, 0.3), (0.2, 0.22), (0, 0.22)]
    lathe(m, (0, 0, 0), cask_, lambda co, n: mulc(C(WOODS), 0.45 if co.xy.length < 0.23 and n.z > 0.3 else (0.6 + 0.4 * min(1, co.z / 0.25)) * (0.7 + 0.3 * (math.sin(math.atan2(co.y, co.x) * 13) > -0.8))), "planks", n=14)
    for z in (0.06, 0.23):
        lathe(m, (0, 0, z), [(0.225 + 0.09 * z, -0.02), (0.24 + 0.09 * z, -0.02), (0.24 + 0.09 * z, 0.02), (0.225 + 0.09 * z, 0.02)], ironc, "metal_rust", n=14)
    for k in range(6):
        hewn(m, rng, flat(k * 1.05) * 0.13 + UP * 0.25, (0.075, 0.06, 0.05), rot(rng.uniform(-0.3, 0.3), 0, k), stone_col(rng, "#ccc6b8", 0.2, 0.2), 0.02)
    pts = [V((0, 0, 0.1)), V((0.02, 0, 0.7)), V((-0.03, 0.01, 1.25)), V((0.03, 0, 1.65)), V((0.15, -0.03, 1.92)), V((0.34, -0.06, 2.0)), V((0.47, -0.08, 1.93))]
    limb(m, rng, pts, 0.055, 0.025, "bark_thorn", "#8a8078", 8)
    limb(m, rng, [pts[3], pts[3] + V((-0.12, 0.02, 0.2)), pts[3] + V((-0.16, 0.03, 0.42))], 0.035, 0.018, "bark_thorn", "#8a8078", 6)
    line(m, [(0.42, -0.075, 1.97), (0.42, -0.075, 1.86)], 0.01)
    lamp(m, rng, (0.42, -0.075, 1.56), 1.3)
    for k, (z, a) in enumerate(((0.8, 4.5), (1.12, 4.9))):  # wax grown down the post from candles stuck on nails
        p = V((0.0, -0.05, z))
        rod(m, [p, p - Y * 0.07], 0.01, 4)
        flame(m, rng, p - Y * 0.06, 0.07, 0.02, k == 1)
        tube(m, [p - Y * 0.055, p - Y * 0.03 - UP * 0.08, p - Y * 0.02 - UP * 0.2], [0.03, 0.02, 0.005], "detail", sides=5, colfn=plain("#b0a890"))
    for x, y in ((0.52, -0.1), (0.78, -0.12), (0.64, 0.14)):
        pole(m, rng, (x * 1.0 + (x - 0.65) * 0.3, y * 1.4, 0), (x, y, 0.36), 0.024, sides=5)
    lathe(m, (0.65, -0.03, 0.35), [(0, 0), (0.2, 0), (0.205, 0.035), (0, 0.045)], lambda co, n: mulc(C(WOODS), 0.85), "planks", n=12)
    for k in range(4):
        flame(m, rng, (0.55 + 0.07 * k, -0.08 + 0.06 * (k % 2), 0.39), [0.03, 0.06, 0.02, 0.045][k], 0.019, k == 1)
    lump(m, rng, (0.72, 0.07, 0.4), UP, 0.035, "granite", lambda co, n: C("#8c8c88"), sub=1)
    web(m, rng, (0.2, -0.02, 1.72), 0.34, (0, -1, 0), (0.5, 0, 0.8))
    return m


SETS = [("peat_bank", gen_peat_bank, 3), ("peat_stack", gen_peat_stack, 3), ("peat_hut", gen_peat_hut, 1), ("peat_tools", gen_peat_tools, 1),
        ("clay_pit", gen_clay_pit, 1), ("clay_kiln", gen_clay_kiln, 1), ("clay_bricks", gen_clay_bricks, 3), ("clay_shed", gen_clay_shed, 1),
        ("quarry_face", gen_quarry_face, 3), ("quarry_crane", gen_quarry_crane, 1), ("quarry_blocks", gen_quarry_blocks, 3), ("quarry_cart", gen_quarry_cart, 2), ("quarry_adit", gen_quarry_adit, 2),
        ("quarry_props", gen_quarry_props, 2), ("quarry_rails", gen_quarry_rails, 3), ("quarry_tools", gen_quarry_tools, 2), ("quarry_lamp", gen_quarry_lamp, 2), ("quarry_heap", gen_quarry_heap, 3), ("quarry_shed", gen_quarry_shed, 1),
        ("cellar_mouth", gen_cellar_mouth, 1), ("cellar_wall", gen_cellar_wall, 3), ("cellar_arch", gen_cellar_arch, 2), ("cellar_stairs", gen_cellar_stairs, 1), ("cellar_shelf", gen_cellar_shelf, 3),
        ("cellar_roots", gen_cellar_roots, 3), ("cellar_casks", gen_cellar_casks, 2), ("cellar_webs", gen_cellar_webs, 2), ("cellar_eggs", gen_cellar_eggs, 1), ("cellar_lamp", gen_cellar_lamp, 1)]
SETS = [(a, few(b), *c) for a, b, *c in SETS]

if __name__ == "__main__":
    paint_textures() if "textures" in sys.argv else P.run(SETS)

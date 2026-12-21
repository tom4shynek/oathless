"""Things to gather in the Wildwood: 7 minerals to mine and 12 plants to pick (what the minerals drop: items3d.py).
Built from the kit's own parts (broken granite of the boulders, painted leaf cards), so they sit in the
same forest. Run headless:
  Blender -b --factory-startup --python tools/blender/resources3d.py -- [textures] [only=coal,moonflower]
-> assets/source_models/wildwood/<family>_<nn>.gltf (+ catalog.json: "ore", "herb")
Materials with "glow", "metal" or "gloss" in the name keep their own shading in the game (ForestScatter)."""
import glob
import math
import os
import random
import sys
import zlib

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wildwood as W  # noqa: E402
import wildwood_tex as T  # noqa: E402
from wildwood import M, C, UP, mixc, mulc, tube, path, rand_unit, leafc, box_uv, smooth01  # noqa: E402

KIT = W.OUT

# name: (texture, cut-out cards?, metallic, roughness, glow colour, glow strength)
OWN = {
    "foliage_herbs": ("herbs", True, 0.0, 0.85, None, 0),
    "gloss_flint": ("detail", False, 0.0, 0.32, None, 0),
    "gloss_coal": ("detail", False, 0.0, 0.36, None, 0),
    "gloss_berry": ("detail", False, 0.0, 0.25, None, 0),
    "metal_copper": ("detail", False, 0.75, 0.42, None, 0),
    "metal_iron": ("detail", False, 0.7, 0.45, None, 0),
    "glow_crystal": ("detail", False, 0.0, 0.14, "#3444d0", 0.16),
    "glow_rune": ("detail", False, 0.0, 0.6, "#2cc8a8", 1.1),
    "glow_cap": ("detail", False, 0.0, 0.45, "#22d0b8", 1.3),
    "glow_captop": ("detail", False, 0.0, 0.4, "#0c9c94", 0.22),
    "glow_moon": ("herbs", True, 0.0, 0.7, "#8ea2e8", 0.3),
    "glow_spirit": ("herbs", True, 0.0, 0.6, "#3c9cf0", 0.8),
    "glow_gold": ("detail", False, 0.0, 0.5, "#ffa838", 1.4),
}


def material(name, _kit=W.material):
    if name not in OWN:
        return _kit(name)
    if name in W._mats:
        return W._mats[name]
    tex, cards, metal, rough, glow, power = OWN[name]
    W.MATERIALS[name] = (tex, cards)
    mat = _kit(name)
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    if glow:
        bsdf.inputs["Emission Color"].default_value = (*C(glow), 1)
        bsdf.inputs["Emission Strength"].default_value = power
    return mat


W.material = material


# ================================================================ painted leaves and petals

CELL, GRID = 256, 4
CELLS = ["broad", "lobed", "heart", "jagged", "lance", "thorny", "frost", "petal", "strap", "ragged", "blossom", "bell", "feather"]


def blade_cell(rng, width, tone, ribs=7, jag=0.0, teeth=16, vein=0.22, rim=None, streak=0.0):
    """One leaf or petal filling the cell: base bottom centre, tip on top. width(u) = half width 0..1."""
    n = CELL
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    u = np.clip((n - 5 - y) / (n - 10), 0, 1)
    v = (x - n / 2 + 0.5) / (n / 2 - 5)
    half = width(u)
    if jag:
        half = half * (1 - jag * ((u * teeth) % 1.0))
    a = np.clip((half - np.abs(v)) * n / 2, 0, 1) * ((n - 5 - y) >= 0)
    rel = np.clip(np.abs(v) / (half + 1e-3), 0, 1)
    shade = 0.82 + 0.18 * (1 - rel ** 2) - 0.08 * (v > 0)
    rib = np.clip(1 - np.abs(v) * n / 2 / (3.2 - 2 * u), 0, 1)
    if ribs:
        w = ((u - np.abs(v) * 0.55) * ribs) % 1.0
        rib = np.maximum(rib, np.clip(1 - np.abs(w - 0.5) * 22, 0, 1) * 0.6 * (1 - rel * 0.5))
    if streak:
        shade *= 1 - streak * (0.5 + 0.5 * np.sin(v / (half + 0.05) * 16 + 3 * u))
    mottled = T.fbm(n, n, 5, rng, octaves=4)
    col = T.rgb(tone) * (shade * (1 - vein * rib) * (0.84 + 0.28 * mottled))[..., None]
    if rim:
        col = T.lerp(col, T.rgb(rim), T.smooth(0.45, 1.0, rel) * 0.85)
    return np.dstack([np.clip(col, 0, 1), a]).astype(np.float32)


def lobed_cell(rng):
    """Round leaf cut into deep fingers."""
    c = T.Canvas(CELL, CELL)
    for k, a in enumerate((-2.9, -0.24, -2.45, -0.7, -2.0, -1.14, -1.57)):
        ln = (88, 88, 112, 112, 124, 124, 138)[k]
        c.leaf(128, 142, a, ln, 92, T.rgb("#c6d8a4") * rng.uniform(0.92, 1), rng, vein=0.35, tip=0.4, fold=0.1)
    c.stroke([(128, 252), (128, 138)], 4, 3, T.rgb("#a8745c"))
    return c.image()


def blossom_cell(rng):
    """A whole small five-petalled flower seen from above."""
    c = T.Canvas(CELL, CELL)
    for k in range(5):
        a = k * math.tau / 5 - math.pi / 2
        c.leaf(128, 128, a, 116, 108, T.rgb("#f6f2ec") * rng.uniform(0.94, 1), rng, vein=0.08, tip=0.15, light=0.2, fold=0.06)
    c.disc(128, 128, 17, 17, T.rgb("#b8b060"))
    for k in range(13):
        a = rng.uniform(0, math.tau)
        r = rng.uniform(20, 42)
        c.stroke([(128, 128), (128 + math.cos(a) * r, 128 + math.sin(a) * r)], 1.2, 1, T.rgb("#d8cc9a"))
        c.disc(128 + math.cos(a) * r, 128 + math.sin(a) * r, 4.5, 4.5, T.rgb("#d8a038"))
    return c.image()


def frost_cell(rng):
    """Narrow fern frond, ice white towards the tips of its leaflets."""
    c = T.Canvas(CELL, CELL)
    for j in range(15):
        t = j / 15
        y = 248 - t * 232
        ln = (math.sin(math.pi * (0.16 + 0.84 * t)) ** 0.8) * 92 + 5
        for s in (-1, 1):
            a = -math.pi / 2 + s * (1.2 - 0.45 * t)
            for f in np.linspace(0, 0.88, 7):
                tone = T.lerp(T.rgb("#7c9c98"), T.rgb("#f4fbff"), float(f) ** 0.8 * 0.9 + 0.1 * t)
                lw = (1 - f) * 13 + 5
                for q in (-1, 1):
                    c.leaf(128 + math.cos(a) * ln * f, y + math.sin(a) * ln * f, a + q * 0.8, lw, lw * 0.6, tone, rng,
                           vein=0.1, fold=0.12)
            c.stroke([(128, y), (128 + math.cos(a) * ln, y + math.sin(a) * ln)], 1.4, 0.7, T.rgb("#d4e6e8"))
    c.stroke([(128, 254), (128, 14)], 3, 1, T.rgb("#7c9890"))
    return c.image()


def make_atlas():
    s = lambda u: np.clip(np.sin(np.pi * np.clip(u, 0, 1)), 0, 1)
    sm = T.smooth
    makers = {
        "broad": lambda r: blade_cell(r, lambda u: 0.72 * s(u ** 0.8) ** 0.75 + 0.035 * (u < 0.1), "#c4dc9a", 7, vein=0.34),
        "lobed": lobed_cell,
        "heart": lambda r: blade_cell(r, lambda u: 0.95 * sm(0.0, 0.16, u) * (1 - u ** 1.5) ** 0.8, "#bcd2a0", 5, vein=0.3),
        "jagged": lambda r: blade_cell(r, lambda u: 0.66 * s(u ** 0.75) ** 0.8 + 0.03, "#bcd49a", 8, jag=0.2, teeth=13, vein=0.36),
        "lance": lambda r: blade_cell(r, lambda u: 0.34 * s(u ** 0.7) ** 0.8 + 0.02, "#c0d69c", 0, vein=0.35),
        "thorny": lambda r: blade_cell(r, lambda u: 0.78 * s(u ** 0.7) ** 0.7 + 0.04, "#b8c8a0", 7, jag=0.72, teeth=7, vein=0.4),
        "frost": frost_cell,
        "petal": lambda r: blade_cell(r, lambda u: 0.8 * sm(-0.12, 0.6, u) * np.clip(1 - u ** 5, 0, 1) ** 0.5, "#f4f0ee", 0, vein=0.1, streak=0.1),
        "strap": lambda r: blade_cell(r, lambda u: 0.42 * sm(-0.3, 0.4, u) * np.clip(1 - u ** 3, 0, 1) ** 0.6, "#f4f0ea", 0, vein=0.14, streak=0.16),
        "ragged": lambda r: blade_cell(r, lambda u: 0.82 * sm(-0.1, 0.55, u) * np.clip(1 - u ** 4, 0, 1) ** 0.5
                                       * (0.9 + 0.1 * np.sin(u * 41) * u), "#f0e8dc", 9, vein=0.2, streak=0.12, rim="#c89a5c"),
        "blossom": blossom_cell,
        "bell": lambda r: blade_cell(r, lambda u: 0.55 * sm(-0.5, 0.3, u) * np.clip(1 - u ** 6, 0, 1) ** 0.8, "#f0ecf4", 0, vein=0.25, streak=0.2),
    }
    import items3d  # the feather is an item, painted there
    makers["feather"] = items3d.feather_cell
    n = CELL * GRID
    atlas = np.zeros((n, n, 4), np.float32)
    for k, name in enumerate(CELLS):
        cx, cy = k % GRID, k // GRID
        img = T.bleed(makers[name](np.random.default_rng(zlib.crc32(("herb-" + name).encode()))), 4)
        atlas[cy * CELL:(cy + 1) * CELL, cx * CELL:(cx + 1) * CELL] = img
    W.save_png(os.path.join(KIT, "textures", "herbs.png"), atlas)


def cell_uv(name, inset=2):
    k = CELLS.index(name)
    n = CELL * GRID
    cx, cy = k % GRID, k // GRID
    return ((cx * CELL + inset) / n, 1 - ((cy + 1) * CELL - inset) / n, ((cx + 1) * CELL - inset) / n, 1 - (cy * CELL + inset) / n)


def blade(m, base, d, face, length, width, cell, col, tip=None, bend=0.0, fold=0.25, segs=3, mat="foliage_herbs", light=0.5):
    """A bent, folded leaf or petal. face = the way its upper side looks; bend > 0 droops away from it (radians)."""
    d = Vector(d).normalized()
    side = d.cross(Vector(face))
    side = (side if side.length > 0.02 else d.orthogonal()).normalized()
    u0, v0, u1, v1 = cell_uv(cell)
    tip = tip or col
    p = Vector(base)
    rows = []
    for i in range(segs + 1):
        t = i / segs
        n = side.cross(d).normalized()
        lift = n * width * 0.5 * fold
        nn = (n * (1 - light) + UP * light).normalized()
        c = mixc(mulc(col, 0.62), tip, smooth01(t * 1.3))
        rows.append([(m.v(p + side * width * 0.5 * s + lift * abs(s)), (u0 + (u1 - u0) * (0.5 + 0.5 * s), v0 + (v1 - v0) * t), c,
                      (nn - side * s * fold * 0.6).normalized()) for s in (-1, 0, 1)])
        p = p + d * length / segs
        d = (Matrix.Rotation(-bend / segs, 3, side) @ d).normalized()
    for a, b in zip(rows, rows[1:]):
        for j in (0, 1):
            q = (a[j], a[j + 1], b[j + 1], b[j])
            m.face(*[[c[k] for c in q] for k in (0, 1, 2)], mat, [c[3] for c in q])


def ring(m, rng, c, axis, n, length, width, rise, cell, col, tip=None, bend=0.3, fold=0.25, mat="foliage_herbs", start=0.0,
         r0=0.0, segs=3, light=0.35):
    """Petals or leaves around an axis. rise: 0 = flat open, 1.5 = closed bud."""
    axis = Vector(axis).normalized()
    s = axis.orthogonal().normalized()
    for k in range(n):
        out = Matrix.Rotation(start + (k + rng.uniform(-0.12, 0.12)) * math.tau / n, 3, axis) @ s
        r = rise + rng.uniform(-0.08, 0.08)
        d = out * math.cos(r) + axis * math.sin(r)
        j = rng.uniform(0.9, 1.08)
        blade(m, Vector(c) + out * r0, d, axis * math.cos(r) - out * math.sin(r), length * j, width * j, cell,
              mulc(col, rng.uniform(0.88, 1.05)), mulc(tip or col, rng.uniform(0.92, 1.05)), bend, fold, segs, mat, light)


def ball(m, c, r, col, mat="detail", squash=1.0, sub=2, top=None):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    bmesh.ops.scale(bm, verts=bm.verts, vec=(1, 1, squash))
    bmesh.ops.translate(bm, verts=bm.verts, vec=c)
    bm.normal_update()
    m.add_bm(bm, mat, lambda f, l: (l.vert.co.x * 4, l.vert.co.z * 4),
             lambda co, n: mixc(mulc(col, 0.5), top or col, 0.5 + 0.5 * n.z))
    bm.free()


def stem(m, rng, base, lean, h, r, col, tip=None, segs=4, wobble=0.06, up=0.0, gravity=0.0, sides=5):
    pts = path(base, lean, h, segs, rng, wobble=wobble, up=up, gravity=gravity)
    k = len(pts) - 1
    tube(m, pts, [r * (1 - 0.55 * i / k) for i in range(k + 1)], "detail", sides=sides,
         colfn=lambda f, th, co: mixc(mulc(col, 0.6), tip or col, f))
    return pts


def around(rng, spread=1.0, up=1.0):
    a = rng.uniform(0, math.tau)
    return Vector((math.cos(a) * spread, math.sin(a) * spread, up)).normalized()


# ================================================================ minerals

def host(m, rng, size, tint="#b4bcc4", moss=0.35, stain=None, cuts=8):
    """The granite lump around a mineral. stain(co, n) -> (colour, 0..1) tints the rock by the ore.
    Returns its faces [(centre, normal, area)], to seat the ore on."""
    bm = W.rock_bm(rng, size, cuts=cuts)
    rock = W.rock_colour(rng, moss, tint)

    def col(co, n):
        c = rock(co, n)
        if stain:
            s, k = stain(co, n)
            c = mixc(c, s, min(0.92, k))
        return c
    m.add_bm(bm, "granite", box_uv(2.2), col, sharp=math.radians(28))
    faces = [(f.calc_center_median(), f.normal.copy(), f.calc_area()) for f in bm.faces]
    bm.free()
    return faces


def seats(rng, faces, n, gap, want):
    """Up to n faces above the ground, weighted by want(centre, normal), at least gap apart."""
    pool = [(f, max(0.0, want(f[0], f[1])) * f[2]) for f in faces if f[0].z > 0.06 and f[1].z > -0.25]
    out = []
    for _ in range(n * 12):
        f = rng.choices([p[0] for p in pool], [p[1] + 1e-9 for p in pool])[0]
        if all((f[0] - o[0]).length > gap for o in out):
            out.append(f)
            if len(out) == n:
                break
    return out


def lump(m, rng, at, n, size, mat, colfn, cuts=5, sub=2, sink=0.3, stretch=(1.0, 1.0, 1.0), blocky=False, sharp=20):
    """A broken piece of mineral seated in the rock, its z along n."""
    bm = bmesh.new()
    if blocky:
        bmesh.ops.create_cube(bm, size=1.5)
        for v in bm.verts:
            v.co += rand_unit(rng) * 0.22
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.13, segments=1, affect="EDGES")
    else:
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
        planes = [(rand_unit(rng), rng.uniform(0.35, 0.7)) for _ in range(cuts)]
        seed = rand_unit(rng) * 40
        for v in bm.verts:
            for pn, d in planes:
                k = v.co.dot(pn) - d
                if k > 0:
                    v.co -= pn * k
            v.co *= 1 + 0.3 * noise.noise(v.co * 2.6 + seed)
    rot = Vector(n).to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(rng.uniform(0, math.tau), 4, "Z")
    sc = Matrix.Diagonal((size * stretch[0], size * stretch[1], size * stretch[2], 1))
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(at) + Vector(n) * size * stretch[2] * (0.5 - sink)) @ rot @ sc, verts=bm.verts)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.normal_update()
    m.add_bm(bm, mat, box_uv(0.5), colfn, sharp=math.radians(sharp))
    bm.free()


def chips(m, rng, n, reach, make):
    """Loose pieces on the ground round the rock."""
    for _ in range(n):
        a = rng.uniform(0, math.tau)
        make(Vector((math.cos(a), math.sin(a), 0)) * reach * rng.uniform(0.85, 1.25))


def vein(rng, size):
    """A sloping plane through the rock: 1 on the vein, 0 away from it."""
    n = Vector((rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), 1)).normalized()
    c = Vector((0, 0, size * 0.45))
    seed = Vector((rng.uniform(0, 50), 0, 0))
    return lambda co, w=0.2: max(0.0, 1 - abs((co - c).dot(n) + noise.noise(co * 2 + seed) * 0.22) / (w * size))


def shades(rng, *hexes):
    cols = [C(h) for h in hexes]

    def make(var=0.2):
        c = mulc(rng.choice(cols), rng.uniform(1 - var, 1 + var))
        seed = Vector((rng.uniform(0, 50), 0, 0))
        return lambda co, n: mulc(c, 0.75 + 0.3 * max(0, n.z) + 0.25 * noise.noise(co * 14 + seed))
    return make


def rock_size(rng, s):
    return (s * rng.uniform(1.05, 1.3), s * rng.uniform(0.85, 1.05), s * rng.uniform(0.75, 0.95))


def gen_stone(rng, v):
    """Plain granite, cracked open: pale fresh faces and rubble."""
    m = M()
    s = rng.uniform(0.75, 0.95)
    side = around(rng, 1, 0.5)
    fresh = lambda co, n: (C("#f2eee4"), 0.85 * smooth01((n.dot(side) - 0.45) * 4))
    host(m, rng, rock_size(rng, s), moss=0.6, stain=fresh, cuts=10)
    pale = shades(rng, "#dcd8ce", "#c4c4c0", "#aeb2b4")
    flat = Vector((side.x, side.y, 0)).normalized()
    for k in range(9):
        at = flat * s * rng.uniform(1.0, 1.5) + Vector((rng.gauss(0, 0.3), rng.gauss(0, 0.3), 0)) * s
        lump(m, rng, at, around(rng, 0.4), rng.uniform(0.08, 0.2) * s * 1.2, "granite", pale(), cuts=7, stretch=(1.2, 1, 0.8))
    return m


def flint_nodule(m, rng, at, n, size):
    """Chalk-white rind, broken open: dark glassy shell-shaped faces inside."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
    cuts = [((Vector(n) + rand_unit(rng) * 0.75).normalized(), rng.uniform(0.35, 0.6)) for _ in range(3)]
    seed = Vector((rng.uniform(0, 50), 0, 0))
    inside = {}
    for w in bm.verts:
        w.co *= 1 + 0.25 * noise.noise(w.co * 1.5 + seed)
        for pn, d in cuts:
            k = w.co.dot(pn) - d
            if k > 0:
                flat = w.co - pn * w.co.dot(pn)
                w.co -= pn * (k + 0.12 * (1 - min(1.0, flat.length)) + 0.018 * math.sin(flat.length * 24))
                inside[w.index] = True
    dark = C(rng.choice(["#2c3036", "#38342f", "#23262b"]))
    tr = Matrix.Translation(Vector(at)) @ Matrix.Rotation(rng.uniform(0, 6), 4, n) @ Matrix.Diagonal((size * 1.2, size, size * 0.9, 1))
    bm.verts.index_update()
    open_f = [f for f in bm.faces if all(w.index in inside for w in f.verts)]
    flags = {f.index for f in open_f}
    bmesh.ops.transform(bm, matrix=tr, verts=bm.verts)
    bm.normal_update()
    rind = bm.copy()
    for b, keep, mat, col in ((bm, True, "gloss_flint", lambda co, nn: mulc(dark, 0.8 + 0.9 * max(0, noise.noise(co * 9 + seed)))),
                              (rind, False, "granite", lambda co, nn: mulc(C("#efe9da"), 0.8 + 0.2 * nn.z))):
        b.faces.ensure_lookup_table()
        bmesh.ops.delete(b, geom=[f for f in b.faces if (f.index in flags) != keep], context="FACES")
        m.add_bm(b, mat, box_uv(0.6), col, sharp=math.radians(30) if keep else None)
        b.free()


def gen_flint(rng, v):
    m = M()
    s = rng.uniform(0.6, 0.75)
    faces = host(m, rng, rock_size(rng, s), tint="#d2cfc4", moss=0.6)
    for at, n, _ in seats(rng, faces, 9, s * 0.34, lambda c, n: 0.4 + n.z):
        flint_nodule(m, rng, at, n, s * rng.uniform(0.17, 0.3))
    glass = shades(rng, "#2c3036", "#3a3833")
    chips(m, rng, 7, s * 1.2, lambda at: lump(m, rng, at, around(rng, 0.3), s * 0.13, "gloss_flint", glass(), cuts=8, stretch=(1.5, 0.8, 0.4), sink=0))
    return m


def gen_coal(rng, v):
    m = M()
    s = rng.uniform(0.7, 0.85)
    band = vein(rng, s)
    faces = host(m, rng, rock_size(rng, s), tint="#9aa0a6", moss=0.6, stain=lambda co, n: (C("#1c1c1e"), 0.95 * band(co, 0.6)))
    black = shades(rng, "#2a2b2f", "#1e1f22", "#34353a")
    for at, n, _ in seats(rng, faces, 34, s * 0.13, lambda c, n: band(c, 0.45) ** 1.5):
        lump(m, rng, at, (n + rand_unit(rng) * 0.4).normalized(), s * rng.uniform(0.11, 0.21), "gloss_coal", black(), blocky=True, stretch=(1, 0.8, 0.75))
    chips(m, rng, 9, s * 1.2, lambda at: lump(m, rng, at, around(rng, 0.3), s * rng.uniform(0.06, 0.12), "gloss_coal", black(), blocky=True, sink=0.1))
    return m


def gen_copper(rng, v):
    m = M()
    s = rng.uniform(0.75, 0.9)
    band = vein(rng, s)
    seed = Vector((rng.uniform(0, 50), 0, 0))

    def stain(co, n):
        green = smooth01(noise.noise(co * 3.5 + seed) * 1.8 + 0.45)
        return mixc(C("#8a5234"), C("#4a8676"), green), 0.85 * smooth01(band(co, 0.6) * 1.4)
    faces = host(m, rng, rock_size(rng, s), moss=0.6, stain=stain)
    ore = shades(rng, "#c47446", "#a85a34", "#d88c5c")
    patina = shades(rng, "#4c8c7a", "#3c7466")
    for at, n, _ in seats(rng, faces, 40, s * 0.1, lambda c, n: band(c, 0.4) ** 1.5):
        old = rng.random() < 0.25
        lump(m, rng, at, n, s * rng.uniform(0.07, 0.17), "granite" if old else "metal_copper", patina() if old else ore(), cuts=8, stretch=(1.4, 0.95, 0.75), sink=0.5)
    chips(m, rng, 5, s * 1.2, lambda at: lump(m, rng, at, UP, s * 0.09, "metal_copper", ore(), cuts=6, sink=0.1))
    return m


def gen_iron(rng, v):
    m = M()
    s = rng.uniform(0.8, 0.95)
    band = vein(rng, s)
    seed = Vector((rng.uniform(0, 50), 0, 0))

    def stain(co, n):
        run = smooth01(band(co, 0.9) * 1.2 + noise.noise(Vector((co.x * 5, co.y * 5, co.z)) + seed) * 0.5 - 0.1)
        return mixc(C("#6a3220"), C("#b0683a"), 0.5 + 0.5 * noise.noise(co * 4 + seed)), 0.88 * run
    faces = host(m, rng, rock_size(rng, s), tint="#a2a4a8", moss=0.6, stain=stain, cuts=10)
    steel = shades(rng, "#5c5e64", "#4a4c52", "#6c645e")
    rust = shades(rng, "#9a5430", "#7c3e26")
    for at, n, _ in seats(rng, faces, 40, s * 0.1, lambda c, n: band(c, 0.45) ** 1.5):
        old = rng.random() < 0.35
        lump(m, rng, at, n, s * rng.uniform(0.08, 0.18), "granite" if old else "metal_iron", rust() if old else steel(), cuts=10, stretch=(1.35, 1, 0.75), sink=0.48)
    chips(m, rng, 5, s * 1.2, lambda at: lump(m, rng, at, UP, s * 0.1, "metal_iron", steel(), cuts=9, sink=0.1))
    return m


def crystal(m, rng, at, d, length, r, hue):
    """Six-sided crystal with a slanted point, clear at the tip and dark at the foot."""
    d = Vector(d).normalized()
    s = d.orthogonal().normalized()
    b = d.cross(s)
    turn = rng.uniform(0, math.tau)
    shoulder = length * rng.uniform(0.68, 0.82)
    rim = []
    for k in range(6):
        a = turn + k * math.tau / 6
        o = (s * math.cos(a) + b * math.sin(a)) * r * rng.uniform(0.82, 1.15)
        rim.append((Vector(at) + o * 0.8 - d * r * 0.5, Vector(at) + o + d * (shoulder + rng.uniform(-0.25, 0.25) * r)))
    tip = Vector(at) + d * length + (s * rng.uniform(-0.3, 0.3) + b * rng.uniform(-0.3, 0.3)) * r
    foot, mid, top = mulc(hue, 0.06), mulc(hue, 0.5), mixc(hue, C("#dce6ff"), 0.45)
    for k in range(6):
        (a0, a1), (b0, b1) = rim[k], rim[(k + 1) % 6]
        j = rng.uniform(0.5, 1.2)
        for pts, cols in (((a0, b0, b1, a1), (foot, foot, mid, mid)), ((a1, b1, tip), (mid, mid, top))):
            n = (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized()
            m.face([m.v(p) for p in pts], [(p.x * 2, p.z * 2) for p in pts], [mulc(c, j) for c in cols], "glow_crystal", [n] * len(pts))


HUES = ["#5a68d8", "#7c5cd0", "#4080d0"]


def gen_crystal(rng, v):
    m = M()
    s = rng.uniform(0.55, 0.65)
    hue = C(HUES[v % 3])
    faces = host(m, rng, (s * 1.35, s * 1.15, s * 0.6), tint="#8e949e", moss=0.6)
    top = max(faces, key=lambda f: f[0].z - Vector((f[0].x, f[0].y)).length * 0.6)[0]
    for k in range(9):
        out = around(rng, 1, 0)
        t = k / 8
        crystal(m, rng, top + out * s * 0.35 * t - UP * 0.1, UP + out * (0.1 + 0.75 * t), s * (1.75 - 1.0 * t) * rng.uniform(0.85, 1.1),
                s * (0.2 - 0.1 * t), mulc(hue, rng.uniform(0.85, 1.1)))
    for at, n, _ in seats(rng, faces, 9, s * 0.25, lambda c, n: 0.5 + n.z):
        for j in range(3):
            crystal(m, rng, at + rand_unit(rng) * s * 0.06, n + rand_unit(rng) * 0.6, s * rng.uniform(0.18, 0.42), s * rng.uniform(0.04, 0.075), hue)
    return m


def glyph(m, rng, origin, right, up, n, size, w):
    """Our own invented sign: a stem with a few strokes, sometimes a ring, glowing in a dark groove."""
    lines = [((0, -1), (0, 1))]
    for _ in range(rng.randint(2, 3)):
        y = rng.choice([-0.7, -0.2, 0.3, 0.8])
        x = rng.choice([-0.6, 0.6])
        lines.append(((0, y), (x, y + rng.choice([-0.45, 0.45, 0.0]))))
    if rng.random() < 0.45:
        pts = [(0.42 * math.cos(k * math.tau / 8), 0.42 * math.sin(k * math.tau / 8)) for k in range(9)]
        lines = lines[:1] + list(zip(pts, pts[1:])) + lines[1:2]
    for mat, col, ww, off in (("detail", C("#1c2224"), w * 2.3, 0.006), ("glow_rune", C("#1c6c60"), w, 0.011)):
        for a, b in lines:
            pa, pb = [origin + (right * p[0] + up * p[1]) * size + n * off for p in (a, b)]
            d = (pb - pa).normalized()
            s = n.cross(d) * ww * 0.5
            e = d * ww * 0.5
            m.face([m.v(p) for p in (pa - e + s, pa - e - s, pb + e - s, pb + e + s)], [(0, 0), (1, 0), (1, 1), (0, 1)], [col] * 4, mat, [n] * 4)


def carved(m, rng, size, at, tilt, signs, moss=0.5, cut=0.25, uv=1.6, flat=False):
    """A worked, weathered block with a broken top and a column of signs on two faces."""
    sx, sy, sz = size
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=9, use_grid_fill=True)
    seed = Vector((rng.uniform(0, 50), 0, 0))
    slope = (rng.uniform(-1, 1) * cut, rng.uniform(-1, 1) * cut)
    for v in bm.verts:
        c = v.co
        top = 1 - cut + slope[0] * c.x + slope[1] * c.y + 0.16 * noise.noise(Vector((c.x * 2.2, c.y * 2.2, 0)) + seed)
        z = min(c.z, top)
        taper = 1 - 0.09 * (z + 1)
        corner = max(0.0, abs(c.x) + abs(c.y) - 1.8) + max(0.0, max(abs(c.x), abs(c.y)) + abs(c.z) - 1.85)
        wear = 1 - corner * (0.22 + 0.5 * max(0, noise.noise(c * 2.5 + seed)))
        v.co = Vector((c.x * sx * taper * wear, c.y * sy * taper * wear, (z + 1) * sz))
    tr = Matrix.Translation(at) @ tilt.to_4x4()
    bmesh.ops.transform(bm, matrix=tr, verts=bm.verts)
    bm.normal_update()
    m.add_bm(bm, "granite", box_uv(uv), W.rock_colour(rng, moss, "#a9aca2"), sharp=math.radians(28))
    bm.free()
    for yaw, half, w in ((0, sy, sx), (math.pi / 2, sx, sy)):
        r = tilt @ Matrix.Rotation(yaw, 3, "Z")
        for k in range(signs):
            z = sz * 2 * (0.2 + 0.5 * (k + 0.5) / signs)
            lean = 0.18 * half / (2 * sz)
            n = (r @ Vector((0, -1, lean))).normalized()
            o = Vector(at) + r @ Vector((0, -half * (1 - 0.09 * z / sz), z))
            o = o - n * 0.0045 if flat else o
            glyph(m, rng, o, r @ Vector((1, 0, 0)), n.cross(r @ Vector((1, 0, 0))), n, min(w * 0.4, sz * 0.36 / signs), w * 0.05)


def gen_ancient(rng, v):
    """Fallen piece of something the old people carved."""
    m = M()
    lean = Matrix.Rotation(rng.uniform(0.06, 0.16), 3, around(rng, 1, 0))
    carved(m, rng, (0.36, 0.3, 0.72), Vector((0, 0, -0.14)), lean @ Matrix.Rotation(rng.uniform(-0.3, 0.3), 3, "Z"), 3)
    if v % 2:
        carved(m, rng, (0.26, 0.24, 0.3), Vector((0.75, -0.2, -0.08)), Matrix.Rotation(0.3, 3, "Y") @ Matrix.Rotation(0.8, 3, "Z"), 1, cut=0.35)
    W.add_rock(m, rng, (0.5, 0.42, 0.26), offset=Vector((-0.45, 0.3, 0)), moss=0.7, cuts=6, subdiv=3)
    old = shades(rng, "#a9aca2", "#8f938c")
    chips(m, rng, 7, 0.75, lambda at: lump(m, rng, at, around(rng, 0.3), rng.uniform(0.06, 0.13), "granite", old(), blocky=True, sink=0.15))
    return m


# ---------------------------------------------------------------- what they drop

def drop(fn):
    def make(rng):
        m = M()
        fn(m, rng)
        return m
    return make


def drop_flint(m, rng):
    flint_nodule(m, rng, Vector((-0.02, 0.01, 0.075)), Vector((0.35, -0.75, 0.55)).normalized(), 0.1)
    glass = shades(rng, "#23262b", "#33302c")
    for at, r in (((0.1, -0.07, 0.015), 0.05), ((-0.07, -0.12, 0.012), 0.04), ((0.13, 0.03, 0.01), 0.032)):
        lump(m, rng, Vector(at), around(rng, 0.2), r, "gloss_flint", glass(), cuts=9, stretch=(1.5, 0.85, 0.4), sink=0.2)


def drop_coal(m, rng):
    black = shades(rng, "#1e1f22", "#2a2b2f", "#17181a")
    for k in range(11):
        a = k * 2.4
        t = (k / 10) ** 0.6
        lump(m, rng, Vector((math.cos(a) * 0.11 * t, math.sin(a) * 0.09 * t, 0.075 * (1 - t) + 0.018)), around(rng, 1), rng.uniform(0.03, 0.052) * (1.15 - 0.45 * t),
             "gloss_coal", black(), blocky=k % 2 == 0, cuts=9, sub=1 + k % 2, stretch=(1.15, 0.9, 0.8), sink=0.5)


def drop_ore(mat, hexes, stain):
    def f(m, rng):
        seed = Vector((rng.uniform(0, 50), 0, 0))
        bm = W.rock_bm(rng, (0.15, 0.12, 0.1), cuts=6, roughness=0.05, subdiv=3)
        m.add_bm(bm, "granite", box_uv(0.6), lambda co, n: mixc(C("#b0b0ac"), C(stain), smooth01(noise.noise(co * 14 + seed) * 2 + 0.5)), sharp=0.5)
        faces = [(p.calc_center_median(), p.normal.copy(), p.calc_area()) for p in bm.faces]
        bm.free()
        ore = shades(rng, *hexes)
        for at, n, _ in seats(rng, [(c + UP * 0.07, n, a) for c, n, a in faces], 17, 0.034, lambda c, n: 1):
            lump(m, rng, at - UP * 0.07, n, rng.uniform(0.02, 0.04), mat, ore(), cuts=9, stretch=(1.3, 1, 0.8), sink=0.45)
    return f


def drop_crystal(m, rng):
    for k in range(4):
        crystal(m, rng, Vector((0.02 * k, 0, 0.03)), around(rng, 0.2 + 0.35 * k, 1), 0.24 - 0.04 * k, 0.04 - 0.006 * k, C(HUES[0]))


def drop_ancient(m, rng):
    carved(m, rng, (0.095, 0.06, 0.115), Vector((0, 0, 0)), Matrix.Rotation(0.12, 3, "X") @ Matrix.Rotation(0.1, 3, "Y"), 1, moss=0.45, cut=0.42, uv=0.45, flat=True)
    old = shades(rng, "#a9aca2")
    for at in ((0.14, -0.06, 0.01), (-0.13, -0.07, 0.01)):
        lump(m, rng, Vector(at), UP, 0.035, "granite", old(), cuts=8, sink=0.2)


# ================================================================ plants

def gen_greenleaf(rng, v):
    """Lush rosette of broad, glossy-veined leaves."""
    m = M()
    k = rng.uniform(0.9, 1.1)
    for n, ln, rise, bend, tone in ((7, 0.36, 0.45, 0.9, "#5c8434"), (6, 0.3, 0.85, 0.8, "#70983c"), (4, 0.2, 1.2, 0.4, "#8cb04c")):
        ring(m, rng, (0, 0, 0.01), UP, n, ln * k, ln * k * 0.62, rise, "broad", C(tone), bend=bend, fold=0.3, start=rng.uniform(0, 6), segs=4)
    return m


def gen_bloodroot(rng, v):
    """Blood red flowers over round cut leaves; thick red roots break out of the soil."""
    m = M()
    red = C("#5c1414")
    for k in range(6):
        a = k * math.tau / 6 + rng.uniform(-0.3, 0.3)
        o = Vector((math.cos(a), math.sin(a), 0))
        pts = [o * 0.02 + UP * 0.04, o * 0.09 + UP * 0.05, o * 0.17 + UP * 0.025 + o.cross(UP) * rng.uniform(-0.05, 0.05), o * 0.27 - UP * 0.03]
        tube(m, pts, [0.022, 0.018, 0.013, 0.006], "detail", sides=6, colfn=lambda f, th, co: mixc(C("#6c1c18"), C("#3c1c16"), f))
    for k in range(6):
        p = stem(m, rng, Vector((0, 0, 0)), around(rng, 0.8), rng.uniform(0.14, 0.24), 0.008, C("#8a3a2c"), segs=3)
        out = Vector((p[-1].x, p[-1].y, 0)).normalized()
        blade(m, p[-1] - out * 0.02, (out + UP * 0.25), UP - out * 0.2, 0.24, 0.25, "lobed", C("#6c8a4c"), C("#82a05c"), bend=0.5, fold=0.18)
    for k in range(rng.randint(4, 6)):
        p = stem(m, rng, Vector((rng.gauss(0, 0.04), rng.gauss(0, 0.04), 0)), around(rng, 0.35), rng.uniform(0.28, 0.42), 0.009, red, C("#843028"))
        ax = (p[-1] - p[-2]).normalized() + UP * 0.6
        ring(m, rng, p[-1], ax, 8, 0.1, 0.05, 0.35, "strap", C("#6e0e12"), C("#c42a26"), bend=0.35)
        ring(m, rng, p[-1], ax, 5, 0.07, 0.04, 0.8, "strap", C("#6e0e12"), C("#d23a30"), bend=0.3, start=0.4)
        ball(m, p[-1] + ax.normalized() * 0.012, 0.016, C("#d8a83c"), sub=1)
    return m


def gen_moonflower(rng, v):
    """Arching vine with heart leaves and large pale trumpets that shine faintly."""
    m = M()
    for k in range(5):
        p = stem(m, rng, Vector((0, 0, 0)), around(rng, 0.45), rng.uniform(0.55, 0.8), 0.011, C("#4c6444"), C("#6c8a62"), segs=7, wobble=0.14, gravity=2.0)
        for j in range(1, 7):
            out = around(rng, 1, 0.35)
            blade(m, p[j], out, UP, rng.uniform(0.13, 0.19), 0.15, "heart", C("#4e7250"), C("#688c64"), bend=0.9, fold=0.2)
        for q in ((p[-1], p[-1] - p[-2]),) + (((p[4], around(rng, 0.7, 0.6)),) if k % 2 else ()):
            ax = (q[1].normalized() + UP * 0.9 + around(rng, 0.4, 0)).normalized()
            neck = [q[0], q[0] + ax * 0.04, q[0] + ax * 0.085]
            tube(m, neck, [0.008, 0.011, 0.022], "detail", sides=6, colfn=lambda f, th, co: mixc(C("#7c9a74"), C("#d4daee"), f))
            ring(m, rng, neck[-1] - ax * 0.015, ax, 6, 0.125, 0.12, 0.75, "petal", C("#b8c0e4"), C("#f4f6ff"), bend=1.0, fold=0.1, mat="glow_moon", r0=0.01, segs=4)
            ball(m, neck[-1] + ax * 0.03, 0.012, C("#e8dc9c"), sub=1)
    return m


def glowcap(m, rng, base, h, r, lean):
    pts = path(base, lean, h, 4, rng, wobble=0.1, up=2.0)
    tube(m, pts, [r * 0.3, r * 0.2, r * 0.17, r * 0.16, r * 0.18], "detail", sides=8, colfn=lambda f, th, co: mixc(C("#6a7a74"), C("#a8d8cc"), f))
    ax = ((pts[-1] - pts[-2]).normalized() + UP).normalized()
    s = ax.orthogonal().normalized()
    n = 14
    top = [(0, 0.78), (0.28, 0.72), (0.55, 0.55), (0.8, 0.28), (0.97, 0.02), (1.0, -0.1)]
    gill = [(1.0, -0.1), (0.9, -0.04), (0.5, 0.06), (0.17, 0.02)]
    for prof, mat, c0, c1, flip in ((top, "glow_captop", "#0c3c44", "#2c9488", False), (gill, "glow_cap", "#b8fff0", "#58d0bc", True)):
        rows = []
        for i, (rr, z) in enumerate(prof):
            c = mixc(C(c0), C(c1), (i / (len(prof) - 1)) ** 1.5)
            row = []
            for j in range(n):
                o = Matrix.Rotation(j * math.tau / n, 3, ax) @ s
                wob = 1 + 0.05 * math.sin(j * 2.7 + r * 90)
                row.append((m.v(pts[-1] + (o * rr * wob + ax * z) * r), (j / n * 3, z), c, (-ax + o * 0.3 if flip else o * rr + ax * (1.15 - rr)).normalized()))
            rows.append(row)
        for a, b in zip(rows, rows[1:]):
            for j in range(n):
                q = [b[j], b[(j + 1) % n], a[(j + 1) % n], a[j]]
                m.face(*[[c[k] for c in q] for k in (0, 1, 2)], mat, [c[3] for c in q])
    for _ in range(9):  # shining spots
        o = Matrix.Rotation(rng.uniform(0, math.tau), 3, ax) @ s
        i = rng.randint(1, 3)
        rr, z = top[i]
        ball(m, pts[-1] + (o * rr + ax * z) * r, r * rng.uniform(0.05, 0.1), C("#a8fff0"), "glow_cap", sub=1)


def gen_glowcap(rng, v):
    m = M()
    for k in range(rng.randint(6, 8)):
        big = 1 - 0.62 * k / 7
        a = k * 2.4 + rng.uniform(-0.3, 0.3)
        o = Vector((math.cos(a), math.sin(a), 0)) * (0.04 + 0.022 * k)
        glowcap(m, rng, o - UP * 0.02, 0.3 * big * rng.uniform(0.8, 1.1), 0.1 * big, UP + o * 3)
    for k in range(7):  # moss they grow from
        ring(m, rng, around(rng, 1, 0) * rng.uniform(0.02, 0.14), UP, 4, 0.07, 0.03, 0.6, "lance", C("#4a6a30"), C("#6a8a40"), segs=1, start=k)
    return m


def gen_sunpetal(rng, v):
    """Tall golden sun-wheels with a dark heart."""
    m = M()
    ring(m, rng, (0, 0, 0), UP, 7, 0.28, 0.13, 0.5, "lance", C("#5c7c34"), C("#7c9c44"), bend=0.8, segs=3)
    for k in range(3):
        h = (0.62, 0.48, 0.36)[k] * rng.uniform(0.92, 1.08)
        p = stem(m, rng, Vector((rng.gauss(0, 0.03), rng.gauss(0, 0.03), 0)), around(rng, 0.14 + 0.2 * k), h, 0.013, C("#52702c"), C("#7c9840"), segs=5)
        for j in (1, 2, 3):
            blade(m, p[j], around(rng, 1, 0.5), UP, 0.17, 0.12, "lance", C("#5c7c34"), C("#7c9c44"), bend=0.7)
        ax = (p[-1] - p[-2]).normalized() + UP * 0.25 + Vector((p[-1].x, p[-1].y, 0)).normalized() * 0.5
        r = 0.125 - 0.02 * k
        ring(m, rng, p[-1], ax, 13, r, 0.055, 0.12, "strap", C("#b86c10"), C("#e8ac28"), bend=0.35)
        ring(m, rng, p[-1] + ax.normalized() * 0.006, ax, 11, r * 0.78, 0.045, 0.42, "strap", C("#c47a14"), C("#f2c440"), bend=0.4, start=0.25)
        ball(m, p[-1] + ax.normalized() * 0.01, r * 0.3, C("#3c2414"), squash=0.7, top=C("#7c4a1c"))
    return m


def gen_thornweed(rng, v):
    """Wiry tangle of thorned canes with ragged leaves and purple thistle heads."""
    m = M()
    cane = C("#6a5a44")
    for k in range(8):
        p = stem(m, rng, around(rng, 1, 0) * 0.05, around(rng, 0.7), rng.uniform(0.5, 0.85), 0.013, C("#3a2e26"), C("#665c3c"), segs=8, wobble=0.22, gravity=1.6, sides=6)
        for j in range(1, 8):
            for _ in range(3):
                t = rng.random()
                at = p[j] * (1 - t) + p[j + 1] * t
                d = (rand_unit(rng) + UP * 0.2).normalized()
                tube(m, [at, at + d * 0.02, at + d * 0.045], [0.007, 0.0035, 0.0005], "detail", sides=4, colfn=lambda f, th, co: mixc(cane, C("#b8a47c"), f))
            for _ in range(2):
                blade(m, p[j], around(rng, 1, 0.5), UP, rng.uniform(0.15, 0.21), 0.14, "thorny", C("#56683c"), C("#75855a"), bend=0.7, fold=0.35)
        if k < 6:
            ax = (p[-1] - p[-2]).normalized() + UP * 0.8
            ball(m, p[-1], 0.032, C("#5c6a44"), squash=1.1, sub=2)
            ring(m, rng, p[-1], ax, 9, 0.04, 0.016, 0.5, "lance", C("#4c5a38"), segs=1)
            ring(m, rng, p[-1] + ax.normalized() * 0.012, ax, 14, 0.09, 0.024, 0.95, "strap", C("#54285c"), C("#a85cb0"), bend=0.35, segs=2)
            ring(m, rng, p[-1] + ax.normalized() * 0.012, ax, 9, 0.09, 0.02, 1.3, "strap", C("#54285c"), C("#b874c0"), bend=0.2, segs=2)
    return m


def gen_frost_fern(rng, v):
    """Pale blue fern, rimed white, with ice needles at its foot."""
    m = M()
    k = rng.uniform(0.9, 1.1)
    for n, ln, rise, bend in ((9, 0.58, 0.62, 1.25), (6, 0.44, 1.05, 1.0)):
        ring(m, rng, (0, 0, 0), UP, n, ln * k, ln * k * 0.48, rise, "frost", C("#6c949c"), C("#c4e0ea"), bend=bend, fold=0.14, start=rng.uniform(0, 6), segs=5, light=0.6)
    for j in range(4):  # young curled fronds
        d = around(rng, 0.25)
        pts = [Vector((0, 0, 0)), d * 0.12, d * 0.2]
        c = d * 0.2 + Vector((d.x, d.y, 0)).normalized() * 0.028
        e = Vector((d.x, d.y, 0)).normalized()
        pts += [c + (-e * math.cos(a) + UP * math.sin(a)) * (0.028 - 0.003 * i) for i, a in enumerate((0.7, 1.6, 2.5, 3.4, 4.3, 5.2))]
        tube(m, pts, [0.009, 0.008, 0.007] + [0.007 - 0.0008 * i for i in range(6)], "detail", sides=5, colfn=lambda f, th, co: mixc(C("#6e8c88"), C("#dceef4"), f))
    for j in range(7):
        o = around(rng, 1, 0)
        a = o * rng.uniform(0.05, 0.13)
        d = (UP + o * 0.6).normalized() * rng.uniform(0.05, 0.1)
        tube(m, [a, a + d * 0.6, a + d], [0.011, 0.009, 0.0005], "gloss_berry", sides=5, colfn=lambda f, th, co: mixc(C("#9cc0d0"), C("#eefaff"), f))
    return m


def gen_wild_berry(rng, v):
    """Low bramble hung with ripe red berries."""
    m = M()
    ripe = C(["#8c141c", "#a0241e"][v % 2])
    for k in range(9):
        p = stem(m, rng, around(rng, 1, 0) * 0.05, around(rng, 0.75), rng.uniform(0.42, 0.62), 0.011, C("#5a4030"), C("#6c7a40"), segs=6, wobble=0.12, gravity=1.8)
        for j in range(1, 7):
            for _ in range(3):
                blade(m, p[j], around(rng, 1, 0.45), UP, rng.uniform(0.1, 0.145), 0.085, "jagged", C("#4c6c30"), C("#7c9c48"), bend=0.6, segs=2)
        for j in (3, 5, 6):
            hang = p[j] + around(rng, 1, 0) * 0.045 + UP * 0.005
            for q in range(4):
                b = hang + Vector((rng.gauss(0, 0.02), rng.gauss(0, 0.02), rng.uniform(-0.035, 0.02)))
                ball(m, b, rng.uniform(0.015, 0.022), mulc(ripe, rng.uniform(0.75, 1.1)), "gloss_berry", sub=1 if q else 2, top=mixc(ripe, C("#d8503c"), 0.25))
    return m


def gen_white_blossom(rng, v):
    """Small wild bush whose bare dark twigs are covered in white flowers."""
    m = M()
    for k in range(6):
        p = stem(m, rng, around(rng, 1, 0) * 0.03, around(rng, 0.5), rng.uniform(0.5, 0.78), 0.016, C("#40342c"), C("#5c4c3e"), segs=6, wobble=0.16, up=0.4)
        tips = [(p, 2)]
        for j in (2, 3, 4):
            t = stem(m, rng, p[j], around(rng, 0.9, 0.7), rng.uniform(0.16, 0.28), 0.007, C("#40342c"), C("#5c4c3e"), segs=3, wobble=0.15, sides=4)
            tips.append((t, 1))
        for pts, first in tips:
            for q in pts[first:]:
                for _ in range(3):
                    o = (rand_unit(rng) + UP * 0.7).normalized()
                    s = rng.uniform(0.055, 0.08)
                    side = o.orthogonal().normalized()
                    d = Matrix.Rotation(rng.uniform(0, 6), 3, o) @ side
                    blade(m, q + o * 0.022 - d * s / 2, d, o, s, s, "blossom", C("#f4efe8"), C("#fffaf4"), bend=-0.5, fold=0.2, segs=2, light=0.35)
                if rng.random() < 0.65:
                    blade(m, q, around(rng, 1, 0.4), UP, 0.075, 0.045, "broad", C("#5c7c3c"), C("#8cac54"), bend=0.4, segs=2)
    return m


def gen_nightshade(rng, v):
    """Dark poison plant: hanging violet bells and shiny black berries."""
    m = M()
    for k in range(6):
        p = stem(m, rng, around(rng, 1, 0) * 0.03, around(rng, 0.5), rng.uniform(0.45, 0.68), 0.012, C("#3c2c3c"), C("#5c4458"), segs=6, wobble=0.1, gravity=1.1)
        for j in range(1, 7):
            for _ in range(2):
                blade(m, p[j], around(rng, 1, 0.4), UP, rng.uniform(0.14, 0.2), 0.11, "broad", C("#2c4434"), C("#4c6848"), bend=0.8, fold=0.3)
        for j in (3, 4, 5, 6):
            o = around(rng, 1, 0)
            hook = [p[j], p[j] + o * 0.04 + UP * 0.03, p[j] + o * 0.075 + UP * 0.01]
            tube(m, hook, [0.004] * 3, "detail", sides=4, colfn=lambda f, th, co: C("#5c4458"))
            if (j + k) % 2:
                ax = (o * 0.35 - UP).normalized()
                ring(m, rng, hook[-1], ax, 5, 0.085, 0.055, 1.05, "bell", C("#3c1c54"), C("#8c58b4"), bend=0.85, fold=-0.15, light=0.1)
                ball(m, hook[-1] + ax * 0.045, 0.008, C("#e0b840"), sub=1)
            else:
                ball(m, hook[-1] - UP * 0.016, 0.022, C("#16121e"), "gloss_berry", top=C("#3a2c4c"))
                ring(m, rng, hook[-1] + UP * 0.004, UP, 5, 0.035, 0.02, 0.1, "lance", C("#4c6848"), segs=1)
    return m


def gen_spirit_bloom(rng, v):
    """Ghostly blue water-lily of a flower on a bare stem, with curling shining threads."""
    m = M()
    ring(m, rng, (0, 0, 0), UP, 7, 0.24, 0.12, 0.5, "lance", C("#3c5c60"), C("#6c9498"), bend=1.1, segs=4)
    for k in range(3):
        h = (0.55, 0.4, 0.27)[k]
        p = stem(m, rng, Vector((0, 0, 0)), around(rng, 0.12 + 0.3 * k), h, 0.011, C("#3c5c60"), C("#8cc0d0"), segs=6, wobble=0.1)
        r = (0.16, 0.12, 0.085)[k]
        ax = (p[-1] - p[-2]).normalized() + UP
        for n, f, rise, start in ((8, 1.0, 0.2, 0), (7, 0.85, 0.65, 0.3), (5, 0.62, 1.1, 0.1)):
            ring(m, rng, p[-1], ax, n, r * f, r * f * 0.5, rise, "petal", C("#3c7cc8"), C("#c4ecff"), bend=-0.45, fold=0.3, mat="glow_spirit", start=start)
        ball(m, p[-1] + ax.normalized() * r * 0.25, r * 0.13, C("#eafcff"), "glow_cap", sub=2)
        for q in range(3):  # threads
            o = around(rng, 1, 0)
            pts = [p[-1] + (o * t * 1.5 + UP * (0.35 * t + 0.28 * math.sin(t * 5.0))) * r for t in (0, 0.25, 0.5, 0.75, 1.0)]
            tube(m, pts, [0.003] * 5, "detail", sides=3, colfn=lambda f, th, co: C("#8cc8e8"))
            ball(m, pts[-1], 0.009, C("#c4f4ff"), "glow_cap", sub=1)
    return m


def gen_ancient_flower(rng, v):
    """One great old bloom on a twisted woody stem, faded rose and gold, ember-bright inside."""
    m = M()
    p = path(Vector((0, 0, -0.03)), around(rng, 0.25), 0.62, 8, rng, wobble=0.14, up=1.0)
    for k in range(3):  # three stems wound together
        pts = [q + (Matrix.Rotation(k * math.tau / 3 + i * 0.75, 3, "Z") @ Vector((0.019 - 0.0014 * i, 0, 0))) for i, q in enumerate(p)]
        tube(m, pts, [0.019 - 0.0013 * i for i in range(9)], "bark_oak", sides=7, tex_w=0.12, tex_h=0.3,
             colfn=lambda f, th, co: mixc(C("#a89478"), C("#c4a884"), f))
    for k in range(6):
        a = k * math.tau / 6
        o = Vector((math.cos(a), math.sin(a), 0))
        tube(m, [UP * 0.06, o * 0.07 + UP * 0.03, o * rng.uniform(0.16, 0.22) - UP * 0.03], [0.018, 0.014, 0.005], "bark_oak", sides=6, tex_w=0.12, tex_h=0.3,
             colfn=lambda f, th, co: C("#9c8a70"))
    ring(m, rng, (0, 0, 0.03), UP, 7, 0.25, 0.14, 0.35, "broad", C("#4c5c34"), C("#788450"), bend=0.7, segs=4)
    for j in (3, 4, 5, 6):
        blade(m, p[j], around(rng, 1, 0.4), UP, 0.17, 0.1, "broad", C("#4c5c34"), C("#808a54"), bend=0.9)
    ax = ((p[-1] - p[-2]).normalized() + UP * 0.8 - Vector((0, 0.35, 0))).normalized()
    c = p[-1]
    for n, ln, rise, bend, a, b in ((8, 0.21, 0.02, 0.5, "#6c2c34", "#c48c78"), (7, 0.18, 0.4, 0.45, "#7c3038", "#d8a488"),
                                    (6, 0.145, 0.75, 0.3, "#8c3c38", "#e8bc94"), (5, 0.1, 1.1, 0.2, "#a04c34", "#f4d0a0")):
        ring(m, rng, c, ax, n, ln, ln * 0.72, rise, "ragged", C(a), C(b), bend=bend, fold=0.22, start=rng.uniform(0, 6), segs=4)
    ball(m, c + ax * 0.03, 0.024, C("#ffd890"), "glow_gold")
    for k in range(11):
        o = (ax * 1.3 + rand_unit(rng)).normalized()
        e = c + ax * 0.03 + o * 0.075
        tube(m, [c + ax * 0.03, e], [0.002, 0.002], "detail", sides=3, colfn=lambda f, th, co: C("#d8a860"))
        ball(m, e, 0.0065, C("#ffd890"), "glow_gold", sub=1)
    return m


# ================================================================ tussocks to pull fibre and dry grass from

def tussock(m, rng, n, hgt, wide, tone, flop, var=0.12, short=0.0):
    """A dense clump of the kit's grass cards: tall in the middle, fanning out and drooping at the rim.
    flop: how far the blades bend over (0 = upright); short: share of broken, short blades."""
    for k in range(n):
        t = k / n
        az = k * 2.39996 + rng.uniform(-0.2, 0.2)  # golden angle: an even, round clump
        out = Vector((math.cos(az), math.sin(az), 0))
        rim = math.sqrt(t)
        off = out * rim * wide * 0.3 + Vector((0, 0, -0.04))
        d = (UP * (1.0 - rim * 0.3) + out * (0.08 + rim * 0.5)).normalized()
        ln = hgt * rng.uniform(0.85, 1.1) * (1.15 - rim * 0.3) * (rng.uniform(0.4, 0.65) if rng.random() < short else 1.0)
        col = mulc(leafc(tone, rng, var), 0.72 + 0.28 * rim * rng.uniform(0.9, 1.1))
        W.card(m, off, d, out.cross(UP), ln, hgt * rng.uniform(0.75, 0.95), "grass_tall", col,
               normal=(UP * 0.75 + out * 0.45).normalized(), segs=3, ao_tip=0.45,
               sag=out * flop * (0.3 + rim) - UP * flop * rim * 0.45)
        if k % 2 == 0:  # a crossing card: the clump has body from every side
            W.card(m, off * 0.8, d, out, ln * 0.92, hgt * 0.8, "grass_tall", mulc(col, 0.92),
                   normal=(UP * 0.75 + out * 0.45).normalized(), segs=3, ao_tip=0.45, sag=out * flop * (0.2 + rim) - UP * flop * rim * 0.4)


def gen_fiber_bush(rng, v):
    """Fibre tussock: a knee-high fountain of long green blades with tough flax stalks
    standing out of it, small sky-blue flax flowers on their tips (what plant fibre is pulled from)."""
    m = M()
    k = rng.uniform(1.1, 1.3)
    tussock(m, rng, 34, 0.95 * k, 1.1 * k, "grass", 0.22)
    tussock(m, rng, 12, 0.55 * k, 0.9 * k, "plant", 0.16)  # the fresher, lower leaves round its foot
    for j in range(rng.randint(9, 13)):
        p = stem(m, rng, around(rng, 1, 0) * rng.uniform(0.02, 0.22), around(rng, 0.35), rng.uniform(0.95, 1.2) * k, 0.0075,
                 C("#5e7440"), C("#8a9c5c"), segs=5, wobble=0.05, gravity=0.25)
        for q in range(1, 4):
            blade(m, p[q], around(rng, 1, 1.4), UP, 0.07, 0.016, "lance", C("#5a7a3c"), C("#7c9a54"), bend=0.2, segs=1)
        for b in range(rng.randint(1, 3)):
            tip = p[-1] + Vector((rng.gauss(0, 0.02), rng.gauss(0, 0.02), rng.uniform(-0.03, 0.01)))
            ax = (around(rng, 0.6) + UP * 0.4).normalized()
            ring(m, rng, tip, ax, 5, 0.042, 0.036, 0.25, "petal", C("#3c5ca8"), C("#8aa8e4"), bend=0.2, segs=1, light=0.6)
            ball(m, tip + ax * 0.006, 0.008, C("#e8dc9c"), sub=1)
    return m


def gen_dry_bush(rng, v):
    """Dry tussock: a straw-pale clump of dead grass, flopped and broken, with grey twigs in its heart
    and bent seed plumes over it (what dry grass is cut from)."""
    m = M()
    k = rng.uniform(1.1, 1.3)
    for j in range(rng.randint(5, 8)):  # the dead woody heart
        az = rng.uniform(0, math.tau)
        d = (Vector((math.cos(az), math.sin(az), 0)) * rng.uniform(0.3, 0.8) + UP).normalized()
        W.card(m, Vector((0, 0, -0.05)), d, rand_unit(rng), 0.6 * k * rng.uniform(0.8, 1.1), 0.55 * k, "twigs",
               C("#8c7c6a", rng.uniform(0.8, 1.05)), normal=(d + UP).normalized(), segs=1)
    tussock(m, rng, 36, 0.9 * k, 1.2 * k, "straw", 0.38, var=0.16, short=0.3)
    tussock(m, rng, 12, 0.5 * k, 1.05 * k, "straw", 0.6, var=0.2, short=0.5)
    for j in range(rng.randint(7, 11)):
        p = stem(m, rng, around(rng, 1, 0) * rng.uniform(0.02, 0.2), around(rng, 0.5), rng.uniform(0.8, 1.05) * k, 0.006,
                 C("#8a7a54"), C("#cbb784"), segs=5, wobble=0.08, gravity=rng.uniform(0.6, 1.4))
        ax = (p[-1] - p[-2]).normalized()
        for q in range(14):  # a loose, nodding plume of husks
            at = p[-1] - ax * q * 0.014 + rand_unit(rng) * 0.01
            blade(m, at, (ax + rand_unit(rng) * 0.6).normalized(), UP, 0.075, 0.024, "lance", C("#b49c60"), C("#ecd8a0"), bend=0.15, segs=1, light=0.7)
    return m


# ================================================================ build

ORES = [("ore_stone", gen_stone), ("ore_flint", gen_flint), ("ore_coal", gen_coal), ("ore_copper", gen_copper), ("ore_iron", gen_iron),
        ("ore_crystal", gen_crystal), ("ore_ancient", gen_ancient)]
HERBS = [("greenleaf", gen_greenleaf), ("bloodroot", gen_bloodroot), ("moonflower", gen_moonflower), ("glowcap", gen_glowcap),
         ("sunpetal", gen_sunpetal), ("thornweed", gen_thornweed), ("frost_fern", gen_frost_fern), ("wild_berry", gen_wild_berry),
         ("white_blossom", gen_white_blossom), ("nightshade", gen_nightshade), ("spirit_bloom", gen_spirit_bloom),
         ("ancient_flower", gen_ancient_flower), ("fiber_bush", gen_fiber_bush), ("dry_bush", gen_dry_bush)]
VARIANTS = 3
DROPS = [("flint", drop(drop_flint)), ("coal", drop(drop_coal)),
         ("copper_ore", drop(drop_ore("metal_copper", ["#a85a34", "#c47446"], "#4a8676"))),
         ("iron_ore", drop(drop_ore("metal_iron", ["#4a4c52", "#5c5e64"], "#7c3e24"))),
         ("crystal_shard", drop(drop_crystal)), ("ancient_stone", drop(drop_ancient))]


def refresh(name):
    """Godot only looks at the .gltf to see a change, not at its .bin: drop its cached import of this model."""
    for f in glob.glob(os.path.join(W.PROJECT, ".godot", "imported", name + ".gltf-*")):
        os.remove(f)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = next((a[5:].split(",") for a in argv if a.startswith("only=")), None)
    if "textures" in argv or not os.path.exists(os.path.join(KIT, "textures", "herbs.png")):
        make_atlas()
    wanted = lambda n: only is None or any(o in n for o in only)
    W.catalogue = lambda: [("%s_%02d" % (n, v + 1), c, f, v) for c, group in (("ore", ORES), ("herb", HERBS)) for n, f in group for v in range(VARIANTS)]
    names = [n for n, _ in ORES + HERBS if wanted(n)]
    if names:
        W.build(names)
        for n in names:
            for v in range(VARIANTS):
                refresh("%s_%02d" % (n, v + 1))


if __name__ == "__main__":
    main()

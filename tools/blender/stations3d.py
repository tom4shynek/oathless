"""The 8 crafting stations of the forest (Content Bible, chapter 5), built from the kit's own timber, granite,
hides and crystals. Front = Blender -Y = Godot +Z, feet at z = 0. Run headless:
  Blender -b --factory-startup --python tools/blender/stations3d.py -- [textures] [only=anvil,furnace]
-> assets/source_models/stations/<station id>.gltf"""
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
import goblin_camp as GC  # noqa: E402
import items3d as I  # noqa: E402
import resources3d as R  # noqa: E402
import tools3d as T3  # noqa: E402
import wildwood as W  # noqa: E402
import wildwood_tex as T  # noqa: E402
from goblin_camp import sheet  # noqa: E402
from items3d import lathe, X, Y  # noqa: E402
from resources3d import ball, blade, crystal, glyph, lump  # noqa: E402
from wildwood import M, C, UP, mixc, mulc, tube, rand_unit, box_uv, smooth01  # noqa: E402
from wildwood_tex import rgb, smooth, lerp, fbm, voronoi, relief  # noqa: E402
from wildwood_build import _bm_box, place, log_between  # noqa: E402

OUT = os.path.join(W.PROJECT, "assets", "source_models", "stations")
R.OWN.update({
    "glow_ember": ("detail", False, 0.0, 0.9, "#ff2c00", 0.6),
    "glow_flame": ("detail", False, 0.0, 0.9, "#ffb040", 3.0),
    "glow_brew": ("detail", False, 0.0, 0.1, "#2ca020", 0.35),
    "glow_potion": ("detail", False, 0.0, 0.1, "#7020d0", 0.35),
    "gloss_glass": ("detail", False, 0.0, 0.05, None, 0),
    "gloss_water": ("detail", False, 0.0, 0.06, None, 0),
    "gloss_wax": ("detail", False, 0.0, 0.45, None, 0),
})
W.MATERIALS.update({"timber": ("timber", False), "suede": ("suede", False)})
OAK, GREY, DARK = "#b8aa98", "#b4b0a6", "#82746a"
IRON, STEEL, BRASS = C("#3a3b3f"), C("#80838a"), C("#9a7434")


def material(name, _own=W.material):
    mat = _own(name)
    if name == "gloss_glass":
        mat.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.13
    return mat


W.material = material


# ================================================================ textures

def tex_timber(rng, h=1024, w=512):
    """Sawn, weathered wood: soft grain along v, a few drying checks and knots."""
    grain = fbm(h, w, 16, rng, octaves=5, aspect=(0.12, 2.5))
    fine = fbm(h, w, 60, rng, octaves=3, aspect=(0.1, 2.0))
    wash = fbm(h, w, 4, rng, octaves=4)
    f1, f2, _ = voronoi(h, w, 46, rng, sx=1.0, sy=0.05)
    checks = smooth(0.0, 0.007, f2 - f1)
    col = lerp(rgb("#75614c"), rgb("#b5a184"), 0.15 + 0.5 * grain + 0.35 * fine)
    col = lerp(col, rgb("#8f8b80"), smooth(0.45, 0.8, wash) * 0.45)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    for _ in range(3):
        cy, cx, r = rng.uniform(0, h), rng.uniform(0.15, 0.85) * w, rng.uniform(9, 16)
        dy = np.abs(yy - cy)
        d = np.sqrt((np.minimum(dy, h - dy) / 1.7) ** 2 + (xx - cx) ** 2)
        col = lerp(col, rgb("#4a3626"), smooth(r, r * 0.4, d) * 0.8 + smooth(r * 3, r, d) * (0.15 + 0.15 * np.sin(d * 1.1)))
    col = lerp(rgb("#3a2e22"), col, 0.35 + 0.65 * checks)
    return relief(col, checks * 0.6 + grain * 0.25 + fine * 0.15, 1.0, ao=0.15)


def tex_suede(rng, h=512, w=512):
    """Scraped skin: pale, cloudy, with faint veins and scrape marks."""
    cloud = fbm(h, w, 5, rng, octaves=5)
    fine = fbm(h, w, 70, rng, octaves=3)
    scrape = fbm(h, w, 14, rng, octaves=4, aspect=(0.2, 2.2))
    f1, f2, _ = voronoi(h, w, 18, rng)
    vein = smooth(0.0, 0.02, f2 - f1)
    col = lerp(rgb("#a08a72"), rgb("#d8c8b0"), 0.2 + 0.5 * cloud + 0.3 * scrape)
    col = lerp(lerp(col, rgb("#8c6a50"), 0.35), col, vein)
    return relief(col * (0.9 + 0.16 * fine)[..., None], fine * 0.4 + scrape * 0.4 + cloud * 0.2, 1.0, ao=0.1)


def generate_textures():
    for name, fn in (("timber", tex_timber), ("suede", tex_suede)):
        rng = np.random.default_rng(zlib.crc32(("station-" + name).encode()))
        W.save_png(os.path.join(W.TEX_DIR, name + ".png"), T.to_image_array(fn(rng)))


# ================================================================ parts

def cord(m, centre, axis, r, turns=4, thick=0.007, col="#8a7248"):
    """A few turns of string, lighter than the one round the dropped items."""
    axis = Vector(axis).normalized()
    s = axis.orthogonal().normalized()
    pts = [Vector(centre) + axis * (k / 9 - turns / 2) * thick * 1.8 + (Matrix.Rotation(k * math.tau / 9, 3, axis) @ s) * r for k in range(turns * 9 + 1)]
    tube(m, pts, [thick] * len(pts), "detail", sides=4, colfn=lambda f, th, co: mulc(C(col), 0.75 + 0.25 * math.sin(f * 300)))


def beam(m, rng, a, b, w, t, up=UP, tint=OAK, ends=True, bevel=0.012, wear=1.0):
    """Sawn timber from a to b: w across, t along up; grain runs lengthwise, pale rings on the ends."""
    a, b = Vector(a), Vector(b)
    L = (b - a).length
    d = (b - a).normalized()
    s = Vector(up).cross(d)
    s = (s if s.length > 1e-3 else X.cross(d)).normalized()
    rot = Matrix((s, d.cross(s), d)).transposed()
    bm = _bm_box((w / 2, t / 2, L / 2), min(bevel, t * 0.3, w * 0.3), segs=1)
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > L * 0.5], cuts=3)
    seed = rng.uniform(0, 90)
    for v in bm.verts:
        v.co.x += noise.noise(Vector((v.co.x * 8, v.co.z * 5, seed))) * 0.006 * wear
        v.co.y += noise.noise(Vector((v.co.y * 8, v.co.z * 4, seed + 7))) * 0.006 * wear
    bm.normal_update()
    u0, v0 = rng.random(), rng.random()
    c = mulc(C(tint), rng.uniform(0.8, 1.08))
    mid = (a + b) / 2

    base = len(m.verts)
    for v in bm.verts:
        m.verts.append(mid + rot @ v.co)

    def col(v):
        k = 0.72 + 0.28 * min(1.0, max(0.0, (mid + rot @ v.co).z / 0.5))
        return mulc(c, k * (0.88 + 0.24 * noise.noise(v.co * 7 + Vector((seed, 0, 0)))))
    bm.verts.index_update()
    for f in bm.faces:
        n = f.normal
        idx = [base + l.vert.index for l in f.loops]
        nn = [(rot @ (l.vert.normal * 0.35 + n * 0.65)).normalized() for l in f.loops]
        if abs(n.z) > 0.8 and ends:
            k = 0.9 / max(w, t)
            m.face(idx, [(0.5 + l.vert.co.x * k, 0.5 + l.vert.co.y * k) for l in f.loops], [mulc(C("#d8c4a4"), 0.85)] * len(idx), "wood_end", nn)
        else:
            q = (lambda p: p.y) if abs(n.x) > abs(n.y) else (lambda p: p.x)
            m.face(idx, [(u0 + q(l.vert.co) / 0.5, v0 + l.vert.co.z / 0.9) for l in f.loops], [col(l.vert) for l in f.loops], "timber", nn)
    bm.free()


def post(m, rng, a, b, r, tint="#c8bca8", caps=("flat", "flat"), sides=9, mat="bark_dead"):
    c = mulc(C(tint), rng.uniform(0.82, 1.05))
    log_between(m, rng, a, b, r, mat, lambda f, th, co: mulc(c, 0.65 + 0.35 * min(1, max(0, co.z / 0.5))), segs=3, sag=0.02, caps=caps, sides=sides)


def iron(col=IRON):
    return lambda co, n: mulc(col, 0.7 + 0.4 * max(0, n.z) + 0.35 * noise.noise(co * 16))


def wooden(tint=DARK):
    c = C(tint)
    return lambda co, n: mulc(c, 0.75 + 0.3 * max(0, n.z) + 0.3 * noise.noise(Vector((co.x * 9, co.y * 9, co.z * 3))))


def hoop(m, at, r, h, n=16, col=IRON, axis=UP, thick=0.006, mat="metal_iron"):
    lathe(m, at, [(r, -h / 2), (r + thick, -h / 2), (r + thick, h / 2), (r, h / 2)], iron(col), mat, n=n, axis=axis)


def bucket(m, rng, at, r=0.15, h=0.27, fill="water"):
    at = Vector(at)
    n = 12
    for k in range(n):  # staves
        a = k * math.tau / n
        d = Vector((math.cos(a), math.sin(a), 0))
        beam(m, rng, at + d * r * 0.86, at + d * r + UP * h * rng.uniform(0.97, 1.04), math.tau * r / n * 0.98, 0.018, d, DARK, ends=False, bevel=0.003, wear=0.3)
    for z, k in ((0.16, 0.9), (0.78, 0.99)):
        hoop(m, at + UP * h * z, r * k + 0.01, 0.026)
    lathe(m, at, [(0, 0.015), (r * 0.86, 0.015)], lambda co, n: C("#2a2018"), "detail", n=12)
    if fill == "water":
        lathe(m, at + UP * h * 0.8, [(r * 0.95, 0), (0, 0.002)], lambda co, n: C("#1c2a2a"), "gloss_water", n=12)
    tube(m, [at + Vector((math.cos(t) * r * 1.05, 0.3 * r * math.sin(t), h * 0.95 + math.sin(t) * r * 0.75)) for t in [math.pi * k / 8 for k in range(9)]], [0.006] * 9, "bark_dead", sides=5,
         colfn=lambda f, th, co: C("#8a7248"))


def hammer(m, rng, at, d, up=UP, L=0.34, head=(0.042, 0.055, 0.032), mat="metal_iron", col=STEEL):
    """Lying hammer: the haft from `at` along d, the head across."""
    at, d = Vector(at), Vector(d).normalized()
    side = Vector(up).cross(d).normalized()
    tube(m, [at, at + d * L * 0.5, at + d * L], [0.014, 0.0125, 0.013], "bark_dead", sides=7, colfn=lambda f, th, co: C("#c0a078"), cap0="flat", cap1="flat")
    c = at + d * (L - head[2] * 0.9)
    bm = _bm_box((head[0] * 1.7, head[2], head[2]), 0.007, 1)
    rot = Matrix((side, Vector(up), d)).transposed()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(c) @ rot.to_4x4(), verts=bm.verts)
    bm.normal_update()
    m.add_bm(bm, mat, box_uv(0.4), iron(col) if mat == "metal_iron" else wooden("#a08060"), sharp=0.5)
    bm.free()


def candle(m, at, h=0.1, r=0.017):
    at = Vector(at)
    wax = lambda co, n: mulc(C("#d8c8a0"), 0.8 + 0.25 * n.z)  # noqa: E731
    lathe(m, at, [(0, 0), (r * 1.9, 0), (r * 1.6, 0.008), (r * 1.1, 0.014), (r, h * 0.5), (r * 1.06, h * 0.94), (r * 0.7, h), (0, h * 0.97)], wax, "gloss_wax", n=10, bump=0.1, seed=at.x * 9)
    lathe(m, at + UP * (h + 0.004), [(0, 0), (0.0065, 0.01), (0.005, 0.022), (0, 0.042)], lambda co, n: C("#ffd890"), "glow_flame", n=6)


def flask(m, at, r, kind, level=0.55, neck=2.0):
    """Round glass bottle with a glowing brew and a cork."""
    at = Vector(at)
    prof = [(0, 0), (r * 0.6, 0.0), (r * 0.92, r * 0.35), (r, r * 0.85), (r * 0.82, r * 1.4), (r * 0.36, r * 1.8), (r * 0.3, r * neck * 1.25), (r * 0.38, r * neck * 1.3)]
    glass = C("#b8d0c8")
    lathe(m, at, prof, lambda co, n: glass, "gloss_glass", n=16)
    mat, hue = {"green": ("glow_brew", C("#1c6a18")), "violet": ("glow_potion", C("#4c1890")), "red": ("gloss_berry", C("#8c1c18")), "amber": ("gloss_resin", C("#b06818"))}[kind]
    top = r * 1.75 * level
    inner = [(0, 0.006)] + [(p[0] * 0.9, max(0.006, p[1])) for p in prof[1:5] if p[1] < top] + [(r * 0.88 * math.sin(math.pi * min(0.95, 0.15 + level * 0.8)) ** 0.5, top), (0, top)]
    lathe(m, at, inner, lambda co, n: mulc(hue, 0.6 + 0.5 * (co.z - at.z) / r), mat, n=14)
    lathe(m, at + UP * r * neck * 1.2, [(0, 0), (r * 0.27, 0), (r * 0.33, r * 0.42), (0, r * 0.42)], lambda co, n: C("#a88458"), "detail", n=8)


def herb_bundle(m, rng, at, L=0.26, cell="lance", tones=("#6f8a46", "#58743c", "#86935a"), n=15):
    """Herbs tied at the top, hanging head down."""
    at = Vector(at)
    for _ in range(n):
        d = (-UP + rand_unit(rng) * 0.32).normalized()
        c = mulc(C(rng.choice(tones)), rng.uniform(0.75, 1.1))
        blade(m, at, d, rand_unit(rng), L * rng.uniform(0.65, 1.1), L * 0.2, cell, mulc(c, 0.6), c, bend=rng.uniform(-0.15, 0.15))
    cord(m, at - UP * 0.025, UP, 0.017, 4, 0.004)


def char_log(m, rng, a, b, r):
    log_between(m, rng, a, b, r, "bark_dead", lambda f, th, co: mixc(C("#54463a"), C("#0d0a08"), smooth01(f * 1.6)), segs=3, caps=("flat", "broken"), sides=8)


def coals(m, rng, at, reach, n, size, hot=0.5):
    """Heap of charcoal, the hot pieces glowing through."""
    at = Vector(at)
    for _ in range(n):
        a, q = rng.uniform(0, math.tau), math.sqrt(rng.random())
        p = at + Vector((math.cos(a) * reach[0] * q, math.sin(a) * reach[1] * q, reach[2] * (1 - q * q) * rng.uniform(0.6, 1)))
        s = size * rng.uniform(0.6, 1.2)
        if rng.random() < hot * (1.25 - q * 0.8):
            c = mixc(C("#8c1c02"), C("#e8580c"), rng.random())
            lump(m, rng, p, R.around(rng), s, "glow_ember", lambda co, n, c=c: mulc(c, 0.8 + 0.4 * noise.noise(co * 30)), cuts=4, sub=1)
        else:
            lump(m, rng, p, R.around(rng), s, "detail", lambda co, n: mulc(C("#26221f"), 0.7 + 0.5 * max(0, n.z)), cuts=4, sub=1)


def soot(rng, at, reach, tint="#c4c6c8", moss=0.15, k=0.85):
    """Rock colour blackened around a point."""
    rock = W.rock_colour(rng, moss, tint)
    at = Vector(at)
    return lambda co, n: mixc(rock(co, n), C("#17130f"), k * smooth01(1 - (co - at).length / reach + 0.35 * noise.noise(co * 7)))


def stone(m, rng, centre, half, rot=0.0, col=None, moss=0.2, bevel=0.035, tilt=0.03):
    place(m, _bm_box(half, min(bevel, min(half) * 0.4), segs=1, jitter=0.011, rng=rng), "stone_block", centre, (rng.uniform(-tilt, tilt), rng.uniform(-tilt, tilt), rot + rng.uniform(-tilt, tilt)),
          col or W.rock_colour(rng, moss, tint="#c4c6c8"), uv=1.1, sharp=math.radians(40))


def wall(m, rng, x0, x1, y, z0, z1, depth, course, col=None, skip=None, along=X, moss=0.2):
    """Courses of rough blocks from x0 to x1 along `along`, at distance y on the other axis."""
    rows = max(1, round((z1 - z0) / course))
    h = (z1 - z0) / rows
    yaw = math.atan2(along.y, along.x)
    side = Vector((-along.y, along.x, 0))
    for j in range(rows):
        x = x0
        w = rng.uniform(0.6, 1.0) * course * 1.7
        while x < x1 - 0.02:
            e = x + w
            if x1 - e < course * 0.7:
                e = x1
            c = (x + e) / 2
            z = z0 + (j + 0.5) * h
            if not (skip and skip(c, z)):
                stone(m, rng, along * c + side * y + UP * z, ((e - x) / 2 - 0.004, depth / 2 * rng.uniform(0.92, 1.08), h / 2 - 0.003), yaw, col, moss)
            x = e
            w = rng.uniform(0.75, 1.5) * course * 1.4


def strip(m, path, half, mat, colfn, thick=0.004, side=None):
    """Flat ribbon (strap, blade) along points."""
    for k in range(len(path) - 1):
        a, b = Vector(path[k]), Vector(path[k + 1])
        d = (b - a).normalized()
        s = Vector(side) if side is not None else UP.cross(d).normalized()
        n = d.cross(s).normalized()
        for q, nn in (((a - s * half, b - s * half, b + s * half, a + s * half), n), ((a + s * half, b + s * half, b - s * half, a - s * half), -n)):
            if (q[1] - q[0]).cross(q[2] - q[0]).dot(nn) < 0:
                q = q[::-1]
            m.face([m.v(p + nn * thick) for p in q], [(0, 0), (1, 0), (1, 1), (0, 1)], [colfn(p, nn) for p in q], mat, [nn] * 4)


def book(m, rng, at, yaw, s=1.0):
    """An open book with written pages."""
    at = Vector(at)
    r = Matrix.Rotation(yaw, 3, "Z")
    for sx in (-1, 1):
        place(m, _bm_box((0.085 * s, 0.115 * s, 0.005), 0.002, 1), "detail", at + r @ Vector((sx * 0.086 * s, 0, 0.006)), (0, 0, yaw), wooden("#5a2c20"))
        grid = []
        for j in range(2):
            y = (j - 0.5) * 0.21 * s
            grid.append([at + r @ Vector((sx * (0.002 + 0.16 * s * t), y, 0.012 + 0.024 * s * math.sin(math.pi * min(1, 0.22 + t * 0.78)) ** 0.8)) for t in (0, 0.12, 0.3, 0.55, 0.8, 1)])
        sheet(m, grid, "detail", lambda co, t: C("#cdbd98"), outward=lambda c: UP)
        for j in range(8):
            y = (0.085 - j * 0.024) * s
            w = rng.uniform(0.07, 0.115) * s
            pts = [at + r @ Vector((sx * (0.022 * s + w * t), y, 0.0135 + 0.024 * s * math.sin(math.pi * min(1, 0.22 + (0.022 * s + w * t) / (0.16 * s) * 0.78)) ** 0.8)) for t in (0, 0.35, 0.7, 1)]
            strip(m, pts, 0.0028 * s, "detail", lambda p, n: C("#42342a"), 0.0008, side=r @ Y)


def knife(m, at, d, L=0.24, up=UP):
    at, d = Vector(at), Vector(d).normalized()
    s = Vector(up).cross(d).normalized()
    tube(m, [at, at + d * L * 0.4], [0.011, 0.0125], "bark_dead", sides=6, colfn=lambda f, th, co: C("#6a4a30"), cap0="flat", cap1="flat")
    a, b = at + d * L * 0.4, at + d * L
    for q, n in (((a - s * 0.014, a + s * 0.014, b - d * 0.03 + s * 0.012, b - s * 0.012), Vector(up)),):
        for sg in (1, -1):
            p = q if (q[1] - q[0]).cross(q[2] - q[0]).dot(n) * sg > 0 else q[::-1]
            m.face([m.v(x + n * sg * 0.002) for x in p], [(0, 0), (1, 0), (1, 1), (0, 1)], [STEEL] * 4, "metal_iron", [n * sg] * 4)


def pot(m, at, r, inside, mat="gloss_water", lid=False):
    """Black iron cauldron with a rim, three feet and something in it."""
    at = Vector(at)
    lathe(m, at, [(0, 0.0), (r * 0.55, r * 0.04), (r * 0.9, r * 0.38), (r, r * 0.75), (r * 0.9, r * 1.15), (r * 0.82, r * 1.28), (r * 0.94, r * 1.36), (r * 0.92, r * 1.42), (r * 0.78, r * 1.36),
                  (r * 0.76, r * 1.2)], iron(C("#26262a")), "metal_iron", n=20)
    lathe(m, at + UP * r * 1.18, [(r * 0.84, 0), (r * 0.4, 0.004), (0, 0.006)], lambda co, n: mulc(inside, 0.85 + 0.5 * noise.noise(co * 40)), mat, n=16)
    for k in range(3):
        a = k * math.tau / 3 + 0.5
        d = Vector((math.cos(a), math.sin(a), 0))
        tube(m, [at + d * r * 0.7 + UP * r * 0.2, at + d * r * 0.85 - UP * r * 0.16], [r * 0.09, r * 0.06], "metal_iron", sides=6, colfn=lambda f, th, co: IRON, cap1="flat", cap_mat="metal_iron")


def moss_tufts(m, rng, pts, n=6):
    GC.grass_foot(m, rng, [Vector(p) for p in pts], n=n, spread=0.12)


# ================================================================ stations

def workbench(rng):
    """Thick plank top on log trestles, a pegboard of tools, a vice and work in progress."""
    m = M()
    H, L, D = 0.86, 1.9, 0.78
    for sx in (-1, 1):
        x = sx * (L / 2 - 0.22)
        for sy in (-1, 1):
            post(m, rng, (x + sx * 0.07, sy * (D / 2 - 0.02), 0.07), (x, sy * (D / 2 - 0.13), H - 0.06), 0.058)
            stone(m, rng, (x + sx * 0.075, sy * (D / 2 - 0.01), 0.04), (0.11, 0.1, 0.055), rng.uniform(0, 1), moss=0.5)
        beam(m, rng, (x, -D / 2 + 0.03, H - 0.1), (x, D / 2 - 0.03, H - 0.1), 0.09, 0.08, tint=DARK)
        beam(m, rng, (x + sx * 0.03, -D / 2 + 0.06, 0.3), (x + sx * 0.03, D / 2 - 0.06, 0.3), 0.06, 0.07, tint=DARK)
    beam(m, rng, (-L / 2 + 0.1, 0.0, 0.335), (L / 2 - 0.1, 0.0, 0.335), 0.28, 0.035, tint=GREY)
    for k in range(4):
        y = (k - 1.5) * D / 4
        beam(m, rng, (-L / 2 + rng.uniform(-0.04, 0.03), y, H), (L / 2 + rng.uniform(-0.03, 0.04), y, H), D / 4 - 0.006, 0.07, tint=[OAK, GREY, OAK, "#a88c6c"][k])
    top = H + 0.036
    # Board with pegs behind.
    for sx in (-1, 1):
        beam(m, rng, (sx * 0.8, D / 2 - 0.01, 0.5), (sx * 0.8, D / 2 - 0.01, 1.62), 0.075, 0.06, Y, DARK)
    for k in range(3):
        beam(m, rng, (-0.9, D / 2 - 0.05, 1.12 + k * 0.17), (0.9 + rng.uniform(-0.04, 0.04), D / 2 - 0.05, 1.12 + k * 0.17), 0.16, 0.025, Y, [GREY, OAK, GREY][k])
    by = D / 2 - 0.075
    for x in (-0.66, -0.4, -0.02, 0.3, 0.62):
        tube(m, [Vector((x, by + 0.02, 1.47)), Vector((x, by - 0.06, 1.485))], [0.011, 0.009], "bark_dead", sides=6, colfn=lambda f, th, co: C("#a88c68"), cap1="flat")
    hammer(m, rng, (-0.66, by - 0.02, 1.15), (0, 0, 1), up=-Y, L=0.35)
    # Bow saw on the board.
    for sx in (-1, 1):
        beam(m, rng, (-0.2 + sx * 0.2, by - 0.02, 1.16), (-0.2 + sx * 0.185, by - 0.02, 1.45), 0.026, 0.02, Y, "#a07850")
    beam(m, rng, (-0.39, by - 0.02, 1.32), (-0.01, by - 0.02, 1.32), 0.022, 0.018, Y, "#a07850")
    strip(m, [(-0.4, by - 0.02, 1.185), (0.0, by - 0.02, 1.185)], 0.014, "metal_iron", lambda p, n: STEEL, 0.0015, side=UP)
    tube(m, [Vector((-0.385, by - 0.02, 1.44)), Vector((-0.015, by - 0.02, 1.44))], [0.005] * 2, "bark_dead", sides=5, colfn=lambda f, th, co: C("#a08a5c"))
    for k in range(3):  # coil of rope on a peg
        ring = [Vector((0.3 + math.cos(a) * (0.08 + k * 0.004), by - 0.03 - k * 0.013, 1.385 + math.sin(a) * (0.1 + k * 0.004))) for a in [math.tau * j / 14 for j in range(15)]]
        tube(m, ring, [0.0095] * 15, "bark_dead", sides=5, colfn=lambda f, th, co: mulc(C("#b09a6c"), 0.8 + 0.3 * math.sin(f * 190)))
    tube(m, [Vector((0.6, by - 0.02, 1.15)), Vector((0.62, by - 0.02, 1.38))], [0.014, 0.01], "bark_dead", sides=6, colfn=lambda f, th, co: C("#8a6444"), cap0="flat")  # chisel
    strip(m, [(0.62, by - 0.02, 1.38), (0.629, by - 0.02, 1.5)], 0.012, "metal_iron", lambda p, n: STEEL, 0.003, side=X)
    # Vice at the left front, with a piece held in it.
    beam(m, rng, (-0.72, -D / 2 - 0.075, 0.6), (-0.72, -D / 2 - 0.075, H + 0.035), 0.2, 0.055, Y, "#a07c58")
    tube(m, [Vector((-0.72, -D / 2 + 0.05, 0.72)), Vector((-0.72, -D / 2 - 0.2, 0.72))], [0.022, 0.024], "bark_dead", sides=8, colfn=lambda f, th, co: C("#a88c68"), cap1="flat")
    tube(m, [Vector((-0.83, -D / 2 - 0.175, 0.69)), Vector((-0.61, -D / 2 - 0.175, 0.75))], [0.01, 0.01], "bark_dead", sides=6, colfn=lambda f, th, co: C("#c0a478"), cap0="flat", cap1="flat")
    beam(m, rng, (-0.72, -D / 2 - 0.02, 0.62), (-0.7, -D / 2 - 0.02, 1.17), 0.12, 0.03, Y, "#d8b88c")
    # On the top: the stone axe being made, a mallet, boards, shavings.
    axe = T3.gen_axe(random.Random(5))
    rot = Matrix.Translation((0.5, -0.06, top + 0.035)) @ Matrix.Rotation(0.5, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y")
    base = len(m.verts)
    m.verts += [rot @ v for v in axe.verts]
    r3 = rot.to_3x3()
    m.faces += [(tuple(base + i for i in f[0]), f[1], f[2], f[3], None if f[4] is None else tuple(r3 @ Vector(n) for n in f[4])) for f in axe.faces]
    hammer(m, rng, (-0.05, -0.28, top + 0.045), (-0.8, 0.55, 0), L=0.3, head=(0.05, 0.05, 0.045), mat="timber")
    for k in range(3):
        beam(m, rng, (-0.35, 0.17 + k * 0.012, top + 0.014 + k * 0.026), (0.3, 0.19 - k * 0.02, top + 0.014 + k * 0.026), 0.13, 0.024, tint="#d4b488")
    for _ in range(16):
        c = Vector((rng.gauss(-0.25, 0.3), rng.uniform(-0.36, -0.02), top + 0.004)) if rng.random() < 0.6 else Vector((rng.gauss(-0.5, 0.25), -D / 2 - rng.uniform(0.1, 0.4), 0.008))
        a = rng.uniform(0, 6)
        curl = [c + Matrix.Rotation(a, 3, "Z") @ Vector((0.014 * math.cos(t) + t * 0.004, 0, 0.014 + 0.014 * math.sin(t))) for t in [j * 0.9 for j in range(7)]]
        strip(m, curl, 0.009, "detail", lambda p, n: C("#d8bc90"), 0.0004, side=Matrix.Rotation(a, 3, "Z") @ Y)
    for k in range(3):  # stock on the lower shelf
        post(m, rng, (-0.5 + k * 0.02, -0.07 + k * 0.1, 0.4), (0.35, -0.06 + k * 0.09, 0.4), 0.045, mat="bark_pine", tint="#e0d6c8")
    moss_tufts(m, rng, [(-0.85, 0.38, 0), (0.9, -0.3, 0), (0.85, 0.42, 0)], 4)
    return m


def campfire(rng):
    """Eight stones, five logs, embers and a spit with roasting meat."""
    m = M()
    for k in range(8):
        a = math.tau * (k + rng.uniform(-0.12, 0.12)) / 8
        s = rng.uniform(0.85, 1.15)
        bm = W.rock_bm(rng, (0.185 * s, 0.14 * s, 0.14 * s), cuts=5, roughness=0.07, subdiv=3)
        bmesh.ops.transform(bm, matrix=Matrix.Translation((math.cos(a) * 0.53, math.sin(a) * 0.53, 0)) @ Matrix.Rotation(a + math.pi / 2, 4, "Z"), verts=bm.verts)
        bm.normal_update()
        m.add_bm(bm, "granite", box_uv(1.3), soot(rng, (0, 0, 0.1), 0.62, "#b4bcc4", 0.35, 0.8), sharp=math.radians(28))
        bm.free()
    lathe(m, (0, 0, 0.0), [(0.5, 0.004), (0.3, 0.03), (0, 0.045)], lambda co, n: mixc(C("#5a5651"), C("#201c19"), 0.5 + 0.8 * noise.noise(co * 9)), "detail", n=18, bump=0.08)
    coals(m, rng, (0, 0, 0.04), (0.3, 0.3, 0.07), 46, 0.042, 0.62)
    for k in range(5):
        a = math.tau * k / 5 + 0.35
        d = Vector((math.cos(a), math.sin(a), 0))
        char_log(m, rng, d * 0.44 + UP * 0.07, d * 0.04 + UP * 0.36 + rand_unit(rng) * 0.03, 0.05 * rng.uniform(0.85, 1.15))
    for sx in (-1, 1):
        b, t = Vector((sx * 0.8, 0.02, -0.12)), Vector((sx * 0.75, 0, 0.78))
        post(m, rng, b, t, 0.03, caps=(None, "flat"), sides=7)
        for s2 in (-1, 1):
            post(m, rng, t - UP * 0.04, t + Vector((0.02 * sx, s2 * 0.075, 0.14)), 0.02, sides=6)
    tube(m, [Vector((-0.98, 0, 0.83)), Vector((0, 0, 0.822)), Vector((0.98, 0, 0.83))], [0.016, 0.017, 0.015], "bark_dead", sides=7, colfn=lambda f, th, co: mixc(C("#c0a888"), C("#4a3a2c"), smooth01(1.2 - abs(co.x) * 3)),
         cap0="flat", cap1="flat")
    tube(m, [Vector((0.98, 0, 0.83)), Vector((1.0, 0.0, 0.72)), Vector((1.1, 0, 0.71))], [0.014] * 3, "bark_dead", sides=6, colfn=lambda f, th, co: C("#b89c78"), cap1="flat")
    roast = lambda co, n: mixc(C("#7a3c1c"), C("#24100a"), smooth01(0.5 - n.z * 0.35 + 1.3 * noise.noise(co * 17)))  # noqa: E731
    lathe(m, (-0.17, 0, 0.822), [(0.0, 0), (0.05, 0.005), (0.085, 0.07), (0.1, 0.15), (0.092, 0.22), (0.06, 0.29), (0.03, 0.32), (0.0, 0.325)], roast, "gloss_meat", n=18, axis=X, bump=0.14, seed=3.0)
    for s in (-1, 1):
        tube(m, [Vector((0.12, s * 0.03, 0.8)), Vector((0.2, s * 0.075, 0.755))], [0.017, 0.013], "detail", sides=7, colfn=lambda f, th, co: C("#d8ccb0"), cap1="flat", cap_mat="detail")
    post(m, rng, (-0.5, -0.95, 0.07), (0.15, -1.02, 0.065), 0.05, mat="bark_pine", tint="#e0d6c8")  # firewood to add
    post(m, rng, (-0.4, -0.84, 0.06), (0.2, -0.87, 0.055), 0.045, mat="bark_pine", tint="#e0d6c8")
    return m


def furnace(rng):
    """Bloomery: a tapering granite stack sealed with clay, glowing mouth, bellows, coal and ingot moulds."""
    m = M()
    H, rows = 1.5, 8
    rad = lambda z: 0.56 - 0.24 * smooth01(max(0, z - 0.45) / 1.05)  # noqa: E731
    h = H / rows
    heat = Vector((0, -0.5, 0.42))
    for j in range(rows):
        z = (j + 0.5) * h
        r = rad(z)
        n = max(7, round(math.tau * r / 0.31))
        for k in range(n):
            a = -math.pi / 2 + (k + (0.5 if j % 2 else 0.0)) * math.tau / n
            off = abs((a + math.pi / 2 + math.pi) % math.tau - math.pi) * r
            if z < 0.62 and off < 0.2:
                continue
            stone(m, rng, (math.cos(a) * r, math.sin(a) * r, z), (math.pi * r / n * 0.97, 0.115, h * 0.49), a + math.pi / 2, soot(rng, heat, 0.75) if j < 6 else soot(rng, (0, 0, H + 0.1), 0.4), 0.25 if j < 2 else 0.1)
    clay = lambda co, n: mixc(mulc(C("#6e5a48"), 0.8 + 0.5 * noise.noise(co * 6)), C("#1c1411"), max(0.75 * smooth01(1 - (co - heat).length / 0.6), 0.8 * smooth01((co.z - 1.3) * 5)))  # noqa: E731
    lathe(m, (0, 0.0, 0), [(rad(z) + 0.065, z) for z in [0.62 + k * 0.11 for k in range(8)]] + [(rad(H) + 0.06, H), (rad(H) - 0.1, H + 0.01), (rad(H) - 0.12, H - 0.25), (0, H - 0.26)], clay, "detail", n=22, bump=0.02)
    lathe(m, (0, 0.06, 0.0), [(0.44, 0), (0.44, 0.66)], lambda co, n: C("#0e0a08"), "detail", n=14)  # dark inside (seen from within the mouth)
    # Mouth: jambs, lintel and the fire.
    for sx in (-1, 1):
        stone(m, rng, (sx * 0.26, -0.56, 0.27), (0.085, 0.13, 0.27), 0, soot(rng, heat, 0.5))
    stone(m, rng, (0, -0.565, 0.625), (0.37, 0.14, 0.095), 0, soot(rng, heat, 0.5))
    stone(m, rng, (0, -0.63, 0.035), (0.4, 0.2, 0.045), 0, soot(rng, heat, 0.5))
    place(m, _bm_box((0.2, 0.02, 0.27), 0), "detail", (0, -0.36, 0.3), (0, 0, 0), lambda co, n: C("#180b06"))
    coals(m, rng, (0, -0.5, 0.08), (0.17, 0.12, 0.24), 75, 0.05, 0.85)
    coals(m, rng, (0, 0, H - 0.22), (0.18, 0.18, 0.08), 26, 0.05, 0.7)
    # Bellows on the right.
    bx = Vector((0.98, 0.02, 0.34))
    for s, z in ((1, 0.15), (-1, -0.11)):
        bm = bmesh.new()
        pts = [(-0.3, 0.035)] + [(-0.26 + 0.54 * t, 0.045 + 0.145 * math.sin(math.pi * t ** 1.35) ** 0.8) for t in [k / 11 for k in range(12)]] + [(0.31, 0.03), (0.44, 0.028)]
        ring = [Vector((x, y, 0)) for x, y in pts] + [Vector((x, -y, 0)) for x, y in reversed(pts)]
        f = bm.faces.new([bm.verts.new(p) for p in ring])
        ex = bmesh.ops.extrude_face_region(bm, geom=[f])
        bmesh.ops.translate(bm, verts=[e for e in ex["geom"] if isinstance(e, bmesh.types.BMVert)], vec=(0, 0, 0.028))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        place(m, bm, "timber", bx + UP * z, (0, -0.13 if s > 0 else 0.0, 0), wooden("#a07c58"), uv=0.6)
    grid = []
    folds = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
    for j, t in enumerate(folds):
        row = []
        for k in range(21):
            a = math.tau * k / 20
            rr = 0.155 - (0.028 if j % 2 else 0.0)
            x, y = math.cos(a) * rr * 1.42 + 0.05, math.sin(a) * rr
            zt = 0.15 + x * 0.13
            row.append(bx + Vector((x, y, -0.085 + (zt + 0.085) * t)))
        grid.append(row)
    sheet(m, grid, "suede", lambda co, t: mulc(C("#8a5c3c"), 0.75 + 0.3 * math.cos(t * 5 * math.pi)), uv_scale=0.5, outward=lambda c: Vector((c.x - bx.x - 0.05, c.y - bx.y, 0)))
    tube(m, [bx + Vector((-0.28, 0, 0.03)), bx + Vector((-0.5, 0, 0.0))], [0.045, 0.026], "metal_iron", sides=9, colfn=lambda f, th, co: IRON)
    for sx in (-0.2, 0.2):
        beam(m, rng, bx + Vector((sx, -0.17, -0.34)), bx + Vector((sx, 0.17, -0.34)), 0.07, 0.07, tint=DARK)
        for sy in (-1, 1):
            post(m, rng, bx + Vector((sx, sy * 0.13, -0.33)), bx + Vector((sx, sy * 0.1, -0.11)), 0.03, sides=7)
    # Coal heap and moulds with a finished ingot.
    coals(m, rng, (-0.82, -0.35, 0.0), (0.26, 0.22, 0.14), 42, 0.062, 0.0)
    for k, (x, y) in enumerate(((0.5, -0.86), (0.74, -0.8))):
        place(m, _bm_box((0.095, 0.16, 0.04), 0.012), "detail", (x, y, 0.04), (0, 0, 0.15), clay)
        place(m, _bm_box((0.06, 0.12, 0.01), 0.004, 1), "glow_ember" if k == 0 else "metal_copper", (x, y, 0.078), (0, 0, 0.15), (lambda co, n: C("#e8641c")) if k == 0 else (lambda co, n: C("#b0623a")))
    tube(m, [Vector((-0.42, -0.83, 0.02)), Vector((-0.5, -0.56, 0.5)), Vector((-0.54, -0.42, 0.78))], [0.011, 0.011, 0.013], "metal_iron", sides=7, colfn=lambda f, th, co: IRON, cap0="flat", cap1="flat", cap_mat="metal_iron")  # poker
    moss_tufts(m, rng, [(0.3, 0.62, 0), (-0.55, 0.35, 0)], 4)
    return m


def tanning_rack(rng):
    """Lashed log frame with a hide stretched on cords, a fur over the rail, a tub and a scraper."""
    m = M()
    Wd, Hh = 1.75, 2.05
    lean = lambda z: 0.13 * z / Hh  # noqa: E731
    bar = [0.28, 1.86]
    for sx in (-1, 1):
        post(m, rng, (sx * Wd / 2, 0.0, -0.1), (sx * Wd / 2, lean(Hh), Hh), 0.052, caps=(None, "flat"))
        post(m, rng, (sx * (Wd / 2 + 0.03), 0.78, -0.08), (sx * Wd / 2, lean(1.8) + 0.02, 1.83), 0.04, caps=(None, "flat"), sides=8)
        for z in bar:
            cord(m, (sx * Wd / 2, lean(z) - 0.005, z), Vector((sx * 0.6, 0.1, 1)), 0.07, 5, 0.009)
    for z in bar:
        post(m, rng, (-Wd / 2 - 0.16, lean(z) - 0.06, z), (Wd / 2 + 0.16, lean(z) - 0.06, z), 0.042)
    # The hide: silhouette of a skin, laced to the frame.
    zc, hh = 1.07, 0.66
    half = [(-1.0, 0.17), (-0.93, 0.3), (-0.84, 0.64), (-0.72, 0.66), (-0.58, 0.47), (-0.3, 0.42), (0.0, 0.42), (0.3, 0.44), (0.52, 0.5), (0.66, 0.63), (0.78, 0.6), (0.86, 0.32), (0.95, 0.17), (1.02, 0.12)]
    grid, rim = [], []
    for j, (t, w) in enumerate(half):
        row = []
        for i in range(13):
            u = i / 6 - 1
            z = zc + hh * t + 0.03 * math.sin(u * 6 + j)
            row.append(Vector((u * w * (1 + 0.04 * math.sin(j * 2.3)), lean(z) - 0.055 - 0.035 * (1 - u * u) * (1 - t * t) + 0.008 * noise.noise(Vector((u * 3, t * 4, 2))), z)))
        grid.append(row)
    spine = lambda co, t: mixc(mixc(C("#d8b48c"), C("#7c5030"), smooth01(1.9 * max(abs(co.x), abs(co.z - zc) * 0.75) - 0.25 + 0.6 * noise.noise(co * 5))), C("#8a5c3c"), 0.4 * smooth01(1 - abs(co.x) * 10))  # noqa: E731
    sheet(m, grid, "suede", spine, uv_scale=0.8, outward=lambda c: -Y, back=mulc(C("#7a5638"), 0.8))
    string = lambda f, th, co: C("#b8a478")  # noqa: E731
    for j in (1, 2, 3, 5, 7, 9, 10, 11):
        for i, sx in ((0, -1), (12, 1)):
            p = grid[j][i]
            q = Vector((sx * Wd / 2, lean(p.z + 0.06 * (p.z - zc)) - 0.04, p.z + 0.12 * (p.z - zc)))
            tube(m, [p + Vector((-sx * 0.025, -0.006, 0)), q], [0.006, 0.006], "bark_dead", sides=5, colfn=string)
            cord(m, q + Vector((0, 0.03, 0)), UP, 0.058, 2, 0.006)
    for i in (2, 4, 6, 8, 10):
        for row, z in ((0, bar[0]), (13, bar[1])):
            p = grid[row][i]
            q = Vector((p.x * 2.2, lean(z) - 0.06, z))
            tube(m, [p + UP * (0.025 if row == 0 else -0.025) - Y * 0.006, q], [0.006, 0.006], "bark_dead", sides=5, colfn=string)
            cord(m, q, X, 0.048, 2, 0.006)
    # Tub of bark liquor with a hide soaking, stones at the feet, scraper.
    at = Vector((0.98, -0.55, 0))
    bucket(m, rng, at, 0.25, 0.32, fill=None)
    lathe(m, at + UP * 0.25, [(0.245, 0), (0, 0.003)], lambda co, n: C("#3a2010"), "gloss_water", n=14)
    flap = [[at + Vector((-0.1 + 0.2 * i / 3, -0.1 - 0.17 * s + 0.02 * math.sin(i * 2), z)) for i in range(4)] for s, z in ((0, 0.25), (0.55, 0.33), (0.85, 0.345), (1.08, 0.3), (1.14, 0.16), (1.16, 0.1))]
    sheet(m, flap, "suede", lambda co, t: mulc(C("#8a5c3a"), 0.8), uv_scale=0.5, outward=lambda c: Vector((0, -1, 0.6)), back=C("#5a3a24"))
    for sx in (-1, 1):
        stone(m, rng, (sx * Wd / 2 + 0.02, -0.09, 0.05), (0.12, 0.09, 0.07), rng.uniform(0, 1), moss=0.5)
    log = Vector((-0.75, -0.6, 0.1))
    post(m, rng, log - X * 0.38, log + X * 0.38, 0.1, mat="bark_oak", tint="#e0d6c8")
    strip(m, [log + Vector((-0.14, -0.02, 0.106)), log + Vector((-0.05, -0.02, 0.112)), log + Vector((0.05, -0.02, 0.112)), log + Vector((0.14, -0.02, 0.106))], 0.02, "metal_iron", lambda p, n: STEEL, 0.003)
    for sx in (-1, 1):
        tube(m, [log + Vector((sx * 0.14, -0.02, 0.112)), log + Vector((sx * 0.23, -0.02, 0.116))], [0.013, 0.014], "bark_dead", sides=7, colfn=lambda f, th, co: C("#8a6444"), cap1="flat")
    moss_tufts(m, rng, [(-Wd / 2, 0.1, 0), (Wd / 2, 0.15, 0), (Wd / 2, 0.75, 0)], 4)
    return m


def alchemy_table(rng):
    """Crooked table with glowing flasks, a copper still over a flame, mortar, book and drying herbs."""
    m = M()
    H, L, D = 0.84, 1.55, 0.72
    for sx in (-1, 1):
        for sy in (-1, 1):
            beam(m, rng, (sx * (L / 2 - 0.12), sy * (D / 2 - 0.1), 0), (sx * (L / 2 - 0.14), sy * (D / 2 - 0.12), H - 0.05), 0.085, 0.085, Y, DARK)
        beam(m, rng, (sx * (L / 2 - 0.13), -D / 2 + 0.1, 0.2), (sx * (L / 2 - 0.13), D / 2 - 0.1, 0.2), 0.05, 0.07, tint=DARK)
    for sy in (-1, 1):
        beam(m, rng, (-L / 2 + 0.1, sy * (D / 2 - 0.1), H - 0.1), (L / 2 - 0.1, sy * (D / 2 - 0.1), H - 0.1), 0.04, 0.11, tint=DARK)
    beam(m, rng, (-L / 2 + 0.09, 0, 0.245), (L / 2 - 0.09, 0, 0.245), 0.4, 0.03, tint="#8a7258")
    for k in range(4):
        y = (k - 1.5) * D / 4
        beam(m, rng, (-L / 2 + rng.uniform(-0.03, 0.03), y, H), (L / 2 + rng.uniform(-0.03, 0.03), y, H), D / 4 - 0.004, 0.055, tint=["#94785a", "#866c52", "#9c8062", "#8a7056"][k])
    top = H + 0.028
    # Gallows behind with herbs.
    for sx in (-1, 1):
        post(m, rng, (sx * (L / 2 - 0.08), D / 2 - 0.02, 0.3), (sx * (L / 2 - 0.05), D / 2 - 0.02, 1.85), 0.034, sides=8)
    post(m, rng, (-L / 2 - 0.1, D / 2 - 0.02, 1.8), (L / 2 + 0.1, D / 2 - 0.02, 1.82), 0.03, sides=8)
    beam(m, rng, (-L / 2 + 0.04, D / 2 - 0.06, 1.26), (L / 2 - 0.04, D / 2 - 0.06, 1.26), 0.15, 0.026, tint="#9c8062")
    looks = [("lance", ("#6f8a46", "#58743c")), ("ragged", ("#8a5a44", "#a06a48")), ("petal", ("#8a78b8", "#7464a0")), ("frost", ("#a8c4c0", "#8cb0ac")), ("strap", ("#8c8a50", "#a09a5c"))]
    for k, (cell, tones) in enumerate(looks):
        x = -0.6 + k * 0.3
        tube(m, [Vector((x, D / 2 - 0.02, 1.79)), Vector((x, D / 2 - 0.03, 1.72))], [0.004, 0.004], "bark_dead", sides=4, colfn=lambda f, th, co: C("#a08a5c"))
        herb_bundle(m, rng, (x, D / 2 - 0.03, 1.72), rng.uniform(0.27, 0.34), cell, tones)
    sy = D / 2 - 0.07
    for x, r, kind, lv in ((-0.6, 0.048, "red", 0.7), (-0.46, 0.036, "amber", 0.8), (0.5, 0.05, "violet", 0.6), (0.62, 0.034, "green", 0.75)):
        flask(m, (x, sy, 1.274), r, kind, lv)
    for k, x in enumerate((-0.3, -0.16, -0.01)):  # clay jars
        lathe(m, (x, sy, 1.274), [(0, 0), (0.035, 0), (0.052, 0.035), (0.046, 0.08), (0.03, 0.095), (0.036, 0.105), (0, 0.11)], lambda co, n, c=C(["#8a5a40", "#6c6a5c", "#946848"][k]): mulc(c, 0.75 + 0.3 * n.z + 0.3 * noise.noise(co * 20)), "detail", n=14)
    R_ = random.Random(8)
    for dx, l in ((0.18, 0.12), (0.215, 0.085), (0.25, 0.1)):
        crystal(m, R_, (dx, sy, 1.272), UP + X * (dx - 0.21) * 4, l, 0.017, C("#7c5cd0"))
    # Copper still: boiler on a tripod, flame, bent pipe into a flask.
    s = Vector((-0.36, 0.0, top))
    cop = lambda co, n: mulc(C("#b4683e"), 0.7 + 0.4 * max(0, n.z) + 0.5 * noise.noise(co * 13))  # noqa: E731
    lathe(m, s + UP * 0.12, [(0, 0), (0.07, 0.005), (0.115, 0.05), (0.12, 0.1), (0.09, 0.155), (0.045, 0.185), (0.04, 0.21), (0.062, 0.235), (0.055, 0.275), (0.02, 0.3), (0, 0.302)], cop, "metal_copper", n=20)
    hoop(m, s + UP * 0.1, 0.1, 0.014)
    for k in range(3):
        a = k * math.tau / 3 + 0.5
        d = Vector((math.cos(a), math.sin(a), 0))
        tube(m, [s + d * 0.105 + UP * 0.1, s + d * 0.125], [0.007, 0.007], "metal_iron", sides=5, colfn=lambda f, th, co: IRON)
    lathe(m, s, [(0, 0), (0.04, 0), (0.045, 0.02), (0.03, 0.035), (0, 0.035)], iron(BRASS), "metal_gold", n=12)
    lathe(m, s + UP * 0.035, [(0, 0), (0.018, 0.016), (0.013, 0.04), (0, 0.075)], lambda co, n: C("#ffb860"), "glow_flame", n=8)
    pts = [s + Vector(p) for p in ((0.0, 0, 0.41), (0.04, 0, 0.445), (0.11, 0, 0.44), (0.19, 0, 0.36), (0.25, -0.01, 0.26), (0.275, -0.01, 0.2))]
    tube(m, pts, [0.018, 0.017, 0.015, 0.012, 0.01, 0.009], "metal_copper", sides=8, colfn=lambda f, th, co: C("#b4683e"))
    flask(m, s + Vector((0.275, -0.01, 0)), 0.062, "green", 0.7, 1.75)
    # Mortar and pestle, book, candles, loose shards.
    mo = Vector((0.16, -0.2, top))
    lathe(m, mo, [(0, 0), (0.05, 0), (0.045, 0.015), (0.07, 0.05), (0.08, 0.095), (0.068, 0.095), (0.045, 0.045), (0, 0.04)], lambda co, n: mulc(C("#a4a6a4"), 0.7 + 0.3 * n.z + 0.4 * noise.noise(co * 25)), "granite", n=16, bump=0.03)
    tube(m, [mo + Vector((0.005, 0, 0.05)), mo + Vector((0.075, 0.03, 0.165))], [0.02, 0.013], "granite", sides=8, colfn=lambda f, th, co: C("#c0c0ba"), cap1="flat", cap_mat="granite")
    book(m, rng, (0.5, -0.08, top), 0.22, 1.05)
    candle(m, (0.7, 0.16, top), 0.11)
    candle(m, (0.655, 0.21, top), 0.065)
    flask(m, (0.27, 0.1, top), 0.052, "violet", 0.65)
    for k in range(3):
        crystal(m, R_, (-0.65 + k * 0.045, -0.2 + 0.03 * (k % 2), top - 0.004), UP + X * (k - 1) * 0.5, 0.15 - 0.03 * k, 0.026 - 0.004 * k, C("#5a68d8"))
    for k in range(6):
        blade(m, (0.02 + rng.gauss(0, 0.05), -0.26 + rng.gauss(0, 0.02), top + 0.006 + k * 0.002), Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0.05)), UP, 0.1, 0.03, "lance", C("#4c6a34"), C("#7c9a50"))
    bucket(m, rng, (-0.35, 0.0, 0.262), 0.12, 0.2)
    for x, q, k in ((0.1, 0.1, 0.0), (0.33, 0.085, 5.0)):  # tied sacks
        lathe(m, (x, 0.02, 0.26), [(0, 0), (q * 0.8, 0), (q * 1.05, q * 0.5), (q, q * 1.1), (q * 0.6, q * 1.6), (q * 0.28, q * 1.8), (q * 0.45, q * 2.15), (0, q * 2.0)],
              lambda co, n: mulc(C("#a89474"), 0.65 + 0.3 * n.z + 0.4 * noise.noise(co * 14)), "suede", n=14, bump=0.12, seed=k)
        cord(m, (x, 0.02, 0.26 + q * 1.8), UP, q * 0.3, 2, 0.005)
    return m


def loft(m, rings, mat, col, at=Vector(), yaw=0.0, sharp=35):
    """Closed body through rectangular rings (x half, y half, z, x offset), with clipped corners."""
    bm = bmesh.new()
    rows = []
    for hx, hy, z, ox in rings:
        c = min(hx, hy) * 0.22
        rows.append([bm.verts.new((ox + x, y, z)) for x, y in ((hx - c, -hy), (hx, -hy + c), (hx, hy - c), (hx - c, hy), (-hx + c, hy), (-hx, hy - c), (-hx, -hy + c), (-hx + c, -hy))])
    for a, b in zip(rows, rows[1:]):
        for k in range(8):
            bm.faces.new((a[k], a[(k + 1) % 8], b[(k + 1) % 8], b[k]))
    bm.faces.new(rows[0][::-1])
    bm.faces.new(rows[-1])
    place(m, bm, mat, at, (0, 0, yaw), col, uv=0.4, sharp=math.radians(sharp))


def anvil(rng):
    """A forged anvil on a banded oak block set in stones, with hammer, tongs, a hot blade and a quenching tub."""
    m = M()
    ring = lambda f, th, co: mulc(C("#d8ccbc"), 0.6 + 0.4 * min(1, co.z / 0.4))  # noqa: E731
    tube(m, [Vector((0, 0, -0.05)), Vector((0, 0, 0.15)), Vector((0.005, 0, 0.36)), Vector((0, 0, 0.52))], [0.345, 0.315, 0.295, 0.29], "bark_oak", sides=16, colfn=ring, cap1="flat", rfn=lambda i, th: 1 + 0.04 * math.sin(th * 5) + 0.02 * math.sin(th * 9))
    for z, r in ((0.13, 0.333), (0.42, 0.306)):
        hoop(m, (0, 0, z), r, 0.045, 24, thick=0.012)
        for k in range(6):
            a = k * math.tau / 6 + 0.3
            ball(m, Vector((math.cos(a) * (r + 0.014), math.sin(a) * (r + 0.014), z)), 0.012, STEEL, "metal_iron", sub=1)
    for k in range(10):
        a = k * math.tau / 10 + rng.uniform(-0.1, 0.1)
        stone(m, rng, (math.cos(a) * 0.45, math.sin(a) * 0.45, 0.06), (0.125, 0.095, rng.uniform(0.07, 0.1)), a + math.pi / 2, moss=0.45, tilt=0.12)
    worn = lambda co, n: mixc(mulc(C("#36373b"), 0.8 + 0.6 * noise.noise(co * 11)), C("#9a9da2"), smooth01((n.z - 0.7) * 3) * smooth01((co.z - 0.8) * 20) * 0.8)  # noqa: E731
    at = Vector((0.0, 0, 0.525))
    loft(m, [(0.2, 0.125, 0, 0), (0.2, 0.125, 0.035, 0), (0.165, 0.1, 0.06, 0), (0.1, 0.066, 0.11, 0), (0.095, 0.062, 0.16, 0), (0.15, 0.078, 0.205, 0.01), (0.235, 0.085, 0.235, 0.02), (0.24, 0.085, 0.325, 0.02)], "metal_iron", worn, at)
    loft(m, [(0.04, 0.07, 0.225, -0.235), (0.045, 0.072, 0.31, -0.235)], "metal_iron", worn, at)
    bm = bmesh.new()  # horn
    rows = []
    for j in range(9):
        t = j / 8
        x = -0.27 - 0.27 * t
        r = 0.066 * (1 - t) ** 0.65 + 0.005
        rows.append([bm.verts.new((x, math.cos(a) * r, 0.262 + 0.045 * t + math.sin(a) * r * 0.72)) for a in [k * math.tau / 14 for k in range(14)]])
    for a, b in zip(rows, rows[1:]):
        for k in range(14):
            bm.faces.new((a[k], a[(k + 1) % 14], b[(k + 1) % 14], b[k]))
    bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    place(m, bm, "metal_iron", at, col=worn, uv=0.4)
    place(m, _bm_box((0.013, 0.013, 0.001), 0), "detail", at + Vector((0.21, 0.02, 0.3262)), col=lambda co, n: C("#060606"))
    top = at.z + 0.325
    for sx in (-1, 1):  # spikes holding the foot
        for sy in (-1, 1):
            tube(m, [at + Vector((sx * 0.185, sy * 0.145, -0.02)), at + Vector((sx * 0.175, sy * 0.12, 0.05))], [0.01, 0.013], "metal_iron", sides=6, colfn=lambda f, th, co: IRON, cap1="flat", cap_mat="metal_iron")
    hot = lambda p, n: mixc(C("#ff9a30"), C("#5a2018"), smooth01((p.x - 0.0) * 4.5))  # noqa: E731
    strip(m, [(-0.13, -0.02, top + 0.004), (-0.02, -0.015, top + 0.004)], 0.019, "glow_ember", lambda p, n: C("#ff7a20"), 0.005)
    strip(m, [(-0.02, -0.015, top + 0.004), (0.2, -0.005, top + 0.004)], 0.02, "metal_iron", hot, 0.005)
    strip(m, [(0.2, -0.005, top + 0.004), (0.34, 0.0, top + 0.004)], 0.01, "metal_iron", lambda p, n: IRON, 0.005)
    hammer(m, rng, (0.3, -0.17, top + 0.032), (-0.93, 0.5, 0), L=0.36, head=(0.045, 0.05, 0.034))
    # Tongs hung on the block, the tub, stock on the ground.
    for s in (-1, 1):
        tube(m, [Vector((s * 0.035 + 0.05, -0.36, 0.06)), Vector((s * 0.022 + 0.05, -0.345, 0.3)), Vector((-s * 0.004 + 0.05, -0.335, 0.4)), Vector((-s * 0.028 + 0.05, -0.335, 0.46)), Vector((-s * 0.008 + 0.05, -0.335, 0.52))],
             [0.008, 0.009, 0.01, 0.01, 0.008], "metal_iron", sides=6, colfn=lambda f, th, co: C("#4c4d52"), cap0="flat", cap1="flat", cap_mat="metal_iron")
    bucket(m, rng, (0.74, -0.12, 0), 0.2, 0.36)
    for k in range(4):
        place(m, _bm_box((0.045, 0.11, 0.024), 0.01, 1), "metal_iron", (-0.66 + (k % 2) * 0.12 + (0.06 if k > 2 else 0), -0.28, 0.026 + (k // 2) * 0.05), (0, 0, 0.25 + 0.2 * (k // 2)), iron(C("#6c6e74")))
    moss_tufts(m, rng, [(0.3, 0.5, 0), (-0.45, 0.35, 0)], 4)
    return m


def enchanting_table(rng):
    """Root-legged altar: a rune ring round an ancient disc, a great crystal held by roots, shards and candles."""
    m = M()
    H, RR = 0.82, 0.62
    bark = lambda f, th, co: mulc(C("#8a7460"), 0.55 + 0.55 * min(1, max(0, co.z / 0.7)))  # noqa: E731
    for k in range(5):  # legs: thick roots winding from the ground into the top
        a0 = k * math.tau / 5 + 0.3
        pts, rad = [], []
        for j in range(8):
            t = j / 7
            a = a0 + 0.9 * t
            r = 0.62 * (1 - t) ** 1.6 + 0.2 + 0.2 * smooth01((t - 0.55) * 2.4)
            pts.append(Vector((math.cos(a) * r, math.sin(a) * r, -0.04 + (H - 0.06) * t ** 0.8)))
            rad.append(0.05 + 0.03 * math.sin(math.pi * t))
        tube(m, pts, [0.02] + rad[1:], "bark_oak", sides=9, colfn=bark, rng=rng)
        for s in (-1, 1):
            b = pts[1]
            d = Vector((math.cos(a0 + s * 0.7), math.sin(a0 + s * 0.7), -0.12))
            tube(m, [pts[2], b + d * 0.08, b + d * 0.26 - UP * 0.03], [0.035, 0.028, 0.006], "bark_oak", sides=7, colfn=bark)
    n = 14  # timber rim
    for k in range(n):
        a, b = k * math.tau / n, (k + 1) * math.tau / n
        for r, w, t, z, tint in ((RR, 0.15, 0.085, H, "#94785c"),):
            beam(m, rng, (math.cos(a) * r, math.sin(a) * r, z), (math.cos(b) * r, math.sin(b) * r, z), w, t, tint=tint, ends=False, bevel=0.01)
    hoop(m, (0, 0, H), RR + 0.078, 0.03, 28, BRASS, thick=0.01, mat="metal_gold")
    rock = lambda co, nn: mulc(C("#8e938c"), 0.72 + 0.3 * nn.z + 0.35 * noise.noise(co * 8))  # noqa: E731
    lathe(m, (0, 0, H - 0.05), [(0, 0), (0.5, 0), (0.555, 0.03), (0.555, 0.105), (0.53, 0.118), (0.5, 0.11), (0.31, 0.11), (0.3, 0.118), (0, 0.118)], rock, "granite", n=36)
    top = H + 0.06
    for k in range(10):
        a = k * math.tau / 10
        d = Vector((math.cos(a), math.sin(a), 0))
        glyph(m, rng, d * 0.405 + UP * (top - 0.0005), Vector((-d.y, d.x, 0)) * -1, d, UP, 0.062, 0.0125)
    for r in (0.325, 0.485):  # glowing grooves
        pts = [Vector((math.cos(a) * r, math.sin(a) * r, top + 0.0015)) for a in [k * math.tau / 48 for k in range(49)]]
        strip(m, pts, 0.0038, "glow_rune", lambda p, nn: C("#1c6c60"), 0.0015)
    # The great crystal above the disc, claws of root round it.
    c = Vector((0, 0.14, top + 0.34))
    r2 = random.Random(21)
    hue = C("#7c5cd0")
    crystal(m, r2, c - UP * 0.1, UP, 0.36, 0.085, hue)
    crystal(m, r2, c - UP * 0.02, -UP + X * 0.05, 0.2, 0.08, hue)
    for k in range(4):
        a = k * math.tau / 4 + math.pi / 4
        d = Vector((math.cos(a), math.sin(a), 0))
        s = Vector((-d.y, d.x, 0))
        o = Vector((0, 0.14, top - 0.02))
        tube(m, [o + d * 0.2, o + d * 0.205 + s * 0.04 + UP * 0.12, o + d * 0.17 + s * 0.05 + UP * 0.25, o + d * 0.125 + s * 0.02 + UP * 0.36, o + d * 0.105 - s * 0.02 + UP * 0.45], [0.032, 0.024, 0.019, 0.013, 0.003], "bark_oak", sides=8,
             colfn=lambda f, th, co: mulc(C("#8a7460"), 0.75))
    for k in range(3):  # shards floating round it
        a = k * math.tau / 3 + 0.5
        crystal(m, r2, c + Vector((math.cos(a) * 0.27, math.sin(a) * 0.2, 0.12 + 0.07 * k)), UP + X * 0.2 * (k - 1), 0.085, 0.017, C("#5a68d8"))
    for k in range(5):  # crystals growing between the roots
        a = k * math.tau / 5 - 0.25
        p = Vector((math.cos(a) * 0.5, math.sin(a) * 0.5, -0.02))
        for j in range(3):
            crystal(m, r2, p + Vector((r2.uniform(-0.05, 0.05), r2.uniform(-0.05, 0.05), -0.02)), UP + rand_unit(r2) * 0.45, r2.uniform(0.12, 0.26), r2.uniform(0.02, 0.036), C(R.HUES[(k + j) % 3]))
    book(m, rng, (0, -0.15, top + 0.002), 0.0, 1.0)
    for a, h in ((-0.45, 0.14), (-0.32, 0.08), (3.5, 0.12), (3.62, 0.07)):
        candle(m, (math.cos(a) * 0.62, math.sin(a) * 0.62, H + 0.043), h, 0.019)
    # Two broken pieces of the ancient gold ring.
    for a in (2.0, 5.35):
        arc = [Vector((math.cos(a + t) * 0.6, math.sin(a + t) * 0.6, H + 0.052)) for t in [0.07 * j for j in range(7)]]
        strip(m, arc, 0.035, "metal_gold", lambda p, nn: BRASS, 0.01)
        strip(m, arc, 0.012, "glow_rune", lambda p, nn: C("#1c6c60"), 0.0115)
    W.add_rock(m, rng, (0.18, 0.15, 0.09), offset=Vector((0.6, 0.42, 0)), moss=0.8, cuts=5, subdiv=2)
    moss_tufts(m, rng, [(0.75, -0.1, 0), (-0.7, 0.3, 0), (-0.3, -0.75, 0)], 4)
    return m


def cooking_station(rng):
    """Waist-high stone hearth with a cauldron on an iron crane, a grate with a pan and a plank counter."""
    m = M()
    H = 0.8
    x0, x1, d = -0.95, 0.25, 0.42
    fire = Vector((-0.35, -0.3, 0.45))
    dirt = soot(rng, fire, 0.7)
    wall(m, rng, x0, x1, d - 0.1, 0, H, 0.2, 0.2, W.rock_colour(rng, 0.3, tint="#c4c6c8"))
    wall(m, rng, -d, d - 0.2, -x0 - 0.1, 0, H, 0.2, 0.2, dirt, along=Y)
    wall(m, rng, -d, d - 0.2, -x1 + 0.1, 0, H, 0.2, 0.2, dirt, along=Y)
    wall(m, rng, x0 + 0.2, x1 - 0.2, -d + 0.1, 0, 0.2, 0.2, 0.2, dirt)
    place(m, _bm_box(((x1 - x0) / 2 - 0.18, d - 0.17, 0.09), 0), "detail", ((x0 + x1) / 2, 0, 0.1), col=C("#1a1512"))
    coals(m, rng, (-0.35, -0.02, 0.18), (0.36, 0.24, 0.09), 62, 0.05, 0.6)
    for k in range(3):
        char_log(m, rng, (-0.7 + k * 0.25, -0.27, 0.23), (-0.42 + k * 0.12, 0.14, 0.34), 0.045)
    # Chimney breast behind with the crane.
    wall(m, rng, x0 + 0.02, x1 - 0.02, d - 0.08, H, 1.4, 0.2, 0.2, soot(rng, (-0.35, 0.2, 0.95), 0.55))
    wall(m, rng, x0 + 0.22, x1 - 0.22, d - 0.07, 1.4, 1.8, 0.22, 0.2, W.rock_colour(rng, 0.35, tint="#c4c6c8"))
    stone(m, rng, (-0.35, d - 0.12, 1.39), (0.62, 0.17, 0.04), moss=0.15)
    ir = lambda f, th, co: IRON  # noqa: E731
    for k in range(7):  # grate
        x = -0.72 + k * 0.045
        tube(m, [Vector((x, -d - 0.02, H + 0.015)), Vector((x, 0.24, H + 0.015))], [0.009, 0.009], "metal_iron", sides=6, colfn=ir, cap0="flat", cap1="flat", cap_mat="metal_iron")
    for y in (-d + 0.04, 0.2):
        beam_y = [Vector((x0 + 0.04, y, H + 0.004)), Vector((x1 - 0.04, y, H + 0.004))]
        tube(m, beam_y, [0.012, 0.012], "metal_iron", sides=6, colfn=ir, cap0="flat", cap1="flat", cap_mat="metal_iron")
    pan = Vector((-0.58, -0.14, H + 0.027))
    lathe(m, pan, [(0, 0), (0.105, 0), (0.13, 0.04), (0.122, 0.04), (0.1, 0.008), (0, 0.008)], iron(C("#26262a")), "metal_iron", n=20)
    tube(m, [pan + Vector((0.0, -0.125, 0.033)), pan + Vector((-0.02, -0.36, 0.07))], [0.011, 0.012], "metal_iron", sides=7, colfn=ir, cap1="flat", cap_mat="metal_iron")
    meat = lambda co, n: mixc(C("#9a4a28"), C("#4a2010"), smooth01(0.4 + noise.noise(co * 22)))  # noqa: E731
    for x, y, r in ((-0.035, 0.02, 0.045), (0.045, -0.02, 0.038)):
        lathe(m, pan + Vector((x, y, 0.008)), [(0, 0), (r, 0.003), (r * 0.95, 0.018), (0, 0.024)], meat, "gloss_meat", n=12, bump=0.15, seed=x * 60)
    px, py = -0.1, 0.18
    tube(m, [Vector((px + 0.24, py + 0.02, H)), Vector((px + 0.24, py + 0.02, 1.34)), Vector((px + 0.22, py - 0.05, 1.36)), Vector((px + 0.05, -0.1, 1.36)), Vector((px, -0.14, 1.34)), Vector((px, -0.14, 1.3))], [0.016, 0.016, 0.015, 0.013, 0.011, 0.01], "metal_iron", sides=8, colfn=ir)
    tube(m, [Vector((px + 0.235, py, 1.12)), Vector((px + 0.1, -0.03, 1.35))], [0.01, 0.01], "metal_iron", sides=6, colfn=ir)
    ca = Vector((px, -0.14, 0.87))
    pot(m, ca, 0.17, C("#8a5424"))
    hp = [ca + Vector((math.cos(t) * 0.155, 0, 0.225 + math.sin(t) * 0.17)) for t in [math.pi * k / 10 for k in range(11)]]
    tube(m, hp, [0.0075] * 11, "metal_iron", sides=6, colfn=ir)
    tube(m, [ca + UP * 0.39, ca + UP * 0.44], [0.008, 0.008], "metal_iron", sides=6, colfn=ir)
    for k in range(7):  # things in the stew
        a = k * 0.9
        ball(m, ca + Vector((math.cos(a) * 0.09 * (k % 3 + 0.4) / 2.0, math.sin(a) * 0.08, 0.207)), 0.02, C(["#b8642c", "#6c8a3c", "#c8a868"][k % 3]), "detail", 0.6, 1)
    tube(m, [ca + Vector((0.08, -0.03, 0.2)), ca + Vector((0.2, -0.1, 0.42))], [0.011, 0.013], "bark_dead", sides=7, colfn=lambda f, th, co: C("#b08c60"), cap1="flat")
    # Counter on the right.
    cx0, cx1 = 0.28, 1.2
    for y in (-0.3, 0.3):
        post(m, rng, (cx1 - 0.1, y, 0), (cx1 - 0.12, y * 0.9, H - 0.02), 0.05)
    beam(m, rng, (cx1 - 0.11, -0.36, H - 0.05), (cx1 - 0.11, 0.36, H - 0.05), 0.08, 0.07, tint=DARK)
    beam(m, rng, (cx0, 0.0, 0.26), (cx1 - 0.06, 0.0, 0.26), 0.42, 0.03, tint=GREY)
    for k in range(4):
        y = (k - 1.5) * 0.205
        beam(m, rng, (cx0 - 0.02, y, H + 0.012), (cx1 + rng.uniform(-0.02, 0.04), y, H + 0.012), 0.2, 0.055, tint=[OAK, "#a88c6c", OAK, GREY][k])
    ct = H + 0.04
    beam(m, rng, (0.5, -0.16, ct + 0.013), (0.88, -0.2, ct + 0.013), 0.24, 0.026, tint="#d0a878")
    knife(m, (0.93, -0.26, ct + 0.038), (-0.9, 0.35, 0), 0.27)
    for k in range(4):  # carrots
        a = Vector((0.55 + k * 0.035, -0.22 + k * 0.012, ct + 0.04))
        tube(m, [a, a + Vector((0.03, 0.07, 0)), a + Vector((0.05, 0.14, -0.008))], [0.014, 0.012, 0.002], "detail", sides=7, colfn=lambda f, th, co: C("#c0622a"), cap0="flat", cap_mat="detail")
        for _ in range(3):
            blade(m, a, Vector((-0.3, -1, 0.15)) + rand_unit(rng) * 0.3, UP, 0.07, 0.02, "lance", C("#4c6a34"), C("#7c9a50"))
    lathe(m, (1.06, 0.16, ct), [(0, 0), (0.05, 0), (0.1, 0.05), (0.115, 0.075), (0.105, 0.075), (0.06, 0.03), (0, 0.025)], wooden("#a07c54"), "timber", n=16)
    for k, (x, y) in enumerate(((1.04, 0.14), (1.09, 0.17), (1.05, 0.2), (1.07, 0.15))):
        ball(m, (x, y, ct + 0.055 + (0.03 if k == 3 else 0)), 0.033, C(["#7c2018", "#8c3018", "#6c3a68", "#8a2418"][k]), "gloss_berry", 0.95, 2)
    for x, h in ((0.42, 0.16), (0.56, 0.12)):
        lathe(m, (x, 0.22, ct), [(0, 0), (0.05, 0), (0.07, h * 0.4), (0.06, h * 0.8), (0.04, h * 0.95), (0.05, h * 1.05), (0, h * 1.08)], lambda co, n: mulc(C("#8a5a40"), 0.75 + 0.3 * n.z + 0.3 * noise.noise(co * 20)), "detail", n=14)
    # Rail above the counter: sausages, onions, herbs.
    post(m, rng, (cx1 - 0.08, 0.33, 0.7), (cx1 - 0.06, 0.33, 1.68), 0.032, sides=8)
    post(m, rng, (0.02, 0.33, 1.62), (cx1 + 0.06, 0.33, 1.63), 0.026, sides=8)
    for k, x in enumerate((0.36, 0.52, 0.68, 0.84, 1.0)):
        tube(m, [Vector((x, 0.32, 1.61)), Vector((x, 0.31, 1.52))], [0.004, 0.004], "bark_dead", sides=4, colfn=lambda f, th, co: C("#a08a5c"))
        if k in (0, 3):
            herb_bundle(m, rng, (x, 0.31, 1.52), 0.26, "lance" if k else "ragged")
        elif k == 1:
            for j in range(3):
                u = [Vector((x + 0.035 * math.sin(math.pi * t) * (1 if j % 2 else -1), 0.31, 1.52 - 0.13 * j - 0.125 * t)) for t in (0, 0.15, 0.5, 0.85, 1)]
                tube(m, u, [0.005, 0.02, 0.024, 0.02, 0.005], "gloss_meat", sides=9, colfn=lambda f, th, co: C("#7a3220"))
        else:
            for j in range(5):
                a = j * 2.2
                lathe(m, (x + math.cos(a) * 0.024, 0.305 + math.sin(a) * 0.02, 1.44 - j * 0.048), [(0, -0.03), (0.022, -0.022), (0.031, 0), (0.02, 0.022), (0.006, 0.034), (0, 0.05)], lambda co, n: mulc(C("#c09058" if k == 2 else "#d8ccb4"), 0.75 + 0.3 * n.z), "gloss_wax", n=10)
    for k in range(5):  # firewood under the counter
        post(m, rng, (0.4 + (k % 3) * 0.14 + (0.07 if k > 2 else 0), -0.2, 0.33 + (k // 3) * 0.115), (0.41 + (k % 3) * 0.14 + (0.07 if k > 2 else 0), 0.2, 0.33 + (k // 3) * 0.115), 0.058, mat="bark_pine", tint="#e0d6c8")
    moss_tufts(m, rng, [(x0 - 0.03, 0.2, 0), (x1 + 0.1, 0.45, 0), (cx1, 0.35, 0)], 4)
    return m


STATIONS = [workbench, campfire, furnace, tanning_rack, alchemy_table, anvil, enchanting_table, cooking_station]


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = next((a[5:].split(",") for a in argv if a.startswith("only=")), None)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if "textures" in argv:
        generate_textures()
    W.OUT = OUT
    os.makedirs(OUT, exist_ok=True)
    for fn in STATIONS:
        if only and fn.__name__ not in only:
            continue
        m = fn(random.Random(zlib.crc32(("station-" + fn.__name__).encode())))
        ob = m.object(fn.__name__, bpy.context.scene.collection)
        W.export(ob)
        R.refresh(fn.__name__)
        print("STATION %-17s %6d tris, %2d materials" % (fn.__name__, sum(len(f[0]) - 2 for f in m.faces), len(ob.data.materials)), [round(x, 2) for x in ob.dimensions])


if __name__ == "__main__":
    main()

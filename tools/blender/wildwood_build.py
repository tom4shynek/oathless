"""Wildwood built things – realistic huts, fences, ruins and yard props (Blender 5.x, headless).

The Wildwood 3D kit's answer to Brightwood's buildings: the same families and
footprints (so the shared ForestSettlement places them unchanged), made in
Wildwood's own realistic language – weathered silver-grey log cabins with
notched corners and old mossy thatch, crooked split-rail fences, rough granite
masonry with moss and ivy, fieldstone wells. Everything reuses the kit's own
bark, wood-end, granite and foliage textures, plus three new ones (planks,
thatch, stone_block) in the same photographic style.

Run after (or instead of) a full `wildwood.py -- 3d models` build: it adds only
the new families to assets/source_models/wildwood (catalog.json is merged).

Usage:
  Blender -b --factory-startup --python tools/blender/wildwood_build.py -- [textures] [models] [only=name,name]
"""

import math
import os
import sys
import zlib

import bmesh
import numpy as np
from mathutils import Matrix, Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wildwood as W  # noqa: E402
import wildwood_tex as T  # noqa: E402
from wildwood import (M, C, UP, mixc, mulc, tube, card, path, taper, rand_unit, leafc, facing, box_uv,  # noqa: E402
                      smooth01, add_rock)
from wildwood_tex import F, rgb, smooth, lerp, fbm, voronoi, relief, Canvas, branch_path  # noqa: E402

W.MODE3D = True
W.OUT = os.path.join(W.PROJECT, "assets", "source_models", "wildwood")
W.TEX_DIR = os.path.join(W.OUT, "textures")
W.MATERIALS.update({"planks": ("planks", False), "thatch": ("thatch", False), "stone_block": ("stone_block", False)})
W.LEAF.setdefault("reed", "#6f7d3c")


# ================================================================ textures (wildwood_tex style)

def tex_planks(rng, h=512, w=1024):
    """Old weathered boards: silver-grey with brown under the grey, long grain,
    drying checks, dark gaps, nail heads, a little green lichen."""
    rows = 5
    y = np.arange(h, dtype=F)[:, None] / h * rows
    board = np.floor(y).astype(int) * np.ones((1, w), int)
    fy = y - np.floor(y)
    gap = smooth(0.0, 0.04, fy) * smooth(1.0, 0.96, fy)
    tone = ((board * 0.6180339) % 1.0).astype(F)
    grain = fbm(h, w, 10, rng, octaves=5, aspect=(0.08, 3.0))
    f1, f2, _ = voronoi(h, w, 60, rng, sx=1.0, sy=0.06)
    checks = smooth(0.0, 0.012, f2 - f1)
    fine = fbm(h, w, 48, rng, octaves=3)
    col = lerp(rgb("#4a4038"), rgb("#8e857a"), 0.2 + 0.35 * tone + 0.45 * grain)
    col = lerp(col, rgb("#6a5040"), smooth(0.55, 0.85, fbm(h, w, 5, rng, octaves=3)) * 0.35)  # brown under the grey
    col = lerp(rgb("#1d1915"), col, 0.35 + 0.65 * checks)
    col *= (0.88 + 0.2 * fine)[..., None]
    lichen = smooth(0.74, 0.84, fbm(h, w, 9, rng, octaves=4))
    col = lerp(col, rgb("#7d8a5a"), lichen * 0.35)
    xx = np.arange(w, dtype=F)[None, :] / w
    nails = np.zeros((h, w), F)
    for k in range(rows):
        for x0 in (0.06, 0.56):
            cy, cx = (k + 0.5) / rows, x0 + rng.uniform(-0.02, 0.02)
            d = np.sqrt(((y / rows - cy) * h) ** 2 + ((xx - cx) * w) ** 2)
            nails = np.maximum(nails, smooth(5.0, 2.0, d))
    col = lerp(col, rgb("#2a2420"), nails * 0.8)
    col = lerp(rgb("#120e0b"), col, gap)
    return relief(col, gap * (0.75 + 0.15 * grain + 0.1 * checks), 1.6, ao=0.25)


def tex_thatch(rng, h=1024, w=1024):
    """Old thatch gone grey-brown with weather, darker in the rows, moss in patches."""
    c = Canvas(h, w, wrap=True)
    c.rgb[:] = rgb("#2e281e")
    c.a[:] = 1
    for _ in range(11000):
        x, y = rng.random() * w, rng.random() * h
        ln = rng.uniform(30, 90)
        t = rng.random()
        col = lerp(rgb("#5a4c36"), rgb("#a09070"), t * t)
        pts = branch_path(x, y, math.pi / 2 + rng.normal(0, 0.1), ln, rng.normal(0, 0.12), 3)
        c.stroke(pts, rng.uniform(1.2, 2.4), 0.9, np.asarray(col) * 0.7, col1=col, hgt=0.5 + 0.5 * t)
    rows = 0.5 + 0.5 * np.cos(np.arange(h, dtype=F)[:, None] / h * 6 * math.tau) * np.ones((1, w), F)
    col = c.rgb * (0.86 + 0.16 * rows)[..., None]
    moss = smooth(0.6, 0.78, fbm(h, w, 6, rng, octaves=5))
    col = lerp(col, rgb("#4d5a2a") * (0.8 + 0.3 * fbm(h, w, 60, rng, octaves=2))[..., None], moss * 0.75)
    return relief(col, c.height * 0.7 + rows * 0.3, 1.6, ao=0.35)


def tex_stone_block(rng, h=1024, w=1024):
    """Rough-hewn granite face for single cut blocks (the blocks are real
    geometry, so no joints here): coarse pitting and tool marks over the kit's
    granite, a touch darker and damper, lichen blotches."""
    base = T.granite(rng, n=h)
    big = fbm(h, w, 5, rng, octaves=5)
    pits = fbm(h, w, 40, rng, octaves=3)
    marks = fbm(h, w, 14, rng, octaves=3, aspect=(0.25, 1.5))
    col = base * (0.72 + 0.22 * big)[..., None]
    col = lerp(col, rgb("#26272a"), smooth(0.7, 0.9, pits) * 0.45)
    col = lerp(col, rgb("#7c8460"), smooth(0.72, 0.82, fbm(h, w, 7, rng, octaves=4)) * 0.4)
    return relief(col, big * 0.4 + (1 - pits) * 0.35 + marks * 0.25, 1.5, ao=0.2)


def generate_textures():
    os.makedirs(W.TEX_DIR, exist_ok=True)
    seed = lambda s: np.random.default_rng(zlib.crc32(("wildwood-" + s).encode()))
    for name, fn in (("planks", tex_planks), ("thatch", tex_thatch), ("stone_block", tex_stone_block)):
        print("  texture", name)
        W.save_png(os.path.join(W.TEX_DIR, name + ".png"), T.to_image_array(fn(seed(name))))


# ================================================================ building blocks

def _bm_box(size, bevel=0.04, segs=2, jitter=0.0, rng=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)  # -1..1, so size = half extents
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=segs, affect="EDGES", profile=0.5)
    if jitter and rng:
        for v in bm.verts:
            v.co += Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * jitter
    return bm


def _bm_cyl(r, h, sides=10, r_top=None, bevel=0.02):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=sides, radius1=r,
                          radius2=r if r_top is None else r_top, depth=h)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if len(e.link_faces) == 2 and
                                  e.calc_face_angle(0) > 0.6], offset=bevel, segments=1, affect="EDGES")
    return bm


def place(m, bm, mat, at=Vector(), rot=(0.0, 0.0, 0.0), col=None, uv=0.8, sharp=math.radians(35)):
    mtx = Matrix.Translation(Vector(at)) @ Matrix.Rotation(rot[2], 4, "Z") @ Matrix.Rotation(rot[1], 4, "Y") \
        @ Matrix.Rotation(rot[0], 4, "X")
    bmesh.ops.transform(bm, matrix=mtx, verts=bm.verts)
    bm.normal_update()
    colfn = col if callable(col) else (lambda co, n, c=(col or (1.0, 1.0, 1.0)): c)
    m.add_bm(bm, mat, box_uv(uv), colfn, sharp=sharp)
    bm.free()


def weathered(rng, base="#ffffff", moss=0.25, var=0.1):
    """Vertex tint for wood and stone: darker and damper at the foot, moss on
    upward faces and near the ground."""
    c = mulc(C(base), rng.uniform(1 - var, 1.0))
    seed = Vector((rng.uniform(0, 99), rng.uniform(0, 99), 0))

    def f(co, n):
        foot = 0.62 + 0.38 * min(1.0, max(0.0, co.z / 1.0))
        mm = moss * smooth01((n.z - 0.45) * 3 + noise.noise(co * 1.4 + seed) * 0.9)
        mm = max(mm, moss * 0.9 * (1 - min(1.0, max(0.0, co.z / 0.5))) * (0.5 + 0.5 * noise.noise(co * 2.5 + seed)))
        return mixc(mulc(c, foot), C("#56702e"), min(0.85, mm))
    return f


def log_col(rng, base="#c8c2b6", moss=0.3):
    """Debarked, sun-greyed log: tint per log, moss in the lower course."""
    c = mulc(C(base), rng.uniform(0.82, 1.0))
    seed = Vector((rng.uniform(0, 99), 0, 0))

    def f(frac, th, co):
        foot = 0.6 + 0.4 * min(1.0, max(0.0, co.z / 0.9))
        mm = moss * smooth01((0.45 - co.z) * 3 + noise.noise(co * 1.7 + seed) * 0.8)
        return mixc(mulc(c, foot), C("#5a7430"), min(0.8, mm))
    return f


def log_between(m, rng, a, b, r, mat="bark_dead", col=None, segs=4, sag=0.03, caps=("flat", "flat"), sides=9):
    """A slightly crooked round log from a to b."""
    a, b = Vector(a), Vector(b)
    pts = []
    side = (b - a).cross(UP)
    side = side.normalized() if side.length > 1e-4 else Vector((1, 0, 0))
    wob = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)) * sag
    for k in range(segs + 1):
        t = k / segs
        bend = math.sin(t * math.pi)
        pts.append(a.lerp(b, t) + side * wob.x * bend + UP * wob.y * bend * 0.5)
    radii = [r * rng.uniform(0.94, 1.04) * (1.0 - 0.08 * t / segs) for t in range(segs + 1)]
    tube(m, pts, radii, mat, sides=sides, colfn=col or log_col(rng), cap0=caps[0], cap1=caps[1], rng=rng)


def ivy(m, rng, at, spread, n, down=True):
    """Ivy hanging over a top edge / climbing a face."""
    for k in range(n):
        p = Vector(at) + Vector((rng.uniform(-spread, spread), rng.uniform(-0.15, 0.15), rng.uniform(-0.1, 0.05)))
        d = Vector((rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), -1 if down else 1)).normalized()
        L = rng.uniform(0.5, 1.2)
        col = leafc("deep", rng, 0.15)
        card(m, p, d, rand_unit(rng), L, L * 0.8, "ivy", col, normal=(UP * 0.6 + rand_unit(rng) * 0.4).normalized(),
             segs=2, face=facing(UP, rng))


def stone_course_block(m, rng, centre, half, moss, rot_z=0.0):
    """One rough granite block: bevelled box, jittered corners, rock colouring."""
    place(m, _bm_box(half, 0.06, segs=2, jitter=0.025, rng=rng), "stone_block", centre,
          (rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), rot_z + rng.uniform(-0.04, 0.04)),
          W.rock_colour(rng, moss, tint="#c4c6c8"), uv=1.1, sharp=math.radians(40))


# ================================================================ families

def gen_fence(rng, v):
    """Crooked split-rail fence section: two greyed posts, two rails (one fallen in v3)."""
    m = M()
    L = rng.uniform(2.6, 3.4)
    tops = []
    for k in range(2):
        x = -L / 2 + k * L
        hgt = rng.uniform(1.05, 1.3)
        base = Vector((x, 0, -0.25))
        top = Vector((x + rng.uniform(-0.06, 0.06), rng.uniform(-0.06, 0.06), hgt))
        log_between(m, rng, base, top, rng.uniform(0.07, 0.09), "bark_dead", segs=3, sag=0.02,
                    caps=(None, "flat"), sides=7)
        tops.append(top)
    for k, z in enumerate((0.45, 0.88)):
        if v == 2 and k == 1:  # fallen rail leaning on the ground
            log_between(m, rng, (-L / 2 + 0.1, 0.12, z - 0.05), (L * 0.25, 0.35, 0.06), 0.055, "bark_dead",
                        segs=3, sag=0.03, caps=("flat", "broken"), sides=6)
            continue
        log_between(m, rng, (-L / 2 - 0.15, 0.08, z + rng.uniform(-0.04, 0.04)),
                    (L / 2 + 0.15, 0.08, z + rng.uniform(-0.04, 0.04)), rng.uniform(0.05, 0.065), "bark_dead",
                    segs=4, sag=0.06, sides=6)
    for _ in range(rng.randint(2, 4)):  # grass tufts round the posts
        x = rng.choice([-L / 2, L / 2]) + rng.uniform(-0.2, 0.2)
        for _ in range(3):
            d = (UP + rand_unit(rng) * 0.3).normalized()
            card(m, Vector((x, rng.uniform(-0.15, 0.15), -0.02)), d, rand_unit(rng), rng.uniform(0.35, 0.6),
                 0.4, "grass_tall", leafc("grass", rng, 0.12), normal=UP, segs=1, face=facing(UP, rng))
    return m


def gen_ruin_wall(rng, v):
    """Ruined stretch of rough granite wall: irregular courses, broken top,
    fallen blocks, moss on every ledge, ivy over the top."""
    m = M()
    L = rng.uniform(3.5, 6.0)
    H = rng.uniform(1.6, 3.2)
    z = 0.0
    tops = []
    c = 0
    while z < H:
        bh = rng.uniform(0.34, 0.5)
        x = -L / 2 - (0.0 if c % 2 == 0 else rng.uniform(0.2, 0.45))
        while x < L / 2:
            bw = rng.uniform(0.5, 1.0)
            top_cut = H * (0.4 + 0.6 * (0.5 + 0.5 * math.sin(x * 1.2 + v * 1.7))) + rng.uniform(-0.45, 0.45)
            if z < top_cut and rng.random() > 0.05:
                stone_course_block(m, rng, (x + bw / 2, rng.uniform(-0.04, 0.04), z + bh / 2 - 0.08),
                                   (bw / 2 - 0.015, 0.3 - 0.02 * c, bh / 2 - 0.01), 0.55)
                tops.append(Vector((x + bw / 2, 0, z + bh)))
            x += bw
        z += bh
        c += 1
    for _ in range(rng.randint(3, 6)):  # fallen blocks
        stone_course_block(m, rng, (rng.uniform(-L / 2, L / 2), rng.choice([-1, 1]) * rng.uniform(0.6, 1.5), 0.1),
                           (rng.uniform(0.2, 0.4), rng.uniform(0.18, 0.28), 0.18), 0.8, rng.uniform(0, math.pi))
    tops.sort(key=lambda p: -p.z)
    for p in tops[:3]:
        ivy(m, rng, p + Vector((0, rng.choice([-0.3, 0.3]), 0)), 0.4, rng.randint(3, 6))
    return m


def gen_ruin_arch(rng, v):
    """Two rough masonry piers carrying a round arch of wedge stones (half fallen in v2)."""
    m = M()
    span = rng.uniform(2.2, 3.0)
    ph = rng.uniform(2.2, 2.8)
    for side in (-1, 1):
        x = side * (span / 2 + 0.38)
        z = 0.0
        while z < ph:
            bh = rng.uniform(0.36, 0.5)
            if not (v == 1 and side == 1 and z > ph * 0.55):
                stone_course_block(m, rng, (x, 0, z + bh / 2 - 0.06), (0.38, 0.36, bh / 2 - 0.01), 0.45)
            z += bh
    n = 9
    r = span / 2 + 0.38
    for k in range(n):
        a = math.pi * (k + 0.5) / n
        if v == 1 and a < math.pi * 0.42:
            continue
        p = Vector((math.cos(a) * r, 0, ph + math.sin(a) * r * 0.8))
        place(m, _bm_box((0.21, 0.34, 0.3), 0.05, jitter=0.02, rng=rng), "stone_block", p,
              (0, -(a - math.pi / 2) * 0.9, 0), W.rock_colour(rng, 0.6, tint="#c4c6c8"), uv=1.1,
              sharp=math.radians(40))
    if v == 1:
        for _ in range(4):
            stone_course_block(m, rng, (span * 0.6 + rng.uniform(0, 1.2), rng.uniform(-1.2, 1.2), 0.12),
                               (0.25, 0.22, 0.17), 0.8, rng.uniform(0, math.pi))
    ivy(m, rng, (0, 0.3, ph + r * 0.75), 0.8, 6)
    ivy(m, rng, (-r, -0.3, ph * 0.9), 0.3, 4)
    return m


def gen_ruin_pillar(rng, v):
    """Weathered column of stacked drums on a plinth, broken off; a fallen drum beside."""
    m = M()
    h = rng.uniform(1.2, 3.4)
    r = rng.uniform(0.32, 0.42)
    place(m, _bm_box((r + 0.14, r + 0.14, 0.16), 0.05, jitter=0.02, rng=rng), "stone_block", (0, 0, 0.04),
          (0, 0, rng.uniform(0, 1)), W.rock_colour(rng, 0.6, tint="#c4c6c8"), uv=1.1)
    z = 0.0
    while z < h:
        sh = rng.uniform(0.5, 0.8)
        bm = _bm_cyl(r, sh, 12, r * 0.97, 0.035)
        sd = Vector((rng.uniform(0, 50), 0, 0))
        for vv in bm.verts:  # chipped, worn edges
            vv.co += vv.co.normalized() * noise.noise(vv.co * 3 + sd) * 0.04
        place(m, bm, "granite", (rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), 0.2 + z + sh / 2),
              (rng.uniform(-0.04, 0.04), 0, rng.uniform(0, 1)), W.rock_colour(rng, 0.55), uv=1.6)
        z += sh
    if rng.random() < 0.6:
        place(m, _bm_cyl(r, 0.6, 12, r, 0.03), "granite", (r * 2.3, 0.3, r * 0.8),
              (math.pi / 2, 0, rng.uniform(0, math.pi)), W.rock_colour(rng, 0.8), uv=1.6)
    ivy(m, rng, (0, r * 0.8, 0.2 + z), 0.2, rng.randint(2, 4))
    return m


def gen_hut(rng, v):
    """Log cabin: fieldstone footing, saddle-notched greyed logs with
    overhanging ends, plank gables and door, small shuttered windows, steep old
    thatch with moss, a fieldstone chimney."""
    m = M()
    w, d = rng.uniform(3.8, 4.6), rng.uniform(3.1, 3.6)
    base = 0.35
    for x in np.linspace(-w / 2 - 0.1, w / 2 + 0.1, 7):  # footing stones along the long sides
        for sy in (-1, 1):
            stone_course_block(m, rng, (x, sy * (d / 2), 0.12), (0.36, 0.2, 0.2), 0.5)
    for y in np.linspace(-d / 2, d / 2, 5)[1:-1]:
        for sx in (-1, 1):
            stone_course_block(m, rng, (sx * (w / 2), y, 0.12), (0.2, 0.36, 0.2), 0.5)
    r = 0.15
    n = 8
    wh = n * r * 1.75
    over = 0.32
    for k in range(n):  # logs alternate long walls / short walls, ends overhang
        z = base + r + k * r * 1.75
        for sy in (-1, 1):
            zz = z + (0.0 if k % 2 == 0 else r * 0.87)
            log_between(m, rng, (-w / 2 - over, sy * d / 2, zz), (w / 2 + over, sy * d / 2, zz), r,
                        "bark_dead", log_col(rng, moss=0.35), segs=4, sag=0.02, sides=9)
        for sx in (-1, 1):
            zz = z + (r * 0.87 if k % 2 == 0 else 0.0)
            log_between(m, rng, (sx * w / 2, -d / 2 - over, zz), (sx * w / 2, d / 2 + over, zz), r,
                        "bark_dead", log_col(rng, moss=0.35), segs=4, sag=0.02, sides=9)
    for sx in (-1, 1):  # chinking behind the logs
        place(m, _bm_box((0.05, d / 2, wh / 2), 0.0), "planks", (sx * (w / 2 - 0.06), 0, base + wh / 2 + 0.1),
              (0, 0, 0), (0.18, 0.16, 0.14))
    for sy in (-1, 1):
        place(m, _bm_box((w / 2, 0.05, wh / 2), 0.0), "planks", (0, sy * (d / 2 - 0.06), base + wh / 2 + 0.1),
              (0, 0, 0), (0.18, 0.16, 0.14))
    # door (front = -Y in Blender = +Z in Godot) with a frame and a stone step
    place(m, _bm_box((0.48, 0.07, 0.92), 0.02), "planks", (0, -d / 2 - r - 0.02, base + 0.92),
          (0, 0, 0), weathered(rng, "#b8a898", 0.1), uv=0.9)
    for sx in (-1, 1):
        place(m, _bm_box((0.07, 0.09, 1.0), 0.02), "planks", (sx * 0.55, -d / 2 - r - 0.04, base + 1.0),
              (0, 0, 0), weathered(rng, "#9a8c7e", 0.1))
    place(m, _bm_box((0.62, 0.09, 0.07), 0.02), "planks", (0, -d / 2 - r - 0.04, base + 2.02), (0, 0, 0),
          weathered(rng, "#9a8c7e", 0.1))
    stone_course_block(m, rng, (0, -d / 2 - r - 0.45, 0.1), (0.6, 0.28, 0.14), 0.4)
    # windows: dark glass, frame, shutters (front and the sides)
    for (px, py, rot, ax) in ((w * 0.3, -d / 2, 0.0, "x"), (-w / 2, 0.0, math.pi / 2, "y"), (w / 2, 0.0, math.pi / 2, "y")):
        if ax == "y" and v == 1 and px > 0:
            continue
        out = Vector((0, -1, 0)) if ax == "x" else Vector((math.copysign(1, px), 0, 0))
        c = Vector((px, py, base + 1.35)) + out * (r + 0.02)
        place(m, _bm_box((0.34, 0.04, 0.3), 0.01), "planks", c, (0, 0, rot), (0.025, 0.027, 0.03))
        place(m, _bm_box((0.38, 0.05, 0.04), 0.01), "planks", c + out * 0.02 + UP * 0.32, (0, 0, rot),
              weathered(rng, "#a09080", 0.1))
        place(m, _bm_box((0.38, 0.05, 0.04), 0.01), "planks", c + out * 0.02 - UP * 0.32, (0, 0, rot),
              weathered(rng, "#a09080", 0.1))
        side = Vector((1, 0, 0)) if ax == "x" else Vector((0, 1, 0))
        for s in (-1, 1):  # shutters, one hanging crooked
            ang = rng.uniform(0.0, 0.25) if s > 0 else 0.0
            place(m, _bm_box((0.2, 0.03, 0.34), 0.01), "planks", c + out * 0.04 + side * s * 0.58, (ang, 0, rot),
                  weathered(rng, "#8a7a6c", 0.15), uv=0.7)
    # roof: two steep thatched slopes, a ridge, plank gables
    top = base + wh + r
    rh = rng.uniform(1.9, 2.4)
    ov = 0.55
    slope = math.atan2(rh, d / 2 + ov)
    sl = math.hypot(rh, d / 2 + ov)
    thick = 0.22
    seed = Vector((rng.uniform(0, 99), 0, 0))

    def thatch_col(co, n):
        mm = smooth01(noise.noise(co * 0.7 + seed) * 1.6 + 0.1) * 0.7
        edge = 1.0 - 0.3 * smooth01((top + 0.5 - co.z) * 2)
        return mixc(mulc(C("#d8d0c4"), edge), C("#6a7a3a"), mm)
    for side in (-1, 1):
        bm = _bm_box((w / 2 + ov, sl / 2, thick), 0.12, segs=3)
        for vv in bm.verts:
            vv.co.z += noise.noise(vv.co * 1.3 + seed) * 0.06
        place(m, bm, "thatch", (0, side * (d / 2 + ov) / 2, top + rh / 2 - 0.1), (-side * slope, 0, 0), thatch_col,
              uv=1.3, sharp=None)
    bm = _bm_box((w / 2 + ov + 0.06, 0.28, 0.2), 0.14, segs=3)
    place(m, bm, "thatch", (0, 0, top + rh - 0.02), (0, 0, 0), lambda co, n: mulc(thatch_col(co, n), 0.85), uv=1.3,
          sharp=None)
    for sx in (-1, 1):  # plank gables
        bm = bmesh.new()
        a = bm.verts.new((sx * (w / 2 + 0.02), -d / 2, top - 0.05))
        b = bm.verts.new((sx * (w / 2 + 0.02), d / 2, top - 0.05))
        cc = bm.verts.new((sx * (w / 2 + 0.02), 0, top + rh * 0.95))
        bm.faces.new((a, b, cc) if sx > 0 else (cc, b, a))
        bm.normal_update()
        m.add_bm(bm, "planks", lambda f_, l: (l.vert.co.y * 0.9, l.vert.co.z * 0.9), lambda co, n: C("#b0a496"))
        bm.free()
    # fieldstone chimney on the back slope
    cx, cy = w * 0.28 * (1 if v == 0 else -1), d * 0.2
    zc = top + rh * 0.5
    for k in range(int((rh * 0.75 + 0.9) / 0.3)):
        stone_course_block(m, rng, (cx, cy, zc - rh * 0.3 + k * 0.3), (0.3, 0.3, 0.15), 0.25, rng.uniform(-0.1, 0.1))
    # moss and grass at the foot
    for _ in range(14):
        a = rng.uniform(0, math.tau)
        p = Vector((math.cos(a) * (w / 2 + 0.35), math.sin(a) * (d / 2 + 0.35), -0.02))
        p.x = max(-w / 2 - 0.4, min(w / 2 + 0.4, p.x))
        p.y = max(-d / 2 - 0.4, min(d / 2 + 0.4, p.y))
        dd = (UP + rand_unit(rng) * 0.35).normalized()
        card(m, p, dd, rand_unit(rng), rng.uniform(0.35, 0.7), 0.5, "grass_tall", leafc("grass", rng, 0.12),
             normal=UP, segs=1, face=facing(UP, rng))
    return m


def gen_well(rng, v):
    """Fieldstone well: ring of rough granite, dark water, two crooked posts,
    a windlass log, a small shingled roof and a bucket."""
    m = M()
    r = 0.85
    for course in range(3):
        n = 11
        for k in range(n):
            a = (k + 0.5 * course) * math.tau / n
            stone_course_block(m, rng, (math.cos(a) * r, math.sin(a) * r, 0.12 + course * 0.26),
                               (0.27, 0.17, 0.14), 0.5 if course == 2 else 0.3, a + math.pi / 2)
    place(m, _bm_cyl(r - 0.12, 0.05, 16, None, 0), "planks", (0, 0, 0.5), (0, 0, 0), (0.015, 0.02, 0.022))
    for sx in (-1, 1):
        log_between(m, rng, (sx * (r + 0.08), 0, 0.0), (sx * (r + 0.05), 0, 2.2), 0.08, "bark_pine",
                    None, segs=3, caps=(None, "flat"), sides=8)
    log_between(m, rng, (-r - 0.25, 0, 1.6), (r + 0.25, 0, 1.6), 0.07, "bark_dead", segs=3, sag=0.0, sides=8)
    log_between(m, rng, (-r - 0.25, 0, 2.2), (r + 0.25, 0, 2.2), 0.06, "bark_dead", segs=3, sag=0.0, sides=7)
    for side in (-1, 1):
        # a gable: the two halves meet over the top beam and fall away outwards
        place(m, _bm_box((1.25, 0.6, 0.045), 0.02), "planks", (0, side * 0.47, 2.0), (-side * 0.55, 0, 0),
              weathered(rng, "#a89a8c", 0.6), uv=0.9)
    bm = _bm_cyl(0.16, 0.28, 10, 0.19)
    place(m, bm, "planks", (0.25, 0, 1.05), (0, 0, 0), weathered(rng, "#8a7464", 0.1))
    tube(m, [Vector((0.25, 0, 1.2)), Vector((0.25, 0, 1.55))], [0.006, 0.006], "bark_dead", sides=3,
         colfn=lambda f, th, co: C("#605448"))
    for _ in range(8):
        a = rng.uniform(0, math.tau)
        p = Vector((math.cos(a) * (r + 0.3), math.sin(a) * (r + 0.3), -0.02))
        card(m, p, (UP + rand_unit(rng) * 0.3).normalized(), rand_unit(rng), rng.uniform(0.3, 0.55), 0.45,
             "grass_tall", leafc("grass", rng, 0.12), normal=UP, segs=1, face=facing(UP, rng))
    return m


def gen_signpost(rng, v):
    m = M()
    log_between(m, rng, (0, 0, -0.2), (rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), 2.0), 0.07, "bark_dead",
                segs=3, sag=0.02, caps=(None, "flat"), sides=7)
    for k in range(2 if v == 0 else 3):
        a = rng.uniform(-0.9, 0.9) + k * 1.6
        bm = _bm_box((0.42, 0.025, 0.1), 0.015)
        for vv in bm.verts:  # arrow tip
            if vv.co.x > 0.3:
                vv.co.z *= 0.3
        place(m, bm, "planks", (math.cos(a) * 0.38, math.sin(a) * 0.38, 1.75 - k * 0.24), (0, rng.uniform(-0.06, 0.06), a),
              weathered(rng, "#b8aa9a", 0.3), uv=0.6)
    return m


def gen_log_pile(rng, v):
    """Stack of cut firewood logs: bark on, pale sawn ends."""
    m = M()
    L = rng.uniform(1.6, 2.4)
    r = rng.uniform(0.15, 0.2)
    rows = [5, 4, 3, 2][:rng.randint(3, 4)]
    for j, cnt in enumerate(rows):
        for i in range(cnt):
            x = (i - (cnt - 1) / 2) * r * 2.02
            z = r + j * r * 1.72
            rr = r * rng.uniform(0.85, 1.05)
            a = Vector((x, -L / 2 + rng.uniform(-0.12, 0.12), z))
            b = Vector((x, L / 2 + rng.uniform(-0.12, 0.12), z))
            pts = [a.lerp(b, t / 3) for t in range(4)]
            tube(m, pts, [rr] * 4, rng.choice(["bark_pine", "bark_oak", "bark_pine"]), sides=9,
                 colfn=W.bark_col(rng, "#e8e0d4", moss=0.25, height=2.0), cap0="flat", cap1="flat")
    for sx in (-1, 1):  # stakes holding the stack
        log_between(m, rng, (sx * (rows[0] * r + 0.05), 0, -0.2), (sx * (rows[0] * r + 0.12), 0, len(rows) * r * 1.8),
                    0.05, "bark_dead", segs=2, caps=(None, "flat"), sides=6)
    return m


def gen_crates(rng, v):
    """Weathered crates (planks + corner battens) and an iron-banded barrel."""
    m = M()
    for k in range(rng.randint(1, 3)):
        s = rng.uniform(0.32, 0.45)
        p = Vector((rng.uniform(-0.6, 0.6), rng.uniform(-0.5, 0.5), s + (0.0 if k < 2 else 0.8)))
        rz = rng.uniform(0, 1.5)
        place(m, _bm_box((s, s, s), 0.02), "planks", p, (0, 0, rz), weathered(rng, "#c0b2a2", 0.3), uv=0.9)
        for sx in (-1, 1):
            for sy in (-1, 1):
                q = Matrix.Rotation(rz, 3, "Z") @ Vector((sx * s, sy * s, 0))
                place(m, _bm_box((0.035, 0.035, s + 0.01), 0.01), "planks", p + q, (0, 0, rz),
                      weathered(rng, "#8a7a6a", 0.2))
    if v != 1:
        bm = _bm_cyl(0.33, 0.9, 14, 0.33, 0.02)
        for vv in bm.verts:
            k = 1 + 0.12 * math.cos(vv.co.z / 0.45 * math.pi / 2)
            vv.co.x *= k
            vv.co.y *= k
        place(m, bm, "planks", (0.9, 0.3, 0.45), (0, 0, rng.uniform(0, 3)), weathered(rng, "#b09c88", 0.25), uv=0.6)
        for z in (0.15, 0.75):
            bm = _bm_cyl(0.36, 0.05, 14, None, 0)
            for vv in bm.verts:
                k = 1 + 0.12 * math.cos((z - 0.45) / 0.45 * math.pi / 2)
                vv.co.x *= k * 0.99
                vv.co.y *= k * 0.99
            place(m, bm, "granite", (0.9, 0.3, z), (0, 0, 0), (0.13, 0.11, 0.1), uv=2.0)
    return m


def gen_standing_stone(rng, v):
    m = M()
    s = rng.uniform(0.5, 0.75)
    add_rock(m, rng, (s, s * 0.7, s * rng.uniform(3.2, 4.4)), moss=0.5, cuts=7, roughness=0.08, subdiv=3)
    return m


def gen_reeds(rng, v):
    m = M()
    for _ in range(rng.randint(9, 15)):
        p = Vector((rng.gauss(0, 0.45), rng.gauss(0, 0.45), -0.05))
        L = rng.uniform(1.2, 2.0)
        d = (UP + rand_unit(rng) * 0.18).normalized()
        card(m, p, d, rand_unit(rng), L, L * 0.5, "grass_tall", leafc("reed", rng, 0.12), normal=UP, segs=2,
             sag=Vector((rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), 0)), face=facing(UP, rng))
    for _ in range(rng.randint(3, 6)):  # bulrush heads
        p = Vector((rng.gauss(0, 0.35), rng.gauss(0, 0.35), 0))
        h = rng.uniform(1.3, 1.9)
        tube(m, [p, p + UP * h * 0.5, p + UP * h], [0.015, 0.012, 0.01], "bark_dead", sides=4,
             colfn=lambda f, th, co: C("#7a8048"))
        tube(m, [p + UP * h, p + UP * (h + 0.22)], [0.045, 0.04], "bark_pine", sides=6,
             colfn=lambda f, th, co: C("#4a3020"), cap0="flat", cap1="flat")
    return m


def gen_haystack(rng, v):
    """An old hay rick: lumpy, grey-brown, darker and mossy below, on a centre pole."""
    m = M()
    r = rng.uniform(0.8, 1.1)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=9, radius=1.0)
    sd = Vector((rng.uniform(0, 50), 0, 0))
    for vv in bm.verts:
        z = max(vv.co.z, -0.2)
        k = 1 + noise.noise(vv.co * 2.2 + sd) * 0.08
        vv.co = Vector((vv.co.x * r * k, vv.co.y * r * k, z * r * 1.35 * k))
    place(m, bm, "thatch", (0, 0, r * 0.2), (0, 0, 0), weathered(rng, "#d8ccb4", 0.12), uv=2.2, sharp=None)
    log_between(m, rng, (0, 0, r * 1.4), (0.02, 0.0, r * 2.0), 0.035, "bark_dead", segs=2, caps=("flat", "flat"),
                sides=5)
    return m


def gen_lilypads(rng, v):
    m = M()
    for _ in range(rng.randint(4, 8)):
        r = rng.uniform(0.16, 0.3)
        bm = bmesh.new()
        bmesh.ops.create_circle(bm, cap_ends=True, segments=12, radius=r)
        notch = rng.uniform(0, math.tau)
        for vv in bm.verts:
            a = math.atan2(vv.co.y, vv.co.x)
            if abs(math.atan2(math.sin(a - notch), math.cos(a - notch))) < 0.3:
                vv.co *= 0.2
        col = mulc(leafc("deep", rng, 0.15), 0.8)
        place(m, bm, "detail", (rng.gauss(0, 0.8), rng.gauss(0, 0.8), 0.01), (0, 0, 0), col, sharp=None)
        if rng.random() < 0.2:
            W.petal_flower(m, rng, Vector((rng.gauss(0, 0.6), rng.gauss(0, 0.6), 0.05)), UP, 0.08,
                           C("#e8e4dc"), C("#d8b830"), n=8, cup=0.6)
    return m


EXTRA = [
    ("fence", "structure", gen_fence, 3),
    ("ruin_wall", "structure", gen_ruin_wall, 4),
    ("ruin_arch", "structure", gen_ruin_arch, 2),
    ("ruin_pillar", "structure", gen_ruin_pillar, 3),
    ("hut", "structure", gen_hut, 2),
    ("well", "structure", gen_well, 1),
    ("signpost", "structure", gen_signpost, 2),
    ("log_pile", "structure", gen_log_pile, 2),
    ("crates", "structure", gen_crates, 3),
    ("standing_stone", "rock", gen_standing_stone, 3),
    ("reeds", "plant", gen_reeds, 3),
    ("haystack", "structure", gen_haystack, 2),
    ("lilypads", "decor", gen_lilypads, 3),
]

_ww_catalogue = W.catalogue


def catalogue():
    out = _ww_catalogue()
    for name, category, fn, count in EXTRA:
        for v in range(count):
            out.append(("%s_%02d" % (name, v + 1), category, fn, v))
    return out


W.catalogue = catalogue


def run_cli():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = [e[0] for e in EXTRA]
    for a in argv:
        if a.startswith("only="):
            only = a[5:].split(",")
    if "textures" in argv or not os.path.exists(os.path.join(W.TEX_DIR, "planks.png")):
        print("Textures ...")
        generate_textures()
    if "models" in argv or not argv or any(a.startswith("only=") for a in argv):
        W.build(only)


if __name__ == "__main__":
    run_cli()

"""Brightwood – sunny, painterly forest kit for OATHLESS (Blender 5.x, headless).

The second look for the 3D forest: stylised-realistic and saturated, in the
spirit of modern fantasy survival games (bright lime canopies of puffy leaf
clumps on slender smooth trunks, chiselled pale stone with moss caps, lush
grass, warm tan paths with flagstones, chunky timber and thatch). All
original, procedural art.

It is built on Wildwood (tools/blender/wildwood.py): the same asset families
and names, so the 3D world places it with no changes, plus new families for
built things. It swaps in its own textures (brightwood_tex.py), palette,
broadleaf tree, rock shaping and colouring.

Output:
  assets/source_models/brightwood/<asset>.gltf (+ .bin, textures/, catalog.json)
  assets/textures/ground_bright/*.png

Usage:
  Blender -b --factory-startup --python tools/blender/brightwood.py -- [textures] [models] [only=name,name]
"""

import math
import os
import random
import sys

import bmesh
from mathutils import Matrix, Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wildwood as W  # noqa: E402
import brightwood_tex as BT  # noqa: E402
from wildwood import (M, C, UP, mixc, mulc, tube, card, path, taper, flare, trunk_path, point_on, rand_unit,  # noqa: E402
                      foliage_normal, crown_ao, leafc, facing, box_uv, smooth01, add_rock, rock_bm as _ww_rock_bm)

OUT = os.path.join(W.PROJECT, "assets", "source_models", "brightwood")
GROUND = os.path.join(W.PROJECT, "assets", "textures", "ground_bright")

W.MODE3D = True
W.OUT = OUT
W.TEX_DIR = os.path.join(OUT, "textures")
W.GROUND_DIR = GROUND
W.T = BT
W.MATERIALS.update({"planks": ("planks", False), "thatch": ("thatch", False), "stone_block": ("stone_block", False)})

# Saturated, sunny palette (vertex tint over the pale painted atlas).
W.LEAF.update({
    "spruce": "#4c8a5c", "spruce_dark": "#407a50", "fir": "#5a9862", "pine": "#7aac58",
    "green": "#9ccc48", "deep": "#72aa3c", "yellow": "#c4d650", "olive": "#a2bc4c",
    "autumn": "#e8a03c", "rust": "#d8683a", "birch": "#b4d858", "bush": "#7cba46",
    "fern": "#88c446", "grass": "#96cc48", "grass_dry": "#d4bc5c", "plant": "#84c24c", "twig": "#c8b090",
    "reed": "#7ab048",
})

_ww_bark_col = W.bark_col


def bark_col(rng, tint="#ffffff", moss=0.35, moss_col="#86bc42", base_dark=0.65, height=10.0):
    return _ww_bark_col(rng, tint, moss, moss_col, base_dark, height)


W.bark_col = bark_col


# ================================================================ trees

def gen_puff_tree(rng, v, tone="green", cell="broadleaf"):
    """Slender smooth trunk forking high up into limbs that end in big puffy leaf
    clumps: each clump lit as its own ball (bright top, cool underside)."""
    m = M()
    h = rng.uniform(8.5, 12.5)
    r0 = h * rng.uniform(0.026, 0.033)
    split = h * rng.uniform(0.42, 0.55)
    pts = trunk_path(rng, split, lean=0.06, segs=7, sink=0.3)
    tube(m, pts, taper(len(pts), r0, r0 * 0.78), "bark_oak", sides=12,
         colfn=bark_col(rng, "#ece8da", moss=0.6, height=h * 0.8), rfn=flare(4, 0.9, rng, 2))
    top = pts[-1]
    crown_c = Vector((top.x, top.y, split + (h - split) * 0.52))
    crown_r = h * rng.uniform(0.3, 0.36)
    puffs = [(crown_c + UP * crown_r * 0.25, crown_r * rng.uniform(0.55, 0.65))]
    n = rng.randint(5, 8)
    ph = rng.uniform(0, math.tau)
    for k in range(n):
        az = ph + k * math.tau / n + rng.uniform(-0.35, 0.35)
        el = rng.uniform(-0.2, 0.85)
        d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el) * 1.05))
        pc = crown_c + d * crown_r * rng.uniform(0.55, 0.85)
        puffs.append((pc, crown_r * rng.uniform(0.42, 0.6)))
    # limbs from the fork towards each clump
    for pc, pr in puffs:
        d = (pc - top).normalized()
        L = (pc - top).length * 0.8
        bp = path(top - UP * 0.15, (d + UP * 0.3).normalized(), L, 5, rng, wobble=0.1, up=0.02)
        tube(m, bp, taper(len(bp), r0 * 0.55, r0 * 0.18), "bark_oak", sides=7,
             colfn=bark_col(rng, "#e0dccc", moss=0.25, height=h))
    for pc, pr in puffs:
        count = int(9 + pr * 6)
        for k in range(count):
            off = rand_unit(rng)
            off.z = off.z * 0.8 + 0.12
            p = pc + off.normalized() * pr * rng.uniform(0.35, 0.95)
            own = (p - pc).normalized() if (p - pc).length > 1e-3 else UP.copy()
            nrm = (own * 0.65 + foliage_normal(p, crown_c, squash=0.8) * 0.35 + UP * 0.12).normalized()
            lit = 0.58 + 0.42 * (0.5 + 0.5 * own.z)
            col = mulc(leafc(tone, rng, 0.08), lit * crown_ao(p, crown_c, crown_r * 1.3, 0.72))
            size = pr * rng.uniform(1.0, 1.35)
            dd = (own * 0.55 + UP * 0.45 + rand_unit(rng) * 0.4).normalized()
            card(m, p - dd * size * 0.45, dd, rand_unit(rng), size, size, cell, col, normal=nrm, segs=1,
                 face=facing(nrm, rng))
    return m


W.gen_broadleaf = gen_puff_tree


# ================================================================ rocks

def rock_bm(rng, size, cuts=6, roughness=0.12, flat_top=0.0, subdiv=4):
    """Chiselled stone: big clean planar facets, soft low-frequency bulge only."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=min(subdiv, 3), radius=1.0)
    sx, sy, sz = size
    planes = []
    for k in range(cuts + 5):
        n = rand_unit(rng)
        if k == 0 and flat_top:
            n = Vector((rng.gauss(0, 0.12), rng.gauss(0, 0.12), 1)).normalized()
            d = 1.0 - flat_top
        elif k < 2:
            n = Vector((rng.gauss(0, 0.45), rng.gauss(0, 0.45), 1)).normalized()
            d = rng.uniform(0.6, 0.8)
        else:
            d = rng.uniform(0.55, 0.85)
        planes.append((n, d))
    seed = Vector((rng.uniform(0, 99), rng.uniform(0, 99), rng.uniform(0, 99)))
    for v in bm.verts:
        co = v.co.copy()
        co += co * noise.noise(co * 1.1 + seed) * roughness * 0.35
        for n, d in planes:
            dist = co.dot(n) - d
            if dist > 0:
                co -= n * dist
        v.co = Vector((co.x * sx, co.y * sy, co.z * sz))
    zmin = min(v.co.z for v in bm.verts)
    for v in bm.verts:
        v.co.z -= zmin + sz * 0.15
    bm.normal_update()
    return bm


def rock_colour(rng, moss=0.5, tint="#d6d2c4", moss_col="#78ac36", top_z=1.0):
    """Pale stone, darker at the foot, a bright moss cap on the upward faces."""
    seed = Vector((rng.uniform(0, 99), rng.uniform(0, 99), rng.uniform(0, 99)))
    tint_c = mulc(C(tint), rng.uniform(0.92, 1.05))
    moss_c = C(moss_col)

    def f(co, n):
        ground = min(1.0, max(0.0, (co.z + 0.1) / 0.7))
        c = mulc(tint_c, 0.7 + 0.3 * ground)
        mm = moss * smooth01((n.z - 0.5) * 4.0 + noise.noise(co * 0.8 + seed) * 0.9)
        return mixc(c, mixc(moss_c, C("#a8d050"), max(0.0, n.z - 0.7)), min(0.95, mm * 1.2))
    return f


W.rock_bm = rock_bm
W.rock_colour = rock_colour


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


def wood_col(rng, base="#ffffff", var=0.12):
    c = mulc(C(base), rng.uniform(1 - var, 1.0))

    def f(co, n):
        return mulc(c, 0.75 + 0.25 * min(1.0, max(0.0, co.z / 1.2)) * (0.85 + 0.15 * max(0.0, n.z)))
    return f


def stone_col(rng, moss=0.4):
    c = C("#f0ece0", rng.uniform(0.9, 1.0))
    seed = Vector((rng.uniform(0, 99), 0, 0))

    def f(co, n):
        mm = moss * smooth01((n.z - 0.55) * 4 + noise.noise(co * 1.3 + seed) * 0.8)
        foot = 0.7 + 0.3 * min(1.0, max(0.0, co.z / 0.8))
        return mixc(mulc(c, foot), C("#7aae3a"), min(0.9, mm))
    return f


# ================================================================ new families

def gen_fence(rng, v):
    """Split-rail fence section: chunky posts, two rails (one broken in some)."""
    m = M()
    L = rng.uniform(2.6, 3.4)
    n_posts = 2
    for k in range(n_posts):
        x = -L / 2 + k * L
        hgt = rng.uniform(1.05, 1.25)
        place(m, _bm_box((0.09, 0.09, hgt / 2), 0.025, jitter=0.01, rng=rng), "planks",
              (x, 0, hgt / 2 - 0.1), (rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), rng.uniform(0, 0.4)),
              wood_col(rng, "#e8dccc"))
    for k, z in enumerate((0.45, 0.85)):
        broken = v == 2 and k == 1
        ln = L * (0.55 if broken else 1.0)
        tilt = rng.uniform(-0.04, 0.04) + (0.25 if broken else 0.0)
        place(m, _bm_box((ln / 2, 0.05, 0.06), 0.02, jitter=0.008, rng=rng), "planks",
              (-L / 2 + ln / 2 if broken else 0, rng.uniform(-0.02, 0.02), z - (0.15 if broken else 0)),
              (0, tilt, 0), wood_col(rng, "#f0e4d0"))
    return m


def gen_ruin_wall(rng, v):
    """Ruined stretch of cut-stone wall: courses of bevelled blocks, broken top, fallen blocks."""
    m = M()
    L = rng.uniform(3.5, 6.0)
    H = rng.uniform(1.6, 3.2)
    bh = 0.42
    courses = int(H / bh)
    for c in range(courses):
        x = -L / 2 + (0.0 if c % 2 == 0 else -0.35)
        while x < L / 2:
            bw = rng.uniform(0.55, 0.9)
            top_cut = H * (0.45 + 0.55 * (0.5 + 0.5 * math.sin(x * 1.3 + v))) + rng.uniform(-0.4, 0.4)
            if c * bh < top_cut and rng.random() > 0.04:
                place(m, _bm_box((bw / 2 - 0.01, 0.28, bh / 2 - 0.01), 0.05, jitter=0.012, rng=rng), "stone_block",
                      (x + bw / 2, rng.uniform(-0.03, 0.03), c * bh + bh / 2 - 0.05),
                      (0, 0, rng.uniform(-0.03, 0.03)), stone_col(rng, 0.7), uv=1.2)
            x += bw
    for k in range(rng.randint(2, 5)):  # fallen blocks
        place(m, _bm_box((rng.uniform(0.22, 0.4), 0.25, 0.2), 0.05, jitter=0.02, rng=rng), "stone_block",
              (rng.uniform(-L / 2, L / 2), rng.choice([-1, 1]) * rng.uniform(0.6, 1.4), 0.12),
              (rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), rng.uniform(0, math.pi)), stone_col(rng, 0.8), uv=1.2)
    return m


def gen_ruin_arch(rng, v):
    """Two stone pillars with a round arch of wedge blocks (one side crumbled in variant 2)."""
    m = M()
    span = rng.uniform(2.2, 3.0)
    ph = rng.uniform(2.2, 2.8)
    for side in (-1, 1):
        x = side * (span / 2 + 0.35)
        z = 0.0
        while z < ph:
            bh = rng.uniform(0.38, 0.5)
            if not (v == 1 and side == 1 and z > ph * 0.55):
                place(m, _bm_box((0.36, 0.34, bh / 2 - 0.01), 0.05, jitter=0.01, rng=rng), "stone_block",
                      (x, 0, z + bh / 2 - 0.05), (0, 0, rng.uniform(-0.04, 0.04)), stone_col(rng, 0.6), uv=1.2)
            z += bh
    n = 9
    r = span / 2 + 0.35
    for k in range(n):
        a = math.pi * (k + 0.5) / n
        if v == 1 and a < math.pi * 0.42:
            continue
        p = Vector((math.cos(a) * r, 0, ph + math.sin(a) * r * 0.8))
        place(m, _bm_box((0.2, 0.32, 0.3), 0.04, jitter=0.01, rng=rng), "stone_block", p,
              (0, -(a - math.pi / 2) * 0.9, 0), stone_col(rng, 0.5), uv=1.2)
    return m


def gen_ruin_pillar(rng, v):
    m = M()
    h = rng.uniform(1.2, 3.4)
    r = rng.uniform(0.32, 0.42)
    z = 0.0
    place(m, _bm_box((r + 0.12, r + 0.12, 0.15), 0.04), "stone_block", (0, 0, 0.05), (0, 0, 0.3), stone_col(rng, 0.5))
    while z < h:
        sh = rng.uniform(0.5, 0.8)
        bm = _bm_cyl(r, sh, 12, r * 0.97, 0.03)
        place(m, bm, "granite", (rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), 0.2 + z + sh / 2),
              (rng.uniform(-0.04, 0.04), 0, rng.uniform(0, 1)), stone_col(rng, 0.6), uv=1.6)
        z += sh
    if rng.random() < 0.6:
        place(m, _bm_cyl(r, 0.6, 12, r, 0.03), "granite", (r * 2.2, 0.3, r * 0.85),
              (math.pi / 2, 0, rng.uniform(0, math.pi)), stone_col(rng, 0.8), uv=1.6)
    return m


def gen_hut(rng, v):
    """Small cottage: fieldstone footing, plank walls, door, steep thatched roof."""
    m = M()
    w, d, wh = rng.uniform(3.6, 4.6), rng.uniform(3.0, 3.6), 2.1
    place(m, _bm_box((w / 2 + 0.1, d / 2 + 0.1, 0.25), 0.06, jitter=0.02, rng=rng), "stone_block", (0, 0, 0.1),
          (0, 0, 0), stone_col(rng, 0.4), uv=1.0)
    place(m, _bm_box((w / 2, d / 2, wh / 2), 0.03), "planks", (0, 0, 0.35 + wh / 2), (0, 0, 0), wood_col(rng, "#f2e6d4"),
          uv=1.0)
    for sx in (-1, 1):  # corner posts
        for sy in (-1, 1):
            place(m, _bm_box((0.12, 0.12, wh / 2 + 0.05), 0.03), "planks", (sx * w / 2, sy * d / 2, 0.35 + wh / 2),
                  (0, 0, 0), wood_col(rng, "#c8b49c"))
    place(m, _bm_box((0.45, 0.06, 0.85), 0.03), "planks", (0, -d / 2 - 0.03, 0.35 + 0.85), (0, 0, 0),
          wood_col(rng, "#a88a6a"))  # door
    for sx in (-1, 1):  # windows (dark) with frames
        place(m, _bm_box((0.32, 0.05, 0.28), 0.02), "planks", (sx * w * 0.3, -d / 2 - 0.02, 0.35 + 1.3), (0, 0, 0),
              (0.05, 0.035, 0.02))
    # roof: two thatched slopes + ridge
    rh = rng.uniform(1.8, 2.3)
    over = 0.45
    slope = math.atan2(rh, d / 2 + over)
    sl = math.hypot(rh, d / 2 + over)
    for side in (-1, 1):
        place(m, _bm_box((w / 2 + over, sl / 2, 0.16), 0.12, segs=3, jitter=0.02, rng=rng), "thatch",
              (0, side * (d / 2 + over) / 2, 0.35 + wh + rh / 2 - 0.05), (-side * slope, 0, 0), (1.0, 1.0, 1.0), uv=1.4,
              sharp=None)
    place(m, _bm_box((w / 2 + over + 0.05, 0.22, 0.16), 0.1, segs=3), "thatch", (0, 0, 0.35 + wh + rh - 0.02),
          (0, 0, 0), (0.85, 0.8, 0.7), uv=1.4, sharp=None)
    for sx in (-1, 1):  # gables
        bm = bmesh.new()
        a = bm.verts.new((sx * w / 2, -d / 2, 0.35 + wh))
        b = bm.verts.new((sx * w / 2, d / 2, 0.35 + wh))
        c = bm.verts.new((sx * w / 2, 0, 0.35 + wh + rh * 0.9))
        bm.faces.new((a, b, c) if sx > 0 else (c, b, a))
        place(m, bm, "planks", (0, 0, 0), (0, 0, 0), wood_col(rng, "#e8dcc8"), uv=1.0)
    # chimney
    place(m, _bm_box((0.28, 0.28, 0.9), 0.05, jitter=0.02, rng=rng), "stone_block",
          (w * 0.3, d * 0.15, 0.35 + wh + rh * 0.55), (0, 0, 0), stone_col(rng, 0.2), uv=1.0)
    return m


def gen_well(rng, v):
    m = M()
    n = 12
    r = 0.85
    for k in range(n):
        a = k * math.tau / n
        place(m, _bm_box((0.24, 0.17, 0.42), 0.05, jitter=0.015, rng=rng), "stone_block",
              (math.cos(a) * r, math.sin(a) * r, 0.38), (0, 0, a + math.pi / 2), stone_col(rng, 0.5), uv=1.0)
    place(m, _bm_cyl(r - 0.12, 0.05, 16, None, 0), "planks", (0, 0, 0.55), (0, 0, 0), (0.04, 0.07, 0.09))  # water
    for sx in (-1, 1):
        place(m, _bm_box((0.08, 0.08, 1.2), 0.02), "planks", (sx * (r + 0.05), 0, 1.0), (0, 0, 0), wood_col(rng, "#d8c8b0"))
    place(m, _bm_cyl(0.07, 2.1, 8), "planks", (0, 0, 1.75), (0, math.pi / 2, 0), wood_col(rng, "#c8b49c"))
    for side in (-1, 1):
        place(m, _bm_box((1.25, 0.55, 0.06), 0.03), "planks", (0, side * 0.42, 2.35), (side * 0.6, 0, 0),
              wood_col(rng, "#b89878"))
    place(m, _bm_cyl(0.16, 0.26, 10, 0.19), "planks", (0.2, 0, 1.3), (0, 0, 0), wood_col(rng, "#a07a52"))  # bucket
    return m


def gen_signpost(rng, v):
    m = M()
    place(m, _bm_box((0.07, 0.07, 1.1), 0.02, jitter=0.01, rng=rng), "planks", (0, 0, 1.0), (0, 0, rng.uniform(0, 1)),
          wood_col(rng, "#d8c8b0"))
    for k in range(2 if v == 0 else 3):
        a = rng.uniform(-0.9, 0.9) + k * 1.6
        bm = _bm_box((0.42, 0.03, 0.1), 0.02)
        for vv in bm.verts:  # arrow tip
            if vv.co.x > 0.3:
                vv.co.z *= 0.3
        place(m, bm, "planks", (math.cos(a) * 0.38, math.sin(a) * 0.38, 1.75 - k * 0.24), (0, 0, a),
              wood_col(rng, "#f0e0c8"))
    return m


def gen_log_pile(rng, v):
    """Stack of cut logs (pale sawn ends), the classic woodcutter's pile."""
    m = M()
    L = rng.uniform(1.6, 2.4)
    r = rng.uniform(0.15, 0.2)
    rows = [5, 4, 3, 2][:rng.randint(3, 4)]
    for j, cnt in enumerate(rows):
        for i in range(cnt):
            x = (i - (cnt - 1) / 2) * r * 2.02
            z = r + j * r * 1.72
            pts = [Vector((x, -L / 2 + rng.uniform(-0.1, 0.1), z)), Vector((x, L / 2 + rng.uniform(-0.1, 0.1), z))]
            pts = [pts[0].lerp(pts[1], t / 3) for t in range(4)]
            tube(m, pts, [r * rng.uniform(0.9, 1.05)] * 4, "bark_oak", sides=9,
                 colfn=lambda f, th, co: C("#d8ccb4", 0.85 + 0.15 * f), cap0="flat", cap1="flat")
    return m


def gen_crates(rng, v):
    m = M()
    for k in range(rng.randint(1, 3)):
        s = rng.uniform(0.32, 0.45)
        place(m, _bm_box((s, s, s), 0.03), "planks", (rng.uniform(-0.6, 0.6), rng.uniform(-0.5, 0.5), s + (0.0 if k < 2 else 0.8)),
              (0, 0, rng.uniform(0, 1.5)), wood_col(rng, "#f0e0c8"), uv=0.9)
    if v != 1:  # a barrel
        bm = _bm_cyl(0.33, 0.9, 14, 0.33, 0.02)
        for vv in bm.verts:
            k = 1 + 0.12 * math.cos(vv.co.z / 0.45 * math.pi / 2)
            vv.co.x *= k
            vv.co.y *= k
        place(m, bm, "planks", (0.9, 0.3, 0.45), (0, 0, 0), wood_col(rng, "#e0c8a8"), uv=0.6)
        for z in (0.15, 0.75):
            place(m, _bm_cyl(0.355, 0.06, 14, None, 0), "planks", (0.9, 0.3, z), (0, 0, 0), (0.12, 0.1, 0.09))
    return m


def gen_standing_stone(rng, v):
    m = M()
    s = rng.uniform(0.5, 0.75)
    add_rock(m, rng, (s, s * 0.7, s * rng.uniform(3.2, 4.4)), moss=0.45, cuts=6, roughness=0.05, subdiv=3)
    return m


def gen_paving(rng, v):
    """A few flat flagstones for paths and yards."""
    m = M()
    for k in range(rng.randint(3, 6)):
        s = rng.uniform(0.28, 0.5)
        off = Vector((rng.gauss(0, 0.6), rng.gauss(0, 0.45), -0.02))
        add_rock(m, rng, (s * 1.25, s, 0.12), offset=off, moss=0.15, cuts=5, flat_top=0.5, subdiv=2, roughness=0.02)
    return m


def gen_reeds(rng, v):
    m = M()
    for k in range(rng.randint(9, 15)):
        p = Vector((rng.gauss(0, 0.45), rng.gauss(0, 0.45), -0.05))
        L = rng.uniform(1.2, 2.0)
        d = (UP + rand_unit(rng) * 0.18).normalized()
        col = leafc("reed", rng, 0.12)
        card(m, p, d, rand_unit(rng), L, L * 0.5, "grass_tall", col, normal=UP, segs=2,
             sag=Vector((rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), 0)), face=facing(UP, rng))
    for k in range(rng.randint(3, 6)):  # cattail heads
        p = Vector((rng.gauss(0, 0.35), rng.gauss(0, 0.35), 0))
        h = rng.uniform(1.3, 1.9)
        tube(m, [p, p + UP * h * 0.5, p + UP * h], [0.015, 0.012, 0.01], "bark_dead", sides=4,
             colfn=lambda f, th, co: C("#8aa050"))
        tube(m, [p + UP * h, p + UP * (h + 0.22)], [0.045, 0.04], "bark_pine", sides=6,
             colfn=lambda f, th, co: C("#6a4028"), cap0="flat", cap1="flat")
    return m


def gen_haystack(rng, v):
    m = M()
    r = rng.uniform(0.8, 1.1)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=8, radius=1.0)
    for vv in bm.verts:
        vv.co = Vector((vv.co.x * r, vv.co.y * r, max(vv.co.z, -0.2) * r * 1.25))
    place(m, bm, "thatch", (0, 0, r * 0.2), (0, 0, 0), (1.0, 0.95, 0.85), uv=1.2, sharp=None)
    return m


def gen_lilypads(rng, v):
    m = M()
    for k in range(rng.randint(4, 8)):
        r = rng.uniform(0.18, 0.34)
        bm = bmesh.new()
        bmesh.ops.create_circle(bm, cap_ends=True, segments=12, radius=r)
        notch = rng.uniform(0, math.tau)
        for vv in bm.verts:
            a = math.atan2(vv.co.y, vv.co.x)
            if abs(math.atan2(math.sin(a - notch), math.cos(a - notch))) < 0.3:
                vv.co *= 0.2
        col = leafc("deep", rng, 0.15)
        place(m, bm, "detail", (rng.gauss(0, 0.8), rng.gauss(0, 0.8), 0.01), (0, 0, 0), col, sharp=None)
        if rng.random() < 0.3:
            W.petal_flower(m, rng, Vector((rng.gauss(0, 0.6), rng.gauss(0, 0.6), 0.05)), UP, 0.09,
                           C("#f4d8e8"), C("#f0d040"), n=8, cup=0.6)
    return m


def catalogue():
    base = _ww_catalogue()
    extra = [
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
        ("paving", "ground", gen_paving, 4),
        ("reeds", "plant", gen_reeds, 3),
        ("haystack", "structure", gen_haystack, 2),
        ("lilypads", "decor", gen_lilypads, 3),
    ]
    for name, category, fn, count in extra:
        for v in range(count):
            base.append(("%s_%02d" % (name, v + 1), category, fn, v))
    return base


_ww_catalogue = W.catalogue
W.catalogue = catalogue


def run_cli():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = None
    for a in argv:
        if a.startswith("only="):
            only = a[5:].split(",")
    if "textures" in argv or not os.path.exists(os.path.join(W.TEX_DIR, "foliage.png")):
        print("Textures ...")
        BT.generate(W.save_png, W.TEX_DIR, GROUND)
    if "models" in argv or not argv or only:
        W.build(only)


if __name__ == "__main__":
    run_cli()

"""The building kit: what the player builds a home of, in the Wildwood's own weathered look.

Everything stands on a 3 m grid (CELL): floors fill a cell, walls run along its edges (x -1.5..1.5, 3 m high,
centred on y = 0), roofs cover a cell and rise RISE metres over it, pillars stand on the corners. Furniture,
lights and decorations are placed freely. Fronts face -Y (= Godot +Z). Families:

  build_*   structure   floors (boards, flagstones, cobbles), walls of logs / cut stone / timber and plaster
                        (plain, window, doorway, low), pillars, gables, thatch and shingle roofs, doors, steps,
                        fences, palisade and their gates
  furn_*    furniture   tables, chairs, benches, beds, shelves, bookcase, cupboard, chests, wardrobe, desk ...
  lamp_*    lights      candelabra, candles, wall torch, lantern post, brazier, hanging wheel of candles, fireplace
  deco_*    decoration  rugs, banners, trophies, racks, barrels, sacks, pots, herbs, cauldron, garden, statue ...

and the station they are made at, the builder's bench (-> assets/source_models/stations).

Same materials as the rest of the kit (planks, timber, stone_block, thatch, canvas, hide ...) and three new
textures in the same style: shingles, plaster, rug.

  Blender -b --factory-startup --python tools/blender/building_kit.py -- [textures] [only=build_wall,furn_]
-> assets/source_models/wildwood/<family>_<nn>.gltf (+ catalog.json), assets/source_models/stations/builder_bench.gltf"""
import math
import os
import random
import sys
import zlib

import bmesh
import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import forest_finds as F  # noqa: E402  (first: it sets the kit's folders)
import forest_finds2 as F2  # noqa: E402
import locations as L  # noqa: E402
import resources3d as R  # noqa: E402
import stations3d as S3  # noqa: E402
import wildwood as W  # noqa: E402
import wildwood_tex as T  # noqa: E402
from forest_finds import barrel, billet, crate, fur, into, sack  # noqa: E402
from goblin_camp import rope, sheet, stake  # noqa: E402
from items3d import lathe  # noqa: E402
from locations import rot  # noqa: E402
from mathutils import Matrix, Vector, noise  # noqa: E402
from stations3d import IRON, STEEL, beam, iron  # noqa: E402
from wildwood import C, M, UP, card, facing, leafc, mixc, mulc, rand_unit, smooth01, tube  # noqa: E402
from wildwood_build import _bm_box, _bm_cyl, ivy, log_between, log_col, place, weathered  # noqa: E402
from wildwood_tex import fbm, lerp, relief, rgb, smooth, voronoi  # noqa: E402

V = Vector
X, Y = V((1, 0, 0)), V((0, 1, 0))
W.MATERIALS.update({"shingles": ("shingles", False), "plaster": ("plaster", False), "rug": ("rug", False)})

CELL = 3.0
HALF = CELL / 2
WALL_H = 3.0
RISE = 2.0  # a roof rises this much over one cell
LOW_H = 1.1  # height of a low wall (building_kit_shapes changes it for a half-height wall)
OAK, GREY, DARK, PALE = "#b8aa98", "#a69a8a", "#82746a", "#c8bca8"
RED, GREEN, BLUE, OCHRE = "#7a2e24", "#3e5a3a", "#34485a", "#a07a3a"


# ================================================================ textures

def tex_shingles(rng, h=1024, w=1024):
    """Split oak shingles in staggered courses: grey on top, brown where the next course shades them,
    dark gaps between, moss and lichen creeping over the lower edges."""
    rows = 8
    y = np.arange(h, dtype=np.float32)[:, None] / h * rows
    x = np.arange(w, dtype=np.float32)[None, :] / w
    row = np.floor(y).astype(int)
    fy = (y - np.floor(y)) * np.ones((1, w), np.float32)
    col = np.zeros((h, w, 3), np.float32)
    height = np.zeros((h, w), np.float32)
    grain = fbm(h, w, 12, rng, octaves=5, aspect=(0.06, 3.0))
    fine = fbm(h, w, 50, rng, octaves=3)
    for r in range(rows):
        sel = row[:, 0] == r
        if not sel.any():
            continue
        edges = [0.0]
        while edges[-1] < 1.0:
            edges.append(edges[-1] + rng.uniform(0.07, 0.13))
        off = rng.uniform(0, 0.1)
        xx = (x + off + (0.5 if r % 2 else 0.0) * 0.1) % 1.0
        idx = np.searchsorted(np.array(edges), xx, side="right") - 1
        tone = ((idx * 0.618 + r * 0.31) % 1.0).astype(np.float32)
        left = np.array(edges)[idx]
        right = np.array(edges)[np.minimum(idx + 1, len(edges) - 1)]
        fx = (xx - left) / np.maximum(right - left, 1e-3)
        gap = smooth(0.0, 0.05, fx) * smooth(1.0, 0.95, fx)
        f = fy[sel]
        shade = 0.55 + 0.45 * smooth(0.0, 0.55, f)  # the course above covers its top
        c = lerp(rgb("#4c4238"), rgb("#9a9084"), 0.25 + 0.45 * tone + 0.3 * grain[sel])
        c = lerp(c, rgb("#6c5442"), smooth(0.6, 0.15, f) * 0.45)
        c = c * (shade * gap * (0.85 + 0.25 * fine[sel]))[..., None]
        col[sel] = c
        height[sel] = (f * 0.7 + 0.3) * gap
    moss = smooth(0.62, 0.8, fbm(h, w, 7, rng, octaves=5)) * smooth(0.5, 1.0, fy)
    col = lerp(col, rgb("#56682e") * (0.75 + 0.35 * fine)[..., None], moss * 0.6)
    lichen = smooth(0.8, 0.88, fbm(h, w, 22, rng, octaves=3))
    col = lerp(col, rgb("#a8ac88"), lichen * 0.35)
    return relief(col, height + grain * 0.15, 1.8, ao=0.3)


def tex_plaster(rng, h=1024, w=1024):
    """Old lime plaster over daub: off-white, clouded with damp and smoke, hairline cracks, a few
    patches fallen off showing the clay beneath."""
    cloud = fbm(h, w, 4, rng, octaves=5)
    fine = fbm(h, w, 64, rng, octaves=3)
    trowel = fbm(h, w, 10, rng, octaves=4, aspect=(1.0, 0.4))
    f1, f2, _ = voronoi(h, w, 22, rng)
    cracks = smooth(0.0, 0.01, f2 - f1)
    col = lerp(rgb("#b9ae98"), rgb("#ddd4c0"), 0.3 + 0.4 * cloud + 0.3 * trowel)
    col = lerp(col, rgb("#8c8270"), smooth(0.6, 0.85, fbm(h, w, 6, rng, octaves=4)) * 0.45)  # damp stains
    col = lerp(rgb("#6e6456"), col, 0.55 + 0.45 * cracks)
    fallen = smooth(0.8, 0.83, fbm(h, w, 8, rng, octaves=5)) * 0.85
    clay = lerp(rgb("#7a6248"), rgb("#9a8060"), fine)
    col = lerp(col, clay, fallen)
    col *= (0.92 + 0.12 * fine)[..., None]
    return relief(col, (1 - fallen) * 0.5 + trowel * 0.3 + cracks * 0.2, 1.2, ao=0.15)


def tex_rug(rng, h=1024, w=1024):
    """A woven wool rug, whole on the texture (u across, v along): borders of bands, a field of
    stepped lozenges, the colours of madder, indigo and weld gone soft with age."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / w, yy / h
    eu, ev = np.minimum(u, 1 - u), np.minimum(v, 1 - v)
    edge = np.minimum(eu, ev)
    madder, indigo, weld, wool, dark = rgb("#8a3428"), rgb("#2e3e56"), rgb("#b08a40"), rgb("#d2c6a8"), rgb("#2a201c")
    col = np.empty((h, w, 3), np.float32)
    col[:] = madder
    band = lambda a, b: (edge > a) & (edge < b)  # noqa: E731
    col[band(0.0, 0.03)] = dark
    col[band(0.03, 0.06)] = wool
    col[band(0.06, 0.1)] = indigo
    zig = (np.abs(((u + v) * 40) % 2 - 1) < 0.5)
    col[band(0.072, 0.088) & zig] = weld
    col[band(0.1, 0.115)] = wool
    # The field: stepped lozenges on a grid.
    gu, gv = (u - 0.5) * 4.0, (v - 0.5) * 6.0
    cu, cv = gu - np.round(gu), gv - np.round(gv)
    d = np.floor((np.abs(cu) + np.abs(cv)) * 8) / 8
    inner = edge > 0.13
    col[inner & (d < 0.5)] = indigo
    col[inner & (d < 0.375)] = weld
    col[inner & (d < 0.25)] = madder
    col[inner & (d < 0.125)] = wool
    col[inner & (np.abs(d - 0.5) < 0.04)] = dark
    weave = 0.88 + 0.12 * (np.sin(xx * 1.6) * np.sin(yy * 1.6) > 0)
    wear = fbm(h, w, 5, rng, octaves=4)
    col = lerp(col, rgb("#7c6a58"), smooth(0.55, 0.85, wear) * 0.4)
    col *= (weave * (0.9 + 0.12 * fbm(h, w, 80, rng, octaves=2)))[..., None]
    return relief(col, weave * 0.6 + wear * 0.2, 0.8, ao=0.1)


def generate_textures():
    for name, fn in (("shingles", tex_shingles), ("plaster", tex_plaster), ("rug", tex_rug)):
        print("  texture", name)
        W.save_png(os.path.join(W.TEX_DIR, name + ".png"), T.to_image_array(fn(np.random.default_rng(zlib.crc32(("building-" + name).encode())))))


# ================================================================ helpers

def quad(m, pts, uvs, colfn, mat, n=None):
    pts = [V(p) for p in pts]
    if n is None:
        n = (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized()
    m.face([m.v(p) for p in pts], uvs, [colfn(p, n) for p in pts], mat, [n] * len(pts))


def slab(m, rng, corners, thick, mat, colfn, uv=1.0, n=6, wob=0.0, up=None):
    """A thick surface over four corners (a triangle when two are the same), its top bumped by wob;
    grid of n x n, UV in metres / uv; sides closed."""
    a, b, c, d = (V(p) for p in corners)
    top = []
    nrm = (b - a).cross(d - a)
    if nrm.length < 1e-6:
        nrm = (c - b).cross(a - b)
    nrm = nrm.normalized()
    if up is not None and nrm.dot(V(up)) < 0:
        nrm = -nrm
    seed = V((rng.uniform(0, 50), 0, 0))
    for j in range(n + 1):
        row = []
        for i in range(n + 1):
            s, t = i / n, j / n
            p = a.lerp(b, s).lerp(d.lerp(c, s), t)
            if wob:
                p = p + nrm * noise.noise(p * 1.3 + seed) * wob
            row.append(p)
        top.append(row)
    low = [[p - nrm * thick for p in row] for row in top]
    sheet(m, top, mat, lambda co, t: colfn(co, nrm), uv, outward=lambda q: nrm)
    sheet(m, low, mat, lambda co, t: mulc(colfn(co, -nrm), 0.6), uv, outward=lambda q: -nrm)
    for edge in ([top[0][i] for i in range(n + 1)], [top[j][n] for j in range(n + 1)], [top[n][i] for i in range(n, -1, -1)], [top[j][0] for j in range(n, -1, -1)]):
        for k in range(len(edge) - 1):
            p, q = edge[k], edge[k + 1]
            if (q - p).length < 1e-5:
                continue
            side = (q - p).cross(nrm).normalized()
            quad(m, [p, q, q - nrm * thick, p - nrm * thick], [(0, 0), ((q - p).length / uv, 0), ((q - p).length / uv, thick / uv), (0, thick / uv)], colfn, mat, side)


def block_row(m, rng, a, b, z0, z1, depth, course, skip=None, tint="#c4c6c8", moss=0.25, holes=()):
    """Cut-stone courses from a to b (points on the ground, wall centred on the line). holes: (x0, x1, z0, z1)
    in the wall's own x (0 = its middle): a course that is mostly beside a hole is laid in pieces round it."""
    a, b = V(a), V(b)
    along = (b - a).normalized()
    ln = (b - a).length
    rows = max(1, round((z1 - z0) / course))
    hh = (z1 - z0) / rows
    yaw = math.atan2(along.y, along.x)
    for j in range(rows):
        lo, hi = z0 + j * hh, z0 + (j + 1) * hh
        cut = [(h[0] + ln / 2, h[1] + ln / 2) for h in holes if min(hi, h[3]) - max(lo, h[2]) > hh * 0.5]
        for s0, s1 in spans(0.0, ln, cut):
            x = s0
            w = rng.uniform(0.55, 1.0) * course * (1.2 if j % 2 else 1.8)
            while x < s1 - 0.02:
                e = min(s1, x + w)
                if s1 - e < course * 0.7:
                    e = s1
                cx = (x + e) / 2
                z = (lo + hi) / 2
                if not (skip and skip(cx - ln / 2, z, (e - x) / 2)):
                    S3.stone(m, rng, a + along * cx + UP * z, ((e - x) / 2 - 0.006, depth / 2 * rng.uniform(0.93, 1.05), hh / 2 - 0.005), yaw,
                             W.rock_colour(rng, moss * (1.0 - min(1.0, z / 1.5)) + 0.05, tint=tint), 0.2, 0.03, 0.02)
                x = e
                w = rng.uniform(0.75, 1.4) * course * 1.6


def log_course(m, rng, x0, x1, z, r, y=0.0, tint="#c8c2b6", moss=0.25, caps=("flat", "flat")):
    if x1 - x0 < 0.12:
        return
    log_between(m, rng, (x0, y, z), (x1, y, z), r * rng.uniform(0.94, 1.06), "bark_dead", log_col(rng, tint, moss), segs=3, sag=0.025, caps=caps, sides=8)


def spans(x0, x1, holes):
    """Pieces of x0..x1 left between holes [(a, b)]."""
    out, x = [], x0
    for a, b in sorted(holes):
        if b <= x or a >= x1:
            continue
        if a > x:
            out.append((x, a))
        x = max(x, b)
    if x < x1:
        out.append((x, x1))
    return out


def ironwork(*a):
    """Colour of wrought iron, for strips (co, n) and tubes (f, th, co)."""
    co, nz = (a[2], 0.5) if len(a) == 3 else (a[0], a[1].z)
    return mulc(IRON, 0.7 + 0.35 * max(0.0, nz) + 0.3 * noise.noise(co * 14))


def nail(m, at, n, r=0.018):
    R.ball(m, V(at) + V(n) * 0.004, r, C("#2e2c2a"), "metal_iron", 0.5, 1)


# ================================================================ openings

WIN = (-0.55, 0.55, 1.05, 2.05)   # x0, x1, z0, z1 of a window
DOOR = (-0.68, 0.68, 0.0, 2.3)     # of a doorway


def window_frame(m, rng, depth, tint=DARK, shutters=True):
    """Frame, a cross of bars and two shutters swung open on the front (-Y)."""
    x0, x1, z0, z1 = WIN
    t = 0.12
    for x in (x0 - t / 2, x1 + t / 2):
        beam(m, rng, (x, 0, z0 - t), (x, 0, z1 + t), t, depth + 0.04, -Y, tint)
    for z in (z0 - t / 2, z1 + t / 2):
        beam(m, rng, (x0 - t, 0, z), (x1 + t, 0, z), t, depth + 0.04, -Y, tint)
    beam(m, rng, (0, 0, z0), (0, 0, z1), 0.05, 0.05, -Y, tint)
    beam(m, rng, (x0, 0, (z0 + z1) / 2), (x1, 0, (z0 + z1) / 2), 0.05, 0.05, -Y, tint)
    beam(m, rng, (x0 - 0.18, -depth / 2 - 0.05, z0 - t - 0.03), (x1 + 0.18, -depth / 2 - 0.05, z0 - t - 0.03), 0.16, 0.06, UP, OAK)  # sill
    if shutters:
        for sx, x in ((-1, x0 - t), (1, x1 + t)):
            a = math.radians(rng.uniform(100, 125))
            hinge = V((x, -depth / 2 - 0.04, 0))
            out = V((sx * math.cos(math.pi - a), -math.sin(math.pi - a), 0))
            ww = (x1 - x0) / 2 + 0.05
            for k in range(3):
                p0 = hinge + out * (ww * k / 3 + 0.02)
                p1 = hinge + out * (ww * (k + 1) / 3)
                mid = (p0 + p1) / 2
                beam(m, rng, mid + UP * (z0 - 0.05), mid + UP * (z1 + 0.05), ww / 3 - 0.008, 0.035, V((out.y, -out.x, 0)) * -sx, [OAK, GREY, "#a08a70"][k])
            for z in (z0 + 0.15, z1 - 0.15):
                beam(m, rng, hinge + out * 0.02 + UP * z, hinge + out * ww + UP * z, 0.05, 0.02, UP, "#6c5a4a")
                nail(m, hinge + UP * z, -Y)


def door_frame(m, rng, depth, tint=DARK):
    x0, x1, z0, z1 = DOOR
    t = 0.16
    for x in (x0 - t / 2, x1 + t / 2):
        beam(m, rng, (x, 0, 0.0), (x, 0, z1 + t), t, depth + 0.06, -Y, tint)
    beam(m, rng, (x0 - t - 0.12, 0, z1 + t / 2), (x1 + t + 0.12, 0, z1 + t / 2), t + 0.04, depth + 0.08, -Y, tint)
    S3.stone(m, rng, (0, 0, 0.03), ((x1 - x0) / 2 + 0.15, depth / 2 + 0.12, 0.045), 0.0, None, 0.3, 0.02, 0.01)  # threshold


# ================================================================ floors

def plinth(m, rng, depth=0.9, tint="#c4c6c8"):
    """Big footing stones round the cell, under the floor's top (z 0): it reads as a foundation on a slope."""
    for k in range(4):
        q = rot(z=k * math.pi / 2)
        x = -HALF
        while x < HALF - 0.05:
            e = min(HALF, x + rng.uniform(0.6, 0.95))
            if HALF - e < 0.35:
                e = HALF
            c = q @ V(((x + e) / 2, -HALF + 0.17, -depth / 2 - 0.03))
            S3.stone(m, rng, c, ((e - x) / 2 - 0.01, 0.17, depth / 2), k * math.pi / 2, W.rock_colour(rng, 0.35, tint=tint), 0.3, 0.04, 0.015)
            x = e


def gen_floor(rng, v):
    """v0 boards, v1 flagstones, v2 cobbles."""
    m = M()
    plinth(m, rng)
    place(m, _bm_box((HALF - 0.02, HALF - 0.02, 0.06), 0.0), "planks", (0, 0, -0.08), col=C("#2a241e"))
    if v == 0:
        n = 12
        for k in range(n):
            y = -HALF + (k + 0.5) * CELL / n
            cut = rng.uniform(-0.6, 0.6)
            for x0, x1 in ((-HALF, cut), (cut, HALF)):
                beam(m, rng, (x0 + 0.004, y, -0.025), (x1 - 0.004, y, -0.025), CELL / n - 0.012, 0.05, UP, rng.choice([OAK, GREY, "#a8947c", "#9a8a78"]), wear=0.8)
            nail(m, (-HALF + 0.1, y, 0.0), UP, 0.012)
            nail(m, (cut + 0.06, y, 0.0), UP, 0.012)
    elif v == 1:
        ys = [-HALF]
        while ys[-1] < HALF - 0.01:
            ys.append(min(HALF, ys[-1] + rng.uniform(0.6, 0.9)))
            if HALF - ys[-1] < 0.35:
                ys[-1] = HALF
        for y0, y1 in zip(ys, ys[1:]):
            x = -HALF
            while x < HALF - 0.01:
                e = min(HALF, x + rng.uniform(0.55, 1.05))
                if HALF - e < 0.3:
                    e = HALF
                S3.stone(m, rng, ((x + e) / 2, (y0 + y1) / 2, -0.05), ((e - x) / 2 - 0.02, (y1 - y0) / 2 - 0.02, 0.05), rng.uniform(-0.02, 0.02),
                         W.rock_colour(rng, 0.15, tint=rng.choice(["#c4c6c8", "#b8b4ac", "#c8c0b4"])), 0.2, 0.025, 0.006)
                x = e
    else:
        n = 7
        for j in range(n):
            for i in range(n):
                cx = -HALF + (i + 0.5 + rng.uniform(-0.12, 0.12)) * CELL / n
                cy = -HALF + (j + 0.5 + rng.uniform(-0.12, 0.12)) * CELL / n
                s = CELL / n / 2 - 0.03
                S3.stone(m, rng, (cx, cy, -0.06), (s * rng.uniform(0.8, 1.0), s * rng.uniform(0.8, 1.0), 0.06), rng.uniform(0, 1.6),
                         W.rock_colour(rng, 0.25, tint="#b8b2a8"), 0.25, 0.05, 0.05)
    return m


# ================================================================ walls

def wall_log(m, rng, kind, low=False):
    r = 0.155
    top = LOW_H if low else WALL_H
    holes = []
    if kind == "window":
        holes = [WIN]
    if kind == "door":
        holes = [DOOR]
    n = int(round(top / (r * 1.92)))
    for k in range(n):
        z = r + k * (top - r) / max(1, n - 1) if n > 1 else r
        cut = [(h[0] - (0.06 if kind == "window" else 0.08), h[1] + (0.06 if kind == "window" else 0.08)) for h in holes if h[2] < z < h[3] + 0.05]
        for a, b in spans(-HALF - 0.16, HALF + 0.16, cut):
            log_course(m, rng, a, b, z, r, caps=("flat", "flat"))
    if low:
        beam(m, rng, (-HALF, 0, top + r * 0.6), (HALF, 0, top + r * 0.6), 0.3, 0.08, UP, GREY)
    if kind == "window":
        window_frame(m, rng, r * 2)
    if kind == "door":
        door_frame(m, rng, r * 2)
    ivy_at(m, rng, top)


STONE_WIN = (-0.6, 0.6, 1.125, 2.25)
STONE_DOOR = (-0.7, 0.7, 0.0, 2.25)


def wall_stone(m, rng, kind, low=False):
    """Eight courses of 0.375 m; a window takes three of them, a doorway six, a long lintel over each."""
    top = LOW_H if low else WALL_H
    depth = 0.42
    holes = {"window": [STONE_WIN], "door": [STONE_DOOR]}.get(kind, [])
    block_row(m, rng, (-HALF, 0, 0), (HALF, 0, 0), 0.0, top, depth, 0.375, holes=holes)
    if low:
        S3.stone(m, rng, (0, 0, top + 0.06), (HALF, depth / 2 + 0.05, 0.06), 0.0, None, 0.4, 0.03, 0.01)
    for x0, x1, z0, z1 in holes:
        S3.stone(m, rng, (0, -0.01, z1 + 0.17), ((x1 - x0) / 2 + 0.3, depth / 2 + 0.03, 0.17), 0.0, W.rock_colour(rng, 0.15, tint="#c8c4bc"), 0.15, 0.03, 0.0)
        for sx in (-1, 1):  # dressed quoins down the sides
            k = 0
            z = z0
            while z < z1 - 0.05:
                h = min(0.375, z1 - z)
                wq = 0.2 if k % 2 else 0.3
                S3.stone(m, rng, (sx * (x1 + wq / 2 - 0.02), -0.012, z + h / 2), (wq / 2, depth / 2 + 0.02, h / 2 - 0.006), 0.0, W.rock_colour(rng, 0.15, tint="#c8c4bc"), 0.15, 0.02, 0.0)
                z += h
                k += 1
    if kind == "window":
        x0, x1, z0, z1 = STONE_WIN
        S3.stone(m, rng, (0, -0.05, z0 - 0.02), ((x1 - x0) / 2 + 0.2, depth / 2 + 0.08, 0.05), 0.0, None, 0.3, 0.02, 0.0)
        for z in (z0 + 0.38, z0 + 0.76):  # iron bars
            tube(m, [V((x0, 0, z)), V((x1, 0, z))], [0.012, 0.012], "metal_rust", sides=5, colfn=lambda f, th, co: C("#3e3430"))
        for x in (-0.3, 0.0, 0.3):
            tube(m, [V((x, 0, z0)), V((x, 0, z1))], [0.014, 0.014], "metal_rust", sides=5, colfn=lambda f, th, co: C("#3e3430"))
    if kind == "door":
        S3.stone(m, rng, (0, 0, 0.03), (0.75, depth / 2 + 0.12, 0.045), 0.0, None, 0.3, 0.02, 0.01)
    ivy_at(m, rng, top, 0.5)


def wall_timber(m, rng, kind, low=False):
    top = LOW_H if low else WALL_H
    depth = 0.24
    sill = 0.42
    block_row(m, rng, (-HALF, 0, 0), (HALF, 0, 0), 0.0, sill, depth + 0.08, 0.42, holes=[(DOOR[0] - 0.1, DOOR[1] + 0.1, 0.0, sill)] if kind == "door" else ())
    # Plaster panels between the timbers, holes left open.
    holes = {"window": [WIN], "door": [DOOR]}.get(kind, [])
    zs = [sill, top - 0.12]
    xs = [-HALF + 0.12, HALF - 0.12]
    for x0, x1 in spans(xs[0], xs[1], [(h[0] - 0.08, h[1] + 0.08) for h in holes]):
        place(m, _bm_box(((x1 - x0) / 2, depth / 2 - 0.03, (zs[1] - zs[0]) / 2), 0.0), "plaster", ((x0 + x1) / 2, 0, (zs[0] + zs[1]) / 2), col=weathered(rng, "#f0ece2", 0.1), uv=1.2)
    for h in holes:  # over and under the holes
        if h[2] > sill:
            place(m, _bm_box(((h[1] - h[0]) / 2 + 0.08, depth / 2 - 0.03, (h[2] - 0.08 - sill) / 2), 0.0), "plaster", ((h[0] + h[1]) / 2, 0, (sill + h[2] - 0.08) / 2), col=weathered(rng, "#f0ece2", 0.1), uv=1.2)
        if h[3] + 0.08 < zs[1]:
            place(m, _bm_box(((h[1] - h[0]) / 2 + 0.08, depth / 2 - 0.03, (zs[1] - h[3] - 0.08) / 2), 0.0), "plaster", ((h[0] + h[1]) / 2, 0, (zs[1] + h[3] + 0.08) / 2), col=weathered(rng, "#f0ece2", 0.1), uv=1.2)
    tint = "#5e4c3e"
    for face in (-1, 1):  # the frame shows on both faces
        y = face * (depth / 2 - 0.02)
        for x in (-HALF + 0.09, HALF - 0.09):
            beam(m, rng, (x, y, sill), (x, y, top), 0.18, 0.07, V((0, face, 0)), tint)
        beam(m, rng, (-HALF, y, sill + 0.07), (HALF, y, sill + 0.07), 0.16, 0.08, V((0, face, 0)), tint)
        beam(m, rng, (-HALF, y, top - 0.08), (HALF, y, top - 0.08), 0.17, 0.08, V((0, face, 0)), tint)
        if not low:
            if kind == "plain":
                beam(m, rng, (0, y, sill), (0, y, top), 0.15, 0.07, V((0, face, 0)), tint)
                beam(m, rng, (-HALF + 0.1, y, sill + 0.1), (-0.05, y, top - 0.12), 0.13, 0.065, V((0, face, 0)), tint)
                beam(m, rng, (HALF - 0.1, y, sill + 0.1), (0.05, y, top - 0.12), 0.13, 0.065, V((0, face, 0)), tint)
                beam(m, rng, (-HALF, y, 1.75), (HALF, y, 1.75), 0.13, 0.07, V((0, face, 0)), tint)
            elif kind == "window":
                for x in (WIN[0] - 0.08, WIN[1] + 0.08):
                    beam(m, rng, (x, y, sill), (x, y, top), 0.14, 0.07, V((0, face, 0)), tint)
                for sx in (-1, 1):
                    beam(m, rng, (sx * (HALF - 0.1), y, sill + 0.1), (sx * (WIN[1] + 0.12), y, 1.0), 0.12, 0.065, V((0, face, 0)), tint)
                    beam(m, rng, (sx * (HALF - 0.1), y, top - 0.12), (sx * (WIN[1] + 0.12), y, 2.1), 0.12, 0.065, V((0, face, 0)), tint)
            elif kind == "door":
                for sx in (-1, 1):
                    beam(m, rng, (sx * (HALF - 0.1), y, 1.75), (sx * (DOOR[1] + 0.12), y, 1.75), 0.13, 0.07, V((0, face, 0)), tint)
                    beam(m, rng, (sx * (HALF - 0.1), y, sill + 0.1), (sx * (DOOR[1] + 0.14), y, 1.6), 0.12, 0.065, V((0, face, 0)), tint)
    if kind == "window":
        window_frame(m, rng, depth, "#5e4c3e")
    if kind == "door":
        door_frame(m, rng, depth, "#5e4c3e")


def ivy_at(m, rng, top, chance=0.35):
    if rng.random() < chance:
        ivy(m, rng, (rng.uniform(-1.0, 1.0), -0.22, top - 0.1), 0.45, rng.randint(4, 8))


def gen_wall(material):
    def fn(rng, v):
        """v0 plain, v1 window, v2 doorway, v3 low."""
        m = M()
        kind = ["plain", "window", "door", "plain"][v]
        {"log": wall_log, "stone": wall_stone, "timber": wall_timber}[material](m, rng, kind, v == 3)
        return m
    return fn


def gen_pillar(rng, v):
    """v0 a squared oak post on a stone, v1 a pillar of cut stone."""
    m = M()
    if v == 0:
        S3.stone(m, rng, (0, 0, 0.14), (0.26, 0.26, 0.14), 0.1, None, 0.4, 0.04, 0.01)
        beam(m, rng, (0, 0, 0.28), (0, 0, WALL_H), 0.3, 0.3, Y, "#6a584a")
        for k in range(4):
            q = rot(z=k * math.pi / 2)
            beam(m, rng, q @ V((0.14, 0, WALL_H - 0.75)), q @ V((0.5, 0, WALL_H - 0.12)), 0.12, 0.12, q @ Y, "#6a584a")
        beam(m, rng, (-0.32, 0, WALL_H - 0.08), (0.32, 0, WALL_H - 0.08), 0.34, 0.16, UP, "#6a584a")
    else:
        z = 0.0
        k = 0
        while z < WALL_H - 0.05:
            h = min(rng.uniform(0.34, 0.46), WALL_H - z)
            s = 0.3 if k % 2 else 0.27
            S3.stone(m, rng, (0, 0, z + h / 2), (s, s, h / 2 - 0.006), rng.uniform(-0.04, 0.04), W.rock_colour(rng, 0.35 * (1 - z / WALL_H) + 0.05, tint="#c4c6c8"), 0.3, 0.03, 0.01)
            z += h
            k += 1
        S3.stone(m, rng, (0, 0, WALL_H + 0.05), (0.36, 0.36, 0.08), 0.0, None, 0.3, 0.03, 0.0)
        ivy_at(m, rng, WALL_H, 0.5)
    return m


# ================================================================ gables

def gable_top(x, peak):
    """Height of a gable at x: half gables rise from -x to +x, peaks to the middle."""
    return (HALF - abs(x)) * RISE / CELL * 2 if peak else (x + HALF) * RISE / CELL


def gen_gable(material, peak):
    def fn(rng, v):
        m = M()
        top = lambda x: gable_top(x, peak)  # noqa: E731
        if material == "stone":
            block_row(m, rng, (-HALF, 0, 0), (HALF, 0, 0), 0.0, max(top(x) for x in (-HALF, 0, HALF)) + 0.1, 0.42, 0.375,
                      lambda x, z, hw: z > top(x) - 0.08)
        elif material == "log":
            r = 0.155
            k = 0
            while True:
                z = r + k * r * 1.95
                if peak:
                    w = HALF - z * CELL / (2 * RISE)
                    a, b = -w, w
                else:
                    a, b = z * CELL / RISE - HALF, HALF
                if b - a < 0.25:
                    break
                log_course(m, rng, a, b, z, r)
                k += 1
        else:
            pts = [(-HALF, 0.0), (HALF, 0.0)]
            ap = (0.0, top(0.0)) if peak else (HALF, top(HALF))
            for face in (-1, 1):
                y = face * 0.1
                ids = [V((pts[0][0] + 0.1, y, 0.05)), V((pts[1][0] - 0.1 if peak else pts[1][0] - 0.1, y, 0.05)), V((ap[0] - (0.1 if not peak else 0.0), y, ap[1] - 0.15))]
                quad(m, ids if face < 0 else ids[::-1], [(0, 0), (CELL / 1.2, 0), (ap[0] / 1.2 + 1.2, ap[1] / 1.2)], weathered(rng, "#f0ece2", 0.1), "plaster", V((0, face, 0)))
                beam(m, rng, (-HALF, y, 0.06), (HALF, y, 0.06), 0.15, 0.07, V((0, face, 0)), "#5e4c3e")
                beam(m, rng, (0, y, 0.06), (0, y, top(0.0) - 0.1), 0.13, 0.07, V((0, face, 0)), "#5e4c3e")
                if not peak:
                    beam(m, rng, (HALF - 0.09, y, 0.06), (HALF - 0.09, y, top(HALF) - 0.05), 0.15, 0.07, V((0, face, 0)), "#5e4c3e")
        # Barge boards along the sloping edge.
        if peak:
            for sx in (-1, 1):
                beam(m, rng, (sx * (HALF + 0.05), -0.25, -0.05), (0.0, -0.25, top(0.0) + 0.02), 0.2, 0.05, -Y, "#6a584a")
        else:
            beam(m, rng, (-HALF - 0.05, -0.25, -0.05), (HALF + 0.05, -0.25, top(HALF) + 0.02), 0.2, 0.05, -Y, "#6a584a")
        return m
    return fn


# ================================================================ roofs

def thatch_col(rng, tint="#b4a894", mossy=0.55):
    seed = V((rng.uniform(0, 90), 0, 0))
    return lambda co, n: mixc(mulc(C(tint), 0.72 + 0.36 * noise.noise(co * 1.4 + seed)), C("#5c6e34"), mossy * smooth01(noise.noise(co * 0.8 + seed) * 1.6 + 0.3 - co.z * 0.15))


def straws(m, rng, a, b, out, n, ln=0.4):
    a, b = V(a), V(b)
    side = (b - a).normalized()
    nn = side.cross(V(out)).normalized()
    if nn.z < 0:
        nn = -nn
    for k in range(n):
        p = a.lerp(b, rng.random())
        card(m, p, (V(out) + rand_unit(rng) * 0.25).normalized(), side, rng.uniform(ln * 0.6, ln), 0.32, "grass_tall", mulc(C("#8c7a50"), rng.uniform(0.6, 1.0)), normal=nn, segs=1, face=facing(nn, rng))


def roof_rect(m, rng, kind, lo_y, hi_y, lo_z, hi_z, x0=-HALF - 0.04, x1=HALF + 0.04, overhang=0.5):
    """One roof plane from the eave line (y lo_y, z lo_z) up to (hi_y, hi_z), running over the eave by overhang."""
    d = V((0, hi_y - lo_y, hi_z - lo_z)).normalized()
    e0 = V((0, lo_y, lo_z)) - d * overhang
    top = V((0, hi_y, hi_z))
    if kind == "thatch":
        th = 0.34
        nrm = X.cross(d) if (X.cross(d)).z > 0 else -X.cross(d)
        lift = nrm * th * 0.5
        F2.thatched(m, rng, top + lift + d * 0.05, e0 + lift, x1 - x0, th, "#c4b498", 0.4)
    else:
        ln = (top - e0).length
        rows = max(2, int(ln / 0.42))
        nrm = X.cross(d) if (X.cross(d)).z > 0 else -X.cross(d)
        tint = rng.choice(["#b8b0a4", "#c0b4a4", "#aca498"])
        for k in range(rows):
            a = e0 + d * (ln * k / rows)
            b = e0 + d * (ln * (k + 1) / rows + 0.08)
            tilt = nrm * 0.03
            col = weathered(rng, tint, 0.35)
            slab(m, rng, [V((x0, a.y, a.z)) + nrm * 0.07 + tilt, V((x1, a.y, a.z)) + nrm * 0.07 + tilt, V((x1, b.y, b.z)) + nrm * 0.04, V((x0, b.y, b.z)) + nrm * 0.04],
                 0.035, "shingles", col, 3.4, 2, 0.0, up=UP)
        # Rafters seen from under the eave.
        for x in (x0 + 0.2, 0.0, x1 - 0.2):
            beam(m, rng, V((x, e0.y, e0.z)) - nrm * 0.06, V((x, top.y, top.z)) - nrm * 0.06, 0.1, 0.12, nrm, "#6a584a")
    if kind == "thatch":
        nrm = X.cross(d) if (X.cross(d)).z > 0 else -X.cross(d)
        for x in (x0 + 0.25, x1 - 0.25):
            beam(m, rng, V((x, e0.y, e0.z)) - nrm * 0.02, V((x, top.y, top.z)) - nrm * 0.02, 0.1, 0.1, nrm, "#6a584a")


def gen_roof(kind, shape):
    def fn(rng, v):
        m = M()
        if shape == "slope":
            roof_rect(m, rng, kind, -HALF, HALF, 0.0, RISE)
        else:
            h = RISE  # the same pitch as a slope over half a cell: meets the peak gables
            roof_rect(m, rng, kind, -HALF, 0.0, 0.0, h)
            roof_rect(m, rng, kind, HALF, 0.0, 0.0, h)
            if kind == "thatch":  # a bound ridge roll
                log_between(m, rng, (-HALF - 0.05, 0, h + 0.3), (HALF + 0.05, 0, h + 0.3), 0.2, "thatch", (lambda tc: (lambda f, th, co: tc(co, UP)))(thatch_col(rng, "#a0947c", 0.3)), segs=4, sag=0.02, sides=9)
                for k in range(5):
                    x = -HALF + 0.3 + k * 0.6
                    log_between(m, rng, (x, -0.35, h + 0.05), (x + 0.05, 0.35, h + 0.05), 0.025, "bark_dead", segs=3, sag=0.25, sides=5)
            else:
                for sy in (-1, 1):
                    beam(m, rng, (-HALF - 0.05, sy * 0.1, h + 0.16), (HALF + 0.05, sy * 0.1, h + 0.16), 0.24, 0.05, V((0, sy * 0.8, 0.6)).normalized(), "#6c5c4c")
        return m
    return fn


# ================================================================ doors, steps, fences

def gen_door(rng, v):
    """The leaf alone, hinged at x 0 and reaching to +x (the game swings it). v0 boards, v1 iron-bound oak."""
    m = M()
    w, h, t = 1.28, 2.24, 0.07
    n = 5
    for k in range(n):
        x = (k + 0.5) * w / n
        beam(m, rng, (x, 0, 0.02), (x, 0, h), w / n - 0.008, t, -Y, ["#8a7660", "#7c6a56", "#927e66"][k % 3] if v == 0 else ["#4e3e32", "#5a4838", "#4a3a2e"][k % 3])
    if v == 0:
        for z in (0.35, h - 0.35):
            beam(m, rng, (0.05, t / 2 + 0.03, z), (w - 0.05, t / 2 + 0.03, z), 0.14, 0.04, Y, "#6c5a48")
        beam(m, rng, (0.1, t / 2 + 0.03, 0.42), (w - 0.1, t / 2 + 0.03, h - 0.42), 0.12, 0.04, Y, "#6c5a48")
    for z in (0.32, h - 0.32) if v == 0 else (0.28, h / 2, h - 0.28):
        S3.strip(m, [(0.02, -t / 2 - 0.006, z), (w * (0.62 if v == 0 else 0.96), -t / 2 - 0.006, z)], 0.035, "metal_iron", ironwork, 0.006, side=UP)
        R.ball(m, V((0.06, -t / 2 - 0.01, z)), 0.03, IRON, "metal_iron", 0.6, 1)
    if v == 1:
        for z in (0.28, h / 2, h - 0.28):
            for x in (0.15, 0.45, 0.75, 1.05):
                nail(m, (x, -t / 2 - 0.012, z), -Y, 0.02)
    # A ring to pull it by.
    ring = [V((w - 0.2 + math.cos(a) * 0.06, -t / 2 - 0.03, 1.05 + math.sin(a) * 0.06)) for a in [j * math.tau / 10 for j in range(11)]]
    tube(m, ring, [0.009] * 11, "metal_iron", sides=5, colfn=ironwork)
    R.ball(m, V((w - 0.2, -t / 2 - 0.01, 1.11)), 0.025, IRON, "metal_iron", 0.5, 1)
    return m


def gen_steps(rng, v):
    """Three steps up to a floor, 3 m wide, 1 m deep, 0.75 m high (the top at the back)."""
    m = M()
    for k in range(3):
        y0 = -0.5 + k * 0.33
        z = 0.25 * (k + 1)
        x = -HALF
        while x < HALF - 0.02:
            e = min(HALF, x + rng.uniform(0.7, 1.1))
            if HALF - e < 0.4:
                e = HALF
            S3.stone(m, rng, ((x + e) / 2, (y0 + 0.5) / 2, z / 2), ((e - x) / 2 - 0.01, (0.5 - y0) / 2 + 0.005, z / 2), rng.uniform(-0.01, 0.01),
                     W.rock_colour(rng, 0.3, tint="#c4c6c8"), 0.3, 0.03, 0.006)
            x = e
    return m


def gen_fence(rng, v):
    """v0 split rails, v1 palisade of sharpened stakes."""
    m = M()
    if v == 0:
        for x in (-HALF, 0.0, HALF):
            S3.post(m, rng, (x, 0, -0.1), (x + rng.uniform(-0.03, 0.03), 0, 1.25), 0.07, caps=("flat", "flat"))
        for z in (0.45, 0.95):
            for a, b in ((-HALF, 0.0), (0.0, HALF)):
                log_between(m, rng, (a - 0.1, -0.08, z + rng.uniform(-0.04, 0.04)), (b + 0.1, -0.08, z + rng.uniform(-0.04, 0.04)), 0.05, "bark_dead", segs=3, sag=0.04, caps=("broken", "broken"), sides=6)
    else:
        k = 0
        x = -HALF + 0.13
        while x < HALF:
            h = rng.uniform(2.4, 2.75)
            stake(m, rng, (x, rng.uniform(-0.03, 0.03), -0.2), (x + rng.uniform(-0.04, 0.04), rng.uniform(-0.03, 0.03), h), rng.uniform(0.11, 0.135), 0.2, True)
            x += 0.26
            k += 1
        for z in (0.7, 1.9):
            log_between(m, rng, (-HALF, 0.16, z), (HALF, 0.16, z), 0.06, "bark_dead", segs=3, sag=0.02, sides=6)
        for z in (0.7, 1.9):
            for x in (-1.0, 0.0, 1.0):
                rope(m, (x - 0.05, 0.14, z + 0.05), (x + 0.05, -0.14, z - 0.05), 0.015, 0.0)
    return m


def gen_gate(rng, v):
    """The gateway of a fence (v0) or palisade (v1): posts and a top beam, the leaf swings in the game."""
    m = M()
    if v == 0:
        for x in (-HALF, HALF):
            S3.post(m, rng, (x, 0, -0.1), (x, 0, 1.5), 0.09, caps=("flat", "flat"))
        for x in (-HALF, HALF):
            for z in (0.45, 0.95):
                log_between(m, rng, (x - 0.08 * (1 if x > 0 else -1) - (0.0), -0.08, z), (x + (0.18 if x < 0 else -0.18), -0.08, z), 0.05, sides=6)
    else:
        for x in (-HALF - 0.05, HALF + 0.05):
            stake(m, rng, (x, 0, -0.2), (x, 0, 3.2), 0.2, 0.25, True)
        log_between(m, rng, (-HALF - 0.3, 0, 2.9), (HALF + 0.3, 0, 2.9), 0.13, "bark_dead", segs=3, sag=0.02, sides=8)
        F2.standard(m, rng, (-0.45, -0.18, 2.8), 0.9, 1.0, RED, torn=0.3, device=False)
        L.antlers(m, rng, (0, -0.15, 3.05), 0.0, 0.8)
    return m


def gen_gate_leaf(rng, v):
    """Leaves of the gates, hinged at x 0 reaching to +x: v0 a rail gate (3 m), v1 stakes bound together (3 m)."""
    m = M()
    w = CELL - 0.2
    if v == 0:
        for x in (0.05, w - 0.05):
            beam(m, rng, (x, 0, 0.1), (x, 0, 1.15), 0.09, 0.09, Y, GREY)
        for z in (0.25, 0.65, 1.05):
            beam(m, rng, (0.0, 0, z), (w, 0, z), 0.1, 0.06, Y, OAK)
        beam(m, rng, (0.1, 0, 0.2), (w - 0.1, 0, 1.1), 0.09, 0.05, Y, OAK)
    else:
        x = 0.12
        while x < w:
            stake(m, rng, (x, 0, 0.02), (x, 0, rng.uniform(2.3, 2.55)), 0.11, 0.15, True)
            x += 0.24
        for z in (0.5, 1.7):
            beam(m, rng, (0.0, -0.13, z), (w, -0.13, z), 0.16, 0.07, Y, DARK)
        beam(m, rng, (0.1, -0.13, 0.55), (w - 0.1, -0.13, 1.65), 0.13, 0.06, Y, DARK)
    return m


# ================================================================ the station

def builder_bench(rng):
    """The builder's bench: a long trestle table with plans pinned on it and a little model of a house,
    a sawhorse with a board in it, a dressed stone on a block, timber leaning on a rack."""
    m = M()
    H, Lh, D = 0.86, 2.1, 0.86
    for sx in (-1, 1):
        x = sx * (Lh / 2 - 0.25)
        for sy in (-1, 1):
            S3.post(m, rng, (x + sx * 0.08, sy * (D / 2 - 0.04), 0.06), (x, sy * (D / 2 - 0.15), H - 0.06), 0.06)
        beam(m, rng, (x, -D / 2 + 0.03, H - 0.1), (x, D / 2 - 0.03, H - 0.1), 0.1, 0.08, UP, DARK)
    beam(m, rng, (-Lh / 2 + 0.2, 0.0, 0.32), (Lh / 2 - 0.2, 0.0, 0.32), 0.26, 0.04, UP, GREY)
    for k in range(4):
        y = (k - 1.5) * D / 4
        beam(m, rng, (-Lh / 2, y, H), (Lh / 2, y, H), D / 4 - 0.006, 0.07, UP, [OAK, GREY, OAK, "#a88c6c"][k])
    top = H + 0.036
    # The plans: a sheet pinned with nails, lines of a house drawn on it.
    paper = [V((-0.8, -0.3, top + 0.002)), V((-0.1, -0.33, top + 0.002)), V((-0.12, 0.22, top + 0.002)), V((-0.82, 0.25, top + 0.002))]
    quad(m, paper, [(0, 0), (1, 0), (1, 1), (0, 1)], lambda p, n: C("#d8ccaa"), "detail", UP)
    for a, b in (((-0.7, -0.15), (-0.3, -0.16)), ((-0.7, -0.15), (-0.7, 0.08)), ((-0.3, -0.16), (-0.3, 0.07)), ((-0.72, 0.08), (-0.5, 0.2)), ((-0.5, 0.2), (-0.28, 0.07)), ((-0.55, -0.15), (-0.55, -0.02))):
        S3.strip(m, [(a[0], a[1], top + 0.004), (b[0], b[1], top + 0.004)], 0.004, "detail", lambda p, n: C("#3a3028"), 0.0005, side=UP)
    for p in paper:
        nail(m, p + V((0.03 if p.x < -0.4 else -0.03, 0.03 if p.y < 0 else -0.03, 0)), UP, 0.012)
    # A little model of a cottage: stone walls, thatch.
    house = M()
    S3.stone(house, rng, (0, 0, 0.07), (0.16, 0.11, 0.07), 0, None, 0.2, 0.01, 0)
    F2.thatched(house, rng, (0, 0, 0.21), (0, -0.15, 0.13), 0.38, 0.03, mossy=0.3)
    F2.thatched(house, rng, (0, 0, 0.21), (0, 0.15, 0.13), 0.38, 0.03, mossy=0.3)
    into(m, house, (0.35, 0.05, top), rot(z=0.4))
    # Tools: a square, a mallet, a plumb line, chisel.
    S3.strip(m, [(0.05, -0.32, top + 0.004), (0.4, -0.32, top + 0.004)], 0.02, "metal_iron", lambda p, n: STEEL, 0.002, side=UP)
    S3.strip(m, [(0.05, -0.32, top + 0.004), (0.05, -0.1, top + 0.004)], 0.02, "metal_iron", lambda p, n: STEEL, 0.002, side=UP)
    S3.hammer(m, rng, (0.75, -0.2, top + 0.05), (-0.6, 0.8, 0), L=0.32, head=(0.06, 0.06, 0.05), mat="timber")
    tube(m, [V((0.9, 0.3, top)), V((0.9, 0.3, top + 0.06))], [0.03, 0.025], "metal_iron", sides=8, colfn=ironwork, cap1="flat")
    # Sawhorse with a board in it, and a stone being dressed on a block.
    for sx in (-1, 1):
        for sy in (-1, 1):
            S3.post(m, rng, (1.45 + sx * 0.32, -0.6 + sy * 0.25, 0.0), (1.45 + sx * 0.3, -0.6, 0.62), 0.04)
    beam(m, rng, (1.1, -0.6, 0.64), (1.8, -0.6, 0.64), 0.1, 0.08, UP, DARK)
    beam(m, rng, (0.9, -0.62, 0.72), (2.0, -0.58, 0.72), 0.22, 0.04, UP, OAK)
    billet(m, rng, (-1.5, -0.55, 0.0), 0.2, 0.3, 0.45, True)
    S3.stone(m, rng, (-1.5, -0.55, 0.62), (0.22, 0.17, 0.16), 0.3, None, 0.05, 0.01, 0)
    for k in range(5):
        S3.stone(m, rng, (-1.5 + rng.uniform(-0.4, 0.4), -0.55 + rng.uniform(-0.4, 0.3), 0.02), (0.03, 0.02, 0.015), rng.uniform(0, 3), None, 0.0, 0.005, 0.3)
    # Timber leaning on a rack behind.
    for k in range(6):
        x = -0.9 + k * 0.34
        beam(m, rng, (x, D / 2 + 0.25, 0.02), (x + 0.1, D / 2 + 0.05, 1.8), 0.12, 0.08, -Y, rng.choice([OAK, GREY, PALE]))
    beam(m, rng, (-1.1, D / 2 + 0.06, 1.55), (1.1, D / 2 + 0.06, 1.55), 0.08, 0.06, UP, DARK)
    for x in (-1.05, 1.05):
        S3.post(m, rng, (x, D / 2 + 0.06, 0.0), (x, D / 2 + 0.06, 1.62), 0.05)
    S3.moss_tufts(m, rng, [(-1.0, 0.4, 0), (1.0, -0.3, 0), (1.9, 0.3, 0)], 4)
    return m


# ================================================================ furniture, lights, decoration

from building_kit_furnish import FURNISH  # noqa: E402

SETS = [
    ("build_floor", gen_floor, 3),
    ("build_wall_log", gen_wall("log"), 4), ("build_wall_stone", gen_wall("stone"), 4), ("build_wall_timber", gen_wall("timber"), 4),
    ("build_pillar", gen_pillar, 2),
    ("build_gable_log", gen_gable("log", False), 1), ("build_gable_stone", gen_gable("stone", False), 1), ("build_gable_timber", gen_gable("timber", False), 1),
    ("build_peak_log", gen_gable("log", True), 1), ("build_peak_stone", gen_gable("stone", True), 1), ("build_peak_timber", gen_gable("timber", True), 1),
    ("build_roof_thatch", gen_roof("thatch", "slope"), 1), ("build_roof_shingle", gen_roof("shingle", "slope"), 1),
    ("build_ridge_thatch", gen_roof("thatch", "peak"), 1), ("build_ridge_shingle", gen_roof("shingle", "peak"), 1),
    ("build_door", gen_door, 2), ("build_steps", gen_steps, 1), ("build_fence", gen_fence, 2), ("build_gate", gen_gate, 2), ("build_gate_leaf", gen_gate_leaf, 2),
] + FURNISH

import building_kit_shapes as SH  # noqa: E402

SHAPES = SH.make(sys.modules[__name__])  # (family, fn, variants, category): the second set of shapes and materials
SETS = SETS + [s[:3] for s in SHAPES]
CATEGORY = {s[0]: s[3] for s in SHAPES}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = next((a[5:].split(",") for a in argv if a.startswith("only=")), None)
    if "textures" in argv or not os.path.exists(os.path.join(W.TEX_DIR, "rug.png")):
        generate_textures()
    sets = [s for s in SETS if only is None or any(s[0].startswith(o) for o in only)]
    cats = {"build": "build_structure", "furn": "build_furniture", "lamp": "build_light", "deco": "build_decor"}
    W.catalogue = lambda: [("%s_%02d" % (n, v + 1), CATEGORY.get(n, cats[n.split("_")[0]]), f, v) for n, f, c in SETS for v in range(c)]
    if sets:
        W.build([s[0] for s in sets])
        for n, _, c in sets:
            for v in range(c):
                R.refresh("%s_%02d" % (n, v + 1))
    if only is None or "builder_bench" in only:
        kit = W.OUT
        W.OUT = S3.OUT
        m = builder_bench(random.Random(zlib.crc32(b"station-builder_bench")))
        ob = m.object("builder_bench", bpy.context.scene.collection)
        W.export(ob)
        R.refresh("builder_bench")
        print("STATION builder_bench %6d tris" % sum(len(f[0]) - 2 for f in m.faces), [round(x, 2) for x in ob.dimensions])
        W.OUT = kit


if __name__ == "__main__":
    main()

"""Things to come across in the woods, so that exploring is more than trees. Pieces of the small sites of
scripts/world/wild_sites.gd:

  rune_*   what the old people left   standing stones, way markers, dial, gates, sunken heads, cairns, carved tree
  old_*    what people abandoned      cottages, chimney, shed, carts, boats, tower, graves, shrines, idols, gibbet ...
  camp_*   who lives here now         tents, bedrolls, fires, seats, supplies, racks, cage, barricades, charcoal kiln ...
  giant_*  the old forest itself      hollow logs, great stumps, an uprooted tree, tall mushrooms, bones of something big

Same granite, cut stone, bark, planks, hide and foliage as the rest of the Wildwood kit; signs of the old people glow
teal. Fronts face -Y (= Godot +Z).

  Blender -b --factory-startup --python tools/blender/forest_finds.py -- [textures] [only=rune_,camp_tent]
-> assets/source_models/wildwood/<family>_<nn>.gltf (+ catalog.json)"""
import math
import os
import sys
import zlib

import bmesh
import numpy as np
from mathutils import Matrix, Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import goblin_camp as G  # noqa: E402  (sets W up for the 3D kit)
import locations as L  # noqa: E402
import resources3d as R  # noqa: E402
import wildwood as W  # noqa: E402
import wildwood_build as B  # noqa: E402
import wildwood_tex as T  # noqa: E402

KIT_OUT, KIT_TEX = W.OUT, W.TEX_DIR
import stations3d as S3  # noqa: E402
from goblin_camp import bone_stick, grass_foot, hide_col, rope, sheet, skull, stake  # noqa: E402
from items3d import lathe  # noqa: E402
from locations import OLD, beast, block, candle, greens, lantern, rock, rot, sign  # noqa: E402
from stations3d import beam  # noqa: E402
from wildwood import C, M, UP, card, facing, leafc, mixc, mulc, path, rand_unit, smooth01, taper, tube  # noqa: E402
from wildwood_build import _bm_box, _bm_cyl, ivy, log_between, log_col, place, weathered  # noqa: E402

W.OUT, W.TEX_DIR = KIT_OUT, KIT_TEX
W.MATERIALS.update({"canvas": ("canvas", False)})
V = Vector
ID = Matrix.Identity(3)
LINEN, GREYWOOD, MOSS = "#a89c84", "#a69a8a", C("#56702e")


def tex_canvas(rng, h=512, w=512):
    """Coarse undyed linen: woven threads, water stains, darker seams of dirt."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    weave = 0.5 + 0.25 * np.sin(x * math.tau / 8) * np.sign(np.sin(y * math.tau / 16)) + 0.25 * np.sin(y * math.tau / 8) * np.sign(np.sin(x * math.tau / 16))
    big = T.fbm(h, w, 4, rng, octaves=5)
    stain = T.fbm(h, w, 7, rng, octaves=4)
    col = T.lerp(T.rgb("#a2947c"), T.rgb("#d2c6ae"), big)
    col = T.lerp(col, T.rgb("#6c5c46"), T.smooth(0.5, 0.95, stain) * 0.35)
    col = col * (0.86 + 0.2 * weave)[..., None]
    return T.relief(col, weave * 0.35 + big * 0.5, 1.0, ao=0.15)


# ================================================================ building blocks

def into(m, s, at=(0, 0, 0), r=ID, k=1.0):
    """Puts a finished piece into another: turned, scaled and moved."""
    base = len(m.verts)
    at = V(at)
    m.verts.extend(at + r @ (v * k) for v in s.verts)
    for idx, uvs, cols, mat, nrm in s.faces:
        m.faces.append((tuple(i + base for i in idx), uvs, cols, mat, None if nrm is None else tuple(r @ V(n) for n in nrm)))


def fern_spots(rng, n, r0, r1):
    out = []
    for k in range(n):
        a = rng.uniform(0, math.tau)
        out.append(V((math.cos(a), math.sin(a), 0)) * rng.uniform(r0, r1))
    return out


def ragged(rng, lo, hi, freq=1.1):
    """A broken wall's top: height along x."""
    s = rng.uniform(0, 50)
    return lambda x: lo + (hi - lo) * smooth01(0.5 + 0.95 * noise.noise(V((x * freq, s, 0))) + 0.15 * noise.noise(V((x * 4, s, 3))))


def fieldwall(m, rng, a, b, top, thick=0.24, course=0.29, hole=None, moss=0.45, col=None):
    """Dry wall of rough stones from a to b; top(x) its height, hole(x, z) leaves doors and windows open."""
    a, b = V(a), V(b)
    d = (b - a)
    length = d.length
    d.normalize()
    side = V((-d.y, d.x, 0))
    yaw = math.atan2(d.y, d.x)
    j = 0
    while j * course < 6:
        z = (j + 0.5) * course
        x = -rng.uniform(0, 0.2)
        any_ = False
        while x < length:
            w = rng.uniform(0.34, 0.72)
            c = x + w / 2
            if z < top(c) and not (hole and hole(c, z)) and c < length + 0.1:
                S3.stone(m, rng, a + d * c + side * rng.uniform(-0.03, 0.03) + UP * (z - 0.06), (w / 2 - 0.008, thick * rng.uniform(0.9, 1.1), course / 2 - 0.004), yaw, col, moss + 0.25 * (z > top(c) - course), 0.05, 0.05)
                any_ = True
            x += w
        if not any_ and j > 2:
            break
        j += 1


def rubble(m, rng, n, cx, cy, sx, sy, s=0.2, moss=0.7):
    for _ in range(n):
        k = rng.uniform(0.6, 1.25) * s
        S3.stone(m, rng, (cx + rng.uniform(-sx, sx), cy + rng.uniform(-sy, sy), k * 0.4), (k * 1.25, k * 0.85, k * 0.65), rng.uniform(0, math.pi), None, moss, 0.06, 0.3)


def charred(rng):
    s = rng.uniform(0, 50)
    return lambda f, th, co: mixc(C("#1b1714"), C("#5c5048"), smooth01(noise.noise(co * 2.3 + V((s, 0, 0))) * 1.6 + 0.1) * 0.55)


def barrel(m, rng, at, r=0.3, h=0.8, axis=UP, tint="#a08c76", lid=True):
    prof = [(0, 0.02), (r * 0.84, 0.02), (r * 0.86, 0), (r * 0.97, h * 0.25), (r, h * 0.5), (r * 0.97, h * 0.75), (r * 0.86, h), (r * 0.8, h), (r * 0.8, h - 0.04), (0, h - 0.04 if lid else 0.1)]
    wood = weathered(rng, tint, 0.2)
    lathe(m, at, prof, lambda co, n: mulc(wood(co, n), 0.82 + 0.3 * (math.sin(math.atan2(co.y - at[1], co.x - at[0]) * 14) > -0.8)), "planks", n=14, axis=axis)
    for k in (0.14, 0.36, 0.64, 0.86):
        S3.hoop(m, V(at) + V(axis).normalized() * h * k, r * (0.855 + 0.15 * math.sin(math.pi * k) ** 0.8), 0.045, 14, C("#4c3a30"), axis, 0.008, "metal_rust")


def sack(m, rng, at, s=1.0, lie=False, tint="#b4a284"):
    """Tied linen sack, slumped."""
    r = 0.22 * s
    c = weathered(rng, tint, 0.05)
    ax = V((rng.uniform(-1, 1), rng.uniform(-1, 1), 0.35)).normalized() if lie else (UP + rand_unit(rng) * 0.15).normalized()
    at = V(at) + (UP * r * 0.85 if lie else V())
    lathe(m, at, [(0, 0), (r * 0.8, 0.0), (r * 1.12, r * 0.45), (r * 1.1, r * 1.1), (r * 0.8, r * 1.8), (r * 0.3, r * 2.2), (r * 0.2, r * 2.3), (r * 0.42, r * 2.65), (0, r * 2.5)], c, "canvas", n=11, axis=ax, bump=0.14, seed=rng.uniform(0, 50))
    S3.cord(m, at + ax * r * 2.28, ax, r * 0.26, 2, 0.012)


def crate(m, rng, at, s=0.34, yaw=0.0, lid=True, tint="#b0a08e"):
    at = V(at) + UP * s
    r = rot(z=yaw)
    for ax in range(4):
        q = rot(z=yaw + ax * math.pi / 2)
        for k in range(3):
            z = (k - 1) * s * 0.66
            beam(m, rng, at + q @ V((-s, -s, z)), at + q @ V((s, -s, z)), s * 0.62, 0.035, q @ V((0, -1, 0)), tint, ends=False, bevel=0.006, wear=0.6)
        p = q @ V((s, -s, 0))
        beam(m, rng, at + p - UP * s * 1.02, at + p + UP * s * 1.02, 0.07, 0.07, q @ V((0, -1, 0)), "#8c7c6a", bevel=0.008, wear=0.5)
    place(m, _bm_box((s * 0.96, s * 0.96, 0.015), 0), "planks", at - UP * s * 0.7, (0, 0, yaw), C("#4c4036"))
    if lid:
        for k in range(3):
            y = (k - 1) * s * 0.66
            beam(m, rng, at + r @ V((-s * 1.03, y, s * 0.98)), at + r @ V((s * 1.03, y, s * 0.98)), s * 0.62, 0.035, UP, tint, bevel=0.006, wear=0.6)


def wheel(m, rng, c, r=ID, rad=0.52, broken=False):
    """Cart wheel in its own XZ plane (axle along Y)."""
    c = V(c)
    at = lambda a, q: c + r @ V((math.cos(a) * q, 0, math.sin(a) * q))  # noqa: E731
    n = 18
    end = int(n * 0.72) if broken else n
    wood = lambda f, th, co: mulc(C("#8e8070"), 0.8 + 0.3 * noise.noise(co * 6))  # noqa: E731
    tube(m, [at(k * math.tau / n, rad) for k in range(end + 1)], [0.045] * (end + 1), "planks", sides=6, colfn=wood, cap0="broken" if broken else None, cap1="broken" if broken else None, rng=rng)
    tube(m, [at(k * math.tau / n, rad + 0.04) for k in range(end)], [0.018] * end, "metal_rust", sides=5, colfn=lambda f, th, co: C("#5c4030"))
    for k in range(8):
        a = (k + 0.3) * math.tau / 8
        if broken and a > math.tau * 0.72:
            tube(m, [at(a, 0.05), at(a + 0.05, rad * rng.uniform(0.35, 0.6))], [0.026, 0.02], "planks", sides=5, colfn=wood, cap1="broken", rng=rng)
            continue
        tube(m, [at(a, 0.05), at(a, rad)], [0.028, 0.022], "planks", sides=5, colfn=wood)
    ax = r @ V((0, 1, 0))
    tube(m, [c - ax * 0.13, c - ax * 0.06, c + ax * 0.06, c + ax * 0.13], [0.06, 0.1, 0.1, 0.06], "planks", sides=9, colfn=wood, cap0="flat", cap1="flat")


def cloth(m, rng, grid, tint=LINEN, skip=None, out=None, dark=0.42):
    c = C(tint)
    s = V((rng.uniform(0, 60), 0, 0))
    sheet(m, grid, "canvas", lambda co, t: mulc(mixc(c, C("#5c5a3c"), 0.5 * smooth01(0.35 - co.z * 1.4 + noise.noise(co * 1.8 + s) * 0.8)), 0.82 + 0.28 * noise.noise(co * 1.3 + s)), 1.1, outward=out, back=mulc(c, dark), skip=skip)


def fur(m, rng, at, yaw, w, d, tint="#8a7a68", lift=0.07):
    """A hide spread on the ground, wavy edges."""
    r = rot(z=yaw)
    s = rng.uniform(0, 50)
    n = 7
    grid = []
    for j in range(n + 1):
        row = []
        for i in range(n + 1):
            u, v = i / n * 2 - 1, j / n * 2 - 1
            k = 1 - 0.16 * abs(u * v) + 0.1 * noise.noise(V((u * 1.5, v * 1.5, s)))
            edge = max(abs(u), abs(v)) ** 4
            row.append(V(at) + r @ V((u * w * k, v * d * k, lift * (1 - edge) + 0.02 * noise.noise(V((u * 3, v * 3, s))) + 0.015)))
        grid.append(row)
    c = C(tint)
    sheet(m, grid, "hide", lambda co, t: mulc(c, 0.85 + 0.4 * noise.noise(co * 5 + V((s, 0, 0)))), 0.8, outward=lambda q: UP)


def bedroll(m, rng, at, yaw, tint="#8a7a68", blanket="#6c5c50"):
    fur(m, rng, at, yaw, 0.42, 0.98, tint)
    r = rot(z=yaw)
    n = 6
    grid = [[V(at) + r @ V(((i / n - 0.5) * 0.86, -0.85 + j / 5 * 1.15, 0.05 + 0.13 * math.sin(math.pi * i / n) ** 0.6 + 0.03 * noise.noise(V((i, j * 0.8, yaw))))) for i in range(n + 1)] for j in range(6)]
    cloth(m, rng, grid, blanket, out=lambda c: UP)
    s = M()
    lathe(s, (-0.27, 0, 0.11), [(0, 0), (0.07, 0.02), (0.11, 0.12), (0.12, 0.27), (0.11, 0.42), (0.07, 0.52), (0, 0.54)], weathered(rng, "#a49478", 0), "canvas", n=9, axis=V((1, 0, 0)), bump=0.12, seed=rng.uniform(0, 9))
    into(m, s, V(at) + r @ V((0, 0.72, 0)), r)


def disc(m, at, r, col, n=18, wob=0.12, seed=0.0):
    """Flat stain on the ground: ash, trampled earth."""
    c = V(at)
    n = max(n, 26)
    o = [V((math.cos(k * math.tau / n), math.sin(k * math.tau / n), 0)) for k in range(n)]
    uv = lambda p: (p.x * 1.3, p.y * 1.3)  # noqa: E731
    rows = [[c + UP * 0.014 + q * r * 0.55 for q in o], [c + q * r * (1 + wob * 1.6 * noise.noise(q * 2.2 + V((seed, r, 0)))) for q in o]]
    mid = m.v(c + UP * 0.016)
    ids = [[m.v(p) for p in row] for row in rows]
    dark = lambda p: mulc(col, 0.85 + 0.5 * noise.noise(p * 2.5))  # noqa: E731
    for k in range(n):
        j = (k + 1) % n
        m.face((mid, ids[0][k], ids[0][j]), (uv(c), uv(rows[0][k]), uv(rows[0][j])), (col, dark(rows[0][k]), dark(rows[0][j])), "detail", [UP] * 3)
        q = (rows[0][k], rows[1][k], rows[1][j], rows[0][j])
        m.face((ids[0][k], ids[1][k], ids[1][j], ids[0][j]), [uv(p) for p in q], [dark(p) for p in q], "detail", [UP] * 4)


def menhir(m, rng, at, w, d, h, lean=ID, moss=0.5, signs=3, size=None, tip=0.3, dim=False):
    """Standing stone with one face worked flat, a column of signs on it (front = -Y)."""
    s = M()
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=8, use_grid_fill=True)
    seed = V((rng.uniform(0, 50), rng.uniform(0, 50), 0))
    slope = rng.uniform(-0.2, 0.2)
    for v in bm.verts:
        c = v.co.copy()
        z = (c.z + 1) / 2
        k = 1 - 0.2 * abs(c.x * c.y) ** 2
        wide = (1 - 0.3 * z ** 2.2 + 0.12 * math.sin(z * 3 + seed.x)) * k
        top = 1 - tip * abs(c.x) ** 1.7 + slope * c.x - 0.12 * (c.y + 1) / 2 + 0.1 * noise.noise(V((c.x * 2, c.y * 2, 0)) + seed)
        p = V((c.x * w * wide, c.y * d * (k if c.y > 0 else 1) * (1 - 0.25 * z * (c.y > 0)), z * top * (h + 0.4) - 0.4))
        n = noise.noise(p * 2.2 + seed) * 0.09 + noise.noise(p * 5.5 + seed) * 0.035
        flat = smooth01(-c.y * 6 - 5 + 0.6 * (abs(c.x) < 0.8))  # the worked face stays plane
        out = V((c.x, c.y, 0.3 * c.z)).normalized()
        v.co = p + out * n * (1 - 0.9 * flat) * min(1.5, w * 2)
    bm.normal_update()
    s.add_bm(bm, "granite", W.box_uv(1.8), W.rock_colour(rng, moss, "#aeb3b4"), sharp=math.radians(30))
    bm.free()
    size = size or min(w * 0.42, h * 0.5 / max(1, signs))
    k0 = len(s.faces)
    for k in range(signs):
        z = h * (0.28 + 0.52 * (k + 0.5) / signs)
        sign(s, rng, (0.08 * w * math.sin(k * 2.1), -d - 0.012, z), (0, -1, 0), size)
    if dim:
        fade(s, k0)
    into(m, s, at, lean)


def fade(m, k0):
    """Signs that have gone out: only the cut groove is left."""
    for i in range(k0, len(m.faces)):
        f = m.faces[i]
        if f[3] == "glow_rune":
            m.faces[i] = (f[0], f[1], (C("#3c5450"),) * len(f[2]), "detail", f[4])


def mushroom(m, rng, at, h, r, cap, lean=0.1, under="#b8a888", stem="#8c8068", spots=None):
    """Tall realistic mushroom: ringed stem, domed cap with gills in the shade."""
    at = V(at)
    d = (UP + V((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)) * lean).normalized()
    pts = path(at - UP * 0.1, d, h + 0.1, 6, rng, 0.05, up=0.3)
    sr = r * 0.2
    tube(m, pts, [sr * 1.5, sr * 1.15, sr, sr * 0.9, sr * 0.85, sr * 0.8, sr * 0.9], "detail", sides=9, colfn=lambda f, th, co: mulc(mixc(C("#5c5240"), C(stem), smooth01(f * 1.6)), 0.85 + 0.15 * math.sin(th * 5)))
    top, ax = pts[-1], (pts[-1] - pts[-2]).normalized()
    c = C(cap)
    sd = rng.uniform(0, 50)
    col = lambda co, n: mulc(mixc(c, mulc(c, 0.45), smooth01(1 - (co - top).dot(ax) / (r * 0.5))), 0.8 + 0.5 * noise.noise(co * 3 / r * 0.5 + V((sd, 0, 0))))  # noqa: E731
    lathe(m, top, [(r * 0.97, -r * 0.16), (r, -r * 0.1), (r * 0.85, r * 0.12), (r * 0.6, r * 0.34), (r * 0.3, r * 0.48), (0, r * 0.52)], col, "detail", n=18, axis=ax, bump=0.06, seed=sd)
    gill = lambda co, n: mulc(C(under), 0.35 + 0.25 * (math.sin(math.atan2(co.y - top.y, co.x - top.x) * 24) > 0))  # noqa: E731
    lathe(m, top, [(sr, r * 0.03), (r * 0.6, -r * 0.02), (r * 0.97, -r * 0.16)], gill, "detail", n=18, axis=ax, bump=0.06, seed=sd)
    if spots:
        q = ax.to_track_quat("Z", "Y").to_matrix()
        for k in range(12):
            a, e = k * 2.4, 0.15 + 0.75 * (k / 12) ** 0.6
            p = top + q @ V((math.cos(a) * r * e, math.sin(a) * r * e, r * (0.53 - 0.5 * e ** 2.2)))
            R.ball(m, p, r * 0.06 * rng.uniform(0.6, 1.2), C(spots), "detail", 0.6, 1)


def shelf(m, rng, at, out, r, col="#9a7a50"):
    """Bracket fungus on a trunk."""
    out = V(out).normalized()
    side = UP.cross(out).normalized()
    n = 8
    rim = [V(at) + (out * math.sin(math.pi * k / n) * r + side * math.cos(math.pi * k / n) * r) for k in range(n + 1)]
    c = C(col)
    top, low = m.v(V(at) + UP * r * 0.3), m.v(V(at) - UP * r * 0.15)
    ids = [m.v(p) for p in rim]
    for k in range(n):
        for tri, nn, cc in (((top, ids[k], ids[k + 1]), (UP + out * 0.5).normalized(), (mulc(c, 0.6), C("#d0bc94"), C("#d0bc94"))), ((low, ids[k + 1], ids[k]), (-UP + out * 0.3).normalized(), (mulc(c, 0.5),) * 3)):
            a, b, d = (m.verts[i] for i in tri)
            t = tri if (b - a).cross(d - a).dot(nn) > 0 else (tri[0], tri[2], tri[1])
            m.face(t, ((0, 0), (1, 0), (1, 1)), cc, "detail", [nn] * 3)


# ================================================================ rune_*  the old people

def gen_rune_stone(rng, v):
    """Standing stones with glowing signs: upright, leaning, a broken one with its top beside it, a pair."""
    m = M()
    if v == 0:
        menhir(m, rng, (0, 0, 0), 0.55, 0.32, 2.7, rot(x=-0.04, y=0.03), 0.5, 4)
    elif v == 1:
        menhir(m, rng, (0, 0, 0), 0.7, 0.36, 2.2, rot(x=0.16, y=-0.14), 0.65, 3)
        rock(m, rng, (0.6, 0.45, 0.4), (-0.7, 0.35, 0), 0.7)
    elif v == 2:
        menhir(m, rng, (0, 0, 0), 0.6, 0.34, 1.25, rot(y=0.05), 0.6, 1, 0.3, 0.1)
        menhir(m, rng, (1.35, -0.55, 0.28), 0.5, 0.28, 1.25, rot(x=-1.42, z=0.7), 0.7, 2, 0.24)
        rubble(m, rng, 6, 0.7, 0.1, 0.8, 0.6, 0.16)
    else:
        menhir(m, rng, (-0.5, 0, 0), 0.42, 0.28, 2.3, rot(y=-0.07), 0.55, 3)
        menhir(m, rng, (0.62, -0.15, 0), 0.4, 0.26, 1.5, rot(x=-0.06, y=0.12, z=0.2), 0.6, 2)
    for k in range(5):
        a = k * 1.3 + rng.uniform(0, 0.5)
        rock(m, rng, (0.24, 0.2, 0.16), (math.cos(a) * 0.85, math.sin(a) * 0.65, 0), 0.7, subdiv=2)
    greens(m, rng, fern_spots(rng, 3, 0.8, 1.1))
    grass_foot(m, rng, fern_spots(rng, 5, 0.4, 0.8), 10, 0.2)
    return m


def gen_rune_marker(rng, v):
    """Knee-high way stones, one sign each."""
    m = M()
    menhir(m, rng, (0, 0, 0), 0.26 + 0.03 * v, 0.18, 0.75 + 0.15 * v, rot(x=-0.08 + 0.08 * v, y=(0.1, -0.12, 0.04)[v]), 0.65, 1, 0.27, dim=v == 2)
    for k in range(3):
        rock(m, rng, (0.16, 0.13, 0.1), (rng.uniform(-0.4, 0.4), rng.uniform(-0.1, 0.35), 0), 0.7, subdiv=2)
    grass_foot(m, rng, [(0.2, 0.1, 0), (-0.25, 0, 0)], 8, 0.15)
    return m


def gen_rune_dial(rng, v):
    """Cracked round stone laid in the ground, a ring of signs about a sun of grooves."""
    m = M()
    n = 10
    for ring_, (r0, r1) in enumerate(((1.12, 1.85), (0.1, 1.06))):
        cnt = n if ring_ == 0 else 5
        for k in range(cnt):
            if ring_ == 0 and k in (3, 8):
                continue
            a0, a1 = (k + 0.02) * math.tau / cnt, (k + 0.98) * math.tau / cnt
            z = rng.uniform(0.07, 0.14)
            tilt = (rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03))
            bm = bmesh.new()
            rows = []
            for rr in (r0, (r0 + r1) / 2, r1):
                rows.append([bm.verts.new((math.cos(a0 + (a1 - a0) * t / 4) * rr, math.sin(a0 + (a1 - a0) * t / 4) * rr, 0)) for t in range(5)])
            for p, q in zip(rows, rows[1:]):
                for t in range(4):
                    bm.faces.new((p[t], q[t], q[t + 1], p[t + 1]))
            ext = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
            for e in ext["geom"]:
                if isinstance(e, bmesh.types.BMVert):
                    e.co.z += 0.3
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
            for q in bm.verts:
                q.co.z += z - 0.3 + q.co.x * tilt[0] + q.co.y * tilt[1] + 0.015 * noise.noise(q.co * 4)
            bm.normal_update()
            m.add_bm(bm, "stone_block", W.box_uv(1.2), W.rock_colour(rng, 0.55, "#c0c4c4"), sharp=math.radians(40))
            bm.free()
            if ring_ == 0:
                am = (a0 + a1) / 2
                o = V((math.cos(am), math.sin(am), 0))
                sign(m, rng, o * 1.48 + UP * (z + 0.02), UP, 0.3, o)
    for k in range(8):
        a = k * math.tau / 8
        o = V((math.cos(a), math.sin(a), 0))
        s = V((-o.y, o.x, 0)) * 0.022
        q = [o * 0.35 - s, o * (0.9 if k % 2 else 0.7) - s * 0.3, o * (0.9 if k % 2 else 0.7) + s * 0.3, o * 0.35 + s]
        m.face([m.v(p + UP * 0.165) for p in q], [(0, 0), (1, 0), (1, 1), (0, 1)], [C("#1c6c60")] * 4, "glow_rune", [UP] * 4)
    L.drum(m, rng, (0, 0, 0.14), 0.28, 0.16, 0.4)
    sign(m, rng, (0, 0, 0.215), UP, 0.2, V((0, 1, 0)))
    grass_foot(m, rng, fern_spots(rng, 14, 1.7, 2.0) + fern_spots(rng, 4, 1.05, 1.12), 26, 0.12)
    return m


def gen_rune_arch(rng, v):
    """Gate of two standing stones; v2 has dropped its lintel."""
    m = M()
    h = 2.7
    menhir(m, rng, (-1.15, 0, 0), 0.45, 0.38, h, rot(y=0.03), 0.5, 3, 0.3, 0.08)
    menhir(m, rng, (1.15, 0, 0), 0.45, 0.38, h * (1 if v == 0 else 0.92), rot(y=-0.02 + 0.1 * v), 0.55, 3, 0.3, 0.08)
    if v == 0:
        block(m, rng, (0, 0, h + 0.06), (1.85, 0.46, 0.27), 0.75, 0.02, 0)
        for x in (-0.9, 0, 0.9):
            sign(m, rng, (x, -0.475, h + 0.06), (0, -1, 0), 0.24)
        ivy(m, rng, (0.7, -0.4, h + 0.3), 0.6, 9)
        ivy(m, rng, (-1.3, 0.35, h + 0.3), 0.4, 6)
    else:
        s = M()
        block(s, rng, (0, 0, 0), (1.6, 0.44, 0.27), 0.8)
        for x in (-0.8, 0, 0.8):
            sign(s, rng, (x, -0.455, 0.0), (0, -1, 0), 0.24)
        into(m, s, (0.5, -0.95, 0.42), rot(x=-0.45, y=0.2, z=0.3))
        rubble(m, rng, 6, 0, 0.2, 1.4, 0.8, 0.2)
        ivy(m, rng, (-1.15, -0.35, h), 0.3, 8)
    greens(m, rng, [(-1.8, 0.2, 0), (1.8, -0.2, 0), (1.5, 0.6, 0)])
    grass_foot(m, rng, [(-1.1, -0.5, 0), (1.2, -0.5, 0), (-0.8, 0.5, 0)], 14, 0.4)
    return m


def gen_rune_head(rng, v):
    """Huge stone head sunk in the ground to the mouth (v1) or fallen on its side (v2): all that stands of a colossus."""
    s = M()
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1.0)
    seed = V((rng.uniform(0, 50), 0, 0))
    g = lambda x, z, cx, cz, sx, sz: math.exp(-((x - cx) / sx) ** 2 - ((z - cz) / sz) ** 2)  # noqa: E731
    deep = {}
    for q in bm.verts:
        c = q.co
        x, z = c.x, c.z
        front = smooth01((-c.y - 0.1) * 3)
        ax = abs(x)
        k = 0.0
        k += 0.2 * g(ax, z, 0.3, 0.33, 0.36, 0.07)  # brow
        k -= 0.3 * g(ax, z, 0.36, 0.13, 0.2, 0.12)  # sockets
        k += 0.16 * g(ax, z, 0.36, 0.1, 0.12, 0.055)  # the eye itself
        k += 0.42 * g(x, z, 0, -0.1, 0.09 + 0.1 * max(0, 0.2 - z), 0.2) + 0.2 * g(x, z, 0, 0.16, 0.075, 0.16)  # nose
        k += 0.09 * g(ax, z, 0.5, -0.12, 0.16, 0.14) - 0.08 * g(ax, z, 0.42, -0.4, 0.12, 0.16)  # cheeks
        k -= 0.2 * g(x, z, 0, -0.49, 0.27, 0.035)  # mouth
        k += 0.12 * g(x, z, 0, -0.4, 0.22, 0.045) + 0.12 * g(x, z, 0, -0.58, 0.18, 0.05)
        k += 0.17 * g(x, z, 0, -0.82, 0.22, 0.12)  # chin
        deep[q.index] = smooth01(g(ax, z, 0.36, 0.17, 0.2, 0.09) * 0.8 + g(x, z, 0, -0.49, 0.28, 0.04) + 0.6 * g(ax, z, 0.14, -0.27, 0.06, 0.05)) * front
        band = 0.07 * (0.5 < z < 0.66)
        wear = (0.1 * noise.noise(c * 1.7 + seed) + 0.05 * noise.noise(c * 5 + seed)) * (1 - 0.65 * front)
        chip = -0.22 * smooth01((noise.noise(c * 1.3 - seed) - 0.28) * 6) * (1 - 0.8 * front)
        q.co = V((x * 0.86 * (1 + band), c.y * 0.92 * (1 + band), z * 1.22)) + c * (wear + chip) + V((0, -1, 0)) * k * front
    bmesh.ops.scale(bm, verts=bm.verts, vec=(1.5,) * 3)
    bm.normal_update()
    stone = W.rock_colour(rng, 0.55, "#b2b5ae")
    s.add_bm(bm, "granite", W.box_uv(2.2), lambda co, n: mulc(stone(co, n), 0.95 + 0.3 * noise.noise(co * 0.9 + seed)), sharp=math.radians(42))
    base = len(s.faces)
    s.faces = [(f[0], f[1], tuple(mulc(c, 1 - 0.72 * deep.get(i, 0)) for c, i in zip(f[2], f[0])), f[3], f[4]) for f in s.faces[:base]]
    bm.free()
    for sx in (-1, 1):  # the eyes still see
        at, n = L.hit(s, (sx * 0.5, -3, 0.2), (0, 1, 0))
        R.ball(s, at + V((0, 0.02, 0)), 0.085, C("#9cf0e0"), "glow_cap", 0.5, 2)
    at, n = L.hit(s, (0, -3, 1.05), (0, 1, 0))
    sign(s, rng, at + n * 0.02, n, 0.3)
    m = M()
    if v == 0:
        into(m, s, (0, 0, 1.2), rot(x=-0.3, y=0.12, z=0.1), 1.0)
        ivy(m, rng, (0.6, 0.1, 2.75), 0.6, 12)
    else:
        into(m, s, (0, 0, 0.95), rot(z=0.1) @ rot(x=-0.6) @ rot(y=1.15), 0.95)
        ivy(m, rng, (0.3, 0.2, 2.1), 0.9, 12)
    for a in (0.3, 1.4, 2.7, 3.6, 5.6):
        rock(m, rng, (0.5, 0.42, 0.32), (math.cos(a) * 1.75, math.sin(a) * 1.6, 0), 0.75)
    rubble(m, rng, 7, 0, -1.7, 1.5, 0.5, 0.18)
    greens(m, rng, fern_spots(rng, 5, 1.7, 2.1))
    return m


def gen_rune_cairn(rng, v):
    """Stones stacked by travellers; the old sign under the top one answers."""
    m = M()
    z = 0.0
    r = (0.62, 0.5)[v]
    n = (6, 8)[v]
    for k in range(n):
        h = r * rng.uniform(0.42, 0.55)
        rock(m, rng, (r, r * 0.86, h), (rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), z + h * 0.35), 0.55 - 0.03 * k, rot(rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08)), 2, cuts=4)
        z += h * 1.02
        r *= (0.84, 0.86)[v]
    menhir(m, rng, (0.05, -0.62, 0), 0.26, 0.12, 0.62, rot(x=-0.2), 0.5, 1, 0.26)
    for a in range(7):
        rock(m, rng, (0.2, 0.16, 0.13), (math.cos(a * 0.9) * 0.8, math.sin(a * 0.9) * 0.75, 0), 0.7, subdiv=2)
    if v:  # ribbons left for luck
        stake(m, rng, (0.12, 0.2, 0.2), (0.28, 0.3, z + 0.75), 0.035, 0.1, False)
        for k in range(3):
            p = V((0.27, 0.28, z + 0.65 - k * 0.14))
            grid = [[p + V((0.05 * u + 0.42 * t, 0.03 * math.sin(t * 5 + k), -0.35 * t * t - 0.08 * u)) for u in (0, 1)] for t in (0, 0.3, 0.6, 1)]
            cloth(m, rng, grid, ("#8c4434", "#b09a5c", "#5c7078")[k], dark=0.7)
    grass_foot(m, rng, fern_spots(rng, 5, 0.6, 0.9), 10, 0.15)
    return m


def gen_rune_tree(rng, v):
    """Dead oak the old people wrote on; charms of bone hang from its last boughs."""
    m = M()
    h = 4.6
    pts = W.trunk_path(rng, h, lean=0.05, segs=9, sink=0.3)
    tube(m, pts, taper(len(pts), 0.62, 0.36), "bark_oak", sides=16, colfn=W.bark_col(rng, "#a49a8e", moss=0.65, base_dark=0.5, height=h), rfn=W.flare(6, 1.2, rng, 3), cap1="broken", rng=rng)
    W.add_roots(m, rng, V((0, 0, 0.1)), 0.66, 8, 2.2, "bark_dead")
    for k, (a, f) in enumerate(((-0.4, 0.62), (2.6, 0.7), (3.9, 0.82), (0.9, 0.86))):
        p, _ = W.point_on(pts, f)
        b = path(p, (math.cos(a), math.sin(a), 0.35), rng.uniform(1.6, 2.4), 6, rng, 0.16, up=0.2)
        tube(m, b, taper(7, 0.17, 0.05), "bark_dead", sides=8, colfn=lambda f_, th, co: C("#9a8e80"), cap1="broken", rng=rng)
        q = b[4]
        ln = rng.uniform(0.5, 0.9)
        rope(m, q, q - UP * ln, 0.009, 0)
        (beast(m, rng, q - UP * (ln + 0.1), 0.8, V((0, -1, 0)), 0.2) if k % 2 == 0 else bone_stick(m, rng, q - UP * ln + V((-0.16, 0, 0)), q - UP * ln + V((0.16, 0, 0.04)), 0.018))
    for k, z in enumerate((0.95, 1.5, 2.05, 2.6)):
        a = -math.pi / 2 + 0.16 * math.sin(k * 2)
        o = V((math.cos(a), math.sin(a), 0))
        at, n = L.hit(m, o * 3 + UP * z + V((pts[4].x * 0.5, 0, 0)), -o)
        sign(m, rng, at + o * 0.03, o, 0.42 - 0.04 * k)
    for a in (-0.9, -2.2):
        candle(m, rng, (math.cos(a) * 1.15, math.sin(a) * 1.15, 0), 0.22, 0.05)
    for k in range(3):
        a = 0.5 + k * 0.5
        shelf(m, rng, V((math.cos(a) * 0.5, math.sin(a) * 0.5, 1.2 + k * 0.35)), (math.cos(a), math.sin(a), 0), 0.24)
    greens(m, rng, fern_spots(rng, 4, 1.0, 1.5))
    return m


# ================================================================ old_*  abandoned

def rafters(m, rng, w, d, z, rh, xs, char=False):
    col = charred(rng) if char else log_col(rng, GREYWOOD, 0.3)
    for x in xs:
        for sy in (-1, 1):
            whole = rng.random() < 0.6
            a, b = V((x, sy * d / 2, z)), V((x + rng.uniform(-0.1, 0.1), 0, z + rh))
            log_between(m, rng, a, b if whole else a.lerp(b, rng.uniform(0.45, 0.8)), 0.075, "bark_dead", col, 3, 0.03, ("flat", "flat" if whole else "broken"), 7)


def hearth(m, rng, at, yaw, h, w=0.95, soot=True):
    """Fieldstone fireplace with its chimney, the opening at the front."""
    s = M()
    black = S3.soot(rng, (0, -0.35, 0.5), 1.1, "#c4c6c8", 0.3)
    hole = lambda x, z: abs(x - w) < 0.48 and z < 0.95  # noqa: E731
    for y in (-0.3, 0.1):
        fieldwall(s, rng, (-w, y, 0), (w, y, 0), lambda x: 1.35, 0.22, 0.27, hole if y < 0 else None, 0.4, black)
    S3.stone(s, rng, (0, -0.34, 1.08), (0.72, 0.26, 0.13), 0, black)
    z = 1.35
    k = 0
    while z < h:
        half = max(0.42, 0.75 - 0.12 * k)
        for sx in (-1, 1):
            for sy in (-1, 1):
                if z > h - 0.5 and rng.random() < 0.35:
                    continue
                a, b = (half / 2, 0.2) if k % 2 else (half / 2 * 1.02, 0.2)
                S3.stone(s, rng, (sx * half / 2, -0.1 + sy * 0.2, z + 0.13), (a, b, 0.135), rng.uniform(-0.05, 0.05), None, 0.4, 0.05, 0.04)
        z += 0.27
        k += 1
    disc(s, (0, -0.2, 0.02), 0.45, C("#17130f"))
    S3.char_log(s, rng, (-0.3, -0.2, 0.08), (0.25, -0.12, 0.12), 0.06)
    into(m, s, at, rot(z=yaw))


def gen_old_cottage(rng, v):
    """Ruined cottages: roofless stone house (v1), burnt-out cabin (v2), one whose thatch came down (v3)."""
    m = M()
    if v == 0:
        w, d = 5.2, 4.2
        col = None
        front = ragged(rng, 1.0, 2.3)
        fieldwall(m, rng, (-w / 2, -d / 2, 0), (w / 2, -d / 2, 0), front, 0.23, 0.31, lambda x, z: 2.1 < x < 3.15 or (3.8 < x < 4.5 and 0.9 < z < 1.7))
        fieldwall(m, rng, (w / 2, -d / 2, 0), (w / 2, d / 2, 0), ragged(rng, 0.7, 1.9), 0.23, 0.31)
        fieldwall(m, rng, (w / 2, d / 2, 0), (-w / 2, d / 2, 0), ragged(rng, 1.5, 2.6), 0.23, 0.31, lambda x, z: 1.0 < x < 1.7 and 0.95 < z < 1.75)
        fieldwall(m, rng, (-w / 2, d / 2, 0), (-w / 2, -d / 2, 0), ragged(rng, 1.2, 2.4), 0.23, 0.31)
        for x in (-0.52, 0.55):  # door posts and lintel
            beam(m, rng, (x + 0.0, -d / 2, 0), (x + 0.03, -d / 2, 2.15), 0.16, 0.3, V((0, -1, 0)), GREYWOOD)
        beam(m, rng, (-0.85, -d / 2, 2.22), (0.95, -d / 2, 2.28), 0.18, 0.34, UP, GREYWOOD)
        hearth(m, rng, (w / 2 - 0.35, 0.4, 0), -math.pi / 2, 3.5, 0.8)
        rafters(m, rng, w, d, 2.3, 1.3, (-2.2, -1.2), False)
        for a, b in (((-1.9, -1.2, 0.1), (1.0, 1.3, 1.7)), ((-0.4, 1.6, 0.1), (1.9, -1.0, 0.25)), ((0.3, -3.1, 0.08), (2.5, -2.6, 0.12))):
            log_between(m, rng, a, b, 0.09, "bark_dead", log_col(rng, GREYWOOD, 0.5), 4, 0.05, ("broken", "flat"), 7)
        for k in range(9):  # floor boards that are left
            x = -2.2 + k * 0.3
            L_ = rng.uniform(0.6, 2.6)
            beam(m, rng, (x, -1.8, 0.05), (x + rng.uniform(-0.1, 0.1), -1.8 + L_, 0.06), 0.27, 0.035, UP, "#8c8274", bevel=0.005)
        rubble(m, rng, 14, 0.6, -2.7, 2.6, 0.6)
        rubble(m, rng, 8, 3.1, 0, 0.5, 1.8)
        ivy(m, rng, (-2.4, 2.0, 2.2), 0.5, 9)
        ivy(m, rng, (-2.7, -1.0, 1.8), 0.3, 6)
        ivy(m, rng, (2.2, -2.1, 1.6), 0.5, 7)
        greens(m, rng, [(-1.3, 1.4, 0.05), (0.9, 0.6, 0.05), (-3.0, -2.3, 0), (3.0, -2.2, 0), (2.9, 2.2, 0), (-2.9, 1.6, 0)])
    elif v == 1:
        w, d = 4.8, 4.0
        disc(m, (0, 0, 0.0), 2.3, C("#1d1916"), 24, 0.1)
        r = 0.16
        tops = {(0, -1): 3, (0, 1): 7, (-1, 0): 6, (1, 0): 4}
        for (sx, sy), n in tops.items():
            for k in range(n):
                z = 0.12 + r + k * r * 1.8
                cut = rng.uniform(0.25, 1.0) if k > n - 3 else 1.0
                flip = rng.random() < 0.5
                if sy:
                    a, b = V((-w / 2 - 0.3, sy * d / 2, z)), V((w / 2 + 0.3, sy * d / 2, z))
                else:
                    a, b = V((sx * w / 2, -d / 2 - 0.3, z + r * 0.9)), V((sx * w / 2, d / 2 + 0.3, z + r * 0.9))
                if flip:
                    a, b = b, a
                if sy < 0:  # the doorway
                    log_between(m, rng, a, a.lerp(b, 0.38), r, "bark_dead", charred(rng), 3, 0.02, ("flat", "flat"), 8)
                    if k < 2:
                        log_between(m, rng, b, b.lerp(a, 0.36), r, "bark_dead", charred(rng), 3, 0.02, ("flat", "broken"), 8)
                    continue
                log_between(m, rng, a, a.lerp(b, cut), r * rng.uniform(0.85, 1), "bark_dead", charred(rng), 4, 0.02, ("flat", "flat" if cut == 1.0 else "broken"), 8)
        hearth(m, rng, (-0.6, d / 2 - 0.45, 0), 0, 3.9, 0.85)
        rafters(m, rng, w, d, 1.9, 1.5, (1.5,), True)
        for a, b in (((-1.9, -1.4, 0.1), (0.9, 0.6, 0.9)), ((0.2, -1.5, 0.1), (2.1, 1.0, 1.2)), ((1.6, -2.9, 0.1), (-0.3, -2.4, 0.12)), ((-1.8, 0.6, 0.1), (-0.2, -1.1, 0.15))):
            log_between(m, rng, a, b, 0.11, "bark_dead", charred(rng), 4, 0.04, ("broken", "broken"), 7)
        S3.coals(m, rng, (0.7, 0.1, 0.02), (1.0, 0.9, 0.1), 26, 0.1, 0.0)
        S3.pot(m, (-0.9, 0.6, 0.03), 0.2, C("#17130f"), "detail")
        greens(m, rng, [(-2.9, -1.8, 0), (2.9, 1.6, 0), (-2.8, 2.0, 0)])
    else:
        w, d = 4.4, 3.6
        r = 0.15
        for k in range(7):
            z = 0.15 + r + k * r * 1.78
            log_between(m, rng, (-w / 2 - 0.3, d / 2, z), (w / 2 + 0.3, d / 2, z), r, "bark_dead", log_col(rng, moss=0.5), 4, 0.03, sides=8)
            log_between(m, rng, (-w / 2, d / 2 + 0.3, z + r * 0.9), (-w / 2, -d / 2 - 0.3 + 0.2 * k, z + r * 0.9), r, "bark_dead", log_col(rng, moss=0.5), 4, 0.03, ("flat", "broken"), sides=8)
            if k < 3:
                log_between(m, rng, (w / 2, d / 2 + 0.3, z + r * 0.9), (w / 2, -d / 2 - 0.3 + 0.5 * k, z + r * 0.9), r, "bark_dead", log_col(rng, moss=0.6), 4, 0.05, ("flat", "broken"), sides=8)
            if k < 5:
                log_between(m, rng, (-w / 2 - 0.3, -d / 2, z), (-0.75, -d / 2, z), r, "bark_dead", log_col(rng, moss=0.5), 3, 0.03, sides=8)
        # the roof: back slope holds, the front one slid off to the right
        seed = V((rng.uniform(0, 90), 0, 0))

        def thatch(co, n):
            return mixc(mulc(C("#b4a894"), 0.8 + 0.3 * noise.noise(co * 1.2 + seed)), C("#5c6e34"), 0.85 * smooth01(noise.noise(co * 0.8 + seed) * 1.6 + 0.35))
        sl = 2.7
        for at, rx, ry, rz, half in (((-0.5, 0.95, 2.5), -0.75, 0.1, 0.0, (2.2, sl / 2, 0.17)), ((1.25, -1.25, 0.95), 0.6, 0.3, 0.2, (1.75, sl / 2, 0.22))):
            bm = _bm_box(half, 0.1, 2)
            bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > 0.8], cuts=5, use_grid_fill=True)
            for q in bm.verts:
                q.co.z += noise.noise(q.co * 1.1 + seed) * 0.16 - 0.12 * (q.co.x / half[0]) ** 2
                if abs(q.co.y) > half[1] * 0.85:
                    q.co.y += noise.noise(q.co * 3 + seed) * 0.35
            place(m, bm, "thatch", at, (rx if rx > 0 else -rx * -1, ry, rz), thatch, 1.3, None)
        for _ in range(60):
            e = rng.choice((0, 1, 2))
            x, y = ((rng.uniform(-1.7, 1.7), -1.3), (1.7, rng.uniform(-1.3, 1.3)), (-1.7, rng.uniform(-1.3, 1.3)))[e]
            q = rot(0.6, 0.3, 0.2)
            o = q @ V(((0, -1, -0.1), (1, -0.3, -0.1), (-1, -0.3, -0.1))[e])
            p = V((1.25, -1.25, 0.97)) + q @ V((x, y, rng.uniform(-0.1, 0.06)))
            card(m, p - o * 0.2, (o + rand_unit(rng) * 0.25).normalized(), rand_unit(rng), rng.uniform(0.4, 0.65), 0.4, "grass_tall", mulc(C("#8c7a50"), rng.uniform(0.6, 1)), normal=UP, segs=1, face=facing(UP, rng))
        for a, b in (((-2.2, -1.7, 1.75), (-2.1, 0.1, 3.3)), ((-1.1, -1.9, 1.7), (-1.0, 0.1, 3.3)), ((-2.4, 0.1, 3.35), (1.2, 0.2, 2.75)), ((2.1, -1.8, 0.0), (2.0, -1.5, 1.9)), ((0.4, -2.9, 0.1), (2.9, -2.5, 0.6))):
            log_between(m, rng, a, b, 0.07, "bark_dead", log_col(rng, GREYWOOD, 0.4), 3, 0.04, ("flat", "broken"), 7)
        beam(m, rng, (-0.65, -2.15, 0.06), (0.35, -3.6, 0.1), 0.8, 0.05, UP, "#93877a")  # the door lies in the yard
        for t in (0.25, 0.75):
            p = V((-0.65, -2.15, 0.1)).lerp(V((0.35, -3.6, 0.14)), t)
            beam(m, rng, p + V((-0.32, -0.22, 0)), p + V((0.32, 0.22, 0)), 0.1, 0.04, UP, "#7c7064")
        rubble(m, rng, 7, 0.4, -2.1, 1.8, 0.5)
        greens(m, rng, [(-2.8, -1.9, 0), (2.8, 0.6, 0), (-2.7, 1.4, 0), (1.4, 2.2, 0), (0.2, -0.3, 0.05)])
        ivy(m, rng, (-2.4, 1.9, 1.9), 0.4, 8)
    grass_foot(m, rng, [(x, y, 0) for x in (-2.9, 2.9) for y in (-2, -0.7, 0.8, 2)] + [(-1.5, -2.6, 0), (1.9, -2.7, 0), (0, 2.6, 0)], 30, 0.4)
    return m


def gen_old_chimney(rng, v):
    """Only the fireplace is left of the house."""
    m = M()
    hearth(m, rng, (0, 0.2, 0), 0, 4.1, 1.0)
    fieldwall(m, rng, (-2.9, 0.4, 0), (-0.95, 0.4, 0), ragged(rng, 0.3, 1.2), 0.22)
    fieldwall(m, rng, (0.95, 0.4, 0), (2.6, 0.4, 0), ragged(rng, 0.2, 0.8), 0.22)
    rubble(m, rng, 12, 0.4, -1.1, 2.2, 0.7)
    for a, b in (((-2.2, -1.3, 0.1), (-0.2, 0.0, 0.9)), ((0.6, -1.9, 0.09), (2.4, -0.8, 0.12))):
        log_between(m, rng, a, b, 0.09, "bark_dead", charred(rng), 4, 0.04, ("broken", "broken"), 7)
    S3.pot(m, (0.75, -0.75, 0.03), 0.17, C("#2c3a38"))
    ivy(m, rng, (0.2, 0.0, 3.6), 0.3, 9)
    greens(m, rng, [(-2.2, -0.4, 0), (1.9, 0.0, 0), (-0.9, 1.0, 0), (1.2, 1.0, 0)])
    grass_foot(m, rng, fern_spots(rng, 9, 1.0, 2.4), 20, 0.3)
    return m


def gen_old_shed(rng, v):
    """Crooked lean-to of planks, open at the front, with somebody's forgotten things."""
    m = M()
    w, d, hf, hb = 3.2, 2.0, 2.25, 1.6
    k = 0.12  # it leans
    for x in (-w / 2, w / 2):
        stake(m, rng, (x, -d / 2, -0.25), (x + k, -d / 2, hf), 0.09, 0.4, False)
        stake(m, rng, (x, d / 2, -0.25), (x + k * 0.7, d / 2, hb), 0.085, 0.4, False)
    log_between(m, rng, (-w / 2 - 0.2 + k, -d / 2, hf), (w / 2 + 0.25 + k, -d / 2, hf - 0.05), 0.075, sides=7)
    log_between(m, rng, (-w / 2 - 0.2 + k, d / 2, hb), (w / 2 + 0.25 + k, d / 2, hb), 0.07, sides=7)
    n = 11
    for i in range(n):  # back wall
        x = -w / 2 + (i + 0.5) * w / n
        if i == 7:
            continue
        beam(m, rng, (x, d / 2, 0.02), (x + k * 0.7, d / 2 + 0.02, hb * rng.uniform(0.86, 1.0)), w / n * 0.96, 0.03, V((0, 1, 0)), GREYWOOD, bevel=0.005)
    for sx in (-1, 1):  # side walls, one with gaps
        for i in range(6):
            if sx > 0 and i in (1, 4):
                continue
            z = 0.16 + i * 0.27
            beam(m, rng, (sx * w / 2 + k * z / 2, -d / 2, z), (sx * w / 2 + k * z / 2, d / 2 - 0.05 * i, z), 0.25, 0.03, V((sx, 0, 0)), GREYWOOD, bevel=0.005)
    for i in range(12):  # roof boards with moss, a few gone
        if i in (3, 8):
            continue
        x = -w / 2 - 0.1 + (i + 0.5) * (w + 0.3) / 12
        s0 = rng.uniform(0, 0.15)
        a, b = V((x + k, -d / 2 - 0.42 + s0, hf + 0.14)), V((x + k, d / 2 + 0.3, hb + 0.02))
        place(m, _bm_box((0.14, (b - a).length / 2, 0.022), 0.005, 1, 0.006, rng), "planks", (a + b) / 2, (math.atan2(b.z - a.z, (b - a).y), 0, rng.uniform(-0.03, 0.03)), weathered(rng, "#8e8476", 0.75), 0.9)
    beam(m, rng, (-1.35, 0.72, 0.95), (1.2, 0.72, 0.9), 0.34, 0.04, UP, "#988a78")  # shelf
    for x in (-1.0, -0.65):
        lathe(m, (x, 0.72, 0.97), [(0, 0), (0.08, 0), (0.11, 0.08), (0.09, 0.17), (0.06, 0.2), (0.08, 0.23), (0, 0.2)], weathered(rng, "#8a5c40", 0), "detail", n=10)
    sack(m, rng, (-1.05, 0.35, 0), 1.1)
    sack(m, rng, (-0.55, 0.45, 0), 0.9, True)
    barrel(m, rng, (1.1, 0.45, 0))
    tube(m, [V((0.25, 0.9, 0.0)), V((0.35, 0.95, 1.35))], [0.02, 0.018], "bark_dead", sides=6, colfn=lambda f, th, co: C("#b09c80"), cap1="flat")  # hay fork
    for x in (-0.09, 0, 0.09):
        tube(m, [V((0.35, 0.95, 1.33)), V((0.35 + x, 0.94, 1.45)), V((0.36 + x, 0.9, 1.72))], [0.011, 0.01, 0.003], "metal_rust", sides=5, colfn=lambda f, th, co: C("#54443a"))
    wheel(m, rng, (w / 2 + 0.3, -0.35, 0.52), rot(z=math.pi / 2, y=0.0) @ rot(x=0.22), 0.5)
    greens(m, rng, [(-1.9, 0.6, 0), (1.9, 0.9, 0)])
    grass_foot(m, rng, [(-1.7, -0.7, 0), (1.7, -1, 0), (-1.2, 1.2, 0), (0.6, 1.2, 0), (-1.5, 0, 0)], 18, 0.3)
    return m


def cart_body(rng):
    """Two-wheeled cart standing level, origin under the axle."""
    s = M()
    for i in range(6):
        y = -0.6 + i * 0.24
        beam(s, rng, (-1.05, y, 0.6), (1.05, y, 0.6), 0.225, 0.04, UP, GREYWOOD, bevel=0.006)
    for y in (-0.5, 0.5):
        beam(s, rng, (-1.1, y, 0.53), (2.45, y * 0.75, 0.62), 0.09, 0.1, UP, "#8c8070")
    for sy in (-1, 1):
        for z in (0.74, 0.97):
            beam(s, rng, (-1.05, sy * 0.75, z), (1.05, sy * 0.77, z), 0.19, 0.03, V((0, sy, 0)), GREYWOOD, bevel=0.005)
        for x in (-0.95, 0, 0.95):
            beam(s, rng, (x, sy * 0.72, 0.55), (x, sy * 0.78, 1.12), 0.06, 0.05, V((0, sy, 0)), "#857866")
    for z in (0.74, 0.97):
        beam(s, rng, (-1.06, -0.74, z), (-1.06, 0.74, z), 0.19, 0.03, V((-1, 0, 0)), GREYWOOD, bevel=0.005)
    log_between(s, rng, (0, -0.98, 0.5), (0, 0.98, 0.5), 0.05, sides=7)
    return s


def gen_old_cart(rng, v):
    """Broken down on the way (v1), overturned with its load spilled (v2)."""
    m = M()
    s = cart_body(rng)
    if v == 0:
        wheel(s, rng, (0, 0.92, 0.5), ID, 0.5)
        into(m, s, (0, 0, -0.06), rot(x=0.24, y=0.1))
        wheel(m, rng, (0.3, -1.45, 0.06), rot(x=math.pi / 2 - 0.08), 0.5, True)
        sack(m, rng, (-0.4, 0.1, 0.62), 1.0)
        crate(m, rng, (0.4, 0.15, 0.58), 0.27, 0.3)
        sack(m, rng, (1.1, -1.2, 0), 1.0, True)
        barrel(m, rng, (-1.6, -1.0, 0.28), 0.27, 0.72, V((0.6, 1, 0)))
    else:
        wheel(s, rng, (0, 0.92, 0.5), ID, 0.5)
        wheel(s, rng, (0, -0.92, 0.5), ID, 0.5, True)
        into(m, s, (0, 0.55, 1.05), rot(x=1.95, z=0.12))
        for p in ((0.2, -0.95), (-0.65, -1.2), (1.1, -1.35)):
            sack(m, rng, (*p, 0), rng.uniform(0.85, 1.15), rng.random() < 0.7)
        crate(m, rng, (-1.25, -0.6, 0), 0.28, 0.6, False)
        barrel(m, rng, (1.5, -0.6, 0.27), 0.27, 0.72, V((1, 0.35, 0)))
        for k in range(16):
            R.ball(m, V((rng.gauss(0.5, 0.5), rng.gauss(-1.7, 0.25), 0.045)), 0.05, C(rng.choice(["#8c3424", "#a07c34", "#7c8434"])), "detail", 0.9, 1)
    rubble(m, rng, 3, 0, 0.9, 1.2, 0.4, 0.14)
    greens(m, rng, [(1.5, 0.9, 0), (-1.5, 0.8, 0)])
    grass_foot(m, rng, fern_spots(rng, 8, 0.7, 1.8), 18, 0.25)
    return m


def gen_old_boat(rng, v):
    """Rowing boat dragged ashore (v1), a rotten one with ribs showing (v2)."""
    s = M()
    n, k = 12, 7
    L_, w, h = 3.4, 0.68, 0.55
    grid = []
    for i in range(n + 1):
        t = i / n * 2 - 1
        ww = w * (1 - abs(t) ** 2.6) ** 0.8 + 0.02
        z0 = 0.16 * abs(t) ** 3
        top = h + 0.2 * t ** 4
        row = []
        for j in range(2 * k + 1):
            a = (j / (2 * k) * 2 - 1) * math.pi / 2
            row.append(V((t * L_ / 2, math.sin(a) * ww, z0 + (top - z0) * (1 - math.cos(a) ** 0.8 if abs(a) < 1.57 else 1))))
        grid.append(row)
    wood = weathered(rng, "#8e8272", 0.35)
    holes = {(8, 9), (8, 10), (9, 9), (9, 10), (9, 8), (4, 3), (10, 8), (10, 9), (8, 11), (9, 11), (3, 3)}
    sheet(s, grid, "planks", lambda co, t: mulc(wood(co, V((0, 0, 0))), 0.8 + 0.35 * (abs((co.z * 8) % 1 - 0.5) < 0.4)), 0.9, outward=lambda c: V((0, c.y, c.z - 0.5)), back=C("#54493c"), skip=(lambda j, i: (i, j) in holes) if v else None)
    for sy in (-1, 1):
        rail = [grid[i][0 if sy < 0 else -1] + UP * 0.01 for i in range(n + 1)]
        if v and sy > 0:
            rail = rail[:8]
        tube(s, rail, [0.035] * len(rail), "planks", sides=6, colfn=lambda f, th, co: C("#7c7062"), cap1="broken", rng=rng)
    for i in range(2, n - 1, 2):
        tube(s, [p * 0.97 + UP * 0.02 for p in grid[i]], [0.025] * (2 * k + 1), "planks", sides=5, colfn=lambda f, th, co: C("#7c6e5e"))
    for x in ((-0.75, 0.35) if not v else (-0.75,)):
        beam(s, rng, (x, -w * 0.92, 0.38), (x, w * 0.92, 0.38), 0.22, 0.04, UP, "#988a78")
    m = M()
    if v == 0:
        into(m, s, (0, 0, -0.02), rot(x=0.2, y=-0.06))
        for q in (((-1.3, -0.95, 0.03), (0.9, -0.75, 0.08)),):
            a, b = V(q[0]), V(q[1])
            tube(m, [a, b], [0.024, 0.026], "bark_dead", sides=7, colfn=lambda f, th, co: C("#b8a488"), cap1="flat")
            d = (a - b).normalized()
            beam(m, rng, a, a + d * 0.6, 0.15, 0.022, UP, "#b0a08a")
        rope(m, (1.65, 0.0, 0.6), (2.4, -0.4, 0.2), 0.016, 0.15)
        stake(m, rng, (2.4, -0.4, -0.2), (2.45, -0.42, 0.45), 0.05, 0.4, False)
        s2 = M()
        lathe(s2, (0, 0, 0), [(0, 0), (0.14, 0), (0.16, 0.1), (0.14, 0.2), (0, 0.18)], weathered(rng, "#7c6c58", 0), "thatch", n=10)  # fish basket
        into(m, s2, (0.35, 0.05, 0.42), rot(y=0.1))
    else:
        into(m, s, (0, 0, -0.14), rot(x=-0.42, y=0.05))
        rubble(m, rng, 3, 0, 1.0, 1.3, 0.3, 0.16)
        greens(m, rng, [(0.6, 0.1, 0.1), (-1.2, 0.7, 0)])
    for k_ in range(14):
        a = rng.uniform(0, math.tau)
        p = V((math.cos(a) * 1.7, math.sin(a) * 0.85, 0))
        card(m, p, (UP + rand_unit(rng) * 0.3).normalized(), rand_unit(rng), rng.uniform(0.5, 0.9), 0.45, "grass_tall", leafc("grass", rng, 0.15), normal=UP, segs=2, face=facing(UP, rng))
    return m


def gen_old_tower(rng, v):
    """Round watchtower broken to the first floor, with a doorway and the stones that fell."""
    m = M()
    r, course = 2.5, 0.36
    seed = rng.uniform(0, 50)
    top = lambda a: 1.5 + 3.4 * smooth01(0.5 + 0.55 * math.cos(a - 1.9) + 0.5 * noise.noise(V((math.cos(a) * 1.4, math.sin(a) * 1.4, seed))))  # noqa: E731
    j = 0
    while j * course < 5.2:
        z = (j + 0.5) * course
        n = 20
        for k in range(n):
            a = (k + 0.5 * (j % 2)) * math.tau / n
            d = math.remainder(a + math.pi / 2, math.tau)
            if z > top(a) or (abs(d) < 0.24 and z < 2.1) or (abs(math.remainder(a - 2.3, math.tau)) < 0.12 and 2.4 < z < 3.3):
                continue
            rr = r - 0.03 * j
            S3.stone(m, rng, (math.cos(a) * rr, math.sin(a) * rr, z - 0.08), (math.pi * rr / n * 1.02, 0.3, course / 2 - 0.004), a + math.pi / 2, None, 0.35 + 0.35 * (z > top(a) - course), 0.05, 0.03)
        j += 1
    block(m, rng, (0, -r - 0.02, 2.2), (0.95, 0.36, 0.17), 0.5)
    block(m, rng, (0, -r - 0.45, 0.03), (0.75, 0.4, 0.12), 0.5)
    for k in range(7):  # steps up along the inside
        a = 0.25 + k * 0.28
        block(m, rng, (math.cos(a) * (r - 0.6), math.sin(a) * (r - 0.6), 0.1 + k * 0.27), (0.42, 0.24, 0.14), 0.5, a)
    for k in range(4):  # joists of the floor that was
        y = 0.2 + k * 0.5
        x = math.sqrt(max(0.2, (r - 0.2) ** 2 - y * y))
        log_between(m, rng, (-x, y, 2.55), (-x + (2 * x if k == 2 else rng.uniform(0.8, 2.0)), y, 2.5), 0.09, "bark_dead", log_col(rng, GREYWOOD, 0.3), 4, 0.04, ("flat", "flat" if k == 2 else "broken"), 7)
    rubble(m, rng, 10, 2.9, -1.6, 0.9, 1.1, 0.27)
    rubble(m, rng, 7, 0.3, -0.4, 1.3, 1.0, 0.2)
    rubble(m, rng, 5, -2.9, -1.2, 0.6, 1.0, 0.25)
    for a in (1.9, 2.8, 0.9):
        ivy(m, rng, (math.cos(a) * r * 1.12, math.sin(a) * r * 1.12, top(a) * 0.95), 0.5, 8)
    ivy(m, rng, (-1.6, -2.3, 2.0), 0.5, 8)
    greens(m, rng, [(-2.2, -2.5, 0), (2.3, -2.4, 0), (-3.1, 0.8, 0), (3.1, 0.8, 0), (-0.8, 0.7, 0), (1.4, 2.9, 0)])
    grass_foot(m, rng, fern_spots(rng, 16, 2.7, 3.2), 30, 0.3)
    return m


def gen_old_grave(rng, v):
    """Wooden crosses (v1), leaning headstones (v2), a dug-open grave with its spade (v3)."""
    m = M()

    def heap(x, y, s=1.0):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
        sd = V((rng.uniform(0, 50), 0, 0))
        for q in bm.verts:
            q.co = V((q.co.x * 0.46, q.co.y * 0.95, max(q.co.z, -0.2) * 0.26)) * s * (1 + 0.15 * noise.noise(q.co * 2.5 + sd))
        place(m, bm, "detail", (x, y, 0), (0, 0, rng.uniform(-0.1, 0.1)), lambda co, n: mixc(mulc(C("#4c3c2c"), 0.8 + 0.4 * noise.noise(co * 9)), MOSS, 0.75 * smooth01(noise.noise(co * 2 + sd) * 2 + 0.5)), sharp=None)

    def cross(x, y, h, a, b):
        s = M()
        beam(s, rng, (0, 0, -0.2), (0, 0, h), 0.11, 0.06, V((0, -1, 0)), GREYWOOD)
        beam(s, rng, (-0.34, -0.045, h * 0.72), (0.34, -0.045, h * 0.72), 0.1, 0.045, V((0, -1, 0)), GREYWOOD)
        for k in range(3):
            rope(s, (-0.07, -0.075, h * 0.72 - 0.06 + k * 0.03), (0.07, -0.075, h * 0.72 + k * 0.03), 0.011, 0)
        into(m, s, (x, y, 0), rot(x=a, y=b))
    if v == 0:
        for x, y, h, a, b in ((-1.0, 0.8, 1.05, -0.05, 0.1), (0.3, 0.95, 1.2, 0.1, -0.06), (1.45, 0.7, 0.85, -0.1, 0.24)):
            heap(x, y - 1.05)
            cross(x, y, h, a, b)
        candle(m, rng, (0.1, 0.65, 0), 0.14)
        lathe(m, (0.45, 0.7, 0), [(0, 0), (0.07, 0), (0.09, 0.1), (0.05, 0.16), (0.07, 0.2), (0, 0.17)], weathered(rng, "#7c5a44", 0), "detail", n=9)
    elif v == 1:
        for x, y, a, b, w, h in ((-1.15, 0.8, -0.12, 0.1, 0.34, 0.85), (0.15, 0.95, 0.05, -0.05, 0.4, 1.1), (1.4, 0.75, 0.22, -0.16, 0.32, 0.75)):
            heap(x, y - 1.05, 0.9)
            menhir(m, rng, (x, y, 0), w, 0.1, h, rot(x=a, y=b), 0.65, 1, 0.26, 0.45, dim=x > 0.5 or x < -1)
        fieldwall(m, rng, (-2.1, 1.35, 0), (2.2, 1.35, 0), ragged(rng, 0.15, 0.75), 0.17, 0.22)
    else:
        disc(m, (0, -0.1, 0.005), 0.75, C("#0e0a08"), 14, 0.1)
        for k in range(12):  # thrown-up earth round the hole
            a = k * math.tau / 12
            s = rng.uniform(0.2, 0.34)
            R.lump(m, rng, V((math.cos(a) * 0.78, math.sin(a) * 1.0 - 0.1, 0.0)), UP, s, "detail", lambda co, n: mulc(C("#4a3828"), 0.7 + 0.5 * noise.noise(co * 7)), cuts=5, sink=0.3)
        menhir(m, rng, (0, 1.25, 0), 0.4, 0.11, 1.05, rot(x=0.16, y=0.08), 0.6, 1, 0.28, 0.45)
        heap(1.3, 0.1, 0.9)
        stake(m, rng, (1.25, 0.2, 0.1), (1.42, 0.35, 1.15), 0.02, 0, False)
        place(m, _bm_box((0.1, 0.012, 0.15), 0.006), "metal_rust", (1.23, 0.18, 0.16), (-0.12, 0.14, 0.1), C("#54463c"))
        for a, b in (((-1.5, -0.5, 0.05), (-0.8, 0.9, 0.12)), ((-1.2, -0.65, 0.05), (-0.5, -1.25, 0.1))):
            beam(m, rng, a, b, 0.2, 0.03, UP, "#7c7062")
        skull(m, rng, (0.75, -1.0, 0.08), 0.9, V((0.2, -1, 0)).normalized())
        bone_stick(m, rng, (0.3, -1.25, 0.03), (0.65, -1.4, 0.03), 0.018)
    greens(m, rng, fern_spots(rng, 4, 1.7, 2.0))
    grass_foot(m, rng, fern_spots(rng, 10, 0.9, 1.9), 22, 0.2)
    return m


def gen_old_shrine(rng, v):
    """Wayside shrines: a roofed post with a lamp (v1), a stone niche with candles (v2)."""
    m = M()
    if v == 0:
        stake(m, rng, (0, 0, -0.3), (0, 0, 1.5), 0.1, 0.4, False)
        s = M()
        beam(s, rng, (-0.32, 0, 1.5), (0.32, 0, 1.5), 0.36, 0.05, UP, GREYWOOD)
        beam(s, rng, (0, 0.17, 1.5), (0, 0.17, 2.15), 0.6, 0.03, V((0, 1, 0)), GREYWOOD)
        for sx in (-1, 1):
            beam(s, rng, (sx * 0.3, 0, 1.5), (sx * 0.3, 0, 2.02), 0.34, 0.03, V((sx, 0, 0)), GREYWOOD)
            a, b = V((0, 0, 2.36)), V((sx * 0.56, 0, 1.96))
            for y in (-0.2, 0.0, 0.2):
                beam(s, rng, a + V((0, y, 0)), b + V((0, y, 0)), 0.195, 0.03, V((sx * 0.4, 0, 0.56)), "#7f7666", bevel=0.005)
        R.ball(s, V((0, 0.02, 1.68)), 0.1, C("#8c9088"), "granite", 1.4, 2)
        R.ball(s, V((0, -0.01, 1.87)), 0.065, C("#9ca098"), "granite", 1.1, 2)
        into(m, s, (0, 0, 0), rot(y=0.04))
        for x in (-0.2, 0.2):
            candle(m, rng, (x, -0.1, 1.53), 0.1, 0.022)
        lantern(m, rng, (0.0, -0.3, 1.2), 0.8)
        rope(m, (0, -0.17, 1.5), (0, -0.3, 1.36), 0.008, 0)
        S3.herb_bundle(m, rng, (-0.28, -0.2, 1.46), 0.26)
        for k in range(6):
            a = k * math.tau / 6
            rock(m, rng, (0.2, 0.17, 0.15), (math.cos(a) * 0.28, math.sin(a) * 0.28, 0), 0.6, subdiv=2)
    else:
        for sx in (-1, 1):
            block(m, rng, (sx * 0.52, 0, 0.75), (0.22, 0.4, 0.8), 0.5)
        block(m, rng, (0, 0.28, 0.8), (0.4, 0.14, 0.8), 0.4)
        block(m, rng, (0, -0.05, 0.4), (0.36, 0.4, 0.14), 0.3)
        block(m, rng, (0, -0.04, 1.7), (0.92, 0.5, 0.15), 0.8)
        for sx in (-1, 1):
            place(m, _bm_box((0.56, 0.48, 0.07), 0.03, jitter=0.01, rng=rng), "stone_block", (sx * 0.4, 0, 2.02), (0, sx * 0.5, 0), W.rock_colour(rng, 0.9, OLD), 1.1)
        menhir(m, rng, (0, 0.02, 0.52), 0.17, 0.1, 0.62, ID, 0.2, 1, 0.26)
        for x, y, h in ((-0.24, -0.25, 0.16), (-0.1, -0.32, 0.09), (0.22, -0.28, 0.13)):
            candle(m, rng, (x, y, 0.54), h, 0.026)
        for x in (-0.8, 0.85):
            candle(m, rng, (x, -0.55, 0), 0.2, 0.045)
        block(m, rng, (0, -0.6, 0.02), (0.7, 0.32, 0.1), 0.6)
        ivy(m, rng, (0.5, 0.1, 1.95), 0.4, 8)
        rubble(m, rng, 4, 0.9, 0.3, 0.3, 0.4, 0.16)
    greens(m, rng, fern_spots(rng, 3, 0.8, 1.1))
    grass_foot(m, rng, fern_spots(rng, 5, 0.5, 0.9), 10, 0.2)
    return m


def gen_old_idol(rng, v):
    """Wooden idol hewn from a trunk: a long face with deep eyes; v2 older, half rotten, horned."""
    m = M()
    h, r = (2.9, 0.34) if v == 0 else (2.2, 0.38)
    n = 46
    lean = V((0.05, 0.03 if v == 0 else -0.1, 1))
    pts = [lean * (h * i / n) - UP * 0.2 for i in range(n + 1)]
    seed = V((rng.uniform(0, 50), 0, 0))
    face0, face1 = 0.5, 0.95
    g = lambda a, b, s, t: math.exp(-(a / s) ** 2 - (b / t) ** 2)  # noqa: E731

    def shape(f, th):
        d = math.remainder(th - 1.5 * math.pi, math.tau)
        y = (f - face0) / (face1 - face0)
        a = abs(d)
        k = 0.0
        if -0.1 < y < 1.15:
            k += 0.26 * g(a - 0.35, y - 0.8, 0.5, 0.05)  # brow
            k -= 0.42 * g(a - 0.45, y - 0.66, 0.25, 0.075)  # eyes
            k += 0.42 * g(d, y - 0.52, 0.15, 0.17)  # nose
            k -= 0.42 * g(d, y - 0.2, 0.45, 0.055)  # mouth
            k += 0.1 * g(d, y - 0.1, 0.4, 0.05)
        for q in (0.12, 0.3, 0.46):  # rings cut round the post
            k -= 0.12 * math.exp(-((f - q) / 0.012) ** 2)
        return 1 + k + 0.06 * noise.noise(V((math.cos(th), math.sin(th), f * 4)) + seed)

    def col(f, th, co):
        k = shape(f, th) - 1
        base = mulc(C("#b0a08c" if v == 0 else "#8c8272"), 0.8 + 0.25 * noise.noise(V((co.x * 6, co.y * 6, co.z)) + seed))
        base = mixc(base, C("#15100c"), smooth01(-k * 5 - 0.25))
        mm = smooth01((0.5 - co.z) * 1.6 + noise.noise(co * 2 + seed)) * 0.7
        return mixc(base, MOSS, max(mm, 0.6 * v * smooth01(noise.noise(co * 1.6 + seed) * 2)))
    tube(m, pts, [r * (1 - 0.08 * i / n) for i in range(n + 1)], "timber", sides=30, colfn=col, rfn=lambda i, th: shape(i / n, th), cap1="flat" if v == 0 else "broken", rng=rng, tex_w=1.2)
    top = pts[-1]
    if v == 0:
        lathe(m, top - UP * 0.04, [(0, 0), (r * 1.2, 0), (r * 1.25, 0.05), (r * 0.6, 0.26), (0, 0.34)], weathered(rng, "#8a7e70", 0.8), "bark_dead", n=14, bump=0.08)
    for sx in (-1, 1):
        at, nn = L.hit(m, V((sx * 0.13, -2, 0)) + lean * h * 0.785 - UP * 0.2, (0, 1, 0))
        R.ball(m, at, 0.028, C("#ffcf80") if v == 0 else C("#9cf0e0"), "glow_flame" if v == 0 else "glow_cap", 0.8, 1)
        if v:
            p = top + V((sx * 0.22, 0, -0.35))
            tube(m, [p, p + V((sx * 0.34, 0, 0.1)), p + V((sx * 0.55, -0.05, 0.4)), p + V((sx * 0.48, -0.12, 0.72))], [0.07, 0.06, 0.042, 0.008], "bone", sides=7, colfn=lambda f, th, co: mixc(C("#8c7c64"), C("#4a3c2e"), f))
    for k in range(3):
        rope(m, V((-r * 1.02, -0.12, h * 0.4 + k * 0.04)), V((r * 1.02, -0.12, h * 0.42 + k * 0.03)), 0.014, 0.12)
    for x, z in ((-0.15, 0.95), (0.12, 0.88)):
        bone_stick(m, rng, (x, -r - 0.08, z + 0.1), (x + 0.02, -r - 0.08, z - 0.14), 0.013)
    disc(m, (0, 0, 0.01), 0.9, C("#2e261e"), 16)
    for k in range(8):
        a = k * math.tau / 8
        rock(m, rng, (0.2, 0.16, 0.14), (math.cos(a) * 0.95, math.sin(a) * 0.95, 0), 0.6, subdiv=2)
    candle(m, rng, (-0.4, -0.65, 0), 0.16, 0.04)
    candle(m, rng, (0.45, -0.6, 0), 0.1, 0.04)
    skull(m, rng, (0.05, -0.72, 0.08), 0.9, V((0, -1, 0)), horns=0.5 * v)
    grass_foot(m, rng, fern_spots(rng, 8, 0.95, 1.2), 14, 0.2)
    return m


def gen_old_scarecrow(rng, v):
    """Scarecrow of a field that is forest again."""
    m = M()
    s = M()
    stake(s, rng, (0, 0.04, -0.3), (0, 0.04, 2.0), 0.05, 0.3, False)
    log_between(s, rng, (-0.78, 0.0, 1.45), (0.78, 0.0, 1.5), 0.04, sides=6)
    n = 14
    grid = []
    for j, (z, rx, ry) in enumerate(((1.62, 0.1, 0.09), (1.5, 0.27, 0.15), (1.2, 0.25, 0.17), (0.95, 0.22, 0.16), (0.65, 0.3, 0.2), (0.4, 0.34, 0.22))):
        grid.append([V((math.cos(a) * rx * (1 + 0.1 * math.sin(a * 5 + j)), math.sin(a) * ry * (1 + 0.1 * math.sin(a * 4)), z - 0.08 * math.sin(a * 3 + 1) * (j > 3))) for a in [k * math.tau / n for k in range(n + 1)]])
    cloth(s, rng, grid, "#6c6050", skip=lambda i, j: j == 4 and i in (2, 3, 7, 11), out=lambda c: V((c.x, c.y, 0)))
    for sx in (-1, 1):
        g2 = [[V((sx * (0.2 + 0.5 * t), math.cos(a) * (0.1 + 0.02 * t), 1.46 + math.sin(a) * (0.1 + 0.02 * t) - 0.05 * t)) for a in [k * math.tau / 8 for k in range(9)]] for t in (0, 0.35, 0.7, 1)]
        cloth(s, rng, g2, "#6c6050", out=lambda c: V((0, c.y, c.z - 1.44)))
        for k in range(9):  # straw hands
            d = (V((sx, 0, -0.5)) + rand_unit(rng) * 0.5).normalized()
            card(s, V((sx * 0.68, 0, 1.42)), d, rand_unit(rng), 0.32, 0.16, "grass_tall", C("#b09a5c"), normal=UP, segs=1)
    lathe(s, (0, 0, 1.58), [(0, 0), (0.1, 0.02), (0.16, 0.13), (0.155, 0.26), (0.1, 0.35), (0, 0.38)], lambda co, n: mixc(mulc(C("#a8946c"), 0.8 + 0.3 * noise.noise(co * 12)), C("#17110c"), max(math.exp(-((abs(co.x) - 0.06) / 0.024) ** 2 - ((co.z - 1.78) / 0.026) ** 2) * (co.y < 0), math.exp(-((co.x) / 0.075) ** 2 - ((co.z - 1.675 - co.x ** 2 * 6) / 0.013) ** 2) * (co.y < 0))), "canvas", n=20, bump=0.05)
    lathe(s, (0.01, 0.01, 1.86), [(0.14, -0.03), (0.36, -0.06), (0.34, -0.02), (0.15, 0.04), (0.12, 0.1), (0.06, 0.28), (0, 0.3)], weathered(rng, "#64584a", 0.1), "canvas", n=14, bump=0.12)
    into(m, s, (0, 0, 0), rot(x=0.07, y=0.09))
    for k in range(3):  # what is left of the crop
        for _ in range(6):
            p = V((rng.uniform(-1.4, 1.4), -0.5 + k * 0.7 + rng.uniform(-0.1, 0.1), 0))
            card(m, p, (UP + rand_unit(rng) * 0.25).normalized(), rand_unit(rng), rng.uniform(0.6, 0.95), 0.4, "grass_tall", C("#a8925c"), normal=UP, segs=2, face=facing(UP, rng))
    lathe(m, (0.75, -0.65, 0.0), [(0, 0), (0.12, 0.01), (0.17, 0.09), (0.12, 0.19), (0, 0.17)], lambda co, n: mulc(C("#a8602c"), 0.75 + 0.25 * math.sin(math.atan2(co.y + 0.65, co.x - 0.75) * 9)), "detail", n=20)
    return m


def gen_old_gibbet(rng, v):
    """Iron cage on a leaning post; whoever was in it is still there."""
    m = M()
    stake(m, rng, (0, 0, -0.4), (0.1, 0, 3.5), 0.13, 0.35, False)
    log_between(m, rng, (-0.15, 0, 3.3), (1.45, 0, 3.4), 0.085, sides=8)
    log_between(m, rng, (0.08, 0, 2.5), (0.8, 0, 3.33), 0.06, sides=6)
    c = V((1.25, 0, 0))
    iron = lambda f, th, co: mixc(C("#3c3430"), C("#6c4430"), 0.5 + 0.5 * noise.noise(co * 9))  # noqa: E731
    tube(m, [c + UP * 3.3, c + UP * 2.95], [0.016] * 2, "metal_rust", sides=5, colfn=iron)
    for k in range(9):
        a = k * math.tau / 9
        o = V((math.cos(a), math.sin(a), 0))
        tube(m, [c + UP * 2.95, c + o * 0.24 + UP * 2.78, c + o * 0.3 + UP * 2.3, c + o * 0.3 + UP * 1.7, c + o * 0.2 + UP * 1.4, c + UP * 1.36], [0.013] * 6, "metal_rust", sides=5, colfn=iron)
    for z, r in ((2.6, 0.275), (2.05, 0.31), (1.6, 0.285)):
        S3.hoop(m, c + UP * z, r, 0.04, 18, C("#50382c"), UP, 0.01, "metal_rust")
    skull(m, rng, c + V((0.02, -0.1, 2.32)), 1.0, V((0.1, -1, 0)).normalized(), tilt=0.35)
    s = M()
    L.ribs(s, rng, (0, 0, 0), 0, 0.42, 6, 0.0)
    into(m, s, c + V((0, 0.12, 1.95)), rot(x=-math.pi / 2 + 0.1))
    bone_stick(m, rng, c + V((-0.1, 0.0, 1.75)), c + V((-0.14, -0.2, 1.43)), 0.024)
    bone_stick(m, rng, c + V((0.1, 0.0, 1.75)), c + V((0.12, -0.22, 1.45)), 0.024)
    bone_stick(m, rng, c + V((0.22, -0.16, 2.1)), c + V((0.3, -0.42, 1.8)), 0.018)
    beam(m, rng, (-0.28, -0.14, 1.75), (0.42, -0.14, 1.8), 0.32, 0.035, V((0, -1, 0)), "#93877a")  # the board: what it was for
    for k in range(3):
        tube(m, [V((-0.18 + k * 0.02, -0.165, 1.87 - k * 0.09)), V((0.3 - 0.07 * k, -0.165, 1.9 - k * 0.09))], [0.009] * 2, "detail", sides=3, colfn=lambda f, th, co: C("#2a1a14"))
    for a in range(6):
        rock(m, rng, (0.26, 0.2, 0.2), (math.cos(a) * 0.32, math.sin(a) * 0.32, 0), 0.6, subdiv=2)
    greens(m, rng, [(-0.7, 0.4, 0), (0.9, 0.6, 0)])
    grass_foot(m, rng, fern_spots(rng, 6, 0.4, 1.0), 12, 0.2)
    return m


def gen_old_walk(rng, v):
    """Boardwalk over wet ground; v2 has lost half its planks."""
    m = M()
    for y in (-0.42, 0.42):
        log_between(m, rng, (-1.9, y, 0.2), (1.9, y, 0.2), 0.08, "bark_dead", log_col(rng, GREYWOOD, 0.6), 4, 0.02, sides=7)
        for x in (-1.6, 0.0, 1.6):
            stake(m, rng, (x, y * 1.35, -0.4), (x + rng.uniform(-0.05, 0.05), y * 1.4, rng.uniform(0.4, 0.75)), 0.055, 0.6, False)
    n = 14
    for i in range(n):
        if v and i in (3, 4, 7, 10):
            continue
        x = -1.85 + (i + 0.5) * 3.7 / n
        a = V((x + rng.uniform(-0.04, 0.04), -0.68 + rng.uniform(-0.06, 0.06), 0.3))
        b = V((x + rng.uniform(-0.04, 0.04), 0.68 + rng.uniform(-0.06, 0.06), 0.3))
        if v and i in (5, 11):
            b = a.lerp(b, 0.7) - UP * 0.16
        place(m, _bm_box((0.115, (b - a).length / 2, 0.022), 0.006, 1, 0.006, rng), "planks", (a + b) / 2, (math.asin((b - a).z / (b - a).length), 0, rng.uniform(-0.05, 0.05)), weathered(rng, "#95897a", 0.55), 0.9)
    if v:
        beam(m, rng, (-0.9, -1.15, 0.03), (0.1, -0.95, 0.06), 0.22, 0.035, UP, "#7c7264")
    grass_foot(m, rng, [(x, y, 0) for x in (-1.6, -0.5, 0.7, 1.6) for y in (-0.8, 0.8)], 18, 0.25)
    return m


def gen_old_stand(rng, v):
    """Hunters' high seat: platform on four poles, ladder, a roof of bark."""
    m = M()
    z, s0, s1 = 2.6, 1.05, 0.75
    tops = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            t = V((sx * s1, sy * s1, 4.3 if sy > 0 else 4.65))
            stake(m, rng, (sx * s0, sy * s0, -0.3), t, 0.085, 0.35, False)
            tops.append(t)
    for sy in (-1, 1):
        log_between(m, rng, (-1.05, sy * 0.86, z - 0.1), (1.05, sy * 0.86, z - 0.1), 0.07, sides=7)
        log_between(m, rng, (-0.95, sy * 0.95, 0.5), (0.9, sy * 0.88, z - 0.3), 0.045, sides=6)
    log_between(m, rng, (-0.97, -0.95, 0.6), (-0.9, 0.9, z - 0.3), 0.045, sides=6)
    for i in range(9):
        x = -0.92 + i * 0.23
        place(m, _bm_box((0.11, 0.98, 0.022), 0.006, 1, 0.006, rng), "planks", (x, 0, z), (0, 0, rng.uniform(-0.02, 0.02)), weathered(rng, "#95897a", 0.3), 0.9)
    for q in (3.1, 3.5):  # rail
        for a, b in (((-0.85, 0.8), (0.85, 0.8)), ((-0.85, -0.8), (-0.85, 0.8)), ((0.85, -0.8), (0.85, 0.8))):
            log_between(m, rng, (*a, q), (*b, q), 0.04, sides=6)
    log_between(m, rng, (-0.95, -0.76, 4.6), (0.95, -0.76, 4.6), 0.05, sides=6)
    log_between(m, rng, (-0.95, 0.76, 4.25), (0.95, 0.76, 4.25), 0.05, sides=6)
    for i in range(8):
        x = -1.05 + i * 0.3
        a, b = V((x, -1.15, 4.75)), V((x, 1.15, 4.15))
        place(m, _bm_box((0.165, (b - a).length / 2, 0.025), 0.006, 1, 0.012, rng), "bark_dead", (a + b) / 2, (math.atan2(b.z - a.z, b.y - a.y), rng.uniform(-0.05, 0.05), 0), weathered(rng, "#8c8070", 0.8), 1.0)
    for x in (-0.28, 0.28):  # ladder
        log_between(m, rng, (x, -1.75, -0.1), (x, -0.92, z + 0.5), 0.042, sides=6)
    for k in range(8):
        t = (k + 0.7) / 8.6
        p = V((0, -1.75, -0.1)).lerp(V((0, -0.92, z + 0.5)), t)
        log_between(m, rng, p + V((-0.36, -0.03, 0)), p + V((0.36, -0.03, 0)), 0.026, segs=1, sides=5)
    lantern(m, rng, (0.72, -0.82, 4.15), 1.0)
    rope(m, (0.72, -0.8, 4.6), (0.72, -0.82, 4.36), 0.01, 0)
    sack(m, rng, (-0.55, 0.45, z + 0.02), 0.8)
    greens(m, rng, [(-1.3, 0.9, 0), (1.3, 0.6, 0)])
    grass_foot(m, rng, [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], 14, 0.25)
    return m


# ================================================================ camp_*  who lives here now

def gen_camp_tent(rng, v):
    """Canvas tents: open ridge tent with a bed in it (v1), a tarp on ropes (v2), a torn, fallen one (v3)."""
    m = M()
    if v == 0:
        ln, h, w = 2.7, 1.75, 1.25
        for sy in (-1, 1):
            stake(m, rng, (0, sy * ln / 2, -0.2), (0.02, sy * ln / 2, h + 0.15), 0.045, 0.2, False)
        log_between(m, rng, (0, -ln / 2 - 0.2, h), (0, ln / 2 + 0.2, h), 0.04, sides=6)
        for sx in (-1, 1):
            grid = [[V((sx * (w * (1 - t) + 0.02 - 0.12 * math.sin(math.pi * t)), -ln / 2 + ln * i / 8, (h + 0.04) * t + 0.03 * math.sin(i * 1.6) * (1 - t) - 0.06 * math.sin(math.pi * i / 8) * math.sin(math.pi * t))) for i in range(9)] for t in (0, 0.2, 0.4, 0.6, 0.8, 1)]
            cloth(m, rng, grid, LINEN, out=lambda c, sx=sx: V((sx, 0, 0.7)))
            for y in (-ln / 2, 0, ln / 2):
                p = V((sx * (w + 0.42), y, 0))
                stake(m, rng, p - UP * 0.15, p + V((sx * 0.05, 0, 0.16)), 0.025, 0.1, False)
                rope(m, p + UP * 0.13, (sx * w * 0.86, y, h * 0.18), 0.008, 0.01)
            flap = [[V((sx * (w * 0.98 * (1 - t)), -ln / 2 - 0.02, h * t)), V((sx * (w * 0.62 * (1 - t) + 0.04), -ln / 2 - 0.22 * math.sin(math.pi * (0.2 + 0.6 * t)), h * t + 0.02)), V((sx * (w * 0.5 * (1 - t) + 0.06), -ln / 2 - 0.06, h * t + 0.02))] for t in (0, 0.3, 0.6, 0.97)]
            cloth(m, rng, flap, LINEN, out=lambda c: V((0, -1, 0)), dark=0.7)
        back = [[V((-w * (1 - t), ln / 2, h * t)), V((0, ln / 2 + 0.05, h * t)), V((w * (1 - t) + 0.001, ln / 2, h * t))] for t in (0, 0.33, 0.66, 0.98)]
        cloth(m, rng, back, LINEN, out=lambda c: V((0, 1, 0)))
        bedroll(m, rng, (-0.4, 0.15, 0.02), 0.05)
        sack(m, rng, (0.55, 0.7, 0), 0.8)
    elif v == 1:
        w, d = 1.6, 2.1
        for sx in (-1, 1):
            stake(m, rng, (sx * w, -d / 2, -0.2), (sx * w * 0.97, -d / 2, 1.75), 0.05, 0.2, False)
            p = V((sx * (w + 0.75), -d / 2 - 0.65, 0))
            stake(m, rng, p - UP * 0.15, p + UP * 0.2, 0.03, 0.1, False)
            rope(m, (sx * w, -d / 2, 1.65), p + UP * 0.15, 0.01, 0.02)
        grid = [[V((-w + 2 * w * i / 8, -d / 2 + d * t, 1.68 * (1 - t) ** 0.9 + 0.02 - 0.17 * math.sin(math.pi * i / 8) * (1 - t * 0.6) + 0.03 * math.sin(i * 2 + t * 4))) for i in range(9)] for t in (0, 0.2, 0.4, 0.6, 0.8, 1)]
        cloth(m, rng, grid, "#8e8a6c", out=lambda c: V((0, 0.6, 1)))
        for i in (0, 3, 5, 8):
            rock(m, rng, (0.17, 0.15, 0.12), (-w + 2 * w * i / 8, d / 2 + 0.05, 0), 0.4, subdiv=2)
        bedroll(m, rng, (-0.65, 0.0, 0.02), math.pi / 2 + 0.1, "#7c6c5c", "#5c5c4c")
        crate(m, rng, (0.95, 0.1, 0), 0.22, 0.3)
        lantern(m, rng, (0.95, 0.0, 0.62), 0.9)
    else:
        stake(m, rng, (0, 1.0, -0.2), (0.35, 1.05, 1.3), 0.045, 0.2, False)
        log_between(m, rng, (0.3, 1.1, 1.22), (-0.15, -1.25, 0.12), 0.04, caps=("flat", "broken"), sides=6)
        for sx in (-1, 1):
            grid = []
            for t in (0, 0.2, 0.4, 0.6, 0.8, 1):
                row = []
                for i in range(9):
                    y = -1.25 + 2.35 * i / 8
                    ridge = V((-0.15, -1.25, 0.16)).lerp(V((0.3, 1.1, 1.26)), i / 8)
                    g_ = V((sx * 1.2 + 0.1 * math.sin(i * 2.1), y + 0.1 * sx, 0.04 + 0.05 * abs(math.sin(i * 1.7 + t * 3))))
                    row.append(g_.lerp(ridge, t) - UP * 0.2 * math.sin(math.pi * t) * (0.4 + 0.6 * i / 8))
                    row[-1].z = max(row[-1].z, 0.03)
                grid.append(row)
            cloth(m, rng, grid, "#988c76", skip=lambda i, j, sx=sx: (i, j) in (((2, 1), (3, 1), (2, 2), (3, 2), (3, 3), (6, 0), (7, 0)) if sx > 0 else ((5, 2), (5, 3), (1, 0))), out=lambda c, sx=sx: V((sx, 0, 1)))
        skull(m, rng, (1.35, -1.0, 0.08), 0.9, V((0.4, -1, 0)).normalized(), tilt=0.2)
        bone_stick(m, rng, (0.75, -1.5, 0.03), (1.15, -1.35, 0.03), 0.02)
        sack(m, rng, (-1.35, -0.6, 0), 0.9, True)
        for p in ((-1.5, 0.6), (1.5, 0.4)):
            stake(m, rng, (*p, -0.1), (p[0] * 1.05, p[1], 0.22), 0.025, 0.1, False)
        greens(m, rng, [(-1.4, 1.0, 0), (1.3, 1.2, 0)])
    grass_foot(m, rng, fern_spots(rng, 8, 1.4, 1.8), 14, 0.25)
    return m


def gen_camp_bedroll(rng, v):
    m = M()
    if v == 0:
        bedroll(m, rng, (0, 0, 0), 0.0)
    else:
        bedroll(m, rng, (-0.62, 0, 0), 0.12, "#74685a", "#54604c")
        lathe(m, (0.35, 0.55, 0.16), [(0, 0), (0.1, 0.0), (0.16, 0.02), (0.165, 0.36), (0.16, 0.7), (0.1, 0.72), (0, 0.72)], weathered(rng, "#8c7258", 0), "canvas", n=12, axis=V((1, -0.2, 0)), bump=0.05)  # rolled up for the road
        for k in (0.15, 0.55):
            S3.cord(m, V((0.35, 0.55, 0.16)) + V((1, -0.2, 0)).normalized() * k, (1, -0.2, 0), 0.17, 2, 0.012, "#4c3a28")
    S3.bucket(m, rng, (0.72 if v == 0 else 0.5, -0.35, 0), 0.13, 0.22)
    return m


def gen_camp_fire(rng, v):
    """Ring of stones with charred wood: a pot on a tripod (v1, burns), cold ash with picked bones (v2)."""
    m = M()
    for k in range(10):
        a = math.tau * (k + rng.uniform(-0.15, 0.15)) / 10
        s = rng.uniform(0.85, 1.2)
        if v and k in (2, 3):
            continue
        rock(m, rng, (0.2 * s, 0.15 * s, 0.14 * s), (math.cos(a) * 0.62, math.sin(a) * 0.62, 0), 0.25, rot(z=a), 2, "#8c9094", 4)
    disc(m, (0, 0, 0.015), 0.62, C("#23201d" if v == 0 else "#4c4844"), 16)
    if v == 0:
        S3.coals(m, rng, (0, 0, 0.02), (0.34, 0.34, 0.07), 26, 0.05, 0.6)
    for k in range(5 - v):
        a = math.tau * k / 5 + 0.3
        S3.char_log(m, rng, (math.cos(a) * 0.5, math.sin(a) * 0.5, 0.06), (math.cos(a) * 0.05, math.sin(a) * 0.05, 0.3 - 0.18 * v), 0.055)
    if v == 0:
        for k in range(3):
            a = k * math.tau / 3 + 0.5
            stake(m, rng, (math.cos(a) * 0.85, math.sin(a) * 0.85, -0.1), (-math.cos(a) * 0.06, -math.sin(a) * 0.06, 1.5), 0.03, 0.1, False)
        tube(m, [V((0, 0, 1.4)), V((0, 0, 0.92))], [0.008] * 2, "metal_rust", sides=4, colfn=lambda f, th, co: C("#3c342e"))
        S3.pot(m, (0, 0, 0.6), 0.19, C("#6c4424"))
    else:
        for k in range(5):
            p = V((rng.uniform(-0.9, 0.9), rng.uniform(-1.0, -0.7), 0.03))
            bone_stick(m, rng, p, p + V((rng.uniform(0.15, 0.3), rng.uniform(-0.1, 0.1), 0.01)), 0.014)
    return m


def gen_camp_seat(rng, v):
    """Log to sit on (v1), two sawn blocks with a board between and mugs (v2)."""
    m = M()
    if v == 0:
        log_between(m, rng, (-0.95, 0, 0.2), (0.95, 0.05, 0.2), 0.21, "bark_pine", W.bark_col(rng, "#c8beb0", moss=0.3, height=2), 4, 0.03, sides=10)
        fur(m, rng, (0.35, 0.02, 0.4), 0.1, 0.28, 0.3, "#8c7c68", 0.03)
        for x in (-0.6, 0.65):
            rock(m, rng, (0.14, 0.11, 0.1), (x, -0.24, 0), 0.3, subdiv=2)
    else:
        for x in (-0.6, 0.6):
            tube(m, [V((x, 0, -0.05)), V((x, 0, 0.2)), V((x, 0, 0.42))], [0.23, 0.21, 0.21], "bark_oak", sides=11, colfn=W.bark_col(rng, "#c8beb0", moss=0.3, height=2), cap1="flat")
        beam(m, rng, (-0.95, 0, 0.45), (0.95, 0.02, 0.45), 0.38, 0.05, UP, "#a89a86")
        for x, y in ((-0.35, 0.06), (0.2, -0.05)):
            lathe(m, (x, y, 0.475), [(0, 0), (0.045, 0), (0.05, 0.1), (0.04, 0.1), (0.036, 0.04), (0, 0.04)], S3.wooden("#7c6248"), "bark_dead", n=10)
        S3.knife(m, (0.45, 0.05, 0.48), (1, 0.4, 0))
    grass_foot(m, rng, [(-0.9, 0.1, 0), (0.9, 0.1, 0)], 7, 0.2)
    return m


def gen_camp_stuff(rng, v):
    """Supplies: sacks, crate and barrel (v1), a traveller's pack with spear and bow (v2), plundered boxes (v3)."""
    m = M()
    if v == 0:
        crate(m, rng, (-0.5, 0.15, 0), 0.34, 0.15)
        crate(m, rng, (-0.45, 0.2, 0.69), 0.24, 0.5)
        barrel(m, rng, (0.4, 0.3, 0))
        sack(m, rng, (0.3, -0.35, 0), 1.0)
        sack(m, rng, (0.8, -0.2, 0), 0.9, True)
    elif v == 1:
        sack(m, rng, (0, 0, 0), 1.35, False, "#7c6448")
        lathe(m, (-0.3, 0.02, 0.7), [(0, 0), (0.1, 0.0), (0.12, 0.03), (0.12, 0.57), (0.1, 0.6), (0, 0.6)], weathered(rng, "#6c6a54", 0), "canvas", n=11, axis=V((1, 0, 0)), bump=0.04)
        tube(m, [V((-0.45, 0.35, -0.02)), V((-0.3, 0.2, 1.9))], [0.02, 0.016], "bark_dead", sides=6, colfn=lambda f, th, co: C("#a88c68"))
        lathe(m, (-0.3, 0.2, 1.86), [(0.018, 0), (0.05, 0.08), (0.03, 0.18), (0, 0.32)], S3.iron(C("#70737a")), "metal_iron", n=6, axis=V((0.08, -0.08, 1)))
        bow = [V((0.55, 0.12 - 0.22 * math.sin(math.pi * t), 0.02 + 1.45 * t)) for t in [k / 10 for k in range(11)]]
        tube(m, bow, [0.008 + 0.014 * math.sin(math.pi * k / 10) for k in range(11)], "bark_dead", sides=6, colfn=lambda f, th, co: C("#8c6440"))
        tube(m, [bow[0], bow[-1]], [0.004] * 2, "detail", sides=3, colfn=lambda f, th, co: C("#c8bca0"))
        fur(m, rng, (0.0, -0.55, 0), 0.3, 0.45, 0.35, "#6c5c4c", 0.05)
    else:
        crate(m, rng, (-0.4, 0.2, 0), 0.36, 0.2, False)
        s = M()
        crate(s, rng, (0, 0, -0.3), 0.3, 0, False)
        into(m, s, (0.55, -0.1, 0.3), rot(x=1.45, z=0.5))
        for k in range(4):
            a = rng.uniform(0, 3)
            p = V((rng.uniform(-0.9, 0.9), rng.uniform(-0.9, -0.45), 0.03))
            beam(m, rng, p, p + V((math.cos(a), math.sin(a), 0.04)) * 0.5, 0.14, 0.025, UP, "#a4947e", bevel=0.004)
        cl = [[V((0.1 + 0.6 * u, -0.5 - 0.5 * t, 0.03 + 0.05 * abs(math.sin(u * 5 + t * 4)))) for u in (0, 0.25, 0.5, 0.75, 1)] for t in (0, 0.33, 0.66, 1)]
        cloth(m, rng, cl, "#74443a", out=lambda c: UP)
        barrel(m, rng, (-1.0, -0.35, 0.28), 0.27, 0.7, V((0.3, 1, 0)), lid=False)
    grass_foot(m, rng, fern_spots(rng, 4, 0.6, 1.0), 8, 0.2)
    return m


def gen_camp_rack(rng, v):
    """Meat and fish drying on a frame (v1), a hide stretched for scraping (v2)."""
    m = M()
    if v == 0:
        for sx in (-1, 1):
            for sy in (-1, 1):
                stake(m, rng, (sx * 1.0, sy * 0.4, -0.15), (sx * 0.98, -sy * 0.08, 1.75), 0.04, 0.2, False)
        for y, z in ((0, 1.62),):
            log_between(m, rng, (-1.2, y, z), (1.2, y, z + 0.02), 0.035, sides=6)
        for sy in (-1, 1):
            log_between(m, rng, (-1.1, sy * 0.22, 0.95), (1.1, sy * 0.22, 0.95), 0.025, sides=5)
        for k in range(9):
            x = -0.85 + k * 0.21
            ln = rng.uniform(0.32, 0.52)
            c = C(rng.choice(["#6c2c20", "#7c3a28", "#5a2820"]))
            p = V((x, -0.01, 1.6))
            if k % 4 == 3:  # fish
                lathe(m, p, [(0, 0), (0.06, 0.02), (0.02, 0.07), (0.06, 0.16), (0.065, 0.26), (0.03, 0.38), (0, 0.41)], lambda co, n: mulc(C("#7c8080"), 0.7 + 0.4 * noise.noise(co * 20)), "detail", n=9, axis=V((0, 0.02, -1)))
                continue
            g_ = [[p + V((w_ * (0.075 + 0.02 * math.sin(t * 7 + k)), 0.02 * math.sin(t * 5 + k), -ln * t)) for w_ in (-1, 0, 1)] for t in (0, 0.3, 0.65, 1)]
            sheet(m, g_, "detail", lambda co, t, c=c: mulc(c, 0.75 + 0.5 * noise.noise(co * 18)), 0.5, outward=lambda q: V((0, -1, 0)), back=mulc(c, 0.7))
        disc(m, (0, 0, 0.01), 0.45, C("#2a2521"), 12)
        for k in range(3):
            S3.char_log(m, rng, (math.cos(k * 2.1) * 0.35, math.sin(k * 2.1) * 0.25, 0.04), (0, 0, 0.12), 0.04)
    else:
        for sx in (-1, 1):
            stake(m, rng, (sx * 0.85, 0.1, -0.25), (sx * 0.8, 0.0, 1.95), 0.05, 0.2, False)
        for z in (0.3, 1.8):
            log_between(m, rng, (-1.0, 0, z), (1.0, 0, z), 0.04, sides=6)
        out = [(0, 0.78), (0.2, 0.62), (0.52, 0.7), (0.58, 0.5), (0.36, 0.3), (0.36, -0.25), (0.58, -0.45), (0.5, -0.64), (0.22, -0.52), (0, -0.62)]
        ring_ = out + [(-x, y) for x, y in out[-2:0:-1]]
        c = V((0, -0.03, 1.05))
        mid = m.v(c + V((0, 0.04, 0)))
        midb = m.v(c + V((0, 0.05, 0)))
        col = lambda p: mulc(C("#b09478"), 0.85 + 0.35 * noise.noise(p * 5))  # noqa: E731
        P = [c + V((x, 0, y)) for x, y in ring_]
        ids, idb = [m.v(p) for p in P], [m.v(p + V((0, 0.012, 0))) for p in P]
        for k in range(len(P)):
            j = (k + 1) % len(P)
            uv = lambda p: (p.x, p.z)  # noqa: E731
            m.face((mid, ids[j], ids[k]), (uv(c), uv(P[j]), uv(P[k])), (col(c), col(P[j]), col(P[k])), "hide", [V((0, -1, 0))] * 3)
            m.face((midb, idb[k], idb[j]), (uv(c), uv(P[k]), uv(P[j])), (C("#6c5440"),) * 3, "hide", [V((0, 1, 0))] * 3)
        for k in range(0, len(P), 2):
            d = P[k] - c
            far = V((max(-0.82, min(0.82, d.x * 2.4)), 0, max(0.32, min(1.78, 1.05 + d.z * 2.2))))
            rope(m, P[k], far, 0.007, 0)
        S3.knife(m, (0.65, -0.4, 0.02), (0.6, -1, 0))
        S3.bucket(m, rng, (-0.75, -0.45, 0), 0.14, 0.24)
    grass_foot(m, rng, [(-1, 0.2, 0), (1, 0.2, 0)], 8, 0.25)
    return m


def gen_camp_cage(rng, v):
    """Prisoners' cage of lashed poles, door ajar."""
    m = M()
    w, h = 0.95, 1.75
    for a in range(4):
        q = rot(z=a * math.pi / 2)
        stake(m, rng, q @ V((-w, -w, -0.15)), q @ V((-w, -w, h + 0.2)), 0.07, 0.3, False)
        for z in (0.12, h):
            log_between(m, rng, q @ V((-w - 0.12, -w, z)), q @ V((w + 0.12, -w, z)), 0.05, sides=6)
        if a:
            for k in range(6):
                x = -w + (k + 1) * 2 * w / 7
                stake(m, rng, q @ V((x, -w, 0)), q @ V((x + rng.uniform(-0.03, 0.03), -w, h)), 0.032, 0.2, False)
    for k in range(7):
        x = -w + (k + 0.5) * 2 * w / 7
        log_between(m, rng, (x, -w - 0.1, h + 0.07), (x, w + 0.1, h + 0.07), 0.035, sides=5)
    s = M()
    for z in (0.2, 0.9, 1.6):
        log_between(s, rng, (0, 0, z), (1.7, 0, z), 0.035, sides=5)
    for k in range(6):
        stake(s, rng, (0.08 + k * 0.31, 0, 0.12), (0.08 + k * 0.31, 0, 1.68), 0.03, 0.15, False)
    into(m, s, (-w + 0.05, -w - 0.02, 0), rot(z=-0.6))
    for k in range(16):
        p = V((rng.uniform(-0.7, 0.7), rng.uniform(-0.7, 0.7), 0.02))
        card(m, p, V((rng.uniform(-1, 1), rng.uniform(-1, 1), 0.12)).normalized(), UP, 0.5, 0.3, "grass_tall", C("#a08c58"), normal=UP, segs=1, face=UP)
    tube(m, [V((0.5, 0.75, 0.6)), V((0.35, 0.55, 0.1)), V((0.1, 0.3, 0.03))], [0.014] * 3, "metal_rust", sides=5, colfn=lambda f, th, co: C("#4c3c32"))
    skull(m, rng, (-0.45, 0.35, 0.1), 0.9, V((0.5, -1, 0)).normalized(), tilt=0.2)
    return m


def gen_camp_wall(rng, v):
    """Hasty barricades: crossed stakes (v1), logs and junk piled on one another (v2)."""
    m = M()
    if v == 0:
        log_between(m, rng, (-1.6, 0, 0.72), (1.6, 0, 0.75), 0.08, sides=7)
        for k in range(8):
            x = -1.45 + k * 0.41
            s = 1 if k % 2 else -1
            stake(m, rng, (x, s * 0.65, -0.1), (x + rng.uniform(-0.05, 0.05), -s * 0.62, 1.5), 0.055, 0.2)
    else:
        for z, y in ((0.2, 0.15), (0.2, -0.22), (0.55, 0.0)):
            log_between(m, rng, (-1.7 + z * 0.4, y, z), (1.6 - z * 0.3, y + 0.05, z), 0.19, "bark_pine", W.bark_col(rng, "#c8beb0", moss=0.35, height=2), 4, 0.05, sides=9)
        for x in (-1.25, 1.2):
            stake(m, rng, (x, -0.45, -0.2), (x, -0.42, 1.2), 0.065, 0.3)
            stake(m, rng, (x, 0.42, -0.2), (x, 0.4, 1.1), 0.065, 0.3)
        for x in (-0.7, 0.0, 0.65):
            stake(m, rng, (x, 0.5, 0.1), (x + 0.05, -0.85, 1.25), 0.05, 0.2)
        crate(m, rng, (0.4, 0.75, 0), 0.3, 0.3)
        place(m, _bm_cyl(0.38, 0.05, 16, None, 0.01), "planks", (-0.45, -0.52, 0.75), (math.pi / 2 - 0.15, 0, 0), weathered(rng, "#a08c74", 0.1), 0.6)
        R.ball(m, V((-0.45, -0.57, 0.76)), 0.09, C("#4a4038"), "metal_rust", 0.8, 2)
    grass_foot(m, rng, [(x, rng.uniform(-0.4, 0.4), 0) for x in (-1.5, -0.8, 0, 0.8, 1.5)], 14, 0.25)
    return m


def gen_camp_target(rng, v):
    """Straw butt on a tripod, arrows in and around it."""
    m = M()
    s = M()
    rings = [C("#4c1c16"), C("#6c5e40"), C("#4c1c16"), C("#6c5e40")]
    lathe(s, (0, 0, 0), [(0, -0.07), (0.58, -0.06), (0.58, 0.08), (0.54, 0.13), (0.421, 0.15), (0.419, 0.15), (0.282, 0.155), (0.28, 0.155), (0.1415, 0.16), (0.139, 0.16), (0, 0.16)],
          lambda co, n: mulc(rings[min(3, int(math.hypot(co.x, co.z) / 0.1405))] if co.y < -0.12 else C("#a08c5c"), 0.75 + 0.4 * noise.noise(co * 14)), "detail", n=24, axis=V((0, -1, 0)))
    for q in ((0.1, 0.08), (-0.22, 0.16), (0.3, -0.24), (0.05, -0.12)):
        a = V((q[0], -0.1, q[1]))
        b = a + V((rng.uniform(-0.1, 0.1), -0.62, rng.uniform(0.0, 0.14)))
        tube(s, [a, b], [0.0085] * 2, "bark_dead", sides=5, colfn=lambda f, th, co: C("#c0a880"))
        for k in range(3):
            o = V((math.cos(k * 2.09), 0, math.sin(k * 2.09))) * 0.035
            d = (b - a).normalized()
            ids = [m_ for m_ in (b - d * 0.15, b - d * 0.12 + o, b + o, b)]
            for f_ in (ids, ids[::-1]):
                n_ = (f_[1] - f_[0]).cross(f_[2] - f_[0]).normalized()
                s.face([s.v(p) for p in f_], [(0, 0), (1, 0), (1, 1), (0, 1)], [C("#8c8478")] * 4, "detail", [n_] * 4)
    into(m, s, (0, -0.1, 1.05), rot(x=-0.16))
    for sx in (-1, 1):
        stake(m, rng, (sx * 0.62, -0.25, -0.1), (sx * 0.06, 0.08, 1.85), 0.045, 0.2, False)
    stake(m, rng, (0, 0.85, -0.1), (0, 0.05, 1.82), 0.045, 0.2, False)
    log_between(m, rng, (-0.5, -0.17, 0.46), (0.5, -0.17, 0.46), 0.035, sides=6)
    tube(m, [V((0.75, 0.3, -0.02)), V((0.95, 0.0, 0.6))], [0.0085] * 2, "bark_dead", sides=5, colfn=lambda f, th, co: C("#c0a880"))
    grass_foot(m, rng, fern_spots(rng, 5, 0.4, 0.8), 8, 0.2)
    return m


def axe(m, rng, at, d, up):
    at, d, up = V(at), V(d).normalized(), V(up).normalized()
    tube(m, [at, at + d * 0.4, at + d * 0.8], [0.021, 0.018, 0.02], "bark_dead", sides=7, colfn=lambda f, th, co: C("#b09470"), cap0="flat", cap1="flat")
    side = d.cross(up).normalized()
    c = at + d * 0.72
    prof = [(-0.05, 0.05), (0.06, 0.045), (0.2, 0.1), (0.2, -0.1), (0.06, -0.045), (-0.05, -0.05)]
    for sg in (-1, 1):
        th = [0.02, 0.02, 0.002, 0.002, 0.02, 0.02]
        P = [c + up * x + d * y + side * sg * t for (x, y), t in zip(prof, th)]
        n = side * sg
        if (P[1] - P[0]).cross(P[2] - P[0]).dot(n) < 0:
            P = P[::-1]
        m.face([m.v(p) for p in P], [(p.x, p.z) for p in P], [C("#6c6e74")] * 6, "metal_iron", [n] * 6)


def billet(m, rng, at, a, r=0.14, ln=0.42, stand=False):
    """A split piece of firewood: bark outside, pale inside."""
    s = M()
    n = 5
    half = ln / 2
    arc = [V((math.cos(k / n * math.pi / 1.6), math.sin(k / n * math.pi / 1.6), 0)) * r for k in range(n + 1)]
    pale = mulc(C("#d0b48c"), rng.uniform(0.75, 1.0))
    for k in range(n):
        q = [arc[k] - UP * half, arc[k + 1] - UP * half, arc[k + 1] + UP * half, arc[k] + UP * half]
        s.face([s.v(p) for p in q], [(k / n, 0), ((k + 1) / n, 0), ((k + 1) / n, 0.3), (k / n, 0.3)], [C("#a89c8c")] * 4, "bark_pine", [arc[k].normalized(), arc[k + 1].normalized(), arc[k + 1].normalized(), arc[k].normalized()])
        for sz in (-1, 1):
            t = [V((0, 0, sz * half)), arc[k] + UP * sz * half, arc[k + 1] + UP * sz * half]
            if sz < 0:
                t = t[::-1]
            s.face([s.v(p) for p in t], [(0.5 + p.x * 3, 0.5 + p.y * 3) for p in t], [pale] * 3, "wood_end", [UP * sz] * 3)
    for p, flip in ((arc[0], False), (arc[-1], True)):
        q = [V((0, 0, -half)), p - UP * half, p + UP * half, V((0, 0, half))]
        nn = (q[1] - q[0]).cross(q[2] - q[0]).normalized()
        if flip:
            q, nn = q[::-1], -nn
        s.face([s.v(x) for x in q], [(0, 0), (0.3, 0), (0.3, 0.6), (0, 0.6)], [pale] * 4, "planks", [nn] * 4)
    into(m, s, V(at) + UP * (half if stand else r * 0.45), rot(z=a) if stand else rot(z=a) @ rot(x=math.pi / 2) @ rot(z=rng.uniform(0, 6)))


def gen_camp_chop(rng, v):
    """Chopping block with the axe in it, split wood all round."""
    m = M()
    tube(m, [V((0, 0, -0.08)), V((0, 0, 0.12)), V((0, 0, 0.5))], [0.4, 0.33, 0.32], "bark_oak", sides=13, colfn=W.bark_col(rng, "#c8beb0", moss=0.4, height=2), cap1="flat")
    axe(m, rng, (0.5, -0.12, 1.07), (-0.62, 0.12, -0.75), (0.3, 0, -1))
    billet(m, rng, (-0.12, 0.1, 0.5), 1.0, 0.13, 0.36, True)
    for k in range(13):
        a = rng.uniform(0, math.tau)
        billet(m, rng, V((math.cos(a), math.sin(a), 0)) * rng.uniform(0.6, 1.25), rng.uniform(0, 6), rng.uniform(0.1, 0.15))
    for k in range(22):  # chips
        a = rng.uniform(0, math.tau)
        p = V((math.cos(a), math.sin(a), 0)) * rng.uniform(0.35, 1.2) + UP * 0.012
        d = V((math.cos(a * 3), math.sin(a * 3), 0)) * 0.05
        s = V((-d.y, d.x, 0)) * 0.5
        m.face([m.v(q) for q in (p - d - s, p + d - s, p + d + s, p - d + s)], [(0, 0), (1, 0), (1, 1), (0, 1)], [C("#c8ac80")] * 4, "detail", [UP] * 4)
    grass_foot(m, rng, fern_spots(rng, 5, 0.5, 1.3), 8, 0.2)
    return m


def gen_camp_saw(rng, v):
    """Log on two trestles with the long saw stuck half way."""
    m = M()
    for x in (-0.75, 0.75):
        for sy in (-1, 1):
            stake(m, rng, (x, sy * 0.5, -0.1), (x, -sy * 0.28, 1.1), 0.05, 0.2, False)
    log_between(m, rng, (-0.75, 0, 0.35), (0.75, 0, 0.35), 0.04, sides=6)
    log_between(m, rng, (-1.5, 0, 0.94), (1.45, 0, 0.96), 0.2, "bark_pine", W.bark_col(rng, "#d8ccbc", moss=0.1, height=2), 4, 0.02, sides=11)
    x = 0.28
    n = 10
    for sg in (-1, 1):
        for k in range(n):
            y0, y1 = -0.85 + 1.7 * k / n, -0.85 + 1.7 * (k + 1) / n
            arc = lambda y: 0.94 + 0.07 * (1 - (y / 0.85) ** 2)  # noqa: E731
            q = [V((x + sg * 0.003, y0, arc(y0) - 0.13)), V((x + sg * 0.003, (y0 + y1) / 2, arc(y0) - 0.17)), V((x + sg * 0.003, y1, arc(y1) - 0.13)), V((x + sg * 0.003, y1, 1.08)), V((x + sg * 0.003, y0, 1.08))]
            if sg < 0:
                q = q[::-1]
            m.face([m.v(p) for p in q], [(p.y, p.z) for p in q], [mulc(C("#7c7c80"), 0.9 + 0.2 * noise.noise(p * 9)) for p in q], "metal_iron", [V((sg, 0, 0))] * 5)
    for y in (-0.88, 0.88):
        tube(m, [V((x, y, 0.82)), V((x, y, 1.26))], [0.02] * 2, "bark_dead", sides=6, colfn=lambda f, th, co: C("#a88c68"), cap0="flat", cap1="flat")
    for k in range(3):
        tube(m, [V((1.55, -0.45 + 0.33 * k, 0.14)), V((2.05, -0.42 + 0.35 * k, 0.14))], [0.15] * 2, "bark_pine", sides=10, colfn=W.bark_col(rng, "#d8ccbc", moss=0.1, height=2), cap0="flat", cap1="flat")
    disc(m, (x, 0, 0.01), 0.35, C("#b89c6c"), 12, 0.25)
    grass_foot(m, rng, fern_spots(rng, 4, 0.9, 1.4), 8, 0.2)
    return m


def gen_camp_stack(rng, v):
    """Long stack of split wood under a little roof."""
    m = M()
    w = 1.35
    for x in (-w, w):
        for y, h in ((-0.3, 1.5), (0.3, 1.25)):
            stake(m, rng, (x, y, -0.2), (x, y, h), 0.05, 0.25, False)
    for j in range(7):
        for i in range(10):
            if j == 6 and i > 5:
                continue
            x = -w + 0.18 + i * (2 * w - 0.3) / 9.2
            billet(m, rng, (x + rng.uniform(-0.02, 0.02), rng.uniform(-0.04, 0.04), j * 0.15), 0.0 + rng.uniform(-0.05, 0.05), rng.uniform(0.12, 0.14), 0.5)
    for i in range(8):
        x = -w - 0.12 + (i + 0.5) * (2 * w + 0.24) / 8
        a, b = V((x, -0.6, 1.62)), V((x, 0.6, 1.14))
        place(m, _bm_box((0.175, (b - a).length / 2, 0.022), 0.006, 1, 0.01, rng), "planks", (a + b) / 2, (math.atan2(b.z - a.z, b.y - a.y), 0, rng.uniform(-0.03, 0.03)), weathered(rng, "#8c8274", 0.7), 0.9)
    grass_foot(m, rng, [(-1.4, 0, 0), (1.4, 0, 0), (0, 0.4, 0)], 10, 0.25)
    return m


def gen_camp_kiln(rng, v):
    """Charcoal burner's mound: turf over stacked wood, smoke holes glowing."""
    m = M()
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1)
    sd = V((rng.uniform(0, 50), 0, 0))
    for q in bm.verts:
        z = max(q.co.z, -0.1)
        q.co = V((q.co.x * 1.9, q.co.y * 1.9, z ** 0.85 * 1.75 if z > 0 else -0.1)) * (1 + 0.1 * noise.noise(q.co * 2 + sd) + 0.04 * noise.noise(q.co * 7 + sd))

    def turf(co, n):
        e = mulc(C("#3c3026"), 0.75 + 0.5 * noise.noise(co * 6 + sd))
        return mixc(mixc(e, C("#4c5a2c"), 0.8 * smooth01(noise.noise(co * 1.5 + sd) * 2 + 0.35) * (co.z < 1.5)), C("#14100e"), smooth01((co.z - 1.3) * 3))
    place(m, bm, "detail", (0, 0, 0), (0, 0, 0), turf, 0.5, math.radians(50))
    for k in range(22):  # logs showing at the foot
        a = k * math.tau / 22
        if abs(math.remainder(a + math.pi / 2, math.tau)) > 1.2 and k % 2:
            continue
        o = V((math.cos(a), math.sin(a), 0))
        log_between(m, rng, o * 2.05 + UP * 0.02, o * 1.3 + UP * rng.uniform(1.0, 1.2), 0.085, "bark_dead", charred(rng), 2, 0.02, ("flat", "broken"), 6)
    for a, z in ((-1.2, 0.75), (-2.1, 0.8), (0.3, 0.7), (2.4, 0.8)):
        at, n = L.hit(m, V((math.cos(a) * 4, math.sin(a) * 4, z)), (-math.cos(a), -math.sin(a), 0))
        R.ball(m, at - n * 0.03, 0.1, C("#e85c10"), "glow_ember", 0.6, 1)
        for k in range(6):
            t = k * math.tau / 6
            s = UP.cross(n).normalized()
            rock(m, rng, (0.09, 0.08, 0.07), at + (s * math.cos(t) + n.cross(s) * math.sin(t)) * 0.14, 0.1, subdiv=1, tint="#6c6c6c")
    disc(m, (0, 0, 0.012), 2.7, C("#1f1b18"), 26, 0.06)
    S3.coals(m, rng, (2.3, -1.0, 0), (0.6, 0.5, 0.28), 34, 0.09, 0.0)
    sack(m, rng, (2.2, 0.2, 0), 1.0, False, "#54483c")
    tube(m, [V((-2.15, -0.6, 0.0)), V((-1.8, -0.35, 1.5))], [0.022, 0.02], "bark_dead", sides=6, colfn=lambda f, th, co: C("#a08868"))
    beam(m, rng, (-2.4, -0.75, 0.06), (-1.95, -0.5, 0.06), 0.12, 0.03, UP, "#8c7c68")
    return m


def gen_camp_lamp(rng, v):
    """Bent post with a hanging lantern."""
    m = M()
    pts = [V(p) for p in ((0, 0, -0.3), (0.03, 0, 0.8), (-0.05, 0, 1.6), (0.08, 0, 2.2), (0.42, 0, 2.48), (0.72, 0, 2.4))]
    L.gnarl(m, rng, pts, 0.075, 0.03, "#8c7e6c", 7, 0.3, 0.08)
    rope(m, (0.7, 0, 2.4), (0.7, 0, 2.16), 0.01, 0)
    lantern(m, rng, (0.7, 0, 1.92), 1.25)
    for k in range(5):
        a = k * math.tau / 5
        rock(m, rng, (0.17, 0.14, 0.12), (math.cos(a) * 0.22, math.sin(a) * 0.22, 0), 0.5, subdiv=2)
    grass_foot(m, rng, [(0, 0, 0)], 6, 0.3)
    return m


def gen_camp_hives(rng, v):
    """Beekeeper's straw skeps on a bench under a board."""
    m = M()
    for x in (-1.2, 1.2):
        stake(m, rng, (x, -0.28, -0.2), (x, -0.28, 0.5), 0.06, 0.3, False)
        stake(m, rng, (x, 0.32, -0.2), (x, 0.32, 1.55), 0.055, 0.3, False)
        stake(m, rng, (x * 1.02, -0.4, 0.45), (x, -0.42, 1.75), 0.045, 0.2, False)
    beam(m, rng, (-1.45, 0, 0.53), (1.45, 0, 0.53), 0.72, 0.06, UP, "#9c8e7c")
    for i in range(9):
        x = -1.4 + i * 0.35
        a, b = V((x, -0.62, 1.86)), V((x, 0.55, 1.5))
        place(m, _bm_box((0.17, (b - a).length / 2, 0.022), 0.006, 1, 0.01, rng), "planks", (a + b) / 2, (math.atan2(b.z - a.z, b.y - a.y), 0, rng.uniform(-0.02, 0.02)), weathered(rng, "#8c8274", 0.75), 0.9)
    for x, s in ((-0.9, 1.0), (-0.05, 1.1), (0.85, 0.95)):
        prof = []
        for k in range(8):
            t = k / 7
            rr = 0.29 * s * math.cos(t * 1.35) ** 0.6
            prof += [(rr, 0.07 * s * k), (rr + 0.025, 0.07 * s * k + 0.035 * s)]
        prof += [(0.06, 0.56 * s), (0, 0.58 * s)]
        lathe(m, (x, 0, 0.56), prof, lambda co, n: mulc(C("#8c7444"), 0.6 + 0.35 * abs(math.sin((co.z - 0.56) * 46)) + 0.15 * noise.noise(co * 12)), "detail", n=18)
        place(m, _bm_cyl(0.05, 0.03, 10, None, 0), "detail", (x, -0.285 * s, 0.63), (math.pi / 2, 0, 0), C("#140f0a"))
        for k in range(7):
            R.ball(m, V((x + rng.uniform(-0.3, 0.3), -0.34 + rng.uniform(-0.12, 0.04), 0.65 + rng.uniform(0, 0.5))), 0.013, C("#c08c20"), "detail", 1.0, 1)
    greens(m, rng, [(-1.6, 0.3, 0), (1.65, 0.1, 0)])
    grass_foot(m, rng, [(x, y, 0) for x in (-1.2, 0, 1.2) for y in (-0.3, 0.4)], 16, 0.3)
    return m


# ================================================================ giant_*  the old forest

def hollow_log(m, rng, x0, x1, r, r1, jag0=0.5, jag1=0.5, hole=None):
    """Great trunk lying along X, rotted hollow: bark outside, dark wood inside."""
    n, k = 18, 22
    seed = V((rng.uniform(0, 50), rng.uniform(0, 50), 0))
    bark = W.bark_col(rng, "#a89c8e", moss=0.2, base_dark=0.55, height=3)
    outer, inner = [], []
    for i in range(n + 1):
        t = i / n
        a_, b_ = [], []
        for j in range(k + 1):
            a = j * math.tau / k
            o = V((0, math.cos(a), math.sin(a)))
            x = x0 + (x1 - x0) * t
            end = noise.noise(V((math.cos(a) * 1.8, math.sin(a) * 1.8, 5.0)) + seed)
            x += jag1 * end * smooth01((t - 0.8) * 5) - jag0 * noise.noise(V((math.cos(a) * 1.8, math.sin(a) * 1.8, 9.0)) + seed) * smooth01((0.2 - t) * 5)
            rr = (r + (r1 - r) * t) * (1 + 0.07 * math.sin(a * 5 + seed.x + t * 2) + 0.14 * noise.noise(V((x * 0.7, math.cos(a), math.sin(a))) + seed))
            c = V((x, 0.18 * math.sin(t * 3 + seed.x), r * 0.8))
            a_.append(c + o * rr)
            b_.append(c + o * rr * 0.8)
        outer.append(a_)
        inner.append(b_)
    skip = (lambda i, j: hole(outer[j][i])) if hole else None

    def col(co, t):
        c = bark(0.5, 0, co)
        mm = smooth01((co.z - r * 1.15) / (r * 0.5) + noise.noise(co * 1.3 + seed) * 0.7) * 0.85
        return mixc(mulc(c, 0.6 + 0.4 * smooth01(co.z / r)), C("#64803a"), mm)
    sheet(m, outer, "bark_oak", col, 1.2, outward=lambda c: V((0, c.y, c.z - r * 0.8)), skip=skip)
    sheet(m, inner, "bark_dead", lambda co, t: mulc(C("#7c6a56"), 0.25 + 0.75 * max(smooth01(1 - (co.x - x0) / 1.6), smooth01(1 - (x1 - co.x) / 1.6))), 1.2, outward=lambda c: V((0, -c.y, r * 0.8 - c.z)), skip=skip)
    for e in (0, n):  # broken rims
        for j in range(k):
            q = [outer[e][j], outer[e][j + 1], inner[e][j + 1], inner[e][j]]
            nn = V((-1 if e == 0 else 1, 0, 0))
            if (q[1] - q[0]).cross(q[2] - q[0]).dot(nn) < 0:
                q = q[::-1]
            m.face([m.v(p) for p in q], [(0, 0), (0.3, 0), (0.3, 0.2), (0, 0.2)], [C("#b09878")] * 4, "bark_dead", [nn] * 4)
    return outer


def gen_giant_log(rng, v):
    """Fallen giant: hollow from end to end (v1), broken through in the middle (v2)."""
    m = M()
    r = 1.0 if v == 0 else 0.85
    if v == 0:
        out = hollow_log(m, rng, -3.6, 3.4, r, 0.85, 0.7, 0.9)
    else:
        out = hollow_log(m, rng, -3.7, 0.1, r, 0.8, 0.5, 1.3)
        hollow_log(m, rng, 1.0, 3.6, 0.78, 0.66, 1.2, 0.4)
        for k in range(6):
            p = V((0.6 + rng.uniform(-0.4, 0.4), rng.uniform(-0.9, 0.9), 0.07))
            log_between(m, rng, p, p + V((rng.uniform(-0.6, 0.6), rng.uniform(-0.4, 0.4), 0.05)), 0.06, caps=("broken", "broken"), sides=6)
    for x, a, ln in ((-1.6, 1.0, 1.3), (1.9, 2.0, 1.0), (-2.6, 2.2, 0.8)):  # bough stubs
        o = V((rng.uniform(-0.3, 0.3), math.cos(a), math.sin(a))).normalized()
        tube(m, path(V((x, 0, r * 0.8)) + o * r * 0.8, o, ln, 4, rng, 0.15), taper(5, 0.2, 0.09), "bark_oak", sides=8, colfn=lambda f, th, co: C("#9c9084"), cap1="broken", rng=rng)
    for k in range(7):  # bracket fungi down the side
        x = rng.uniform(-3, 2.6)
        a = rng.uniform(-0.3, 0.9)
        at, n = L.hit(m, (x, -3, r * 0.8 + math.sin(a) * r * 0.7), (0, 1, 0))
        shelf(m, rng, at, (0, -1, 0), rng.uniform(0.14, 0.26))
    for x in (-2.7, -1.2, 0.6, 2.0):  # a garden on its back
        at, n = L.hit(m, (x + rng.uniform(-0.3, 0.3), rng.uniform(-0.2, 0.2), 4), (0, 0, -1))
        if at.z < 3:
            greens(m, rng, [at - UP * 0.04])
    for k in range(10):
        at, n = L.hit(m, (rng.uniform(-3.2, 3.0), rng.uniform(-0.45, 0.45), 4), (0, 0, -1))
        if at.z < 3:
            card(m, at - UP * 0.04, (UP + rand_unit(rng) * 0.4).normalized(), rand_unit(rng), 0.35, 0.4, "grass_tall", leafc("grass", rng, 0.15), normal=UP, segs=1, face=facing(UP, rng))
    greens(m, rng, [(-3.0, -1.3, 0), (0.4, 1.3, 0), (2.6, -1.2, 0), (3.6, 0.8, 0)])
    grass_foot(m, rng, [(x, s * 1.05, 0) for x in (-3, -1.5, 0, 1.5, 3) for s in (-1, 1)], 22, 0.3)
    return m


def gen_giant_stump(rng, v):
    """Stump of a tree as wide as a hut: felled long ago (v1), broken and hollow with a light inside (v2)."""
    m = M()
    r = 1.35
    h = 1.0 if v == 0 else 3.0
    n, k = 12, 30
    seed = V((rng.uniform(0, 50), 0, 0))
    ph = rng.uniform(0, 6)
    bark = W.bark_col(rng, "#a89c8e", moss=0.7, base_dark=0.5, height=h * 1.6)
    rows, ins = [], []
    for i in range(n + 1):
        t = i / n
        a_, b_ = [], []
        for j in range(k + 1):
            a = j * math.tau / k
            o = V((math.cos(a), math.sin(a), 0))
            fl = 1 + 0.75 * max(0, 1 - t * h / 0.9) ** 2 * (0.35 + max(0, math.cos(a * 6 + ph)) ** 2) + 0.06 * math.sin(a * 9 + ph)
            top = 0.0 if v == 0 else 1.1 * noise.noise(V((math.cos(a) * 1.7, math.sin(a) * 1.7, 2)) + seed) + 0.35 * noise.noise(V((math.cos(a) * 6, math.sin(a) * 6, 2)) + seed)
            z = -0.15 + (h + 0.15 + top) * t
            rr = r * fl * (1 + 0.07 * noise.noise(V((math.cos(a), math.sin(a), z)) * 1.6 + seed)) * (1 - 0.12 * t)
            a_.append(o * rr + UP * z)
            b_.append(o * r * (0.66 - 0.06 * t) + UP * z)
        rows.append(a_)
        ins.append(b_)
    door = (lambda i, j: abs(math.remainder((i + 0.5) * math.tau / k + math.pi / 2, math.tau)) < 0.33 and j < 6) if v else None
    sheet(m, rows, "bark_oak", lambda co, t: bark(t, 0, co), 1.3, outward=lambda c: V((c.x, c.y, 0)), skip=door)
    if v == 0:
        ci = m.v((0, 0, h - 0.06))
        top = rows[-1]
        for j in range(k):
            a, b = top[j], top[j + 1]
            q = lambda p: (0.5 + p.x / r * 0.42, 0.5 + p.y / r * 0.42)  # noqa: E731
            m.face((ci, m.v(a), m.v(b)), ((0.5, 0.5), q(a), q(b)), (C("#6c5c48"), C("#b4a48c"), C("#b4a48c")), "wood_end", [UP] * 3)
        for p, s in (((0.5, 0.35), 0.14), ((0.62, 0.15), 0.09), ((-0.6, 0.4), 0.11)):
            mushroom(m, rng, (*p, h - 0.02), s * 1.6, s, "#8c5c34", 0.2)
        greens(m, rng, [(-0.35, -0.3, h - 0.04)])
    else:
        sheet(m, ins, "bark_dead", lambda co, t: mixc(mulc(C("#9c8468"), 0.3 + 0.5 * t), C("#c87c38"), 0.5 * math.exp(-((co.z - 0.8) / 0.7) ** 2)), 1.3, outward=lambda c: V((-c.x, -c.y, 0)), skip=door)
        for j in range(k):
            q = [rows[-1][j], rows[-1][j + 1], ins[-1][j + 1], ins[-1][j]]
            m.face([m.v(p) for p in q], [(0, 0), (0.3, 0), (0.3, 0.2), (0, 0.2)], [C("#a89070")] * 4, "bark_dead", [(UP)] * 4)
        j0 = [j for j in range(k) if door(j, 0)]
        for e in (j0[0], j0[-1] + 1):
            for i in range(6):
                q = [rows[i][e], rows[i + 1][e], ins[i + 1][e], ins[i][e]]
                for f_ in (q, q[::-1]):
                    nn = (f_[1] - f_[0]).cross(f_[2] - f_[0]).normalized()
                    m.face([m.v(p) for p in f_], [(0, 0), (0.3, 0), (0.3, 0.2), (0, 0.2)], [C("#8c745c")] * 4, "bark_dead", [nn] * 4)
        lantern(m, rng, (0.05, 0.3, 1.25), 1.2)
        rope(m, (0.05, 0.3, 1.5), (0.0, 0.8, 2.3), 0.01, 0)
        fur(m, rng, (0.0, 0.1, 0), 0.4, 0.6, 0.55, "#7c6c58", 0.05)
        ivy(m, rng, (0.9, -0.6, 2.8), 0.4, 9)
        ivy(m, rng, (-1.0, 0.4, 2.7), 0.4, 8)
    W.add_roots(m, rng, V((0, 0, 0.16)), 1.25, 9, 3.0, "bark_oak")
    for q in range(6):
        a = rng.uniform(-2.6, 0.2) if q < 4 else rng.uniform(0.5, 2.5)
        if v and abs(a + math.pi / 2) < 0.55:
            continue
        o = V((math.cos(a), math.sin(a), 0))
        at, nn = L.hit(m, o * 4 + UP * rng.uniform(0.45, h * 0.8), -o)
        shelf(m, rng, at, o, rng.uniform(0.16, 0.3))
    greens(m, rng, fern_spots(rng, 6, 1.9, 2.4))
    grass_foot(m, rng, fern_spots(rng, 12, 1.7, 2.3), 22, 0.25)
    return m


def gen_giant_roots(rng, v):
    """Uprooted tree: the plate of roots and earth stands upright, the trunk lies behind it."""
    m = M()
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1)
    sd = V((rng.uniform(0, 50), 0, 0))
    for q in bm.verts:
        k = 1 + 0.28 * noise.noise(q.co * 1.8 + sd) + 0.12 * noise.noise(q.co * 5 + sd)
        q.co = V((q.co.x * 1.7 * k, q.co.y * 0.42 * k, q.co.z * 1.5 * k))
    place(m, bm, "detail", (0, 0, 1.2), (0.12, 0, 0), lambda co, n: mixc(mulc(C("#4c3a2a"), 0.65 + 0.6 * noise.noise(co * 5 + sd)), C("#54682c"), 0.8 * smooth01((co.z - 1.9) * 1.4 + noise.noise(co * 2 + sd))), 0.5, math.radians(40))
    for k in range(17):
        a = k * math.tau / 17 + rng.uniform(-0.1, 0.1)
        o = V((math.cos(a), 0, math.sin(a)))
        c = V((0, -0.25, 1.25))
        ln = rng.uniform(1.3, 2.1)
        pts = path(c + o * 0.3 - V((0, 0.12, 0)), o + V((0, rng.uniform(-0.5, 0.1), 0)), ln, 7, rng, 0.32)
        for p in pts:
            p.z = max(p.z, 0.03)
        r0 = rng.uniform(0.11, 0.22)
        tube(m, pts, taper(8, r0, 0.015), "bark_oak", sides=7, colfn=lambda f, th, co: mulc(C("#9c8a76"), 0.65 + 0.35 * f))
        if k % 2:
            i = rng.randint(3, 5)
            tube(m, path(pts[i], (o + rand_unit(rng) * 0.8).normalized(), 0.8, 4, rng, 0.25), taper(5, r0 * 0.45, 0.008), "bark_oak", sides=5, colfn=lambda f, th, co: C("#8c7a66"))
    for p in ((-0.7, 1.5), (0.5, 0.9), (0.9, 1.9), (-0.3, 2.2)):
        rock(m, rng, (0.26, 0.2, 0.22), (p[0], -0.45, p[1] - 0.1), 0.1, subdiv=2)
    pts = [V((0.05 * i, 0.2 + i * 0.75, 1.05 - 0.07 * i)) for i in range(8)]
    tube(m, pts, taper(8, 0.52, 0.34), "bark_oak", sides=14, colfn=lambda f, th, co: mixc(mulc(C("#a89c8e"), 0.6 + 0.4 * smooth01(co.z)), C("#64803a"), 0.8 * smooth01((co.z - 1.2) * 2.5 + noise.noise(co * 1.4))), cap1="broken", rng=rng)
    for i, a in ((4, 0.5), (5, 2.6), (6, 1.4)):
        o = V((math.cos(a), 0.4, math.sin(a))).normalized()
        tube(m, path(pts[i], o, 1.5, 5, rng, 0.15), taper(6, 0.18, 0.05), "bark_dead", sides=7, colfn=lambda f, th, co: C("#9a8e80"), cap1="broken", rng=rng)
    disc(m, (0, -1.0, 0.01), 1.35, C("#2c2118"), 18, 0.1, 2.0)  # the pit it left
    for k in range(7):
        a = math.pi + k * math.pi / 6
        R.lump(m, rng, V((math.cos(a) * 1.4, -1.0 + math.sin(a) * 1.2, 0)), UP, rng.uniform(0.18, 0.3), "detail", lambda co, n: mulc(C("#4a3828"), 0.7 + 0.5 * noise.noise(co * 7)), cuts=5, sink=0.35)
    greens(m, rng, [(1.7, 0.6, 0), (-1.7, 0.8, 0), (-0.9, 2.6, 0), (1.0, 3.8, 0), (0.2, 0.0, 2.6)])
    grass_foot(m, rng, [(-1.6, 0.2, 0), (1.6, 0.1, 0), (0.8, 2, 0), (-0.8, 4, 0)], 16, 0.4)
    return m


def gen_giant_cap(rng, v):
    """Mushrooms tall as a man: brown ones (v1), red with warts (v2), the glowing kind (v3)."""
    m = M()
    if v < 2:
        cap, spots = (("#4e3524", None), ("#5a2018", "#a89c84"))[v]
        for p, h, r in (((0, 0, 0), 1.9, 0.95), ((0.95, -0.45, 0), 1.15, 0.6), ((-0.85, -0.35, 0), 0.8, 0.45), ((0.35, -0.95, 0), 0.4, 0.26), ((-0.5, 0.7, 0), 1.3, 0.55)):
            mushroom(m, rng, p, h, r, cap, 0.12, spots=spots)
    else:
        for p, h, r in (((0, 0), 1.7, 0.6), ((0.75, -0.3), 1.05, 0.42), ((-0.65, -0.25), 0.75, 0.34), ((0.25, -0.7), 0.45, 0.22), ((-0.3, 0.6), 1.2, 0.4)):
            R.glowcap(m, rng, V((*p, -0.05)), h, r, UP + V((*p, 0)) * 0.3)
    for k in range(5):
        a = k * 1.25 + 0.4
        rock(m, rng, (0.24, 0.2, 0.15), (math.cos(a) * 1.1, math.sin(a) * 1.0, 0), 0.8, subdiv=2)
    greens(m, rng, fern_spots(rng, 3, 1.0, 1.3))
    grass_foot(m, rng, fern_spots(rng, 7, 0.4, 1.2), 14, 0.2)
    return m


def gen_giant_bones(rng, v):
    """Skeleton of something that no longer lives here: the rib cage (v1), the skull (v2)."""
    m = M()
    old = lambda f, th, co: mixc(mulc(C("#c4b89c"), 0.65 + 0.3 * noise.noise(co * 1.5)), C("#5c6e38"), 0.75 * smooth01(noise.noise(co * 1.1) * 1.8 + 0.1 - 0.15 * co.z))  # noqa: E731
    if v == 0:
        spine = [V((-3.4 + i * 0.68, 0.25 * math.sin(i * 0.6), 0.3 + 1.75 * math.sin(math.pi * min(1, (i + 0.6) / 10)) ** 0.8)) for i in range(11)]
        tube(m, spine, [0.1] + [0.16] * 8 + [0.12, 0.07], "bone", sides=9, colfn=old, rfn=lambda i, th: 1 + 0.12 * math.sin(th * 3))
        for a, b in zip(spine, spine[1:]):  # vertebrae
            for t in (0.2, 0.7):
                p = a.lerp(b, t)
                tube(m, [p + UP * 0.08, p + V((-0.07, 0, 0.42))], [0.07, 0.02], "bone", sides=5, colfn=old)
        for i in range(2, 9):
            p = spine[i]
            w = 1.25 * math.sin(math.pi * (0.2 + 0.62 * (i - 2) / 6))
            for sy in (-1, 1):
                end = 1.0 if (i, sy) not in ((4, -1), (7, 1), (3, 1)) else 0.5
                pts = [p + V((-0.25 * t, sy * w * math.sin(math.pi * 0.62 * t * end), -(p.z + 0.1) * (1 - math.cos(math.pi * 0.5 * t * end)))) for t in [q / 8 for q in range(9)]]
                tube(m, pts, taper(9, 0.1, 0.05), "bone", sides=7, colfn=old, cap1="flat" if end < 1 else None, cap_mat="bone")
        for x, y in ((3.2, -1.2), (-2.6, 1.6)):
            bone_stick(m, rng, (x, y, 0.1), (x + 1.2, y + 0.5, 0.12), 0.09)
        greens(m, rng, [(-1.5, 0.1, 0), (0.6, -0.2, 0), (1.8, 0.3, 0), (-2.8, -1, 0)])
        ivy(m, rng, (0.1, 0, 2.1), 0.8, 10)
    else:
        s = M()
        beast(s, rng, (0, 0, 0), 5.2, V((0, -1, 0)))
        s2 = M()
        L.antlers(s2, rng, (0, 0.3, 0.15), 0, 3.3)
        into(m, s, (0, 0.3, 0.42), rot(x=0.06, y=0.1))
        into(m, s2, (0, 0.3, 0.42), rot(x=0.06, y=0.1))
        for i, f in enumerate(m.faces):
            if f[3] == "bone":
                cols = tuple(mixc(mulc(c, 0.8), C("#5c6e38"), 0.7 * smooth01(noise.noise(m.verts[q] * 1.3) * 1.8 + 0.1)) for c, q in zip(f[2], f[0]))
                m.faces[i] = (f[0], f[1], cols, f[3], f[4])
        for k in range(4):
            bone_stick(m, rng, (0.9 + k * 0.1, 0.9 + k * 0.45, 0.12), (1.5 - k * 0.1, 1.1 + k * 0.45, 0.1), 0.07)
        greens(m, rng, [(-0.9, 0.2, 0), (0.8, -0.5, 0), (0.1, 1.1, 0)])
        ivy(m, rng, (0.1, 0.5, 0.9), 0.3, 6)
    for k in range(4):
        rock(m, rng, (0.35, 0.3, 0.2), (rng.uniform(-2, 2), rng.choice([-1, 1]) * rng.uniform(1.2, 1.7), 0), 0.8, subdiv=2)
    grass_foot(m, rng, fern_spots(rng, 14, 0.8, 2.4), 30, 0.4)
    return m


SETS = [
    ("rune_stone", gen_rune_stone, 4), ("rune_marker", gen_rune_marker, 3), ("rune_dial", gen_rune_dial, 1), ("rune_arch", gen_rune_arch, 2),
    ("rune_head", gen_rune_head, 2), ("rune_cairn", gen_rune_cairn, 2), ("rune_tree", gen_rune_tree, 1),
    ("old_cottage", gen_old_cottage, 3), ("old_chimney", gen_old_chimney, 1), ("old_shed", gen_old_shed, 1), ("old_cart", gen_old_cart, 2),
    ("old_boat", gen_old_boat, 2), ("old_tower", gen_old_tower, 1), ("old_grave", gen_old_grave, 3), ("old_shrine", gen_old_shrine, 2),
    ("old_idol", gen_old_idol, 2), ("old_scarecrow", gen_old_scarecrow, 1), ("old_gibbet", gen_old_gibbet, 1), ("old_walk", gen_old_walk, 2),
    ("old_stand", gen_old_stand, 1),
    ("camp_tent", gen_camp_tent, 3), ("camp_bedroll", gen_camp_bedroll, 2), ("camp_fire", gen_camp_fire, 2), ("camp_seat", gen_camp_seat, 2),
    ("camp_stuff", gen_camp_stuff, 3), ("camp_rack", gen_camp_rack, 2), ("camp_cage", gen_camp_cage, 1), ("camp_wall", gen_camp_wall, 2),
    ("camp_target", gen_camp_target, 1), ("camp_chop", gen_camp_chop, 1), ("camp_saw", gen_camp_saw, 1), ("camp_stack", gen_camp_stack, 1),
    ("camp_kiln", gen_camp_kiln, 1), ("camp_lamp", gen_camp_lamp, 1), ("camp_hives", gen_camp_hives, 1),
    ("giant_log", gen_giant_log, 2), ("giant_stump", gen_giant_stump, 2), ("giant_roots", gen_giant_roots, 1), ("giant_cap", gen_giant_cap, 3),
    ("giant_bones", gen_giant_bones, 2),
]


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = next((a[5:].split(",") for a in argv if a.startswith("only=")), None)
    if "textures" in argv or not os.path.exists(os.path.join(W.TEX_DIR, "canvas.png")):
        W.save_png(os.path.join(W.TEX_DIR, "canvas.png"), T.to_image_array(tex_canvas(np.random.default_rng(zlib.crc32(b"wildwood-canvas")))))
    sets = [s for s in SETS if only is None or any(s[0].startswith(o) for o in only)]
    W.catalogue = lambda: [("%s_%02d" % (n, v + 1), "structure", f, v) for n, f, c in sets for v in range(c)]
    W.build([s[0] for s in sets])
    for n, _, c in sets:
        for v in range(c):
            R.refresh("%s_%02d" % (n, v + 1))


if __name__ == "__main__":
    main()

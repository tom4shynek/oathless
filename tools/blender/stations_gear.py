"""The three stations where gear is made (Content Bible v2, chapter 7): the Weapon Station, the Armor Station and the
Arcane Station. Same parts, textures and folder as stations3d.py. Run headless:
  Blender -b --factory-startup --python tools/blender/stations_gear.py -- [only=arcane_station]"""
import math
import os
import random
import sys

import bmesh
from mathutils import Matrix, Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stations3d as S  # noqa: E402
from stations3d import (R, W, M, C, UP, X, Y, mixc, mulc, tube, smooth01, rand_unit, _bm_box, place, lathe, ball, blade, beam, post, iron, wooden,  # noqa: E402
                        hoop, bucket, hammer, candle, stone, strip, book, knife, moss_tufts, cord, loft, OAK, GREY, DARK, IRON, STEEL, BRASS)

HIDE = C("#7a5232")
flat = lambda c: (lambda f, th, co: c)  # noqa: E731


def shell(m, at, rings, mat, col, n=24, arc=(0.0, math.tau), inner=None):
    """Skin through oval rings (rx, ry, z, y offset); `arc` leaves a gap, `inner` colours its back."""
    at = Vector(at)
    if len(rings) > 2:  # rounder between them
        pad = [rings[0]] + list(rings) + [rings[-1]]
        curve = lambda a, b, c, d, t: tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - w) * t * t + (3 * q - p - 3 * r + w) * t ** 3) for p, q, r, w in zip(a, b, c, d))  # noqa: E731
        rings = [curve(*pad[i:i + 4], k / 3) for i in range(len(pad) - 3) for k in range(3)] + [rings[-1]]
    closed = arc[1] - arc[0] > math.tau - 1e-6
    for k, (c, back) in enumerate(((col, False),) + (((inner, True),) if inner else ())):
        bm = bmesh.new()
        rows = []
        for rx, ry, z, oy in rings:
            rx, ry = rx - 0.006 * back, ry - 0.006 * back
            rows.append([bm.verts.new((math.cos(a) * rx, math.sin(a) * ry + oy, z)) for a in [arc[0] + (arc[1] - arc[0]) * j / n for j in range(n if closed else n + 1)]])
        for a, b in zip(rows, rows[1:]):
            for j in range(n):
                q = (a[j], a[(j + 1) % len(a)], b[(j + 1) % len(b)], b[j])
                bm.faces.new(q[::-1] if back else q)
        bm.normal_update()
        place(m, bm, mat, at, col=c, uv=0.5, sharp=1.2)


def rivets(m, pts, r=0.007, col=BRASS, mat="metal_gold"):
    for p in pts:
        ball(m, Vector(p), r, col, mat, sub=1)


def sword(m, top, d, L=0.72, col=STEEL, grip="#4a3020", brass=BRASS):
    """A sword hanging by its guard: `top` is the pommel, d the way to its point."""
    top, d = Vector(top), Vector(d).normalized()
    g = top + d * 0.15
    tube(m, [top, g], [0.014, 0.013], "detail", sides=7, colfn=flat(C(grip)), cap0="flat")
    cord(m, top + d * 0.08, d, 0.014, 7, 0.004, "#8a6a44")
    ball(m, top, 0.022, brass, "metal_gold", sub=2)
    strip(m, [g - X * 0.085, g + X * 0.085], 0.013, "metal_gold", lambda p, n: brass, 0.014, side=UP)
    edge = lambda p, n: mulc(col, 0.85 + 0.35 * noise.noise(p * 24))  # noqa: E731
    strip(m, [g, g + d * L * 0.82], 0.026, "metal_iron", edge, 0.008, side=X)
    strip(m, [g + d * L * 0.82, g + d * L * 0.92], 0.018, "metal_iron", edge, 0.007, side=X)
    strip(m, [g + d * L * 0.92, g + d * L], 0.008, "metal_iron", edge, 0.005, side=X)
    strip(m, [g + d * 0.02, g + d * L * 0.7], 0.006, "metal_iron", lambda p, n: mulc(col, 0.45), 0.0095, side=X)


def ingots(m, at, n, col, mat, yaw=0.2):
    for k in range(n):
        place(m, _bm_box((0.07, 0.03, 0.02), 0.009, 1), mat, Vector(at) + Vector(((k % 2) * 0.03, (k % 3) * 0.068 if k < 3 else 0.034 + (k - 3) * 0.068, 0.02 + (k // 3) * 0.041)), (0, 0, yaw + 0.08 * k), iron(col))


def hanging(m, rng, x, y, z, half, front, back, tint):
    """A hide thrown over a rail along x: ragged at its ends, with soft folds."""
    seed, n = rng.uniform(0, 50), 12
    bm = bmesh.new()
    rows = []
    for j in range(23):
        t = j / 22
        down = -back + (front + back) * t  # below zero behind the rail
        row = []
        for i in range(n + 1):
            u = i / n * 2 - 1
            edge = 1 + 0.16 * noise.noise(Vector((seed + (3 if u > 0 else 0), down * 5, 0))) - 0.35 * smooth01((abs(t - 0.5) - 0.4) * 10)
            fall = abs(down) * (1 + 0.16 * noise.noise(Vector((u * 2.5, seed, 1 if down > 0 else 5))))
            out = min(1.0, abs(down) / 0.05)
            row.append(bm.verts.new((x + u * half * edge, y - (1 if down > 0 else -1) * 0.042 * out + 0.016 * math.sin(u * 6 + seed) * min(1.0, fall * 2.5), z - max(0.0, fall - 0.03))))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for i in range(n):
            bm.faces.new((a[i + 1], a[i], b[i], b[i + 1]))
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.007)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    place(m, bm, "suede", (0, 0, 0), col=lambda co, nn: mulc(C(tint), 0.8 + 0.45 * noise.noise(co * 6)), uv=0.8, sharp=1.0)


# ================================================================ stations

def weapon_station(rng):
    """The weaponsmith's bench: a rack of finished blades, a bow and a club, a great grindstone, a vice and the tools."""
    m = M()
    H, L, D = 0.86, 1.6, 0.68
    ox = 0.22
    for sx in (-1, 1):
        for sy in (-1, 1):
            beam(m, rng, (ox + sx * (L / 2 - 0.1), sy * (D / 2 - 0.09), 0), (ox + sx * (L / 2 - 0.1), sy * (D / 2 - 0.09), H - 0.07), 0.12, 0.12, Y, DARK)
        beam(m, rng, (ox + sx * (L / 2 - 0.1), -D / 2 + 0.1, 0.22), (ox + sx * (L / 2 - 0.1), D / 2 - 0.1, 0.22), 0.06, 0.09, tint=DARK)
    beam(m, rng, (ox - L / 2 + 0.06, 0, 0.27), (ox + L / 2 - 0.06, 0, 0.27), 0.42, 0.035, tint=GREY)
    beam(m, rng, (ox - L / 2 + 0.06, -D / 2 + 0.07, H - 0.12), (ox + L / 2 - 0.06, -D / 2 + 0.07, H - 0.12), 0.05, 0.13, tint=DARK)
    for k in range(4):
        y = (k - 1.5) * D / 4
        beam(m, rng, (ox - L / 2 + rng.uniform(-0.03, 0.03), y, H - 0.035), (ox + L / 2 + rng.uniform(-0.03, 0.03), y, H - 0.035), D / 4 - 0.004, 0.07, tint=["#a08464", OAK, "#94785a", "#a88c6c"][k])
    for sx in (-1, 1):  # iron corners
        for sy in (-1, 1):
            place(m, _bm_box((0.035, 0.035, 0.042), 0.006, 1), "metal_iron", (ox + sx * (L / 2 - 0.03), sy * (D / 2 - 0.03), H - 0.035), col=iron())
    # The rack behind.
    by = D / 2 + 0.03
    for sx in (-1, 1):
        post(m, rng, (ox + sx * (L / 2 - 0.02), by, 0), (ox + sx * (L / 2 - 0.02), by, 1.98), 0.052, mat="bark_oak")
    beam(m, rng, (ox - L / 2 - 0.1, by, 1.86), (ox + L / 2 + 0.1, by, 1.88), 0.1, 0.1, tint=DARK)
    beam(m, rng, (ox - L / 2, by - 0.01, 1.2), (ox + L / 2, by - 0.01, 1.2), 0.05, 0.09, tint=DARK)
    for k in range(6):  # boards at the back
        x = ox - L / 2 + 0.16 + k * 0.256
        beam(m, rng, (x, by + 0.045, H - 0.05), (x, by + 0.045, 1.8 + rng.uniform(-0.05, 0.02)), 0.245, 0.026, Y, [GREY, OAK, "#94785a"][k % 3])
    front = by - 0.065
    for x, ln, col, br in ((ox - 0.58, 0.72, STEEL, BRASS), (ox - 0.36, 0.64, C("#a4603a"), C("#8a6a3c"))):
        sword(m, (x, front, 1.77), -UP, ln, col, brass=br)
        for s in (-1, 1):
            tube(m, [Vector((x + s * 0.035, front + 0.05, 1.585)), Vector((x + s * 0.035, front - 0.03, 1.6))], [0.008, 0.007], "metal_iron", sides=6, colfn=flat(IRON), cap1="flat", cap_mat="metal_iron")
    # A bow, without its string yet, and a studded club.
    bow = [Vector((ox + 0.0 + 0.16 * math.sin(math.pi * t) - 0.04 * math.cos(math.pi * 4 * t) * (1 if 0.1 < t < 0.9 else -0.6), front + 0.015, 0.98 + 0.84 * t)) for t in [k / 14 for k in range(15)]]
    tube(m, bow, [0.006 + 0.0115 * math.sin(math.pi * k / 14) ** 0.6 for k in range(15)], "bark_dead", sides=8, colfn=lambda f, th, co: mulc(C("#b08458"), 0.9 + 0.2 * math.sin(f * 40)))
    cord(m, bow[7], (bow[8] - bow[6]), 0.0185, 8, 0.005, "#5a3a24")
    c = Vector((ox + 0.42, front - 0.01, 1.78))
    tube(m, [c, c - UP * 0.3, c - UP * 0.46, c - UP * 0.64, c - UP * 0.74], [0.018, 0.02, 0.042, 0.064, 0.045], "bark_oak", sides=11, colfn=flat(C("#b09678")), cap0="flat", cap1="flat")
    for z in (0.47, 0.63):
        hoop(m, c - UP * z, 0.047 if z < 0.5 else 0.063, 0.03, 14)
    for k in range(8):
        a = k * math.tau / 8
        d = Vector((math.cos(a), math.sin(a), 0))
        tube(m, [c - UP * 0.56 + d * 0.05, c - UP * 0.56 + d * 0.093], [0.013, 0.002], "metal_iron", sides=5, colfn=flat(STEEL))
    tube(m, [c + UP * 0.03, c + Vector((0.0, 0.05, 0.05))], [0.006, 0.006], "metal_iron", sides=5, colfn=flat(IRON))
    # Three shafts and a spearhead waiting in the corner.
    for k in range(3):
        a = Vector((ox + 0.62 + k * 0.045, front - 0.05 + k * 0.02, H))
        b = Vector((ox + 0.6 + k * 0.075, front + 0.02, 1.78 - k * 0.12))
        tube(m, [a, b], [0.011, 0.01], "bark_dead", sides=6, colfn=flat(C("#c8a878")), cap1="flat")
        strip(m, [b, b + UP * 0.03, b + UP * 0.1], 0.016, "metal_iron", lambda p, n: STEEL, 0.006, side=X)
    # On the bench: a sword being fitted, a vice, hammers, files, stones, ingots.
    top = H
    bar = Vector((ox - 0.1, -0.1, top + 0.034))
    for x in (-0.16, 0.2):
        beam(m, rng, (bar.x + x, bar.y - 0.07, top + 0.012), (bar.x + x, bar.y + 0.07, top + 0.012), 0.05, 0.024, tint="#c8a878")
    strip(m, [bar - X * 0.28, bar + X * 0.28], 0.029, "metal_iron", lambda p, n: mulc(STEEL, 0.9 + 0.35 * noise.noise(p * 30)), 0.01, )
    strip(m, [bar + X * 0.28, bar + X * 0.36], 0.013, "metal_iron", lambda p, n: STEEL, 0.008)
    strip(m, [bar - X * 0.42, bar - X * 0.28], 0.009, "metal_iron", lambda p, n: IRON, 0.008)
    strip(m, [bar - X * 0.2, bar + X * 0.2], 0.007, "metal_iron", lambda p, n: mulc(STEEL, 0.4), 0.0118)
    v = Vector((ox + 0.6, -D / 2 - 0.005, H + 0.02))  # vice
    for dy, t in ((0.02, 0.035), (-0.07, 0.03)):
        place(m, _bm_box((0.075, t * 0.5, 0.085), 0.008, 1), "metal_iron", v + Vector((0, dy, 0)), col=iron(C("#4a4c52")))
    tube(m, [v + Vector((0, 0.04, -0.05)), v + Vector((0, -0.16, -0.05))], [0.016, 0.016], "metal_iron", sides=8, colfn=flat(STEEL), cap1="flat", cap_mat="metal_iron")
    tube(m, [v + Vector((-0.075, -0.15, -0.03)), v + Vector((0.075, -0.15, -0.07))], [0.007, 0.007], "metal_iron", sides=6, colfn=flat(IRON), cap0="flat", cap1="flat", cap_mat="metal_iron")
    hammer(m, rng, (ox + 0.34, -0.25, top + 0.03), (0.35, 1, 0), L=0.33)
    hammer(m, rng, (ox - 0.7, -0.22, top + 0.03), (0.9, 0.5, 0), L=0.27, head=(0.034, 0.04, 0.026))
    for k in range(3):  # files in a row
        a = Vector((ox + 0.46 + k * 0.05, 0.06, top + 0.012))
        tube(m, [a, a + Y * 0.09], [0.012, 0.01], "bark_dead", sides=6, colfn=flat(C("#b48c5c")), cap0="flat")
        strip(m, [a + Y * 0.09, a + Y * 0.24], 0.009, "metal_iron", lambda p, n: mulc(STEEL, 0.7), 0.006)
    ingots(m, (ox - 0.68, 0.06, top), 5, C("#70747c"), "metal_iron")
    ingots(m, (ox + 0.22, 0.14, top), 3, C("#b0663c"), "metal_copper", -0.3)
    # Below: a bundle of hardwood, a basket of scrap.
    for k in range(6):
        post(m, rng, (ox + 0.12 + (k % 3) * 0.1 + (0.05 if k > 2 else 0), -0.18, 0.335 + (k // 3) * 0.085), (ox + 0.14 + (k % 3) * 0.1 + (0.05 if k > 2 else 0), 0.2, 0.335 + (k // 3) * 0.085), 0.042, mat="bark_oak", tint="#d0c0a8", sides=8)
    bucket(m, rng, (ox - 0.42, 0, 0.29), 0.14, 0.2, fill="")
    for k in range(5):
        a = k * 1.3
        sc = Vector((ox - 0.42 + math.cos(a) * 0.05, math.sin(a) * 0.05, 0.36))
        strip(m, [sc, sc + Vector((math.cos(a) * 0.09, math.sin(a) * 0.09, 0.24))], 0.014, "metal_iron", lambda p, n: mulc(IRON, 1.4), 0.005)
    # The grindstone on its own trestle, its foot in a trough.
    g = Vector((-0.98, -0.06, 0.62))
    for sy in (-1, 1):
        for sx in (-1, 1):
            beam(m, rng, (g.x + sx * 0.27, g.y + sy * 0.15, 0), (g.x + sx * 0.05, g.y + sy * 0.11, g.z + 0.02), 0.06, 0.07, Y, DARK)
        beam(m, rng, (g.x - 0.22, g.y + sy * 0.145, 0.16), (g.x + 0.22, g.y + sy * 0.145, 0.16), 0.04, 0.07, tint=DARK)
        place(m, _bm_box((0.05, 0.035, 0.045), 0.008, 1), "metal_iron", g + Y * sy * 0.11, col=iron())
    grit = lambda co, n: mulc(C("#a39c8e"), 0.78 + 0.25 * abs(n.y) + 0.4 * noise.noise(co * 15))  # noqa: E731
    lathe(m, g - Y * 0.052, [(0, 0), (0.06, 0), (0.07, 0.008), (0.3, 0.004), (0.318, 0.02), (0.314, 0.052), (0.318, 0.084), (0.3, 0.1), (0.07, 0.096), (0.06, 0.104), (0, 0.104)], grit, "granite", n=30, axis=Y, bump=0.03, seed=3)
    tube(m, [g - Y * 0.23, g + Y * 0.18], [0.017, 0.017], "metal_iron", sides=8, colfn=flat(STEEL), cap1="flat", cap_mat="metal_iron")
    tube(m, [g - Y * 0.23, g - Y * 0.235 + Vector((0.1, 0, 0.11)), g - Y * 0.25 + Vector((0.11, 0, 0.12)), g - Y * 0.35 + Vector((0.11, 0, 0.12))], [0.016, 0.014, 0.017, 0.019], "metal_iron", sides=8, colfn=lambda f, th, co: IRON if f < 0.6 else C("#a88458"), cap1="flat")
    for sy in (-1, 1):  # trough
        beam(m, rng, (g.x - 0.25, g.y + sy * 0.085, 0.3), (g.x + 0.25, g.y + sy * 0.085, 0.3), 0.02, 0.13, tint=GREY)
    for sx in (-1, 1):
        beam(m, rng, (g.x + sx * 0.25, g.y - 0.09, 0.3), (g.x + sx * 0.25, g.y + 0.09, 0.3), 0.02, 0.13, tint=GREY)
    beam(m, rng, (g.x - 0.25, g.y, 0.245), (g.x + 0.25, g.y, 0.245), 0.17, 0.02, tint=DARK)
    place(m, _bm_box((0.24, 0.075, 0.002), 0), "gloss_water", (g.x, g.y, 0.33), col=lambda co, n: C("#1c2a2a"))
    candle(m, (ox + 0.72, 0.2, top), 0.11)
    candle(m, (ox + 0.66, 0.26, top), 0.07)
    moss_tufts(m, rng, [(ox + L / 2, 0.36, 0), (-0.7, 0.25, 0), (-1.25, -0.2, 0)], 4)
    return m


def breastplate(m, at, s=1.0):
    """An iron breast and back with a raised rib, on straps."""
    worn = lambda co, n: mulc(C("#777a82"), 0.75 + 0.3 * max(0, n.z) + 0.45 * noise.noise(co * 9))  # noqa: E731
    prof = [(0.15, 0.112, 0.0, 0), (0.158, 0.12, 0.06, 0), (0.172, 0.138, 0.18, -0.006), (0.185, 0.148, 0.28, -0.008), (0.178, 0.136, 0.37, 0), (0.135, 0.108, 0.43, 0.004)]
    prof = [(a * s, b * s, z * s, y * s) for a, b, z, y in prof]
    shell(m, at, prof, "metal_iron", worn, 26)
    at = Vector(at)
    rib = [at + Vector((0, -b - 0.004 + y, z)) for a, b, z, y in prof]
    strip(m, rib, 0.012, "metal_gold", lambda p, n: BRASS, 0.01, side=X)
    for z, k in ((0.012, 0), (0.1, 1)):
        a, b = (0.157 + 0.008 * k) * s, (0.12 + 0.008 * k) * s
        strip(m, [at + Vector((math.cos(t) * a, math.sin(t) * b, z * s)) for t in [math.tau * j / 26 for j in range(27)]], 0.015, "detail" if k else "metal_gold", (lambda p, n: C("#4c3220")) if k else (lambda p, n: BRASS), 0.006, side=UP)
    for j in range(10):
        t = math.tau * j / 10 + 0.3
        rivets(m, [at + Vector((math.cos(t) * 0.19 * s, math.sin(t) * 0.15 * s, 0.31 * s))], 0.007)
    for sx in (-1, 1):  # shoulder straps and plates
        strip(m, [at + Vector((sx * 0.1, y, z)) * s for y, z in ((-0.105, 0.4), (-0.07, 0.47), (0.0, 0.495), (0.07, 0.47), (0.1, 0.4))], 0.022, "detail", lambda p, n: C("#5a3a24"), 0.007, side=X)
        for j in range(3):
            c = at + Vector((sx * (0.135 + 0.014 * j), 0, 0.375 - 0.055 * j)) * s
            bm = bmesh.new()
            rows = [[bm.verts.new((sx * math.cos(u) * r * 0.9, math.sin(u) * r * 1.15, z)) for u in [-1.75 + 3.5 * q / 10 for q in range(11)]] for r, z in ((0.045, 0.055), (0.085, 0.035), (0.1, -0.02), (0.097, -0.045))]
            for a, b in zip(rows, rows[1:]):
                for q in range(10):
                    bm.faces.new((a[q], a[q + 1], b[q + 1], b[q]) if sx < 0 else (a[q + 1], a[q], b[q], b[q + 1]))
            bm.normal_update()
            place(m, bm, "metal_iron", c, col=worn, uv=0.5, sharp=1.0)


def helmet(m, at, yaw=0.0, s=1.0):
    worn = lambda co, n: mulc(C("#777a82"), 0.75 + 0.3 * max(0, n.z) + 0.4 * noise.noise(co * 10))  # noqa: E731
    at = Vector(at)
    lathe(m, at, [(0.108 * s, 0), (0.114 * s, 0.05 * s), (0.11 * s, 0.11 * s), (0.085 * s, 0.17 * s), (0.04 * s, 0.205 * s), (0, 0.215 * s)], worn, "metal_iron", n=22)
    hoop(m, at + UP * 0.015 * s, 0.11 * s, 0.028 * s, 22, BRASS, thick=0.006, mat="metal_gold")
    d = Vector((math.sin(yaw), -math.cos(yaw), 0))
    q = Vector((d.y, -d.x, 0))
    strip(m, [at + (d * 0.117 * math.cos(t) + UP * (0.03 + 0.19 * math.sin(t))) * s for t in [math.pi * k / 12 for k in range(13)]], 0.011, "metal_gold", lambda p, n: BRASS, 0.009, side=q)
    strip(m, [at + d * 0.119 * s + UP * 0.02 * s, at + d * 0.126 * s - UP * 0.07 * s], 0.014, "metal_iron", lambda p, n: STEEL, 0.008, side=q)
    for sx in (-1, 1):
        e = (d * 0.35 + q * sx).normalized()
        strip(m, [at + e * 0.112 * s + UP * 0.01, at + e * 0.11 * s - UP * 0.06 * s, at + e * 0.095 * s - UP * 0.11 * s], 0.035 * s, "metal_iron", worn, 0.006, side=e.cross(UP))


def armor_station(rng):
    """The armourer's corner: a stand wearing a breastplate, a bench with a helmet on its stake, leather on a rail."""
    m = M()
    H, L, D = 0.84, 1.45, 0.66
    ox = 0.4
    for sx in (-1, 1):  # trestle legs
        for sy in (-1, 1):
            beam(m, rng, (ox + sx * (L / 2 - 0.1), sy * (D / 2 - 0.03), 0), (ox + sx * (L / 2 - 0.17), sy * (D / 2 - 0.14), H - 0.06), 0.09, 0.1, Y, DARK)
        beam(m, rng, (ox + sx * (L / 2 - 0.15), -D / 2 + 0.03, H - 0.1), (ox + sx * (L / 2 - 0.15), D / 2 - 0.03, H - 0.1), 0.08, 0.08, tint=DARK)
    beam(m, rng, (ox - L / 2 + 0.1, 0, 0.3), (ox + L / 2 - 0.1, 0, 0.3), 0.36, 0.035, tint=GREY)
    for k in range(3):
        y = (k - 1) * D / 3
        beam(m, rng, (ox - L / 2 + rng.uniform(-0.03, 0.03), y, H - 0.03), (ox + L / 2 + rng.uniform(-0.03, 0.03), y, H - 0.03), D / 3 - 0.004, 0.062, tint=[OAK, "#94785a", "#a88c6c"][k])
    top = H + 0.001
    # The rail with hides, straps and a shield behind.
    by = D / 2 + 0.04
    for x in (ox - L / 2 + 0.02, ox + L / 2 - 0.02):
        post(m, rng, (x, by, 0), (x + 0.01, by, 1.9), 0.046, mat="bark_oak")
    post(m, rng, (ox - L / 2 - 0.12, by, 1.8), (ox + L / 2 + 0.12, by, 1.83), 0.036, sides=8)
    for k, (x, w, ln, tint) in enumerate(((ox - 0.46, 0.2, 0.72, "#86705c"), (ox - 0.07, 0.17, 0.6, "#6e5440"))):
        hanging(m, rng, x, by, 1.868, w, ln, ln * 0.6, tint)
    for k in range(4):  # belts
        x = ox + 0.2 + k * 0.05
        strip(m, [Vector((x, by - 0.045, 1.84)), Vector((x, by - 0.05, 1.5 - 0.07 * (k % 3)))], 0.017, "detail", lambda p, n, k=k: mulc(C(["#5a3a24", "#6c4a2c", "#3e2a1c", "#7a5634"][k]), 0.9 + 0.4 * noise.noise(p * 18)), 0.006, side=X)
        place(m, _bm_box((0.022, 0.006, 0.017), 0.004, 1), "metal_gold", (x, by - 0.052, 1.49 - 0.07 * (k % 3)), col=lambda co, n: BRASS)
    sh = Vector((ox + 0.53, by - 0.075, 1.5))  # a round shield
    lathe(m, sh, [(0, 0.045), (0.06, 0.04), (0.14, 0.022), (0.2, 0.0), (0.2, -0.012), (0, -0.012)], wooden("#8c6a4a"), "timber", n=24, axis=-Y)
    hoop(m, sh, 0.197, 0.03, 24, axis=Y, thick=0.01)
    lathe(m, sh, [(0.07, 0.036), (0.06, 0.06), (0.03, 0.08), (0, 0.085)], iron(C("#74767e")), "metal_iron", n=16, axis=-Y)
    rivets(m, [sh + Vector((math.cos(a) * 0.17, -0.016, math.sin(a) * 0.17)) for a in [k * math.tau / 8 for k in range(8)]], 0.009, STEEL, "metal_iron")
    # The stand in front of the left end.
    d = Vector((-0.72, 0.02, 0))
    for k in range(4):
        a = k * math.tau / 4 + 0.5
        beam(m, rng, d + UP * 0.05, d + Vector((math.cos(a) * 0.3, math.sin(a) * 0.3, 0.035)), 0.07, 0.07, tint=DARK)
    post(m, rng, d, d + UP * 1.62, 0.038, sides=9)
    tor = lambda co, n: mulc(C("#c0a884"), 0.75 + 0.25 * max(0, n.z) + 0.2 * noise.noise(Vector((co.x * 14, co.y * 14, co.z * 3))))  # noqa: E731
    shell(m, d + UP * 0.86, [(0.02, 0.02, -0.02, 0), (0.13, 0.095, 0.0, 0), (0.135, 0.1, 0.12, 0), (0.16, 0.12, 0.38, 0), (0.17, 0.1, 0.5, 0), (0.1, 0.07, 0.57, 0), (0.045, 0.045, 0.6, 0), (0.04, 0.04, 0.68, 0)], "timber", tor, 18)
    shell(m, d + UP * 0.76, [(0.215, 0.165, -0.08, 0), (0.185, 0.145, 0.03, 0), (0.15, 0.112, 0.17, 0)], "suede", lambda co, n: mulc(C("#64503e"), 0.85 + 0.35 * math.sin(math.atan2(co.y, co.x - d.x) * 16) * 0.5), 34, inner=lambda co, n: C("#2c1c12"))
    breastplate(m, d + UP * 0.93)
    helmet(m, d + UP * 1.6, 0.0, 0.98)
    # On the bench: a helmet on a stake, rivets, shears, a glove, pattern leather, hammer.
    stake = Vector((ox + 0.44, -0.02, top))
    place(m, _bm_box((0.1, 0.1, 0.06), 0.01, 1), "timber", stake + UP * 0.06, col=wooden("#8c7458"))
    tube(m, [stake + UP * 0.1, stake + UP * 0.25], [0.02, 0.016], "metal_iron", sides=8, colfn=flat(IRON))
    helmet(m, stake + UP * 0.2, 0.25, 1.0)
    piece = Vector((ox - 0.16, -0.1, top + 0.006))
    strip(m, [piece - X * 0.2, piece - X * 0.1 + Y * 0.005, piece + X * 0.1, piece + X * 0.19], 0.115, "suede", lambda p, n: mulc(C("#94806a"), 0.9 + 0.4 * noise.noise(p * 8)), 0.007)
    strip(m, [piece + Vector((-0.16, -0.06, 0.006)), piece + Vector((0.0, -0.085, 0.006)), piece + Vector((0.15, -0.05, 0.006))], 0.002, "detail", lambda p, n: C("#3c2616"), 0.002)
    tube(m, [Vector((ox - 0.6, 0.16, top + 0.045)), Vector((ox - 0.22, 0.2, top + 0.045))], [0.045, 0.045], "suede", sides=12, colfn=flat(C("#74604c")), cap0="flat", cap1="flat")
    for t in (0.2, 0.75):
        cord(m, Vector((ox - 0.6, 0.16, top + 0.045)).lerp(Vector((ox - 0.22, 0.2, top + 0.045)), t), X + Y * 0.1, 0.047, 3, 0.005)
    hammer(m, rng, (ox - 0.02, -0.27, top + 0.028), (1, 0.28, 0), L=0.28, head=(0.036, 0.038, 0.028))
    knife(m, (ox - 0.52, -0.24, top + 0.008), (1, 0.25, 0), 0.22)
    lathe(m, (ox + 0.16, 0.12, top), [(0, 0), (0.04, 0), (0.07, 0.035), (0.078, 0.05), (0.07, 0.05), (0.045, 0.02), (0, 0.02)], wooden("#a07c54"), "timber", n=14)
    for _ in range(14):
        a, r = rng.uniform(0, 6.28), rng.uniform(0, 0.05)
        ball(m, (ox + 0.16 + math.cos(a) * r, 0.12 + math.sin(a) * r, top + 0.035 + rng.uniform(0, 0.01)), 0.009, BRASS, "metal_gold", sub=1)
    gl = Vector((ox + 0.2, -0.16, top + 0.012))  # a gauntlet half done
    tube(m, [gl + X * 0.0, gl + X * 0.1 + UP * 0.02, gl + X * 0.16 + UP * 0.018], [0.052, 0.036, 0.038], "metal_iron", sides=12, colfn=lambda f, th, co: mulc(C("#777a82"), 0.85 + 0.4 * noise.noise(co * 20)), cap1="flat")
    for k in range(4):
        b = gl + Vector((0.16, -0.027 + k * 0.018, 0.02))
        tube(m, [b, b + Vector((0.045, 0.003 * (k - 1.5), 0.006)), b + Vector((0.085, 0.004 * (k - 1.5), -0.012))], [0.0105, 0.01, 0.007], "metal_iron", sides=6, colfn=flat(C("#6a6d75")), cap1="flat", cap_mat="metal_iron")
    ingots(m, (ox - 0.5, -0.1, 0.318), 5, C("#70747c"), "metal_iron")
    for k in range(3):  # folded hides below
        place(m, _bm_box((0.17, 0.13, 0.028), 0.018, 2), "suede", (ox + 0.2, 0, 0.35 + k * 0.056), (0, 0, 0.12 * (k - 1)), lambda co, n, k=k: mulc(C(["#74604c", "#94806a", "#5c4636"][k]), 0.85 + 0.3 * noise.noise(co * 9)))
    candle(m, (ox + 0.64, 0.2, top), 0.1)
    moss_tufts(m, rng, [(ox + L / 2, 0.38, 0), (-0.95, 0.25, 0), (-0.5, -0.3, 0)], 4)
    return m


def sign(m, rng, origin, right, up, n, size, w):
    """An invented sign like resources3d.glyph, but shining warm."""
    lines = [((0, -1), (0, 1))]
    for _ in range(3):
        y, x = rng.choice([-0.7, -0.2, 0.3, 0.8]), rng.choice([-0.6, 0.6])
        lines.append(((0, y), (x, y + rng.choice([-0.45, 0.45]))))
    for a, b in lines:
        pa, pb = [origin + (right * p[0] + up * p[1]) * size for p in (a, b)]
        strip(m, [pa + n * 0.004, pb + n * 0.004], w * 2.2, "detail", lambda p, q: C("#241c14"), 0.004, side=(pb - pa).cross(n).normalized())
        strip(m, [pa + n * 0.008, pb + n * 0.008], w, "glow_gold", lambda p, q: C("#e89a3c"), 0.004, side=(pb - pa).cross(n).normalized())


def arcane_station(rng):
    """An altar of the old forest: a stone bowl, empty, held by roots, between three standing stones with warm signs."""
    m = M()
    rock = W.rock_colour(rng, 0.45, tint="#b8bab0")
    for r, z, n, h in ((0.84, 0.05, 13, 0.075), (0.62, 0.17, 10, 0.07)):  # two round steps
        for k in range(n):
            a = (k + 0.5 * (n == 10)) * math.tau / n
            w = math.pi * r / n
            stone(m, rng, (math.cos(a) * r, math.sin(a) * r, z), (0.17, w * 0.97, h), a, rock, tilt=0.04)
    lathe(m, (0, 0, 0.0), [(0, 0.2), (0.5, 0.2), (0.6, 0.1)], rock, "granite", n=20)
    # The altar: a waisted block of three courses under a round table.
    lathe(m, (0, 0, 0.2), [(0.36, 0), (0.37, 0.05), (0.3, 0.09), (0.265, 0.2), (0.265, 0.36), (0.3, 0.46), (0.4, 0.52), (0.4, 0.54)], rock, "granite", n=18, bump=0.05, seed=2)
    lathe(m, (0, 0, 0.74), [(0, 0), (0.46, 0), (0.52, 0.025), (0.53, 0.09), (0.505, 0.11), (0.47, 0.104), (0.27, 0.104)], rock, "granite", n=34, bump=0.018, seed=4)
    top = 0.844
    lathe(m, (0, 0, top), [(0.27, 0), (0.275, 0.05), (0.255, 0.07), (0.235, 0.062), (0.19, 0.0), (0.1, -0.045), (0, -0.055)], lambda co, n: mixc(mulc(C("#94907e"), 0.8 + 0.35 * noise.noise(co * 12)), C("#c87c34"), 0.45 * smooth01((0.16 - math.hypot(co.x, co.y)) * 9)), "granite", n=30)
    for r, w in ((0.06, 0.0035), (0.13, 0.0035)):  # nothing in the bowl but light
        z = top - 0.05 if r < 0.1 else top - 0.028
        strip(m, [Vector((math.cos(a) * r, math.sin(a) * r, z + 0.004)) for a in [k * math.tau / 30 for k in range(31)]], w, "glow_gold", lambda p, n: C("#e89a3c"), 0.003)
    for k in range(6):
        a = k * math.tau / 6
        d = Vector((math.cos(a), math.sin(a), 0))
        strip(m, [d * 0.065 + UP * (top - 0.047), d * 0.125 + UP * (top - 0.028)], 0.003, "glow_gold", lambda p, n: C("#e89a3c"), 0.003)
    strip(m, [Vector((math.cos(a) * 0.485, math.sin(a) * 0.485, top + 0.003)) for a in [k * math.tau / 44 for k in range(45)]], 0.004, "glow_gold", lambda p, n: C("#d8862c"), 0.002)
    for k in range(9):
        a = -math.pi / 2 + (k - 4) * 0.36
        d = Vector((math.cos(a), math.sin(a), 0))
        sign(m, rng, d * 0.375 + UP * (top - 0.001), Vector((-d.y, d.x, 0)), d, UP, 0.047, 0.0045)
    # Standing stones behind: a tall one and two that lean to it.
    for x, y, h, w, lean, yaw in ((0.0, 0.83, 2.0, 0.27, 0.0, 0.0), (-0.78, 0.56, 1.5, 0.22, 0.07, 0.62), (0.78, 0.56, 1.36, 0.22, -0.08, -0.62)):
        bm = _bm_box((w, 0.125, h / 2), 0.05, 2)
        bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > h * 0.5], cuts=5)
        for v in bm.verts:
            t = max(0.0, v.co.z / h + 0.5)
            f = 1.0 - 0.34 * t ** 2.2
            v.co.x *= f * (1 + 0.13 * noise.noise(Vector((v.co.z * 2.6, x * 7, v.co.x * 2))))
            v.co.y *= f
            v.co.y += 0.03 * noise.noise(Vector((v.co.x * 5, v.co.z * 3, x * 5)))
            if t > 0.9:
                v.co.z -= 0.22 * abs(v.co.x + 0.1 * (1 if x >= 0 else -1))
        bm.normal_update()
        place(m, bm, "granite", (x, y, h / 2 - 0.08), (0, lean, yaw), rock, uv=0.8, sharp=0.75)
        rot = Matrix.Rotation(yaw, 3, "Z") @ Matrix.Rotation(lean, 3, "Y")
        for k in range(4 if h > 1.8 else 3):
            p = Vector((x, y, h / 2 - 0.08)) + rot @ Vector((0, -0.128 * (1 - 0.34 * ((h * 0.28 + k * 0.25) / h + 0.2) ** 2.2) - 0.008, h * (0.5 if h > 1.8 else 0.42) - 0.4 - k * 0.24 + 0.1))
            sign(m, rng, p, rot @ X, rot @ UP, rot @ -Y, 0.075 if h > 1.8 else 0.06, 0.0065)
    # Roots: round the altar, up to the bowl like fingers, over the stones.
    bark = lambda f, th, co: mulc(C("#94806a"), 0.6 + 0.5 * min(1, max(0, co.z / 0.8)))  # noqa: E731
    for k in range(6):
        a0 = k * math.tau / 6 + 0.26
        pts, rad = [], []
        for j in range(10):
            t = j / 9
            a = a0 + 1.15 * t + 0.1 * math.sin(t * 9 + k)
            r = 1.02 * (1 - t) ** 2.4 + 0.33 + 0.2 * smooth01((t - 0.45) * 3.0) - 0.22 * smooth01((t - 0.86) * 7)
            pts.append(Vector((math.cos(a) * r, math.sin(a) * r, 0.02 + 0.1 * math.sin(t * 3.2) * (1 - t) + 0.93 * smooth01(t * 1.05) ** 1.3)))
            rad.append(0.052 * (1 - 0.72 * t))
        tube(m, pts, [0.012, 0.036] + rad[2:], "bark_oak", sides=8, colfn=bark, rng=rng)
        b = pts[3]
        o = Vector((math.cos(a0 + 2.0), math.sin(a0 + 2.0), 0))
        tube(m, [pts[3], b + o * 0.12 - UP * 0.04, b + o * 0.3 - UP * max(0.0, b.z - 0.02)], [0.032, 0.022, 0.006], "bark_oak", sides=7, colfn=bark)
        for j in (6, 8):
            for _ in range(2):
                blade(m, pts[j], rand_unit(rng) + UP * 0.3, UP, rng.uniform(0.08, 0.12), 0.07, "broad", C("#5c6c34"), C("#a89440"), bend=0.5)
    for s in (-1, 1):  # two old roots that join the stones
        pts = [Vector((s * 1.02, 0.5, 0.0)), Vector((s * 0.98, 0.42, 0.5)), Vector((s * 0.84, 0.43, 1.02)), Vector((s * 0.62, 0.62, 1.42)), Vector((s * 0.36, 0.72, 1.62)), Vector((s * 0.16, 0.7, 1.76)), Vector((-s * 0.06, 0.74, 1.86 + 0.05 * s))]
        tube(m, pts, [0.06, 0.05, 0.043, 0.036, 0.03, 0.022, 0.006], "bark_oak", sides=9, colfn=bark, rng=rng)
        for j in (2, 3, 4, 5):
            for _ in range(4):
                blade(m, pts[j] - UP * 0.01, rand_unit(rng) - UP * 0.5, -Y, rng.uniform(0.1, 0.17), 0.09, "broad", C("#54662e"), C("#b09a44"), bend=0.4)
    # Offerings and small lights.
    for k, (a, r) in enumerate(((-2.25, 0.7), (-2.1, 0.78), (-0.95, 0.72), (-0.82, 0.8), (3.0, 0.72))):
        candle(m, (math.cos(a) * r, math.sin(a) * r, 0.125 if r > 0.72 else 0.235), (0.14, 0.08, 0.11, 0.07, 0.1)[k], 0.021)
    R.glowcap(m, rng, Vector((0.98, -0.28, -0.01)), 0.17, 0.06, UP + X * 0.2)
    R.glowcap(m, rng, Vector((1.05, -0.2, -0.01)), 0.11, 0.04, UP + X * 0.5)
    R.glowcap(m, rng, Vector((-1.0, -0.12, -0.01)), 0.14, 0.05, UP - X * 0.3)
    book(m, rng, (-0.36, -0.14, top + 0.0), -0.6, 0.62)
    moss_tufts(m, rng, [(0.9, -0.45, 0), (-0.86, -0.5, 0), (0.0, -0.98, 0), (0.45, 0.95, 0), (-0.45, 0.95, 0)], 5)
    return m


if __name__ == "__main__":
    S.STATIONS = [weapon_station, armor_station, arcane_station]
    S.main()

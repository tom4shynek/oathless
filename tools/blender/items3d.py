"""The 30 raw materials of the forest (Content Bible, chapter 2) as they lie on the ground and, photographed by
tools/render/item_icons.gd, as they look in the inventory. Run headless:
  Blender -b --factory-startup --python tools/blender/items3d.py -- [only=feather,raw_meat]
-> assets/source_models/items/<item id>.gltf. Shares leaves, rocks and materials with resources3d.py;
the lumps of ore are made there, the stone in tools3d.py."""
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
import resources3d as R  # noqa: E402
import tools3d as T3  # noqa: E402
import wildwood as W  # noqa: E402
import wildwood_tex as T  # noqa: E402
from resources3d import around, ball, blade, crystal, glyph  # noqa: E402
from wildwood import M, C, UP, mixc, mulc, tube, path, rand_unit, box_uv, smooth01  # noqa: E402

OUT = os.path.join(W.PROJECT, "assets", "source_models", "items")
X, Y = Vector((1, 0, 0)), Vector((0, 1, 0))
W.MATERIALS["fur"] = ("cr_fur", False)
R.OWN.update({
    "gloss_resin": ("detail", False, 0.0, 0.12, "#a03c04", 0.16),
    "gloss_meat": ("detail", False, 0.0, 0.55, None, 0),
    "gloss_silk": ("detail", False, 0.0, 0.35, "#c8ccd8", 0.06),
    "gloss_sac": ("detail", False, 0.0, 0.2, "#4a8c10", 0.1),
    "glow_venom": ("detail", False, 0.0, 0.3, "#8cd820", 0.9),
    "glow_essence": ("detail", False, 0.0, 0.4, "#8420d0", 0.35),
    "glow_violet": ("detail", False, 0.0, 0.4, "#6420e8", 0.9),
    "glow_green": ("detail", False, 0.0, 0.12, "#10903c", 0.18),
    "glow_amber": ("detail", False, 0.0, 0.5, "#f09020", 1.1),
    "metal_gold": ("detail", False, 0.55, 0.62, None, 0),
    "slime": ("detail", False, 0.0, 0.1, None, 0),
})
NB = lambda p, s, k=0.0: noise.noise(Vector(p) * s + Vector((k, k * 0.7, 0)))


def capsule(p, a, b, r):
    t = max(0.0, min(1.0, (p - a).dot(b - a) / max((b - a).length_squared, 1e-9)))
    return (p - a - (b - a) * t).length - r


def outline(shape, n, reach=1.5):
    """Distance from the centre to the edge of a flat shape (signed distance in xy), for n directions."""
    out = []
    for k in range(n):
        d = Vector((math.cos(k * math.tau / n), math.sin(k * math.tau / n), 0))
        t = reach
        while t > 0.01 and shape(d * t) > 0:
            t -= 0.004
        out.append(d * t)
    return out


def slab(m, edge, top, under, col, mat, rings=8, uv=0.5, back=None):
    """Closed flat body: edge = outline points, top/under(p, rho) = heights, col(p, rho, n, side)."""
    bm = bmesh.new()
    n = len(edge)
    for side, hgt in ((1, top), (-1, under)):
        rows = [[bm.verts.new((0, 0, hgt(Vector(), 0)))]]
        for i in range(1, rings + 1):
            rho = (i / rings) ** 0.8
            rows.append([bm.verts.new((e.x * rho, e.y * rho, hgt(e * rho, rho))) for e in edge])
        for k in range(n):
            q = (rows[0][0], rows[1][k], rows[1][(k + 1) % n])
            bm.faces.new(q if side > 0 else q[::-1])
            for a, b in zip(rows[1:], rows[2:]):
                q = (a[k], b[k], b[(k + 1) % n], a[(k + 1) % n])
                bm.faces.new(q if side > 0 else q[::-1])
        for k in range(n):
            if side < 0:
                q = (rim[k], rows[-1][k], rows[-1][(k + 1) % n], rim[(k + 1) % n])
                bm.faces.new(q)
        rim = rows[-1]
    bm.normal_update()
    lens = [e.length for e in edge]

    def colour(co, nn):
        a = (math.atan2(co.y, co.x) / math.tau * n) % n
        e = lens[int(a) % n] * (1 - a % 1) + lens[(int(a) + 1) % n] * (a % 1)
        return col(co, min(1.0, Vector((co.x, co.y)).length / max(e, 1e-4)), nn)
    m.add_bm(bm, mat, box_uv(uv), colour)
    bm.free()


def lathe(m, at, prof, col, mat, n=18, axis=UP, bump=0.0, seed=0.0):
    """Body of revolution from [(radius, height)], wobbling by bump."""
    bm = bmesh.new()
    rot = Vector(axis).to_track_quat("Z", "Y").to_matrix()
    rows = []
    for r, z in prof:
        row = []
        for k in range(n):
            a = k * math.tau / n
            p = Vector((math.cos(a) * r, math.sin(a) * r, z))
            p *= 1 + bump * NB(p.normalized(), 2.2, seed)
            row.append(bm.verts.new(Vector(at) + rot @ p))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.normal_update()
    m.add_bm(bm, mat, box_uv(0.4), col)
    bm.free()


def cord(m, centre, axis, r, turns=4, thick=0.007, col="#8a7248"):
    """A few turns of string round a bundle, with a loose end."""
    axis = Vector(axis).normalized()
    s = axis.orthogonal().normalized()
    pts = [Vector(centre) + axis * (k / 14 - turns / 2) * thick * 1.7 + (Matrix.Rotation(k * math.tau / 14, 3, axis) @ s) * r for k in range(turns * 14 + 1)]
    pts += [pts[-1] + (pts[-1] - Vector(centre)).normalized() * 0.02 + axis * 0.015, pts[-1] + (pts[-1] - Vector(centre)).normalized() * 0.04 + axis * 0.05 - UP * 0.015]
    tube(m, pts, [thick] * len(pts), "detail", sides=5, colfn=lambda f, th, co: mulc(C(col), 0.7 + 0.3 * math.sin(f * 420)))


# ================================================================ 2.1 wood and plants

def wood(m, rng):
    """Split firewood: wedges with the bark still on their backs."""
    for at, yaw, roll, L in (((0, 0.085, 0.0), 0.05, 0.0, 0.5), ((0.02, -0.085, 0.0), -0.1, 0.0, 0.46), ((-0.01, 0.0, 0.095), 0.16, 0.35, 0.48)):
        r, n, arc = 0.105, 6, 1.5
        tr = Matrix.Translation(Vector(at)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(roll, 4, "X")
        prof = [Vector((0, math.sin((k / n - 0.5) * arc) * r, math.cos((k / n - 0.5) * arc) * r)) for k in range(n + 1)] + [Vector((0, 0, 0.0))]
        k1 = len(prof)
        wob = [rng.uniform(-0.004, 0.004) for _ in range(99)]
        pt = lambda i, x: tr @ (Vector((x, prof[i % k1].y, prof[i % k1].z + wob[(i % k1) * 5 + int(x * 12 + 8)])))
        xs = [-L / 2 + L * j / 5 for j in range(6)]
        for i in range(k1):
            back = i < n
            for x0, x1 in zip(xs, xs[1:]):
                p = [pt(i, x0), pt(i + 1, x0), pt(i + 1, x1), pt(i, x1)]
                nn = (p[1] - p[0]).cross(p[2] - p[0]).normalized()
                mid = tr @ Vector(((x0 + x1) / 2, 0, r * 0.55))
                if nn.dot(sum(p, Vector()) / 4 - mid) < 0:
                    p, nn = p[::-1], -nn
                uv = [((q.y + q.z) * 2.2 + i * 0.05, q.x * 1.1) for q in p]
                m.face([m.v(q) for q in p], uv, [C("#d0c0a8") if back else mulc(C("#f4c890"), 1 + 0.3 * NB(q, 14)) for q in p], "bark_oak" if back else "bark_dead", [nn] * 4)
        for x, s in ((xs[0], -1), (xs[-1], 1)):  # sawn ends
            p = [pt(i, x) for i in range(k1)]
            nn = (tr.to_3x3() @ X) * s
            if (p[1] - p[0]).cross(p[2] - p[0]).dot(nn) < 0:
                p = p[::-1]
            loc = [tr.inverted() @ q for q in p]
            m.face([m.v(q) for q in p], [(0.5 + q.y / r * 0.45, 0.5 + q.z / r * 0.45) for q in loc], [C("#f0e0c8")] * k1, "wood_end", [nn] * k1)


def wooden_log(m, rng):
    """A heavy length of trunk, bark on, freshly sawn ends."""
    r, L = 0.15, 1.05
    pts = [Vector((L * (k / 6 - 0.5), 0.012 * math.sin(k), r * 0.96)) for k in range(7)]
    lump = [rng.uniform(0.94, 1.07) for _ in range(40)]
    tube(m, pts, [r * 1.06, r * 1.01, r, r * 0.98, r, r * 0.96, r * 0.97], "bark_oak", sides=16, tex_w=0.5, tex_h=0.9,
         colfn=lambda f, th, co: mixc(C("#cfc2ae"), C("#7c9048"), 0.75 * smooth01((co.z / r - 1.2) * 1.4 + NB(co, 5) * 1.6)),
         cap0="flat", cap1="flat", rfn=lambda i, th: lump[int(th / math.tau * 16) % 16] * lump[(i * 3) % 40])
    a = Vector((0.16, -0.06, r * 1.7))
    tube(m, [a - UP * 0.05, a + Vector((0.03, -0.03, 0.04)), a + Vector((0.07, -0.06, 0.09))], [0.05, 0.04, 0.035], "bark_oak", sides=8, tex_w=0.3,
         tex_h=0.5, colfn=lambda f, th, co: C("#b8a88e"), cap1="flat")


def branch(m, rng):
    main = path(Vector((-0.36, 0, 0.03)), (1, 0.1, 0.02), 0.74, 8, rng, wobble=0.1)
    for p in main:
        p.z = 0.03 + abs(p.z - 0.03) * 0.5
    bark = lambda f, th, co: mixc(C("#b09a80"), C("#d0bc9c"), f)
    tube(m, main, [0.024 - 0.0017 * k for k in range(9)], "bark_oak", sides=8, tex_w=0.14, tex_h=0.3, colfn=bark, cap0="flat", cap1="point")
    for j, s in ((3, 1), (4, -1), (6, 1)):
        t = path(main[j], Vector((0.8, s * 0.75, 0.25)), 0.3 - 0.03 * j, 5, rng, wobble=0.14)
        tube(m, t, [0.013 - 0.002 * k for k in range(6)], "bark_oak", sides=6, tex_w=0.14, tex_h=0.3, colfn=bark)
        for q in t[3:]:
            for _ in range(2):
                blade(m, q, around(rng, 1, 0.35) + X * 0.5, UP, 0.085, 0.05, "broad", C("#5c7434"), C("#8c9c48"), bend=0.5, segs=2)


def bark_piece(m, rng, at, yaw, L, r, arc, mat, outer, inner, tilt=0.0, vein=None):
    """A curled plate of bark with ragged ends: rough outside, pale inside."""
    n, k = 10, 12
    rot = Matrix.Translation(Vector(at)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(tilt, 4, "X")
    ragged = [[rng.uniform(-0.035, 0.035) for _ in range(n + 1)] for _ in range(2)]
    sides = []
    for off in (0.0, -0.016):
        grid = []
        for i in range(k + 1):
            t = i / k
            row = []
            for j in range(n + 1):
                a = math.pi / 2 + (j / n - 0.5) * arc * (1 + 0.14 * math.sin(t * 5 + j))
                x = (t - 0.5) * L + ragged[0][j] * (1 - t) ** 4 + ragged[1][j] * t ** 4
                rr = r + off + 0.012 * NB((x * 6, a * 2, 0), 1, yaw)
                p = Vector((x, math.cos(a) * rr, math.sin(a) * rr - r * math.cos(arc / 2) * 0.9))
                row.append((rot @ p, (a * r / 0.4, x / 0.8), (rot.to_3x3() @ Vector((0, math.cos(a), math.sin(a)))).normalized()))
            grid.append(row)
        sides.append(grid)
    for g, mt, col, s in ((sides[0], mat, outer, 1), (sides[1], "detail", mulc(inner, 0.6), -1)):
        for i in range(k):
            for j in range(n):
                q = (g[i][j], g[i][j + 1], g[i + 1][j + 1], g[i + 1][j])
                q = q if s < 0 else q[::-1]
                if (q[1][0] - q[0][0]).cross(q[2][0] - q[0][0]).dot(q[0][2]) * s < 0:
                    q = q[::-1]
                m.face([m.v(c[0]) for c in q], [c[1] for c in q], [mulc(col, 0.85 + 0.4 * NB(c[0], 9)) for c in q], mt, [c[2] * s for c in q])
    a, b = sides
    edge = [(i, 0) for i in range(k + 1)] + [(k, j) for j in range(1, n + 1)] + [(i, n) for i in range(k - 1, -1, -1)] + [(0, j) for j in range(n - 1, -1, -1)]
    for (i, j), (p, q) in zip(edge, edge[1:]):
        quad = [a[i][j][0], a[p][q][0], b[p][q][0], b[i][j][0]]
        nn = (quad[1] - quad[0]).cross(quad[2] - quad[0]).normalized()
        if nn.dot(quad[0] - rot.translation) < 0:
            quad, nn = quad[::-1], -nn
        m.face([m.v(c) for c in quad], [(0, 0), (0.1, 0), (0.1, 0.05), (0, 0.05)], [mulc(inner, 0.5)] * 4, "detail", [nn] * 4)
    for line in vein or []:  # shining cracks on the outside
        pts = []
        for t, u in line:
            c = a[min(k, int(t * k))][min(n, int(u * n))]
            d = a[min(k, int(t * k) + 1)][min(n, int(u * n))]
            f = t * k % 1
            pts.append(c[0] * (1 - f) + d[0] * f + c[2] * 0.001)
        tube(m, pts, [0.0045 * (1 - 0.6 * i / len(pts)) for i in range(len(pts))], "glow_violet", sides=4, colfn=lambda f, th, co: C("#7c48e8"))


def bark(m, rng):
    o, i = C("#e0d4c4"), C("#e8c898")
    bark_piece(m, rng, (0, 0.03, 0.0), 0.15, 0.46, 0.13, 2.3, "bark_pine", o, i)
    bark_piece(m, rng, (0.02, -0.14, 0.05), -0.35, 0.36, 0.1, 2.0, "bark_pine", mulc(o, 0.85), i, tilt=2.7)
    bark_piece(m, rng, (-0.1, 0.17, 0.0), 0.7, 0.24, 0.08, 1.9, "bark_pine", mulc(o, 0.9), i)


def resin(m, rng):
    """Amber drops run together on a scrap of bark."""
    bark_piece(m, rng, (0, 0, 0.0), 0.2, 0.34, 0.16, 1.4, "bark_pine", C("#c8b8a4"), C("#d8b888"))
    amber = [C("#a04808"), C("#b0600c"), C("#7c3006")]
    for k, (x, y, r) in enumerate(((-0.01, 0.0, 0.07), (0.07, 0.025, 0.05), (-0.085, -0.02, 0.045), (0.035, -0.055, 0.04), (0.125, 0.0, 0.026), (-0.05, 0.055, 0.03))):
        c = amber[k % 3]
        z = 0.055 - abs(y) * 0.3
        lathe(m, (x, y, z), [(0, -0.4 * r), (0.8 * r, -0.35 * r), (r, 0), (0.88 * r, 0.42 * r), (0.55 * r, 0.75 * r), (0.2 * r, 0.9 * r), (0, 0.92 * r)],
              lambda co, n, c=c: mixc(mulc(c, 0.45), mixc(c, C("#f0a030"), 0.3), 0.5 + 0.5 * n.z), "gloss_resin", n=16, bump=0.16, seed=k * 3.1)


def strand(m, pts, r, col, tip, sides=3):
    n = len(pts) - 1
    tube(m, pts, [r * (1 - 0.65 * abs(2 * i / n - 1) ** 3) for i in range(n + 1)], "detail", sides=sides, colfn=lambda f, th, co: mixc(col, tip, abs(2 * f - 1) ** 2))


def plant_fiber(m, rng):
    """A hank of green fibres, looped and bound in the middle."""
    for k in range(46):
        a, b = rng.uniform(0.15, 0.24), rng.uniform(0.03, 0.085)
        z = rng.uniform(0.018, 0.07)
        s = rng.choice((-1, 1))
        pts = []
        for i in range(13):
            t = i / 12 * math.tau + math.pi / 2
            x, y = a * math.cos(t), b * math.sin(t) * (0.35 + 1.1 * abs(math.cos(t)))
            pts.append(Vector((x, s * y, z * (0.7 + 0.5 * abs(math.cos(t))) + 0.008 * math.sin(3 * t + k))))
        c = mixc(C("#3c5222"), C("#788040"), rng.random())
        strand(m, pts, 0.0048, c, mulc(c, 1.15))
    for k in range(16):  # frayed ends
        s = rng.choice((-1, 1))
        p = path(Vector((s * 0.1, rng.gauss(0, 0.03), 0.04)), (s, rng.gauss(0, 0.45), 0.25), rng.uniform(0.14, 0.22), 5, rng, wobble=0.12, gravity=3)
        c = mixc(C("#55682c"), C("#8c8e50"), rng.random())
        tube(m, p, [0.004 - 0.0006 * i for i in range(6)], "detail", sides=3, colfn=lambda f, th, co: mulc(c, 0.8 + 0.4 * f))
    cord(m, (0, 0, 0.045), X, 0.048, 5, 0.007, "#8c8a50")


def dry_grass(m, rng):
    """A sheaf of straw fanning out from its string."""
    for k in range(95):
        a = rng.uniform(0, math.tau)
        q = math.sqrt(rng.random())
        o = Vector((0, math.cos(a) * q, math.sin(a) * q))
        L = rng.uniform(0.26, 0.4)
        pts = [Vector((-0.2 + rng.uniform(-0.03, 0.03), 0, 0.06)) + o * 0.06, Vector((-0.05, 0, 0.055)) + o * 0.036, Vector((0.08, 0, 0.065)) + o * 0.06,
               Vector((0.1 + L * 0.5, 0, 0.075)) + o * (0.09 + 0.05 * q), Vector((L, 0, 0.065 - 0.05 * rng.random())) + o * (0.12 + 0.12 * q)]
        for p in pts:
            p.z = max(p.z, 0.006)
        c = mixc(C("#866a34"), C("#b89c5c"), rng.random())
        tube(m, pts, [0.004, 0.0038, 0.0034, 0.003, 0.001], "detail", sides=3, colfn=lambda f, th, co: mulc(c, 0.65 + 0.5 * f))
        if k % 3 == 0:
            d = (pts[-1] - pts[-2]).normalized()
            for j in range(5):
                blade(m, pts[-1] - d * 0.014 * j, d + rand_unit(rng) * 0.4, UP, 0.034, 0.013, "lance", C("#b89850"), C("#e4d090"), segs=1, bend=0)
    cord(m, (-0.05, 0, 0.055), X, 0.046, 4, 0.0065, "#7c6238")


def pine_cone(m, rng):
    ax = Vector((0.92, 0.1, 0.36)).normalized()
    base = Vector((-0.07, 0, 0.055))
    L = 0.17
    lathe(m, base, [(0, 0), (0.03, 0.02), (0.034, 0.07), (0.02, 0.14), (0, L)], lambda co, n: C("#3a2818"), "detail", n=8, axis=ax)
    s = ax.orthogonal().normalized()
    count = 78
    for k in range(count):
        t = k / count
        o = Matrix.Rotation(k * 2.39996, 3, ax) @ s
        r = 0.062 * math.sin(math.pi * (0.16 + 0.78 * t)) ** 0.8
        rise = 0.25 + 1.0 * t
        d = (o * math.cos(rise) + ax * math.sin(rise)).normalized()
        side = ax.cross(o).normalized()
        n = side.cross(d).normalized()
        n = n if n.dot(ax) > 0 or t > 0.9 else -n
        c = base + ax * L * (0.06 + 0.88 * t) + o * r * 0.35
        ln, w = r * 0.85 + 0.012, (0.02 + r * 0.3)
        tip = c + d * ln
        p = [c - side * w * 0.3, c + side * w * 0.3, tip + side * w * 0.5, tip + d * 0.006, tip - side * w * 0.5]
        up = [q + n * (0.004 if i in (2, 3, 4) else 0.0) for i, q in enumerate(p)]
        dn = [q - n * 0.004 for q in p]
        dark, mid, pale = C("#22150c"), C("#5c3e26"), C("#947050")
        uv = [(q.x * 5, q.y * 5) for q in p]
        for face, nn, cols in ((up, n, (dark, dark, mid, pale, mid)), (dn[::-1], -n, (mid, mid, mid, dark, dark))):
            if (face[1] - face[0]).cross(face[2] - face[0]).dot(nn) < 0:
                face, cols = face[::-1], cols[::-1]
            m.face([m.v(q) for q in face], uv, cols, "detail", [nn] * 5)
        for i, j in ((1, 2), (2, 3), (3, 4), (4, 0)):
            q = [up[i], up[j], dn[j], dn[i]]
            nn = (q[0] + q[1] - c * 2).normalized()
            if (q[1] - q[0]).cross(q[2] - q[0]).dot(nn) < 0:
                q = q[::-1]
            m.face([m.v(v) for v in q], uv[:4], [pale] * 4, "detail", [nn] * 4)


# ================================================================ 2.3 from animals

def raw_meat(m, rng):
    """Thick cut with a fat rim and the bone in it."""
    shape = lambda p: min(capsule(p, Vector((-0.06, 0.0, 0)), Vector((0.06, 0.02, 0)), 0.115), capsule(p, Vector((0.05, 0.02, 0)), Vector((0.15, -0.05, 0)), 0.065))
    edge = outline(shape, 44, 0.4)
    bone_at = Vector((0.125, -0.03, 0))
    red, deep, fat = C("#84181a"), C("#4c0a0e"), C("#ccaa84")

    def col(co, rho, n):
        if n.z < -0.4:
            return mulc(deep, 0.7)
        flat = Vector((co.x, co.y, 0))
        c = mixc(red, deep, 0.5 + 0.9 * NB(flat, 16))
        marble = smooth01((0.09 - abs(NB((flat.x * 1.6, flat.y, 0), 17, 4))) * 12) * 0.4
        rim = smooth01((rho - 0.83 + 0.05 * NB(flat, 14, 2)) * 11)
        return mixc(c, fat, max(marble * smooth01((rho - 0.15) * 2), rim))
    slab(m, edge, lambda p, rho: 0.07 + 0.012 * NB(p, 12) - 0.03 * max(0, rho - 0.8) * 5 * max(0, rho - 0.8) * 5, lambda p, rho: 0.012 * max(0, rho - 0.7) * 3, col, "gloss_meat", rings=14)
    for r0, r1, z, c in ((0.0, 0.016, 0.079, "#7c2a20"), (0.016, 0.031, 0.083, "#e8dcc4")):
        lathe(m, bone_at, [(r1, z - 0.03), (r1, z), (r0, z)], lambda co, n, c=c: C(c), "detail", n=14)


def long_bone(m, rng, a, b, r):
    d = (b - a).normalized()
    s = d.cross(UP).normalized()
    ivory, old = C("#dccfae"), C("#8c7650")
    col = lambda co, n: mixc(ivory, old, smooth01(0.35 + 1.3 * NB(co, 16) - 0.3 * n.z))
    pts = [a.lerp(b, t) + UP * 0.006 * math.sin(t * math.pi) for t in (0, 0.07, 0.16, 0.3, 0.5, 0.7, 0.84, 0.93, 1)]
    tube(m, pts, [r * k for k in (1.5, 1.4, 1.05, 0.82, 0.75, 0.82, 1.05, 1.35, 1.45)], "detail", sides=12, colfn=lambda f, th, co: col(co, Vector((0, 0, 0.5))))
    for e, o, big in ((a, -d, 1.0), (b, d, 0.95)):
        for k in (-1, 1):
            lathe(m, e + o * r * 0.35 + s * k * r * 0.95, [(0, -1.15 * r * big), (0.75 * r * big, -0.85 * r * big), (1.12 * r * big, 0), (0.8 * r * big, 0.85 * r * big), (0, 1.2 * r * big)],
                  col, "detail", n=12, axis=(o + s * k * 0.25), bump=0.1, seed=k)


def animal_bone(m, rng):
    long_bone(m, rng, Vector((-0.17, -0.06, 0.036)), Vector((0.17, 0.05, 0.036)), 0.021)
    long_bone(m, rng, Vector((-0.1, 0.11, 0.06)), Vector((0.11, -0.12, 0.075)), 0.015)


def lock(m, p, d, n, L, w, root, mid, tip):
    """A tuft of hair: three triangles, dark at the root."""
    d, n = d.normalized(), n.normalized()
    s = d.cross(n).normalized()
    q = p + d * L * 0.55 + n * L * 0.16
    e = p + d * L + n * L * 0.06
    v = [m.v(c) for c in (p - s * w * 0.4, p + s * w * 0.4, q + s * w * 0.5, q - s * w * 0.5, e)]
    nn = (n * 0.9 + d * 0.3).normalized()
    u = (p.x * 7) % 1
    m.face(v[:4], [(u, 0), (u + 0.12, 0), (u + 0.12, 0.3), (u, 0.3)], [root, root, mid, mid], "fur", [nn] * 4)
    m.face((v[3], v[2], v[4]), [(u, 0.3), (u + 0.12, 0.3), (u + 0.06, 0.6)], [mid, mid, tip], "fur", [nn] * 3)


def pelt(m, rng, scale, hair, locks, colour, thick, legs=1.0, tail=0.0, neck=0.1):
    """A skin spread on the ground, hair up. colour(x, y 0..1 from the back line, rho) = colour of the hair."""
    s = scale
    v = lambda x, y: Vector((x * s, y * s, 0))
    bones = [(v(0, -0.28), v(0, 0.28), 0.2), (v(0, 0.3), v(0, 0.3 + neck), 0.11), (v(0.1, 0.24), v(0.1 + 0.27 * legs, 0.4), 0.062), (v(-0.1, 0.24), v(-0.1 - 0.27 * legs, 0.4), 0.062),
             (v(0.1, -0.24), v(0.1 + 0.25 * legs, -0.44), 0.07), (v(-0.1, -0.24), v(-0.1 - 0.25 * legs, -0.44), 0.07)]
    if tail:
        bones.append((v(0, -0.4), v(0.04, -0.42 - tail), 0.05))

    def shape(p):
        e = math.inf
        for a, b, r in bones:
            d = capsule(p, a, b, r * s)
            h = max(0.05 * s - abs(e - d), 0) / (0.05 * s) if e < 9 else 0
            e = min(e, d) - h * h * 0.0125 * s
        return e + 0.012 * s * NB(p, 14 / s)
    edge = outline(shape, 72, 1.1 * s)
    seed = rng.uniform(0, 50)
    wave = lambda p: (0.028 * NB(p, 4.5 / s, seed) + 0.02) * s
    top = lambda p, rho: 0.004 + wave(p) + thick * max(0.0, 1 - rho ** 4)
    under = lambda p, rho: max(0.0, wave(p)) * 0.6
    skin = C("#b08c6c")
    shade = lambda p, rho: colour(abs(p.x) / (0.3 * s), p.y / (0.5 * s), rho)
    slab(m, edge, top, under, lambda co, rho, n: mulc(shade(co, rho), 0.2) if n.z > 0 else skin, "fur", rings=7)
    done = 0
    while done < locks:
        k = rng.randrange(72)
        rho = math.sqrt(rng.random())
        p = edge[k].lerp(edge[(k + 1) % 72], rng.random()) * rho
        if rng.random() > min(1.0, edge[k].length / (0.32 * s)):
            continue
        out = Vector((p.x, p.y, 0)).normalized()
        d = (-Y * 1.0 + out * (0.35 + 1.3 * rho ** 3) + Vector((rng.gauss(0, 0.22), rng.gauss(0, 0.22), 0)))
        z = Vector((p.x, p.y, top(p, rho)))
        n = (UP + out * 0.9 * rho ** 5).normalized()
        c = mulc(shade(p, rho), 0.5 * rng.uniform(0.7, 1.2))
        L = hair * rng.uniform(0.7, 1.25)
        lock(m, z - n * 0.004, d - n * d.dot(n) + n * 0.22, n, L, L * 0.34, mulc(c, 0.35), mulc(c, 0.9), mulc(c, 1.35))
        done += 1
    return edge, top, bones


def small_hide(m, rng):
    back, side, pale = C("#6c5640"), C("#a08868"), C("#dccdb0")
    pelt(m, rng, 0.42, 0.042, 620, lambda x, y, rho: mixc(mixc(back, side, smooth01(x * 1.4)), pale, smooth01((rho - 0.68) * 4)), 0.012, legs=0.75, tail=0.02, neck=0.06)


def wolf_pelt(m, rng):
    back, side, pale = C("#34302e"), C("#7c7468"), C("#b4a894")
    pelt(m, rng, 0.78, 0.085, 1000, lambda x, y, rho: mixc(mixc(back, side, smooth01(x * 1.3 - 0.25)), pale, smooth01((rho - 0.78) * 3.5)), 0.025, legs=1.1, tail=0.3, neck=0.16)


def bear_hide(m, rng):
    back, side = C("#2c1e16"), C("#5c4230")
    edge, top, bones = pelt(m, rng, 1.0, 0.105, 1150, lambda x, y, rho: mixc(mixc(back, side, smooth01(x * 1.1)), C("#8c6c4c"), 0.6 * smooth01((rho - 0.8) * 5)), 0.045, legs=0.95, neck=0.12)
    for a, b, r in bones[2:6]:  # the claws are still on
        d = (b - a).normalized()
        s = Vector((-d.y, d.x, 0))
        for k in (-1.5, -0.5, 0.5, 1.5):
            p = b + d * r * 0.95 + s * k * 0.026 + UP * 0.03
            tube(m, [p - d * 0.02, p + d * 0.028 + UP * 0.012, p + d * 0.062 - UP * 0.012], [0.011, 0.009, 0.001], "gloss_berry", sides=6,
                 colfn=lambda f, th, co: mixc(C("#5c4c3c"), C("#1c1612"), f))


def animal_hide(m, rng):
    """Deer or boar skin, rolled hair side out and tied."""
    L, back, spot = 0.52, C("#7c4c2c"), C("#d0b08c")
    n, turns = 60, 2.6
    prof = []
    for i in range(n + 1):
        a = i / n * turns * math.tau
        r = 0.03 + 0.085 * (i / n) ** 0.9
        prof.append((Vector((0, math.cos(a) * r, math.sin(a) * r + 0.118)), Vector((0, math.cos(a), math.sin(a)))))
    flap = prof[-1][0]
    skin, dark = C("#d0ab86"), C("#9c7454")
    wob = lambda x, i: 0.018 * math.sin(i * 0.21 + (3 if x > 0 else 0)) + (0.012 if i % 7 < 3 else 0)
    for i in range(n):
        (a, na), (b, nb) = prof[i], prof[i + 1]
        xs = [-L / 2 + wob(-1, i), L / 2 - wob(1, i), L / 2 - wob(1, i + 1), -L / 2 + wob(-1, i + 1)]
        for off, s, mt, c in ((0.0, 1, "fur", mulc(back, 0.5)), (-0.011, -1, "detail", skin)):
            p = [Vector((xs[0], 0, 0)) + a + na * off, Vector((xs[1], 0, 0)) + a + na * off, Vector((xs[2], 0, 0)) + b + nb * off, Vector((xs[3], 0, 0)) + b + nb * off]
            nn = [na * s, na * s, nb * s, nb * s]
            if (p[1] - p[0]).cross(p[2] - p[0]).dot(nn[0]) < 0:
                p, nn = p[::-1], nn[::-1]
            m.face([m.v(q) for q in p], [(q.x * 2, q.y * 2) for q in p], [c] * 4, mt, nn)
        for s, x0, x1 in ((-1, xs[0], xs[3]), (1, xs[1], xs[2])):  # cut edge of the skin
            p = [Vector((x0, 0, 0)) + a, Vector((x1, 0, 0)) + b, Vector((x1, 0, 0)) + b - nb * 0.011, Vector((x0, 0, 0)) + a - na * 0.011]
            if (p[1] - p[0]).cross(p[2] - p[0]).x * s < 0:
                p = p[::-1]
            m.face([m.v(q) for q in p], [(0, 0), (1, 0), (1, 1), (0, 1)], [mixc(skin, dark, 0.3)] * 4, "detail", [X * s] * 4)
    for k in range(1000):
        t = rng.uniform(1.45, turns) if k > 60 else rng.uniform(turns - 0.06, turns)
        a = t * math.tau
        r = 0.03 + 0.085 * (t / turns) ** 0.9
        x = rng.uniform(-0.5, 0.5) * L
        if min(abs(x - 0.13), abs(x + 0.13)) < 0.018:
            continue
        o = Vector((0, math.cos(a), math.sin(a)))
        tan = Vector((0, -math.sin(a), math.cos(a)))
        p = Vector((x, 0, 0.118)) + o * r
        dots = smooth01((NB((x, a * 0.12, 0), 15, 7) - 0.3) * 9) if t > turns - 1 else 0
        c = mulc(mixc(back, spot, dots), 0.6 * rng.uniform(0.8, 1.2))
        lock(m, p - o * 0.002, tan + X * rng.gauss(0, 0.3) + o * 0.12, o, rng.uniform(0.03, 0.048), 0.015, mulc(c, 0.5), c, mulc(c, 1.3))
    for x in (-0.13, 0.13):
        cord(m, (x, 0, 0.118), X, 0.121, 3, 0.008, "#b09a6c")


def feather_cell(rng):
    n = R.CELL
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    u = np.clip((n - 5 - y) / (n - 10), 0, 1)
    v = (x - n / 2 + 0.5) / (n / 2 - 5)
    half = 0.82 * T.smooth(0.16, 0.36, u) * np.clip(1 - u ** 4.5, 0, 1) ** 0.6 * np.where(v > 0, 1.0, 0.72)
    barb = (u - np.abs(v) * 0.5) * 46
    gaps = np.zeros_like(u)
    for g, s in ((0.5, 1), (0.72, -1)):  # parted vanes
        gaps = np.maximum(gaps, np.clip(1 - np.abs(u - np.abs(v) * 0.5 - g + 0.1) * 90, 0, 1) * (v * s > 0.22))
    a = np.clip((half - np.abs(v)) * n / 2, 0, 1) * (gaps < 0.5)
    quill = np.clip(1.6 - np.abs(v) * n / 2 / (5.0 - 3.6 * u), 0, 1) * (u < 0.97) * (y < n - 5)
    band = T.smooth(0.35, 0.65, 0.5 + 0.5 * np.sin((u - np.abs(v) * 0.5) * 26)) * T.smooth(0.3, 0.5, u)
    col = T.lerp(T.rgb("#86725c"), T.rgb("#4a382c"), band * 0.6)
    col = T.lerp(col, T.rgb("#2c231d"), T.smooth(0.82, 0.95, u))
    col = T.lerp(col, T.rgb("#c8baa0"), T.smooth(0.36, 0.2, u))
    col = col * (0.88 + 0.12 * np.sin(barb * math.tau))[..., None]
    col = T.lerp(col, T.rgb("#e4d6b8"), quill)
    return np.dstack([np.clip(col, 0, 1), np.maximum(a, quill)]).astype(np.float32)


def feather(m, rng):
    for at, yaw, L, z in (((-0.14, -0.05), -0.25, 0.4, 0.012), ((-0.14, 0.05), 0.15, 0.34, 0.035), ((-0.12, 0.0), 0.55, 0.26, 0.05)):
        d = Vector((math.cos(yaw), math.sin(yaw), 0.16))
        blade(m, Vector((*at, z)), d, UP, L, L * 0.3, "feather", C("#f4eee4"), C("#ffffff"), bend=0.42, fold=0.22, segs=7)


def spider_silk(m, rng):
    """Thread wound into a thick cocoon, loose ends trailing."""
    c = Vector((0, 0, 0.075))
    size = Vector((0.135, 0.076, 0.074))
    silk, dim = C("#e4e4e6"), C("#9a9aa4")
    lathe(m, c, [(0, -0.13), (0.045, -0.1), (0.07, -0.04), (0.072, 0.04), (0.045, 0.1), (0, 0.13)], lambda co, n: mixc(dim, silk, 0.3 + 0.3 * n.z), "gloss_silk", n=16, axis=X)
    for k in range(34):
        n = (X * rng.gauss(0, 0.9) + rand_unit(rng)).normalized()
        a = n.orthogonal().normalized()
        b = n.cross(a)
        off = rng.uniform(-0.45, 0.45)
        pts = []
        for i in range(19):
            t = i / 18 * math.tau
            p = (a * math.cos(t) + b * math.sin(t)) * math.sqrt(1 - off * off) + n * off
            pts.append(c + Vector((p.x * size.x, p.y * size.y, p.z * size.z)) * 1.015)
        w = rng.uniform(0.0022, 0.0045)
        t = rng.uniform(0.75, 1.05)
        tube(m, pts, [w] * 19, "gloss_silk", sides=4, colfn=lambda f, th, co: mulc(mixc(dim, silk, 0.55 + 0.45 * (co - c).normalized().z), t))
    for k in range(9):
        o = around(rng, 1, 0)
        s = c + Vector((o.x * size.x, o.y * size.y, -0.03))
        p = path(s, o + UP * 0.1, rng.uniform(0.08, 0.17), 6, rng, wobble=0.3, gravity=9)
        for q in p:
            q.z = max(q.z, 0.003)
        tube(m, p, [0.0024] * 7, "gloss_silk", sides=3, colfn=lambda f, th, co: silk)


def venom_sac(m, rng):
    """Swollen gland full of shining poison."""
    ax = Vector((0.35, 0.1, 1)).normalized()
    at = Vector((0, 0, 0.075))
    prof = [(0, -0.075), (0.045, -0.066), (0.077, -0.035), (0.085, 0.0), (0.074, 0.037), (0.048, 0.068), (0.027, 0.09), (0.02, 0.108), (0.022, 0.12)]

    def col(co, n):
        c = mixc(C("#54305c"), C("#86a028"), smooth01(0.75 - (co - at).dot(ax) * 9 + 0.8 * NB(co, 12)))
        return mulc(c, 0.65 + 0.4 * n.z)
    lathe(m, at, prof, col, "gloss_sac", n=20, axis=ax, bump=0.14, seed=3)
    rot = ax.to_track_quat("Z", "Y").to_matrix()
    for k in range(7):  # veins
        a0 = k * math.tau / 7
        pts = []
        for i, (r, z) in enumerate(prof[2:8]):
            a = a0 + 0.35 * math.sin(i * 1.3 + k)
            p = Vector((math.cos(a) * r, math.sin(a) * r, z))
            p *= 1 + 0.14 * NB(p.normalized(), 2.2, 3)
            pts.append(at + rot @ (p * 1.005))
        tube(m, pts, [0.0012, 0.003, 0.004, 0.0045, 0.0045, 0.004], "gloss_sac", sides=5, colfn=lambda f, th, co: C("#3c1440"))
    neck = at + ax * 0.112
    tube(m, [neck, neck + ax * 0.03 + X * 0.012, neck + ax * 0.045 + X * 0.04, neck + ax * 0.03 + X * 0.066], [0.022, 0.016, 0.012, 0.009], "gloss_sac", sides=9,
         colfn=lambda f, th, co: mixc(C("#6c3c64"), C("#a87888"), f))
    e = neck + ax * 0.03 + X * 0.066
    ball(m, e - UP * 0.006, 0.0105, C("#b4e838"), "glow_venom")
    for p, r in (((0.13, 0.03, 0.004), 0.02), ((0.1, -0.06, 0.003), 0.013), ((0.16, -0.01, 0.003), 0.009)):
        ball(m, Vector(p), r, C("#9ad428"), "glow_venom", squash=0.35)


def monster_essence(m, rng):
    """A restless violet flame without a source."""
    c = Vector((0, 0, 0.12))
    lathe(m, c, [(0, -0.07), (0.04, -0.055), (0.06, -0.015), (0.052, 0.03), (0.03, 0.075), (0.012, 0.115), (0, 0.15)],
          lambda co, n: mixc(C("#d890ff"), C("#4c1088"), smooth01((co.z - 0.07) * 5)), "glow_essence", n=16, bump=0.18, seed=9)
    for k in range(9):
        a0 = k * math.tau / 9
        h = rng.uniform(0.15, 0.27)
        pts, rad = [], []
        for i in range(10):
            t = i / 9
            a = a0 + t * 3.4
            r = 0.035 + 0.062 * math.sin(math.pi * min(1, t * 1.15 + 0.1))
            pts.append(Vector((math.cos(a) * r, math.sin(a) * r, 0.035 + h * t)))
            rad.append(0.013 * math.sin(math.pi * (0.12 + 0.86 * t)) + 0.0006)
        tube(m, pts, rad, "glow_essence" if k % 2 else "gloss_berry", sides=6, colfn=lambda f, th, co: mixc(C("#12042a"), C("#7028b4"), f))
    for k in range(9):
        o = around(rng, 1, rng.uniform(0.2, 2.2))
        ball(m, c - UP * 0.05 + o * rng.uniform(0.1, 0.17), rng.uniform(0.004, 0.009), C("#dca0ff"), "glow_essence", sub=1)


def ancient_fragment(m, rng):
    """Broken piece of an old gilded disc, its signs still warm."""
    r0, r1, a0, a1, n = 0.07, 0.23, 0.45, 2.45, 22
    lay = Matrix.Translation((0, -0.12, 0.028)) @ Matrix.Rotation(0.1, 4, "X")
    jag0, jag1 = [rng.uniform(-0.09, 0.09) for _ in range(9)], [rng.uniform(-0.09, 0.09) for _ in range(9)]
    prof = [(0, 0.016), (0.1, 0.022), (0.14, 0.014), (0.72, 0.014), (0.76, 0.026), (0.93, 0.026), (1, 0.016)]
    stone, gold = C("#7c8078"), C("#c89a48")

    def at(i, j, z=None):
        t, h = prof[j]
        k = i / n
        a = a0 + (a1 - a0) * k + jag0[j] * (1 - k) ** 5 + jag1[j] * k ** 5
        r = r0 + (r1 - r0) * t
        return lay @ Vector((math.cos(a) * r, math.sin(a) * r, h if z is None else z))

    def quad(p, col, mat, hint):
        nn = (p[1] - p[0]).cross(p[2] - p[0])
        nn = nn.normalized() if nn.length > 1e-12 else Vector(hint)
        if nn.dot(hint) < 0:
            p, nn = p[::-1], -nn
        m.face([m.v(q) for q in p], [(q.x * 3, q.y * 3) for q in p], [mulc(col, 0.8 + 0.5 * NB(q, 30)) for q in p], mat, [nn] * 4)
    for i in range(n):
        for j in range(len(prof) - 1):
            gilt = j in (0, 3, 4, 5) and not (j == 3 and False) and j != 3
            worn = NB(at(i, j), 14, 5) > 0.28
            quad([at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)], gold if gilt and not worn else stone, "metal_gold" if gilt and not worn else "granite", UP)
            quad([at(i, j, -0.014), at(i + 1, j, -0.014), at(i + 1, j + 1, -0.014), at(i, j + 1, -0.014)], mulc(stone, 0.7), "granite", -UP)
        out = (at(i, 6) - lay.translation).normalized()
        quad([at(i, 6), at(i + 1, 6), at(i + 1, 6, -0.014), at(i, 6, -0.014)], gold, "metal_gold", out)
        quad([at(i, 0), at(i + 1, 0), at(i + 1, 0, -0.014), at(i, 0, -0.014)], gold, "metal_gold", -out)
    for i, s in ((0, -1), (n, 1)):
        for j in range(len(prof) - 1):
            a = a0 if s < 0 else a1
            quad([at(i, j), at(i, j + 1), at(i, j + 1, -0.014), at(i, j, -0.014)], C("#a8a89c"), "granite", Vector((-math.sin(a), math.cos(a), 0)) * s)
    nrm = (lay.to_3x3() @ UP).normalized()
    for k in range(4):
        a = a0 + (a1 - a0) * (0.17 + 0.22 * k)
        o = Vector((math.cos(a), math.sin(a), 0))
        glyph_amber(m, rng, lay @ (o * (r0 + (r1 - r0) * 0.43) + UP * 0.014), (lay.to_3x3() @ Vector((-o.y, o.x, 0))) * -1, lay.to_3x3() @ o, nrm, 0.03, 0.0075)


def glyph_amber(m, rng, *a):
    """The old people's signs, in amber."""
    k = len(m.faces)
    glyph(m, rng, *a)
    for i in range(k, len(m.faces)):
        idx, uv, col, mat, nrm = m.faces[i]
        lift = nrm[0] * (0.0022 - (0.011 if mat == "glow_rune" else 0.006) + (0.0012 if mat == "glow_rune" else 0))
        for v in set(idx):
            m.verts[v] += lift
        if mat == "glow_rune":
            m.faces[i] = (idx, uv, tuple(C("#c87820") for _ in col), "glow_amber", nrm)


def slime_gel(m, rng):
    """A quivering lump of the forest slime with things still in it."""
    g = C("#7cc41c")
    col = lambda co, n: mulc(g, 0.85 + 0.15 * n.z)
    lathe(m, (0, 0, 0), [(0, 0.0), (0.12, 0.0), (0.15, 0.012), (0.135, 0.045), (0.115, 0.085), (0.075, 0.12), (0.03, 0.134), (0, 0.136)], col, "slime", n=28, bump=0.22, seed=12)
    for x, y, r in ((0.2, 0.05, 0.034), (-0.17, -0.11, 0.028), (0.14, -0.14, 0.02)):
        lathe(m, (x, y, 0), [(0, 0.0), (r, 0.0), (r * 1.08, r * 0.3), (r * 0.75, r * 0.7), (0, r * 0.85)], col, "slime", n=14)
    for _ in range(12):
        ball(m, Vector((rng.gauss(0, 0.045), rng.gauss(0, 0.045), rng.uniform(0.025, 0.1))), rng.uniform(0.004, 0.011), C("#d8f478"), "glow_venom", sub=1)
    long_bone(m, rng, Vector((-0.055, 0.0, 0.05)), Vector((0.05, -0.03, 0.072)), 0.008)


def ancient_bark(m, rng):
    """Black twisted bark of a treant; the corruption still runs in its cracks."""
    o, i = C("#8c8078"), C("#8c745c")
    veins = [[(0.05, 0.5), (0.2, 0.6), (0.35, 0.5), (0.5, 0.6), (0.7, 0.5), (0.95, 0.6)], [(0.35, 0.5), (0.45, 0.4), (0.6, 0.3), (0.8, 0.3)], [(0.5, 0.6), (0.6, 0.7), (0.8, 0.8)], [(0.2, 0.6), (0.3, 0.7), (0.4, 0.8)]]
    bark_piece(m, rng, (0, 0.02, 0), 0.2, 0.54, 0.16, 2.2, "bark_oak", o, i, vein=veins)
    bark_piece(m, rng, (0.04, -0.2, 0.0), -0.3, 0.34, 0.1, 2.1, "bark_oak", mulc(o, 0.85), i, vein=veins[:2])
    for k in range(6):
        p = Vector((rng.uniform(-0.2, 0.2), 0.02 + rng.uniform(-0.05, 0.05), 0.1))
        R.ring(m, rng, p, UP, 4, 0.04, 0.02, 0.5, "lance", C("#46562c"), C("#66783c"), segs=1, start=k)


def root_cage(m, rng, c, r, n, thick, col0, col1, height=1.0, twist=1.4):
    """Living roots gripping a ball."""
    for k in range(n):
        a0 = k * math.tau / n + rng.uniform(-0.15, 0.15)
        tw = twist * rng.uniform(0.7, 1.2) * (1 if k % 2 else -1)
        pts, rad = [], []
        for i in range(11):
            t = i / 10
            la = (t * 1.08 - 0.54) * math.pi * 0.94
            a = a0 + tw * (t - 0.5) + 0.12 * math.sin(i * 1.9 + k)
            rr = r * (1.06 + 0.05 * math.sin(i * 2.3 + k))
            pts.append(c + Vector((math.cos(a) * math.cos(la) * rr, math.sin(a) * math.cos(la) * rr, math.sin(la) * rr * height)))
            rad.append(thick * (1.15 - 0.75 * t) * rng.uniform(0.85, 1.15))
        tube(m, pts, rad, "bark_oak", sides=7, tex_w=0.12, tex_h=0.25, colfn=lambda f, th, co: mixc(col0, col1, f), cap1="point", rng=rng)
        e = (pts[-1] - pts[-2]).normalized()
        tip = path(pts[-1], e + UP * 0.9 + around(rng, 0.5, 0), r * 0.7, 4, rng, wobble=0.25)
        tube(m, tip, [rad[-1], rad[-1] * 0.8, rad[-1] * 0.55, rad[-1] * 0.3, 0.0008], "bark_oak", sides=5, tex_w=0.12, tex_h=0.25, colfn=lambda f, th, co: col1)


def treant_core(m, rng):
    """Heart of a corrupted tree: violet ember held by its own roots."""
    c = Vector((0, 0, 0.125))
    lathe(m, c, [(0, -0.085), (0.05, -0.068), (0.082, -0.02), (0.084, 0.02), (0.05, 0.068), (0, 0.085)],
          lambda co, n: mixc(C("#34108c"), C("#a070f0"), smooth01(0.4 + 1.4 * NB(co, 18))), "glow_violet", n=18, bump=0.1)
    root_cage(m, rng, c, 0.098, 9, 0.019, C("#6c5a4c"), C("#94806c"))
    for k in range(5):
        o = around(rng, 1, 0)
        p = path(c - UP * 0.085 + o * 0.03, o - UP * 0.25, 0.15, 5, rng, wobble=0.2, up=1.0)
        for q in p:
            q.z = max(q.z, 0.008)
        tube(m, p, [0.018, 0.014, 0.011, 0.008, 0.005, 0.001], "bark_oak", sides=6, tex_w=0.12, tex_h=0.25, colfn=lambda f, th, co: C("#7c6858"))


def guardian_core(m, rng):
    """Green stone heart of the Forest Guardian in a broken ring of carved gold, antler roots about it."""
    c = Vector((0, 0, 0.2))
    green, pale, deep = C("#0c6c2c"), C("#7ce89c"), C("#021c0a")
    rows = [(-0.15, 0.0, 0), (-0.07, 0.074, 0), (0.035, 0.094, 0.5), (0.1, 0.055, 0), (0.135, 0.0, 0)]
    ringp = lambda j, k: c + Vector((math.cos((k + rows[j][2]) * math.tau / 8) * rows[j][1], math.sin((k + rows[j][2]) * math.tau / 8) * rows[j][1], rows[j][0]))
    for j in range(4):
        for k in range(8):
            a, b, d, e = ringp(j, k), ringp(j, k + 1), ringp(j + 1, k + 1), ringp(j + 1, k)
            for tri in ((a, b, e), (b, d, e)):
                nn = (tri[1] - tri[0]).cross(tri[2] - tri[0])
                if nn.length < 1e-9:
                    continue
                nn.normalize()
                if nn.dot(sum(tri, Vector()) / 3 - c) < 0:
                    tri, nn = tri[::-1], -nn
                f = rng.uniform(0.6, 1.2)
                m.face([m.v(p) for p in tri], [(p.x * 3, p.z * 3) for p in tri], [mulc(mixc(deep, mixc(green, pale, 0.45), smooth01((p.z - c.z + 0.15) / 0.28)), f) for p in tri], "glow_green", [nn] * 3)
    tilt = Matrix.Rotation(0.32, 3, "X") @ Matrix.Rotation(0.2, 3, "Y")
    for a0, a1 in ((0.2, 2.0), (2.3, 4.3), (4.65, 6.1)):  # three pieces of a ring
        n = 9
        for i in range(n):
            t0, t1 = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
            p = lambda a, r, z: c + tilt @ Vector((math.cos(a) * r, math.sin(a) * r, z))
            for (r0, z0), (r1, z1), mt, cc in (((0.125, 0.016), (0.16, 0.016), "metal_gold", "#a87830"), ((0.16, -0.016), (0.125, -0.016), "metal_gold", "#7c5a24"),
                                             ((0.16, 0.016), (0.16, -0.016), "metal_gold", "#8c6428"), ((0.125, -0.016), (0.125, 0.016), "metal_gold", "#6c4c1c")):
                q = [p(t0, r0, z0), p(t0, r1, z1), p(t1, r1, z1), p(t1, r0, z0)]
                nn = (q[1] - q[0]).cross(q[2] - q[0]).normalized()
                mid = c + tilt @ Vector((math.cos((t0 + t1) / 2) * 0.1425, math.sin((t0 + t1) / 2) * 0.1425, 0))
                if nn.dot(sum(q, Vector()) / 4 - mid) < 0:
                    q, nn = q[::-1], -nn
                m.face([m.v(v) for v in q], [(v.x * 3, v.y * 3) for v in q], [mulc(C(cc), 0.85 + 0.4 * NB(v, 25)) for v in q], mt, [nn] * 4)
        for e, s in ((a0, -1), (a1, 1)):
            q = [p(e, 0.125, 0.016), p(e, 0.16, 0.016), p(e, 0.16, -0.016), p(e, 0.125, -0.016)]
            nn = tilt @ Vector((-math.sin(e), math.cos(e), 0)) * s
            if (q[1] - q[0]).cross(q[2] - q[0]).dot(nn) < 0:
                q = q[::-1]
            m.face([m.v(v) for v in q], [(0, 0), (0.1, 0), (0.1, 0.1), (0, 0.1)], [C("#b4b4a4")] * 4, "granite", [nn] * 4)
    for k in range(6):  # roots from below, branching like antlers
        a = k * math.tau / 6 + 0.3
        o = Vector((math.cos(a), math.sin(a), 0))
        pts = [o * 0.1 + UP * 0.008, o * 0.055 + UP * 0.03, o * 0.06 + UP * 0.075, o * 0.1 + UP * 0.14, o * 0.112 + UP * 0.21, o * (0.1 + 0.02 * (k % 2)) + UP * 0.29]
        pts = [Matrix.Rotation(0.16 * i, 3, "Z") @ q for i, q in enumerate(pts)]
        tube(m, pts, [0.008, 0.02, 0.018, 0.014, 0.01, 0.002], "bark_oak", sides=7, tex_w=0.12, tex_h=0.25, colfn=lambda f, th, co: mixc(C("#5c5a40"), C("#b0a484"), f))
        tube(m, [pts[3], pts[3] + o * 0.035 + UP * 0.03, pts[3] + o * 0.05 + UP * 0.075], [0.009, 0.007, 0.001], "bark_oak", sides=5, tex_w=0.12, tex_h=0.25, colfn=lambda f, th, co: C("#b0a484"))
        R.ring(m, rng, pts[1] + UP * 0.012, o + UP, 5, 0.055, 0.03, 0.4, "broad", C("#46662c"), C("#78984a"), segs=2, start=k)


# ================================================================ build

NEW = [wooden_log, branch, bark, resin, plant_fiber, dry_grass, pine_cone, raw_meat, animal_hide, small_hide, wolf_pelt, bear_hide, animal_bone, feather,
       spider_silk, venom_sac, monster_essence, ancient_fragment, slime_gel, ancient_bark, treant_core, guardian_core]
ITEMS = [("wood", R.drop(wood)), ("stone", T3.gen_drop_stone)] + R.DROPS + [(f.__name__, R.drop(f)) for f in NEW]
OLD_SEED = {"stone": "drop_stone"}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = next((a[5:].split(",") for a in argv if a.startswith("only=")), None)
    if "textures" in argv:
        R.make_atlas()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.data.images.load(os.path.join(W.PROJECT, "assets", "source_models", "creatures", "textures", "cr_fur.png"))
    W.OUT = OUT
    os.makedirs(OUT, exist_ok=True)
    for name, fn in ITEMS:
        if only and name not in only:
            continue
        m = fn(random.Random(zlib.crc32(("tool-" + OLD_SEED.get(name, name)).encode())))
        W.export(m.object(name, bpy.context.scene.collection))
        R.refresh(name)
        print("ITEM %-18s %6d tris" % (name, sum(len(f[0]) - 2 for f in m.faces)))


if __name__ == "__main__":
    main()

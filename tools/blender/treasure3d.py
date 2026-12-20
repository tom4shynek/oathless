"""Chests with their treasure, the unique finds (Content Bible, chapter 12) and the processed materials (5.1). Headless:
  Blender -b --factory-startup --python tools/blender/treasure3d.py -- [only=boss_chest,copper_ingot]
-> assets/source_models/chests/<id>.gltf: two nodes, `Body` (with what is inside) and `Lid`, whose origin is
   the hinge: turning the Lid about its x axis by -100 degrees opens the chest. Front = Godot +Z.
-> assets/source_models/items/<item id>.gltf for the finds and materials, at the size they are dropped in."""
import math
import os
import random
import sys
import zlib

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import items3d as I  # noqa: E402
import resources3d as R  # noqa: E402
import stations3d as ST  # noqa: E402
import wildwood as W  # noqa: E402
from items3d import NB, X, Y, lathe  # noqa: E402
from resources3d import ball, blade, crystal, glyph  # noqa: E402
from stations3d import IRON, STEEL, beam, cord, iron, knife, loft, strip  # noqa: E402
from wildwood import M, C, UP, mixc, mulc, path, tube, smooth01  # noqa: E402
from wildwood_build import _bm_box, place  # noqa: E402

CHEST_OUT = os.path.join(W.PROJECT, "assets", "source_models", "chests")
R.OWN.update({"glow_ruby": ("detail", False, 0.0, 0.12, "#a00c14", 0.35), "glow_corrupt": ("detail", False, 0.0, 0.5, "#7a20e0", 1.2),
              "loot_gold": ("detail", False, 1.0, 0.36, "#c88828", 0.16), "loot_steel": ("detail", False, 1.0, 0.3, None, 0), "loot_wood": ("detail", False, 0.0, 0.7, None, 0), "loot_glow": ("detail", False, 0.0, 0.12, "#ffffff", 0.25)})
GOLD, OLDGOLD, COPPER = C("#c89a48"), C("#8c6428"), C("#b0623a")


# ================================================================ parts

def gold(col=GOLD):
    return lambda co, n: mulc(col, 0.7 + 0.35 * max(0, n.z) + 0.5 * NB(co, 30))


def box(m, c, h, mat, col, rot=(0, 0, 0), bev=0.004, uv=0.4):
    place(m, _bm_box(h, min(bev, min(h) * 0.45), 1), mat, Vector(c), rot, col, uv=uv, sharp=math.radians(40))


def merge(m, fn, rng, mtx):
    """Another item's model put into this one."""
    o = M()
    fn(o, rng)
    k, r = len(m.verts), mtx.to_3x3().normalized()
    m.verts += [mtx @ v for v in o.verts]
    for idx, uv, col, mat, nrm in o.faces:
        m.faces.append((tuple(i + k for i in idx), uv, col, mat, None if nrm is None else tuple(r @ Vector(n) for n in nrm)))


def put(at, yaw=0.0, s=1.0, tilt=0.0):
    return Matrix.Translation(Vector(at)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(tilt, 4, "X") @ Matrix.Scale(s, 4)


def arch(d, rise, z0, n=7):
    """Cross-section of a lid from the front edge over the top to the back: (y, z)."""
    return [Vector((0, -math.cos(math.pi * k / n) * d / 2, z0 + math.sin(math.pi * k / n) ** 0.85 * rise)) for k in range(n + 1)]


def normals2(pts):
    out = []
    for k in range(len(pts)):
        t = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]).normalized()
        out.append(Vector((0, -t.z, t.y)))
    return out


def arch_band(m, x, half, pts, thick, mat, col, lift=0.0):
    """A strap lying over the cross-section `pts`."""
    bm = bmesh.new()
    ns = normals2(pts)
    rows = [[bm.verts.new(p + n * o + X * (x + s * half)) for s, o in ((-1, lift), (-1, lift + thick), (1, lift + thick), (1, lift))] for p, n in zip(pts, ns)]
    for a, b in zip(rows, rows[1:]):
        for k in range(4):
            bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    place(m, bm, mat, col=col, uv=0.4)


def arch_end(m, x, pts, thick, mat, col):
    """The half-round board that closes a lid."""
    bm = bmesh.new()
    a, b = ([bm.verts.new(p + X * (x + s * thick / 2)) for p in pts] for s in (-1, 1))
    bm.faces.new(a)
    bm.faces.new(b)
    for k in range(len(pts)):
        j = (k + 1) % len(pts)
        bm.faces.new((a[k], a[j], b[j], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    place(m, bm, mat, col=col, uv=0.6)


def boards(m, rng, w, d, z0, z1, rows, t, tint):
    """Four walls of planks and a floor."""
    h = (z1 - z0) / rows
    for j in range(rows):
        z = z0 + (j + 0.5) * h
        for s in (-1, 1):
            y, x = s * (d / 2 - t / 2), s * (w / 2 - t / 2)
            beam(m, rng, (-w / 2, y, z), (w / 2, y, z), h - 0.004, t, Y * s, tint, bevel=0.005, wear=0.7)
            beam(m, rng, (x, -d / 2 + t, z), (x, d / 2 - t, z), h - 0.004, t, X * s, tint, ends=False, bevel=0.005, wear=0.7)
    box(m, (0, 0, z0 + 0.012), (w / 2 - t, d / 2 - t, 0.01), "detail", C("#1c1510"))


def rivet(m, p, r=0.011, col=IRON, mat="metal_iron"):
    ball(m, Vector(p), r, col, mat, sub=1)


def coin(m, rng, at, axis, r=0.019, col=GOLD, mat="metal_gold"):
    c = mulc(col, rng.uniform(0.75, 1.15))
    lathe(m, at, [(0, -0.0022), (r, -0.0022), (r, 0.0026), (r * 0.82, 0.0026), (r * 0.78, 0.0014), (0, 0.0014)], lambda co, n: mulc(c, 0.85 + 0.5 * NB(co, 60)), mat, n=9, axis=axis)


def hoard(m, rng, c, reach, n, col=GOLD, mat="metal_gold"):
    """A mound of coins: reach = (x, y, height)."""
    c = Vector(c)
    top = lambda x, y: reach[2] * max(0.0, 1 - (x * x + y * y)) ** 0.7  # noqa: E731
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=12, y_segments=8, size=1)
    for v in bm.verts:
        v.co = c + Vector((v.co.x * reach[0], v.co.y * reach[1], top(v.co.x * 0.8, v.co.y * 0.8) - 0.008 + 0.006 * NB(v.co, 7)))
    bm.normal_update()
    place(m, bm, mat, col=lambda co, n_: mulc(OLDGOLD if col is GOLD else col, 0.45 + 0.7 * abs(NB(co, 70))), uv=0.3)
    for _ in range(n):
        x, y = rng.uniform(-0.92, 0.92), rng.uniform(-0.9, 0.9)
        coin(m, rng, c + Vector((x * reach[0], y * reach[1], top(x * 0.8, y * 0.8) + 0.002)), UP + Vector((rng.gauss(x * 0.3, 0.35), rng.gauss(y * 0.3, 0.35), 0)), rng.uniform(0.016, 0.021), col, mat)


def gem(m, at, d, r, col, mat, squash=0.62, n=8):
    """Cut stone with a flat table, its crown looking along d."""
    at, d = Vector(at), Vector(d).normalized()
    q = d.to_track_quat("Z", "Y").to_matrix()
    prof = [(0.0, -0.6), (0.9, -0.05), (1.0, 0.12), (0.58, squash), (0.0, squash)]
    pt = lambda j, k: at + q @ Vector((math.cos((k + 0.5 * (j == 3)) * math.tau / n) * prof[j][0] * r, math.sin((k + 0.5 * (j == 3)) * math.tau / n) * prof[j][0] * r, prof[j][1] * r))  # noqa: E731
    for j in range(4):
        for k in range(n):
            for tri in ((pt(j, k), pt(j, k + 1), pt(j + 1, k)), (pt(j, k + 1), pt(j + 1, k + 1), pt(j + 1, k))):
                nn = (tri[1] - tri[0]).cross(tri[2] - tri[0])
                if nn.length < 1e-12:
                    continue
                nn.normalize()
                f = 0.55 + 0.5 * abs(math.sin(k * 2.4 + j * 1.7)) + (0.35 if j == 3 else 0)
                m.face([m.v(p) for p in tri], [(0, 0), (0.1, 0), (0, 0.1)], [mulc(col, f)] * 3, mat, [nn] * 3)


def ribbon(m, prof, L, thick, mat, out, inn, wob=0.0, nx=6, at=Vector(), yaw=0.0):
    """A sheet whose (y, z) profile runs along `prof`, L wide in x; out = colour of its left side, inn of the other."""
    r = Matrix.Rotation(yaw, 3, "Z")
    pts = [Vector((0, a, b)) for a, b in prof]
    ns = normals2(pts)
    grid = []
    for i, (p, n) in enumerate(zip(pts, ns)):
        half = L / 2 + wob * NB((i * 0.35, 1, 0), 1.0, L * 9)
        grid.append([(Vector(at) + r @ (p + X * half * (2 * k / nx - 1) + n * 0.25 * wob * NB((k * 0.5, i * 0.3, 3), 1.0)), r @ n) for k in range(nx + 1)])
    for i in range(len(grid) - 1):
        for s, c in ((0.5, out), (-0.5, inn)):
            for k in range(nx):
                q = [grid[i][k], grid[i][k + 1], grid[i + 1][k + 1], grid[i + 1][k]]
                uv = [((k + a) / nx * L * 2.2, (i + b) * 0.06) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
                q = [(p + n * thick * s, n * (1 if s > 0 else -1)) for p, n in q]
                if (q[1][0] - q[0][0]).cross(q[2][0] - q[0][0]).dot(q[0][1]) < 0:
                    q, uv = q[::-1], uv[::-1]
                m.face([m.v(p) for p, _ in q], uv, [c(p) if callable(c) else mulc(c, 0.85 + 0.4 * NB(p, 12)) for p, _ in q], mat, [n for _, n in q])
        for k, sg in ((0, -1), (nx, 1)):
            a, b = grid[i][k], grid[i + 1][k]
            q = [a[0] + a[1] * thick / 2, b[0] + b[1] * thick / 2, b[0] - b[1] * thick / 2, a[0] - a[1] * thick / 2]
            side = r @ X * sg
            if (q[1] - q[0]).cross(q[2] - q[0]).dot(side) < 0:
                q = q[::-1]
            m.face([m.v(p) for p in q], [(0, 0), (0.1, 0), (0.1, 0.1), (0, 0.1)], [mulc(inn if not callable(inn) else C("#b09870"), 0.8)] * 4, mat, [side] * 4)


def vine(m, rng, pts, r, leaves=6, col="#6c5a44", tip="#8a7458", tones=("#4c6a2c", "#3c5626", "#6c7c38"), mat="bark_oak"):
    pts = [Vector(p) for p in pts]
    n = len(pts) - 1
    tube(m, pts, [r * (1 - 0.8 * k / n) for k in range(n + 1)], mat, sides=6, tex_w=0.12, tex_h=0.25, colfn=lambda f, th, co: mixc(C(col), C(tip), f))
    for _ in range(leaves):
        k = rng.randrange(1, n + 1)
        d = R.around(rng, 1, 0.5)
        c = C(rng.choice(tones))
        blade(m, pts[k], d, UP, rng.uniform(0.05, 0.085), rng.uniform(0.03, 0.045), "broad", mulc(c, 0.7), c, bend=0.4, segs=2)


# ================================================================ chests: fn(rng) -> body, lid, hinge

def wooden_chest(rng):
    """A forester's oak chest: round lid, iron straps, rope handles, moss at the foot."""
    b, l = M(), M()
    w, d, h, rise = 0.84, 0.5, 0.36, 0.15
    boards(b, rng, w, d, 0.04, h, 3, 0.032, "#a08a70")
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(b, (sx * (w / 2 - 0.045), sy * (d / 2 - 0.045), 0.026), (0.05, 0.05, 0.026), "timber", ST.wooden("#6a5848"))
            box(b, (sx * (w / 2 + 0.002), sy * (d / 2 - 0.02), 0.2), (0.006, 0.028, 0.16), "metal_iron", iron())
            box(b, (sx * (w / 2 - 0.02), sy * (d / 2 + 0.002), 0.2), (0.028, 0.006, 0.16), "metal_iron", iron())
        for y in (-d / 2 - 0.004, d / 2 + 0.004):
            box(b, (sx * 0.235, y, 0.2), (0.024, 0.006, 0.16), "metal_iron", iron())
            for z in (0.075, 0.2, 0.325):
                for x in (sx * 0.235, sx * (w / 2 - 0.02)):
                    rivet(b, (x, y + math.copysign(0.005, y), z), 0.009)
        x = sx * (w / 2 + 0.014)  # rope handle
        tube(b, [Vector((x + sx * 0.035 * math.sin(math.pi * k / 8), -0.085 + 0.17 * k / 8, 0.245 - 0.06 * math.sin(math.pi * k / 8))) for k in range(9)], [0.0115] * 9, "detail", sides=6,
             colfn=lambda f, th, co: mulc(C("#9a8258"), 0.75 + 0.3 * math.sin(f * 90 + th)))
        for y in (-0.085, 0.085):
            rivet(b, (x - sx * 0.004, y, 0.248), 0.018)
    box(b, (0, -d / 2 - 0.007, 0.29), (0.048, 0.008, 0.055), "metal_iron", iron())
    box(b, (0, -d / 2 - 0.015, 0.283), (0.007, 0.004, 0.016), "detail", C("#0c0a08"))
    # Inside: straw, firewood, stones, apples and a few coppers.
    box(b, (0, 0, 0.2), (w / 2 - 0.035, d / 2 - 0.035, 0.03), "detail", C("#5c4a28"))
    merge(b, I.dry_grass, rng, put((-0.08, 0.02, 0.22), 1.2, 0.95))
    merge(b, I.wood, rng, put((-0.2, 0.03, 0.225), 0.15, 0.62))
    for x, y in ((0.3, 0.1), (0.31, -0.05), (0.24, 0.14)):
        R.lump(b, rng, Vector((x, y, 0.26)), UP, 0.055, "granite", lambda co, n: mulc(C("#a4a6a0"), 0.6 + 0.5 * max(0, n.z)), cuts=8, stretch=(1.2, 1, 0.8))
    for x, y, c in ((0.08, -0.1, "#a82c1c"), (0.165, -0.12, "#b8481c"), (0.12, -0.02, "#94341c")):
        ball(b, Vector((x, y, 0.272)), 0.042, C(c), "gloss_berry", squash=0.9, top=mulc(C(c), 1.3))
        tube(b, [Vector((x, y, 0.305)), Vector((x + 0.006, y, 0.326))], [0.003, 0.002], "detail", sides=4, colfn=lambda f, th, co: C("#4a3420"))
    for _ in range(12):
        coin(b, rng, Vector((rng.uniform(-0.02, 0.28), rng.uniform(-0.19, -0.15), 0.245 + rng.random() * 0.012)), UP + R.around(rng, 0.35, 0), 0.019, COPPER, "metal_copper")
    ST.moss_tufts(b, rng, [(-w / 2, -d / 2, 0), (w / 2, d / 2, 0), (-w / 2, d / 2, 0), (w / 2, -0.1, 0)], 9)
    # Lid.
    pts = arch(d, rise, h + 0.004)
    for p, q in zip(pts, pts[1:]):
        mid, t = (p + q) / 2, (q - p).normalized()
        n = Vector((0, -t.z, t.y))
        beam(l, rng, mid - X * w / 2 - n * 0.013, mid + X * w / 2 - n * 0.013, (q - p).length * 1.03, 0.026, n, "#a89274", bevel=0.005, wear=0.5)
    for sx in (-1, 1):
        arch_end(l, sx * (w / 2 - 0.02), arch(d - 0.03, rise - 0.015, h + 0.004), 0.03, "timber", ST.wooden("#8a7660"))
        for x in (0.235, w / 2 - 0.02):
            arch_band(l, sx * x, 0.026, pts, 0.007, "metal_iron", iron(), 0.001)
            for k in (1, 3, 4, 6):
                rivet(l, pts[k] + normals2(pts)[k] * 0.01 + X * sx * x, 0.009)
    box(l, (0, -d / 2 - 0.012, h + 0.012), (0.026, 0.006, 0.05), "metal_iron", iron(C("#4c4d52")))
    rivet(l, (0, -d / 2 - 0.02, h + 0.04), 0.011)
    return b, l, Vector((0, d / 2, h))


def bandit_chest(rng):
    """Black oak strongbox: spiked straps, a fat padlock, red slashes of the gang, cloth hanging out."""
    b, l = M(), M()
    w, d, h = 0.94, 0.56, 0.4
    boards(b, rng, w, d, 0.03, h, 3, 0.04, "#5c4c42")
    dark = C("#2e2c2c")
    for z in (0.06, 0.37):
        for s in (-1, 1):
            box(b, (0, s * (d / 2 + 0.004), z), (w / 2 + 0.01, 0.007, 0.028), "metal_iron", iron(dark))
            box(b, (s * (w / 2 + 0.004), 0, z), (0.007, d / 2 + 0.01, 0.028), "metal_iron", iron(dark))
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(b, (sx * (w / 2 - 0.012), sy * (d / 2 - 0.012), 0.212), (0.026, 0.026, 0.2), "metal_iron", iron(dark), bev=0.008)
        box(b, (sx * 0.26, -d / 2 - 0.004, 0.215), (0.03, 0.007, 0.14), "metal_iron", iron(dark))
        for z in (0.06, 0.16, 0.27, 0.37):  # spikes
            p = Vector((sx * 0.26, -d / 2 - 0.008, z))
            tube(b, [p, p - Y * 0.018, p - Y * 0.042], [0.016, 0.011, 0.0012], "metal_iron", sides=6, colfn=lambda f, th, co: mixc(dark, STEEL, f))
        tube(b, [Vector((sx * (w / 2 + 0.016 + 0.045 * math.sin(math.pi * k / 10)), -0.1 * math.cos(math.pi * k / 10), 0.26 - 0.075 * math.sin(math.pi * k / 10))) for k in range(11)], [0.0105] * 11, "metal_iron",
             sides=6, colfn=lambda f, th, co: mulc(STEEL, 0.7))
        for y in (-0.1, 0.1):
            rivet(b, (sx * (w / 2 + 0.01), y, 0.262), 0.022, dark)
    for x in (-0.1, 0.0, 0.1):  # claw marks in red paint
        pts = [Vector((x + 0.03 - 0.06 * t, -d / 2 - 0.003, 0.305 - 0.2 * t)) for t in (0, 0.3, 0.7, 1)]
        for p, q, a, e in zip(pts, pts[1:], (0.004, 0.016, 0.012), (0.016, 0.012, 0.002)):
            m_ = [p - X * a, p + X * a, q + X * e, q - X * e]
            m_ = m_ if (m_[1] - m_[0]).cross(m_[2] - m_[0]).y < 0 else m_[::-1]
            b.face([b.v(v) for v in m_], [(0, 0), (0.1, 0), (0.1, 0.1), (0, 0.1)], [mulc(C("#8c1a12"), rng.uniform(0.7, 1.1)) for _ in m_], "detail", [-Y] * 4)
    # Plunder.
    hoard(b, rng, (0.0, 0.0, 0.27), (w / 2 - 0.045, d / 2 - 0.045, 0.09), 80)
    knife(b, Vector((-0.3, -0.12, 0.36)), Vector((0.9, 0.35, -0.05)), 0.34)
    merge(b, leather, rng, put((0.24, 0.07, 0.33), 0.5, 0.62))
    lathe(b, Vector((-0.2, 0.12, 0.33)), [(0, 0), (0.042, 0.0), (0.036, 0.01), (0.012, 0.02), (0.011, 0.055), (0.03, 0.072), (0.048, 0.1), (0.05, 0.14), (0.045, 0.14), (0.04, 0.1), (0, 0.08)], gold(), "metal_gold", n=14)
    for x, y, c, mt in ((0.05, -0.14, "#c01820", "glow_ruby"), (-0.06, -0.02, "#2c9c50", "glow_green"), (0.13, -0.17, "#4060d8", "glow_crystal"), (-0.33, 0.05, "#c01820", "glow_ruby")):
        gem(b, (x, y, 0.365), UP + R.around(rng, 0.5, 0), 0.026, C(c), mt)
    cloth = C("#6c1c18")  # a red rag caught on the edge
    ribbon(b, [(-0.12, 0.375), (-0.2, 0.395), (-0.262, 0.404), (-0.298, 0.39), (-0.305, 0.32), (-0.312, 0.25), (-0.306, 0.19)], 0.17, 0.004, "suede", cloth, mulc(cloth, 0.6), 0.1, at=(0.36, 0, 0.006))
    # Lid: slanted boards.
    pts = [Vector((0, y, z)) for y, z in ((-d / 2, h + 0.004), (-d / 2, h + 0.05), (-d / 2 + 0.13, h + 0.14), (d / 2 - 0.13, h + 0.14), (d / 2, h + 0.05), (d / 2, h + 0.004))]
    for p, q in zip(pts, pts[1:]):
        t = (q - p).normalized()
        n = Vector((0, -t.z, t.y))
        k = max(1, round((q - p).length / 0.13))
        for j in range(k):
            u, v = p.lerp(q, j / k), p.lerp(q, (j + 1) / k)
            beam(l, rng, (u + v) / 2 - X * w / 2 - n * 0.016, (u + v) / 2 + X * w / 2 - n * 0.016, (v - u).length, 0.032, n, "#64544a", bevel=0.005, wear=0.5)
    inner = [p + Vector((0, -p.y * 0.07, -0.008 if p.z > h + 0.02 else 0)) for p in pts]
    for sx in (-1, 1):
        arch_end(l, sx * (w / 2 - 0.02), inner, 0.034, "timber", ST.wooden("#4c4038"))
        for x in (0.26, w / 2 - 0.014):
            arch_band(l, sx * x, 0.03, pts, 0.009, "metal_iron", iron(dark), 0.001)
        for y in (-0.13, 0.0, 0.13):
            p = Vector((sx * 0.26, y, h + 0.147))
            tube(l, [p, p + UP * 0.02, p + UP * 0.046], [0.017, 0.012, 0.0012], "metal_iron", sides=6, colfn=lambda f, th, co: mixc(dark, STEEL, f))
    box(l, (0, -d / 2 - 0.008, h + 0.0), (0.04, 0.007, 0.065), "metal_iron", iron(C("#4a4a4c")))
    tube(l, [Vector((0.03 * math.cos(math.pi * k / 8), -d / 2 - 0.03, h - 0.045 + 0.035 * math.sin(math.pi * k / 8))) for k in range(9)], [0.0075] * 9, "metal_iron", sides=6, colfn=lambda f, th, co: STEEL)
    box(l, (0, -d / 2 - 0.032, h - 0.085), (0.047, 0.019, 0.043), "metal_iron", iron(C("#54504a")), bev=0.01)
    box(l, (0, -d / 2 - 0.053, h - 0.083), (0.0055, 0.003, 0.014), "detail", C("#080706"))
    return b, l, Vector((0, d / 2, h))


def ancient_chest(rng):
    """A casket of the old people: carved stone, gold edges, signs that still glow; roots have found it."""
    b, l = M(), M()
    w, d, h, t = 1.0, 0.6, 0.42, 0.07
    rock = W.rock_colour(rng, 0.35, "#b4b8b0")
    stone = lambda c, hh, rot=(0, 0, 0): place(b, _bm_box(hh, 0.012, 1, 0.003, rng), "stone_block", Vector(c), rot, rock, uv=0.9, sharp=math.radians(40))  # noqa: E731
    stone((0, 0, 0.035), (w / 2 + 0.035, d / 2 + 0.035, 0.035))
    for s in (-1, 1):
        stone((0, s * (d / 2 - t / 2), 0.24), (w / 2, t / 2, 0.18))
        stone((s * (w / 2 - t / 2), 0, 0.24), (t / 2, d / 2 - t, 0.18))
        for sy in (-1, 1):  # corner pillars
            stone((s * (w / 2 - 0.02), sy * (d / 2 - 0.02), 0.24), (0.045, 0.045, 0.172))
            box(b, (s * (w / 2 - 0.02), sy * (d / 2 - 0.02), 0.39), (0.049, 0.049, 0.011), "metal_gold", gold())
            box(b, (s * (w / 2 - 0.02), sy * (d / 2 - 0.02), 0.09), (0.049, 0.049, 0.011), "metal_gold", gold(OLDGOLD))
    for z, c in ((0.108, OLDGOLD), (0.372, GOLD)):
        for s in (-1, 1):
            box(b, (0, s * (d / 2 + 0.002), z), (w / 2 - 0.065, 0.006, 0.008), "metal_gold", gold(c))
            box(b, (s * (w / 2 + 0.002), 0, z), (0.006, d / 2 - 0.065, 0.008), "metal_gold", gold(c))
    for k in range(5):
        if k != 2:
            glyph(b, rng, Vector(((k - 2) * 0.165, -d / 2 + 0.002, 0.24)), X, UP, -Y, 0.062, 0.011)
    for s in (-1, 1):
        for y in (-0.1, 0.1):
            glyph(b, rng, Vector((s * (w / 2 - 0.002), y, 0.24)), Y * s, UP, X * s, 0.058, 0.011)
    c = Vector((0, -d / 2 - 0.002, 0.24))  # the lock: a gold sun with a crystal
    lathe(b, c, [(0.074, 0.0), (0.078, 0.01), (0.066, 0.016), (0.05, 0.01), (0, 0.01)], gold(), "metal_gold", n=20, axis=-Y)
    for k in range(10):
        a = k * math.tau / 10
        o = Vector((math.cos(a), 0, math.sin(a)))
        tube(b, [c + o * 0.072 - Y * 0.006, c + o * (0.1 if k % 2 else 0.115) - Y * 0.004], [0.009, 0.001], "metal_gold", sides=4, colfn=lambda f, th, co: GOLD)
    gem(b, c - Y * 0.014, -Y, 0.036, C("#1c8c78"), "glow_rune", n=6)
    # Crystals, gold and fragments of the old discs.
    hoard(b, rng, (0, 0, 0.29), (w / 2 - 0.075, d / 2 - 0.075, 0.07), 80)
    for x, y, L, r in ((-0.25, 0.06, 0.24, 0.036), (-0.31, 0.0, 0.17, 0.03), (-0.19, 0.1, 0.18, 0.028), (-0.24, -0.06, 0.13, 0.024), (-0.14, 0.04, 0.12, 0.022)):
        crystal(b, rng, Vector((x, y, 0.33)), UP + Vector((x + 0.23, y, 0)) * 2.4 + R.around(rng, 0.12, 0), L, r, C(R.HUES[0]))
    merge(b, I.ancient_fragment, rng, put((0.2, 0.05, 0.355), 0.3, 0.78, 0.5))
    vine(b, rng, [(w / 2 + 0.08, -d / 2 - 0.06, 0.0), (w / 2 + 0.045, -d / 2 - 0.02, 0.1), (w / 2 + 0.03, -0.16, 0.2), (w / 2 + 0.028, -0.05, 0.28), (w / 2 + 0.02, 0.08, 0.36)], 0.022, 9)
    vine(b, rng, [(-w / 2 - 0.1, -0.1, 0.0), (-w / 2 - 0.03, -d / 2 - 0.02, 0.08), (-w / 2 + 0.08, -d / 2 - 0.025, 0.13), (-w / 2 + 0.2, -d / 2 - 0.025, 0.1), (-w / 2 + 0.32, -d / 2 - 0.03, 0.14)], 0.02, 8)
    ST.moss_tufts(b, rng, [(-w / 2, -d / 2, 0), (w / 2, d / 2, 0), (w / 2, -d / 2, 0)], 7)
    # Lid: a low stone roof.
    z = h + 0.002
    place(l, _bm_box((w / 2 + 0.03, d / 2 + 0.03, 0.028), 0.01, 1, 0.003, rng), "stone_block", Vector((0, 0, z + 0.028)), col=rock, uv=0.9, sharp=math.radians(40))
    loft(l, [(w / 2, d / 2, z + 0.05, 0), (w / 2 - 0.03, d / 2 - 0.03, z + 0.075, 0), (w / 2 - 0.16, 0.09, z + 0.165, 0), (w / 2 - 0.19, 0.07, z + 0.175, 0)], "stone_block", rock)
    for s in (-1, 1):
        box(l, (0, s * (d / 2 + 0.032), z + 0.028), (w / 2 + 0.02, 0.005, 0.009), "metal_gold", gold())
        box(l, (s * (w / 2 + 0.032), 0, z + 0.028), (0.005, d / 2 + 0.02, 0.009), "metal_gold", gold())
    tube(l, [Vector((-w / 2 + 0.18, 0, z + 0.18)), Vector((w / 2 - 0.18, 0, z + 0.18))], [0.016, 0.016], "metal_gold", sides=8, colfn=lambda f, th, co: GOLD, cap0="point", cap1="point")
    n = Vector((0, -0.09, 0.19)).normalized()
    for k in range(4):
        glyph(l, rng, Vector(((k - 1.5) * 0.18, -d / 2 + 0.125, z + 0.118)), X, Vector((0, n.z, -n.y)), n, 0.044, 0.01)
    for x, y, r in ((-0.3, 0.1, 0.07), (0.26, 0.14, 0.055), (0.36, -0.14, 0.04)):
        ball(l, Vector((x, y, z + 0.175 - abs(y) * 0.42)), r, C("#4a5a26"), "detail", squash=0.2, top=C("#66762e"))
    return b, l, Vector((0, d / 2, h))


def boss_chest(rng):
    """The Forest Guardian's own: grown from black roots, bound in gold, antlers on the lid, its lock a green heart."""
    b, l = M(), M()
    w, d, h, rise = 1.16, 0.7, 0.46, 0.22
    tint = "#54463c"
    boards(b, rng, w, d, 0.05, h, 3, 0.05, tint)
    root = lambda f, th, co: mixc(C("#4c4036"), C("#7c6a54"), f)  # noqa: E731
    for sx in (-1, 1):
        for sy in (-1, 1):  # corner roots spread into feet
            p = Vector((sx * w / 2, sy * d / 2, 0))
            o = Vector((sx, sy, 0)).normalized()
            tube(b, [p + o * 0.15 + UP * 0.008, p + o * 0.06 + UP * 0.05, p + o * 0.005 + UP * 0.17, p + o * 0.012 + UP * 0.32, p - o * 0.01 + UP * h], [0.016, 0.042, 0.05, 0.043, 0.036], "bark_oak", sides=9, tex_w=0.25,
                 tex_h=0.5, colfn=root, cap1="point")
            for q in ((sx * 0.9, sy * 0.2), (sx * 0.2, sy * 0.9)):
                e = Vector((q[0], q[1], 0))
                tube(b, [p + UP * 0.07, p + e * 0.08 + UP * 0.035, p + e * 0.2 + UP * 0.003], [0.032, 0.022, 0.003], "bark_oak", sides=7, tex_w=0.2, tex_h=0.4, colfn=root)
        for k in range(3):  # roots weave over the front
            x0 = sx * (0.52 - 0.05 * k)
            pts = [Vector((x0, -d / 2 - 0.012, 0.06 + 0.13 * k)), Vector((sx * 0.38, -d / 2 - 0.022, 0.12 + 0.1 * k + 0.03 * math.sin(k * 3))), Vector((sx * 0.25, -d / 2 - 0.016, 0.16 + 0.07 * k - 0.02 * (k % 2))),
                   Vector((sx * 0.11, -d / 2 - 0.024, 0.2 + 0.045 * k))]
            tube(b, pts, [0.026, 0.022, 0.017, 0.009], "bark_oak", sides=7, tex_w=0.2, tex_h=0.4, colfn=root)
        for z in (0.1, 0.41):
            box(b, (sx * (w / 2 + 0.004), 0, z), (0.007, d / 2 - 0.03, 0.02), "metal_gold", gold(OLDGOLD))
        lathe(b, Vector((sx * (w / 2 + 0.008), 0, 0.26)), [(0.05, 0.0), (0.07, 0.0), (0.075, 0.014), (0.062, 0.02), (0.05, 0.014)], gold(), "metal_gold", n=18, axis=X * sx)
    for z, c in ((0.085, OLDGOLD), (0.435, GOLD)):
        for s in (-1, 1):
            box(b, (0, s * (d / 2 + 0.004), z), (w / 2 - 0.04, 0.008, 0.022), "metal_gold", gold(c))
    for k in range(9):  # corruption seeping between the boards
        x = rng.uniform(-0.5, 0.5)
        pts = path(Vector((x, -d / 2 - 0.004, rng.choice((0.19, 0.32)))), X * rng.choice((-1, 1)) + UP * rng.uniform(-0.3, 0.3), rng.uniform(0.08, 0.18), 5, rng, wobble=0.35)
        for p in pts:
            p.y = -d / 2 - 0.0035
        tube(b, pts, [0.001, 0.005, 0.006, 0.005, 0.003, 0.0008], "glow_corrupt", sides=5, colfn=lambda f, th, co: C("#5c1cb0"))
    # The Guardian's treasure.
    hoard(b, rng, (0, 0, 0.3), (w / 2 - 0.055, d / 2 - 0.055, 0.11), 105)
    merge(b, I.guardian_core, rng, put((0.0, 0.03, 0.385), 0.4, 0.9))
    merge(b, I.ancient_bark, rng, put((-0.34, 0.07, 0.38), 0.9, 0.62))
    merge(b, I.monster_essence, rng, put((0.35, 0.08, 0.37), 0.0, 0.75))
    for x, y, c, mt in ((0.2, -0.2, "#c01820", "glow_ruby"), (-0.17, -0.19, "#2c9c50", "glow_green"), (0.43, -0.16, "#4060d8", "glow_crystal"), (-0.42, -0.15, "#c01820", "glow_ruby"), (0.07, -0.25, "#2c9c50", "glow_green")):
        gem(b, (x, y, 0.392), UP + R.around(rng, 0.45, 0), 0.032, C(c), mt)
    ST.moss_tufts(b, rng, [(-w / 2, -d / 2, 0), (w / 2, d / 2, 0), (-w / 2, d / 2, 0)], 8)
    # Lid.
    pts = arch(d, rise, h + 0.004, 8)
    ns = normals2(pts)
    for p, q in zip(pts, pts[1:]):
        t = (q - p).normalized()
        n = Vector((0, -t.z, t.y))
        beam(l, rng, (p + q) / 2 - X * w / 2 - n * 0.018, (p + q) / 2 + X * w / 2 - n * 0.018, (q - p).length * 1.03, 0.036, n, tint, bevel=0.006, wear=0.8)
    for sx in (-1, 1):
        arch_end(l, sx * (w / 2 - 0.03), arch(d - 0.04, rise - 0.02, h + 0.004, 8), 0.045, "timber", ST.wooden("#40362e"))
        arch_band(l, sx * (w / 2 - 0.022), 0.03, pts, 0.01, "metal_gold", gold(OLDGOLD), 0.001)
        arch_band(l, sx * 0.2, 0.024, pts, 0.01, "metal_gold", gold(), 0.001)
        for k in range(1, 8):
            rivet(l, pts[k] + ns[k] * 0.012 + X * sx * (w / 2 - 0.022), 0.011, GOLD, "metal_gold")
        # Antlers sweep out of the lid to both sides.
        bone = lambda f, th, co: mixc(C("#6c5840"), C("#d0bf9a"), smooth01(f * 1.3))  # noqa: E731
        o = Vector((sx * 0.13, -0.16, h + rise * 0.86))
        main = [o, o + Vector((sx * 0.09, -0.04, 0.07)), o + Vector((sx * 0.21, -0.05, 0.11)), o + Vector((sx * 0.33, -0.02, 0.19)), o + Vector((sx * 0.38, 0.02, 0.31))]
        tube(l, main, [0.03, 0.026, 0.022, 0.016, 0.002], "detail", sides=8, tex_w=0.12, tex_h=0.25, colfn=bone)
        for k, v in ((1, (0.02, -0.09, 0.12)), (2, (0.04, -0.07, 0.15)), (3, (0.1, -0.03, 0.06))):
            v = Vector((sx * v[0], v[1], v[2]))
            tube(l, [main[k], main[k] + v * 0.55 - UP * 0.01, main[k] + v], [0.016, 0.0125, 0.0015], "detail", sides=6, tex_w=0.12, tex_h=0.25, colfn=bone)
        for k in range(3):  # roots over the lid
            x0 = sx * (0.27 + 0.1 * k)
            r_ = [pts[j] + ns[j] * 0.017 + X * (x0 + sx * 0.03 * math.sin(j * 1.7 + k * 2)) for j in range(1 + k % 2, 8)]
            tube(l, r_, [0.021 - 0.0018 * j for j in range(len(r_))], "bark_oak", sides=6, tex_w=0.2, tex_h=0.4, colfn=root)
    c = Vector((0, -d / 2 - 0.02, h + 0.015))  # the lock
    lathe(l, c, [(0.07, 0.0), (0.098, 0.0), (0.102, 0.018), (0.086, 0.03), (0.068, 0.022), (0, 0.016)], gold(), "metal_gold", n=24, axis=-Y)
    gem(l, c - Y * 0.024, -Y, 0.064, C("#28a04c"), "glow_green", n=8)
    for k in range(6):
        a = k * math.tau / 6 + 0.5
        o = Vector((math.cos(a), 0, math.sin(a)))
        s = Vector((-o.z, 0, o.x))
        tube(l, [c + o * 0.12 - Y * 0.012, c + o * 0.09 - Y * 0.034 + s * 0.02, c + o * 0.055 - Y * 0.05 + s * 0.028], [0.015, 0.012, 0.002], "bark_oak", sides=6, tex_w=0.12, tex_h=0.25, colfn=root)
    return b, l, Vector((0, d / 2, h))


def wardens_chest(rng):
    """The wardens' great chest in the Ancient Grove, as high as a man: pale elder wood on a plinth of carved stone, bound in gold, the stag of the
    wardens with a green stone between its antlers on the lid, roots of the grove round it, gold and old arms inside. Made small, then enlarged."""
    b, l = M(), M()
    w, d, h, rise, base = 1.32, 0.76, 0.66, 0.27, 0.12
    tint = "#a08a66"
    rock = W.rock_colour(rng, 0.45, "#b4b8b0")
    for hw, hd, z, t in ((w / 2 + 0.17, d / 2 + 0.17, 0.02, 0.034), (w / 2 + 0.085, d / 2 + 0.085, 0.085, 0.034)):  # two steps of cut stone
        n = 5 if z < 0.05 else 4
        for k in range(n):
            x = (k + 0.5) / n * 2 - 1
            place(b, _bm_box((hw / n * 0.985, hd, t), 0.009, 1, 0.003, rng), "stone_block", Vector((x * hw, rng.uniform(-0.004, 0.004), z)), (0, 0, 0), rock, uv=0.9, sharp=math.radians(40))
    for k in range(7):
        glyph(b, rng, Vector(((k - 3) * 0.2, -d / 2 - 0.087, 0.085)), X, UP, -Y, 0.042, 0.007)
    boards(b, rng, w, d, base, h, 4, 0.05, tint)
    root = lambda f, th, co: mixc(C("#6c5c48"), C("#a8946c"), f)  # noqa: E731
    for sx in (-1, 1):
        for sy in (-1, 1):  # corner posts shod in gold
            p = Vector((sx * w / 2, sy * d / 2, 0))
            box(b, p + UP * (base + h) / 2, (0.06, 0.06, (h - base) / 2), "timber", ST.wooden("#7c6848"), bev=0.012)
            for z, hh in ((base + 0.04, 0.045), (h - 0.035, 0.035), ((base + h) / 2, 0.016)):
                box(b, p + UP * z, (0.068, 0.068, hh), "metal_gold", gold(GOLD if hh > 0.02 else OLDGOLD), bev=0.008)
            for q in (-1, 1):
                rivet(b, p + Vector((q * 0.034, sy * 0.07, base + 0.04)), 0.011, GOLD, "metal_gold")
        for z in (base + 0.055, h - 0.04):
            box(b, (sx * (w / 2 + 0.01), 0, z), (0.01, d / 2 - 0.05, 0.026), "metal_gold", gold(OLDGOLD))
        lathe(b, Vector((sx * (w / 2 + 0.014), 0, 0.42)), [(0.075, 0.0), (0.105, 0.0), (0.112, 0.02), (0.094, 0.032), (0.075, 0.02)], gold(), "metal_gold", n=22, axis=X * sx)  # rings to carry it by
        tube(b, [Vector((sx * (w / 2 + 0.05 + 0.02 * math.sin(math.pi * k / 12)), -0.1 * math.cos(math.pi * k / 12), 0.42 - 0.15 * math.sin(math.pi * k / 12))) for k in range(13)], [0.017] * 13, "metal_gold", sides=8, colfn=lambda f, th, co: OLDGOLD)
    for z, c in ((base + 0.055, OLDGOLD), (h - 0.04, GOLD)):
        for s in (-1, 1):
            box(b, (0, s * (d / 2 + 0.01), z), (w / 2 - 0.05, 0.012, 0.028), "metal_gold", gold(c))
    for x in (-0.4, 0.4):  # straps down the front with the signs of the wardens
        box(b, (x, -d / 2 - 0.01, (base + h) / 2), (0.05, 0.012, (h - base) / 2 - 0.02), "metal_gold", gold(OLDGOLD))
        for z in (0.27, 0.39, 0.51):
            glyph(b, rng, Vector((x, -d / 2 - 0.021, z)), X, UP, -Y, 0.058, 0.009)
        for z in (0.21, 0.33, 0.45, 0.56):
            for q in (-1, 1):
                rivet(b, (x + q * 0.036, -d / 2 - 0.022, z), 0.0085, GOLD, "metal_gold")
    c = Vector((0, -d / 2 - 0.012, 0.36))  # a golden tree between the straps
    trunk = [c + Vector((0, -0.006, -0.17)), c + Vector((0.008, -0.012, -0.06)), c + Vector((-0.004, -0.012, 0.03))]
    tube(b, trunk, [0.026, 0.019, 0.015], "metal_gold", sides=8, colfn=lambda f, th, co: GOLD)
    for k in range(9):
        a = math.pi * (0.06 + 0.88 * k / 8)
        e = c + Vector((math.cos(a) * 0.23, -0.004, 0.03 + math.sin(a) * 0.15))
        m_ = trunk[-1].lerp(e, 0.5) + Vector((0, -0.008, 0.018))
        tube(b, [trunk[-1] - UP * 0.02, m_, e], [0.011, 0.009, 0.004], "metal_gold", sides=6, colfn=lambda f, th, co: GOLD)
        gem(b, e - Y * 0.006, -Y, 0.019, C("#2c9c50"), "glow_green", n=6)
    for k in range(7):
        a = -math.pi * (0.1 + 0.8 * k / 6)
        tube(b, [trunk[0] + UP * 0.02, trunk[0] + Vector((math.cos(a) * 0.1, 0, math.sin(a) * 0.015)), trunk[0] + Vector((math.cos(a) * 0.24, 0.004, math.sin(a) * 0.03))], [0.013, 0.009, 0.003], "metal_gold", sides=6, colfn=lambda f, th, co: OLDGOLD)
    # The grove has grown round it.
    for pts, r in (([(-0.95, -0.42, 0.0), (-0.8, -0.5, 0.06), (-0.71, -0.44, 0.2), (-0.7, -0.22, 0.34), (-0.71, 0.05, 0.4), (-0.74, 0.35, 0.3), (-0.9, 0.5, 0.02)], 0.045), ([(0.98, -0.3, 0.0), (0.82, -0.46, 0.05), (0.71, -0.45, 0.16), (0.58, -0.44, 0.2), (0.5, -0.43, 0.14), (0.42, -0.5, 0.04)], 0.036),
                   ([(0.9, 0.5, 0.0), (0.76, 0.42, 0.1), (0.72, 0.2, 0.25), (0.71, -0.05, 0.24), (0.8, -0.3, 0.04)], 0.04), ([(-0.6, -0.72, 0.0), (-0.5, -0.56, 0.05), (-0.34, -0.5, 0.06), (-0.2, -0.55, 0.02)], 0.026)):
        vine(b, rng, [Vector(p) for p in pts], r, 12)
    ST.moss_tufts(b, rng, [(-w / 2 - 0.1, -d / 2 - 0.1, 0.05), (w / 2 + 0.1, d / 2, 0.05), (-w / 2, d / 2 + 0.1, 0.05), (w / 2 + 0.12, -d / 2 - 0.12, 0.02), (-0.2, -d / 2 - 0.16, 0.02)], 10)
    # The treasure: its own materials, so that it goes when the chest is emptied.
    hoard(b, rng, (0, 0, 0.45), (w / 2 - 0.06, d / 2 - 0.06, 0.17), 170, GOLD, "loot_gold")
    for x, y, tilt, yaw, L, g in ((-0.3, 0.05, 0.5, 0.3, 0.42, "#2c9c50"), (0.2, 0.1, -0.42, -0.2, 0.46, "#c01820"), (0.38, -0.02, -0.75, 0.5, 0.36, "#4060d8")):  # swords thrust into the gold, hilts up
        ax = Vector((math.sin(tilt), 0.25 * math.sin(yaw), math.cos(tilt))).normalized()
        s_ = ax.cross(Y).normalized()
        o = Vector((x, y, 0.5))
        n0 = len(b.faces)
        beam(b, rng, o - ax * 0.06, o + ax * L * 0.45, 0.05, 0.008, Y, "#c8ccd0", bevel=0.002, wear=0.1)
        b.faces[n0:] = [(f[0], f[1], f[2], "loot_steel", *f[4:]) for f in b.faces[n0:]]
        q = o + ax * L * 0.45
        tube(b, [q - s_ * 0.085 + ax * 0.02, q, q + s_ * 0.085 + ax * 0.02], [0.008, 0.015, 0.008], "loot_gold", sides=8, colfn=lambda f, th, co: GOLD)
        tube(b, [q, q + ax * 0.13], [0.013, 0.012], "loot_wood", sides=8, colfn=lambda f, th, co: C("#4c2c1c"))
        gem(b, q + ax * 0.15, ax, 0.022, C(g), "loot_glow", n=6)
    for k in range(13):
        x, y = rng.uniform(-0.52, 0.52), rng.uniform(-0.28, 0.1)
        gem(b, (x, y, 0.47 + 0.15 * max(0, 1 - (x / 0.6) ** 2 - (y / 0.32) ** 2) ** 0.7), UP + R.around(rng, 0.45, 0), rng.uniform(0.022, 0.036), C(rng.choice(("#c01820", "#2c9c50", "#4060d8", "#d89020"))), "loot_glow")
    # Lid.
    pts = arch(d + 0.02, rise, h + 0.004, 10)
    ns = normals2(pts)
    for p, q in zip(pts, pts[1:]):
        t = (q - p).normalized()
        n = Vector((0, -t.z, t.y))
        beam(l, rng, (p + q) / 2 - X * w / 2 - n * 0.02, (p + q) / 2 + X * w / 2 - n * 0.02, (q - p).length * 1.03, 0.04, n, tint, bevel=0.007, wear=0.6)
    for sx in (-1, 1):
        arch_end(l, sx * (w / 2 - 0.03), arch(d - 0.03, rise - 0.02, h + 0.004, 10), 0.05, "timber", ST.wooden("#8c7650"))
        for x, hw, c in ((w / 2 - 0.03, 0.045, GOLD), (0.4, 0.04, OLDGOLD), (0.17, 0.022, OLDGOLD)):
            arch_band(l, sx * x, hw, pts, 0.013, "metal_gold", gold(c), 0.001)
            for k in range(1, 10):
                rivet(l, pts[k] + ns[k] * 0.016 + X * sx * x, 0.011 if hw > 0.03 else 0.007, GOLD, "metal_gold")
        rim = [Vector((sx * (w / 2 + 0.018), p.y, p.z)) for p in arch(d * 0.62, rise * 0.62, h + 0.03, 10)]
        tube(l, rim, [0.012] * len(rim), "metal_gold", sides=6, colfn=lambda f, th, co: GOLD)
        gem(l, (sx * (w / 2 + 0.01), 0, h + 0.1), X * sx, 0.042, C("#2c9c50"), "glow_green", n=8)
    box(l, (0, -d / 2 - 0.022, h + 0.024), (w / 2, 0.012, 0.022), "metal_gold", gold())
    # The stag over the lock.
    f = Vector((0, -d / 2 - 0.05, h + 0.06))
    lathe(l, f + Vector((0, 0.02, 0)), [(0.11, 0.0), (0.14, 0.0), (0.146, 0.02), (0.125, 0.034), (0.1, 0.024), (0, 0.02)], gold(), "metal_gold", n=28, axis=-Y)
    lathe(l, f + Vector((0, -0.02, 0.05)), [(0.0, -0.17), (0.026, -0.16), (0.036, -0.11), (0.056, -0.03), (0.062, 0.02), (0.045, 0.055), (0, 0.07)], lambda co, n: mulc(GOLD, 0.65 + 0.6 * NB(co, 30)), "metal_gold", n=16, bump=0.1, seed=2)
    gem(l, f + Vector((0, -0.078, 0.07)), Vector((0, -1, 0.35)), 0.026, C("#3cd060"), "glow_green", n=8)
    for sx in (-1, 1):
        ball(l, f + Vector((sx * 0.04, -0.062, 0.02)), 0.0095, C("#4cf080"), "glow_green", 1.0)
        tube(l, [f + Vector((sx * 0.05, -0.02, 0.08)), f + Vector((sx * 0.1, -0.02, 0.1)), f + Vector((sx * 0.15, -0.01, 0.085))], [0.016, 0.02, 0.003], "metal_gold", sides=7, colfn=lambda f_, th, co: GOLD)
        main = [f + Vector(v) for v in ((sx * 0.025, -0.02, 0.1), (sx * 0.07, -0.02, 0.18), (sx * 0.17, 0.01, 0.23), (sx * 0.25, 0.05, 0.31), (sx * 0.255, 0.09, 0.42))]
        tube(l, main, [0.021, 0.018, 0.0155, 0.012, 0.002], "metal_gold", sides=8, colfn=lambda f_, th, co: mixc(OLDGOLD, GOLD, f_))
        for k, v in ((1, (-0.02, -0.03, 0.12)), (2, (0.02, -0.02, 0.15)), (2, (0.12, -0.02, 0.02)), (3, (0.1, 0.0, 0.06)), (3, (-0.05, 0.0, 0.12))):
            v = Vector((sx * v[0], v[1], v[2]))
            tube(l, [main[k], main[k] + v * 0.55 - UP * 0.006, main[k] + v], [0.012, 0.0095, 0.0015], "metal_gold", sides=6, colfn=lambda f_, th, co: mixc(OLDGOLD, GOLD, f_))
    for pts_, r in (([(-0.7, -0.3, h + 0.02), (-0.62, -0.24, h + 0.2), (-0.5, -0.05, h + 0.285), (-0.3, 0.12, h + 0.27), (-0.1, 0.16, h + 0.26)], 0.026), ([(0.7, 0.28, h + 0.02), (0.6, 0.2, h + 0.22), (0.5, 0.0, h + 0.285), (0.3, -0.06, h + 0.283)], 0.024)):
        vine(l, rng, [Vector(p) for p in pts_], r, 11)
    k = 2.35
    tiled = {"timber", "stone_block", "bark_oak", "metal_gold", "loot_gold", "loot_steel"}
    for m in (b, l):
        m.verts = [v * k for v in m.verts]
        m.faces = [(i, [(u[0] * k, u[1] * k) for u in uv] if mat in tiled else uv, col, mat, nrm) for i, uv, col, mat, nrm in m.faces]
    return b, l, Vector((0, d / 2, h)) * k


# ================================================================ unique finds

def finger_ring(m, at, r, w, t, col, mat, tilt=0.18, n=30):
    """A band standing on the ground, its setting on top; returns (centre, up, front)."""
    rot = Matrix.Rotation(tilt, 3, "X")
    c = Vector(at) + rot @ UP * (r + t)
    ax = rot @ -Y
    lathe(m, c, [(r, -w), (r + t * 0.7, -w), (r + t, -w * 0.45), (r + t, w * 0.45), (r + t * 0.7, w), (r, w), (r, -w)], col, mat, n=n, axis=ax)
    return c, rot @ UP, ax


def ring_of_vitality(m, rng):
    """Warm gold, two leafed stems holding a blood-red stone."""
    c, up, fr = finger_ring(m, (0, 0, 0), 0.052, 0.011, 0.009, gold(), "metal_gold")
    top = c + up * 0.062
    lathe(m, top, [(0.0, -0.004), (0.02, 0.0), (0.029, 0.01), (0.031, 0.017), (0.026, 0.017), (0, 0.012)], gold(OLDGOLD), "metal_gold", n=16, axis=up)
    gem(m, top + up * 0.021, up, 0.027, C("#c01820"), "glow_ruby", 0.7, 10)
    for k in range(6):
        o = Matrix.Rotation(k * math.tau / 6, 3, up) @ X
        tube(m, [top + o * 0.028 + up * 0.004, top + o * 0.033 + up * 0.02, top + o * 0.022 + up * 0.032], [0.0052, 0.0045, 0.003], "metal_gold", sides=5, colfn=lambda f, th, co: GOLD, cap1="point")
    for sx in (-1, 1):
        for k in range(3):  # leaves climbing the band
            a = sx * (0.55 + 0.34 * k)
            on = lambda b, q: c + (Matrix.Rotation(b, 3, -fr) @ up) * q  # noqa: E731
            for s in (-1, 1):
                tube(m, [on(a, 0.06) + fr * s * 0.003, on(a - sx * 0.16, 0.0635) + fr * s * 0.008, on(a - sx * 0.34, 0.0625) + fr * s * 0.0125], [0.0025, 0.0056, 0.0008], "metal_gold", sides=5,
                     colfn=lambda f, th, co: mulc(GOLD, 0.8 + 0.3 * f))


def loop_cord(m, rng, top, reach, col, r=0.0045, n=22):
    """A thong lying on the ground in a loop that ends at `top`."""
    pts = []
    for k in range(n + 1):
        a = k / n * math.tau
        q = math.sin(a / 2)
        pts.append(Vector((top[0] + math.sin(a) * reach[0] * (0.75 + 0.25 * q), top[1] + (1 - math.cos(a)) / 2 * reach[1], r + (top[2] - r) * (1 - q) ** 3 + 0.004 * abs(NB((k * 0.4, 0, 0), 1)))))
    tube(m, pts, [r] * len(pts), "detail", sides=5, colfn=lambda f, th, co: mulc(C(col), 0.75 + 0.3 * math.sin(f * 220 + th)))


def hunters_pendant(m, rng):
    """A wolf's fang capped in bronze between two feathers and beads of bone."""
    loop_cord(m, rng, (0, 0.03, 0.022), (0.085, 0.16), "#5c3c24")
    f = [Vector((0, 0.03, 0.022)), Vector((0.002, -0.015, 0.027)), Vector((-0.006, -0.06, 0.024)), Vector((-0.024, -0.105, 0.012))]
    tube(m, f, [0.0155, 0.0175, 0.013, 0.001], "gloss_berry", sides=10, colfn=lambda f_, th, co: mixc(C("#8c7450"), C("#e0d2b0"), f_ * 1.2))
    lathe(m, f[0] - Y * 0.012, [(0, 0.03), (0.011, 0.026), (0.019, 0.012), (0.02, -0.006), (0.0175, -0.008)], gold(C("#a06c34")), "metal_copper", n=14, axis=Y)
    for k in range(3):
        I.lathe(m, f[0] - Y * (0.004 + 0.007 * k), [(0.0195, -0.0018), (0.0215, 0), (0.0195, 0.0018)], gold(C("#744820")), "metal_copper", n=14, axis=Y)
    for sx, col in ((-1, "#4c4038"), (1, "#8c3420")):
        a = Vector((sx * 0.032, 0.032, 0.016))
        blade(m, a, Vector((sx * 0.42, -1, 0)), UP, 0.13, 0.032, "feather", C(col), C("#d8ccb4"), bend=0.2, segs=4)
        for k, c in enumerate(("#d0c09c", "#2c7c70", "#d0c09c")):
            ball(m, Vector((sx * (0.026 + 0.013 * k), 0.034 + 0.016 * k, 0.018)), 0.0085, C(c), "gloss_berry", sub=2)


def forest_amulet(m, rng):
    """A disc of green bronze: oak leaves round a heart of living green."""
    loop_cord(m, rng, (0, 0.06, 0.018), (0.09, 0.17), "#3c4a28")
    c, t = Vector((0, 0, 0.012)), Matrix.Rotation(0.1, 3, "X")
    up = t @ UP
    old = lambda co, n: mixc(mulc(C("#a8824a"), 0.8 + 0.4 * NB(co, 30)), C("#4c8070"), smooth01(NB(co, 22, 4) * 2.2))  # noqa: E731
    lathe(m, c, [(0, -0.006), (0.066, -0.006), (0.073, 0.0), (0.073, 0.007), (0.066, 0.011), (0.058, 0.006), (0, 0.006)], old, "metal_gold", n=32, axis=up)
    lathe(m, c + Y * 0.08 + UP * 0.006, [(0.007, -0.004), (0.0125, -0.004), (0.0125, 0.004), (0.007, 0.004), (0.007, -0.004)], old, "metal_gold", n=12, axis=X)
    for k in range(8):
        o = t @ Vector((math.cos(k * math.tau / 8), math.sin(k * math.tau / 8), 0))
        blade(m, c + o * 0.024 + up * 0.008, o, up, 0.046, 0.033, "lobed", C("#8ca048"), C("#c4a850"), bend=-0.12, segs=2)
    gem(m, c + up * 0.014, up, 0.026, C("#28a04c"), "glow_green", 0.6, 8)
    lathe(m, c + up * 0.008, [(0.024, 0), (0.031, 0.0), (0.031, 0.007), (0.025, 0.01)], old, "metal_gold", n=20, axis=up)
    for k in range(12):
        o = t @ Vector((math.cos(k * math.tau / 12), math.sin(k * math.tau / 12), 0))
        ball(m, c + o * 0.066 + up * 0.011, 0.0042, GOLD, "metal_gold", sub=1)


def ancient_ring(m, rng):
    """Black stone in two golden rims, the signs of the old people burning in it; one edge has broken off."""
    dark = lambda co, n: mulc(C("#4c5058"), 0.7 + 0.6 * abs(NB(co, 28)))  # noqa: E731
    c, up, fr = finger_ring(m, (0, 0, 0), 0.05, 0.015, 0.0105, dark, "gloss_flint", 0.22, 36)
    for s in (-1, 1):
        lathe(m, c + fr * s * 0.0155, [(0.0495, -0.0035), (0.063, -0.0035), (0.064, 0.0), (0.063, 0.0035), (0.0495, 0.0035), (0.0495, -0.0035)], gold(), "metal_gold", n=36, axis=fr)
    for k in range(9):
        a = (k - 4) * 0.52
        o = Matrix.Rotation(a, 3, fr) @ up
        sd = fr.cross(o)
        I.glyph_amber(m, rng, c + o * 0.061, sd, fr, o, 0.0108, 0.0024)
    gem(m, c + up * 0.074, up, 0.0185, C("#d88020"), "glow_amber", 0.75, 6)
    for k in range(3):
        o = Matrix.Rotation(k * math.tau / 3 + 0.4, 3, up) @ X
        tube(m, [c + up * 0.058 + o * 0.018, c + up * 0.078 + o * 0.0185, c + up * 0.09 + o * 0.012], [0.006, 0.0045, 0.001], "metal_gold", sides=5, colfn=lambda f, th, co: GOLD)


def goblins_lucky_coin(m, rng):
    """Hammered by someone with no sense of proportion: a grinning goblin, a bite out of the rim, a hole for luck."""
    n, r = 40, 0.085
    t = Matrix.Rotation(0.1, 3, "X")
    up, at = t @ UP, Vector((0, 0, 0.02))

    def rim(k):
        a = k * math.tau / n
        q = r * (1 + 0.035 * NB((math.cos(a), math.sin(a), 0), 2.2, 5))
        bite = abs((a - 0.62 + math.pi) % math.tau - math.pi)
        return q * (1 - 0.2 * max(0.0, 1 - (bite / 0.24) ** 2))
    col = lambda co, n_: mulc(C("#c8963c"), 0.65 + 0.35 * max(0, n_.z) + 0.6 * NB(co, 24))  # noqa: E731
    bm = bmesh.new()
    rows = []
    for k_, z in ((0.0, -0.007), (1.0, -0.007), (1.04, 0.0), (1.0, 0.009), (0.87, 0.009), (0.83, 0.004), (0.0, 0.004)):
        rows.append([bm.verts.new(at + t @ Vector((math.cos(k * math.tau / n) * rim(k) * k_, math.sin(k * math.tau / n) * rim(k) * k_, z))) for k in range(n)])
    for a, b in zip(rows, rows[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    place(m, bm, "metal_gold", col=col, uv=0.3)
    f = lambda x, y, z=0.004: at + t @ Vector((x, y, z))  # noqa: E731
    lit = lambda co, n_: mulc(C("#e0b050"), 0.7 + 0.4 * max(0, n_.z))  # noqa: E731

    def blob(x, y, rx, ry, h, c=lit, mat="metal_gold", rot=0.0):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
        bmesh.ops.transform(bm, matrix=Matrix.Translation(f(x, y)) @ t.to_4x4() @ Matrix.Rotation(rot, 4, "Z") @ Matrix.Diagonal((rx, ry, h, 1)), verts=bm.verts)
        bm.normal_update()
        m.add_bm(bm, mat, lambda f_, l: (l.vert.co.x * 4, l.vert.co.y * 4), c)
        bm.free()
    blob(0, -0.005, 0.034, 0.037, 0.01)
    for s in (-1, 1):
        tube(m, [f(s * 0.024, 0.004, 0.007), f(s * 0.045, 0.014, 0.009), f(s * 0.066, 0.026, 0.006)], [0.011, 0.0085, 0.001], "metal_gold", sides=6, colfn=lambda f_, th, co: C("#dca848"))
        blob(s * 0.0135, 0.007, 0.0085, 0.007, 0.0125, lambda co, n_: C("#2c1c0c"), "detail", s * 0.35)
        ball(m, f(s * 0.0135, 0.006, 0.0155), 0.0036, C("#c01820"), "glow_ruby", sub=1)
        tube(m, [f(s * 0.004, 0.011, 0.012), f(s * 0.024, 0.021, 0.011)], [0.0038, 0.0025], "metal_gold", sides=5, colfn=lambda f_, th, co: C("#e0b050"))
    tube(m, [f(0, 0.01, 0.012), f(0.001, -0.003, 0.018), f(0, -0.011, 0.016)], [0.004, 0.006, 0.0072], "metal_gold", sides=7, colfn=lambda f_, th, co: C("#e0b050"), cap1="point")
    tube(m, [f(-0.02 + 0.04 * k / 6, -0.019 - 0.008 * math.sin(math.pi * k / 6), 0.0115) for k in range(7)], [0.0012] + [0.0032] * 5 + [0.0012], "detail", sides=5, colfn=lambda f_, th, co: C("#2c1c0c"))
    for x in (-0.011, -0.002, 0.008):
        tube(m, [f(x, -0.023, 0.013), f(x, -0.0175, 0.0145)], [0.003, 0.0008], "gloss_berry", sides=5, colfn=lambda f_, th, co: C("#e0d2b0"))
    blob(0, 0.058, 0.0085, 0.0085, 0.0012, lambda co, n_: C("#140e08"), "detail")
    th_ = [f(0, 0.058, 0.004), f(-0.004, 0.074, 0.016), f(-0.012, 0.095, 0.004), f(-0.03, 0.12, -0.006), f(-0.02, 0.15, -0.015)]
    th_[-1].z = th_[-2].z = 0.004
    tube(m, th_, [0.0042] * 5, "detail", sides=5, colfn=lambda f_, a, co: mulc(C("#8c2418"), 0.8 + 0.3 * math.sin(f_ * 160 + a)))


def guardians_heart(m, rng):
    """A heart of living green, grown over with roots, golden veins holding it together."""
    c = Vector((0, 0, 0.135))
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1)
    for v in bm.verts:
        p = v.co.copy()
        lobe = 0.2 * math.exp(-((abs(p.x) - 0.46) / 0.32) ** 2) * max(0, p.z)
        cleft = 0.4 * math.exp(-(p.x / 0.2) ** 2) * max(0, p.z) ** 2
        s = 1 - 0.5 * max(0, -p.z) ** 1.5
        v.co = c + Vector((p.x * 0.092 * s * (1 + 0.1 * (p.x > 0)), p.y * 0.07 * s, (p.z * (1.08 if p.z < 0 else 0.9) + lobe - cleft) * 0.092)) + p * 0.004 * NB(p, 4)
    bm.normal_update()
    m.add_bm(bm, "glow_green", lambda f, l: (l.vert.co.x * 4, l.vert.co.z * 4), lambda co, n: mixc(C("#011808"), C("#2ca050"), smooth01(0.05 + 1.9 * abs(NB(co, 15)) + 0.12 * n.z)))
    surf = [(v.co.copy(), v.normal.copy()) for v in bm.verts]
    bm.free()
    seat = lambda d: max(surf, key=lambda q: (q[0] - c).normalized().dot(Vector(d).normalized()))  # noqa: E731
    for a0, tw, r, mat, c0, c1 in ((0.3, 1.6, 0.0145, "bark_oak", "#5c5040", "#8c7a5c"), (2.2, -1.5, 0.013, "bark_oak", "#5c5040", "#8c7a5c"), (3.7, 1.4, 0.0145, "bark_oak", "#4c4434", "#8c7a5c"), (5.3, -1.7, 0.012, "bark_oak", "#5c5040", "#8c7a5c"),
                                   (1.2, 1.2, 0.0052, "metal_gold", "#c89a48", "#e0b860"), (4.5, -1.3, 0.0052, "metal_gold", "#c89a48", "#e0b860"), (5.9, 1.5, 0.0046, "metal_gold", "#c89a48", "#e0b860")):
        pts = []
        for k in range(11):
            la = (k / 10 - 0.5) * math.pi * 0.92
            a = a0 + tw * k / 10
            p, n = seat((math.cos(a) * math.cos(la), math.sin(a) * math.cos(la), math.sin(la)))
            pts.append(p + n * r * 0.45)
        tube(m, pts, [r * (1.1 - 0.06 * k) for k in range(11)], mat, sides=7, tex_w=0.12, tex_h=0.25, colfn=lambda f, th, co: mixc(C(c0), C(c1), f), cap1="point")
    for k, (x, h) in enumerate(((-0.03, 0.06), (0.022, 0.075), (0.05, 0.04))):  # cut vessels are broken twigs
        p = c + Vector((x, 0.01 * (k - 1), 0.06))
        tube(m, path(p, UP + X * x * 5, h, 3, rng, wobble=0.15), [0.016, 0.0135, 0.012, 0.0095], "bark_oak", sides=7, tex_w=0.12, tex_h=0.25, colfn=lambda f, th, co: C("#7c6c54"), cap1="broken", rng=rng)
    R.ring(m, rng, c + UP * 0.115 + X * 0.03, UP + X * 0.4, 4, 0.05, 0.026, 0.5, "broad", C("#46662c"), C("#7c9c4c"), segs=2)
    for k in range(5):
        o = Vector((math.cos(k * 1.257), math.sin(k * 1.257), 0))
        tube(m, [c - UP * 0.085 + o * 0.012, o * 0.055 + UP * 0.03, o * 0.095 + UP * 0.004], [0.012, 0.009, 0.001], "bark_oak", sides=6, tex_w=0.12, tex_h=0.25, colfn=lambda f, th, co: C("#6c5c48"))


def explorers_map(m, rng):
    """A half-unrolled chart of the forest: rivers, trees, a red cross."""
    L, r0 = 0.27, 0.019
    prof = []
    for k in range(17):  # roll at the back
        a = -math.pi / 2 + (16 - k) / 16 * 3.6 * math.pi / 2 * 1.6
        q = r0 * (0.55 + 0.45 * k / 16)
        prof.append((0.13 - math.cos(a + math.pi / 2) * 0 + math.sin(a + math.pi / 2) * q, r0 + 0.003 - math.cos(a + math.pi / 2) * q))
    flat = [(0.13 - 0.26 * t, 0.0095 + 0.006 * math.sin(t * 5)) for t in (0.12, 0.25, 0.4, 0.55, 0.7, 0.85, 0.94)]
    curl = [(-0.132, 0.005), (-0.147, 0.008), (-0.158, 0.018), (-0.157, 0.031), (-0.145, 0.037), (-0.134, 0.031)]
    paper = lambda p: mulc(mixc(C("#c8b084"), C("#7c5c38"), smooth01((abs(p.x) / (L / 2) - 0.72) * 2.2 + NB(p, 14) * 0.6)), 0.95 + 0.3 * NB(p, 40))  # noqa: E731
    ribbon(m, prof + flat + curl, L, 0.0022, "suede", paper, paper, 0.016, 8)
    z = lambda y: 0.0095 + 0.006 * math.sin((0.13 - y) / 0.26 * 5) + 0.0012  # noqa: E731

    def ink(pts, half, col="#3c2818"):
        strip(m, [Vector((x, y, z(y))) for x, y in pts], half, "detail", lambda p, n: C(col), 0.0006)
    ink([(-0.1, 0.07), (-0.07, 0.05), (-0.075, 0.02), (-0.04, 0.0), (-0.035, -0.04), (0.0, -0.07), (0.005, -0.1)], 0.0034, "#3c6470")
    for k in range(9):  # dotted way to the treasure
        t = k / 9
        x, y = -0.02 + 0.1 * t + 0.015 * math.sin(t * 7), -0.08 + 0.13 * t
        ink([(x, y), (x + 0.004, y + 0.007)], 0.0016, "#7c2014")
    for s in (-1, 1):
        ink([(0.083 - 0.013 * s, 0.047), (0.083 + 0.013 * s, 0.073)], 0.003, "#a01c14")
    for x, y in ((-0.1, -0.02), (-0.085, -0.045), (-0.108, -0.06), (-0.06, -0.07), (0.03, 0.03), (0.01, 0.055), (0.035, 0.07), (0.09, -0.03), (0.075, -0.055), (0.1, -0.07)):
        ink([(x, y - 0.006), (x, y)], 0.001)
        ink([(x, y), (x, y + 0.005), (x, y + 0.013)], 0.0046, "#3c4a28")
    for k in range(3):
        ink([(0.05 + 0.017 * k, -0.005), (0.058 + 0.017 * k, 0.011), (0.066 + 0.017 * k, -0.005)], 0.0013)
    lathe(m, Vector((L * 0.2, 0.13, r0 + 0.003)), [(r0 * 1.04, -0.006), (r0 * 1.12, -0.006), (r0 * 1.12, 0.006), (r0 * 1.04, 0.006)], lambda co, n: C("#7c1c18"), "suede", n=16, axis=X)
    ball(m, Vector((L * 0.2, 0.13 - r0 * 0.75, r0 * 1.9)), 0.0105, C("#a82018"), "gloss_wax", squash=0.6)


# ================================================================ pictures of the menu buttons (not items)

BRASS = gold(C("#c8963c"))


def hide(c, s=1.0):
    """Worn leather in one colour."""
    return lambda co, n=UP * 0.6: mulc(C(c), s * (0.72 + 0.32 * max(0, n.z) + 0.55 * NB(co, 16)))


def buckle(m, x, y, z, w=0.02, h=0.016):
    for a, b, c, d in ((0, h, w, 0.0038), (0, -h, w, 0.0038), (w, 0, 0.0038, h), (-w, 0, 0.0038, h), (0, 0, 0.003, h)):
        box(m, (x + a, y, z + b), (c, 0.005, d), "metal_gold", BRASS, bev=0.0015)


def backpack(m, rng):
    """A traveller's leather pack with brass buckles and a rolled blanket."""
    loft(m, [(0.1, 0.05, 0, 0), (0.135, 0.075, 0.016, 0), (0.15, 0.086, 0.07, 0), (0.152, 0.088, 0.14, 0), (0.142, 0.08, 0.22, 0), (0.12, 0.062, 0.275, 0), (0.09, 0.04, 0.288, 0)], "suede", hide("#a8683a"), sharp=70)
    flap = [(0.078, 0.235), (0.07, 0.28), (0.03, 0.3), (-0.03, 0.3), (-0.078, 0.278), (-0.1, 0.235), (-0.106, 0.19), (-0.104, 0.15)]
    ribbon(m, flap, 0.292, 0.012, "suede", hide("#7c4220"), hide("#7c4220"), 0.006, 8)
    loft(m, [(0.07, 0.02, 0.015, 0), (0.092, 0.032, 0.03, 0), (0.094, 0.034, 0.1, 0), (0.088, 0.028, 0.125, 0)], "suede", hide("#bc7c48"), at=Vector((0, -0.1, 0)), sharp=70)
    ribbon(m, [(-0.095, 0.134), (-0.132, 0.13), (-0.141, 0.11), (-0.14, 0.09)], 0.19, 0.008, "suede", hide("#8c4c28"), hide("#8c4c28"), 0.003, 6)
    for x in (-0.085, 0.085):
        st = [(0.0, 0.31), (-0.034, 0.31), (-0.084, 0.288), (-0.109, 0.238), (-0.116, 0.19), (-0.114, 0.14)]
        ribbon(m, st, 0.026, 0.006, "suede", hide("#e0b478"), hide("#e0b478"), 0, 2, at=Vector((x, 0, 0)))
        buckle(m, x, -0.122, 0.185)
    rivet(m, (0, -0.147, 0.1), 0.011, GOLD, "metal_gold")
    for s in (-1, 1):  # shoulder straps and side pouches
        tube(m, [Vector((s * q[0], q[1], q[2])) for q in ((0.1, 0.08, 0.27), (0.165, 0.1, 0.23), (0.18, 0.1, 0.14), (0.13, 0.08, 0.04))], [0.011] * 4, "suede", sides=8, colfn=lambda f, th, co: mulc(C("#8c5430"), 0.8 + 0.4 * NB(co, 18)))
        loft(m, [(0.022, 0.035, 0.03, 0), (0.033, 0.046, 0.045, 0), (0.033, 0.046, 0.11, 0), (0.026, 0.038, 0.13, 0)], "suede", hide("#94582e"), at=Vector((s * 0.165, -0.005, 0)), sharp=70)
    c = Vector((0, -0.005, 0.353))  # the blanket
    wool = lambda co, n: mulc(C("#5c8050") if abs(abs(co.x) - 0.145) > 0.012 else C("#e0c88c"), 0.8 + 0.3 * max(0, n.z) + 0.5 * NB(co, 30))
    lathe(m, c, [(0.012, -0.172), (0.03, -0.176), (0.032, -0.17), (0.036, -0.176), (0.05, -0.172)] + [(0.054, -0.16 + 0.32 * k / 24) for k in range(25)] + [(0.05, 0.172), (0.036, 0.176), (0.032, 0.17), (0.03, 0.176), (0.012, 0.172)], wool, "suede", n=26, axis=X, bump=0.03)
    for x in (-0.085, 0.085):
        lathe(m, c + X * x, [(0.053, -0.012), (0.061, -0.011), (0.061, 0.011), (0.053, 0.012)], hide("#e0b478"), "suede", n=24, axis=X)
        buckle(m, x, c.y - 0.062, c.z - 0.005, 0.016, 0.013)


def talent_book(m, rng):
    """A green book with a golden tree; its three gems are the warrior, the ranger and the survivor."""
    w, h, t = 0.12, 0.155, 0.034
    cover = hide("#48a890")
    for s in (-1, 1):
        box(m, (0, s * t, 0), (w, 0.0065, h), "suede", cover, bev=0.004)
    box(m, (0.0, 0, 0), (w - 0.012, t - 0.006, h - 0.01), "detail", lambda co, n: mulc(C("#e4d0a0"), 0.75 + 0.3 * math.sin(co.y * 1500) * (abs(n.y) < 0.5)), bev=0.001)
    tube(m, [Vector((-w, 0, -h)), Vector((-w, 0, h))], [t + 0.005] * 2, "suede", sides=18, colfn=lambda f, th, co: mulc(C("#38806e"), 0.9), cap0="flat", cap1="flat", cap_mat="suede")
    for z in (-0.11, -0.04, 0.04, 0.11):
        lathe(m, (-w, 0, z), [(t + 0.004, -0.007), (t + 0.01, -0.005), (t + 0.01, 0.005), (t + 0.004, 0.007)], BRASS, "metal_gold", n=24)
    y = -t - 0.0075
    for sx in (-1, 1):
        for sz in (-1, 1):  # corners
            x0 = sx * w if sx > 0 else -w + 0.03
            box(m, (x0 - sx * 0.018, y, sz * (h - 0.018)), (0.021, 0.004, 0.021), "metal_gold", BRASS, bev=0.003)
            rivet(m, (x0 - sx * 0.018, y - 0.005, sz * (h - 0.018)), 0.006, GOLD, "metal_gold")
    c = Vector((0.015, y, 0))
    g = lambda f, th, co: mulc(GOLD, 0.85 + 0.5 * NB(co, 30))
    P = lambda x, z: c + Vector((x * 1.35, -0.004, z * 1.55 - 0.008))
    tube(m, [P(0, -0.07), P(0.002, -0.03), P(0, 0.005), P(0, 0.05)], [0.02, 0.0155, 0.014, 0.01], "metal_gold", sides=8, colfn=g)
    for s in (-1, 1):
        tube(m, [P(0, -0.022), P(s * 0.028, -0.006), P(s * 0.047, 0.015), P(s * 0.05, 0.034)], [0.0135, 0.0125, 0.011, 0.009], "metal_gold", sides=8, colfn=g)
        tube(m, [P(0, -0.05), P(s * 0.018, -0.068), P(s * 0.045, -0.074)], [0.014, 0.011, 0.003], "metal_gold", sides=8, colfn=g)
    for x, z, col, mat in ((0, 0.062, "#58b8f0", "gloss_berry"), (-0.05, 0.04, "#f0702c", "gloss_berry"), (0.05, 0.04, "#98d048", "gloss_berry")):
        lathe(m, P(x, z), [(0.02, -0.002), (0.031, -0.002), (0.031, 0.007), (0.023, 0.01)], BRASS, "metal_gold", n=18, axis=-Y)
        gem(m, P(x, z) - Y * 0.004, -Y, 0.0245, C(col), mat, 0.7, 8)
    for z in (-0.06, 0.06):  # clasps
        box(m, (w + 0.002, 0, z), (0.007, t + 0.01, 0.014), "metal_gold", BRASS, bev=0.003)
        box(m, (w - 0.014, y - 0.001, z), (0.02, 0.004, 0.012), "metal_gold", BRASS, bev=0.003)


def quest_journal(m, rng):
    """The traveller's journal: worn brown leather, a strap with a brass buckle, a red ribbon and a quill under the strap."""
    w, h, t = 0.115, 0.155, 0.03
    for sy in (-1, 1):
        box(m, (0, sy * t, 0), (w, 0.006, h), "suede", hide("#7a4a2a"), bev=0.004)
    box(m, (0.004, 0, 0), (w - 0.01, t - 0.005, h - 0.01), "detail", lambda co, n: mulc(C("#e8d6a8"), 0.72 + 0.3 * math.sin(co.y * 1400) * (abs(n.y) < 0.5)), bev=0.001)
    tube(m, [Vector((-w, 0, -h)), Vector((-w, 0, h))], [t + 0.005] * 2, "suede", sides=18, colfn=lambda f, th, co: mulc(C("#5c3420"), 0.9), cap0="flat", cap1="flat", cap_mat="suede")
    for z in (-0.105, 0.105):  # bands on the spine
        lathe(m, (-w, 0, z), [(t + 0.004, -0.006), (t + 0.009, -0.004), (t + 0.009, 0.004), (t + 0.004, 0.006)], hide("#3c2014"), "suede", n=20)
    y = -t - 0.0065
    # a darker panel tooled into the cover, with a little brass compass rose in its middle
    box(m, (0.006, y + 0.0005, 0.01), (w - 0.03, 0.0015, h - 0.035), "suede", hide("#5c3420"), bev=0.001)
    c = Vector((-0.025, y - 0.002, 0.065))
    lathe(m, c, [(0.0, -0.0015), (0.026, -0.0015), (0.026, 0.002), (0.02, 0.004), (0.0, 0.004)], BRASS, "metal_gold", n=24, axis=-Y)
    for k in range(4):
        a = k * math.pi / 2
        d = Vector((math.cos(a), 0, math.sin(a)))
        s = Vector((-d.z, 0, d.x))
        tip, side = c + d * 0.036 - Y * 0.004, s * 0.008
        m.face([m.v(c - Y * 0.006 + side), m.v(tip), m.v(c - Y * 0.006 - side)], [(0, 0), (0.5, 1), (1, 0)], [GOLD] * 3, "metal_gold", [-Y] * 3)
    gem(m, c - Y * 0.006, -Y, 0.009, C("#58b8f0"), "gloss_berry", 0.7, 8)
    # the strap round the book and its buckle
    strap = hide("#3c2414")
    for sy in (-1, 1):
        box(m, (0.0, sy * (t + 0.0075), -0.07), (w + 0.004, 0.0025, 0.016), "suede", strap, bev=0.001)
    box(m, (w + 0.006, 0, -0.07), (0.0035, t + 0.01, 0.016), "suede", strap, bev=0.001)
    buckle(m, 0.06, y - 0.004, -0.07, 0.02, 0.019)
    # the red ribbon hanging out at the foot
    ribbon(m, [(-0.002, -h), (0.0, -h - 0.03), (-0.004, -h - 0.055)], 0.012, 0.0015, "suede", C("#a02820"), C("#7c1a14"), 0.004, 3, at=Vector((0.05, 0, 0)))
    # the quill, tucked under the strap
    a, b = Vector((-0.02, y - 0.012, -0.15)), Vector((0.13, y - 0.016, 0.15))
    d = (b - a).normalized()
    tube(m, [a, a + d * 0.06, b], [0.0028, 0.0034, 0.0016], "detail", sides=6, colfn=lambda f, th, co: C("#efe4c8"))
    vane = lambda p, n: mulc(mixc(C("#f4efe2"), C("#9a8c78"), smooth01(NB(p, 60) + 0.3)), 0.85 + 0.2 * max(0, -n.y))
    pts = [a + d * (0.09 + 0.25 * k / 6) for k in range(7)]
    for k, half in enumerate((0.008, 0.016, 0.02, 0.021, 0.019, 0.014, 0.006)[:-1]):
        strip(m, [pts[k], pts[k + 1]], half, "detail", vane, thick=0.0012, side=Vector((-d.z, 0, d.x)))
    ball(m, a + d * 0.002, 0.004, C("#2a2a30"), "gloss_berry", squash=1.0, sub=1)


# ================================================================ processed materials

def leather(m, rng):
    """Two folded hides and a rolled one, tanned and oiled, tied with a thong."""
    z = 0.0
    for k, (c, i, L, w) in enumerate((("#8a5430", "#b08a60", 0.34, 0.125), ("#6c3c20", "#9c7248", 0.32, 0.118))):
        t, gap = 0.009, 0.013
        prof = []
        for j in range(3):  # folded in three
            y0, y1 = (-w, w) if j % 2 == 0 else (w, -w)
            zz = z + t / 2 + 0.002 + j * gap
            prof += [(y0 + (y1 - y0) * q, zz + 0.003 * math.sin(q * 5 + k + j)) for q in (0.0, 0.2, 0.5, 0.8, 1.0)]
            if j < 2:
                prof.append((y1 * 1.07, zz + gap / 2))
        ribbon(m, prof, L, t, "suede", C(c), C(i), 0.035, 7, yaw=0.12 * (k * 2 - 1))
        z += 3 * gap + 0.004
    turns, n, spiral = 2.4, 34, []
    for k in range(n + 1):
        a, q = k / n * turns * math.tau, 0.012 + 0.029 * k / n
        spiral.append((math.cos(a) * q, z + 0.05 + math.sin(a) * q))
    ribbon(m, spiral, 0.29, 0.0085, "suede", C("#c09a6c"), C("#7c4826"), 0.03, 6, yaw=0.3)
    ax = Matrix.Rotation(0.3, 3, "Z") @ X
    for s in (-1, 1):
        cord(m, Vector((0, 0, z + 0.05)) + ax * s * 0.075, ax, 0.05, 3, 0.0045, "#3c2416")


def ingot(m, rng, at, yaw, mat, col, s=1.0, mark=True):
    at = Vector(at)
    seed = rng.uniform(0, 90)
    tone = lambda co, n: mulc(col, (0.62 + 0.4 * max(0, n.z)) * (0.95 + 0.55 * NB(co, 26, seed)))  # noqa: E731
    loft(m, [(0.108 * s, 0.05 * s, 0.0, 0), (0.111 * s, 0.053 * s, 0.006 * s, 0), (0.093 * s, 0.037 * s, 0.05 * s, 0), (0.087 * s, 0.032 * s, 0.054 * s, 0)], mat, tone, at, yaw, 25)
    if mark:  # the smith's tree
        r = Matrix.Rotation(yaw, 3, "Z")
        for a, b in (((-0.04, 0), (0.03, 0)), ((-0.005, 0), (0.028, 0.016)), ((-0.005, 0), (0.028, -0.016)), ((-0.03, 0), (-0.045, 0.012)), ((-0.03, 0), (-0.045, -0.012))):
            strip(m, [at + r @ Vector((p[0] * s, p[1] * s, 0.0542 * s)) for p in (a, b)], 0.0026 * s, "detail", lambda p, n: mulc(col, 0.16), 0.0005)


def copper_ingot(m, rng):
    """Three warm bars with a little green in the corners."""
    c = C("#c8744a")
    ingot(m, rng, (0.0, -0.058, 0), 0.04, "metal_copper", c)
    ingot(m, rng, (0.006, 0.058, 0), -0.05, "metal_copper", mulc(c, 0.88))
    ingot(m, rng, (0, 0.0, 0.0545), 0.45, "metal_copper", mulc(c, 1.08))


def iron_ingot(m, rng):
    """Three bars of grey bloom iron, one still showing the hammer."""
    c = C("#7c7f86")
    ingot(m, rng, (0.0, -0.058, 0), -0.05, "metal_iron", c)
    ingot(m, rng, (-0.006, 0.058, 0), 0.04, "metal_iron", mulc(c, 0.85))
    ingot(m, rng, (0, 0.0, 0.0545), -0.4, "metal_iron", mulc(c, 1.12))


def wood_plank(m, rng):
    """Sawn boards, pale and straight, tied into a bundle."""
    for k, (y, z, a, c) in enumerate(((-0.066, 0.018, 0.01, "#d8c09a"), (0.066, 0.018, -0.015, "#c8ac84"), (0.0, 0.053, 0.03, "#e0caa4"))):
        d = Vector((math.cos(a), math.sin(a), 0))
        o = Vector((rng.uniform(-0.02, 0.02), y, z))
        beam(m, rng, o - d * 0.36, o + d * 0.36, 0.125, 0.032, UP, c, bevel=0.004, wear=0.5)
    for x in (-0.2, 0.2):
        for j in range(3):
            q = x + j * 0.011
            loop = [(-0.134, 0.004), (-0.134, 0.034), (-0.068, 0.074), (0.068, 0.074), (0.134, 0.034), (0.134, 0.004), (-0.134, 0.004)]
            tube(m, [Vector((q + 0.004 * math.sin(k * 2 + j), yy, zz)) for k, (yy, zz) in enumerate(loop)], [0.0056] * 7, "detail", sides=5, colfn=lambda f, th, co: mulc(C("#a08858"), 0.75 + 0.3 * math.sin(f * 190 + th)))
        ball(m, Vector((x + 0.011, -0.04, 0.078)), 0.013, C("#a08858"), "detail", squash=0.7)


def monster_glue(m, rng):
    """A clay pot of green glue that has got everywhere, the brush stuck in it."""
    clay = lambda co, n: mulc(mixc(C("#8c5c3c"), C("#5c3c2a"), smooth01(NB(co, 12) + 0.4)), 0.75 + 0.3 * n.z)  # noqa: E731
    lathe(m, (0, 0, 0), [(0, 0), (0.06, 0.0), (0.082, 0.03), (0.088, 0.07), (0.075, 0.108), (0.062, 0.122), (0.074, 0.136), (0.074, 0.145), (0.06, 0.146), (0.055, 0.126)], clay, "detail", n=24, bump=0.03)
    g, p = C("#3c6c10"), C("#84b030")
    goo = lambda co, n: mixc(g, p, smooth01(0.2 + 0.6 * max(0, n.z) + NB(co, 30)))  # noqa: E731
    lathe(m, (0, 0, 0.128), [(0.062, 0.0), (0.05, 0.012), (0.02, 0.018), (0, 0.019)], goo, "gloss_sac", n=20, bump=0.08)
    for a, L, r in ((-1.9, 0.125, 0.017), (-1.35, 0.08, 0.012), (-0.5, 0.1, 0.0145), (2.6, 0.09, 0.015), (1.2, 0.06, 0.012)):  # drips over the rim
        o = Vector((math.cos(a), math.sin(a), 0))
        prof = [(0.055, 0.141), (0.068, 0.1475), (0.0765, 0.143), (0.074, 0.13), (0.07, 0.119), (0.078, 0.106), (0.0865, 0.09), (0.089, 0.072), (0.087, 0.052), (0.081, 0.034), (0.072, 0.018)]
        pts = [o * q + UP * z for q, z in prof if z > 0.148 - L]
        n = len(pts) - 1
        tube(m, pts, [r * (0.82 - 0.3 * math.sin(math.pi * k / n)) for k in range(n + 1)], "gloss_sac", sides=9, colfn=lambda f, th, co: mixc(g, p, 0.25 + 0.4 * math.sin(th) ** 2))
        ball(m, pts[-1] + o * 0.001, r * 0.92, g, "gloss_sac", squash=1.25, top=p)
    for x, y, r in ((-0.05, -0.105, 0.032), (0.085, -0.075, 0.02), (-0.1, 0.05, 0.022)):
        lathe(m, (x, y, 0), [(0, 0.0), (r, 0.0), (r * 1.05, r * 0.16), (r * 0.7, r * 0.34), (0, r * 0.4)], goo, "gloss_sac", n=16, bump=0.15, seed=x * 90)
    a, b = Vector((0.005, 0.01, 0.13)), Vector((0.085, 0.045, 0.265))
    tube(m, [a, (a + b) / 2 + UP * 0.004, b], [0.0085, 0.0075, 0.0095], "bark_dead", sides=7, colfn=lambda f, th, co: C("#b89870"), cap1="flat")
    tube(m, [a + (b - a) * 0.05, a + (b - a) * 0.28, a + (b - a) * 0.36], [0.015, 0.0115, 0.0085], "gloss_sac", sides=8, colfn=lambda f, th, co: mixc(g, p, 0.5))
    cord(m, Vector((0, 0, 0.1235)), UP, 0.064, 3, 0.0042, "#a08858")


CHESTS = [wooden_chest, bandit_chest, ancient_chest, boss_chest, wardens_chest]
FINDS = [ring_of_vitality, hunters_pendant, forest_amulet, ancient_ring, goblins_lucky_coin, guardians_heart, explorers_map]
MATERIALS = [leather, copper_ingot, iron_ingot, wood_plank, monster_glue]
MENU = [backpack, talent_book, quest_journal]


def export_chest(name, b, l, hinge):
    coll = bpy.context.scene.collection
    l.verts = [v - hinge for v in l.verts]
    body, lid = b.object("Body", coll), l.object("Lid", coll)
    lid.location = hinge
    bpy.ops.object.select_all(action="DESELECT")
    for o in (body, lid):
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(CHEST_OUT, name + ".gltf"), export_format="GLTF_SEPARATE", export_texture_dir="textures", use_selection=True, export_apply=True,
                              export_vertex_color="MATERIAL", export_normals=True, export_yup=True, export_extras=False, export_cameras=False, export_lights=False)
    print("CHEST %-16s %6d tris" % (name, sum(len(f[0]) - 2 for f in b.faces + l.faces)), [round(x, 2) for x in body.dimensions])
    for o in (body, lid):
        bpy.data.objects.remove(o)
    bpy.context.view_layer.update()


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = next((a[5:].split(",") for a in argv if a.startswith("only=")), None)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.data.images.load(os.path.join(W.PROJECT, "assets", "source_models", "creatures", "textures", "cr_fur.png"))
    os.makedirs(CHEST_OUT, exist_ok=True)
    W.OUT = I.OUT
    for fn in CHESTS + FINDS + MATERIALS + MENU:
        name = fn.__name__
        if only and name not in only:
            continue
        rng = random.Random(zlib.crc32(("treasure-" + name).encode()))
        if fn in CHESTS:
            export_chest(name, *fn(rng))
        else:
            m = M()
            fn(m, rng)
            ob = m.object(name, bpy.context.scene.collection)
            W.export(ob)
            print("ITEM  %-18s %6d tris" % (name, sum(len(f[0]) - 2 for f in m.faces)), [round(x, 2) for x in ob.dimensions])
        R.refresh(name)


if __name__ == "__main__":
    main()

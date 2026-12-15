"""Goblin encampment kit – palisade, gate, hide tents, the chief's long hut, a
watchtower, totems, a fire pit, spike barricades, drying racks, banners and
bone piles (Blender 5.x, headless).

Made in the Wildwood 3D kit's realistic language so the camp sits in the same
forest: sun-greyed debarked logs (bark_dead + log_col), old thatch, rough
granite, plus three new photographic textures in wildwood_tex style – patched
and stitched animal hide, coarse rust-red goblin cloth (the goblins' own
colour) and weathered bone. Fronts face Blender -Y (= Godot +Z), like the huts.

Writes into assets/source_models/wildwood_3d (catalog.json is merged), as
families gob_* that ForestSettlement's goblin encampment places.

Usage:
  Blender -b --factory-startup --python tools/blender/goblin_camp.py -- [textures] [models] [only=gob_tent,gob_gate]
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
import wildwood_build as B  # noqa: E402  (sets W.OUT / materials for the 3D kit)
from wildwood import M, C, UP, mixc, mulc, tube, card, rand_unit, leafc, facing, box_uv, smooth01  # noqa: E402
from wildwood_tex import F, rgb, smooth, lerp, fbm, voronoi, relief  # noqa: E402
from wildwood_build import _bm_box, _bm_cyl, place, weathered, log_col, log_between, stone_course_block  # noqa: E402

W.MATERIALS.update({"hide": ("hide", False), "gob_cloth": ("gob_cloth", False), "bone": ("bone", False)})

RED = "#a8483a"      # goblin cloth tint (multiplied over the rust texture)
OCHRE = "#b0643a"
SOOT = "#2a2622"
BONE = "#e2d8c4"


# ================================================================ textures

def tex_hide(rng, h=1024, w=1024):
    """Patchwork of tanned hides: pieces in brown, tan and grey, short fur
    streaks, scuffs, dark seams with stitches."""
    f1, f2, cid = voronoi(h, w, 28, rng, sx=1.0, sy=1.3)
    tone = ((cid.astype(F) * 0.6180339) % 1.0)
    pal = [rgb("#6e5a46"), rgb("#8a7458"), rgb("#66605a"), rgb("#7a6250"), rgb("#94806a")]
    col = np.zeros((h, w, 3), F)
    for k, c in enumerate(pal):
        sel = ((tone * len(pal)).astype(int) == k)[..., None]
        col = np.where(sel, c, col)
    fur = fbm(h, w, 40, rng, octaves=4, aspect=(0.25, 2.5))
    blot = fbm(h, w, 6, rng, octaves=4)
    fine = fbm(h, w, 90, rng, octaves=2)
    col = col * (0.78 + 0.3 * fur)[..., None] * (0.9 + 0.15 * fine)[..., None]
    col = lerp(col, rgb("#3a2c20"), smooth(0.62, 0.9, blot) * 0.45)       # damp / smoke stains
    col = lerp(col, rgb("#c4b498"), smooth(0.8, 0.95, fbm(h, w, 12, rng, octaves=3)) * 0.35)  # scuffs
    edge = f2 - f1
    seam = smooth(0.0, 0.012, edge)
    yy, xx = np.mgrid[0:h, 0:w].astype(F)
    band = smooth(0.012, 0.018, edge) * smooth(0.034, 0.026, edge)
    stitch = band * smooth(0.55, 0.8, np.sin((xx + yy) * 0.55)) * 0.9
    col = lerp(col, rgb("#2a1e16"), stitch)
    col = lerp(rgb("#1a120c"), col, 0.25 + 0.75 * seam)
    height = seam * (0.6 + 0.25 * fur + 0.15 * blot) - stitch * 0.2
    return relief(col, height, 1.4, ao=0.25)


def tex_gob_cloth(rng, h=1024, w=1024):
    """Coarse home-woven cloth, rust red gone brown with smoke and mud, thin
    worn patches."""
    yy, xx = np.mgrid[0:h, 0:w].astype(F)
    n = 96
    wx = 0.5 + 0.5 * np.sin(xx / w * n * math.tau)
    wy = 0.5 + 0.5 * np.sin(yy / h * n * math.tau)
    checker = (np.floor(xx / w * n) + np.floor(yy / h * n)) % 2
    weave = np.where(checker > 0, wx, wy)
    slub = fbm(h, w, 30, rng, octaves=3, aspect=(4.0, 0.25))
    big = fbm(h, w, 5, rng, octaves=4)
    col = lerp(rgb("#5e2018"), rgb("#9a3e2a"), 0.3 + 0.5 * big)
    col = col * (0.7 + 0.35 * weave * (0.7 + 0.3 * slub))[..., None]
    col = lerp(col, rgb("#3a2a1e"), smooth(0.6, 0.85, fbm(h, w, 7, rng, octaves=4)) * 0.6)   # dirt
    col = lerp(col, rgb("#b07a58"), smooth(0.82, 0.95, fbm(h, w, 10, rng, octaves=3)) * 0.4)  # bleached / worn
    return relief(col, weave * 0.6 + slub * 0.2 + big * 0.2, 1.1, ao=0.2)


def tex_bone(rng, h=512, w=512):
    """Old bone: ivory with grime in the pores, fine cracks, a little moss."""
    big = fbm(h, w, 6, rng, octaves=5)
    pores = fbm(h, w, 60, rng, octaves=3)
    f1, f2, _ = voronoi(h, w, 40, rng)
    cracks = smooth(0.0, 0.01, f2 - f1)
    col = lerp(rgb("#9c8c70"), rgb("#e8dec8"), 0.35 + 0.65 * big)
    col = lerp(col, rgb("#5a4a38"), smooth(0.7, 0.9, pores) * 0.5)
    col = lerp(rgb("#3a3026"), col, 0.45 + 0.55 * cracks)
    col = lerp(col, rgb("#6e7a46"), smooth(0.8, 0.92, fbm(h, w, 8, rng, octaves=3)) * 0.35)
    return relief(col, big * 0.5 + cracks * 0.3 + (1 - pores) * 0.2, 1.3, ao=0.2)


def generate_textures():
    os.makedirs(W.TEX_DIR, exist_ok=True)
    seed = lambda s: np.random.default_rng(zlib.crc32(("wildwood-" + s).encode()))
    for name, fn in (("hide", tex_hide), ("gob_cloth", tex_gob_cloth), ("bone", tex_bone)):
        print("  texture", name)
        W.save_png(os.path.join(W.TEX_DIR, name + ".png"), T.to_image_array(fn(seed(name))))


# ================================================================ building blocks

def sheet(m, grid, mat, colfn, uv_scale=1.0, outward=None, back=None, skip=None):
    """Cloth/hide surface from a grid of points (rows along v, columns along u).
    outward(centre) -> vector the front side should face; back: colour for a
    second, reversed skin (inside of a tent, back of a banner); skip(i, j) drops
    a quad (torn edges, doorways)."""
    rows, cols = len(grid), len(grid[0])
    us = [0.0]
    for i in range(1, cols):
        us.append(us[-1] + (grid[0][i] - grid[0][i - 1]).length)
    vs = [0.0]
    for j in range(1, rows):
        vs.append(vs[-1] + (grid[j][0] - grid[j - 1][0]).length)
    idx = [[m.v(grid[j][i]) for i in range(cols)] for j in range(rows)]
    bidx = [[m.v(grid[j][i]) for i in range(cols)] for j in range(rows)] if back is not None else None

    def nrm_at(j, i):
        a = grid[j][min(i + 1, cols - 1)] - grid[j][max(i - 1, 0)]
        b = grid[min(j + 1, rows - 1)][i] - grid[max(j - 1, 0)][i]
        n = a.cross(b)
        return n.normalized() if n.length > 1e-8 else Vector((0, 0, 1))

    for j in range(rows - 1):
        for i in range(cols - 1):
            if skip and skip(i, j):
                continue
            q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
            pts = [grid[a][b] for a, b in q]
            centre = sum(pts, Vector()) / 4
            fn = (pts[1] - pts[0]).cross(pts[3] - pts[0])
            flip = outward is not None and fn.dot(outward(centre)) < 0
            uvs = [(us[b] / uv_scale, vs[a] / uv_scale) for a, b in q]
            cs = [colfn(grid[a][b], j / max(1, rows - 1)) for a, b in q]
            ns = [nrm_at(a, b) for a, b in q]
            ids = [idx[a][b] for a, b in q]
            bids = [bidx[a][b] for a, b in q] if back is not None else None
            if flip:
                ns = [-n for n in ns]
                ids, uvs, cs, ns = ids[::-1], uvs[::-1], cs[::-1], ns[::-1]
                bids = bids[::-1] if bids else None
            m.face(ids, uvs, cs, mat, ns)
            if back is not None:
                m.face(bids[::-1], uvs[::-1], [back] * 4, mat, [-n for n in ns[::-1]])


def hide_col(rng, base="#ffffff", var=0.12, dirt=0.4):
    """Tint for hides: per-piece tone, darker and muddier near the ground."""
    c = mulc(C(base), rng.uniform(1 - var, 1.0))
    seed = Vector((rng.uniform(0, 99), rng.uniform(0, 99), 0))

    def f(co, t):
        foot = 0.55 + 0.45 * min(1.0, max(0.0, co.z / 0.8))
        k = 0.9 + 0.2 * noise.noise(co * 0.8 + seed)
        return mixc(mulc(c, foot * k), C("#4a3c2c"), dirt * (1 - min(1.0, max(0.0, co.z / 0.4))))
    return f


def cloth_col(rng, base=RED):
    c = C(base)
    seed = Vector((rng.uniform(0, 99), 0, 0))
    return lambda co, t: mulc(c, 0.85 + 0.2 * noise.noise(co * 1.5 + seed))


def stake(m, rng, base, top, r, moss=0.25, point=True, col=None):
    """A sharpened (or flat-cut) log stake."""
    log_between(m, rng, base, top, r, "bark_dead", col or log_col(rng, moss=moss), segs=3, sag=0.025,
                caps=(None, "point" if point else "flat"), sides=8)


def rope(m, a, b, r=0.018, sag=0.06):
    a, b = Vector(a), Vector(b)
    pts = [a.lerp(b, t / 4) - UP * sag * math.sin(math.pi * t / 4) for t in range(5)]
    tube(m, pts, [r] * 5, "bark_dead", sides=4, colfn=lambda f, th, co: C("#5a4a38"))


def skull(m, rng, at, s=1.0, look=Vector((0, -1, 0)), horns=0.0, tilt=0.0):
    """A goblin/beast skull: rounded cranium, brow, muzzle and jaw, dark eye
    sockets and nose hole (vertex colour), optional curled horns."""
    at = Vector(at)
    yaw = math.atan2(look.x, -look.y)
    rot = Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(tilt, 4, "X")
    seed = Vector((rng.uniform(0, 50), 0, 0))
    eyes = [Vector((sx * 0.07, -0.13, 0.03)) * s for sx in (-1, 1)]
    nose = Vector((0, -0.2, -0.03)) * s

    def col(co, n):
        local = rot.inverted() @ (co - at)
        c = mulc(C(BONE), 0.85 + 0.15 * noise.noise(co * 9 + seed))
        d = min((local - e).length for e in eyes)
        hole = smooth01((0.055 * s - d) / (0.02 * s))
        hole = max(hole, smooth01((0.035 * s - (local - nose).length) / (0.015 * s)))
        under = smooth01((-local.z / s - 0.02) * 6) * 0.35
        return mixc(mulc(c, 1 - under), C("#1a1410"), hole)

    def add(bm, offs):
        bmesh.ops.transform(bm, matrix=Matrix.Translation(at) @ rot @ Matrix.Translation(Vector(offs) * s),
                            verts=bm.verts)
        bm.normal_update()
        m.add_bm(bm, "bone", box_uv(0.3), col, sharp=None)
        bm.free()

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * 0.11 * s, v.co.y * 0.13 * s, v.co.z * 0.1 * s))
    add(bm, (0, 0, 0.02))
    bm = bmesh.new()  # muzzle
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * 0.07 * s * (1 - 0.3 * max(0, -v.co.y)), v.co.y * 0.09 * s, v.co.z * 0.06 * s))
    add(bm, (0, -0.13, -0.04))
    bm = _bm_box((0.06 * s, 0.07 * s, 0.015 * s), 0.008 * s)  # jaw
    add(bm, (0, -0.1, -0.1))
    if horns > 0:
        for sx in (-1, 1):
            base = at + rot.to_3x3() @ (Vector((sx * 0.08, -0.02, 0.07)) * s)
            pts, radii = [], []
            hl = min(horns, 1.0) * 0.7
            for k in range(8):
                t = k / 7
                a = t * math.pi * 1.25
                off = Vector((sx * (0.06 + 0.2 * math.sin(a * 0.75)), -0.1 * math.sin(a) * t, 0.16 * math.sin(a)))
                pts.append(base + rot.to_3x3() @ (off * s * hl))
                radii.append(0.045 * s * (1 - 0.88 * t) + 0.004)
            tube(m, pts, radii, "bone", sides=7,
                 colfn=lambda f, th, co: mixc(C("#d8ccb0"), C("#4a3c2e"), f ** 1.5 * 0.8))


def bone_stick(m, rng, a, b, r=0.025):
    a, b = Vector(a), Vector(b)
    tube(m, [a, a.lerp(b, 0.5), b], [r * 1.6, r, r * 1.6], "bone", sides=6,
         colfn=lambda f, th, co: mulc(C(BONE), 0.8 + 0.2 * rng.random()), cap0="flat", cap1="flat")
    for p in (a, b):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=6, v_segments=4, radius=r * 2.0)
        bmesh.ops.translate(bm, vec=p, verts=bm.verts)
        bm.normal_update()
        m.add_bm(bm, "bone", box_uv(0.2), lambda co, n: mulc(C(BONE), 0.85), sharp=None)
        bm.free()


def grass_foot(m, rng, pts, n=10, spread=0.3):
    for _ in range(n):
        p = Vector(rng.choice(pts)) + Vector((rng.uniform(-spread, spread), rng.uniform(-spread, spread), -0.02))
        d = (UP + rand_unit(rng) * 0.35).normalized()
        card(m, p, d, rand_unit(rng), rng.uniform(0.3, 0.6), 0.45, "grass_tall", leafc("grass", rng, 0.12),
             normal=UP, segs=1, face=facing(UP, rng))


def banner_cloth(m, rng, top_left, width, length, side=Vector((1, 0, 0)), torn=0.35, sway=0.08):
    """A hanging, tattered cloth from a top edge; a crude black claw mark painted on."""
    tl = Vector(top_left)
    cols, rows = 5, 7
    grid = []
    for j in range(rows):
        t = j / (rows - 1)
        row = []
        for i in range(cols):
            u = i / (cols - 1)
            p = tl + side * width * u - UP * length * t
            p += Vector((side.y, -side.x, 0)) * (math.sin(u * math.pi * 2 + t * 3) * sway * t + rng.uniform(-0.015, 0.015))
            row.append(p)
        grid.append(row)
    cut = [rng.uniform(1 - torn, 1.0) for _ in range(cols - 1)]
    base = cloth_col(rng)

    def col(co, t):
        rel = co - tl
        u = rel.dot(side) / width
        v = -rel.z / length
        claw = 0.0
        for k in (-1, 0, 1):
            x = 0.5 + k * 0.17 + (v - 0.35) * 0.25
            if 0.15 < v < 0.65:
                claw = max(claw, smooth01((0.045 - abs(u - x)) / 0.02))
        return mixc(base(co, t), C("#1c1612"), claw * 0.85)
    sheet(m, grid, "gob_cloth", col, uv_scale=0.9, back=mulc(C(RED), 0.45),
          skip=lambda i, j: (j + 1) / (rows - 1) > cut[i])


# ================================================================ families

def gen_palisade(rng, v):
    """A 3.6 m run of sharpened logs leaning out (-Y = outside), two binding
    rails behind; v2 has a skull on a stake, v3 a gap and a broken log."""
    m = M()
    L = 3.6
    n = 10
    for k in range(n):
        x = -L / 2 + (k + 0.5) * L / n + rng.uniform(-0.03, 0.03)
        r = rng.uniform(0.13, 0.17)
        hgt = rng.uniform(2.6, 3.2)
        if v == 2 and k == 6:
            continue
        if v == 2 and k == 7:
            hgt = 1.4  # broken off
        lean = -0.18 + rng.uniform(-0.05, 0.05)
        base = Vector((x, 0, -0.4))
        top = Vector((x + rng.uniform(-0.05, 0.05), lean, hgt))
        stake(m, rng, base, top, r, moss=0.3, point=not (v == 2 and k == 7))
        if v == 1 and k == 4:
            skull(m, rng, top + UP * 0.08, 1.2, Vector((0, -1, 0)), horns=0.8, tilt=0.15)
    for z in (0.8, 2.0):
        log_between(m, rng, (-L / 2 - 0.15, 0.22 + z * -0.06, z), (L / 2 + 0.15, 0.22 + z * -0.06, z), 0.07,
                    "bark_dead", log_col(rng, moss=0.2), segs=4, sag=0.02, sides=6)
        for x in (-L / 2 + 0.3, 0.0, L / 2 - 0.3):
            rope(m, (x - 0.1, 0.15 - z * 0.06, z + 0.06), (x + 0.1, 0.15 - z * 0.06, z - 0.06), 0.02, 0.0)
    grass_foot(m, rng, [(-L / 2 + rng.uniform(0, L), -0.2, 0) for _ in range(6)], n=12)
    return m


def gen_gate(rng, v):
    """The camp gate: two tall sharpened posts, double crossbeam with hanging
    skulls, horns on the posts, two red banners, one gate leaf swung open."""
    m = M()
    half = 2.3
    for sx in (-1, 1):
        stake(m, rng, (sx * half, 0, -0.5), (sx * half + rng.uniform(-0.04, 0.04), 0, 5.4), 0.27, moss=0.3)
        for s2 in (-1, 1):  # bracing stakes behind
            stake(m, rng, (sx * half + s2 * 0.5, 1.4, -0.3), (sx * half + s2 * 0.15, 0.25, 3.0), 0.09, point=False)
        skull(m, rng, (sx * half, -0.24, 4.6), 1.9, Vector((0, -1, 0)), horns=1.0, tilt=0.1)
    for z in (4.2, 3.6):
        log_between(m, rng, (-half - 0.5, -0.05, z), (half + 0.5, -0.05, z + rng.uniform(-0.06, 0.06)), 0.14,
                    "bark_dead", log_col(rng, moss=0.2), segs=5, sag=0.03, sides=8)
    for sx in (-1, 1):  # rope lashings
        for z in (4.2, 3.6):
            rope(m, (sx * half - 0.25, -0.2, z + 0.15), (sx * half + 0.25, -0.2, z - 0.15), 0.025, 0.0)
    for x in (-0.9, 0.0, 0.9):  # skulls on cords under the beam
        y = 3.6 - rng.uniform(0.5, 0.9)
        rope(m, (x, -0.12, 3.5), (x, -0.12, y + 0.12), 0.012, 0.0)
        skull(m, rng, (x, -0.12, y), 1.0, Vector((rng.uniform(-0.3, 0.3), -1, 0)).normalized(), tilt=0.2)
    for sx in (-1, 1):
        banner_cloth(m, rng, (sx * (half - 0.15) - 0.45, -0.32, 4.05), 0.9, 2.2, torn=0.4)
    # the gate leaf: a raft of stakes lashed together, swung open inwards
    leaf = M()
    for k in range(6):
        x = 0.3 + k * 0.33
        stake(leaf, rng, (x, 0, 0.05), (x, 0, rng.uniform(2.3, 2.6)), 0.12, moss=0.2)
    for z in (0.5, 1.8):
        log_between(leaf, rng, (0.1, 0.16, z), (2.1, 0.16, z + 0.1), 0.06, "bark_dead", segs=3, sides=6)
    rot = Matrix.Translation((-half + 0.15, 0.1, 0)) @ Matrix.Rotation(math.radians(-105), 4, "Z")
    base = len(m.verts)
    for co in leaf.verts:
        m.verts.append(rot @ co)
    r3 = rot.to_3x3()
    for f in leaf.faces:
        m.faces.append((tuple(i + base for i in f[0]), f[1], f[2], f[3],
                        None if f[4] is None else tuple((r3 @ Vector(n)).normalized() for n in f[4])))
    grass_foot(m, rng, [(sx * half, -0.3, 0) for sx in (-1, 1)], n=14)
    return m


def _tent_cone(m, rng, R, H, door=True, poles=7):
    n, rows = 14, 6
    col = hide_col(rng, "#f0e8dc")
    grid = []
    ph = rng.uniform(0, 0.3)
    for j in range(rows):
        t = j / (rows - 1)
        row = []
        for i in range(n + 1):
            a = -math.pi / 2 + math.tau * i / n + ph * 0
            sag = 1.0 - 0.06 * abs(math.sin(poles * a / 2)) * (1 - t)
            rr = R * (1 - t) ** 1.08 * sag + 0.06
            row.append(Vector((math.cos(a) * rr, math.sin(a) * rr, H * t - 0.05 + 0.04 * math.sin(a * 3) * (1 - t))))
        grid.append(row)
    sheet(m, grid, "hide", col, uv_scale=1.3, outward=lambda c: Vector((c.x, c.y, 0.25)),
          back=C("#2a2018"), skip=(lambda i, j: door and i in (0, n - 1) and j < 3) if door else None)
    for k in range(poles):  # poles through the smoke hole
        a = math.tau * (k + 0.5) / poles
        b = Vector((math.cos(a) * R * 1.02, math.sin(a) * R * 1.02, -0.1))
        top = Vector((-math.cos(a) * 0.35, -math.sin(a) * 0.35, H + 0.75 + rng.uniform(0, 0.3)))
        log_between(m, rng, b, top, 0.045, "bark_dead", log_col(rng, moss=0.1), segs=2, sag=0.01,
                    caps=(None, "flat"), sides=5)
    rope(m, (-0.3, -0.3, H - 0.25), (0.3, 0.3, H - 0.2), 0.03, 0.0)
    if door:  # the flap, tied back
        a0 = -math.pi / 2 + math.tau / n
        fl = [[Vector((math.cos(a0) * R * (1 - t) + 0.1, math.sin(a0) * R * (1 - t) - 0.1, H * 0.45 * t + 0.0)),
               Vector((math.cos(a0) * R * 0.75 * (1 - t) + 0.35, math.sin(a0) * R * 0.75 * (1 - t) - 0.2, H * 0.42 * t + 0.4))]
              for t in (0.0, 0.5, 1.0)]
        sheet(m, [[r[0], r[1]] for r in fl], "hide", col, uv_scale=1.3, back=C("#3a2a1e"))
    for k in range(5):  # pegs and ropes
        a = math.tau * (k + 0.3) / 5
        p = Vector((math.cos(a) * (R + 0.45), math.sin(a) * (R + 0.45), 0))
        stake(m, rng, p - UP * 0.2, p + UP * 0.22, 0.035, point=False)
        rope(m, p + UP * 0.18, Vector((math.cos(a) * R * 0.75, math.sin(a) * R * 0.75, H * 0.25)), 0.012, 0.03)


def gen_tent(rng, v):
    """Hide tents: v1 a tall cone on poles, v2 a ridge tent with a lean of
    hides, v3 a low dome of bent sticks with hides and a thatch cap."""
    m = M()
    if v == 0:
        _tent_cone(m, rng, rng.uniform(1.7, 1.95), rng.uniform(3.0, 3.4))
        skull(m, rng, (0.25, -0.5, 2.0), 1.0, Vector((0.3, -1, 0)).normalized(), horns=0.6, tilt=-0.2)
    elif v == 1:
        L, Hh, W2 = 3.0, 2.2, 1.7
        for sy in (-1, 1):  # crossed pole pairs, ridge
            for sx in (-1, 1):
                log_between(m, rng, (sx * W2, sy * L / 2, -0.15), (-sx * 0.25, sy * L / 2, Hh + 0.35), 0.06,
                            "bark_dead", log_col(rng, moss=0.15), segs=2, caps=(None, "flat"), sides=6)
        log_between(m, rng, (0, -L / 2 - 0.35, Hh), (0, L / 2 + 0.35, Hh), 0.07, "bark_dead", segs=3, sides=6)
        col = hide_col(rng, "#f0e8dc")
        for sx in (-1, 1):
            grid = []
            for j in range(5):
                t = j / 4
                row = []
                for i in range(6):
                    y = -L / 2 - 0.1 + (L + 0.2) * i / 5
                    s_ = 0.08 * math.sin(math.pi * i / 5) * math.sin(math.pi * t)
                    row.append(Vector((sx * (W2 * (1 - t) + 0.05) - sx * s_, y, (Hh + 0.05) * t - 0.05 - s_ * 0.5)))
                grid.append(row)
            sheet(m, grid, "hide", col, uv_scale=1.3, outward=lambda c, sx=sx: Vector((sx, 0, 0.6)), back=C("#2a2018"))
        grid = [[Vector((-W2 * (1 - t), L / 2, Hh * t - 0.05)), Vector((W2 * (1 - t) + 0.001, L / 2, Hh * t - 0.05))]
                for t in (0.0, 0.5, 1.0)]  # closed back
        sheet(m, grid, "hide", col, uv_scale=1.3, outward=lambda c: Vector((0, 1, 0)), back=C("#2a2018"))
        for x in (-0.5, 0.5):  # bedroll and a pot outside
            pass
        bm = _bm_cyl(0.22, 0.3, 10, 0.26, 0.02)
        place(m, bm, "granite", (0.9, -L / 2 - 0.5, 0.12), (0, 0, 0), (0.12, 0.11, 0.1), uv=1.0)
    else:
        R, Hh = 1.9, 1.9
        col = hide_col(rng, "#e8e0d0")
        n, rows = 14, 6
        grid = []
        for j in range(rows):
            t = j / (rows - 1)
            ang = t * math.pi / 2 * 0.92
            row = []
            for i in range(n + 1):
                a = -math.pi / 2 + math.tau * i / n
                rr = R * math.cos(ang) * (1 + 0.04 * math.sin(a * 5 + j))
                row.append(Vector((math.cos(a) * rr, math.sin(a) * rr, Hh * math.sin(ang) - 0.05)))
            grid.append(row)
        sheet(m, grid, "hide", col, uv_scale=1.2, outward=lambda c: Vector((c.x, c.y, c.z * 0.8)),
              back=C("#2a2018"), skip=lambda i, j: i in (0, n - 1) and j < 3)
        for k in range(7):  # bent sticks over the hides
            a = math.tau * k / 7 + 0.2
            pts = []
            for s_ in range(7):
                t = s_ / 6
                ang = t * math.pi
                pts.append(Vector((math.cos(a) * R * 1.03 * math.cos(ang), math.sin(a) * R * 1.03 * math.cos(ang),
                                   (Hh + 0.04) * math.sin(ang) - 0.1)))
            tube(m, pts, [0.035] * 7, "bark_dead", sides=5, colfn=log_col(rng, moss=0.1))
        bm = bmesh.new()  # thatch cap
        bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=6, radius=1.0)
        sd = Vector((rng.uniform(0, 50), 0, 0))
        for vv in bm.verts:
            z = max(vv.co.z, 0.0)
            k = 1 + noise.noise(vv.co * 2 + sd) * 0.1
            vv.co = Vector((vv.co.x * 1.0 * k, vv.co.y * 1.0 * k, z * 0.45 * k))
        place(m, bm, "thatch", (0, 0, Hh - 0.35), (0, 0, 0), weathered(rng, "#c8bca8", 0.3), uv=1.3, sharp=None)
        for sx in (-1, 1):  # door posts
            stake(m, rng, (sx * 0.45, -R * 0.95, -0.2), (sx * 0.4, -R * 0.78, 1.35), 0.05, point=False)
    grass_foot(m, rng, [(rng.uniform(-1.8, 1.8), rng.uniform(-1.8, 1.8), 0) for _ in range(5)], n=10)
    return m


def gen_longhut(rng, v):
    """The chief's long hut: low wall of stakes, a big steep roof of old thatch
    patched with hides, crossed gable poles with a horned skull over a hide
    door curtain, red cloth hung by the door."""
    m = M()
    Wd, D = 4.6, 7.2  # across (x) / along (y)
    wall = 1.3
    for sx in (-1, 1):  # side walls
        k = 0
        y = -D / 2
        while y <= D / 2:
            stake(m, rng, (sx * Wd / 2, y, -0.3), (sx * Wd / 2, y, wall + rng.uniform(-0.1, 0.1)), 0.12,
                  moss=0.35, point=False)
            y += 0.26
            k += 1
    for sy in (-1, 1):  # end walls (front has a doorway)
        x = -Wd / 2
        while x <= Wd / 2:
            if not (sy < 0 and abs(x) < 0.7):
                top = wall + (Wd / 2 - abs(x)) * 1.15
                stake(m, rng, (x, sy * D / 2, -0.3), (x, sy * D / 2, top + rng.uniform(-0.1, 0.1)), 0.12,
                      moss=0.35, point=False)
            x += 0.26
    for sx in (-1, 1):  # door frame
        stake(m, rng, (sx * 0.75, -D / 2 - 0.1, -0.3), (sx * 0.72, -D / 2 - 0.1, 2.2), 0.13, point=False)
    log_between(m, rng, (-0.95, -D / 2 - 0.12, 2.15), (0.95, -D / 2 - 0.12, 2.15), 0.1, "bark_dead", segs=2, sides=7)
    grid = [[Vector((-0.62 + 1.24 * i / 3, -D / 2 - 0.02 - 0.05 * math.sin(i), 2.05 - 2.05 * t)) for i in range(4)]
            for t in (0.0, 0.33, 0.66, 1.0)]
    sheet(m, grid, "hide", hide_col(rng, "#c8b8a0"), uv_scale=1.0, outward=lambda c: Vector((0, -1, 0)),
          back=C("#20180f"))
    # roof
    Hr = 3.0
    ov = 0.7
    top = wall + Wd / 2 * 1.15
    seed = Vector((rng.uniform(0, 99), 0, 0))

    def thatch_col(co, n):
        mm = smooth01(noise.noise(co * 0.6 + seed) * 1.6 - 0.2) * 0.4
        return mixc(mulc(C("#f0e6d2"), 0.9 + 0.1 * min(1, co.z / 4)), C("#6a7a40"), mm)
    slope = math.atan2(Hr, Wd / 2 + ov)
    sl = math.hypot(Hr, Wd / 2 + ov)
    for side in (-1, 1):
        bm = _bm_box((sl / 2, D / 2 + ov, 0.24), 0.14, segs=3)
        for vv in bm.verts:
            vv.co.z += noise.noise(vv.co * 1.2 + seed) * 0.07
        place(m, bm, "thatch", (side * (Wd / 2 + ov) / 2, 0, wall - 0.2 + Hr / 2 + 0.1), (0, side * slope, 0),
              thatch_col, uv=1.3, sharp=None)
        for k in range(3):  # hide patches tied over the thatch
            yc = rng.uniform(-D / 2 + 1, D / 2 - 1)
            t0, t1 = rng.uniform(0.15, 0.4), rng.uniform(0.55, 0.85)
            grid = []
            for t in (t0, (t0 + t1) / 2, t1):
                x = side * (Wd / 2 + ov) * (1 - t)
                z = wall - 0.2 + Hr * t + 0.27
                grid.append([Vector((x, yc - 0.7, z)), Vector((x, yc, z + 0.03)), Vector((x, yc + 0.7, z))])
            sheet(m, grid, "hide", hide_col(rng, "#d8ccb8"), uv_scale=1.2,
                  outward=lambda c, s_=side: Vector((s_ * 0.6, 0, 1)))
    bm = _bm_box((0.32, D / 2 + ov + 0.1, 0.22), 0.15, segs=3)
    place(m, bm, "thatch", (0, 0, wall - 0.2 + Hr + 0.05), (0, 0, 0), lambda co, n: mulc(thatch_col(co, n), 0.8),
          uv=1.3, sharp=None)
    for sy in (-1, 1):  # crossed gable poles
        for sx in (-1, 1):
            log_between(m, rng, (sx * (Wd / 2 + ov * 0.6), sy * (D / 2 + 0.45), wall - 0.3),
                        (-sx * 0.55, sy * (D / 2 + 0.45), wall + Hr + 0.9), 0.09, "bark_dead",
                        log_col(rng, moss=0.15), segs=3, caps=(None, "point"), sides=7)
    skull(m, rng, (0, -D / 2 - 0.6, wall + Hr - 0.25), 2.4, Vector((0, -1, 0)), horns=1.3, tilt=0.12)
    banner_cloth(m, rng, (1.0, -D / 2 - 0.25, 2.1), 0.7, 1.6, torn=0.3)
    for k in range(3):  # bones by the door
        x = rng.uniform(-1.6, -1.0)
        bone_stick(m, rng, (x, -D / 2 - 0.6 + rng.uniform(-0.2, 0.2), 0.03),
                   (x + rng.uniform(-0.4, 0.4), -D / 2 - 0.9, 0.04), 0.022)
    grass_foot(m, rng, [(sx * Wd / 2, rng.uniform(-D / 2, D / 2), 0) for sx in (-1, 1) for _ in range(4)], n=18)
    return m


def gen_tower(rng, v):
    """Watchtower: four leaning legs with cross braces, a plank platform with a
    stake railing, a pyramid hide roof, a ladder at the front, a banner."""
    m = M()
    P = 4.0
    lb, lt = 1.35, 1.0
    legs = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            b = Vector((sx * lb, sy * lb, -0.4))
            t = Vector((sx * lt, sy * lt, P + 2.6))
            log_between(m, rng, b, t, 0.13, "bark_dead", log_col(rng, moss=0.3), segs=4, sag=0.02,
                        caps=(None, "flat"), sides=8)
            legs.append((b, t))
    at = lambda l, z: l[0].lerp(l[1], (z - l[0].z) / (l[1].z - l[0].z))
    order = [0, 1, 3, 2]
    for k in range(4):  # X braces and a ring beam under the floor
        a, b = legs[order[k]], legs[order[(k + 1) % 4]]
        log_between(m, rng, at(a, 0.3), at(b, P - 0.4), 0.06, "bark_dead", segs=3, sides=6)
        log_between(m, rng, at(b, 0.3), at(a, P - 0.4), 0.06, "bark_dead", segs=3, sides=6)
        log_between(m, rng, at(a, P - 0.15) * 1.0, at(b, P - 0.15), 0.09, "bark_dead", segs=3, sides=7)
    for k in range(9):  # floor planks
        y = -1.3 + k * 0.325
        place(m, _bm_box((1.45, 0.15, 0.04), 0.015), "planks", (rng.uniform(-0.05, 0.05), y, P),
              (0, 0, rng.uniform(-0.03, 0.03)), weathered(rng, "#b8a898", 0.15), uv=0.9)
    for k in range(4):  # railing
        a, b = legs[order[k]], legs[order[(k + 1) % 4]]
        pa, pb = at(a, P + 1.0), at(b, P + 1.0)
        log_between(m, rng, pa, pb, 0.05, "bark_dead", segs=3, sides=6)
        for s_ in range(1, 6):
            p = at(a, P).lerp(at(b, P), s_ / 6)
            stake(m, rng, p, p + UP * rng.uniform(1.05, 1.25), 0.045, point=True)
    # roof
    apex = Vector((0, 0, P + 4.1))
    eave = P + 2.4
    col = hide_col(rng, "#e0d6c6", dirt=0.0)
    corners = [Vector((sx * 1.75, sy * 1.75, eave)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for k in range(4):
        a, b = corners[k], corners[(k + 1) % 4]
        grid = [[a.lerp(apex, t) + Vector((0, 0, -0.05 * math.sin(math.pi * t))),
                 ((a + b) / 2).lerp(apex, t) + Vector((0, 0, -0.12 * math.sin(math.pi * t))),
                 b.lerp(apex, t) + Vector((0, 0, -0.05 * math.sin(math.pi * t)))] for t in (0.0, 0.33, 0.66, 0.98)]
        sheet(m, grid, "hide", col, uv_scale=1.4, outward=lambda c: Vector((c.x, c.y, 1.0)), back=C("#3a2e22"))
        log_between(m, rng, a + Vector((a.x, a.y, 0)) * 0.08, apex + UP * 0.4, 0.05, "bark_dead", segs=2,
                    caps=("flat", "flat"), sides=5)
    banner_cloth(m, rng, (-0.35, -1.36, P + 2.2), 0.7, 1.3, torn=0.3)
    # ladder
    lb0, lt0 = Vector((0, -lb - 1.4, -0.05)), Vector((0, -lt - 0.05, P + 0.6))
    for sx in (-1, 1):
        log_between(m, rng, lb0 + Vector((sx * 0.3, 0, 0)), lt0 + Vector((sx * 0.3, 0, 0)), 0.05, "bark_dead",
                    segs=3, caps=("flat", "flat"), sides=6)
    for k in range(1, 12):
        p = lb0.lerp(lt0, k / 12)
        log_between(m, rng, p - Vector((0.34, 0, 0)), p + Vector((0.34, 0, 0)), 0.03, "bark_dead", segs=1, sides=5)
    grass_foot(m, rng, [(l[0].x, l[0].y, 0) for l in legs], n=14)
    return m


def gen_totem(rng, v):
    """Carved pole: stacked crude faces painted in ochre, red, black and bone
    white, a big horned skull on top, cloth strips and feathers, base stones."""
    m = M()
    Ht = rng.uniform(3.6, 4.2)
    n = 24
    bands = [rng.choice([OCHRE, RED, SOOT, "#c8bca4"]) for _ in range(5)]
    seed = Vector((rng.uniform(0, 50), 0, 0))
    pts = [Vector((0, 0, -0.3 + (Ht + 0.3) * i / n)) for i in range(n + 1)]
    radii = []
    for i in range(n + 1):
        t = i / n
        k = (t * 4) % 1.0
        radii.append(0.26 * (1 - 0.18 * t) * (0.85 + 0.2 * math.sin(k * math.pi) ** 0.6))

    def col(frac, th, co):
        b = bands[min(4, int(frac * 4.5))]
        front = max(0.0, math.cos(th + math.pi / 2))
        k = (frac * 4) % 1.0
        eye = smooth01((0.12 - abs(k - 0.62)) / 0.05) * smooth01((front - 0.75) / 0.1) * \
            (1.0 if abs(math.sin(th + math.pi / 2)) > 0.12 else 0.0)
        base = mulc(C(b), 0.75 + 0.3 * noise.noise(co * 3 + seed))
        base = mixc(base, C("#e0d4bc"), smooth01((0.05 - abs(k - 0.25)) / 0.02) * 0.6)  # pale brow line
        return mixc(base, C("#120c08"), eye)
    tube(m, pts, radii, "bark_dead", sides=12, colfn=col, cap0=None, cap1="flat", rng=rng)
    for k in range(4):  # beaks / noses
        z = -0.3 + (Ht + 0.3) * (k + 0.45) / 4
        tube(m, [Vector((0, -0.18, z + 0.05)), Vector((0, -0.42, z - 0.08))], [0.08, 0.02], "bark_dead", sides=6,
             colfn=lambda f, th, co: C(OCHRE if k % 2 else "#c8bca4"))
        for sx in (-1, 1):  # teeth
            place(m, _bm_box((0.02, 0.02, 0.045), 0.005), "bone", (sx * 0.05, -0.22, z - 0.2), (0, 0, 0),
                  lambda co, n: C(BONE), uv=0.2)
    skull(m, rng, (0, -0.05, Ht + 0.1), 2.3, Vector((0, -1, 0)), horns=1.5, tilt=-0.05)
    for k in range(4):  # cloth strips
        a = math.tau * k / 4 + 0.4
        p = Vector((math.cos(a) * 0.25, math.sin(a) * 0.25, Ht - 0.35))
        side = Vector((-math.sin(a), math.cos(a), 0))
        banner_cloth(m, rng, p - side * 0.08, 0.16, rng.uniform(0.7, 1.1), side=side, torn=0.3, sway=0.04)
    for k in range(7):
        a = math.tau * k / 7
        stone_course_block(m, rng, (math.cos(a) * 0.55, math.sin(a) * 0.55, 0.08), (0.22, 0.16, 0.14), 0.5, a)
    for k in range(3):
        bone_stick(m, rng, (rng.uniform(-0.8, 0.8), rng.uniform(-0.9, -0.5), 0.03),
                   (rng.uniform(-0.8, 0.8), rng.uniform(-1.1, -0.7), 0.04), 0.02)
    skull(m, rng, (0.45, -0.6, 0.06), 1.0, Vector((0.4, -1, 0)).normalized(), tilt=0.3)
    grass_foot(m, rng, [(0, 0, 0)], n=10, spread=0.8)
    return m


def gen_firepit(rng, v):
    """Fire pit: sooty stone ring, charred logs, ash, a spit frame with a pot."""
    m = M()
    for k in range(11):
        a = math.tau * k / 11
        stone_course_block(m, rng, (math.cos(a) * 1.0, math.sin(a) * 1.0, 0.1), (0.24, 0.17, 0.16), 0.1, a)
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=16, radius=0.85)
    place(m, bm, "detail", (0, 0, 0.03), (0, 0, 0), (0.14, 0.13, 0.12), sharp=None)
    for k in range(5):
        a = math.tau * k / 5 + 0.3
        log_between(m, rng, (math.cos(a) * 0.75, math.sin(a) * 0.75, 0.08), (math.cos(a) * 0.1, math.sin(a) * 0.1, 0.4),
                    0.09, "bark_dead", lambda f, th, co: mixc(C("#3a322c"), C("#0e0b09"), f), segs=2,
                    caps=("flat", "broken"), sides=7)
    for sx in (-1, 1):  # forked spit posts
        b = Vector((sx * 1.35, 0, -0.2))
        t = Vector((sx * 1.3, 0, 1.35))
        stake(m, rng, b, t, 0.06, point=False)
        for s2 in (-1, 1):
            log_between(m, rng, t - UP * 0.15, t + Vector((0, s2 * 0.14, 0.22)), 0.035, "bark_dead", segs=1,
                        caps=("flat", "flat"), sides=5)
    log_between(m, rng, (-1.6, 0, 1.38), (1.6, 0, 1.38), 0.04, "bark_dead", segs=2, sides=6)
    rope(m, (0.2, 0, 1.36), (0.2, 0, 1.0), 0.012, 0.0)
    bm = _bm_cyl(0.27, 0.4, 14, 0.24, 0.02)
    for vv in bm.verts:
        k = 1 + 0.18 * math.cos(vv.co.z / 0.2 * math.pi / 2)
        vv.co.x *= k
        vv.co.y *= k
    place(m, bm, "granite", (0.2, 0, 0.8), (0, 0, 0), (0.1, 0.09, 0.085), uv=1.2)
    for k in range(3):  # logs to sit on
        a = math.tau * k / 3 + 0.9
        c = Vector((math.cos(a) * 2.4, math.sin(a) * 2.4, 0.2))
        d = Vector((-math.sin(a), math.cos(a), 0)) * 0.8
        log_between(m, rng, c - d, c + d, 0.2, "bark_dead", log_col(rng, moss=0.25), segs=3, sides=9)
    return m


def gen_spikes(rng, v):
    """Spike barricade: a log with crossed sharpened stakes."""
    m = M()
    L = 3.2
    log_between(m, rng, (-L / 2, 0, 0.55), (L / 2, 0, 0.6), 0.13, "bark_dead", log_col(rng, moss=0.3), segs=4,
                sides=8)
    for k in range(5):
        x = -L / 2 + 0.3 + k * (L - 0.6) / 4
        for s_ in (-1, 1):
            d = Vector((rng.uniform(-0.1, 0.1), s_ * 1.0, 0.95)).normalized()
            c = Vector((x, 0, 0.55))
            stake(m, rng, c - d * 0.9, c + d * 0.95, 0.06, moss=0.15)
        rope(m, (x - 0.1, -0.12, 0.7), (x + 0.1, 0.12, 0.7), 0.018, 0.0)
    return m


def gen_rack(rng, v):
    """Drying rack: two A-frames and a bar with stretched hides and hanging bones."""
    m = M()
    L = 2.8
    Hh = 2.2
    for sx in (-1, 1):
        for sy in (-1, 1):
            log_between(m, rng, (sx * L / 2, sy * 0.7, -0.2), (sx * L / 2, 0, Hh + 0.2), 0.06, "bark_dead",
                        log_col(rng, moss=0.2), segs=2, caps=(None, "flat"), sides=6)
    log_between(m, rng, (-L / 2 - 0.2, 0, Hh), (L / 2 + 0.2, 0, Hh), 0.06, "bark_dead", segs=3, sides=6)
    for k in range(2 if v == 0 else 1):
        x0 = -L / 2 + 0.25 + k * 1.3
        w = rng.uniform(0.9, 1.15)
        h = rng.uniform(1.2, 1.5)
        frame = [Vector((x0, -0.05, Hh - 0.15)), Vector((x0 + w, -0.05, Hh - 0.15)),
                 Vector((x0 + w, -0.05, Hh - 0.15 - h)), Vector((x0, -0.05, Hh - 0.15 - h))]
        for a in range(4):
            log_between(m, rng, frame[a], frame[(a + 1) % 4], 0.03, "bark_dead", segs=1, sides=5)
        grid = []
        for j in range(4):
            t = j / 3
            row = []
            for i in range(4):
                u = i / 3
                ins = 0.07 * (1 - abs(2 * u - 1)) + 0.05 * (1 - abs(2 * t - 1))
                row.append(Vector((x0 + 0.08 + (w - 0.16) * u + (ins if u < 0.5 else -ins) * 0.3, -0.05,
                                   Hh - 0.23 - (h - 0.16) * t + (ins if t > 0.5 else -ins) * 0.2)))
            grid.append(row)
        sheet(m, grid, "hide", hide_col(rng, "#e8dcc8", dirt=0.0), uv_scale=0.8, back=mulc(C("#a08870"), 0.7))
    if v == 1:  # bones and a skull on cords
        for k in range(4):
            x = 0.25 + k * 0.28
            zt = Hh - rng.uniform(0.4, 0.8)
            rope(m, (x, 0, Hh), (x, 0, zt + 0.1), 0.01, 0.0)
            if k == 2:
                skull(m, rng, (x, 0, zt), 0.9, Vector((0, -1, 0)), tilt=0.3)
            else:
                bone_stick(m, rng, (x, 0, zt + 0.1), (x + 0.03, 0, zt - 0.3), 0.02)
    return m


def gen_banner(rng, v):
    """War banner: a pole with a crossbar and a long tattered red cloth;
    v1 crowned with a horned skull, v2 with a ring of bones."""
    m = M()
    Hh = rng.uniform(3.6, 4.2)
    stake(m, rng, (0, 0, -0.4), (0, 0, Hh), 0.08, moss=0.2, point=(v == 1))
    log_between(m, rng, (-0.55, -0.06, Hh - 0.3), (0.55, -0.06, Hh - 0.3), 0.04, "bark_dead", segs=1, sides=5)
    banner_cloth(m, rng, (-0.5, -0.1, Hh - 0.35), 1.0, rng.uniform(1.8, 2.3), torn=0.45)
    if v == 0:
        skull(m, rng, (0, -0.02, Hh + 0.05), 1.6, Vector((0, -1, 0)), horns=1.1)
    else:
        for k in range(5):
            a = math.tau * k / 5
            bone_stick(m, rng, (math.cos(a) * 0.12, math.sin(a) * 0.12, Hh - 0.15),
                       (math.cos(a) * 0.12, math.sin(a) * 0.12, Hh - 0.6), 0.018)
    for k in range(5):
        a = math.tau * k / 5
        stone_course_block(m, rng, (math.cos(a) * 0.32, math.sin(a) * 0.32, 0.06), (0.15, 0.12, 0.1), 0.4, a)
    return m


def gen_bones(rng, v):
    """A heap of bones and skulls by a camp."""
    m = M()
    for _ in range(rng.randint(8, 12)):
        a = Vector((rng.gauss(0, 0.5), rng.gauss(0, 0.5), rng.uniform(0.02, 0.15)))
        d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.15, 0.15))).normalized()
        bone_stick(m, rng, a, a + d * rng.uniform(0.3, 0.55), rng.uniform(0.018, 0.028))
    for _ in range(2 if v == 0 else 3):
        skull(m, rng, (rng.gauss(0, 0.35), rng.gauss(0, 0.35), 0.1), rng.uniform(0.9, 1.3),
              Vector((rng.uniform(-1, 1), -1, 0)).normalized(), horns=rng.choice([0.0, 0.0, 0.7]),
              tilt=rng.uniform(-0.3, 0.3))
    if v == 1:  # a ribcage
        for k in range(6):
            y = -0.3 + k * 0.12
            pts = [Vector((math.sin(t / 6 * math.pi) * 0.3 * (1 - k * 0.06) * s_, y, 0.04 + 0.32 * math.sin(t / 6 * math.pi * 0.5 + 0.2)))
                   for s_ in (1,) for t in range(7)]
            for s_ in (-1, 1):
                tube(m, [Vector((p.x * s_, p.y, p.z)) for p in pts], [0.018] * 7, "bone", sides=5,
                     colfn=lambda f, th, co: mulc(C(BONE), 0.85))
        tube(m, [Vector((0, -0.4, 0.06)), Vector((0, 0.5, 0.06))], [0.03, 0.03], "bone", sides=6,
             colfn=lambda f, th, co: mulc(C(BONE), 0.8))
    return m


GOBLIN = [
    ("gob_palisade", "structure", gen_palisade, 3),
    ("gob_gate", "structure", gen_gate, 1),
    ("gob_tent", "structure", gen_tent, 3),
    ("gob_longhut", "structure", gen_longhut, 1),
    ("gob_tower", "structure", gen_tower, 1),
    ("gob_totem", "structure", gen_totem, 2),
    ("gob_firepit", "structure", gen_firepit, 1),
    ("gob_spikes", "structure", gen_spikes, 2),
    ("gob_rack", "structure", gen_rack, 2),
    ("gob_banner", "structure", gen_banner, 2),
    ("gob_bones", "decor", gen_bones, 2),
]

_cat = W.catalogue


def catalogue():
    out = _cat()
    for name, category, fn, count in GOBLIN:
        for v in range(count):
            out.append(("%s_%02d" % (name, v + 1), category, fn, v))
    return out


W.catalogue = catalogue


def run_cli():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = [e[0] for e in GOBLIN]
    for a in argv:
        if a.startswith("only="):
            only = a[5:].split(",")
    if "textures" in argv or not os.path.exists(os.path.join(W.TEX_DIR, "hide.png")):
        print("Textures ...")
        generate_textures()
    if "models" in argv or not argv or any(a.startswith("only=") for a in argv):
        W.build(only)


if __name__ == "__main__":
    run_cli()

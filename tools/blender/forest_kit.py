"""Procedural stylized forest kit for OATHLESS.

Run inside Blender (5.x). Builds ~100 low-poly hand-painted-looking props
(trees, rocks, wood, plants) in a scene called "ForestKit", renders contact
sheets and exports every asset as its own .glb for Godot.

    exec(open(PATH).read(), {"__file__": PATH, "__name__": "forest_kit"})
    build_all(); render_sheets(); export_all()

Every asset: origin at the bottom centre, metres, +Z up in Blender (+Y up in
glTF), colours in the COLOR_0 vertex attribute (no textures). Two materials:
FK_Solid (back-face culled) and FK_Leaves (double sided). Deterministic: the
same name always gives the same mesh.
"""
import bpy, bmesh, math, random, os
from mathutils import Vector, noise

HERE = os.path.dirname(os.path.abspath(globals().get("__file__", "")))
PROJECT = os.path.dirname(os.path.dirname(HERE))
EXPORT_DIR = os.path.join(PROJECT, "assets", "source_models", "forest_kit")
SHEET_DIR = os.path.join(PROJECT, "docs", "forest_kit")
SCENE = "ForestKit"
TAU = math.tau
UP = Vector((0, 0, 1))


# ---------------------------------------------------------------- colours
def C(h):
    h = h.lstrip("#")
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return tuple(f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1.0,)


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3)) + (1.0,)


def mul(a, k):
    return (a[0] * k, a[1] * k, a[2] * k, 1.0)


def jit(c, rng, a=0.08):
    return mul(c, 1 + rng.uniform(-a, a))


PAL = {
    "bark": (C("#3e2618"), C("#6e4a30"), C("#a37a52")),
    "bark_gray": (C("#4a4038"), C("#7a6c60"), C("#a89a8c")),
    "wood": (C("#e2bd86"), C("#b98955")),
    "birch": (C("#2c2824"), C("#dcd8cc"), C("#f4f1ea")),
    "oak": (C("#1b5e24"), C("#3aa63a"), C("#93e25c")),
    "oak_dark": (C("#16502a"), C("#2f8f3e"), C("#6fc65a")),
    "oak_autumn": (C("#7a5a14"), C("#c89a2a"), C("#f2d25a")),
    "fir": (C("#0d3519"), C("#1d6430"), C("#4a9a3e")),
    "spruce": (C("#155a22"), C("#2f962f"), C("#8ed650")),
    "willow": (C("#1f7a30"), C("#43b245"), C("#a8ee6c")),
    "birch_leaf": (C("#3f8a26"), C("#78c23c"), C("#d2ec6c")),
    "rock": (C("#555a62"), C("#858a93"), C("#b3b8bf")),
    "rock_warm": (C("#5e5a54"), C("#8f8a82"), C("#bdb7ae")),
    "moss": (C("#3f7a24"), C("#7fb53a")),
    "bush": (C("#1c6a2c"), C("#3fb34a"), C("#9be86a")),
    "bush_lime": (C("#4a8a1e"), C("#8ccc3a"), C("#d6f27a")),
    "bush_teal": (C("#17705e"), C("#36a88a"), C("#9ae0c0")),
    "fern": (C("#1e6a26"), C("#46a83c"), C("#a6e06a")),
    "grass": (C("#2a6420"), C("#5ea838"), C("#a8dc62")),
    "grass_dry": (C("#6a6a24"), C("#a8a240"), C("#e2d68a")),
    "stem": (C("#2f6a22"), C("#5a9a34")),
}
FLOWER = {
    "red": (C("#c0281e"), C("#f05a44")), "yellow": (C("#e0a81a"), C("#ffe25a")),
    "white": (C("#d8d2c8"), C("#ffffff")), "blue": (C("#3a5ec8"), C("#7aa6f2")),
    "purple": (C("#6a32b0"), C("#b07ae8")), "pink": (C("#d65a92"), C("#ffa6cc")),
    "orange": (C("#d0601a"), C("#ffa64a")),
}
CENTER = {"y": C("#f2c21e"), "d": C("#3a2414")}


# ---------------------------------------------------------------- builder
class B:
    """Collects verts + faces with per-corner colours, then makes one mesh."""

    def __init__(self):
        self.v, self.f = [], []

    def vert(self, co):
        self.v.append(Vector(co))
        return len(self.v) - 1

    def face(self, idx, cols, mat=0, smooth=False):
        if isinstance(cols[0], float):
            cols = [cols] * len(idx)
        self.f.append((tuple(idx), [tuple(c) for c in cols], mat, smooth))

    def add_bm(self, bm, colfn, mat=0, smooth=False):
        base = len(self.v)
        bm.verts.index_update()
        for v in bm.verts:
            self.v.append(v.co.copy())
        for f in bm.faces:
            idx = [base + v.index for v in f.verts]
            self.face(idx, [colfn(f, self.v[i]) for i in idx], mat, smooth)

    def to_object(self, name, coll, mats):
        me = bpy.data.meshes.new(name)
        bm = bmesh.new()
        bv = [bm.verts.new(c) for c in self.v]
        lay = bm.loops.layers.float_color.new("Color")
        for idx, cols, mat, sm in self.f:
            if len(set(idx)) < 3:
                continue
            try:
                f = bm.faces.new([bv[i] for i in idx])
            except ValueError:
                continue
            f.material_index = mat
            f.smooth = sm
            for loop, c in zip(f.loops, cols):
                loop[lay] = c
        loose = [v for v in bm.verts if not v.link_faces]
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
        bm.normal_update()
        bm.to_mesh(me)
        bm.free()
        for m in mats:
            me.materials.append(m)
        try:
            me.color_attributes.active_color_name = "Color"
            me.color_attributes.render_color_index = 0
        except Exception:
            pass
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        return ob


# ---------------------------------------------------------------- primitives
def frames(pts):
    n = len(pts)
    ts = []
    for i in range(n):
        a, b = pts[max(0, i - 1)], pts[min(n - 1, i + 1)]
        ts.append((b - a).normalized())
    ref = UP if abs(ts[0].z) < 0.9 else Vector((1, 0, 0))
    nr = ts[0].cross(ref).normalized()
    out = []
    for i, t in enumerate(ts):
        if i:
            nr = ts[i - 1].rotation_difference(t) @ nr
            nr = (nr - t * nr.dot(t)).normalized()
        out.append((t, nr, t.cross(nr)))
    return out


def tube(b, pts, radii, sides, colfn, mat=0, cap0=True, cap1=True, rfn=None,
         smooth=True, cap0_style="flat", cap1_style="flat", capcol=None, rng=None):
    """Sweep along a polyline. colfn(u, theta, co). cap styles: flat|wood|broken."""
    fr = frames(pts)
    rings, ths = [], [TAU * j / sides for j in range(sides)]
    L = len(pts)
    for i, (p, r, (t, n, bn)) in enumerate(zip(pts, radii, fr)):
        ring = []
        for th in ths:
            rr = r * (rfn(i, th) if rfn else 1.0)
            ring.append(b.vert(p + (n * math.cos(th) + bn * math.sin(th)) * rr))
        rings.append(ring)
    us = [i / (L - 1) for i in range(L)]
    for i in range(L - 1):
        for j in range(sides):
            j2 = (j + 1) % sides
            idx = [rings[i][j], rings[i][j2], rings[i + 1][j2], rings[i + 1][j]]
            uu = [us[i], us[i], us[i + 1], us[i + 1]]
            tt = [ths[j], ths[j2], ths[j2], ths[j]]
            b.face(idx, [colfn(u, th, b.v[k]) for u, th, k in zip(uu, tt, idx)], mat, smooth)

    def cap(ring, p, t, r, style, end):
        edge = [colfn(1.0 if end else 0.0, th, b.v[k]) for th, k in zip(ths, ring)]
        order = list(range(sides)) if end else list(range(sides))[::-1]
        if style == "flat":
            col = capcol or edge[0]
            b.face([ring[j] for j in order], [edge[j] if capcol is None else col for j in order], mat)
            return
        light, ringc = PAL["wood"]
        if style == "wood":
            c = b.vert(p - t * r * 0.04)
            inner = [b.vert(b.v[c].lerp(b.v[k], 0.62)) for k in ring]
            for a in range(sides):
                j, j2 = order[a], order[(a + 1) % sides]
                b.face([c, inner[j], inner[j2]], [light, mix(light, ringc, 0.5), mix(light, ringc, 0.5)], mat)
                b.face([inner[j], ring[j], ring[j2], inner[j2]],
                       [ringc, mix(ringc, edge[j], 0.6), mix(ringc, edge[j2], 0.6), ringc], mat)
        else:  # broken: jagged splinter crown
            rg = rng or random.Random(1)
            apex = b.vert(p + t * r * (0.35 if end else -0.35))
            jag = []
            for j, k in enumerate(ring):
                q = b.v[k]
                ext = r * rg.uniform(0.1, 1.3) * (1 if end else -1)
                jag.append(b.vert(p.lerp(q, rg.uniform(0.55, 0.9)) + t * ext))
            for a in range(sides):
                j, j2 = order[a], order[(a + 1) % sides]
                b.face([ring[j], ring[j2], jag[j2], jag[j]], [edge[j], edge[j2], ringc, ringc], mat)
                b.face([jag[j], jag[j2], apex], [light, light, mix(light, ringc, 0.5)], mat)

    if cap0:
        cap(rings[0], pts[0], fr[0][0], radii[0], cap0_style, False)
    if cap1:
        cap(rings[-1], pts[-1], fr[-1][0], radii[-1], cap1_style, True)
    return rings


def cone(b, base, apex, r, sides, cbase, capex, mat=0, cap=True, rng=None, rj=0.0):
    t = (apex - base).normalized()
    ref = UP if abs(t.z) < 0.9 else Vector((1, 0, 0))
    n = t.cross(ref).normalized()
    bn = t.cross(n)
    ring = []
    for j in range(sides):
        th = TAU * j / sides
        rr = r * (1 + (rng.uniform(-rj, rj) if rng else 0))
        ring.append(b.vert(base + (n * math.cos(th) + bn * math.sin(th)) * rr))
    a = b.vert(apex)
    for j in range(sides):
        b.face([ring[j], ring[(j + 1) % sides], a], [cbase, cbase, capex], mat)
    if cap:
        b.face(ring[::-1], cbase, mat)


def blob(b, c, rad, rng, colfn, sub=2, nz=0.2, mat=0):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    off = Vector((rng.uniform(0, 99), rng.uniform(0, 99), rng.uniform(0, 99)))
    for v in bm.verts:
        d = v.co.normalized()
        k = 1 + nz * noise.noise(d * 1.6 + off)
        v.co = Vector((d.x * rad.x, d.y * rad.y, d.z * rad.z)) * k + c
    bm.normal_update()
    b.add_bm(bm, colfn, mat)
    bm.free()


def hull(b, pts, colfn, bevel=0.05, mat=0):
    bm = bmesh.new()
    for p in pts:
        bm.verts.new(p)
    bmesh.ops.convex_hull(bm, input=bm.verts[:])
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(14), verts=bm.verts[:], edges=bm.edges[:])
    bev = set()
    if bevel > 0:
        try:
            sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(28)]
            res = bmesh.ops.bevel(bm, geom=sharp + list({v for e in sharp for v in e.verts}), offset=bevel, offset_type="OFFSET",
                                  segments=1, profile=0.5, affect="EDGES", clamp_overlap=True)
            bev = set(res["faces"])
        except Exception as e:
            print("bevel failed", e)
    bm.normal_update()
    b.add_bm(bm, lambda f, co: colfn(f, co, f in bev), mat)
    bm.free()


def leaf(b, base, d, up, L, W, cb, ct, mat=1, lobes=2, fold=0.3, curl=0.15):
    """Folded, serrated leaf card. Lies along d, faces roughly towards up."""
    d = d.normalized()
    side = d.cross(up)
    if side.length < 1e-4:
        side = d.orthogonal()
    side.normalize()
    nrm = side.cross(d).normalized()
    n = lobes * 2 + 1
    ts = [k / (n + 1) for k in range(1, n + 1)]
    mids, ls, rs = [], [], []
    for k, t in enumerate(ts):
        w = W * math.sin(math.pi * min(1.0, t * 1.04)) * (0.6 if k % 2 else 1.0)
        m = base + d * (L * t) - nrm * (curl * L * t * t)
        mids.append(b.vert(m))
        ls.append(b.vert(m + side * w + nrm * (fold * w)))
        rs.append(b.vert(m - side * w + nrm * (fold * w)))
    iB, iT = b.vert(base), b.vert(base + d * L - nrm * (curl * L))
    col = [mix(cb, ct, t) for t in ts]
    b.face([iB, ls[0], mids[0]], [cb, col[0], col[0]], mat)
    b.face([iB, mids[0], rs[0]], [cb, col[0], col[0]], mat)
    for k in range(n - 1):
        b.face([mids[k], ls[k], ls[k + 1], mids[k + 1]], [col[k], col[k], col[k + 1], col[k + 1]], mat)
        b.face([mids[k], mids[k + 1], rs[k + 1], rs[k]], [col[k], col[k + 1], col[k + 1], col[k]], mat)
    b.face([mids[-1], ls[-1], iT], [col[-1], col[-1], ct], mat)
    b.face([mids[-1], iT, rs[-1]], [col[-1], ct, col[-1]], mat)


def rand_dir(rng, zmin=-1.0, zmax=1.0):
    z = rng.uniform(zmin, zmax)
    a = rng.uniform(0, TAU)
    r = math.sqrt(max(0.0, 1 - z * z))
    return Vector((r * math.cos(a), r * math.sin(a), z))


def canopy(b, c, rad, rng, pal, nleaf, leaf_len, droop=0.55, core=True, lobes=2, zmin=-0.55):
    dark, mid, light = pal
    if core:
        blob(b, c, rad * 0.8, rng,
             lambda f, co: jit(mix(mul(dark, 0.85), mid, 0.05 + 0.3 * max(0, f.normal.z) + 0.25 * (co.z - c.z) / rad.z), rng, 0.05),
             sub=2, nz=0.18)
    for _ in range(nleaf):
        u = rand_dir(rng, zmin, 1.0)
        p = c + Vector((u.x * rad.x, u.y * rad.y, u.z * rad.z)) * rng.uniform(0.78, 1.0)
        d = (u + Vector((rng.uniform(-.3, .3), rng.uniform(-.3, .3), -droop))).normalized()
        hz = 0.5 + 0.5 * u.z
        cb = jit(mix(dark, mid, 0.1 + 0.6 * hz), rng, 0.08)
        ct = jit(mix(mid, light, 0.1 + 0.9 * hz), rng, 0.1)
        L = leaf_len * rng.uniform(0.8, 1.2)
        leaf(b, p - d * L * 0.3, d, (u + UP * 0.6).normalized(), L, L * 0.42, cb, ct, lobes=lobes, fold=0.35, curl=0.18)


def flower(b, c, up, r, petal, center, n=5, cup=0.25, mat=1):
    up = up.normalized()
    s1 = up.orthogonal().normalized()
    s2 = up.cross(s1)
    dk, lt = petal
    ci = b.vert(c + up * r * 0.12)
    outer = []
    for k in range(n * 2):
        a = TAU * k / (n * 2)
        rr = r if k % 2 == 0 else r * 0.42
        outer.append(b.vert(c + (s1 * math.cos(a) + s2 * math.sin(a)) * rr + up * (cup * rr)))
    for k in range(n * 2):
        k2 = (k + 1) % (n * 2)
        b.face([ci, outer[k], outer[k2]], [center, lt if k % 2 == 0 else dk, lt if k2 % 2 == 0 else dk], mat)


def wobble_path(start, d, length, segs, rng, bend=0.15, up_bias=0.0):
    pts = [start.copy()]
    d = d.normalized()
    step = length / segs
    for _ in range(segs):
        d = (d + Vector((rng.uniform(-bend, bend), rng.uniform(-bend, bend), rng.uniform(-bend, bend) + up_bias))).normalized()
        pts.append(pts[-1] + d * step)
    return pts


def bark_fn(pal, rng, freq=1.3, side_light=0.22):
    dark, mid, light = pal
    off = Vector((rng.uniform(0, 99), rng.uniform(0, 99), rng.uniform(0, 99)))

    def f(u, th, co):
        n = noise.noise(Vector((math.cos(th) * 2.2, math.sin(th) * 2.2, 0)) + co * freq + off)
        c = mix(dark, mid, 0.55 + 0.6 * n)
        return mix(c, light, max(0.0, math.cos(th - 0.9)) * side_light)
    return f


def root_flare(lobes, amount, rng, rings=2):
    ph = rng.uniform(0, TAU)

    def f(i, th):
        if i >= rings:
            return 1.0
        k = 1 - i / rings
        return 1 + amount * k * max(0.0, math.cos(lobes * th + ph)) ** 2
    return f


def trunk(b, rng, h, r0, r1, pal, sides=8, segs=6, lean=0.08, flare=0.6, lobes=4, sink=0.15):
    pts = wobble_path(Vector((0, 0, -sink)), Vector((rng.uniform(-lean, lean), rng.uniform(-lean, lean), 1)),
                      h + sink, segs, rng, bend=0.06)
    radii = [r0 + (r1 - r0) * (i / segs) ** 0.8 for i in range(segs + 1)]
    tube(b, pts, radii, sides, bark_fn(pal, rng), rfn=root_flare(lobes, flare, rng), cap0=False, cap1=True)
    return pts, radii


# ---------------------------------------------------------------- trees
def gen_pine(rng, v):
    b = B()
    style = ["fir", "fir", "fir", "spruce", "spruce", "spruce", "young", "young"][v]
    H = [7.5, 6.2, 9.0, 7.0, 5.6, 8.0, 3.2, 2.2][v] * rng.uniform(0.92, 1.08)
    sparse = v in (4, 5)
    pal = PAL["fir"] if style == "fir" else PAL["spruce"]
    tr = H * 0.03 + 0.06
    top_extra = 0.7 if sparse else 0.0
    trunk(b, rng, H * 0.92 + top_extra, tr, tr * 0.18, PAL["bark"], sides=7, segs=7, lean=0.03, flare=0.7, lobes=4)
    if style == "fir":
        tiers, Rb, nsp, width, droop, lobes = int(H * 1.5), H * 0.27, 14, 0.30, 0.55, 3
    elif style == "spruce":
        tiers, Rb, nsp, width, droop, lobes = (4 if sparse else 6), H * 0.30, 9, 0.42, 0.6, 2
    else:
        tiers, Rb, nsp, width, droop, lobes = 4, H * 0.34, 9, 0.40, 0.5, 2
    z0, z1 = H * (0.22 if sparse else 0.16), H * 0.9
    for i in range(tiers):
        f = i / max(1, tiers - 1)
        z = z0 + (z1 - z0) * f
        R = (Rb * (1 - f) ** 0.95 + H * 0.05) * rng.uniform(0.9, 1.08)
        R = min(R, (z - 0.12) / (droop * 1.25 + 0.3))  # drooping tips stay above ground
        top = Vector((0, 0, z))
        a0 = rng.uniform(0, TAU)
        rings = [(1.0, 0.0, nsp, 0.0), (0.66, 0.1 * R, max(5, int(nsp * 0.7)), 0.5)]
        for ri, (rk, zo, n, rot) in enumerate(rings):
            for k in range(n):
                a = a0 + TAU * (k + rot + rng.uniform(-0.2, 0.2)) / n
                L = R * rk * rng.uniform(0.85, 1.1)
                d = Vector((math.cos(a), math.sin(a), -droop * rng.uniform(0.8, 1.25))).normalized()
                base = top + Vector((0, 0, zo)) + Vector((math.cos(a), math.sin(a), 0)) * 0.04
                hz = f * 0.3 + ri * 0.25
                cb = jit(mix(pal[0], pal[1], 0.1 + hz), rng, 0.07)
                ct = jit(mix(pal[1], pal[2], 0.35 + hz), rng, 0.1)
                leaf(b, base, d, UP, L, L * width, cb, ct, lobes=lobes, fold=0.22, curl=0.22)
        cone(b, top - UP * (droop * R * 0.75), top + UP * 0.15 * R, R * 0.5, 8,
             mul(pal[0], 0.9), pal[0], mat=0)
        if sparse and i < tiers - 1:
            for _ in range(rng.randint(1, 2)):
                a = rng.uniform(0, TAU)
                zz = z + (z1 - z0) / max(1, tiers - 1) * rng.uniform(0.35, 0.65)
                o = Vector((math.cos(a), math.sin(a), 0))
                cone(b, Vector((0, 0, zz)) + o * tr * 0.3, Vector((0, 0, zz + 0.25)) + o * rng.uniform(0.5, 0.9),
                     tr * 0.3, 5, PAL["bark"][1], PAL["bark"][2], mat=0)
    # crown tip
    tipz = z1 + (top_extra + 0.25 if sparse else 0.15)
    for k in range(5):
        a = TAU * k / 5 + rng.uniform(-.3, .3)
        d = Vector((math.cos(a) * 0.55, math.sin(a) * 0.55, 1.0))
        L = H * 0.07
        leaf(b, Vector((0, 0, tipz - L * 0.4)), d, UP, L, L * 0.4, pal[1], pal[2], lobes=1, fold=0.2, curl=0.05)
    leaf(b, Vector((0, 0, tipz - 0.1)), UP, Vector((1, 0, 0)), H * 0.09, H * 0.025, pal[1], pal[2], lobes=1)
    return b


def gen_oak(rng, v):
    b = B()
    pal = [PAL["oak"], PAL["oak"], PAL["oak_dark"], PAL["oak"], PAL["oak_dark"], PAL["oak_autumn"]][v]
    th = [2.6, 3.2, 2.2, 3.6, 2.0, 2.8][v] * rng.uniform(0.9, 1.1)
    tr = [0.32, 0.36, 0.28, 0.42, 0.24, 0.34][v]
    nb = [3, 4, 3, 4, 2, 3][v]
    pts, radii = trunk(b, rng, th, tr, tr * 0.65, PAL["bark"], sides=9, segs=5, lean=0.1, flare=0.8, lobes=5)
    top = pts[-1]
    clusters = [(top + Vector((0, 0, 1.6 + 0.2 * v % 3)), Vector((1.6, 1.6, 1.3)))]
    a0 = rng.uniform(0, TAU)
    for k in range(nb):
        a = a0 + TAU * k / nb + rng.uniform(-.4, .4)
        out = Vector((math.cos(a), math.sin(a), 0))
        bl = rng.uniform(1.4, 2.3)
        start = top - UP * rng.uniform(0.2, 0.9)
        bp = wobble_path(start, out + UP * rng.uniform(0.8, 1.4), bl, 4, rng, bend=0.12)
        tube(b, bp, [tr * 0.55 * (1 - 0.7 * i / 4) for i in range(5)], 7, bark_fn(PAL["bark"], rng))
        s = rng.uniform(1.2, 1.7)
        clusters.append((bp[-1] + UP * 0.5 * s, Vector((s, s, s * 0.8))))
    for c, rad in clusters:
        canopy(b, c, rad, rng, pal, int(44 * rad.x * rad.y), 0.62, droop=0.55)
    return b


def gen_dead(rng, v):
    b = B()
    h = [3.2, 4.2, 2.4][v]
    tr = [0.3, 0.34, 0.36][v]
    pts, radii = trunk(b, rng, h, tr, tr * 0.5, PAL["bark_gray"], sides=8, segs=6, lean=0.12, flare=0.9, lobes=4)
    top = pts[-1]

    def grow(start, d, length, r, depth):
        bp = wobble_path(start, d, length, 4, rng, bend=0.2, up_bias=0.05)
        tube(b, bp, [r * (1 - 0.8 * i / 4) for i in range(5)], 6 if depth == 0 else 5,
             bark_fn(PAL["bark_gray"], rng), cap1=True)
        if depth < 1:
            for _ in range(rng.randint(1, 3)):
                i = rng.randint(1, 3)
                a = rng.uniform(0, TAU)
                nd = (bp[i] - bp[i - 1]).normalized() + Vector((math.cos(a), math.sin(a), 0.3)) * 0.9
                grow(bp[i], nd, length * 0.55, r * 0.5, depth + 1)
    if v == 2:
        # snapped trunk: splinter on top, one low branch
        cone(b, top, top + UP * 0.6 + Vector((0.15, 0, 0)), tr * 0.5, 6, PAL["bark_gray"][1], PAL["wood"][0], cap=False)
        grow(pts[3], Vector((1, 0.3, 0.8)), 1.4, tr * 0.35, 1)
    else:
        a0 = rng.uniform(0, TAU)
        for k in range(rng.randint(3, 4)):
            a = a0 + TAU * k / 3.5
            grow(top - UP * rng.uniform(0, 0.6), Vector((math.cos(a), math.sin(a), 1.1)), rng.uniform(1.6, 2.4), tr * 0.45, 0)
    return b


def gen_willow(rng, v):
    b = B()
    pal = PAL["willow"]
    th = [2.6, 3.0, 2.2, 3.4, 2.0][v] * rng.uniform(0.9, 1.1)
    tr = [0.5, 0.55, 0.42, 0.6, 0.38][v]
    pts, radii = trunk(b, rng, th, tr, tr * 0.6, PAL["bark"], sides=10, segs=5, lean=0.18, flare=1.0, lobes=5)
    top = pts[-1]
    nb = [4, 5, 3, 5, 3][v]
    clusters = [(top + UP * 1.3, Vector((1.7, 1.7, 1.0)))]
    a0 = rng.uniform(0, TAU)
    for k in range(nb):
        a = a0 + TAU * k / nb + rng.uniform(-.3, .3)
        out = Vector((math.cos(a), math.sin(a), 0))
        bp = wobble_path(top - UP * rng.uniform(0, 0.5), out + UP * 1.0, rng.uniform(1.8, 2.6), 4, rng, bend=0.1, up_bias=-0.12)
        tube(b, bp, [tr * 0.5 * (1 - 0.7 * i / 4) for i in range(5)], 7, bark_fn(PAL["bark"], rng))
        s = rng.uniform(1.4, 1.9)
        clusters.append((bp[-1] + UP * 0.35, Vector((s, s, s * 0.6))))
    for c, rad in clusters:
        canopy(b, c, rad, rng, pal, int(34 * rad.x * rad.y), 0.55, droop=0.9)
        # hanging vines
        for _ in range(int(5 * rad.x)):
            a = rng.uniform(0, TAU)
            zz = rng.uniform(-0.5, 0.05)
            p = c + Vector((math.cos(a) * rad.x * 0.92, math.sin(a) * rad.y * 0.92, zz * rad.z))
            length = min(rng.uniform(1.2, 3.4), p.z - 0.35)
            if length < 0.4:
                continue
            steps = int(length / 0.21)
            sway = Vector((rng.uniform(-.05, .05), rng.uniform(-.05, .05), 0))
            q = p.copy()
            for s_ in range(steps):
                q = q + Vector((0, 0, -0.21)) + sway * math.sin(s_ * 0.6)
                t = s_ / max(1, steps)
                for side in (-1, 1):
                    ang = a + side * 1.2 + s_ * 0.9
                    d = Vector((math.cos(ang) * 0.6, math.sin(ang) * 0.6, -1.0))
                    cb = jit(mix(pal[0], pal[1], 0.5 - 0.3 * t), rng, 0.06)
                    ct = jit(mix(pal[1], pal[2], 0.7 - 0.4 * t), rng, 0.08)
                    leaf(b, q, d, Vector((math.cos(a), math.sin(a), 0)), 0.24 * (1 - 0.35 * t), 0.09, cb, ct, lobes=1, fold=0.3, curl=0.1)
    return b


def gen_birch(rng, v):
    b = B()
    pal = PAL["birch_leaf"]
    H = [7.5, 6.0, 8.5, 5.0, 6.8, 4.2][v] * rng.uniform(0.92, 1.08)
    tr = H * 0.018 + 0.05
    dark, white, bright = PAL["birch"]
    off = Vector((rng.uniform(0, 99), rng.uniform(0, 99), 0))

    def bark(u, th, co):
        n = noise.noise(Vector((math.cos(th) * 1.5, math.sin(th) * 1.5, co.z * 4.0)) + off)
        c = mix(white, bright, max(0.0, math.cos(th - 0.9)) * 0.6)
        if n > 0.32 or co.z < 0.25 + 0.2 * noise.noise(co * 3 + off):
            c = mix(c, dark, 0.85)
        return c
    segs = 16
    pts = wobble_path(Vector((0, 0, -0.1)), Vector((rng.uniform(-.06, .06), rng.uniform(-.06, .06), 1)), H * 0.95, segs, rng, bend=0.03)
    tube(b, pts, [tr * (1 - 0.75 * i / segs) for i in range(segs + 1)], 7, bark, rfn=root_flare(3, 0.4, rng))
    nbr = [6, 5, 7, 4, 6, 3][v]
    for k in range(nbr):
        f = 0.45 + 0.5 * k / max(1, nbr - 1)
        i = int(f * segs)
        a = rng.uniform(0, TAU)
        start = pts[i]
        bp = wobble_path(start, Vector((math.cos(a), math.sin(a), 1.3)), H * rng.uniform(0.14, 0.22), 3, rng, bend=0.1)
        tube(b, bp, [tr * 0.35 * (1 - 0.7 * j / 3) for j in range(4)], 5, bark)
        s = H * rng.uniform(0.09, 0.13)
        canopy(b, bp[-1] + UP * s * 0.3, Vector((s, s, s * 1.35)), rng, pal, int(70 * s * s), 0.36, droop=0.6)
    s = H * 0.12
    canopy(b, pts[-1] + UP * s * 0.4, Vector((s, s, s * 1.5)), rng, pal, int(70 * s * s), 0.36, droop=0.6)
    return b


# ---------------------------------------------------------------- rocks
def rock_col(pal, rng, z0, z1):
    dark, mid, light = pal
    off = Vector((rng.uniform(0, 99), rng.uniform(0, 99), rng.uniform(0, 99)))

    def f(face, co, bevel):
        nz = face.normal.z
        c = mix(dark, mid, 0.35 + 0.65 * (nz * 0.5 + 0.5))
        if nz > 0.55:
            c = mix(c, light, 0.45 * (nz - 0.55) / 0.45 + 0.15)
        if bevel:
            c = mix(c, light, 0.2)
        h = (co.z - z0) / max(0.01, z1 - z0)
        c = mul(c, 0.82 + 0.18 * min(1.0, h * 2))
        return mul(c, 1 + 0.07 * noise.noise(co * 2.5 + off))
    return f


def boulder_pts(rng, size, squash=0.75, n=18):
    sx, sy, sz = size * rng.uniform(0.8, 1.2), size * rng.uniform(0.7, 1.1), size * squash * rng.uniform(0.8, 1.2)
    pts = []
    for _ in range(n):
        d = rand_dir(rng, -0.35, 1.0)
        pts.append(Vector((d.x * sx, d.y * sy, d.z * sz)) * rng.uniform(0.85, 1.05))
    for k in range(6):
        a = TAU * k / 6 + rng.uniform(-.2, .2)
        pts.append(Vector((math.cos(a) * sx * 0.85, math.sin(a) * sy * 0.85, -sz * 0.35)))
    return pts


def place_rock(b, rng, pts, pal, bevel, offset=Vector()):
    z0 = min(p.z for p in pts)
    pts = [p - Vector((0, 0, z0 + 0.04)) + offset for p in pts]
    hull(b, pts, rock_col(pal, rng, offset.z, max(p.z for p in pts)), bevel=bevel)


def gen_boulder(rng, v):
    b = B()
    size = [0.6, 0.9, 1.3, 0.5, 1.1, 0.75, 1.6, 0.4][v]
    pal = PAL["rock_warm"] if v in (2, 5) else PAL["rock"]
    place_rock(b, rng, boulder_pts(rng, size, squash=rng.uniform(0.55, 0.9), n=8 + v % 4 * 2), pal, bevel=size * 0.07)
    if v in (4, 6):  # moss on top
        for _ in range(int(size * 30)):
            d = rand_dir(rng, 0.6, 1.0)
            p = Vector((d.x * size * 0.6, d.y * size * 0.5, size * 0.55 + d.z * 0.05))
            leaf(b, p, Vector((d.x, d.y, -0.3)), UP, 0.18, 0.08, PAL["moss"][0], PAL["moss"][1], lobes=1)
    return b


def gen_pillar(rng, v):
    b = B()
    cols = [1, 2, 3, 2, 1][v]
    pal = PAL["rock"]
    for c in range(cols):
        h = [1.8, 1.4, 1.0][c] * rng.uniform(0.85, 1.15) * (1.3 if v == 4 else 1)
        r = [0.45, 0.38, 0.32][c] * rng.uniform(0.85, 1.1)
        a = rng.uniform(0, TAU)
        off = Vector((math.cos(a), math.sin(a), 0)) * (0 if c == 0 else r * 1.5)
        n = rng.randint(5, 7)
        slope = Vector((rng.uniform(-.35, .35), rng.uniform(-.35, .35)))
        pts = []
        for z in (0.0, 0.5, 1.0):
            for k in range(n):
                aa = TAU * k / n + rng.uniform(-.2, .2)
                rr = r * rng.uniform(0.8, 1.1) * (1 - 0.15 * z)
                x, y = math.cos(aa) * rr, math.sin(aa) * rr
                pts.append(Vector((x, y, z * h + (x * slope.x + y * slope.y) * z)))
        place_rock(b, rng, pts, pal, bevel=0.05, offset=off)
    return b


def gen_flat(rng, v):
    b = B()
    pal = PAL["rock"]
    if v < 4:  # irregular stepping stones
        n, sx, sy = rng.randint(5, 8), rng.uniform(0.3, 0.5), rng.uniform(0.25, 0.42)
    else:  # path slabs
        n, sx, sy = 4, rng.uniform(0.45, 0.8), rng.uniform(0.25, 0.35)
    th = rng.uniform(0.08, 0.14)
    pts = []
    for k in range(n):
        a = TAU * k / n + rng.uniform(-.25, .25) + (math.pi / 4 if n == 4 else 0)
        x, y = math.cos(a) * sx * rng.uniform(0.85, 1.1), math.sin(a) * sy * rng.uniform(0.85, 1.1)
        if n == 4:
            x, y = math.copysign(sx, x) * rng.uniform(0.92, 1.0), math.copysign(sy, y) * rng.uniform(0.92, 1.0)
        pts.append(Vector((x, y, 0)))
        pts.append(Vector((x * 0.94, y * 0.94, th * rng.uniform(0.8, 1.2))))
    place_rock(b, rng, pts, pal, bevel=0.025)
    return b


def gen_pebbles(rng, v):
    b = B()
    for k in range([4, 6, 8, 5][v]):
        s = rng.uniform(0.07, 0.22) * (1.6 if k == 0 else 1)
        off = Vector((rng.uniform(-.45, .45), rng.uniform(-.35, .35), 0)) * (0 if k == 0 else 1)
        place_rock(b, rng, boulder_pts(rng, s, 0.6, 11), PAL["rock"] if k % 2 else PAL["rock_warm"], s * 0.08, off)
    return b


# ---------------------------------------------------------------- wood
def log_bark(pal, rng, moss, r_top=0.4):
    base = bark_fn(pal, rng, freq=1.6, side_light=0.15)
    off = Vector((rng.uniform(0, 99), rng.uniform(0, 99), 0))

    def f(u, th, co):
        c = base(u, th, co)
        if moss and co.z > 0.5 * r_top and noise.noise(co * 1.8 + off) > 0.05:
            c = mix(PAL["moss"][0], PAL["moss"][1], 0.5 + 0.5 * noise.noise(co * 4 + off))
        return c
    return f


def gen_log(rng, v):
    b = B()
    L = [3.0, 2.2, 3.8, 1.6, 2.8][v]
    r = [0.26, 0.2, 0.32, 0.22, 0.28][v]
    moss = v in (2, 4)
    pts = wobble_path(Vector((-L / 2, 0, 0)), Vector((1, rng.uniform(-.1, .1), 0)), L, 6, rng, bend=0.04)
    for p in pts:
        p.z = r * 0.85
    # frame of first ring: rotate so theta=pi/2 points up (for moss)
    tube(b, pts, [r * (1 - 0.15 * i / 6) for i in range(7)], 9, log_bark(PAL["bark"], rng, moss, r * 1.6),
         cap0_style="wood", cap1_style="broken" if v in (1, 3) else "wood", rng=rng)
    for _ in range(rng.randint(1, 3)):
        i = rng.randint(1, 5)
        a = rng.uniform(0.3, math.pi - 0.3)
        o = Vector((0, math.cos(a), math.sin(a)))
        cone(b, pts[i] + o * r * 0.7, pts[i] + o * (r + rng.uniform(0.25, 0.5)) + Vector((rng.uniform(-.2, .2), 0, 0)),
             r * 0.28, 5, PAL["bark"][1], PAL["wood"][1], mat=0)
    return b


def gen_branch(rng, v):
    b = B()
    L = [2.4, 1.8, 3.0, 1.4][v]
    r = [0.08, 0.06, 0.1, 0.05][v]
    pts = wobble_path(Vector((-L / 2, 0, 0)), Vector((1, 0, 0)), L, 6, rng, bend=0.12)
    for p in pts:
        p.z = r * 0.9 + max(0.0, p.z) * 0.1
    bf = bark_fn(PAL["bark"], rng, freq=2.5)
    tube(b, pts, [r * (1 - 0.6 * i / 6) for i in range(7)], 6, bf, cap0_style="wood", cap1=True)
    for _ in range([2, 1, 3, 2][v]):
        i = rng.randint(2, 4)
        side = rng.choice((-1, 1))
        d = (pts[i + 1] - pts[i]).normalized() + Vector((0, side * 0.9, rng.uniform(0.1, 0.6)))
        sp = wobble_path(pts[i], d, L * rng.uniform(0.25, 0.4), 3, rng, bend=0.15)
        tube(b, sp, [r * 0.55 * (1 - 0.7 * j / 3) for j in range(4)], 5, bf)
    return b


def gen_stump(rng, v):
    b = B()
    h = [0.45, 0.7, 0.35, 0.9, 0.55][v]
    r = [0.38, 0.45, 0.3, 0.5, 0.4][v]
    broken = v in (1, 3)
    pts = [Vector((0, 0, -0.1)), Vector((0, 0, h * 0.35)), Vector((0, 0, h))]
    tube(b, pts, [r * 1.05, r, r * 0.95], 11, log_bark(PAL["bark"], rng, v == 4, h * 1.4),
         rfn=root_flare(5, 0.9, rng, rings=2), cap0=False, cap1_style="broken" if broken else "wood", rng=rng)
    a0 = rng.uniform(0, TAU)
    for k in range(rng.randint(2, 4)):
        a = a0 + TAU * k / 3.3
        o = Vector((math.cos(a), math.sin(a), 0))
        rp = [o * r * 0.6 + UP * h * 0.25, o * r * 1.3 + UP * 0.08, o * r * 2.0 - UP * 0.05]
        tube(b, rp, [r * 0.3, r * 0.18, r * 0.06], 6, bark_fn(PAL["bark"], rng))
    if v == 4:
        for k in range(3):
            a = a0 + 0.5 + k * 0.35
            o = Vector((math.cos(a), math.sin(a), 0))
            mushroom(b, rng, o * (r + 0.15) + o.cross(UP) * 0.05 * k, 0.6 + 0.2 * k, "brown")
    return b


# ---------------------------------------------------------------- plants
def gen_bush(rng, v, flowering=None):
    b = B()
    pal = [PAL["bush"], PAL["bush_lime"], PAL["oak_dark"], PAL["bush"], PAL["bush_teal"], PAL["bush_lime"]][v % 6]
    if flowering:
        pal = [PAL["bush"], PAL["oak_dark"], PAL["bush_teal"], PAL["bush"]][v % 4]
    size = [0.6, 0.45, 0.75, 0.5, 0.6, 0.35][v % 6] * rng.uniform(0.9, 1.1)
    n = rng.randint(3, 5)
    cs = []
    for k in range(n):
        a = TAU * k / n + rng.uniform(-.4, .4)
        rr = 0 if k == 0 else size * rng.uniform(0.5, 0.8)
        s = size * (1.0 if k == 0 else rng.uniform(0.6, 0.8))
        c = Vector((math.cos(a) * rr, math.sin(a) * rr, s * 0.75))
        cs.append((c, s))
        canopy(b, c, Vector((s, s, s * 0.8)), rng, pal, int(55 * s * s / 0.25 + 12), size * 0.5, droop=0.5, zmin=-0.2)
    if flowering:
        pet = FLOWER[flowering]
        for _ in range(int(size * 55)):
            c, s = rng.choice(cs)
            u = rand_dir(rng, 0.0, 1.0)
            p = c + Vector((u.x * s, u.y * s, u.z * s * 0.8)) * 1.02
            flower(b, p, u, size * 0.16, pet, CENTER["y"], n=5, cup=0.15)
    return b


def stem_with_flower(b, rng, base, h, pet, center, n=5, r=0.06, cup=0.25, lean=0.25):
    d = Vector((rng.uniform(-lean, lean), rng.uniform(-lean, lean), 1))
    pts = wobble_path(base, d, h, 3, rng, bend=0.08)
    tube(b, pts, [0.012, 0.01, 0.009, 0.008], 3, lambda u, th, co: mix(*PAL["stem"], u), cap0=False, cap1=False, smooth=True)
    top = pts[-1]
    flower(b, top, (pts[-1] - pts[-2]).normalized() + UP, r, pet, center, n=n, cup=cup)
    return pts


def rosette(b, rng, c, n, L, pal, up_tilt=0.35, lobes=1, droop=0.2):
    a0 = rng.uniform(0, TAU)
    for k in range(n):
        a = a0 + TAU * k / n + rng.uniform(-.2, .2)
        d = Vector((math.cos(a), math.sin(a), up_tilt * rng.uniform(0.7, 1.3)))
        ll = L * rng.uniform(0.8, 1.15)
        leaf(b, c, d, UP, ll, ll * 0.38, jit(pal[0], rng), jit(pal[2] if len(pal) > 2 else pal[1], rng),
             lobes=lobes, fold=0.3, curl=droop)


def gen_flowers(rng, v):
    b = B()
    kind = ["daisy", "poppy", "blue", "buttercup", "lupine", "pink", "meadow", "orange"][v]
    rosette(b, rng, Vector((0, 0, 0.01)), 7, 0.2, PAL["fern"], up_tilt=0.25)
    n = rng.randint(4, 8)
    for k in range(n):
        base = Vector((rng.uniform(-.18, .18), rng.uniform(-.18, .18), 0))
        h = rng.uniform(0.22, 0.45)
        if kind == "daisy":
            stem_with_flower(b, rng, base, h, FLOWER["white"], CENTER["y"], n=8, r=0.06, cup=0.05)
        elif kind == "poppy":
            stem_with_flower(b, rng, base, h * 1.2, FLOWER["red"], CENTER["d"], n=5, r=0.07, cup=0.55)
        elif kind == "buttercup":
            stem_with_flower(b, rng, base, h * 0.8, FLOWER["yellow"], CENTER["y"], n=5, r=0.045, cup=0.45)
        elif kind == "orange":
            stem_with_flower(b, rng, base, h, FLOWER["orange"], CENTER["d"], n=6, r=0.055, cup=0.35)
        elif kind == "pink":
            stem_with_flower(b, rng, base, h, FLOWER["pink"], CENTER["y"], n=5, r=0.06, cup=0.3)
        elif kind == "blue":
            pts = stem_with_flower(b, rng, base, h * 0.9, FLOWER["blue"], FLOWER["white"][1], n=5, r=0.045, cup=0.6)
        elif kind == "lupine":
            pts = stem_with_flower(b, rng, base, h * 1.5, FLOWER["purple"], FLOWER["purple"][1], n=5, r=0.035, cup=0.5)
            top, below = pts[-1], pts[-2]
            for j in range(5):
                p = below.lerp(top, j / 5)
                for a in (0, 2.1, 4.2):
                    o = Vector((math.cos(a + j), math.sin(a + j), 0.6))
                    flower(b, p + o * 0.025, o, 0.03, FLOWER["purple"], FLOWER["purple"][1], n=5, cup=0.5)
        else:  # meadow mix
            col = rng.choice(["white", "yellow", "purple", "pink", "red"])
            stem_with_flower(b, rng, base, h, FLOWER[col], CENTER["y"], n=rng.choice((5, 6, 8)), r=0.05, cup=0.3)
    return b


def gen_grass(rng, v):
    b = B()
    pal = PAL["grass_dry"] if v == 4 else PAL["grass"]
    n = [16, 24, 30, 12, 22][v]
    H = [0.35, 0.5, 0.6, 0.25, 0.45][v]
    for _ in range(n):
        a = rng.uniform(0, TAU)
        rr = rng.uniform(0, 0.15)
        base = Vector((math.cos(a) * rr, math.sin(a) * rr, -0.02))
        out = Vector((math.cos(a), math.sin(a), 0))
        h = H * rng.uniform(0.6, 1.1)
        lean = rng.uniform(0.15, 0.6)
        side = out.cross(UP).normalized()
        w = rng.uniform(0.025, 0.04)
        p1 = base + UP * h * 0.5 + out * h * lean * 0.3
        p2 = base + UP * h + out * h * lean
        i0, i1 = b.vert(base + side * w), b.vert(base - side * w)
        i2, i3 = b.vert(p1 - side * w * 0.7), b.vert(p1 + side * w * 0.7)
        i4 = b.vert(p2)
        cb, cm, ct = jit(pal[0], rng), jit(pal[1], rng), jit(pal[2], rng, 0.1)
        b.face([i0, i1, i2, i3], [cb, cb, cm, cm], 1)
        b.face([i3, i2, i4], [cm, cm, ct], 1)
    return b


def gen_fern(rng, v):
    b = B()
    pal = PAL["fern"]
    n = [7, 9, 6, 8][v]
    Lf = [0.8, 1.0, 0.6, 0.9][v]
    a0 = rng.uniform(0, TAU)
    for k in range(n):
        a = a0 + TAU * k / n + rng.uniform(-.2, .2)
        out = Vector((math.cos(a), math.sin(a), 0))
        L = Lf * rng.uniform(0.8, 1.1)
        segs = 9
        pts = []
        for i in range(segs + 1):
            t = i / segs
            pts.append(out * L * t * 0.85 + UP * (L * 0.7 * math.sin(t * math.pi * 0.75) - 0.02))
        tube(b, pts, [0.012 * (1 - 0.8 * i / segs) for i in range(segs + 1)], 3, lambda u, th, co: mix(*PAL["stem"], u),
             cap0=False, cap1=False)
        side = out.cross(UP).normalized()
        for i in range(1, segs):
            t = i / segs
            ll = 0.17 * (1 - t) + 0.04
            for s in (-1, 1):
                d = side * s + (pts[i + 1] - pts[i]).normalized() * 0.5 + Vector((0, 0, -0.25))
                leaf(b, pts[i], d, UP, ll, ll * 0.3, jit(mix(pal[0], pal[1], t), rng, 0.06),
                     jit(mix(pal[1], pal[2], 0.3 + t * 0.7), rng, 0.08), lobes=2, fold=0.25, curl=0.15)
    return b


def mushroom(b, rng, base, s, kind):
    h, cr = 0.16 * s * rng.uniform(0.8, 1.2), 0.09 * s
    if kind == "tall":
        h, cr = 0.3 * s, 0.11 * s
    stem_c = C("#efe6d2")
    pts = [base - UP * 0.02, base + UP * h * 0.5 + Vector((rng.uniform(-.01, .01), 0, 0)), base + UP * h]
    tube(b, pts, [cr * 0.32, cr * 0.26, cr * 0.22], 6, lambda u, th, co: mix(mul(stem_c, 0.8), stem_c, u), cap0=False, cap1=False)
    top = pts[-1]
    capc = {"red": C("#d02a1e"), "brown": C("#8a5a32"), "tall": C("#c8a070"), "orange": C("#e07a24")}[kind]
    prof = [(1.0, -0.05), (0.98, 0.18), (0.8, 0.45), (0.45, 0.7), (0.05, 0.78)] if kind != "tall" else \
        [(1.0, -0.15), (0.95, 0.05), (0.6, 0.25), (0.2, 0.35), (0.03, 0.38)]
    cpts = [top + UP * z * cr for _, z in prof]
    off = Vector((rng.uniform(0, 99), rng.uniform(0, 99), 0))

    def capcol(u, th, co):
        c = mix(mul(capc, 0.75), capc, u * 1.4)
        if kind == "red" and u > 0.2 and noise.noise(co * 60 + off) > 0.35:
            c = C("#fff4e6")
        return c
    tube(b, cpts, [cr * r for r, _ in prof], 9, capcol, cap0=True, cap1=False, capcol=C("#e8d8b8"), smooth=True)


def gen_mushrooms(rng, v):
    b = B()
    kind = ["red", "brown", "tall", "orange", "red"][v]
    n = [3, 5, 2, 4, 1][v]
    for k in range(n):
        p = Vector((rng.uniform(-.12, .12), rng.uniform(-.12, .12), 0)) if k else Vector()
        mushroom(b, rng, p, (1.4 if k == 0 else rng.uniform(0.6, 1.0)) * (2.0 if v == 4 else 1.0), kind)
    if v in (0, 1):
        rosette(b, rng, Vector((0, 0, 0.0)), 5, 0.14, PAL["grass"], up_tilt=0.3)
    return b


def gen_sprout(rng, v):
    b = B()
    pal = [PAL["bush"], PAL["bush_lime"], PAL["fern"], PAL["oak_dark"], PAL["bush_teal"], PAL["birch_leaf"]][v]
    rosette(b, rng, Vector((0, 0, 0)), rng.randint(5, 8), [0.22, 0.18, 0.28, 0.2, 0.2, 0.15][v], pal,
            up_tilt=rng.uniform(0.4, 0.9), lobes=2, droop=0.25)
    if v in (2, 3):
        rosette(b, rng, Vector((0, 0, 0.05)), 4, 0.16, pal, up_tilt=1.4, lobes=2, droop=0.2)
    return b


# ---------------------------------------------------------------- catalogue
def catalogue():
    """(name, category, row, fn)."""
    S = []

    def add(prefix, cat, row, fn, n, **kw):
        for i in range(n):
            S.append(("%s_%02d" % (prefix, i + 1), cat, row, (lambda r, i=i, fn=fn, kw=kw: fn(r, i, **kw))))
    add("pine", "trees", "pine", gen_pine, 8)
    add("oak", "trees", "oak", gen_oak, 6)
    add("willow", "trees", "willow", gen_willow, 5)
    add("birch", "trees", "birch", gen_birch, 6)
    add("tree_dead", "trees", "dead", gen_dead, 3)
    add("boulder", "rocks", "boulder", gen_boulder, 8)
    add("rock_pillar", "rocks", "pillar", gen_pillar, 5)
    add("stone_flat", "rocks", "flat", gen_flat, 8)
    add("pebbles", "rocks", "flat", gen_pebbles, 4)
    add("log", "wood", "log", gen_log, 5)
    add("branch", "wood", "log", gen_branch, 4)
    add("stump", "wood", "stump", gen_stump, 5)
    add("bush", "plants", "bush", gen_bush, 6)
    for i, col in enumerate(["red", "white", "yellow", "pink"]):
        S.append(("bush_flowering_%02d" % (i + 1), "plants", "bush_fl", (lambda r, i=i, col=col: gen_bush(r, i, col))))
    add("flowers", "plants", "flowers", gen_flowers, 8)
    add("grass", "plants", "small", gen_grass, 5)
    add("fern", "plants", "small", gen_fern, 4)
    add("mushrooms", "plants", "small2", gen_mushrooms, 5)
    add("sprout", "plants", "small2", gen_sprout, 6)
    return S


# ---------------------------------------------------------------- scene
def material(name, cull, color=None):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Roughness"].default_value = 0.9
    for key in ("Specular IOR Level", "Specular"):
        if key in bs.inputs:
            bs.inputs[key].default_value = 0.15
    if color is None:
        ca = nt.nodes.new("ShaderNodeVertexColor")
        ca.layer_name = "Color"
        nt.links.new(ca.outputs["Color"], bs.inputs["Base Color"])
    else:
        bs.inputs["Base Color"].default_value = color
    nt.links.new(bs.outputs[0], out.inputs[0])
    m.use_backface_culling = cull
    return m


def get_scene():
    sc = bpy.data.scenes.get(SCENE)
    if sc is None:
        if bpy.context.window is None:  # background run: reuse the only scene
            sc = bpy.context.scene
            sc.name = SCENE
        else:
            sc = bpy.data.scenes.new(SCENE)
    if bpy.context.window is not None:
        bpy.context.window.scene = sc
    for ob in list(sc.objects):
        data = ob.data
        bpy.data.objects.remove(ob)
        if data is not None and data.users == 0:
            if isinstance(data, bpy.types.Mesh):
                bpy.data.meshes.remove(data)
            elif isinstance(data, bpy.types.Curve):
                bpy.data.curves.remove(data)
    for c in list(sc.collection.children_recursive):
        bpy.data.collections.remove(c)
    return sc


def sub_coll(parent, name):
    c = bpy.data.collections.new(name)
    parent.children.link(c)
    return c


def label(text, loc, size, coll, mat):
    cu = bpy.data.curves.new(text, "FONT")
    cu.body = text
    cu.size = size
    cu.align_x = "CENTER"
    cu.align_y = "TOP"
    ob = bpy.data.objects.new("lbl_" + text, cu)
    ob.location = loc
    cu.materials.append(mat)
    coll.objects.link(ob)
    return ob


def build_all(only=None):
    sc = get_scene()
    root = sc.collection
    kit = sub_coll(root, "FK_Assets")
    misc = sub_coll(root, "FK_Stage")
    mats = [material("FK_Solid", True), material("FK_Leaves", False)]
    lbl_mat = material("FK_Label", True, C("#3a4450"))
    cats = {}
    stats = []
    rows = {}
    for name, cat, row, fn in catalogue():
        if only and not any(name.startswith(o) for o in only):
            continue
        if cat not in cats:
            cats[cat] = sub_coll(kit, "FK_" + cat)
        rng = random.Random("oathless-forest-" + name)
        b = fn(rng)
        ob = b.to_object(name, cats[cat], mats)
        ob["fk_category"] = cat
        ob["fk_row"] = row
        rows.setdefault((cat, row), []).append(ob)
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        zmin = min(v.co.z for v in ob.data.vertices)
        stats.append((name, tris, tuple(round(x, 2) for x in ob.dimensions), round(zmin, 2)))
    layout(rows, cats, misc, lbl_mat)
    stage(sc, misc)
    return {"assets": len(stats), "tris_total": sum(s[1] for s in stats), "stats": stats}


ORDER = ["plants", "wood", "rocks", "trees"]  # front to back


def layout(rows, cats, misc, lbl_mat):
    y = 0.0
    for cat in ORDER:
        for (c, row), obs in rows.items():
            if c != cat:
                continue
            gap = {"trees": 1.2, "rocks": 0.5, "wood": 0.5, "plants": 0.3}[cat]
            lsize = {"trees": 0.55, "rocks": 0.22, "wood": 0.22, "plants": 0.09}[cat]
            depth = 0.0
            x = 0.0
            placed = []
            for ob in obs:
                bb = [Vector(v) for v in ob.bound_box]
                mnx, mxx = min(v.x for v in bb), max(v.x for v in bb)
                mny, mxy = min(v.y for v in bb), max(v.y for v in bb)
                placed.append((ob, x - mnx, mny, mxy))
                x += (mxx - mnx) + gap
                depth = max(depth, mxy - mny)
            width = x - gap
            for ob, px, mny, mxy in placed:
                ob.location = (px - width / 2, y + lsize * 2.2 - mny, 0)
                lb = label(ob.name, (ob.location.x, y + lsize * 1.6, 0.005), lsize, misc, lbl_mat)
                lb["fk_category"] = cat
            tallest = max(o.dimensions.z for o, *_ in placed)
            y += depth + lsize * 2.2 + gap * 1.3 + tallest * 0.45
        y += 1.0


def stage(sc, misc):
    me = bpy.data.meshes.new("fk_ground")
    s = 400
    me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
    g = bpy.data.objects.new("fk_ground", me)
    me.materials.append(material("FK_Ground", True, C("#b7c4d0")))
    misc.objects.link(g)
    sun_d = bpy.data.lights.new("fk_sun", "SUN")
    sun_d.energy = 3.2
    sun_d.angle = math.radians(4)
    sun = bpy.data.objects.new("fk_sun", sun_d)
    sun.rotation_euler = (math.radians(42), 0, math.radians(58))
    misc.objects.link(sun)
    cam_d = bpy.data.cameras.new("fk_cam")
    cam_d.type = "ORTHO"
    cam_d.clip_end = 2000
    cam = bpy.data.objects.new("fk_cam", cam_d)
    cam.rotation_euler = (math.radians(42), 0, 0)
    misc.objects.link(cam)
    sc.camera = cam
    w = sc.world or bpy.data.worlds.new("fk_world")
    sc.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = C("#cfd9e2")
        bg.inputs[1].default_value = 0.75
    r = sc.render
    r.engine = "BLENDER_EEVEE"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 2400, 1400, 100
    sc.view_settings.view_transform = "Standard"
    ee = sc.eevee
    for k, v in (("taa_render_samples", 48), ("use_gtao", True), ("gtao_distance", 1.5), ("use_shadows", True),
                 ("shadow_resolution_scale", 1.0), ("use_raytracing", False)):
        try:
            setattr(ee, k, v)
        except Exception:
            pass


def frame(sc, obs, margin=1.06):
    cam = sc.camera
    R = cam.rotation_euler.to_matrix()
    right, up, fwd = R @ Vector((1, 0, 0)), R @ Vector((0, 1, 0)), R @ Vector((0, 0, -1))
    pts = [ob.matrix_world @ Vector(v) for ob in obs for v in ob.bound_box]
    xs, ys, zs = [p.dot(right) for p in pts], [p.dot(up) for p in pts], [p.dot(fwd) for p in pts]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    cam.location = right * cx + up * cy + fwd * (min(zs) - 100)
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    asp = sc.render.resolution_x / sc.render.resolution_y
    cam.data.ortho_scale = max(w, h * asp) * margin


def render_sheets(which=None, outdir=SHEET_DIR):
    sc = bpy.data.scenes[SCENE]
    os.makedirs(outdir, exist_ok=True)
    kit = bpy.data.collections["FK_Assets"]
    done = []
    for cat in (which or ORDER):
        for c in kit.children:
            c.hide_render = not (cat == "overview" or c.name == "FK_" + cat)
        obs = [o for o in sc.objects if o.get("fk_category") and (cat == "overview" or o["fk_category"] == cat)]
        for o in sc.objects:
            if o.type == "FONT":
                o.hide_render = not (cat == "overview" or o.get("fk_category") == cat)
        frame(sc, obs)
        sc.render.filepath = os.path.join(outdir, "forest_kit_%s.png" % cat)
        bpy.ops.render.render(write_still=True, scene=sc.name)
        done.append(sc.render.filepath)
    for c in kit.children:
        c.hide_render = False
    if which is None:
        done.append(compose_overview(outdir))
    return done


def compose_overview(outdir=SHEET_DIR):
    """2x2 grid of the four category sheets (trees, rocks / wood, plants)."""
    import numpy as np
    grid = [["trees", "rocks"], ["wood", "plants"]]
    tiles = {}
    for row in grid:
        for cat in row:
            img = bpy.data.images.load(os.path.join(outdir, "forest_kit_%s.png" % cat), check_existing=False)
            w, h = img.size
            px = np.empty(w * h * 4, dtype=np.float32)
            img.pixels.foreach_get(px)
            tiles[cat] = px.reshape(h, w, 4)
            bpy.data.images.remove(img)
    h, w = tiles["trees"].shape[:2]
    out = np.ones((h * 2, w * 2, 4), dtype=np.float32)
    for r, row in enumerate(grid):  # image rows go bottom-up
        for c, cat in enumerate(row):
            out[(1 - r) * h:(2 - r) * h, c * w:(c + 1) * w] = tiles[cat]
    img = bpy.data.images.new("fk_overview", w * 2, h * 2, alpha=True)
    img.pixels.foreach_set(out.ravel())
    img.scale(w, h)
    path = os.path.join(outdir, "forest_kit_overview.png")
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    return path


def export_all(outdir=EXPORT_DIR):
    sc = bpy.data.scenes[SCENE]
    os.makedirs(outdir, exist_ok=True)
    vl = sc.view_layers[0]
    obs = [o for o in sc.objects if o.type == "MESH" and o.get("fk_category")]
    # the exporter also sees objects selected in other scenes: clear them, restore after
    was = [(o, layer) for s in bpy.data.scenes for layer in s.view_layers for o in s.objects if o.select_get(view_layer=layer)]
    for o, layer in was:
        o.select_set(False, view_layer=layer)
    out = []
    if bpy.context.window is not None:
        bpy.context.window.scene = sc
    if True:
        for o in obs:
            loc = o.location.copy()
            o.location = (0, 0, 0)
            o.select_set(True, view_layer=vl)
            vl.objects.active = o
            path = os.path.join(outdir, o.name + ".glb")
            bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                                      export_yup=True, export_materials="EXPORT", export_vertex_color="MATERIAL",
                                      export_normals=True, export_texcoords=False, export_animations=False,
                                      export_cameras=False, export_lights=False, export_extras=False)
            o.select_set(False, view_layer=vl)
            o.location = loc
            out.append(path)
    for o, layer in was:
        if o.name in layer.objects:
            o.select_set(True, view_layer=layer)
    return out


def run_cli():
    """blender -b --factory-startup --python forest_kit.py -- [build] [export] [sheets] [preview]"""
    import sys
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["build", "export", "sheets"]
    print(build_all()["tris_total"], "tris")
    if "export" in args:
        print(len(export_all()), "exported")
    if "sheets" in args or "preview" in args:
        if "preview" in args:
            bpy.context.scene.render.resolution_percentage = 50
        print(render_sheets())
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "forest_kit.blend"), compress=True)


if __name__ == "__main__":
    run_cli()

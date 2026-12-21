"""The second set of building pieces, for building_kit.py (which calls make() with itself):

  new shapes in the first materials   half-width walls (plain, window), half-height walls; roof corners (outer, inner),
                                      a small roof over half a cell and its corners, the end of a ridge, a pyramid
  new wall materials                  wattle and daub, fieldstone, boards and battens, blackstone, living willow
  new roof materials                  slate, turf, boards

Families build_half_<material> and build_roofs_<material> (category build_shapes), build_wall_<new material> and
build_roof_<new material> (category build_materials). Same conventions as the first kit: front -Y, base z 0, a wall
centred on its edge line, a roof over its cell."""
import math
from contextlib import contextmanager

from mathutils import Vector, noise

V = Vector


def make(B):
    """B = the building_kit module: its helpers, its sizes (which the half pieces change for a while)."""
    W, S3, F2 = B.W, B.S3, B.F2
    M, UP, C, card, facing, mixc, mulc, rand_unit, smooth01, tube = B.M, B.UP, B.C, B.card, B.facing, B.mixc, B.mulc, B.rand_unit, B.smooth01, B.tube
    beam, place, _bm_box, log_between, weathered, slab, spans, block_row = B.beam, B.place, B._bm_box, B.log_between, B.weathered, B.slab, B.spans, B.block_row
    X, Y = V((1, 0, 0)), V((0, 1, 0))
    CELL, RISE = B.CELL, B.RISE
    H = CELL / 2
    PITCH = RISE / CELL  # rise per metre of a lean roof (a ridge roof is twice as steep)

    @contextmanager
    def sizes(**kw):
        old = {k: getattr(B, k) for k in kw}
        for k, v in kw.items():
            setattr(B, k, v)
        try:
            yield
        finally:
            for k, v in old.items():
                setattr(B, k, v)

    HALF_WIN = (-0.32, 0.32, 1.05, 2.05)
    HALF_STONE_WIN = (-0.3, 0.3, 1.125, 2.25)

    # ============================================================ the first materials, new widths and heights

    def gen_half(material):
        def fn(rng, v):
            """v0 half-width (1.5 m), v1 half-width with a window, v2 half-height (1.5 m) of the full width."""
            m = M()
            wall = {"log": B.wall_log, "stone": B.wall_stone, "timber": B.wall_timber}[material]
            if v == 2:
                with sizes(LOW_H=1.5):
                    wall(m, rng, "plain", True)
            else:
                with sizes(HALF=H / 2, WIN=HALF_WIN, STONE_WIN=HALF_STONE_WIN):
                    wall(m, rng, "window" if v == 1 else "plain", False)
            return m
        return fn

    # ============================================================ roofs: planes of any outline

    def lift(pts, th):
        a, b, c = pts[0], pts[1], pts[2] if (pts[2] - pts[1]).length > 1e-4 else pts[3]
        n = (b - a).cross(c - a).normalized()
        if n.z < 0:
            n = -n
        return n

    def plane(m, rng, kind, pts):
        """One roof plane: pts = eave left, eave right, top right, top left (the two tops the same = a triangle),
        overhang included; rows run along the eave."""
        e0, e1, t1, t0 = (V(p) for p in pts)
        n = lift([e0, e1, t1, t0], 0)
        ln = max((t0 - e0).length, (t1 - e1).length)
        if kind == "thatch":
            th = 0.34
            col = B.thatch_col(rng, "#c4b498", 0.4)
            slab(m, rng, [p + n * th * 0.5 for p in (e0, e1, t1, t0)], th, "thatch", col, 1.2, 8, 0.07, up=UP)
            out = (e0 - t0).normalized()
            B.straws(m, rng, e0 + n * 0.05, e1 + n * 0.05, out, int((e1 - e0).length * 9), 0.42)
        elif kind == "turf":
            th = 0.26
            seed = V((rng.uniform(0, 90), 0, 0))
            earth = lambda co, nn: mixc(mulc(C("#8a9a4e"), 0.75 + 0.35 * noise.noise(co * 1.2 + seed)), C("#5a4632"), 0.6 if nn.z < 0.5 else 0.0)  # noqa: E731
            slab(m, rng, [p + n * th * 0.5 for p in (e0, e1, t1, t0)], th, "thatch", earth, 1.4, 8, 0.06, up=UP)
            # Birch bark under the sod shows at the eave, a log holds the sod.
            beam(m, rng, e0 - n * 0.02, e1 - n * 0.02, 0.06, 0.12, n, "#d8d0c0")
            log_between(m, rng, e0 + n * 0.12, e1 + n * 0.12, 0.09, "bark_birch", segs=3, sag=0.0, sides=7)
            # Grass and a few flowers on top, longer where it hangs over.
            area = (e1 - e0).length * ln * (0.5 if (t1 - t0).length < 1e-3 else 1.0)
            for k in range(int(area * 26)):
                s, t = rng.random(), rng.random()
                if (t1 - t0).length < 1e-3 and s > 1.0 - t:
                    s, t = 1.0 - s, 1.0 - t  # inside the triangle
                p = e0.lerp(e1, s).lerp(t0.lerp(t1, s), t) + n * (th * 0.95)
                d = (n + rand_unit(rng) * 0.45).normalized()
                card(m, p, d, d.cross(n).normalized() if d.cross(n).length > 0.1 else X, rng.uniform(0.28, 0.5), 0.36,
                     "grass_short" if rng.random() < 0.6 else "grass_tall", mulc(C(rng.choice(["#90a660", "#86a25a", "#a8a468"])), rng.uniform(0.7, 1.0)),
                     normal=n, segs=1, face=facing(n, rng))
            out = (e0 - t0).normalized()
            for k in range(int((e1 - e0).length * 7)):
                p = e0.lerp(e1, rng.random()) + n * th
                card(m, p, (out - n * 0.3 + rand_unit(rng) * 0.2).normalized(), (e1 - e0).normalized(), rng.uniform(0.3, 0.5), 0.35, "grass_tall",
                     mulc(C("#8a9a58"), rng.uniform(0.6, 1.0)), normal=n, segs=2, face=facing(n, rng))
        else:
            course = {"shingle": 0.42, "slate": 0.3, "boards": 0.36}[kind]
            rows = max(2, int(ln / course))
            tint = {"shingle": ["#b8b0a4", "#c0b4a4", "#aca498"], "slate": ["#7e8692", "#747c88", "#868a90"], "boards": ["#a89480", "#9a8a78", "#b0a08c"]}[kind]
            for k in range(rows):
                f0, f1 = k / rows, min(1.0, (k + 1) / rows + 0.08 / ln)
                a0, a1 = e0.lerp(t0, f0), e1.lerp(t1, f0)
                b0, b1 = e0.lerp(t0, f1), e1.lerp(t1, f1)
                if (a1 - a0).length < 0.08 and (b1 - b0).length < 0.08:
                    continue
                tilt = n * 0.03
                if kind == "slate":  # one slate at a time, staggered
                    w = (a1 - a0).length
                    s = -rng.uniform(0.0, 0.5) * 0.3 / max(w, 0.3) if k % 2 else 0.0
                    while s < 1.0:
                        s1 = min(1.0, s + rng.uniform(0.22, 0.34) / max(w, 0.05))
                        lo, hi = max(0.0, s), s1
                        q = [a0.lerp(a1, lo) + n * 0.07 + tilt, a0.lerp(a1, hi) + n * 0.07 + tilt, b0.lerp(b1, hi) + n * 0.04, b0.lerp(b1, lo) + n * 0.04]
                        if (q[1] - q[0]).length > 0.04 or (q[2] - q[3]).length > 0.04:
                            g = q[0].lerp(q[1], 0.5)
                            q = [p + (p - g) * -0.03 for p in q]
                            slab(m, rng, q, 0.025, "stone_block", W.rock_colour(rng, 0.12, tint=rng.choice(tint)), 1.4, 1, 0.0, up=UP)
                        s = s1
                else:
                    mat = "shingles" if kind == "shingle" else "planks"
                    slab(m, rng, [a0 + n * 0.07 + tilt, a1 + n * 0.07 + tilt, b1 + n * 0.04, b0 + n * 0.04], 0.035, mat, weathered(rng, rng.choice(tint), 0.35),
                         3.4 if kind == "shingle" else 1.6, 2, 0.0, up=UP)
            if kind == "boards":  # battens holding the boards, down the slope
                for s in (0.12, 0.5, 0.88):
                    a, b = e0.lerp(e1, s), t0.lerp(t1, s)
                    if (b - a).length > 0.3:
                        beam(m, rng, a + n * 0.13, b + n * 0.1, 0.08, 0.05, n, "#6a584a")
        return n

    def cap(m, rng, kind, a, b):
        """What covers a ridge or a hip from a to b."""
        a, b = V(a), V(b)
        if kind in ("thatch", "turf"):
            tc = B.thatch_col(rng, "#a0947c", 0.3) if kind == "thatch" else (lambda co, n: mulc(C("#7a8a4a"), 0.7 + 0.3 * noise.noise(co * 2)))
            log_between(m, rng, a + UP * 0.3, b + UP * 0.3, 0.2 if kind == "thatch" else 0.16, "thatch", lambda f, th, co: tc(co, UP), segs=4, sag=0.0, sides=9)
        else:
            d = (b - a).normalized()
            side = d.cross(UP)
            side = side.normalized() if side.length > 1e-3 else X
            tint = {"shingle": "#6c5c4c", "slate": "#5a5e66", "boards": "#6c5c4c"}[kind]
            for sy in (-1, 1):
                up = (UP * 0.6 + side * sy * 0.8).normalized()
                beam(m, rng, a + UP * 0.16 + side * sy * 0.1, b + UP * 0.16 + side * sy * 0.1, 0.24, 0.05, up, tint)

    def drop(o, pitch):
        return -o * pitch

    def corner_out(m, rng, kind, s, rise):
        """Two planes falling to -Y and -X from the corner (+s, +s) of a square of half size s: the corner of a hipped roof."""
        o = 0.42
        z = drop(o, rise / (2 * s))
        e = V((-s - o, -s - o, z))
        top = V((s, s, rise))
        plane(m, rng, kind, [e, V((s + 0.04, -s - o, z)), top, top])
        plane(m, rng, kind, [V((-s - o, s + 0.04, z)), e, top, top])
        cap(m, rng, kind, e, top)

    def corner_in(m, rng, kind, s, rise):
        """The valley where two roofs meet in a corner going in: low at (-s, -s), up to the ridges at +s."""
        top = V((s, s, rise))
        low = V((-s - 0.05, -s - 0.05, -0.03))
        plane(m, rng, kind, [low, V((s + 0.04, -s, rise)), top, top])
        plane(m, rng, kind, [V((-s, s + 0.04, rise)), low, top, top])
        beam(m, rng, low + UP * 0.02, top + UP * 0.02, 0.3, 0.03, UP, "#5a4e44")  # the valley's gutter board

    def lean(m, rng, kind, s):
        """A lean roof over the cell's front half: 3 m wide, 1.5 m deep (for a porch, a shed, a lean-to)."""
        o = 0.42
        rise = 2 * s * PITCH
        z = drop(o, PITCH)
        plane(m, rng, kind, [V((-H - 0.04, -s - o, z)), V((H + 0.04, -s - o, z)), V((H + 0.04, s, rise)), V((-H - 0.04, s, rise))])
        if kind not in ("thatch", "turf"):
            for x in (-H + 0.2, 0.0, H - 0.2):
                beam(m, rng, V((x, -s - o, z - 0.08)), V((x, s, rise - 0.08)), 0.1, 0.12, UP, "#6a584a")
        beam(m, rng, V((-H, s + 0.05, rise - 0.12)), V((H, s + 0.05, rise - 0.12)), 0.16, 0.16, -Y, "#6a584a")  # the plate it hangs from

    def ridge_end(m, rng, kind):
        """The end of a ridge roof (whose sides rise RISE over half a cell): the ridge stops at the middle, a third
        plane falls to +X."""
        o = 0.3
        z = -0.4
        top = V((0, 0, RISE))
        a, b = V((H + o, -H - o, z)), V((H + o, H + o, z))
        plane(m, rng, kind, [V((-H - 0.04, -H - o, z)), a, top, V((-H - 0.04, 0, RISE))])
        plane(m, rng, kind, [b, V((-H - 0.04, H + o, z)), V((-H - 0.04, 0, RISE)), top])
        plane(m, rng, kind, [a, b, top, top])
        cap(m, rng, kind, V((-H - 0.05, 0, RISE)), top)
        cap(m, rng, kind, a, top)
        cap(m, rng, kind, b, top)

    def pyramid(m, rng, kind):
        """Four planes to a point over the cell, as steep as a ridge roof: for a tower, a well, a gazebo."""
        o = 0.3
        z = -0.4
        top = V((0, 0, RISE))
        cs = [V((-H - o, -H - o, z)), V((H + o, -H - o, z)), V((H + o, H + o, z)), V((-H - o, H + o, z))]
        for k in range(4):
            plane(m, rng, kind, [cs[k], cs[(k + 1) % 4], top, top])
            cap(m, rng, kind, cs[k], top)
        if kind not in ("thatch", "turf"):
            tube(m, [top + UP * 0.1, top + UP * 0.55], [0.035, 0.02], "metal_rust", sides=6, colfn=lambda f, th, co: C("#3e3430"))
            for k in range(2):
                ang = k * math.pi / 2
                d = V((math.cos(ang), math.sin(ang), 0))
                tube(m, [top + UP * 0.42 - d * 0.18, top + UP * 0.42 + d * 0.18], [0.012, 0.012], "metal_rust", sides=5, colfn=lambda f, th, co: C("#3e3430"))

    def slope(m, rng, kind):
        """The plain lean slope of the first kit, in a new material."""
        lean_full(m, rng, kind)

    def lean_full(m, rng, kind):
        o = 0.42
        z = drop(o, PITCH)
        plane(m, rng, kind, [V((-H - 0.04, -H - o, z)), V((H + 0.04, -H - o, z)), V((H + 0.04, H, RISE)), V((-H - 0.04, H, RISE))])
        if kind not in ("thatch", "turf"):
            for x in (-H + 0.2, 0.0, H - 0.2):
                beam(m, rng, V((x, -H - o, z - 0.08)), V((x, H, RISE - 0.08)), 0.1, 0.12, UP, "#6a584a")

    def ridge(m, rng, kind):
        o = 0.3
        z = -0.4
        for sy in (-1, 1):
            e0, e1 = V((-H - 0.04, sy * (H + o), z)), V((H + 0.04, sy * (H + o), z))
            t0, t1 = V((-H - 0.04, 0, RISE)), V((H + 0.04, 0, RISE))
            plane(m, rng, kind, [e0, e1, t1, t0] if sy < 0 else [e1, e0, t0, t1])
        cap(m, rng, kind, V((-H - 0.05, 0, RISE)), V((H + 0.05, 0, RISE)))

    ROOF_SHAPES = [
        ("corner out", lambda m, r, k: corner_out(m, r, k, H, RISE)),
        ("corner in", lambda m, r, k: corner_in(m, r, k, H, RISE)),
        ("small", lambda m, r, k: lean(m, r, k, H / 2)),
        ("small corner out", lambda m, r, k: corner_out(m, r, k, H / 2, RISE / 2)),
        ("small corner in", lambda m, r, k: corner_in(m, r, k, H / 2, RISE / 2)),
        ("ridge end", ridge_end),
        ("pyramid", pyramid),
    ]

    def gen_roofs(kind, with_basics=False):
        shapes = ([("slope", slope), ("ridge", ridge)] if with_basics else []) + ROOF_SHAPES
        def fn(rng, v):
            m = M()
            shapes[v][1](m, rng, kind)
            return m
        return fn, len(shapes)

    # ============================================================ new wall materials

    def top_of(low):
        return B.LOW_H if low else B.WALL_H

    def holes_of(kind, win=None):
        return {"window": [win or B.WIN], "door": [B.DOOR]}.get(kind, [])

    def split_z(z0, z1, x, holes, pad=0.0):
        """Pieces of a vertical z0..z1 at x left beside holes."""
        cut = [(h[2] - pad, h[3] + pad) for h in holes if h[0] - pad < x < h[1] + pad]
        return spans(z0, z1, cut)

    def core(m, hw, top, holes, half_depth, mat, col):
        """A box filling the wall between its faces, open where the holes are."""
        for x0, x1 in spans(-hw, hw, [(h[0], h[1]) for h in holes]):
            place(m, _bm_box(((x1 - x0) / 2, half_depth, top / 2), 0.0), mat, ((x0 + x1) / 2, 0, top / 2), col=col, uv=1.0)
        for h in holes:
            for z0, z1 in ((0.0, h[2]), (h[3], top)):
                if z1 - z0 > 0.05:
                    place(m, _bm_box(((h[1] - h[0]) / 2, half_depth, (z1 - z0) / 2), 0.0), mat, ((h[0] + h[1]) / 2, 0, (z0 + z1) / 2), col=col, uv=1.0)

    def wall_wattle(m, rng, kind, low=False):
        """Hazel woven between stakes, daubed with clay and straw; the daub fallen off here and there shows the weave.
        A frame of round poles."""
        top = top_of(low)
        hw = B.HALF
        holes = holes_of(kind)
        depth = 0.2
        clay = lambda: weathered(rng, rng.choice(["#b49c7c", "#a8906e", "#bca888"]), 0.15)  # noqa: E731
        # Daub panels round the holes.
        for x0, x1 in spans(-hw + 0.1, hw - 0.1, [(h[0] - 0.06, h[1] + 0.06) for h in holes]):
            z0, z1 = 0.15, top - 0.12
            q = [V((x0, -depth / 2, z0)), V((x1, -depth / 2, z0)), V((x1, -depth / 2, z1)), V((x0, -depth / 2, z1))]
            slab(m, rng, q, depth - 0.04, "plaster", clay(), 1.0, 5, 0.025, up=-Y)
        for h in holes:
            for z0, z1 in ((0.15, h[2] - 0.06), (h[3] + 0.06, top - 0.12)):
                if z1 - z0 > 0.08:
                    q = [V((h[0] - 0.06, -depth / 2, z0)), V((h[1] + 0.06, -depth / 2, z0)), V((h[1] + 0.06, -depth / 2, z1)), V((h[0] - 0.06, -depth / 2, z1))]
                    slab(m, rng, q, depth - 0.04, "plaster", clay(), 1.0, 4, 0.025, up=-Y)
        # Where the daub is gone: the weave in front of it.
        for _ in range(rng.randint(1, 2)):
            cx, cz = rng.uniform(-hw + 0.5, hw - 0.5), rng.uniform(0.4, top - 0.6)
            if any(h[0] - 0.4 < cx < h[1] + 0.4 and h[2] - 0.4 < cz < h[3] + 0.4 for h in holes):
                continue
            w, hh = rng.uniform(0.25, 0.45), rng.uniform(0.2, 0.35)
            for k in range(5):
                z = cz - hh + k * hh / 2.2
                pts = [V((cx - w + i * w / 4, -depth / 2 - 0.035 + math.sin(i * math.pi / 2 + k) * 0.02, z)) for i in range(9)]
                tube(m, pts, [0.018] * len(pts), "bark_dead", sides=5)
            for x in (cx - w * 0.5, cx, cx + w * 0.5):
                tube(m, [V((x, -depth / 2 - 0.03, cz - hh - 0.05)), V((x, -depth / 2 - 0.03, cz + hh * 0.6))], [0.025, 0.022], "bark_dead", sides=5)
        # The frame: corner poles, sill and plate.
        for x in (-hw + 0.07, hw - 0.07):
            log_between(m, rng, (x, 0, 0), (x, 0, top), 0.11, "bark_oak", segs=3, sag=0.01, sides=8)
        log_between(m, rng, (-hw, 0, 0.08), (hw, 0, 0.08), 0.1, "bark_oak", segs=3, sag=0.0, sides=8)
        log_between(m, rng, (-hw - 0.06, 0, top - 0.06), (hw + 0.06, 0, top - 0.06), 0.11, "bark_oak", segs=3, sag=0.0, sides=8)
        for h in holes:
            for x in (h[0] - 0.05, h[1] + 0.05):
                log_between(m, rng, (x, 0, max(0.1, h[2] - 0.08)), (x, 0, h[3] + 0.1), 0.07, "bark_oak", segs=2, sag=0.0, sides=7)
            log_between(m, rng, (h[0] - 0.14, 0, h[3] + 0.06), (h[1] + 0.14, 0, h[3] + 0.06), 0.075, "bark_oak", segs=2, sag=0.0, sides=7)
            if h[2] > 0.1:
                log_between(m, rng, (h[0] - 0.14, 0, h[2] - 0.05), (h[1] + 0.14, 0, h[2] - 0.05), 0.065, "bark_oak", segs=2, sag=0.0, sides=7)
        if kind == "window":
            hang_mat(m, rng, B.WIN, depth)
        if kind == "door":
            S3.stone(m, rng, (0, 0, 0.03), (0.8, depth / 2 + 0.12, 0.045), 0.0, None, 0.3, 0.02, 0.01)

    def hang_mat(m, rng, win, depth):
        """A reed mat rolled up over a window, tied with cord."""
        x0, x1, z0, z1 = win
        log_between(m, rng, (x0 - 0.02, -depth / 2 - 0.08, z1 - 0.02), (x1 + 0.02, -depth / 2 - 0.08, z1 - 0.02), 0.065, "thatch", lambda f, th, co: C("#a89470"), segs=2, sag=0.0, sides=8)
        for x in (x0 + 0.08, x1 - 0.08):
            tube(m, [V((x, -depth / 2 - 0.02, z1 + 0.06)), V((x, -depth / 2 - 0.15, z1 - 0.02)), V((x, -depth / 2 - 0.08, z1 - 0.1))], [0.008] * 3, "bark_dead", sides=4)

    def wall_field(m, rng, kind, low=False):
        """Fieldstone: rounded stones as they came off the fields, laid in lime gone grey, mossy at the foot;
        a timber lintel over a hole."""
        top = top_of(low)
        hw = B.HALF
        holes = holes_of(kind)
        depth = 0.46
        # Lime mortar behind the stones.
        core(m, hw, top, holes, depth / 2 - 0.08, "plaster", weathered(rng, "#8c8678", 0.2))
        z = 0.0
        while z < top - 0.06:
            hh = min(rng.uniform(0.24, 0.42), top - z)
            if top - z - hh < 0.18:
                hh = top - z
            zc = z + hh / 2
            cut = [(h[0] - 0.02, h[1] + 0.02) for h in holes if h[2] - 0.05 < zc < h[3] + 0.2]
            for s0, s1 in spans(-hw, hw, cut):
                x = s0
                while x < s1 - 0.03:
                    w = rng.uniform(0.28, 0.6)
                    e = min(s1, x + w)
                    if s1 - e < 0.2:
                        e = s1
                    hx, hz = (e - x) / 2 - 0.02, hh / 2 - 0.02
                    r = min(hx, hz) * rng.uniform(0.45, 0.6)
                    for face in (-1, 1):
                        place(m, _bm_box((hx, 0.1, hz), r, segs=1, jitter=0.02, rng=rng), "granite",
                              ((x + e) / 2, face * (depth / 2 - 0.1), zc), (rng.uniform(-0.06, 0.06), rng.uniform(-0.06, 0.06), rng.uniform(-0.1, 0.1)),
                              W.rock_colour(rng, 0.5 * (1.0 - min(1.0, zc / 1.4)) + 0.08, tint=rng.choice(["#b4b0a4", "#a8a49c", "#c0b8a8", "#9c9890"])), uv=1.0)
                    x = e
            z += hh
        for h in holes:
            beam(m, rng, (h[0] - 0.3, 0, h[3] + 0.09), (h[1] + 0.3, 0, h[3] + 0.09), 0.18, depth + 0.04, -Y, "#5e4c3e")
            if kind == "window":
                S3.stone(m, rng, (0, -0.06, h[2] - 0.03), ((h[1] - h[0]) / 2 + 0.15, depth / 2 + 0.06, 0.05), 0.0, None, 0.3, 0.02, 0.0)
        if kind == "window":
            B.window_frame(m, rng, depth * 0.5, "#5e4c3e")
        if kind == "door":
            B.door_frame(m, rng, depth, "#5e4c3e")
        B.ivy_at(m, rng, top, 0.6)

    def wall_boards(m, rng, kind, low=False):
        """Boards and battens: wide upright boards on both faces of a frame, narrow battens over their joints,
        tarred dark at the foot."""
        top = top_of(low)
        hw = B.HALF
        holes = holes_of(kind)
        depth = 0.18
        for face in (-1, 1):
            y = face * (depth / 2 - 0.02)
            x = -hw
            while x < hw - 0.02:
                w = rng.uniform(0.24, 0.34)
                e = min(hw, x + w)
                if hw - e < 0.12:
                    e = hw
                xm = (x + e) / 2
                tint = rng.choice(["#a8947c", "#9a8a78", "#b0a08c", "#8e7e6c"])
                for z0, z1 in split_z(0.0, top, xm, holes, 0.02):
                    if z1 - z0 > 0.06:
                        beam(m, rng, (xm, y, z0 + 0.005), (xm, y, z1 - 0.005), e - x - 0.012, 0.035, V((0, face, 0)), tint)
                if x > -hw + 0.01:
                    for z0, z1 in split_z(0.0, top, x, holes, 0.04):
                        if z1 - z0 > 0.06:
                            beam(m, rng, (x, y + face * 0.025, z0 + 0.02), (x, y + face * 0.025, z1 - 0.02), 0.06, 0.03, V((0, face, 0)), "#6c5c4c")
                x = e
            # Tar at the foot, a rail at the top.
            beam(m, rng, (-hw, y + face * 0.02, 0.18), (hw, y + face * 0.02, 0.18), 0.36, 0.012, V((0, face, 0)), "#2e2824", wear=0.3)
            beam(m, rng, (-hw, y + face * 0.04, top - 0.08), (hw, y + face * 0.04, top - 0.08), 0.14, 0.05, V((0, face, 0)), "#5e4c3e")
        core(m, hw, top, holes, depth / 2 - 0.05, "planks", C("#2a241e"))
        if kind == "window":
            B.window_frame(m, rng, depth + 0.02, "#5e4c3e")
        if kind == "door":
            B.door_frame(m, rng, depth + 0.02, "#5e4c3e")

    def wall_dark(m, rng, kind, low=False):
        """Blackstone: big dark blocks of a ruined keep, iron cramps, a plinth and a cornice; a slit for a window,
        a pointed arch over the door."""
        top = top_of(low)
        hw = B.HALF
        slit = (-0.13, 0.13, 0.75, 2.3)
        holes = {"window": [slit], "door": [B.DOOR]}.get(kind, [])
        depth = 0.5
        block_row(m, rng, (-hw, 0, 0), (hw, 0, 0), 0.3, top - 0.16, depth, 0.5, holes=holes, tint="#6c6e76", moss=0.12)
        S3.stone(m, rng, (0, 0, 0.15), (hw, depth / 2 + 0.06, 0.15), 0.0, W.rock_colour(rng, 0.25, tint="#5e6068"), 0.3, 0.03, 0.0)
        if not low:
            S3.stone(m, rng, (0, -0.02, top - 0.08), (hw + 0.02, depth / 2 + 0.07, 0.08), 0.0, W.rock_colour(rng, 0.1, tint="#5e6068"), 0.2, 0.025, 0.0)
        for k in range(2 if not holes else 1):
            x = rng.uniform(-hw + 0.3, hw - 0.3)
            if any(h[0] - 0.3 < x < h[1] + 0.3 for h in holes):
                x = -hw + 0.25
            z = rng.choice([0.8, 1.3, 1.8, 2.3]) if not low else 0.8
            beam(m, rng, (x - 0.14, -depth / 2 - 0.01, z), (x + 0.14, -depth / 2 - 0.01, z), 0.05, 0.02, -Y, "#3a3430", wear=0.3)
            B.nail(m, (x - 0.1, -depth / 2 - 0.02, z), -Y, 0.022)
            B.nail(m, (x + 0.1, -depth / 2 - 0.02, z), -Y, 0.022)
        for x0, x1, z0, z1 in holes:
            for sx in (-1, 1):  # jambs of paler dressed stone
                zz = max(z0, 0.3)
                k = 0
                while zz < z1 - 0.04:
                    hh = min(0.4, z1 - zz)
                    wq = 0.16 if k % 2 else 0.24
                    S3.stone(m, rng, (sx * (x1 + wq / 2 - 0.02), -0.015, zz + hh / 2), (wq / 2, depth / 2 + 0.02, hh / 2 - 0.006), 0.0, W.rock_colour(rng, 0.08, tint="#8a8c92"), 0.1, 0.02, 0.0)
                    zz += hh
                    k += 1
            if kind == "door":  # a pointed arch of voussoirs
                r = x1 - x0 + 0.1
                for sx, cx in ((-1, x1 + 0.05), (1, x0 - 0.05)):
                    for k in range(4):
                        ang = math.radians(8 + k * 15)
                        p = V((cx + sx * r * math.cos(ang), 0, z1 + 0.1 + r * math.sin(ang) * 0.5))
                        S3.stone(m, rng, (p.x, -0.03, p.z), (0.14, depth / 2 + 0.03, 0.11), -sx * ang * 0.5, W.rock_colour(rng, 0.08, tint="#8a8c92"), 0.1, 0.02, 0.0)
                S3.stone(m, rng, (0, -0.03, z1 + 0.1 + r * 0.43), (0.12, depth / 2 + 0.04, 0.16), 0.0, W.rock_colour(rng, 0.08, tint="#9a9ca2"), 0.1, 0.02, 0.0)
            else:
                S3.stone(m, rng, (0, -0.02, z1 + 0.12), (0.3, depth / 2 + 0.03, 0.12), 0.0, W.rock_colour(rng, 0.08, tint="#8a8c92"), 0.1, 0.02, 0.0)
                S3.stone(m, rng, (0, -0.06, z0 - 0.04), (0.28, depth / 2 + 0.06, 0.05), 0.0, W.rock_colour(rng, 0.08, tint="#8a8c92"), 0.1, 0.02, 0.0)
        if kind == "door":
            S3.stone(m, rng, (0, 0, 0.03), (0.8, depth / 2 + 0.12, 0.045), 0.0, None, 0.3, 0.02, 0.01)
        B.ivy_at(m, rng, top, 0.3)

    def wall_willow(m, rng, kind, low=False):
        """Living willow: rooted rods woven in a lattice, grown thick and leafing, a crown of shoots on top;
        two old trunks at the ends. A druid's wall."""
        top = top_of(low)
        hw = B.HALF
        holes = holes_of(kind)
        bark = lambda f, th, co: mulc(C("#6e6a58"), 0.7 + 0.3 * noise.noise(co * 3))  # noqa: E731

        def inside(p, pad=0.05):
            return any(h[0] - pad < p.x < h[1] + pad and h[2] - pad < p.z < h[3] + pad for h in holes)

        def rod(a, b, r, layer):
            n = 10
            pts = [a.lerp(b, i / n) for i in range(n + 1)]
            pts = [p + V((0, layer * 0.04 + math.sin(i * 1.7 + a.x * 3) * 0.015, 0)) for i, p in enumerate(pts)]
            run = []
            for p in pts:
                if -hw - 0.05 <= p.x <= hw + 0.05 and not inside(p):
                    run.append(p)
                else:
                    if len(run) > 1:
                        tube(m, run, [r] * len(run), "bark_birch", sides=5, colfn=bark)
                    run = []
            if len(run) > 1:
                tube(m, run, [r] * len(run), "bark_birch", sides=5, colfn=bark)

        step = 0.32
        x = -hw - top
        while x < hw:
            rod(V((x, 0, 0)), V((x + top, 0, top)), 0.038, -1)
            rod(V((x + top, 0, 0)), V((x, 0, top)), 0.038, 1)
            x += step
        # A woven band low down, rods across.
        for z in (0.12, 0.3):
            rod(V((-hw, 0, z)), V((hw, 0, z)), 0.028, 0)
        for x in (-hw + 0.1, hw - 0.1):
            log_between(m, rng, (x, 0, -0.05), (x + rng.uniform(-0.05, 0.05), 0, top + 0.25), 0.14, "bark_oak", lambda f, th, co: mulc(C("#9a9480"), 0.7 + 0.35 * noise.noise(co * 2)), segs=4, sag=0.04, sides=8)
        for h in holes:  # a woven ring round the hole
            cx, cz = (h[0] + h[1]) / 2, (h[2] + h[3]) / 2
            rx, rz = (h[1] - h[0]) / 2 + 0.05, (h[3] - h[2]) / 2 + 0.05
            pts = [V((cx + rx * math.cos(a), -0.02, cz + rz * math.sin(a))) for a in [i * math.pi * 2 / 16 for i in range(17)]]
            if kind == "door":
                pts = [p for p in pts if p.z > h[2] + 0.02]
            tube(m, pts, [0.05] * len(pts), "bark_birch", sides=6, colfn=bark)
        # Leaves along the rods and a crown of shoots.
        for _ in range(int(hw * 2 * top * 55)):
            p = V((rng.uniform(-hw, hw), rng.choice((-1, 1)) * 0.07, rng.uniform(0.2, top)))
            if inside(p, 0.12):
                continue
            n = V((0, 1 if p.y > 0 else -1, 0))
            d = (V((0, 0, 1)) * 0.4 + n + rand_unit(rng) * 0.6).normalized()
            card(m, p, d, d.cross(n).normalized() if d.cross(n).length > 0.1 else X, rng.uniform(0.28, 0.44), 0.36, "birch",
                 mulc(C(rng.choice(["#94a860", "#86a25a", "#a4b464"])), rng.uniform(0.65, 1.0)), normal=(n + UP * 0.4).normalized(), segs=1, face=facing(n, rng))
        for _ in range(int(hw * 2 * 9)):
            a = V((rng.uniform(-hw, hw), 0, top - 0.05))
            d = (UP + rand_unit(rng) * 0.35).normalized()
            ln = rng.uniform(0.4, 0.8)
            tube(m, [a, a + d * ln * 0.5, a + d * ln + V((0, 0, -0.05))], [0.018, 0.012, 0.005], "bark_birch", sides=4, colfn=bark)
            for k in range(3):
                q = a + d * ln * (0.4 + k * 0.25)
                n = rand_unit(rng)
                n.z = abs(n.z) * 0.3
                n = n.normalized()
                card(m, q, (d + rand_unit(rng) * 0.6).normalized(), X, rng.uniform(0.2, 0.3), 0.3, "birch",
                     mulc(C(rng.choice(["#a4b464", "#94a860"])), rng.uniform(0.7, 1.0)), normal=(n + UP).normalized(), segs=1, face=facing(n, rng))

    NEW_WALLS = {"wattle": wall_wattle, "field": wall_field, "boards": wall_boards, "dark": wall_dark, "willow": wall_willow}

    def gen_wall2(material):
        def fn(rng, v):
            """v0 plain, v1 window, v2 doorway, v3 low, v4 half-width, v5 half-height."""
            m = M()
            wall = NEW_WALLS[material]
            if v == 4:
                with sizes(HALF=H / 2, WIN=HALF_WIN):
                    wall(m, rng, "plain")
            elif v == 5:
                with sizes(LOW_H=1.5):
                    wall(m, rng, "plain", True)
            else:
                wall(m, rng, ["plain", "window", "door", "plain"][v], v == 3)
            return m
        return fn

    # ============================================================ the building materials, as they lie in the backpack

    def gen_block(rng, v):
        """What the Builder's Bench makes and the shapes are built of: v0 wood, v1 stone, v2 timber and plaster,
        v3 thatch, v4 shingles, v5 wattle and daub, v6 fieldstones, v7 boards, v8 blackstone, v9 willow,
        v10 slates, v11 turf. A little pile, about 0.5 m."""
        m = M()
        tie = lambda a, b: tube(m, [V(a), V(b)], [0.012, 0.012], "bark_dead", sides=4, colfn=lambda f, th, co: C("#8a7458"))  # noqa: E731
        if v == 0:
            for k, (y, z) in enumerate([(-0.09, 0.08), (0.09, 0.08), (0.0, 0.23)]):
                log_between(m, rng, (-0.28, y, z), (0.28, y, z), 0.08, "bark_oak", segs=2, sag=0.0, caps=("cut", "cut"), sides=8)
            for x in (-0.15, 0.15):
                tube(m, [V((x, -0.18, 0.02)), V((x, -0.19, 0.2)), V((x, 0.0, 0.33)), V((x, 0.19, 0.2)), V((x, 0.18, 0.02))], [0.012] * 5, "bark_dead", sides=4, colfn=lambda f, th, co: C("#8a7458"))
        elif v in (1, 8):
            tint = "#c4c6c8" if v == 1 else "#6c6e76"
            for k, c in enumerate([(-0.13, 0, 0.1), (0.13, 0, 0.1), (0.0, 0, 0.29)]):
                S3.stone(m, rng, c, (0.12, 0.14, 0.09), rng.uniform(-0.1, 0.1), W.rock_colour(rng, 0.1, tint=tint), 0.15, 0.02, 0.02)
        elif v == 2:
            beam(m, rng, (-0.3, 0, 0.06), (0.3, 0, 0.06), 0.12, 0.12, UP, "#5e4c3e")
            beam(m, rng, (-0.3, 0.14, 0.06), (0.3, 0.14, 0.06), 0.12, 0.12, UP, "#5e4c3e")
            place(m, _bm_box((0.22, 0.16, 0.06), 0.02), "plaster", (0.0, 0.05, 0.18), (0, 0, 0.1), weathered(rng, "#f0ece2", 0.1), uv=1.0)
            place(m, _bm_box((0.16, 0.13, 0.05), 0.02), "plaster", (0.04, 0.03, 0.28), (0, 0, -0.2), weathered(rng, "#e8e0d0", 0.1), uv=1.0)
        elif v == 3:
            for y in (-0.1, 0.1):
                log_between(m, rng, (-0.3, y, 0.11), (0.3, y, 0.11), 0.1, "thatch", lambda f, th, co: mulc(C("#c4b498"), 0.8 + 0.3 * noise.noise(co * 5)), segs=3, sag=0.0, sides=9)
            log_between(m, rng, (-0.28, 0.0, 0.27), (0.28, 0.0, 0.27), 0.095, "thatch", lambda f, th, co: mulc(C("#b8a888"), 0.8 + 0.3 * noise.noise(co * 5)), segs=3, sag=0.0, sides=9)
            for x in (-0.15, 0.15):
                tie((x, -0.22, 0.12), (x, 0.22, 0.12))
        elif v in (4, 10):
            for k in range(6):
                q = [V((-0.2, -0.13, 0)), V((0.2, -0.13, 0)), V((0.2, 0.13, 0)), V((-0.2, 0.13, 0))]
                ang = rng.uniform(-0.25, 0.25)
                from mathutils import Matrix
                rot = Matrix.Rotation(ang, 3, "Z")
                q = [rot @ p + V((rng.uniform(-0.02, 0.02), rng.uniform(-0.02, 0.02), 0.03 + k * 0.045)) for p in q]
                if v == 4:
                    slab(m, rng, q, 0.03, "shingles", weathered(rng, rng.choice(["#b8b0a4", "#c0b4a4"]), 0.2), 0.5, 1, 0.0, up=UP)
                else:
                    slab(m, rng, q, 0.025, "stone_block", W.rock_colour(rng, 0.05, tint=rng.choice(["#7e8692", "#747c88"])), 0.5, 1, 0.0, up=UP)
        elif v == 5:
            for k in range(7):
                y = -0.12 + k * 0.04
                tube(m, [V((-0.3, y, 0.05 + (k % 2) * 0.02)), V((0.3, y + 0.02, 0.06))], [0.018, 0.015], "bark_dead", sides=5)
            tie((-0.12, -0.16, 0.08), (-0.12, 0.16, 0.08))
            place(m, _bm_box((0.12, 0.11, 0.08), 0.06), "plaster", (0.12, 0.02, 0.17), (0.2, 0.1, 0.4), weathered(rng, "#a8906e", 0.1), uv=1.0)
        elif v == 6:
            for k in range(6):
                c = V((rng.uniform(-0.2, 0.2), rng.uniform(-0.15, 0.15), 0.08 + (0.12 if k > 3 else 0.0)))
                place(m, _bm_box((0.1, 0.08, 0.07), 0.05, segs=1, jitter=0.01, rng=rng), "granite", c, (rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(0, 3)),
                      W.rock_colour(rng, 0.3, tint=rng.choice(["#b4b0a4", "#a8a49c"])), uv=1.0)
        elif v == 7:
            for k in range(5):
                y = rng.uniform(-0.02, 0.02)
                beam(m, rng, (-0.32, y, 0.03 + k * 0.05), (0.32, y + rng.uniform(-0.03, 0.03), 0.03 + k * 0.05), 0.2, 0.045, UP, rng.choice(["#a8947c", "#9a8a78", "#b0a08c"]))
        elif v == 9:
            bark = lambda f, th, co: mulc(C("#6e6a58"), 0.7 + 0.3 * noise.noise(co * 3))  # noqa: E731
            for k in range(9):
                y, z = rng.uniform(-0.08, 0.08), rng.uniform(0.04, 0.14)
                tube(m, [V((-0.35, y, z)), V((0.0, y * 0.5, z + 0.02)), V((0.4, y * 1.6, z + 0.06))], [0.016, 0.013, 0.006], "bark_birch", sides=4, colfn=bark)
            for k in range(14):
                p = V((rng.uniform(0.0, 0.4), rng.uniform(-0.12, 0.12), rng.uniform(0.1, 0.2)))
                n = (UP + rand_unit(rng) * 0.5).normalized()
                card(m, p, (X + rand_unit(rng) * 0.5).normalized(), Y, rng.uniform(0.12, 0.18), 0.32, "birch", mulc(C("#94a860"), rng.uniform(0.7, 1.0)), normal=n, segs=1, face=facing(n, rng))
            tie((-0.15, -0.1, 0.09), (-0.15, 0.1, 0.09))
        else:
            for k, (x, z) in enumerate([(-0.13, 0.08), (0.13, 0.08), (0.0, 0.24)]):
                place(m, _bm_box((0.12, 0.17, 0.07), 0.02), "planks", (x, 0, z), (0, 0, rng.uniform(-0.1, 0.1)), C("#4a3a2a"), uv=1.0)
                for i in range(14):
                    p = V((x + rng.uniform(-0.11, 0.11), rng.uniform(-0.15, 0.15), z + 0.07))
                    card(m, p, (UP + rand_unit(rng) * 0.5).normalized(), X, rng.uniform(0.07, 0.12), 0.3, "grass_short", mulc(C("#90a660"), rng.uniform(0.7, 1.0)), normal=UP, segs=1, face=facing(UP, rng))
        return m

    # ============================================================ gables of every wall material, half pieces for the 1.5 m grid

    def clip(m, keep):
        """A copy of m with only what lies where keep(co) >= 0; faces crossing the line are cut along it."""
        out = M()
        lerp = lambda a, b, t: tuple(x + (y - x) * t for x, y in zip(a, b))  # noqa: E731
        for idx, uvs, cols, mat, nrm in m.faces:
            poly = [(m.verts[i], uvs[k], cols[k], None if nrm is None else nrm[k]) for k, i in enumerate(idx)]
            res = []
            for k in range(len(poly)):
                a, b = poly[k], poly[(k + 1) % len(poly)]
                da, db = keep(a[0]), keep(b[0])
                if da >= 0:
                    res.append(a)
                if (da >= 0) != (db >= 0):
                    t = da / (da - db)
                    res.append((a[0].lerp(b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t),
                                None if a[3] is None else a[3].lerp(b[3], t).normalized()))
            if len(res) >= 3:
                out.face([out.v(r[0]) for r in res], [r[1] for r in res], [r[2] for r in res], mat,
                         None if nrm is None else [r[3] for r in res])
        return out

    def move(m, d):
        for k, v in enumerate(m.verts):
            m.verts[k] = v + V(d)
        return m

    def merge(a, b):
        base = len(a.verts)
        a.verts += b.verts
        for idx, uvs, cols, mat, nrm in b.faces:
            a.faces.append((tuple(i + base for i in idx), uvs, cols, mat, nrm))
        return a

    def any_wall(material):
        return NEW_WALLS.get(material) or {"log": B.wall_log, "stone": B.wall_stone, "timber": B.wall_timber}[material]

    def gen_gables(material, which):
        """v: "gable" a slope's end (rises RISE across the 3 m edge), "peak" a ridge's end (RISE in the middle),
        "half" a slope's end on a half edge (1.5 m, rises RISE / 2)."""
        def fn(rng, v):
            kind = which[v]
            w = H / 2 if kind == "half" else H
            src = M()
            with sizes(HALF=w):
                any_wall(material)(src, rng, "plain", False)
            if kind == "peak":
                m = clip(clip(src, lambda co: (H - co.x) * PITCH * 2 - co.z), lambda co: (H + co.x) * PITCH * 2 - co.z)
                for sx in (-1, 1):
                    beam(m, rng, (sx * (H + 0.05), -0.25, -0.05), (0.0, -0.25, RISE + 0.02), 0.2, 0.05, -Y, "#6a584a")
                    beam(m, rng, (sx * (H + 0.05), 0.25, -0.05), (0.0, 0.25, RISE + 0.02), 0.2, 0.05, Y, "#6a584a")
            else:
                m = clip(src, lambda co: (co.x + w) * PITCH - co.z)
                top = 2 * w * PITCH
                for sy in (-1, 1):
                    beam(m, rng, (-w - 0.05, sy * 0.25, -0.05), (w + 0.05, sy * 0.25, top + 0.02), 0.2, 0.05, Y * sy, "#6a584a")
            return m
        return fn, len(which)

    def gen_half_floor(rng, v):
        """A floor half a cell deep (3 x 1.5 m): two 1.5 m squares of the same floor."""
        m = M()
        with sizes(HALF=H / 2, CELL=H):
            for x in (-H / 2, H / 2):
                merge(m, move(B.gen_floor(rng, v), (x, 0, 0)))
        return m

    def narrow_slope(m, rng, kind):
        """A slope 1.5 m along the eave, 3 m up (as steep as a whole one)."""
        o = 0.42
        z = drop(o, PITCH)
        w = H / 2
        plane(m, rng, kind, [V((-w - 0.04, -H - o, z)), V((w + 0.04, -H - o, z)), V((w + 0.04, H, RISE)), V((-w - 0.04, H, RISE))])
        if kind not in ("thatch", "turf"):
            for x in (-w + 0.2, w - 0.2):
                beam(m, rng, V((x, -H - o, z - 0.08)), V((x, H, RISE - 0.08)), 0.1, 0.12, UP, "#6a584a")

    def short_slope(m, rng, kind):
        """A slope over half a cell: 3 m along the eave, 1.5 m up, rising RISE / 2 (on a 4.5 m deep house)."""
        o = 0.42
        z = drop(o, PITCH)
        top = H * PITCH
        plane(m, rng, kind, [V((-H - 0.04, -H / 2 - o, z)), V((H + 0.04, -H / 2 - o, z)), V((H + 0.04, H / 2, top)), V((-H - 0.04, H / 2, top))])
        if kind not in ("thatch", "turf"):
            for x in (-H + 0.2, 0.0, H - 0.2):
                beam(m, rng, V((x, -H / 2 - o, z - 0.08)), V((x, H / 2, top - 0.08)), 0.1, 0.12, UP, "#6a584a")

    def narrow_ridge(m, rng, kind):
        """Both slopes of a ridge, 1.5 m long."""
        o = 0.3
        z = -0.4
        w = H / 2
        for sy in (-1, 1):
            e0, e1 = V((-w - 0.04, sy * (H + o), z)), V((w + 0.04, sy * (H + o), z))
            t0, t1 = V((-w - 0.04, 0, RISE)), V((w + 0.04, 0, RISE))
            plane(m, rng, kind, [e0, e1, t1, t0] if sy < 0 else [e1, e0, t0, t1])
        cap(m, rng, kind, V((-w - 0.05, 0, RISE)), V((w + 0.05, 0, RISE)))

    def gen_half_roofs(kind):
        shapes = [narrow_slope, short_slope, narrow_ridge]
        def fn(rng, v):
            m = M()
            shapes[v](m, rng, kind)
            return m
        return fn, len(shapes)

    out = [("build_block", gen_block, 12, "build_block")]
    for mat in ("log", "stone", "timber"):
        out.append(("build_half_" + mat, gen_half(mat), 3, "build_shapes"))
    for kind in ("thatch", "shingle"):
        fn, n = gen_roofs(kind)
        out.append(("build_roofs_" + kind, fn, n, "build_shapes"))
    for mat in NEW_WALLS:
        out.append(("build_wall_" + mat, gen_wall2(mat), 6, "build_materials"))
    for kind in ("slate", "turf", "boards"):
        fn, n = gen_roofs(kind, True)
        out.append(("build_roof_" + kind, fn, min(n, 8), "build_materials"))
    for mat in NEW_WALLS:
        fn, n = gen_gables(mat, ["gable", "peak", "half"])
        out.append(("build_gable_" + mat, fn, n, "build_materials"))
    for mat in ("log", "stone", "timber"):
        fn, n = gen_gables(mat, ["half"])
        out.append(("build_halfgable_" + mat, fn, n, "build_shapes"))
    out.append(("build_halffloor", gen_half_floor, 3, "build_shapes"))
    for kind in ("thatch", "shingle", "slate", "turf", "boards"):
        fn, n = gen_half_roofs(kind)
        out.append(("build_halfroof_" + kind, fn, n, "build_shapes"))
    return out

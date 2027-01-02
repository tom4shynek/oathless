"""Fields of the Gloamfields: pumpkin rows, barley that never ripens, cabbages and turnips, weeds, wild flowers and mushrooms, bog plants.
  tools/blender/blend.sh tools/blender/gloam_fields.py [textures] [only=pumpkin,barley]      textures = repaint sheaf_stalks
-> assets/source_models/gloam (see gloam.py, docs/gloam/GLOAM_PLAN.md)"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gloam as P  # noqa: E402
from gloam import *  # noqa: E402,F403
from gloam import C, GREEN, I, PUMPKIN, R, W, WIND, _bm_cyl  # noqa: E402,F401
import numpy as np  # noqa: E402

W.LEAF.update({"greenbarley": "#7a9a66", "greenbarley_pale": "#90a886"})  # barley that never ripens
W.MATERIALS["stalks"] = ("sheaf_stalks", False)  # this file's own texture: bound straw, stalks along V, nearly neutral


def paint_stalks(n=512):
    """Straw stalks side by side, tileable; the vertex colour gives the tone."""
    rng = np.random.default_rng(77)
    img = np.full((n, n, 3), 0.2, np.float32)
    yy = np.arange(n)
    for k in range(1500):
        x0, ln, w = rng.uniform(0, n), rng.integers(140, 420), rng.uniform(2.5, 5.0)
        y0, sl, amp, ph = rng.integers(0, n), rng.normal(0, 0.05), rng.uniform(0, 5), rng.uniform(0, 6)
        tone = (0.42 + 0.5 * (k / 1500) ** 1.5) * rng.uniform(0.75, 1.05) * np.array([rng.uniform(0.97, 1.03), 1.0, rng.uniform(0.84, 0.94)], np.float32)
        ys = yy[:ln]
        xs = x0 + sl * ys + amp * np.sin(ys / 70 + ph)
        for o in range(-3, 4):
            px = np.floor(xs).astype(int) + o
            rel = np.abs(px + 0.5 - xs) / (w / 2)
            on = rel < 1
            shade_ = (1 - 0.5 * rel ** 2)[on, None] * (0.86 if o > 0 else 1.0)
            img[(y0 + ys[on]) % n, px[on] % n] = tone * shade_
    return img


# ================================================================ shared parts


def pumpkin(m, rng, at, r, col, squash=0.72, ribs=10, tilt=0.12, carve=None, sides=40, rings=12, stem=True, lit="glow_candle", hole=None, slump=0.0, flesh="#8c8464"):
    """A ribbed pumpkin of radius r standing at `at`. carve = "eyes" / "grin" cuts a dull face into the front (-Y), candle light behind it.
    hole = (angle, t, half width, half height), in radians (t = 0 on top, pi below): broken open there, hollow inside. slump = how far it has sunk in (rot)."""
    at, c = Vector(at), C(col) if isinstance(col, str) else col
    ax = (UP + rand_unit(rng) * tilt).normalized()
    q = UP.rotation_difference(ax)
    ph, grid = rng.uniform(0, 6), []
    if hole:
        ph = 0.0
    sides = max(2, round(sides / ribs)) * ribs  # every rib gets its own ridge and groove
    lump = [rng.uniform(0.92, 1.08) for _ in range(ribs)]
    sd = Vector((rng.uniform(0, 50), rng.uniform(0, 50), 0))

    def hole_at(a, t):  # points near the edge of the hole are pulled onto it: a clean, crooked rim
        if not hole:
            return a, t, 9.0
        da, dt = ((a - hole[0] + math.pi) % math.tau - math.pi) / hole[2], (t - hole[1]) / hole[3]
        k = math.hypot(da, dt) * (1 + 0.14 * math.sin(3 * math.atan2(dt, da) + 1))
        if 0.6 < k < 1.35:
            return a + da * hole[2] * (1 / k - 1), t + dt * hole[3] * (1 / k - 1), 1.0
        return a, t, k
    for i in range(rings + 1):
        row = []
        for j in range(sides):
            a, t, k_ = hole_at(math.tau * j / sides, math.pi * i / rings)
            f = (a % math.tau) / math.tau * ribs
            rib = abs(math.sin(f * math.pi))
            k = (0.86 + 0.14 * rib ** 0.6) * lump[int(f) % ribs]
            s = max(0.0, math.sin(t)) ** 0.85
            dip = 0.2 * math.exp(-((t / 0.45) ** 2)) + 0.12 * math.exp(-(((math.pi - t) / 0.45) ** 2)) * -1
            co = Vector((math.cos(a + ph) * s * k * r, math.sin(a + ph) * s * k * r, (math.cos(t) - dip) * squash * r))
            if slump:
                w = noise.noise(co / r * 1.3 + sd)
                up = max(0.0, co.z / (squash * r) + 0.4)
                co = Vector((co.x * (1 + slump * 0.25 * (1 - up)), co.y * (1 + slump * 0.25 * (1 - up)), co.z - slump * r * squash * up * (0.55 + 0.9 * w)))
            row.append((q @ co, rib, k_))
        grid.append(row)
    lo = min(p.z for row in grid for p, *_ in row)
    base = at - UP * (lo + r * 0.06)
    gone = lambda i, j: hole is not None and all(grid[i + di][(j + dj) % sides][2] <= 1.001 for di in (0, 1) for dj in (0, 1))  # noqa: E731
    inner, fc = 0.86, C(flesh)
    if hole:
        rim_ = [p for row in grid for p, _, k in row if k <= 1.001]
        mouth = sum(rim_, Vector()) / max(1, len(rim_))
    for i in range(rings):
        for j in range(sides):
            idx = [(i, j), (i + 1, j), (i + 1, (j + 1) % sides), (i, (j + 1) % sides)]
            quad = [grid[a][b] for a, b in idx]
            uv = [((j + dj) / sides * 2, (i + di) / rings) for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1))]
            ns = [(Vector((p.x, p.y, p.z / (squash * squash)))).normalized() if p.length > 1e-6 else UP for p, *_ in quad]
            if hole and i > 0:  # the hollow inside
                cc = [mulc(fc, 0.16 + 0.5 * max(0, min(1, 1.6 - k * 0.6))) for *_, k in quad]
                if not gone(i, j):
                    m.face([m.v(base + p * inner) for p, *_ in quad[::-1]], uv[::-1], cc[::-1], "rind", [-n for n in ns[::-1]])
                else:
                    for e, (di, dj) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):  # the thickness of the flesh round the hole
                        if 0 <= i + di < rings and not gone(i + di, (j + dj) % sides):
                            p0, p1 = quad[e][0], quad[(e + 1) % 4][0]
                            n = (mouth - (p0 + p1) / 2).normalized()
                            for o in (1, -1):
                                pts = [base + p0, base + p0 * inner, base + p1 * inner, base + p1][::o]
                                m.face([m.v(p) for p in pts], [(0, 0), (0, 0.1), (0.1, 0.1), (0.1, 0)], [fc] * 4, "rind", [n] * 4)
            if gone(i, j):
                continue
            cc = [mulc(mixc(mulc(c, 0.6), c, rb), 0.62 + 0.42 * max(0, min(1, 0.5 + p.z / (2 * squash * r)))) for p, rb, _ in quad]
            m.face([m.v(base + p) for p, *_ in quad], uv, cc, "rind", ns)
    if stem:
        s0 = base + q @ (UP * r * squash * 0.76)
        d = (ax + flat(rng.uniform(0, 6)) * 0.7).normalized()
        tube(m, [s0 - ax * r * 0.05, s0 + ax * r * 0.14, s0 + ax * r * 0.2 + d * r * 0.2], [r * 0.12, r * 0.07, r * 0.055], "bark_dead", sides=6 if sides > 24 else 4, colfn=plain("#8a8a60"))
    if carve:
        def spot(x, z, w, h, up):  # a triangle on the front
            pts = [(x - w, z - h * up), (x + w, z - h * up), (x, z + h * up)]
            out = []
            for px, pz in pts:
                yy = -math.sqrt(max(0.05, 1 - px * px - pz * pz)) * 0.985
                out.append(base + Vector((px * r, yy * r, pz * r * squash)))
            n = Vector((x, -1, z * 0.6)).normalized()
            m.face([m.v(p) for p in out], [(0, 0), (0.1, 0), (0, 0.1)], [C("#ffd9a0")] * 3, lit, [n] * 3)
        for sx in (-1, 1):
            spot(sx * 0.36, 0.28, 0.15, 0.15, 1 if carve == "grin" else -1)
        if carve == "grin":
            for k in range(6):
                spot(-0.44 + k * 0.176, -0.22 - 0.1 * math.cos((k - 2.5) * 0.55), 0.09, 0.1, 1 if k % 2 else -1)
        else:
            spot(0, -0.22, 0.12, 0.16, 1)
    return base + UP * r * squash


def vine(m, rng, a, b, leaves=4, size=0.42, tone="pumpkinleaf", r=0.012):
    """A creeping stem on the ground with upright leaves like small umbrellas."""
    a, b = Vector(a), Vector(b)
    n = 8
    side = (b - a).cross(UP).normalized() * (b - a).length
    ph = rng.uniform(0, 6)
    pts = [a + (b - a) * i / n + side * (math.sin(ph + i * 0.8) - math.sin(ph)) * 0.09 + UP * (0.03 + 0.025 * math.sin(i * 1.9 + ph)) for i in range(n + 1)]
    tube(m, pts, taper(n + 1, r * 1.2, r * 0.6), "detail", sides=3, colfn=plain("#5c6c44"))
    for k in range(leaves):
        p, d = point_on(pts, (k + rng.uniform(0.2, 0.8)) / leaves)
        leaf(m, rng, p, size * rng.uniform(0.7, 1.15), tone)
    return pts


def leaf(m, rng, p, s, tone="pumpkinleaf", cell="pumpkinleaf", out=None):
    """A leaf on its stalk: it rises and then lies out flat like an umbrella. out = the way it looks (default: any)."""
    o = Vector(out).normalized() if out is not None else flat(rng.uniform(0, math.tau))
    d = (o * rng.uniform(0.35, 0.8) + UP * rng.uniform(0.75, 1.0)).normalized()
    card(m, Vector(p) - UP * 0.02, d, UP.cross(o), s, s, cell, mulc(leafc(tone, rng), rng.uniform(0.75, 1.05)), normal=(UP * 0.9 + o * 0.25), segs=2, sag=o * rng.uniform(0.25, 0.5) - UP * rng.uniform(0.35, 0.6), ao_tip=0.7)


def bl(m, base, d, length, width, cell="broad", col="#6e9254", tip=None, bend=0.6, segs=2, fold=0.25, face=None, light=0.55, mat="foliage_herbs"):
    """A folded leaf that rises along d and bows over. Colours as names of the land's leaves or hex."""
    d = Vector(d).normalized()
    out = Vector((d.x, d.y, 0))
    c = [C(W.LEAF.get(x, x)) if isinstance(x, str) else x for x in (col, tip or col)]
    R.blade(m, base, d, face or (UP - out * 0.4), length, width, cell, c[0], c[1], bend, fold, segs, mat, light)


def shade(rng, col, k=0.12):
    c = C(W.LEAF.get(col, col)) if isinstance(col, str) else col
    return mulc(c, rng.uniform(1 - k, 1 + k))


def stalk(m, rng, base, h, col="#64804e", r=0.008, lean=0.1, sides=3, bow=0.08, segs=3):
    """A thin stem, bent a little by the wind -> (points, direction of its top)."""
    side = Vector((rng.uniform(-bow, bow), rng.uniform(-bow, bow), 0)) + WIND * lean
    p = [Vector(base) + UP * h * t + side * h * t * t for t in [i / segs for i in range(segs + 1)]]
    c = shade(rng, col)
    tube(m, p, taper(segs + 1, r * 1.3, r * 0.75), "detail", sides=sides, colfn=lambda f, th, co: mulc(c, 0.6 + 0.4 * f))
    return p, (p[-1] - p[-2]).normalized()


def tuber(m, at, prof, lo, hi, n=8, axis=UP, mat="detail", bump=0.05):
    """A small body of revolution coloured from its foot to its top."""
    a, b = [C(x) if isinstance(x, str) else x for x in (lo, hi)]
    z0, z1 = min(z for _, z in prof), max(z for _, z in prof)
    ax, at = Vector(axis).normalized(), Vector(at)
    I.lathe(m, at, prof, lambda co, nn: mixc(a, b, smooth01(((co - at).dot(ax) - z0) / (z1 - z0))), mat, n=n, axis=ax, bump=bump, seed=at.x * 3 + at.y)


def ridge(m, rng, h=0.15, w=0.42, length=3.0, nx=12, tint="#d4d4cc", rough=0.075, green=0.4, damage=None):
    """A ridge of earth along X; both ends have the same outline so that pieces join. -> height(x, y)"""
    sd = Vector((rng.uniform(0, 90), rng.uniform(0, 90), 0))
    ny = 6
    wave = lambda x, s: w * (1 + 0.28 * noise.noise(Vector((x * 1.7, s * 9, 5)) + sd) * (1 - abs(2 * x / length) ** 8))  # noqa: E731

    def z(x, y):
        e = 1 - abs(2 * x / length) ** 8
        u = abs(y) / w
        base = h * (0.5 + 0.5 * math.cos(math.pi * min(1, u))) - 0.06 * smooth01((u - 0.75) * 4)
        d = damage(x, y) if damage else 0
        return base + e * (noise.noise(Vector((x * 2.6, y * 4, 0)) + sd) * rough * 1.6 + noise.noise(Vector((x * 7, y * 8, 3)) + sd) * rough - d) * (1 - 0.7 * min(1, u))
    bm = bmesh.new()
    vs = [[bm.verts.new((length * (i / nx - 0.5) + (rng.uniform(-0.05, 0.05) if 0 < i < nx else 0), (2 * j / ny - 1), 0)) for j in range(ny + 1)] for i in range(nx + 1)]
    for row in vs:
        for q in row:
            u = q.co.y
            q.co.y = u * w
            q.co.z = z(q.co.x, q.co.y)
            q.co.y = u * wave(q.co.x, 1 if u > 0 else -1)
    for a, b in zip(vs, vs[1:]):
        for j in range(ny):
            bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
    bm.normal_update()
    base, moss = C(tint), GREEN("#6c8454", 1.5)

    def col(co, n):
        c = mulc(base, 0.55 + 0.38 * smooth01((co.z + 0.03) / max(0.05, h)))
        return mixc(c, moss, green * smooth01(noise.noise(co * 2.2 + sd) * 2.2 + 0.2) * (1 - abs(2 * co.x / length) ** 8))
    m.add_bm(bm, "soil", box_uv(1.5), col)
    bm.free()
    return z


def spots(rng, n, jitter=0.12, length=3.0):
    """n places along a row that joins the next one evenly."""
    return [length * ((k + 0.5) / n - 0.5) + rng.uniform(-jitter, jitter) for k in range(n)]


def weeds(m, rng, n, spread, h=(0.25, 0.45)):
    for _ in range(n):
        tuft(m, rng, (rng.uniform(-spread[0], spread[0]), rng.uniform(-spread[1], spread[1]), 0), rng.uniform(*h), 1, spread=0.03)


# ================================================================ pumpkins

def gen_pumpkin(rng, v):
    """One great pumpkin among its leaves, dusky green, slate, bone; every fifth a dull orange."""
    m = M()
    r = [0.34, 0.46, 0.28, 0.6, 0.4, 0.5, 0.36, 0.75][v % 8]
    pumpkin(m, rng, (0, 0, 0), r, PUMPKIN[[0, 2, 4, 1, 3, 0, 2, 1][v % 8]], squash=[0.7, 0.92, 0.66, 0.62, 0.8, 0.95, 0.6, 0.78][v % 8], ribs=8 + v % 5, sides=36, rings=10)
    a0 = rng.uniform(0, 6)
    for k in range(5 + v % 3):  # leaves close round the fruit, some leaning on it
        a = a0 + k * 2.4
        leaf(m, rng, flat(a) * r * rng.uniform(0.85, 1.05), rng.uniform(0.36, 0.5) + r * 0.25, out=flat(a + rng.uniform(-0.6, 0.6)))
    for k in range(2):
        a = a0 + k * 2.6 + rng.uniform(-0.3, 0.3)
        vine(m, rng, flat(a) * r * 0.6, flat(a + 0.5) * (r + rng.uniform(0.4, 0.75)), 3, 0.42)
    return m


def gen_pumpkinrow(rng, v):
    """Three metres of a pumpkin field: vines, a closed roof of leaves, fruits of different size among them."""
    m = M()
    for k, x in enumerate(spots(rng, 4)):
        s = 1 if k % 2 else -1
        vine(m, rng, (x - 0.3, -0.1 * s, 0.02), (x + 0.45, s * rng.uniform(0.35, 0.6), 0), 4, 0.48)
    count = [3, 2, 4, 1][v % 4]
    for k in range(count):
        x = 3.0 * ((k + 0.5) / count - 0.5) + rng.uniform(-0.2, 0.2)
        y, r = rng.uniform(-0.3, 0.3), rng.uniform(0.17, 0.36)
        pumpkin(m, rng, (x, y, 0), r, PUMPKIN[(k + v) % (5 if k == 1 and v == 2 else 4)], squash=rng.uniform(0.6, 0.9), ribs=9, sides=18, rings=7)
        for j in range(3):
            o = flat(j * 2.1 + k)
            leaf(m, rng, Vector((x, y, 0)) + o * r, 0.42, out=o)
    for x in spots(rng, 10):
        leaf(m, rng, (x, rng.uniform(-0.4, 0.4), 0), rng.uniform(0.42, 0.56))
    return m


def gen_giantpumpkin(rng, v):
    """The pride of a farm that nobody came to weigh: man-high. 1 whole and upright, 2 flat and propped up with boards, 3 broken open and hollow."""
    m = M()
    r = [0.98, 1.3, 1.12][v % 3]
    if v == 0:
        pumpkin(m, rng, (0, 0, 0), r, PUMPKIN[0], squash=0.92, ribs=13, tilt=0.1, sides=52, rings=14)
    elif v == 1:
        top = pumpkin(m, rng, (0, 0, 0), r, PUMPKIN[2], squash=0.66, ribs=15, tilt=0.16, sides=60, rings=12)
        for k, a in enumerate((-2.2, -1.2, 0.1)):  # props against rolling
            o = flat(a)
            log_between(m, rng, o * r * 1.42 - UP * 0.1, o * r * 0.93 + UP * top.z * rng.uniform(0.55, 0.7), 0.05, col=plain_log("#b4aa9c"), segs=2, sides=5)
            log_between(m, rng, o * r * 1.44 - UP * 0.2, o * r * 1.46 + UP * 0.28, 0.035, col=plain_log("#a89e90"), segs=1, sides=5)
    else:
        pumpkin(m, rng, (0, 0, 0), r, PUMPKIN[1], squash=0.88, ribs=12, tilt=0.05, sides=48, rings=12, hole=(-math.pi / 2 + 0.25, 1.72, 0.5, 0.62), slump=0.1)
        for k in range(4):  # the piece that fell out, seeds
            ball(m, (rng.uniform(-0.3, 0.6), -r * rng.uniform(1.0, 1.35), 0.02), 0.035, C("#b8b498"), squash=0.4, sub=0)
        bl(m, (0.35, -r * 1.12, 0.1), (0.7, -0.6, -0.05), 0.55, 0.42, "heart", "#5e6c50", "#6d7f58", 0.3, mat="foliage_herbs")
    a0 = rng.uniform(0, 6)
    for k in range(11):
        a = a0 + k * 2.4
        if v == 2 and abs((a + math.pi / 2 - 0.25 + math.pi) % math.tau - math.pi) < 0.7:
            continue
        leaf(m, rng, flat(a) * r * rng.uniform(0.8, 1.0), rng.uniform(0.65, 0.95), out=flat(a + rng.uniform(-0.5, 0.5)))
    for k in range(3):
        a = a0 + 0.7 + k * 2.1
        vine(m, rng, flat(a) * r * 0.7, flat(a + 0.4) * (r + rng.uniform(0.7, 1.2)), 4, 0.55, r=0.028)
    return m


def plain_log(col):
    c = C(col)
    return lambda f, th, co: mulc(c, 0.75 + 0.25 * f)


def gen_pumpkinvine(rng, v):
    """Vines without a fruit worth having: 1 a star of runners, 2 a long runner over the path, 3 climbing a stake."""
    m = M()

    def bloom(p):  # a pale trumpet
        tuber(m, p, [(0.012, 0), (0.03, 0.05), (0.075, 0.11)], "#7c8c5c", "#c8c8a4", n=6)
    if v == 0:
        for k in range(5):
            a = k * math.tau / 5 + rng.uniform(-0.3, 0.3)
            pts = vine(m, rng, flat(a) * 0.05, flat(a) * rng.uniform(0.8, 1.2), 4, 0.46)
            if k < 2:
                bloom(pts[5])
        pumpkin(m, rng, (0.25, -0.3, 0), 0.09, PUMPKIN[0], ribs=7, sides=14, rings=5)
    elif v == 1:
        for k in range(3):
            y = (k - 1) * 0.16
            vine(m, rng, (-1.5 + k * 0.3, y, 0), (0.7 + k * 0.4, -y * 2 + rng.uniform(-0.3, 0.3), 0), 7, 0.44)
        bloom(Vector((0.4, 0.1, 0.03)))
        pumpkin(m, rng, (1.1, 0.1, 0), 0.11, PUMPKIN[1], ribs=7, sides=14, rings=5)
    else:
        for k in range(3):
            a = k * 2.1
            log_between(m, rng, flat(a) * 0.42 - UP * 0.15, flat(a + 3.3) * 0.1 + UP * 1.45, 0.022, col=plain_log("#b0a698"), segs=2, sides=4)
            pts = [flat(a + t * 7) * (0.42 * (1 - t) + 0.07) + UP * 1.4 * t for t in [i / 8 for i in range(9)]]
            tube(m, pts, [0.012] * 9, "detail", sides=3, colfn=plain("#5c6c44"))
            for j in range(6):
                p, _ = point_on(pts, 0.05 + j * 0.17)
                leaf(m, rng, p, rng.uniform(0.34, 0.46), out=flat(math.atan2(p.y, p.x) + rng.uniform(-0.5, 0.5)))
        bloom(Vector((0.2, -0.2, 0.75)))
        pumpkin(m, rng, (0.32, -0.36, 0), 0.13, PUMPKIN[2], ribs=8, sides=16, rings=5)
    return m


def gen_pumpkinrot(rng, v):
    """Fallen in on themselves: grey, hollow, sprouting."""
    m = M()
    if v == 0:
        r = 0.42
        pumpkin(m, rng, (0, 0, 0), r, "#6c6c58", squash=0.66, ribs=10, tilt=0.1, sides=30, rings=10, hole=(-1.2, 0.75, 0.75, 0.5), slump=0.45, stem=False, flesh="#6e6650")
        for k in range(5):
            a = -2.4 + k * 0.42
            ink(m, rng, flat(a) * r * rng.uniform(1.05, 1.3), rng.uniform(0.1, 0.17), 0.035)
    else:
        r = 0.5
        pumpkin(m, rng, (0, 0, 0), r, "#7c8074", squash=0.62, ribs=11, tilt=0.2, sides=33, rings=9, slump=0.85, flesh="#6e6650")
        pumpkin(m, rng, (0.62, -0.34, 0), 0.24, "#5e6248", squash=0.66, ribs=8, sides=24, rings=9, hole=(-1.4, 1.1, 0.8, 0.5), slump=0.3, stem=False, flesh="#6e6650")
        for k in range(4):  # its own seeds have come up
            p = Vector((0.55 + rng.uniform(-0.1, 0.1), -0.75 + rng.uniform(-0.15, 0.15), 0))
            pp, d = stalk(m, rng, p, rng.uniform(0.08, 0.16), r=0.005, segs=2)
            for s in (-1, 1):
                bl(m, pp[-1], flat(k + 1.57 * s) + UP * 0.5, 0.08, 0.06, "broad", "#74985a", segs=1)
    for k in range(4):
        a = 2.2 + k * 1.1
        leaf(m, rng, flat(a) * r, 0.36, "dead_dark" if k % 2 else "gloom", out=flat(a))
    weeds(m, rng, 3, (0.5, 0.5))
    return m


def ink(m, rng, b, h, r):
    """An ink cap: a tall pale bell whose rim melts to black."""
    b = Vector(b)
    o = flat(rng.uniform(0, 6)) * h * 0.12
    tube(m, [b - UP * 0.03, b + UP * h * 0.9 + o], [r * 0.3, r * 0.22], "detail", sides=5, colfn=grade("#5c5a50", "#8c8a7e"))
    tuber(m, b + UP * h * 0.45 + o * 0.7, [(r * 0.8, h * 0.1), (r * 1.08, 0), (r, h * 0.16), (r * 0.82, h * 0.42), (r * 0.4, h * 0.6), (0, h * 0.64)], "#121014", "#847f74", n=8, axis=UP + o * 1.5, bump=0.08)


# ================================================================ grain, cabbages, roots

def gen_barley(rng, v):
    """A square metre and a half of barley, green for ever; v 3-5 beaten down or thin."""
    m = M()
    tone = ["greenbarley", "greenbarley_pale", "greenbarley"][v % 3]
    n, lean, h = [(26, 0.1, 1.15), (24, 0.18, 1.25), (20, 0.3, 1.0), (15, 0.9, 0.95), (12, 0.2, 1.1), (18, 0.5, 1.05)][v % 6]
    for k in range(n):
        p = Vector((rng.uniform(-0.75, 0.75), rng.uniform(-0.75, 0.75), 0))
        tuft(m, rng, p, h * rng.uniform(0.85, 1.1), 1, "barley", tone, 1.0, lean, 0.03)
    for k in range(7):
        tuft(m, rng, (rng.uniform(-0.75, 0.75), rng.uniform(-0.75, 0.75), 0), 0.5, 1)
    return m


def wrap(m, c, r, az, half, t0, t1, col, dark, rows=3, cell="broad"):
    """A leaf lying close on a head: a patch of a ball (radius r, middle c) from its foot (t0, radians from the top) over the crown (t1)."""
    u0, v0, u1, v1 = R.cell_uv(cell)
    grid = []
    for i in range(rows + 1):
        f = i / rows
        t = t0 + (t1 - t0) * f
        row = []
        for j in range(3):
            o = flat(az + (j - 1) * half * (1.0 if t > 0.5 else 1.6)) * math.sin(t) + UP * math.cos(t)
            row.append((m.v(c + o * r * (1.06 if j == 1 else 1.0)), (u0 + (u1 - u0) * (0.18 + 0.32 * j), v0 + (v1 - v0) * (0.05 + 0.8 * f)), mixc(dark, col, smooth01(f * 1.2)), (o + UP * 0.3).normalized()))
        grid.append(row)
    for a, b in zip(grid, grid[1:]):
        for j in (0, 1):
            q = (a[j], a[j + 1], b[j + 1], b[j])
            m.face(*[[x[k] for x in q] for k in (0, 1, 2)], "foliage_herbs", [x[3] for x in q])


def cabbage(m, rng, at, r, col="cabbage", leaves=7, heart=True, open_=0.0, eaten=0.0):
    """A cabbage of radius r (with its outer leaves about 2 r)."""
    at = Vector(at)
    lo = shade(rng, col)
    lo = mulc(mixc(lo, C("#6c8478"), 0.45), 0.82)
    pale = mixc(lo, C("#98a890"), 0.4)
    a0 = rng.uniform(0, 6)
    if heart:
        c = at + UP * r * 0.72
        tuber(m, at + UP * r * 0.1, [(r * 0.7, 0), (r * 0.94, r * 0.6), (r * 0.62, r * 1.3), (0, r * 1.52)], mulc(lo, 0.12), mulc(lo, 0.3), n=6, bump=0.0)
        for k in range(4):
            wrap(m, c, r * (0.97 + 0.03 * k), a0 + k * 2.2, 0.85, 2.0, -0.35 + 0.1 * k, mulc(pale, rng.uniform(0.85, 1.1)), mulc(lo, 0.5))
    for k in range(leaves):
        o = flat(a0 + k * 2.4 + rng.uniform(-0.15, 0.15))
        if rng.random() < eaten:  # only the ribs are left
            bl(m, at + o * r * 0.4, o + UP * 0.6, r * 1.5, r * 0.3, "strap", "#8c9c80", bend=0.8)
            continue
        ln = r * rng.uniform(1.45, 1.8)
        tone = mulc(lo, rng.uniform(0.72, 1.02))
        bl(m, at + o * r * 0.35 + UP * r * 0.02, o + UP * (rng.uniform(0.55, 0.95) + open_), ln, ln * 1.12, "broad", mulc(tone, 0.8), tone, 0.95, 2, 0.3)


def gen_cabbagerow(rng, v):
    """1 full, 2 blue, 3 eaten full of holes, 4 bolted: they shot up and flowered instead of closing."""
    m = M()
    z = ridge(m, rng, 0.13, 0.4, nx=10)
    col = ["cabbage", "cabbage_blue", "cabbage", "sage"][v % 4]
    for k, x in enumerate(spots(rng, 5, 0.05)):
        y = rng.uniform(-0.04, 0.04)
        at = Vector((x, y, z(x, y) - 0.02))
        if v == 2 and k == 3:
            cabbage(m, rng, at, 0.13, "dead", 3, False)
        elif v == 3 and k % 2 == 0:
            cabbage(m, rng, at, 0.15, col, 6, False)
            p, d = stalk(m, rng, at, rng.uniform(0.6, 0.85), "#84987c", 0.016, 0.12, 4)
            for j in range(4):
                q, _ = point_on(p, 0.4 + 0.18 * j)
                o = flat(j * 2.4)
                bl(m, q, o + UP * 0.7, 0.17, 0.09, "heart", col, bend=0.7, segs=1)
            for j in range(5):
                q = p[-1] + flat(j * 1.26) * 0.06 + UP * rng.uniform(-0.08, 0.05)
                bl(m, p[-1] - UP * 0.1, q - p[-1] + UP * 0.12, 0.17, 0.07, "lance", "#a4ac88", "#c4c8a8", 0.2, 1)
        else:
            cabbage(m, rng, at, rng.uniform(0.15, 0.2) * (0.8 if v == 2 else 1), col, 7, eaten=0.45 if v == 2 else 0)
    weeds(m, rng, 4 if v < 2 else 7, (1.4, 0.35), (0.2, 0.35))
    return m


def gen_cabbagehead(rng, v):
    """One cabbage to look at: 1 huge, 2 a blue one, burst open, 3 rotten at the foot, snails at work."""
    m = M()
    r = [0.32, 0.25, 0.22][v % 3]
    cabbage(m, rng, (0, 0, 0), r, ["cabbage", "cabbage_blue", "sage"][v % 3], [10, 9, 8][v % 3], open_=[0, 0.1, -0.35][v % 3], eaten=[0, 0, 0.3][v % 3])
    if v == 1:
        for k in range(4):
            o = flat(k * 1.57 + 0.4)
            bl(m, o * r * 0.2 + UP * r * 1.2, o * 0.6 + UP, r * 0.8, r * 0.7, "heart", "#7c9488", "#98a890", 0.9)
    if v == 2:
        for k in range(3):
            p = [Vector((0.02, -r * 0.9, r * 0.95)), Vector((0.3, -0.24, 0.03)), Vector((-0.2, -0.12, r * 1.2))][k]
            tuber(m, p, [(0.02, -0.006), (0.028, 0.012), (0.016, 0.03), (0, 0.036)], "#5c5248", "#948874", n=6, axis=UP + flat(k) * 0.5)
    weeds(m, rng, 3, (0.3, 0.3), (0.2, 0.3))
    return m


def rosette(m, rng, at, n, length, width, cell, col, tip, rise=(0.8, 1.4), bend=0.8, segs=2, stem=None):
    a0 = rng.uniform(0, 6)
    for k in range(n):
        o = flat(a0 + k * 2.4 + rng.uniform(-0.2, 0.2))
        ln = length * rng.uniform(0.75, 1.12)
        d = (o + UP * rng.uniform(*rise)).normalized()
        b = Vector(at)
        if stem:
            tube(m, [b, b + d * ln * 0.45], [0.009, 0.006], "detail", sides=3, colfn=plain(stem))
            b = b + d * ln * 0.4
        bl(m, b, d, ln * (0.7 if stem else 1), width * rng.uniform(0.85, 1.1), cell, shade(rng, col), shade(rng, tip), bend, segs)


def turnip(m, rng, at, r, axis=UP, leaves=6):
    at, axis = Vector(at), Vector(axis).normalized()
    tuber(m, at, [(0.004, -r * 1.9), (r * 0.25, -r * 1.05), (r * 0.9, -r * 0.45), (r, 0.05 * r), (r * 0.72, r * 0.55), (0, r * 0.7)], "#8c8878", "#4c3c48", n=8, axis=axis)
    q = UP.rotation_difference(axis)
    for k in range(leaves):
        d = q @ (flat(k * 2.4) + UP * rng.uniform(0.5, 1.7))
        bl(m, at + axis * r * 0.55, d, r * rng.uniform(3.4, 4.6), r * 1.9, "jagged", "#3c5c40", "#5c7c54", 0.9, 2)


def gen_turniprow(rng, v):
    """1 thick green tops with the pale shoulders showing, 2 some pulled and left lying, 3 run to leaf, poor and thin."""
    m = M()
    z = ridge(m, rng, 0.14, 0.4, nx=10)
    for k, x in enumerate(spots(rng, 6, 0.05)):
        y = rng.uniform(-0.05, 0.05)
        at = Vector((x, y, z(x, y)))
        if v == 1 and k in (1, 4):
            o = Vector((0.3, -0.9 if k == 1 else 0.8, 0.15)).normalized()
            turnip(m, rng, at - o * 0.16 + UP * 0.05, 0.085, o, 5)
            continue
        r = rng.uniform(0.07, 0.1) * (0.8 if v == 2 else 1.1)
        turnip(m, rng, at + UP * r * 0.1, r, UP + rand_unit(rng) * 0.15, [9, 8, 5][v % 3])
    weeds(m, rng, [3, 4, 8][v % 3], (1.4, 0.35), (0.2, 0.4))
    return m


def gen_beetrow(rng, v):
    """Dark leaves on dull red stalks."""
    m = M()
    z = ridge(m, rng, 0.14, 0.4, nx=10)
    for k, x in enumerate(spots(rng, 6, 0.06)):
        if v == 1 and k == 2:  # dug out: a hole and one small beet beside it
            tuber(m, (x, -0.2, 0.09), [(0.004, -0.11), (0.03, -0.06), (0.05, 0), (0.035, 0.04), (0, 0.05)], "#382026", "#50303a", n=7, axis=(0.8, 0.4, 0.3))
            continue
        y = rng.uniform(-0.05, 0.05)
        at = Vector((x, y, z(x, y)))
        r = rng.uniform(0.05, 0.07)
        tuber(m, at, [(r, -r * 0.4), (r * 0.8, r * 0.4), (0, r * 0.75)], "#382026", "#4c2a30", n=7)
        for j in range(8 + v):
            o = flat(j * 2.4 + k)
            d = (o * rng.uniform(0.5, 0.9) + UP).normalized()
            ln = rng.uniform(0.3, 0.42)
            tube(m, [at + UP * r * 0.4, at + UP * r * 0.4 + d * ln * 0.5], [0.009, 0.006], "detail", sides=3, colfn=plain("#58303a"))
            bl(m, at + UP * r * 0.4 + d * ln * 0.42, d, ln * 0.8, 0.19, "broad", "#3c5440", "#54705a", 1.0, 2)
    weeds(m, rng, 4, (1.4, 0.35), (0.2, 0.35))
    return m


# ================================================================ tall crops

def climber(m, rng, pts, n, size, cell="heart", col="#587c48", tip="#80a064", r=0.008, pods=0, t0=0.05, dense=True):
    """A bine wound along points, leaves to all sides, pods hanging."""
    tube(m, pts, [r] * len(pts), "detail", sides=3, colfn=plain("#5c6c44"))
    for k in range(4 if dense else 0):  # a soft body of small leaves behind the big ones
        p, d = point_on(pts, 0.04 + 0.23 * k)
        d = (pts[-1] - pts[0]).normalized()
        card(m, p, d, rand_unit(rng), 0.56, 0.42, "hop", mulc(shade(rng, col), 1.05), normal=UP * 0.7 + flat(k * 2.4) * 0.5, segs=1)
    for k in range(n):
        p, _ = point_on(pts, min(0.99, t0 + (1 - t0) * (k + rng.random()) / n))
        o = flat(k * 2.4 + rng.uniform(-0.3, 0.3))
        s = rng.uniform(*size)
        bl(m, p, o + UP * rng.uniform(0.0, 0.5), s, s * 0.85, cell, shade(rng, col), shade(rng, tip), 0.9, 1, light=0.6)
    for k in range(pods):
        p, _ = point_on(pts, rng.uniform(0.35, 0.9))
        o = flat(rng.uniform(0, 6))
        bl(m, p + o * 0.04, o * 0.15 - UP, rng.uniform(0.14, 0.22), 0.045, "strap", "#7c9468", "#94a880", 0.2, 1, face=o)


def wind_up(rng, a, b, r=0.05, turns=2.5, n=8):
    a, b = Vector(a), Vector(b)
    ph = rng.uniform(0, 6)
    return [a.lerp(b, i / n) + flat(ph + math.tau * turns * i / n) * r for i in range(n + 1)]


def gen_beanpoles(rng, v):
    """1 a double row of crossed poles with a ridge pole (3 m), 2 a wigwam of five, 3 the same row, half fallen."""
    m = M()
    pole = lambda a, b, r=0.022: log_between(m, rng, a, b, r, col=plain_log("#b0a698"), segs=2, sides=4)  # noqa: E731
    if v == 1:
        top = Vector((0.03, 0, 1.95))
        for k in range(5):
            o = flat(k * math.tau / 5 + 0.3)
            foot = o * 0.62
            pole(foot - UP * 0.15, top + (top - foot).normalized() * 0.32 + flat(k * 1.3) * 0.05)
            climber(m, rng, wind_up(rng, foot, top, 0.045), 14, (0.17, 0.27), pods=3)
        tube(m, [top + flat(a) * 0.075 + UP * (0.02 * math.sin(a)) for a in [i * math.tau / 8 for i in range(9)]], [0.018] * 9, "bark_dead", sides=4, colfn=plain("#a89a80"))
    else:
        lean = 0.0 if v == 0 else 0.55
        for k, x in enumerate(spots(rng, 5, 0.03)):
            f = lean * (k / 4)
            for s in (-1, 1):
                foot = Vector((x, s * 0.38, 0))
                top = Vector((x + rng.uniform(-0.04, 0.04) + f * 0.6, -s * 0.06 + f * 1.1, 1.85 - f * 1.3))
                if v == 2 and k == 3 and s > 0:
                    pole(foot + Vector((0.2, 0.3, 0.03)), foot + Vector((-1.1, 0.75, 0.05)))
                    continue
                pole(foot - UP * 0.15, top + (top - foot) * 0.09)
                climber(m, rng, wind_up(rng, foot, top, 0.04, 2.2, 7), 10 if v == 0 else rng.randint(4, 10), (0.17, 0.27), pods=2)
        pole((-1.5, 0, 1.8), (1.5, 0, 1.78)) if v == 0 else pole((-1.5, 0, 1.8), (1.35, 1.05, 1.1))
    weeds(m, rng, 6, (1.3 if v != 1 else 0.6, 0.5), (0.25, 0.45))
    return m


def bine(m, rng, a, b, width=0.6, n=None, tone="hop", bare=0.0):
    """A hop bine along a string: crossed leaf cards and a stem."""
    a, b = Vector(a), Vector(b)
    ln = (b - a).length
    d = (b - a) / ln
    n = n or max(1, round(ln / 1.1))
    s0 = d.orthogonal().normalized()
    tube(m, wind_up(rng, a, b, 0.02, 3, 5), [0.012] * 6, "detail", sides=3, colfn=plain("#5c6c44"))
    for k in range(n):
        if rng.random() < bare:
            continue
        p, s = a + d * ln * k / n, ln / n * 1.12
        ang = rng.uniform(0, 3.14)
        w = width * rng.uniform(0.8, 1.15) * (0.75 + 0.45 * k / n)
        for j in range(2):
            side = Matrix.Rotation(ang + j * 1.57, 3, d) @ s0
            card(m, p, d, side, s, w * s / 1.1, "hop", mulc(leafc(tone, rng), rng.uniform(0.8, 1.05)), normal=(UP * 0.7 + side.cross(d) * 0.5), segs=1, ao_tip=0.9)


def gen_hopyard(rng, v):
    """1 three metres of a hop garden: tall poles, a wire, strings with bines; 2 the old way, a bine on each of four poles; 3 a pole has broken and the whole curtain came down."""
    m = M()
    log = lambda a, b, r: log_between(m, rng, a, b, r, col=plain_log("#a89e90"), segs=3, sides=6)  # noqa: E731
    if v == 0:
        H = 4.2
        log((0, 0, -0.4), (0.06, 0.02, H + 0.25), 0.075)
        log((0.02, -0.75, H - 0.02), (0.05, 0.75, H + 0.03), 0.045)
        for s in (-1, 1):
            log((0.03, s * 0.55, H - 0.02), (0.03, 0, H - 0.55), 0.03)
            rope(m, (-1.5, s * 0.68, H + 0.02), (0.03, s * 0.68, H + 0.02), 0.012, 0.05)
            rope(m, (0.03, s * 0.68, H + 0.02), (1.5, s * 0.68, H + 0.02), 0.012, 0.05)
            for x in (-1.1, -0.4, 0.45, 1.1):
                bine(m, rng, (x * 0.85, s * 0.3, 0), (x, s * 0.68, H - 0.02), 0.62, 4)
                for j in range(2):  # it reaches the wire and hangs over
                    o = Vector((rng.uniform(-0.3, 0.3), s * 0.3, 0))
                    curtain(m, rng, (x, s * 0.66, H + 0.12), o, rng.uniform(0.8, 1.3), "hop", mulc(leafc("hop", rng), 0.95), 0.6)
    elif v == 1:
        for k in range(4):
            o = flat(k * 1.57 + 0.5) * rng.uniform(0.6, 0.85)
            top = o * 1.05 + WIND * 0.15 + UP * rng.uniform(3.0, 3.9)
            log(o - UP * 0.3, top, 0.045)
            bine(m, rng, o, top, 0.7, 3)
            for j in range(4):
                a = flat(j * 1.57 + k)
                curtain(m, rng, top - UP * rng.uniform(-0.05, 0.2), a, rng.uniform(0.7, 1.1), "hop", mulc(leafc("hop", rng), 0.95), 0.6)
    else:
        log((-1.2, 0, -0.4), (-1.2, 0.05, 1.3), 0.08)
        log((-1.05, 0.05, 1.32), (2.3, -0.5, 0.12), 0.075)
        for k in range(4):
            x = -0.7 + k * 0.85
            z = 1.2 - 0.33 * (k + 0.35)
            for s in (-1, 1):
                bine(m, rng, (x + rng.uniform(-0.2, 0.2), s * rng.uniform(0.6, 1.1) - 0.15, 0.06), (x, -0.13 * k, max(0.25, z) + 0.08), 0.8, 1, "hop" if k % 3 else "sage")
        for k in range(9):
            a = Vector((rng.uniform(-0.9, 1.4), rng.uniform(-1.0, 0.7), 0.05 + 0.03 * k))
            bine(m, rng, a, a + Vector((rng.uniform(0.6, 1.1), rng.uniform(-0.4, 0.4), 0.05)), 0.7, 1, bare=0.0)
        rope(m, (-1.2, 0.05, 1.28), (0.2, 0.7, 0.02), 0.01, 0.12)
    weeds(m, rng, 7, (1.3, 0.7), (0.3, 0.55))
    return m


def maize(m, rng, at, h, leaves=9, ear=1, lean=0.05, tone=("#4e7444", "#84a468"), segs=2, broken=None, tassel="#a4a484"):
    """Green maize: arching strap leaves, an ear in its husk, a pale tassel. broken = height (0..1) where it is snapped."""
    p, d = stalk(m, rng, at, h * (broken or 1), tone[0], 0.017, lean, 4, 0.05, 2)
    if broken:
        o = flat(rng.uniform(0, 6))
        e = p[-1] + o * h * (1 - broken) * 0.5 - UP * h * (1 - broken) * 0.6
        e.z = max(0.05, e.z)
        tube(m, [p[-1], e], [0.014, 0.008], "detail", sides=3, colfn=plain(mulc(C(tone[0]), 0.8)))
        p = p + [e]
    a0 = rng.uniform(0, 6)
    for k in range(leaves):
        t = 0.12 + 0.8 * k / leaves
        q, _ = point_on(p, t)
        o = flat(a0 + math.pi * k + rng.uniform(-0.5, 0.5))
        ln = h * (0.4 - 0.16 * abs(t - 0.5)) * rng.uniform(0.85, 1.1)
        bl(m, q, o * 0.65 + UP * 0.9, ln, ln * 0.24, "lance", shade(rng, tone[0]), shade(rng, tone[1]), rng.uniform(1.3, 1.9), segs, 0.35)
    for k in range(ear):
        q, _ = point_on(p, 0.45 + 0.14 * k)
        o = flat(a0 + 1.5 + k * 2.5)
        dd = (UP + o * 0.45).normalized()
        tuber(m, q + o * 0.015, [(0.012, 0), (0.034, 0.08), (0.03, 0.17), (0.006, 0.25)], tone[0], "#94a878", n=5, axis=dd)
        bl(m, q + dd * 0.22, dd, 0.12, 0.05, "strap", "#6c5a50", "#7c6858", 1.6, 1)
    if tassel and not broken:
        for k in range(4):
            bl(m, p[-1] - UP * 0.04, UP + flat(k * 1.57 + a0) * 0.4, h * 0.13, 0.035, "strap", tassel, bend=0.5, segs=1)


def gen_cornstalks(rng, v):
    """1 three close together, 2 five, 3 two very tall, 4 trampled: one snapped, one leaning."""
    m = M()
    if v == 3:
        maize(m, rng, (0, 0, -0.03), 2.2, 9, 1, broken=0.5)
        maize(m, rng, (0.3, 0.25, -0.03), 2.1, 9, 1, lean=0.35)
        maize(m, rng, (-0.35, 0.2, -0.03), 1.7, 7, 0, broken=0.3)
    else:
        for k in range([3, 5, 2][v]):
            maize(m, rng, flat(k * 2.4) * (0.12 + 0.13 * k) - UP * 0.03, rng.uniform(2.0, 2.4) * [1, 0.95, 1.12][v], 10, 1 + (k == 0), segs=3 if v != 1 else 2)
    weeds(m, rng, 4, (0.4, 0.4), (0.3, 0.5))
    return m


def gen_cornrow(rng, v):
    """1 dense, 2 gaps and low ones, 3 something has gone through it: bent apart to both sides."""
    m = M()
    ridge(m, rng, 0.1, 0.38, nx=8)
    for k, x in enumerate(spots(rng, 8, 0.05)):
        h = rng.uniform(1.95, 2.35)
        if v == 1:
            if k in (2, 5):
                continue
            h *= rng.uniform(0.7, 1.0)
        br = 0.35 if v == 2 and k in (3, 4) else None
        maize(m, rng, (x, rng.uniform(-0.08, 0.08), 0.02), h, 7, 1 if k % 2 else 0, lean=(0.05 if v < 2 or br else (-0.3 if k < 3 else 0.3) if k in (2, 5) else 0.05), broken=br)
    weeds(m, rng, 5, (1.4, 0.35), (0.25, 0.45))
    return m


# ================================================================ harvest left standing, bare earth

STRAW, STRAW_DARK = "#c4ccb4", "#767c68"  # grey-green, rained through


def sheaf(m, rng, a, d, h=1.05, r=0.14, ears=5, n=8, tone=STRAW):
    """A bound sheaf from its foot a along d."""
    a, d = Vector(a), Vector(d).normalized()
    lo, hi = C(STRAW_DARK), C(tone)
    prof = [(1.3, 0), (0.98, 0.28), (0.7, 0.5), (1.0, 0.74), (0.55, 0.86)]
    tube(m, [a + d * h * z for _, z in prof], [r * k for k, _ in prof], "stalks", sides=n, tex_w=0.5, tex_h=0.6, colfn=lambda f, th, co: mulc(mixc(lo, hi, smooth01(f * 1.5)), 0.9 + 0.12 * math.sin(th * 3)), rfn=lambda i, th: 1 + 0.07 * math.sin(th * 3 + i))
    s = d.orthogonal().normalized()
    c = a + d * h * 0.5
    tube(m, [c + (Matrix.Rotation(i * math.tau / 6, 3, d) @ s) * r * 0.8 for i in range(7)], [0.016] * 7, "straw", sides=3, colfn=plain("#a89e84"))
    for k in range(ears):
        o = Matrix.Rotation(k * math.tau / ears, 3, d) @ s
        card(m, a + d * h * 0.5 + o * r * 0.35, d + o * 0.3, d.cross(o), h * 0.68, h * 0.62, "barley", mulc(leafc("greenbarley_pale", rng), 0.92), normal=(o * 0.4 + UP * 0.8), segs=1, sag=(o * 0.3 - UP * 0.25))


def gen_stook(rng, v):
    """Sheaves set up to dry that nobody fetched. 1 a ridge of six, 2 round with one as a hat, 3 fallen, the grass grows through."""
    m = M()
    if v == 0:
        for k in range(3):
            for s in (-1, 1):
                x = (k - 1) * 0.36 + rng.uniform(-0.03, 0.03)
                sheaf(m, rng, (x, s * 0.34, -0.03), (rng.uniform(-0.08, 0.08), -s * 0.38, 1), rng.uniform(1.0, 1.12))
    elif v == 1:
        for k in range(5):
            o = flat(k * math.tau / 5)
            sheaf(m, rng, o * 0.36 - UP * 0.03, UP - o * 0.36, 1.05, 0.15, ears=3)
        for k in range(11):  # the hat: one sheaf opened over the others
            o = flat(k * math.tau / 11)
            card(m, UP * 1.32 + o * 0.02, o * 0.8 - UP * 0.55, UP.cross(o), 0.72, 0.6, "barley", mulc(leafc("greenbarley_pale", rng), rng.uniform(0.75, 1.0)), normal=(o * 0.5 + UP * 0.8), segs=2, sag=-UP * 0.35)
        tuber(m, UP * 0.98, [(0.36, 0), (0.24, 0.2), (0.09, 0.38), (0.12, 0.5), (0, 0.52)], STRAW_DARK, STRAW, n=9, mat="stalks", bump=0.06)
    else:
        for k in range(2):
            sheaf(m, rng, (-0.35 + k * 0.3, 0.25, -0.03), (0.18, -0.55 + 0.3 * k, 1), 1.0, tone="#a4ac94")
        for a, d in (((0.5, -0.35, 0.1), (0.9, -0.5, 0.05)), ((-0.6, -0.3, 0.1), (-0.3, -1, 0.04)), ((0.35, 0.3, 0.1), (0.6, 0.9, 0.06))):
            sheaf(m, rng, a, d, 0.95, 0.14, 4, tone="#9aa28a")
        weeds(m, rng, 8, (0.8, 0.8), (0.3, 0.6))
    weeds(m, rng, 4, (0.6, 0.6), (0.2, 0.4))
    return m


def rick(m, rng, sx, sy, prof, n=22, power=2.0, lump_=0.09, lean=(0, 0), eave=3, cut=None):
    """A stack of hay: rings (scale x, scale y, z) round a softened rectangle; from ring `eave` on it is thatch. -> point(angle, row)"""
    sd = Vector((rng.uniform(0, 90), rng.uniform(0, 90), 0))

    def pt(a, i):
        kx, ky, z = prof[i]
        c, s = math.cos(a), math.sin(a)
        p = Vector((math.copysign(abs(c) ** (2 / power), c) * sx * kx, math.copysign(abs(s) ** (2 / power), s) * sy * ky, z))
        w = 1 + lump_ * 2 * noise.noise(Vector((p.x, p.y, z * 0.8)) * 1.1 + sd)
        p = Vector((p.x * w, p.y * w, z + (lump_ * 1.5 * noise.noise(Vector((p.x, p.y, 7)) * 0.9 + sd) if i else 0)))
        p += Vector((lean[0], lean[1], 0)) * (z / prof[-1][2]) ** 2
        return cut(p, i) if cut else p
    dark, lite, roof, moss = C("#5a6252"), C("#a0a894"), C("#dcdcd0"), GREEN("#8c9c74")
    for part, rows, mat in ((0, range(0, eave + 1), "stalks"), (1, range(eave, len(prof)), "thatch")):
        bm = bmesh.new()
        vs = [[bm.verts.new(pt(k * math.tau / n, i)) for k in range(n)] for i in rows]
        for a, b in zip(vs, vs[1:]):
            for k in range(n):
                bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
        if part:
            bm.faces.new(vs[-1])
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bm.normal_update()
        ze = prof[eave][2]

        def col(co, nn, part=part):
            if part:
                return mixc(mulc(roof, 0.8 + 0.25 * noise.noise(co * 2 + sd)), moss, smooth01(noise.noise(co * 1.2 + sd) * 2 + 0.1) * 0.5)
            return mixc(dark, lite, smooth01(co.z / ze * 1.2) * (0.8 + 0.4 * noise.noise(co * 2.4 + sd)))
        m.add_bm(bm, mat, box_uv(1.6 if part else 1.1), col)
        bm.free()
    return pt


def fringe(m, rng, pts, n, size, tone="dead", droop=0.6):
    """Loose stalks sticking out along a line of points (point, outward)."""
    for k in range(n):
        p, o = rng.choice(pts)
        s = rng.uniform(*size)
        blade_card(m, Vector(p) - o * s * 0.25 + UP * 0.05, (o * 0.8 - UP * droop + rand_unit(rng) * 0.25), UP.cross(o), s, s * 1.1, "grass_short", mulc(leafc(tone, rng), rng.uniform(0.75, 1.0)), normal=(o * 0.6 + UP * 0.7), segs=1, ao_tip=0.8)


def gen_hayrick(rng, v):
    """1 a round rick with a hat of thatch, weighted with stones on ropes, 2 a long one, a slice cut out with the hay knife, 3 an old one slumped off its pole."""
    m = M()
    if v == 0:
        prof = [(0.8, 0.8, -0.1), (0.94, 0.94, 0.6), (1.08, 1.08, 1.35), (1.2, 1.2, 1.55), (1.02, 1.02, 1.95), (0.66, 0.66, 2.6), (0.26, 0.26, 3.15), (0.08, 0.08, 3.4)]
        pt = rick(m, rng, 1.45, 1.45, prof, 20, eave=3, lump_=0.05)
        for k in range(5):
            a = k * math.tau / 5 + 0.2
            line = [pt(a, i) + flat(a) * 0.03 + UP * 0.03 for i in range(7, 2, -1)]
            line.append(line[-1] - UP * rng.uniform(0.35, 0.5) + flat(a) * 0.04)
            tube(m, line, [0.016] * len(line), "straw", sides=3, colfn=plain("#c8bca0"))
            lump(m, rng, line[-1] - UP * 0.05, UP, 0.12, "granite", lambda co, nn: C("#9c9c94"), sub=1, sink=0)
        rim = [(pt(a, 3), flat(a)) for a in [i * math.tau / 20 for i in range(20)]]
        fringe(m, rng, rim, 20, (0.4, 0.6))
        tuber(m, UP * 3.3, [(0.13, 0), (0.07, 0.12), (0.14, 0.3), (0.05, 0.42), (0, 0.43)], STRAW_DARK, STRAW, n=7, mat="stalks", bump=0.1)
    elif v == 1:
        def cut(p, i):  # the slice: everything beyond x = 0.75 in the front half steps back
            if p.x > 0.55 and p.y < 0.1 and i < 6:
                return Vector((p.x, max(p.y, 0.1), p.z)) if p.x < 9 else p
            return p
        prof = [(0.9, 0.84, -0.1), (0.97, 0.95, 0.7), (1.02, 1.06, 1.5), (1.07, 1.2, 1.65), (1.0, 0.95, 2.0), (0.9, 0.5, 2.5), (0.8, 0.14, 2.85), (0.76, 0.03, 2.9)]
        pt = rick(m, rng, 2.3, 1.15, prof, 32, 4.0, eave=3, lump_=0.04, cut=cut)
        rim = [(pt(a, 3), flat(a)) for a in [i * math.tau / 32 for i in range(32)]]
        fringe(m, rng, rim, 24, (0.4, 0.55))
        for k in range(5):  # spars along the ridge
            x = -1.5 + k * 0.72
            log_between(m, rng, (x - 0.16, -0.3, 2.62), (x + 0.16, 0.3, 2.66 + 0.02 * k), 0.018, col=plain_log("#a89e90"), segs=1, sides=4)
            log_between(m, rng, (x + 0.16, -0.3, 2.64), (x - 0.16, 0.3, 2.62), 0.018, col=plain_log("#a89e90"), segs=1, sides=4)
        for k in range(2):  # a ladder left at the cut
            log_between(m, rng, (1.1 + 0.4 * k, -1.15, -0.05), (1.05 + 0.36 * k, -0.02, 2.3), 0.032, col=plain_log("#b0a698"), segs=1, sides=5)
        for k in range(6):
            t = 0.12 + k * 0.145
            p = Vector((1.1, -1.15, -0.05)).lerp(Vector((1.05, -0.02, 2.3)), t)
            log_between(m, rng, p, p + X * 0.39, 0.02, col=plain_log("#b0a698"), segs=1, sides=4)
        fringe(m, rng, [(Vector((rng.uniform(0.7, 2.2), rng.uniform(-1.0, -0.2), 0.08)), flat(rng.uniform(0, 6))) for _ in range(8)], 9, (0.4, 0.6), droop=0.05)
    else:
        prof = [(1.25, 1.2, -0.1), (1.12, 1.08, 0.35), (0.92, 0.9, 0.85), (0.8, 0.8, 1.15), (0.55, 0.55, 1.5), (0.26, 0.26, 1.85), (0.1, 0.1, 2.0)]
        pt = rick(m, rng, 1.4, 1.3, prof, 18, eave=3, lump_=0.16, lean=(0.4, -0.15))
        log_between(m, rng, (-0.05, 0, -0.2), (-0.22, 0.1, 2.75), 0.055, col=plain_log("#a89e90"), segs=3, sides=6)
        log_between(m, rng, (1.75, -0.55, -0.1), (0.95, -0.3, 1.2), 0.045, col=plain_log("#a89e90"), segs=2, sides=5)
        fringe(m, rng, [(pt(a, i), flat(a)) for a in [i * math.tau / 18 for i in range(18)] for i in (0, 1, 3)], 26, (0.35, 0.6), droop=0.35)
    weeds(m, rng, 12, (1.6 if v != 1 else 2.4, 1.4), (0.3, 0.55))
    return m


def gen_furrow(rng, v):
    """A bare ridge of a ploughed field, 3 m, joins its neighbours. 1 clods, 2 weeds and stones, 3 a hollow scratched out, an old bone in it."""
    m = M()
    dig = (lambda x, y: 0.17 * math.exp(-(((x - 0.35) / 0.3) ** 2) - ((y / 0.25) ** 2))) if v == 2 else None
    z = ridge(m, rng, 0.17, 0.46, nx=18, rough=0.1, green=[0.15, 0.5, 0.25][v % 3], damage=dig)
    for k in range([9, 4, 6][v % 3]):
        x, y = rng.uniform(-1.35, 1.35), rng.uniform(-0.3, 0.3)
        s = rng.uniform(0.035, 0.075)
        lump(m, rng, Vector((x, y, z(x, y))), UP, s, "soil", lambda co, nn: mulc(C("#d8d0c4"), 0.75 + 0.25 * nn.z), sub=1, sink=0.2)
    if v == 1:
        for k in range(3):
            x, y = rng.uniform(-1.3, 1.3), rng.choice([-1, 1]) * rng.uniform(0.1, 0.3)
            lump(m, rng, Vector((x, y, z(x, y))), UP, rng.uniform(0.06, 0.1), "granite", lambda co, nn: C("#a8a89c"), sub=1)
        weeds(m, rng, 9, (1.35, 0.35), (0.25, 0.45))
        for k in range(3):
            x = rng.uniform(-1.2, 1.2)
            rosette(m, rng, (x, 0.1, z(x, 0.1)), 6, 0.17, 0.07, "jagged", "#4c6a4a", "#74985a", (0.2, 0.5))
    if v == 2:
        bone_stick(m, rng, Vector((0.2, 0.08, 0.05)), Vector((0.55, -0.1, 0.09)), 0.022)
        weeds(m, rng, 3, (1.35, 0.35), (0.2, 0.35))
    return m


def gen_deadcrop(rng, v):
    """What stood too long, 3 m: 1 bare maize stubble, grey and snapped, 2 sunflowers with hanging black heads, 3 bean haulm on fallen sticks."""
    m = M()
    ridge(m, rng, 0.1, 0.4, nx=8, green=0.35)
    grey = ("#5e574c", "#8a8272")
    if v == 0:
        for k, x in enumerate(spots(rng, 8, 0.08)):
            maize(m, rng, (x, rng.uniform(-0.1, 0.1), 0.02), rng.uniform(1.2, 2.0), 5, 0, lean=rng.uniform(-0.05, 0.2), tone=grey, broken=[0.35, None, 0.5, 0.2, None, 0.6, 0.3, 0.45][k], tassel="#7c7464")
    elif v == 1:
        for k, x in enumerate(spots(rng, 5, 0.1)):
            h = rng.uniform(1.4, 2.0)
            p, d = stalk(m, rng, (x, rng.uniform(-0.1, 0.1), 0), h, "#6c6456", 0.02, 0.08, 4)
            o = flat(-1.57 + rng.uniform(-1.0, 1.0))
            c = p[-1] + o * 0.16 - UP * 0.03
            tube(m, [p[-1], p[-1] + o * 0.09 + UP * 0.06, c], [0.016, 0.014, 0.013], "detail", sides=4, colfn=plain("#6c6456"))
            n = (o - UP * rng.uniform(0.0, 0.45)).normalized()
            r = rng.uniform(0.13, 0.18)
            tuber(m, c, [(0, -0.05), (r * 0.7, -0.03), (r, 0.0), (r * 0.8, 0.035), (0, 0.02)], "#8a866c", "#2c2824", n=9, axis=n)
            R.ring(m, rng, c, n, 11, r * 0.8, r * 0.5, 0.2, "lance", C("#7c7460"), C("#a49c84"), bend=-0.9, segs=1, r0=r * 0.85)
            for j in range(5):
                q, _ = point_on(p, 0.3 + 0.13 * j)
                a = flat(j * 2.4 + k)
                bl(m, q, a + UP * 0.1, rng.uniform(0.24, 0.34), 0.22, "heart", "#6c6858", "#948c78", 1.9, 2)
    else:
        for k, x in enumerate(spots(rng, 4, 0.1)):
            foot = Vector((x, rng.uniform(-0.2, 0.2), 0))
            top = foot + Vector((rng.uniform(-0.6, 0.8), rng.uniform(-0.5, 0.5), rng.uniform(0.7, 1.4)))
            log_between(m, rng, foot - UP * 0.1, top, 0.018, col=plain_log("#b0a698"), segs=2, sides=4)
            climber(m, rng, wind_up(rng, foot, top, 0.05, 2, 6), 5, (0.09, 0.15), "heart", "#5e574c", "#8a8272", pods=3, dense=False)
            card(m, foot + UP * 0.02, (top - foot).normalized(), rand_unit(rng), 0.9, 0.7, "deadtwig", shade(rng, "#a49a88"), normal=UP, segs=1)
        for k in range(3):
            card(m, (rng.uniform(-1.3, 0.8), rng.uniform(-0.3, 0.3), 0.1), (1, rng.uniform(-0.4, 0.4), 0.08), Y, 0.9, 0.8, "deadtwig", shade(rng, "#a49a88"), normal=UP, segs=1)
    weeds(m, rng, 0 if v == 2 else 6, (1.4, 0.35), (0.25, 0.45))
    return m


# ================================================================ wild grasses

def blades(m, rng, at, n, h, cell="grass_tall", tone=("grass",), lean=0.15, spread=0.12, wide=0.9, bow=0.0, out=0.0):
    """Grass cards; bow = how far their tips hang over, out = how far they open to all sides."""
    for k in range(n):
        a = k * 2.4 + rng.uniform(-0.4, 0.4)
        o = flat(a)
        s = h * rng.uniform(0.78, 1.12)
        d = (UP + o * out + WIND * lean * rng.uniform(0.5, 1.4) + rand_unit(rng) * 0.08).normalized()
        fn = blade_card if cell.startswith("grass") else card
        fn(m, Vector(at) + o * abs(rng.gauss(0, spread)) - UP * 0.04, d, UP.cross(o if out > 0.2 else flat(a * 0.5)), s, s * wide, cell, mulc(leafc(rng.choice(tone), rng), rng.uniform(0.85, 1.05)),
           normal=(UP * 0.85 + d * 0.25), segs=3 if bow else 2, ao_tip=0.5, sag=(o * bow * 0.7 + WIND * lean * 0.6 - UP * bow * 0.7))


def gen_foggrass(rng, v):
    """The common grass, wet and grey-green. 1 upright, 2 combed by the wind, 3 a bowed fountain, 4 thin with seed heads, 5 lain flat where something slept."""
    m = M()
    if v == 0:
        blades(m, rng, (0, 0, 0), 9, 0.62, tone=("grass", "sage"))
    elif v == 1:
        blades(m, rng, (-0.1, 0, 0), 9, 0.7, tone=("grass", "gloom"), lean=0.75, spread=0.2, bow=0.15)
    elif v == 2:
        blades(m, rng, (0, 0, 0), 11, 0.72, tone=("sage", "grass"), out=0.45, bow=0.6, spread=0.06, wide=0.7)
    elif v == 3:
        blades(m, rng, (0, 0, 0), 5, 0.45, tone=("grass",), spread=0.2)
        blades(m, rng, (0, 0, 0), 4, 0.85, "barley", ("sage", "greenbarley_pale"), 0.25, 0.14, 0.55, 0.15)
    else:
        for k in range(12):
            a = k * math.tau / 12
            o, t = flat(a), flat(a + 1.9)
            blade_card(m, o * rng.uniform(0.32, 0.5), t * 0.9 + UP * rng.uniform(0.18, 0.4), o, 0.6, 0.6, "grass_tall", mulc(leafc(rng.choice(["grass", "sage"]), rng), 0.95), normal=UP, segs=2, sag=-UP * 0.2, ao_tip=0.65)
        blades(m, rng, (0.5, 0.35, 0), 4, 0.6)
    return m


def gen_foggrass_tall(rng, v):
    """Waist-high grass of the forgotten meadows. 1 dense, 2 wind-laid, 3 plumes hanging over, 4 slim and sparse, 5 a wide tussock."""
    m = M()
    t = ("grass", "sage")
    if v == 0:
        blades(m, rng, (0, 0, 0), 9, 1.1, tone=t, spread=0.16)
        blades(m, rng, (0, 0, 0), 3, 1.25, "barley", ("sage",), 0.2, 0.15, 0.6, 0.1)
    elif v == 1:
        blades(m, rng, (-0.2, 0, 0), 10, 1.15, tone=("grass", "gloom"), lean=0.7, spread=0.25, bow=0.25)
    elif v == 2:
        blades(m, rng, (0, 0, 0), 7, 0.85, tone=t, spread=0.14, out=0.2, bow=0.3)
        for k in range(6):
            p, d = stalk(m, rng, flat(k * 2.4) * rng.uniform(0.03, 0.15) - UP * 0.03, rng.uniform(1.1, 1.45), "#7c8c68", 0.006, 0.2)
            for j in range(2):  # a hanging plume
                card(m, p[-1] - d * 0.12, (d + WIND * 0.8).normalized(), flat(j * 1.57 + 0.4), 0.4, 0.2, "willow", shade(rng, "#8ca094"), normal=UP + WIND * 0.2, segs=2, sag=WIND * 0.3 - UP * 0.9)
    elif v == 3:
        blades(m, rng, (0, 0, 0), 5, 1.2, tone=("sage", "grass"), spread=0.12, wide=0.55)
        blades(m, rng, (0, 0, 0), 4, 1.35, "barley", ("greenbarley_pale", "sage"), 0.3, 0.1, 0.5, 0.2)
    else:
        blades(m, rng, (0, 0, 0), 8, 1.0, tone=("gloom", "grass"), out=0.6, bow=0.55, spread=0.12, wide=0.8)
        blades(m, rng, (0, 0, 0), 6, 1.15, tone=t, spread=0.14)
    return m


def gen_sedge(rng, v):
    """Dark tussocks of the wet places: stiff bowed blades, small brown spikes. 1 a tussock, 2 on its own grey stump of old leaves, 3 low and wide."""
    m = M()
    lift = 0.0
    if v == 1:
        tuber(m, (0, 0, -0.05), [(0.2, 0), (0.17, 0.12), (0.2, 0.26), (0.08, 0.34), (0, 0.35)], "#3c4238", "#6c7464", n=8, mat="stalks", bump=0.12)
        lift = 0.26
    n, ln, rise = [(22, 0.85, (0.9, 2.2)), (20, 0.75, (0.4, 1.8)), (24, 0.6, (0.35, 1.1))][v % 3]
    for k in range(n):
        o = flat(k * 2.4 + rng.uniform(-0.3, 0.3))
        s = ln * rng.uniform(0.75, 1.15)
        bl(m, o * rng.uniform(0.02, 0.1) * (2 if v == 2 else 1) + UP * (lift - 0.03), o + UP * rng.uniform(*rise), s, 0.085, "strap", shade(rng, "#3f5c42"), shade(rng, "#78946a"), rng.uniform(0.7, 1.3), 3, 0.4)
    blades(m, rng, (0, 0, lift), 5, ln * 0.8, tone=("gloom", "deep"), out=0.35, bow=0.4, spread=0.05)
    for k in range(4):
        p, d = stalk(m, rng, flat(k * 1.7) * 0.05 + UP * (lift - 0.03), ln * rng.uniform(0.95, 1.2), "#5c7450", 0.005, 0.15)
        tuber(m, p[-1] - d * 0.02, [(0.004, 0), (0.014, 0.03), (0.01, 0.075), (0, 0.09)], "#3c3028", "#5c4c3c", n=5, axis=d)
    return m


# ================================================================ weeds

def gen_nettlebed(rng, v):
    """1 a round bed, 2 a long strip for a wall (2 m), 3 man-high and thin, 4 young, low."""
    m = M()
    n, h, sx, sy = [(13, 0.95, 0.42, 0.42), (17, 0.9, 1.0, 0.22), (8, 1.45, 0.25, 0.25), (12, 0.5, 0.4, 0.4)][v % 4]
    for k in range(n):
        p = Vector((rng.uniform(-sx, sx), rng.uniform(-sy, sy), 0)) if v == 1 else flat(k * 2.4) * math.sqrt((k + 0.3) / n) * sx
        s = h * rng.uniform(0.75, 1.1) * (1.1 - 0.35 * min(1, p.length / max(sx, 0.01)) * (v != 1))
        d = (UP + flat(k * 2.4) * 0.12 + WIND * 0.08).normalized()
        for j in range(2 if v == 2 else 1):
            card(m, p - UP * 0.03, d, flat(k * 1.3 + j * 1.57), s, s * (0.72 if v != 2 else 0.5), "nettle", mulc(leafc(rng.choice(["nettle", "gloom", "nettle"]), rng), rng.uniform(0.85, 1.05)), normal=(UP * 0.8 + flat(k * 2.4) * 0.35), segs=2, ao_tip=0.45, sag=WIND * 0.08)
        if v < 3 and k % 2:  # pale tassels
            for j in range(3):
                a = flat(j * 2.1 + k)
                bl(m, p + d * s * (0.72 + 0.07 * j), a - UP * 0.4, 0.12, 0.02, "strap", "#8c9878", "#a8b094", 0.4, 1)
    return m


def gen_dockweed(rng, v):
    """Broad wavy leaves and a rust-dark spire of seeds. 1 one tall spire, 2 three, 3 leaves only, eaten."""
    m = M()
    for k in range([8, 9, 11][v % 3]):
        o = flat(k * 2.4)
        s = rng.uniform(0.38, 0.55)
        bl(m, o * 0.03, o + UP * rng.uniform(0.6, 1.4), s, s * 0.36, "broad" if v < 2 or k % 2 else "thorny", shade(rng, "#36543a"), shade(rng, "#648452"), rng.uniform(0.8, 1.3), 3, 0.3)
    for s in range([1, 3, 0][v % 3]):
        p, d = stalk(m, rng, flat(s * 2.1) * 0.06 * (s > 0) - UP * 0.03, rng.uniform(0.85, 1.15) * (1 if s == 0 else 0.8), "#6c5a4c", 0.011, 0.08 + 0.06 * s, 4)
        q, _ = point_on(p, 0.4)
        ln = (p[-1] - q).length * 1.12
        for k in range(3):  # the seeds: close rusty tufts
            card(m, q, p[-1] - q, flat(k * 1.05 + s), ln, ln * 0.42, "hawthorn", mulc(C("#7c4a3c"), rng.uniform(0.75, 1.0)), normal=UP * 0.6 + flat(k * 2.1), segs=2, ao_tip=0.75)
            q2, _ = point_on(p, 0.3 + 0.1 * k)
            card(m, q2, UP + flat(k * 2.1 + s) * 0.55, flat(k * 2.1 + s + 1.57), ln * 0.5, ln * 0.24, "hawthorn", mulc(C("#74463a"), rng.uniform(0.75, 1.0)), normal=UP * 0.6 + flat(k * 2.1 + s), segs=1)
    return m


def gen_thistle(rng, v):
    """1 a tall one, branched, 2 a group, 3 gone to grey down, 4 only the rosette, a trap for bare feet."""
    m = M()

    def head(q, d, r):
        tuber(m, q, [(r * 0.35, -r * 0.2), (r, r * 0.55), (r * 0.85, r * 1.2), (r * 0.6, r * 1.45)], "#34482f", "#5c6c50", n=6, axis=d)
        if v == 2:
            for j in range(7):
                a = (d * (0.9 if j % 2 else 0.2) + d.orthogonal().normalized() * math.cos(j * 0.9) + d.cross(d.orthogonal()).normalized() * math.sin(j * 0.9)).normalized()
                bl(m, q + d * r * 1.2, a, r * 2.3, r * 2.0, "frost", "#8c8c80", "#bcbcb0", 0.3, 1)
        else:
            R.ring(m, rng, q + d * r * 1.3, d, 8, r * 2.0, r * 0.9, 0.95, "strap", C("#483448"), C("#806484"), bend=0.3, segs=1)
    rosette(m, rng, (0, 0, 0), [8, 7, 7, 11][v % 4], [0.4, 0.32, 0.35, 0.5][v % 4], 0.17, "thorny", "#4a6850", "#8ca488", (0.25, 0.7), 0.5, 2)
    for s in range([1, 4, 2, 0][v % 4]):
        b = flat(s * 2.2) * 0.16 * (s > 0) - UP * 0.03
        h = [1.25, rng.uniform(0.6, 0.95), rng.uniform(0.9, 1.15), 0][v % 4]
        p, d = stalk(m, rng, b, h, "#64785a", 0.012, 0.08, 4)
        head(p[-1], d, 0.045)
        for k in range(5 if v != 1 else 3):  # spiny leaves up the stem
            q, _ = point_on(p, 0.2 + 0.13 * k)
            o = flat(k * 2.4 + s)
            bl(m, q, o + UP * 0.7, 0.25 - 0.025 * k, 0.09, "thorny", "#4c6a50", "#8ca488", 0.8, 1)
        for k in range([4, 1, 2, 0][v % 4]):
            q, _ = point_on(p, 0.55 + 0.11 * k)
            e = q + (flat(k * 2.4 + 1) * 0.55 + UP) * rng.uniform(0.16, 0.26)
            tube(m, [q, e], [0.007, 0.005], "detail", sides=3, colfn=plain("#64785a"))
            head(e, (e - q).normalized(), rng.uniform(0.03, 0.04))
    return m


def gen_burdock(rng, v):
    """Leaves as big as a shield. 1 in full leaf, 2 with its branched stem of burrs."""
    m = M()
    for k in range([9, 7][v % 2]):
        o = flat(k * 2.4 + rng.uniform(-0.2, 0.2))
        inner = k > 5
        s = rng.uniform(0.45, 0.62) * (0.65 if inner else 1)
        d = (o + UP * (1.6 if inner else rng.uniform(0.45, 0.8))).normalized()
        e = d * s * 0.55
        tube(m, [-UP * 0.03, e], [0.018, 0.012], "detail", sides=3, colfn=plain("#6c5a5a"))
        bl(m, e, (o + UP * 0.35), s, s * 0.8, "heart", shade(rng, "#34503a"), shade(rng, "#64825c"), rng.uniform(0.7, 1.1), 3, 0.35)
    if v:
        p, d = stalk(m, rng, (0, 0, -0.03), 1.3, "#5c5448", 0.02, 0.06, 5)
        for k in range(7):
            q, _ = point_on(p, 0.42 + 0.58 * k / 6.01)
            o = flat(k * 2.4)
            e = q + (o * 0.7 + UP) * (0.3 - 0.03 * k)
            tube(m, [q, e], [0.009, 0.005], "detail", sides=3, colfn=plain("#5c5448"))
            for j in range(3):
                ball(m, e + flat(j * 2.1 + k) * 0.028 + UP * 0.012 * j, 0.027, shade(rng, "#5a4a48"), sub=0, top=C("#8c7480"))
            if k < 4:
                bl(m, q, o + UP * 0.3, 0.26, 0.2, "heart", "#4c6c4c", "#7c9c70", 1.0, 2)
    return m


def umbel(m, rng, c, d, r, n=7, col="white", rays=4, size=0.4):
    """A flat parasol of tiny flowers on thin rays."""
    d = (Vector(d) + UP * 0.5).normalized()
    x = d.orthogonal().normalized()
    y = d.cross(x)
    base = Vector(c) - d * r * 0.55
    for k in range(rays):
        a = k * math.tau / rays
        tube(m, [base, Vector(c) + (x * math.cos(a) + y * math.sin(a)) * r * 0.62], [0.003, 0.002], "detail", sides=3, colfn=plain("#7c9464"))
    for k in range(n):
        q = Vector(c) + (x * math.cos(k * 2.4) + y * math.sin(k * 2.4)) * r * math.sqrt(k / n) - d * r * 0.18 * k / n
        s = r * size * 2 * rng.uniform(0.85, 1.15)
        t = flat(rng.uniform(0, 6))
        t = (t - d * t.dot(d)).normalized()
        card(m, q - t * s * 0.5, t, d.cross(t), s, s, "clover", mulc(leafc(col, rng, 0.06), 1.15 - 0.2 * k / n), normal=d, segs=1, ao_tip=0.95)


def gen_cowparsley(rng, v):
    """White lace over the ditches. 1 one tall plant, 2 a stand of them, 3 low and wide, 4 run to seed: bare grey umbrellas."""
    m = M()
    stems, h, r = [(1, 1.3, 0.13), (3, 1.15, 0.11), (2, 0.7, 0.15), (2, 1.3, 0.12)][v % 4]
    for s in range(stems):
        b = flat(s * 2.3) * 0.22 * (stems > 1) - UP * 0.03
        hh = h * rng.uniform(0.85, 1.1)
        dead = v == 3
        c0 = "#7c7464" if dead else "#64804e"
        p, d = stalk(m, rng, b, hh, c0, 0.011, 0.07, 4)
        tops = [(p[-1], d, r)]
        for k in range([5, 3, 4, 4][v % 4]):
            q, _ = point_on(p, 0.42 + 0.13 * k)
            e = q + (flat(k * 2.4 + s) * 0.6 + UP * 0.9) * hh * rng.uniform(0.2, 0.3)
            tube(m, [q, q.lerp(e, 0.5) + UP * 0.02, e], [0.006, 0.005, 0.004], "detail", sides=3, colfn=plain(c0))
            tops.append((e, (e - q).normalized(), r * rng.uniform(0.6, 0.85)))
        for c, dd, rr in tops:
            if dead:
                for j in range(7):
                    o = flat(j * math.tau / 7)
                    e = c + o * rr * 0.8 + UP * rr * 0.6
                    tube(m, [c - UP * 0.02, e, e + UP * 0.018], [0.004, 0.003, 0.009], "detail", sides=3, colfn=plain("#6c665a"))
            else:
                umbel(m, rng, c, dd, rr, 9)
        if not dead or s == 0:
            for k in range(5):
                o = flat(k * 2.4 + s)
                card(m, b + UP * 0.05 + (UP * hh * 0.12 * k if k > 2 else UP * 0), o + UP * rng.uniform(0.5, 0.9), UP.cross(o), 0.46, 0.44, "cedar", leafc("dead" if dead else "fern", rng), normal=UP + o * 0.2, segs=2, sag=-UP * 0.45, ao_tip=0.6)
    return m


def gen_bracken(rng, v):
    """1 a clump, 2 man-high, fronds held flat like tables, 3 young, still rolled at the tips, 4 beaten down, with grey dead fronds."""
    m = M()

    def frond(p, o, s, rise, tone, sag=0.45):
        card(m, p, o + UP * rise, UP.cross(o), s, s * 0.95, "cedar", mulc(leafc(tone, rng), rng.uniform(0.85, 1.05)), normal=(UP * 0.85 + o * 0.2), segs=3, sag=-UP * sag, ao_tip=0.6)
    if v == 0:
        for k in range(10):
            o = flat(k * 2.4)
            frond(o * 0.05 - UP * 0.03, o, rng.uniform(0.75, 1.05), rng.uniform(0.7, 1.7), rng.choice(["fern", "gloom", "fern"]))
    elif v == 1:
        for s in range(4):
            p, d = stalk(m, rng, flat(s * 1.7) * 0.22 - UP * 0.03, rng.uniform(0.9, 1.35), "#6c7450", 0.011, 0.1, 4)
            a = rng.uniform(0, 6)
            for k, q in enumerate((p[-1], p[-1], p[-1], p[2], p[2])):
                o = flat(a + (k * 2.09 if k < 3 else k * 3.14 + 1))
                frond(q, o, rng.uniform(0.6, 0.78), 0.3, rng.choice(["fern", "gloom"]), 0.4)
    elif v == 2:
        for k in range(5):
            o = flat(k * 2.4)
            frond(o * 0.05, o, rng.uniform(0.45, 0.65), rng.uniform(0.7, 1.2), "fern")
        for k in range(4):
            o = flat(k * 1.7 + 0.5)
            h, R_ = rng.uniform(0.35, 0.6), 0.055
            pts = [o * 0.08 + UP * h * t - UP * 0.03 for t in (0, 0.5, 1)]
            c = pts[-1] + o * R_
            pts += [c + (o * math.cos(b) + UP * math.sin(b)) * R_ * (1 - 0.7 * i / 7) for i, b in enumerate([math.pi - j * 1.0 for j in range(1, 8)])]
            tube(m, pts, taper(len(pts), 0.014, 0.008), "detail", sides=4, colfn=grade("#5c6040", "#8ca474"))
    else:
        for k in range(12):
            o = flat(k * 2.4)
            frond(o * 0.08 + UP * 0.02, o, rng.uniform(0.7, 1.0), rng.uniform(0.12, 0.45), ["fern", "dead_dark", "gloom"][k % 3], 0.22)
    return m


# ================================================================ flowers: small, dull, few

def basal(m, rng, n, s, cell="lance", w=0.22, spread=0.1, col="#4c6a4a", tip="#7c9c68"):
    for k in range(n):
        o = flat(k * 2.4)
        ln = s * rng.uniform(0.75, 1.1)
        bl(m, o * rng.uniform(0.01, spread), o + UP * rng.uniform(0.6, 1.8), ln, ln * w, cell, shade(rng, col), shade(rng, tip), 0.8, 2)


def gen_foxglove(rng, v):
    """1 dull mauve, 2 bone white, 3 dark as old blood, leaning."""
    m = M()
    lo, hi = [("#42364a", "#6c5c70"), ("#7c7864", "#a8a490"), ("#2c1618", "#542c2c")][v % 3]
    for s in range([2, 3, 2][v % 3]):
        b = flat(s * 2.3) * 0.17 * (s > 0) - UP * 0.03
        h = rng.uniform(0.95, 1.4) * (1 if s == 0 else 0.75)
        p, d = stalk(m, rng, b, h, "#5c7450", 0.012, 0.08 + 0.16 * (v == 2), 4)
        rosette(m, rng, b + UP * 0.03, 6, 0.32, 0.12, "broad", "#36523e", "#587a54", (0.4, 0.8), 0.7)
        for k in range(13):
            t = k / 13
            q, _ = point_on(p, 0.38 + 0.6 * t)
            o = flat(-1.57 + math.sin(k * 2.4) * 1.5, -0.45).normalized()
            w = 0.046 * (1.15 - 0.8 * t)
            tube(m, [q, q + o * w * 0.9, q + o * w * 2.1], [w * 0.3, w * 0.75, w * 0.98], "detail", sides=5, colfn=grade(lo, hi))
    return m


def gen_darkpoppy(rng, v):
    """Poppies the colour of dried blood. 1 open ones, 2 half shut, hanging, 3 mostly grey seed heads."""
    m = M()
    basal(m, rng, 8, 0.24, "thorny", 0.36, col="#547058", tip="#8ca084")
    for k in range([5, 5, 6][v % 3]):
        p, d = stalk(m, rng, flat(k * 2.4) * rng.uniform(0.05, 0.24) - UP * 0.03, rng.uniform(0.4, 0.68), "#6c8058", 0.005, 0.12)
        c = p[-1]
        if v == 2 and k > 1:
            tuber(m, c, [(0.006, -0.01), (0.026, 0.02), (0.024, 0.045), (0.03, 0.052), (0, 0.06)], "#46503f", "#6c7060", n=6, axis=d)
            continue
        up = (d + UP * 0.6 + rand_unit(rng) * 0.3).normalized() if v != 1 else (flat(k * 1.9) + UP * 0.1).normalized()
        R.ring(m, rng, c, up, 4, 0.085, 0.095, 0.45 if v != 1 else 0.95, "petal", C("#200e10"), C("#4c1c1a"), bend=0.35, segs=2)
        ball(m, c + up * 0.018, 0.016, C("#20201c"), sub=0, top=C("#5c6450"))
    return m


def gen_paleaster(rng, v):
    """Washed-out Michaelmas daisies: 1 mauve, 2 grey-white, 3 slate."""
    m = M()
    lo, hi = [("#6c5c74", "#a898ac"), ("#84887c", "#b0b4a8"), ("#5c6c7c", "#94a4b0")][v % 3]
    basal(m, rng, 7, 0.26, "lance", 0.3, 0.14)
    for k in range([6, 8, 5][v % 3]):
        b = flat(k * 2.4) * rng.uniform(0.04, 0.22) - UP * 0.03
        p, d = stalk(m, rng, b, rng.uniform(0.35, 0.62), r=0.005, lean=0.14)
        up = (d + UP * 0.8 + rand_unit(rng) * 0.35).normalized()
        R.ring(m, rng, p[-1], up, 9, rng.uniform(0.055, 0.07), 0.038, 0.15, "strap", C(lo), C(hi), bend=0.3, segs=1)
        ball(m, p[-1] + up * 0.004, 0.014, C("#6c6a48"), sub=0, squash=0.6)
        q, _ = point_on(p, 0.45)
        bl(m, q, flat(k) + UP, 0.13, 0.035, "lance", "#4c6a4a", "#7c9c68", 0.6, 1)
    return m


def gen_fieldblue(rng, v):
    """Cornflowers among the barley that never ripens. 1 a few, 2 with barley, 3 a wide patch."""
    m = M()
    n, sp = [(5, 0.16), (5, 0.24), (9, 0.4)][v % 3]
    for k in range(n):
        b = flat(k * 2.4) * math.sqrt((k + 0.2) / n) * sp - UP * 0.03
        p, d = stalk(m, rng, b, rng.uniform(0.45, 0.75), "#5c7058", 0.005, 0.15)
        up = (d + UP * 0.7 + rand_unit(rng) * 0.3).normalized()
        c = p[-1]
        tuber(m, c - up * 0.025, [(0.004, 0), (0.014, 0.012), (0.01, 0.03)], "#4c5c44", "#6c7c5c", n=5, axis=up)
        R.ring(m, rng, c, up, 7, 0.052, 0.036, 0.4, "petal", C("#2c3c5c"), C("#546c90"), bend=0.2, segs=1)
        R.ring(m, rng, c, up, 4, 0.03, 0.014, 1.1, "strap", C("#4c4468"), C("#6c6488"), bend=0.1, segs=1)
        for j in range(2):
            q, _ = point_on(p, 0.25 + 0.3 * j)
            bl(m, q, flat(k + j * 2.6) + UP * 1.3, 0.2, 0.026, "lance", "#64806c", "#90a894", 0.7, 1)
    if v == 1:
        for k in range(4):
            tuft(m, rng, flat(k * 1.6) * 0.2, 1.0, 1, "barley", "greenbarley", 0.7, 0.15, 0.05)
    else:
        blades(m, rng, (0, 0, 0), 4, 0.42, spread=sp * 0.6)
    return m


def gen_bindweed(rng, v):
    """White trumpets on thin cords. 1 creeping over the ground, 2 up an old stake, 3 it has pulled down a clump of grass."""
    m = M()

    def trumpet(p, d):
        tuber(m, p, [(0.006, 0), (0.014, 0.035), (0.045, 0.065), (0.052, 0.068)], "#6c8064", "#b4b4a8", n=7, axis=d, bump=0.0)
        tuber(m, Vector(p) + Vector(d).normalized() * 0.066, [(0.05, 0.002), (0.012, -0.03), (0, -0.035)], "#64685a", "#acac9e", n=7, axis=d, bump=0.0)

    def cord(pts, n, flowers):
        tube(m, pts, [0.005] * len(pts), "detail", sides=3, colfn=plain("#6c7c58"))
        for k in range(n):
            p, dd = point_on(pts, (k + rng.random()) / n)
            o = flat(k * 2.4 + rng.uniform(-0.4, 0.4))
            bl(m, p, o + UP * rng.uniform(0.3, 0.9), rng.uniform(0.12, 0.18), 0.13, "heart", shade(rng, "#50704c"), shade(rng, "#84a46c"), 0.8, 1)
        for k in range(flowers):
            p, dd = point_on(pts, (k + rng.uniform(0.3, 0.8)) / flowers)
            o = flat(-1.2 + k * 1.9)
            trumpet(p + o * 0.03 + UP * 0.03, o * 0.6 + UP * 0.8)
    if v == 0:
        for k in range(4):
            a = k * 1.6 + rng.uniform(-0.2, 0.2)
            cord([flat(a + 0.35 * math.sin(i * 1.1)) * (0.05 + i * 0.1) + UP * (0.02 + 0.02 * (i % 2)) for i in range(7)], 11, 2 if k % 2 else 1)
    elif v == 1:
        log_between(m, rng, (0, 0, -0.2), (0.16, 0.03, 1.25), 0.035, col=plain_log("#b0a698"), segs=3, sides=6)
        for k in range(2):
            cord(wind_up(rng, (0, 0, 0), (0.17, 0.03, 1.28 - 0.3 * k), 0.055, 3, 12), 15, 3 - k)
        cord([flat(2 + 0.3 * math.sin(i)) * i * 0.12 + UP * 0.02 for i in range(5)], 5, 1)
    else:
        blades(m, rng, (0, 0, 0), 8, 0.85, lean=0.6, bow=0.45, spread=0.12)
        for k in range(3):
            a = k * 2.1
            cord([flat(a + i * 0.5) * (0.26 - 0.015 * i) + WIND * 0.06 * i + UP * (0.05 + 0.4 * math.sin(i * 0.42)) for i in range(8)], 10, 2)
    return m


def gen_ivycreep(rng, v):
    """1 a mat on the ground, 2 a long runner (2.4 m), 3 heaped over a stone."""
    m = M()

    def mat(p, o, s, nn=UP, rise=0.12):
        card(m, p, Vector(o) + Vector(nn) * rise, Vector(nn).cross(Vector(o)), s, s * 0.85, "ivy", mulc(leafc(rng.choice(["ivy", "gloom", "ivy"]), rng), rng.uniform(0.85, 1.1)), normal=nn, segs=2, ao_tip=0.8, sag=-UP * 0.06)
    if v == 0:
        for k in range(24):
            o = flat(k * 2.4)
            mat(o * math.sqrt(k / 24) * 0.5 + UP * 0.03 - o * 0.25, flat(k * 2.4 + rng.uniform(-1.2, 1.2)), rng.uniform(0.6, 0.85), rise=rng.uniform(0.1, 0.5))
    elif v == 1:
        for k in range(24):
            x = -1.2 + k * 0.095
            o = (X * 0.8 + Y * rng.uniform(-0.9, 0.9)).normalized()
            mat(Vector((x, 0.16 * math.sin(k * 0.6), 0.03)), o, rng.uniform(0.5, 0.72), rise=rng.uniform(0.08, 0.4))
    else:
        faces = boulder(m, rng, (0.52, 0.42, 0.42), moss=0.6, sub=2)
        up = [f for f in faces if f[1].z > -0.1 and f[0].z > 0.05]
        for k in range(30):
            c, n, _ = rng.choice(up)
            d = (UP * rng.uniform(-0.3, 1) + rand_unit(rng) * 0.6)
            d = (d - n * d.dot(n)).normalized()
            card(m, c + n * 0.03 - d * 0.18, d + n * 0.12, n.cross(d), rng.uniform(0.45, 0.62), 0.5, "ivy", mulc(leafc(rng.choice(["ivy", "gloom"]), rng), rng.uniform(0.9, 1.15)), normal=(n + UP * 0.4), segs=1, ao_tip=0.85)
        for k in range(6):
            o = flat(k * 1.05)
            mat(o * 0.36 + UP * 0.03, o, 0.6)
    return m


# ================================================================ wet ground

def gen_cattail(rng, v):
    """1 a stand, 2 sparse, one snapped, 3 burst into grey wool."""
    m = M()
    n = [6, 3, 5][v % 3]
    for k in range([15, 9, 12][v % 3]):
        o = flat(k * 2.4)
        s = rng.uniform(1.1, 1.75)
        bl(m, o * rng.uniform(0.04, 0.32) - UP * 0.05, UP + o * rng.uniform(0.08, 0.22) + WIND * 0.08, s, 0.1, "strap", shade(rng, "#48644c"), shade(rng, "#84a070"), rng.uniform(0.2, 0.9), 3, 0.3)
    blades(m, rng, (0, 0, 0), 5, 0.95, tone=("gloom", "reed"), spread=0.22, wide=0.6)
    for k in range(n):
        p, d = stalk(m, rng, flat(k * 2.4 + 1) * rng.uniform(0.05, 0.3) - UP * 0.05, rng.uniform(1.3, 1.85), "#7c9068", 0.009, 0.08)
        q = p[-1]
        if v == 1 and k == 2:
            q = p[-2] + flat(1.0) * 0.45 - UP * 0.1
            tube(m, [p[-2], q], [0.007, 0.006], "detail", sides=3, colfn=plain("#74805c"))
            d = (q - p[-2]).normalized()
        wool = v == 2 and k % 2 == 0
        tube(m, [q, q + d * 0.02, q + d * 0.17, q + d * 0.2], [0.008, 0.028, 0.026, 0.008], "detail", sides=6, colfn=plain("#4a3a32"))
        if wool:
            for j in range(5):
                ball(m, q + d * rng.uniform(0.02, 0.16) + flat(j * 2.4) * 0.022, rng.uniform(0.025, 0.04), shade(rng, "#a49c8c"), sub=0, top=C("#c4bcac"))
        tube(m, [q + d * 0.19, q + d * 0.3], [0.005, 0.002], "detail", sides=3, colfn=plain("#948c70"))
    return m


def gen_bogcotton(rng, v):
    """White tufts over the bog like small ghosts. 1 a few, 2 many, 3 blown to one side."""
    m = M()
    blades(m, rng, (0, 0, 0), [5, 7, 6][v % 3], 0.4, tone=("sage", "grass"), spread=0.16, wide=0.7, lean=0.15 + 0.4 * (v == 2))
    for k in range([5, 10, 7][v % 3]):
        p, d = stalk(m, rng, flat(k * 2.4) * rng.uniform(0.04, 0.28 + 0.1 * (v == 1)) - UP * 0.03, rng.uniform(0.35, 0.62), "#5c6c4c", 0.004, 0.15 + 0.35 * (v == 2))
        c = p[-1]
        for j in range(3):  # wisps of wool, hanging and drawn out by the wind
            o = flat(j * 2.1 + k)
            t = WIND * 0.35 - UP
            card(m, c + UP * 0.03 + o * 0.006, t, o.cross(t), rng.uniform(0.085, 0.12), 0.095, "pine", shade(rng, "#c8ccc4"), normal=UP * 0.8 + o * 0.4, segs=1, ao_tip=1.0)
        tuber(m, c + UP * 0.028, [(0, 0), (0.02, -0.012), (0.028, -0.04), (0.012, -0.075), (0, -0.085)][::-1], "#a4a89e", "#c0c4bc", n=6, axis=UP - WIND * 0.35, bump=0.12)
    return m


def gen_duckweed(rng, v):
    """A green skin on still water (z = 0 is the water). 1 a broken sheet, 2 small rafts and two lily pads."""
    m = M()
    sd = Vector((rng.uniform(0, 50), rng.uniform(0, 50), 0))

    def raft(at, r, n=14):
        c, base = Vector(at), shade(rng, "#465e3a")
        rim = [c + flat(k * math.tau / n) * r * (1 + 0.55 * noise.noise(flat(k * math.tau / n) * 1.6 + sd + c)) for k in range(n)]
        mid = [c + (p - c) * 0.55 + UP * 0.004 for p in rim]
        ids, idm, i0 = [m.v(p) for p in rim], [m.v(p) for p in mid], m.v(c + UP * 0.004)
        uv = lambda p: (p.x * 2.2, p.y * 2.2)  # noqa: E731
        tone = lambda p, k: mulc(base, k * (1 + 0.5 * noise.noise(p * 6 + sd)))  # noqa: E731
        for k in range(n):
            j = (k + 1) % n
            m.face((i0, idm[k], idm[j]), (uv(c), uv(mid[k]), uv(mid[j])), (tone(c, 1), tone(mid[k], 1), tone(mid[j], 1)), "detail", [UP] * 3)
            m.face((idm[k], ids[k], ids[j], idm[j]), (uv(mid[k]), uv(rim[k]), uv(rim[j]), uv(mid[j])), (tone(mid[k], 1), tone(rim[k], 0.8), tone(rim[j], 0.8), tone(mid[j], 1)), "detail", [UP] * 4)
        return rim

    def crumbs(at, r, n):  # single leaves round the rafts
        for _ in range(n * 3):
            q = Vector(at) + flat(rng.uniform(0, 6.28)) * r * rng.uniform(0.25, 1.35) + UP * rng.uniform(0.006, 0.01)
            t = flat(rng.uniform(0, 6))
            s = rng.uniform(0.16, 0.28)
            card(m, q, t, UP.cross(t), s, s, "clover", leafc("hedge", rng), normal=UP, segs=1)
    if v == 0:
        for at, r in (((0, 0, 0.006), 0.75), ((0.95, 0.35, 0.004), 0.42), ((-0.8, 0.55, 0.005), 0.36), ((-0.55, -0.75, 0.003), 0.28)):
            raft(at, r, 22)
            crumbs(at, r, 9)
    else:
        for k in range(6):
            at, r = flat(k * 2.4) * 0.3 * math.sqrt(k + 0.5) + UP * (0.003 + 0.0008 * k), rng.uniform(0.13, 0.27)
            raft(at, r, 14)
            crumbs(at, r, 4)
        for at, r in (((0.35, -0.42, 0.012), 0.19), ((-0.2, 0.62, 0.012), 0.15)):
            c, a0 = Vector(at), rng.uniform(0, 6)
            pts = [c + flat(a0 + 0.2 + i * (math.tau - 0.4) / 11) * r + UP * 0.006 for i in range(12)]
            i0, ids = m.v(c), [m.v(p) for p in pts]
            for i in range(11):
                m.face((i0, ids[i], ids[i + 1]), ((0, 0), (0.1, 0), (0.1, 0.1)), (C("#4c6844"), C("#34503a"), C("#34503a")), "detail", [UP] * 3)
    return m


def gen_mosspad(rng, v):
    """Cushions of moss. 1 one round, 2 several grown together, 3 a flat sheet with seed stalks."""
    m = M()

    def pad(at, r, h):
        at = Vector(at)
        sd = Vector((rng.uniform(0, 50), rng.uniform(0, 50), 0))
        lo, hi = GREEN("#24341f"), GREEN(rng.choice(["#4a6636", "#445e38", "#52683e"]))
        n, rows, prev = 11, [], None
        for f, z in ((1.0, -0.03), (0.94, 0.35), (0.68, 0.8), (0.32, 1.0)):
            rows.append([at + flat(k * math.tau / n) * r * f * (1 + 0.3 * noise.noise(flat(k * math.tau / n) * 1.3 + sd)) + UP * h * (z + 0.25 * noise.noise(flat(k * math.tau / n) * f * 2.4 + sd) * (z > 0)) for k in range(n)])
        top = at + UP * h * 1.04
        cen = at - UP * r * 0.4
        nr = lambda p: ((p - cen) + UP * r * 0.3).normalized()  # noqa: E731
        uv = lambda p: (p.x * 3, p.y * 3)  # noqa: E731
        cl = lambda p: mixc(lo, hi, smooth01((p.z - at.z) / h * 0.9 + 0.5 * noise.noise(p * 9 + sd)))  # noqa: E731
        for a, b in zip(rows, rows[1:]):
            for k in range(n):
                q = [a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]]
                m.face([m.v(p) for p in q], [uv(p) for p in q], [cl(p) for p in q], "detail", [nr(p) for p in q])
        for k in range(n):
            q = [rows[-1][k], rows[-1][(k + 1) % n], top]
            m.face([m.v(p) for p in q], [uv(p) for p in q], [cl(p) for p in q], "detail", [nr(p) for p in q])
        for k in range(int(14 + r * 60)):  # a rough, leafy skin
            a, f = k * 2.4, math.sqrt(rng.uniform(0.05, 1.0))
            z = h * (1 - f ** 2.4)
            p, o = at + flat(a) * r * f * 0.96 + UP * z, flat(a)
            s = rng.uniform(0.07, 0.12)
            card(m, p - UP * 0.02, o * f * 0.8 + UP * 0.7 + rand_unit(rng) * 0.4, rand_unit(rng), s, s * 1.2, "pine", mulc(hi, rng.uniform(1.4, 2.0)), normal=(o * f * 0.7 + UP), segs=1, ao_tip=0.7)
    if v == 0:
        pad((0, 0, 0), 0.3, 0.2)
    elif v == 1:
        for at, r, h in (((0, 0, 0), 0.26, 0.17), ((0.32, 0.1, 0), 0.19, 0.12), ((-0.2, 0.27, 0), 0.17, 0.1), ((0.14, -0.27, 0), 0.13, 0.08)):
            pad(at, r, h)
    else:
        pad((0, 0, 0), 0.42, 0.08)
        pad((0.42, 0.22, 0), 0.24, 0.07)
        for k in range(12):
            q = flat(k * 2.4) * rng.uniform(0.05, 0.36)
            p, d = stalk(m, rng, q + UP * 0.05, rng.uniform(0.06, 0.1), "#7c5a48", 0.002, 0.2, segs=1)
            ball(m, p[-1], 0.008, C("#6c4c3c"), sub=0, squash=1.6)
    return m


# ================================================================ fungi

def cap(m, rng, b, h, r, top, edge, gill="#5c5548", foot="#78705f", kind="dome", n=10, bend=0.12, glow=None):
    """A mushroom. kind: dome, flat, bell, funnel."""
    b = Vector(b)
    o = flat(rng.uniform(0, 6))
    pts = [b - UP * 0.03, b + UP * h * 0.5 + o * h * bend * 0.6, b + UP * h + o * h * bend]
    k = {"dome": 0.2, "flat": 0.17, "bell": 0.13, "funnel": 0.22}[kind]
    tube(m, pts, [r * k * 1.35, r * k * 0.95, r * k], "detail", sides=6, colfn=grade(mulc(C(foot), 0.6), foot))
    c, ax = pts[-1], (UP + o * bend * 1.6).normalized()
    up = {"dome": [(1.0, 0.0), (0.9, 0.26), (0.55, 0.52), (0, 0.64)], "flat": [(1.0, 0.0), (0.92, 0.12), (0.4, 0.22), (0, 0.3)],
          "bell": [(1.0, -0.35), (0.82, 0.15), (0.45, 0.75), (0, 1.05)], "funnel": [(1.0, 0.32), (0.94, 0.36), (0.45, 0.12), (0, 0.0)]}[kind]
    down = {"dome": [(0.12, 0.02), (0.6, 0.0), (1.0, 0.0)], "flat": [(0.12, -0.04), (0.6, -0.02), (1.0, 0.0)], "bell": [(0.12, 0.1), (0.6, -0.05), (1.0, -0.35)], "funnel": [(0.14, -0.3), (0.5, 0.0), (1.0, 0.32)]}[kind]
    tuber(m, c, [(x * r, z * r) for x, z in down], mulc(C(gill), 0.7), gill, n=n, axis=ax, bump=0.0, mat=glow or "detail")
    tuber(m, c, [(x * r, z * r) for x, z in up], edge if kind != "funnel" else top, top if kind != "funnel" else edge, n=n, axis=ax, bump=0.07)
    return c, ax


def gen_inkcap(rng, v):
    """1 a tall one with its young, 2 a crowded troop, 3 melting: black and dripping."""
    m = M()
    if v == 0:
        for b, h, r in (((0, 0, 0), 0.26, 0.045), ((0.1, -0.07, 0), 0.15, 0.036), ((-0.08, -0.05, 0), 0.1, 0.03)):
            ink(m, rng, b, h, r)
    elif v == 1:
        for k in range(8):
            ink(m, rng, flat(k * 2.4) * 0.055 * math.sqrt(k), rng.uniform(0.1, 0.2), rng.uniform(0.026, 0.036))
    else:
        for k in range(4):
            c, ax = cap(m, rng, flat(k * 1.8) * 0.09 * (k > 0), rng.uniform(0.15, 0.24), rng.uniform(0.05, 0.065), "#5e5a52", "#141216", "#100e12", "#7c786c", "bell", 9, 0.2)
            for j in range(3):  # drops of ink
                o = flat(j * 2.1 + k)
                tube(m, [c + o * 0.05 - UP * 0.015, c + o * 0.052 - UP * rng.uniform(0.045, 0.075)], [0.006, 0.003], "gloss_wet", sides=3, colfn=plain("#18161a"))
        P.disc(m, (0, 0, 0.002), 0.13, C("#2c2a2a"), seed=3.0)
    weeds(m, rng, 3, (0.14, 0.14), (0.16, 0.26))
    return m


def gen_fairyring(rng, v):
    """1 a whole ring, 2.4 m, the grass darker in it, 2 an open one; somebody has set out a saucer of milk."""
    m = M()
    R_, n, gap = [(1.15, 23, 0.0), (0.95, 15, 1.5)][v % 2]
    for k in range(n):
        a = -1.57 + gap / 2 + (math.tau - gap) * (k + rng.uniform(0.1, 0.9)) / n
        p = flat(a) * R_ * rng.uniform(0.93, 1.07)
        h = rng.uniform(0.07, 0.17)
        cap(m, rng, p, h, h * rng.uniform(0.38, 0.5), "#8c8472", "#564e42", kind=("dome", "flat")[k % 3 == 0], n=6)
    for k in range(int(n * 0.9)):
        a = -1.57 + gap / 2 + (math.tau - gap) * k / (n * 0.9)
        blades(m, rng, flat(a) * R_ * rng.uniform(0.8, 1.15), 1, rng.uniform(0.22, 0.36), tone=("gloom", "deep"), spread=0.02)
    if v:
        tuber(m, (0.05, -0.1, 0.0), [(0.05, 0), (0.1, 0.02), (0.13, 0.045), (0.122, 0.045), (0.1, 0.03)], "#6c6256", "#948a7a", n=12, bump=0.02)
        tuber(m, (0.05, -0.1, 0.03), [(0.108, 0), (0, 0.001)], "#a0a094", "#a8a89c", n=12, mat="gloss_wet", bump=0)
    return m


def gen_toadstool(rng, v):
    """Dull ones: 1 umber domes, 2 flat slate caps in a tuft, 3 dull red with grey warts, 4 grey funnels."""
    m = M()
    top, edge, kind, items = [("#544638", "#30271f", "dome", [(0.18, 0.1), (0.12, 0.075), (0.08, 0.05)]), ("#48535a", "#2c343a", "flat", [(0.2, 0.09), (0.16, 0.08), (0.12, 0.07), (0.14, 0.06), (0.09, 0.05)]),
                              ("#42211d", "#241413", "dome", [(0.2, 0.11), (0.1, 0.055)]), ("#6a6656", "#48453a", "funnel", [(0.13, 0.11), (0.1, 0.085), (0.07, 0.06), (0.06, 0.05)])][v % 4]
    for k, (h, r) in enumerate(items):
        c, ax = cap(m, rng, flat(k * 2.4) * 0.075 * math.sqrt(k) * (1.6 if kind != "flat" else 1), h, r, top, edge, kind=kind, n=11, bend=0.15 if kind != "flat" else 0.3)
        if v == 2:
            for j in range(8):
                t = 0.2 + 0.09 * j
                ball(m, c + flat(j * 2.4) * r * t + UP * r * 0.64 * (1 - t ** 2.2), r * rng.uniform(0.06, 0.1), C("#7c7464"), sub=0, squash=0.6)
    weeds(m, rng, 3, (0.16, 0.16), (0.16, 0.28))
    return m


def gen_puffball(rng, v):
    """1 a giant like a lost skull, 2 a family, 3 burst: brown, torn open, dust."""
    m = M()

    def puff(at, r, lo="#5a564a", hi="#96917f", torn=False):
        prof = [(r * 0.45, -r * 0.15), (r * 0.9, r * 0.3), (r, r * 0.7), (r * 0.92, r * 1.08), (r * 0.7, r * 1.36), (r * 0.36, r * 1.53)]
        tuber(m, at, prof + ([] if torn else [(0, r * 1.56)]), lo, hi, n=14, bump=0.045, axis=UP + rand_unit(rng) * 0.15)
        if torn:
            for j in range(6):
                o = flat(j * 1.05)
                bl(m, Vector(at) + o * r * 0.34 + UP * r * 1.45, o * 0.7 + UP, r * 0.3, r * 0.42, "petal", hi, lo, 1.3, 1)
            tuber(m, Vector(at) + UP * r * 1.3, [(r * 0.45, 0), (0, 0.004)], "#2c2620", "#3c342c", n=8, bump=0)
    if v == 0:
        puff((0, 0, 0), 0.21)
        puff((0.27, -0.14, 0), 0.06)
    elif v == 1:
        for k, r in enumerate((0.1, 0.075, 0.06, 0.05, 0.04)):
            puff(flat(k * 2.4) * 0.11 * math.sqrt(k), r)
    else:
        puff((0, 0, 0), 0.13, "#3c332a", "#66594a", True)
        puff((0.2, 0.05, 0), 0.08, "#3c332a", "#66594a", True)
        puff((-0.1, -0.17, 0), 0.05)
    weeds(m, rng, 4, (0.25, 0.25), (0.16, 0.3))
    return m


def bracket(m, at, out, r, col, edge, thick=0.28):
    """Bracket fungus: a half-round shelf, pale rim, dark below."""
    at, out = Vector(at), Vector(out).normalized()
    side = UP.cross(out).normalized()
    n = 7
    ring_ = lambda k_, z: [at + (out * math.sin(math.pi * k / n) * k_ + side * math.cos(math.pi * k / n) * k_ * 1.1) * r + UP * r * z for k in range(n + 1)]  # noqa: E731
    rows = [([at + UP * r * thick * 1.5] * (n + 1), mulc(C(col), 0.55)), (ring_(0.6, thick), C(col)), (ring_(1.0, 0.04), C(edge)), (ring_(0.93, -0.05), mulc(C(edge), 0.8)), ([at - UP * r * 0.3] * (n + 1), C("#4c443a"))]
    for i, ((a, ca), (b, cb)) in enumerate(zip(rows, rows[1:])):
        for k in range(n):
            q = [a[k], b[k], b[k + 1], a[k + 1]]
            cc = [ca, cb, cb, ca]
            if i in (0, 3):
                q, cc = (q[1:] if i == 0 else [q[0], q[1], q[3]]), (cc[1:] if i == 0 else [ca, cb, ca])
            nn = (UP * (1, 1, 0.2, -1)[i] + out * (0.4, 0.5, 1, 0.2)[i]).normalized()
            if (q[1] - q[0]).cross(q[2] - q[0]).dot(nn) < 0:
                q, cc = q[::-1], cc[::-1]
            m.face([m.v(p) for p in q], [(p.x * 3, p.y * 3) for p in q], cc, "detail", [nn] * len(q))


def gen_bracketlog(rng, v):
    """A rotting log full of shelves. 1 lying, 2 a leaning stub."""
    m = M()
    col, edge = [("#6c5e50", "#847c6a"), ("#444a50", "#7c807c")][v % 2]
    if v == 0:
        pts = [Vector((-0.95 + 0.38 * k, 0.05 * math.sin(k * 1.4), 0.15 + 0.02 * math.sin(k * 2.0))) for k in range(6)]
    else:
        pts = [Vector((0.05 * k * k * 0.35, 0.02 * math.sin(k * 2), -0.15 + 0.24 * k)) for k in range(6)]
    tube(m, pts, taper(6, 0.2, 0.16), "bark_dead", sides=9, colfn=bark_col(rng, "#c0b8ac", moss=0.75, moss_col="#5c7848", height=1.5), rfn=lambda i, th: 1 + 0.1 * math.sin(th * 3 + i), cap0="broken" if v == 0 else None, cap1="broken", rng=rng)
    for k in range([12, 9][v % 2]):
        p, d = point_on(pts, 0.08 + 0.84 * (k + rng.uniform(0, 0.8)) / 12 if v == 0 else 0.25 + 0.7 * k / 9)
        o = Vector((0, -1 if k % 4 else 1, 0)) if v == 0 else flat(-1.57 + math.sin(k * 2.2) * 1.1)
        z = rng.uniform(-0.03, 0.12) if v == 0 else 0
        bracket(m, p + o * math.sqrt(max(0.001, 0.17 ** 2 - z * z)) * 0.93 + UP * z, o, rng.uniform(0.07, 0.15), col, edge)
    if v == 0:
        tube(m, [pts[3], pts[3] + Vector((0.12, 0.1, 0.2)), pts[3] + Vector((0.3, 0.14, 0.36))], [0.06, 0.045, 0.025], "bark_dead", sides=6, colfn=plain("#a8a094"), cap1="broken", rng=rng)
    weeds(m, rng, 6, (0.9 if v == 0 else 0.35, 0.3), (0.2, 0.4))
    return m


def gen_ghostcap(rng, v):
    """Pale, thin, a breath of light under the caps. 1 three together, 2 a crowded tuft, 3 tall single ones, bowed."""
    m = M()
    items = [[(0.2, 0.055), (0.15, 0.045), (0.1, 0.032)], [(rng.uniform(0.09, 0.2), rng.uniform(0.024, 0.042)) for _ in range(7)], [(0.34, 0.05), (0.27, 0.042), (0.16, 0.028)]][v % 3]
    for k, (h, r) in enumerate(items):
        cap(m, rng, flat(k * 2.4) * [0.09, 0.05, 0.14][v % 3] * math.sqrt(k), h, r, "#8c968c", "#525c54", "#b0c0ac", "#747c70", "bell", 9, [0.12, 0.3, 0.32][v % 3], glow="glow_wisp")
    weeds(m, rng, 3, (0.15, 0.15), (0.16, 0.28))
    return m


CROPS = [("pumpkin", gen_pumpkin, 8), ("pumpkinrow", gen_pumpkinrow, 4), ("giantpumpkin", gen_giantpumpkin, 3), ("pumpkinvine", gen_pumpkinvine, 3), ("pumpkinrot", gen_pumpkinrot, 2),
         ("barley", gen_barley, 6), ("cabbagerow", gen_cabbagerow, 4), ("cabbagehead", gen_cabbagehead, 3), ("turniprow", gen_turniprow, 3), ("beetrow", gen_beetrow, 2),
         ("beanpoles", gen_beanpoles, 3), ("hopyard", gen_hopyard, 3), ("cornstalks", gen_cornstalks, 4), ("cornrow", gen_cornrow, 3), ("stook", gen_stook, 3), ("hayrick", gen_hayrick, 3),
         ("furrow", gen_furrow, 3), ("deadcrop", gen_deadcrop, 3)]
WILD = [("foggrass", gen_foggrass, 5), ("foggrass_tall", gen_foggrass_tall, 5), ("sedge", gen_sedge, 3), ("nettlebed", gen_nettlebed, 4), ("dockweed", gen_dockweed, 3), ("thistle", gen_thistle, 4),
        ("burdock", gen_burdock, 2), ("cowparsley", gen_cowparsley, 4), ("bracken", gen_bracken, 4), ("foxglove", gen_foxglove, 3), ("darkpoppy", gen_darkpoppy, 3), ("paleaster", gen_paleaster, 3),
        ("fieldblue", gen_fieldblue, 3), ("bindweed", gen_bindweed, 3), ("ivycreep", gen_ivycreep, 3), ("cattail", gen_cattail, 3), ("bogcotton", gen_bogcotton, 3), ("duckweed", gen_duckweed, 2),
        ("mosspad", gen_mosspad, 3), ("inkcap", gen_inkcap, 3), ("fairyring", gen_fairyring, 2), ("toadstool", gen_toadstool, 4), ("puffball", gen_puffball, 3), ("bracketlog", gen_bracketlog, 2),
        ("ghostcap", gen_ghostcap, 3)]
SETS = [(*s, "crop") for s in CROPS] + [(*s, "plant") for s in WILD]
if __name__ == "__main__":
    if "textures" in sys.argv:
        W.save_png(os.path.join(P.TEX, "sheaf_stalks.png"), P.T.to_image_array(paint_stalks()))
    P.run(SETS)

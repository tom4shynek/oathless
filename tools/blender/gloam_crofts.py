"""Crofts of the Gloamfields: abandoned farmhouses, barns, sheds, the hop kiln and the mills.
  tools/blender/blend.sh tools/blender/gloam_crofts.py [only=croft_house,postmill]
-> assets/source_models/gloam (see gloam.py, docs/gloam/GLOAM_PLAN.md). Fronts face -Y.

How a building is put together: a `Roof` is only its shape (ridge along X, sagging, hipped, uneven eaves); `thatch`, `slate` or
`shakes` cover it and leave the holes of `gone(x, y)` open, `rafters` stand in them; walls (`Wall`) rise to `Roof.under`. Walls are
hollow boxes with real thickness, their openings go right through; stones are laid on them one by one (`faced`), ruins are built
of whole blocks (`blocks`). Everything stands in its own frame first and is put in place with `put`.
HOW THE WATER MILL JOINS: mill_house_01 has its wheel at the right gable, axle along X; the water comes from +Y in a wooden trough.
mill_race_01 (trough on trestles, 5 m along Y, water at z = RACE) stands with its middle at (mill x + RACE_X, mill y + 5.6 + 5 k); mill_race_02
(stone leat with a sluice, 5 m along Y, water at z = 0.35) feeds it from uphill or takes the water away. mill_sail_01 lies on the ground."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gloam as P  # noqa: E402
from forest_finds import into  # noqa: E402
from gloam import *  # noqa: E402,F403
from gloam import C, GREEN, WIND, math, noise  # noqa: E402,F401

V = Vector
lathe = P.I.lathe
WOODS, BLACK, PALEWOOD, CHAR = "#a5a09a", "#74716d", "#c4beb5", "#383533"
DAUB, STONE, STRAW_, SLATE = "#bfb9ab", "#dcd8cc", "#c6c6bc", "#b4babf"
DIM = (0.035, 0.033, 0.03)
MOSS = GREEN("#5c7a42")
GREENS = ("grass", "gloom", "hedge", "sage")


def nz(x, y=0.0, z=0.0):
    return noise.noise(V((x, y, z)))


def ss(a, b, x):
    return smooth01((x - a) / (b - a))


def put(m, s, x=0.0, y=0.0, z=0.0, yaw=0.0, r=None):
    into(m, s, (x, y, z), r or rot(z=yaw))


def warp(m, k0, f):
    """Everything since vertex k0 goes through f(point) -> point: nothing here was built, or has stayed, straight."""
    for i in range(k0, len(m.verts)):
        m.verts[i] = V(f(m.verts[i]))


def lean(m, k0, dx, dy=0.0, z0=0.3):
    warp(m, k0, lambda p: (p.x + dx * max(0, p.z - z0), p.y + dy * max(0, p.z - z0), p.z))


# ================================================================ faces and sticks

def quad(m, p, mat, cols, out, uv=None, nrm=None):
    """A face turned towards `out`; points that fall together are left out."""
    keep = [k for k in range(len(p)) if (p[k] - p[k - 1]).length > 1e-4]
    if len(keep) < 3:
        return
    if not isinstance(cols, list):
        cols = [cols] * len(p)
    uv = uv or [(q.x / 1.5, q.z / 1.5) for q in p]
    p, cols, uv, nrm = [p[k] for k in keep], [cols[k] for k in keep], [uv[k] for k in keep], [nrm[k] for k in keep] if nrm else None
    n = (p[1] - p[0]).cross(p[2] - p[0]) if len(p) == 3 else (p[2] - p[0]).cross(p[3] - p[1])
    if n.length < 1e-9:
        return
    n.normalize()
    if n.dot(V(out)) < 0:
        p, cols, uv, n, nrm = p[::-1], cols[::-1], uv[::-1], -n, nrm[::-1] if nrm else None
    m.face([m.v(q) for q in p], uv, cols, mat, nrm or [n] * len(p))


def wood(rng, tint=WOODS, k=1.0, damp=0.6):
    """Rain-dark timber: blotched, black and green at the foot."""
    c, sd, g = mulc(C(tint), rng.uniform(0.74, 1.06) * k), rng.uniform(0, 90), mulc(MOSS, 0.7)

    def f(co, *_):
        q = mulc(c, 0.9 + 0.35 * nz(co.x * 1.6 + sd, co.y * 1.6, co.z * 1.1))
        return mixc(mulc(q, 0.55 + 0.45 * ss(-0.2, 0.9, co.z)), g, damp * ss(0.55, -0.1, co.z + 0.3 * nz(co.x * 2 + sd, co.y * 2, 0)))
    return f


def beam(m, rng, pts, w=0.18, h=None, up=UP, tint=BLACK, col=None, taper_=1.0, ends=True, jag=0.0, mat="planks"):
    """Hewn timber along a line of points, w wide and h thick (along `up`). jag = it ends in splinters."""
    pts = [V(p) for p in pts]
    h, f = h or w, col or wood(rng, tint)
    n = len(pts)
    rows, u0, v0, run = [], rng.randrange(5) * 0.2, rng.random(), 0.0
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        s = V(up).cross(d)
        s = (s if s.length > 0.05 else d.orthogonal()).normalized()
        q = d.cross(s)
        k = 1 + (taper_ - 1) * i / (n - 1)
        if i:
            run += (p - pts[i - 1]).length
        rows.append(([p + (s * a * w + q * b * h) * 0.5 * k + (d * jag * (a - 0.4 * b) if jag and i == n - 1 else d * 0) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], s, q, run))
    for (r0, s, q, l0), (r1, _, _, l1) in zip(rows, rows[1:]):
        for k, o in enumerate((-q, s, q, -s)):
            p = [r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]]
            wd = (w if k % 2 == 0 else h) / 1.4
            uv = [(u0 + 0.02, v0 + l0 / 2), (u0 + 0.02 + wd, v0 + l0 / 2), (u0 + 0.02 + wd, v0 + l1 / 2), (u0 + 0.02, v0 + l1 / 2)]
            quad(m, p, mat, [f(x) for x in p], o, uv)
    if ends:
        for r, d in ((rows[0][0], pts[0] - pts[1]), (rows[-1][0], pts[-1] - pts[-2])):
            quad(m, r, mat, [mulc(f(x), 1.15) for x in r], d, [(u0, 0), (u0 + 0.1, 0), (u0 + 0.1, 0.1), (u0, 0.1)])


def stick(m, rng, a, b, w=0.18, h=None, sag=0.0, **k):
    """One timber from a to b, hanging through a little."""
    a, b = V(a), V(b)
    beam(m, rng, [a, (a + b) / 2 - UP * sag, b] if sag else [a, b], w, h, **k)


def board(m, rng, a, b, w=0.22, t=0.035, out=UP, tint=WOODS, col=None, jag=0.0, back=True):
    """A board lying flat, its face towards `out`."""
    a, b, o = V(a), V(b), V(out).normalized()
    d = (b - a).normalized()
    s = o.cross(d).normalized() * w / 2
    f, u0, v0, ln = col or wood(rng, tint), rng.randrange(5) * 0.2, rng.random(), (b - a).length
    j0, j1 = (d * rng.uniform(-jag, jag) for _ in (0, 1))
    top = [a - s + o * t, a + s + o * t, b + s + j0 + o * t, b - s + j1 + o * t]
    low = [p - o * t * 2 for p in top]
    uv = [(u0 + 0.01, v0), (u0 + 0.19, v0), (u0 + 0.19, v0 + ln / 2), (u0 + 0.01, v0 + ln / 2)]
    cc = [f(p) for p in top]
    quad(m, top, "planks", cc, o, uv)
    if back:
        quad(m, low, "planks", [mulc(c, 0.7) for c in cc], -o, uv)
    for i, e in ((0, -d), (1, s), (2, d), (3, -s)):
        j = (i + 1) % 4
        quad(m, [top[i], top[j], low[j], low[i]], "planks", [mulc(c, 0.7) for c in (cc[i], cc[j], cc[j], cc[i])], e, [(u0, v0), (u0 + 0.05, v0), (u0 + 0.05, v0 + 0.1), (u0, v0 + 0.1)] if i in (0, 2) else [(u0, v0), (u0, v0 + ln / 2), (u0 + 0.03, v0 + ln / 2), (u0 + 0.03, v0)])


def pole(m, rng, a, b, r=0.05, tint=WOODS, sides=5, segs=2, sag=0.04, thin=0.8, col=None):
    a, b = V(a), V(b)
    f, w = col or wood(rng, tint), rand_unit(rng) * sag
    pts = [a.lerp(b, k / segs) + w * math.sin(math.pi * k / segs) for k in range(segs + 1)]
    tube(m, pts, taper(segs + 1, r, r * thin), "planks", sides=sides, tex_w=9, tex_h=2, colfn=lambda t, th, co: f(co), cap0="flat", cap1="flat", cap_mat="planks")


# ================================================================ stone

def stone_tint(rng, base=STONE, moss=0.4):
    c, sd = mulc(C(base), rng.uniform(0.66, 1.08)), rng.uniform(0, 90)
    c = mixc(c, mulc(C("#b7a48c"), 0.9), rng.uniform(0, 0.45))

    def f(co, up=0.0):
        q = mulc(c, 0.5 + 0.5 * ss(-0.2, 1.1, co.z))
        return mixc(q, MOSS, moss * max(up * ss(-0.3, 0.4, nz(co.x + sd, co.y, co.z)), 0.8 * ss(0.7, 0.0, co.z + 0.5 * nz(co.x * 1.5, co.y * 1.5, sd))))
    return f


def stone(m, rng, c, half, yaw=0.0, r=None, ch=0.045, moss=0.45, jit=0.02, base=STONE, bottom=False, mat="granite"):
    """One laid stone: a rough block with worn front and back edges (26 triangles)."""
    c, q, f = V(c), r or rot(z=yaw), stone_tint(rng, base, moss)
    x, y, z = half
    ch = min(ch, x * 0.4, y * 0.4, z * 0.4)
    rings = []
    for yy, k in ((-y, ch), (-y + ch, 0), (y - ch, 0), (y, ch)):
        rings.append([c + q @ (V((sx * (x - k), yy, sz * (z - k))) + rand_unit(rng) * jit) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    u, w = rng.random(), rng.random()
    uvf = lambda p: (lambda l: [(u + (l.x + l.y) / 1.4, w + (l.z + l.y * 0.7) / 1.4)])(q.transposed() @ (p - c))[0]  # noqa: E731
    top = q @ UP
    for g, o in ((rings[0], V((0, -1, 0))), (rings[3], V((0, 1, 0)))):
        quad(m, g, mat, [f(p, 0.15) for p in g], q @ o, [uvf(p) for p in g])
    for a, b in zip(rings, rings[1:]):
        for k, o in enumerate((V((0, 0, -1)), V((1, 0, 0)), V((0, 0, 1)), V((-1, 0, 0)))):
            if k == 0 and not bottom:
                continue
            p = [a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]]
            quad(m, p, mat, [f(x_, max(0, (q @ o).z)) if k == 2 else mulc(f(x_), 0.8) for x_ in p], q @ o, [uvf(p_) for p_ in p])
    return top


def heap(m, rng, n, cx, cy, sx, sy, s=0.2, moss=0.7, h=0.0):
    """Fallen stones; h > 0 piles them up in the middle."""
    for _ in range(n):
        k = rng.uniform(0.6, 1.3) * s
        x, y = rng.gauss(0, 0.5), rng.gauss(0, 0.5)
        stone(m, rng, (cx + x * sx, cy + y * sy, k * 0.35 + h * max(0, 1 - math.hypot(x, y)) * rng.random()), (k * 1.3, k * 0.9, k * 0.7), 0, rot(rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), rng.uniform(0, 3.1)), moss=moss, bottom=h > 0)


# ================================================================ walls

class Wall:
    """A wall from a to b (its outer face; outside is on the right hand when walking from a to b). holes = [(x0, x1, z0, z1)] in
    metres along it. top = height or function of x."""

    def __init__(self, a, b, top, thick=0.4, holes=(), bulge=0.05, seed=0.0, marks=()):
        self.a, self.b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
        self.d = (self.b - self.a)
        self.len = self.d.length
        self.d.normalize()
        self.n = V((self.d.y, -self.d.x, 0))
        self.top = top if callable(top) else lambda x: top
        self.thick, self.holes, self.bulge, self.sd, self.marks = thick, list(holes), bulge, seed, marks
        self.yaw = math.atan2(self.d.y, self.d.x)

    def at(self, x, z, out=0.0):
        k = self.bulge * nz(x * 0.55 + self.sd, z * 0.6, self.sd) * ss(-0.05, 0.25, x) * ss(self.len + 0.05, self.len - 0.25, x)
        return self.a + self.d * x + self.n * (out + k) + UP * z

    def open(self, x, z):
        return any(h[0] < x < h[1] and h[2] < z < h[3] for h in self.holes)


def shell(m, rng, w, mat="plaster", tint=DAUB, inner=0.16, z0=-0.25, uv=2.6, step=0.95, ends=False, col=None, innermat=None, stain=0.5):
    """The wall itself: outer and inner face, reveals of the openings, its top. The inside is dark."""
    eps, c, sd = 1e-4, C(tint), rng.uniform(0, 90)
    cx, cz = {0.0, w.len, *w.marks}, {z0, max(0.35, z0 + 0.4)}
    for h in w.holes:
        cx.update(h[:2])
        cz.update(z for z in h[2:] if z > z0)
    hi = max(w.top(w.len * k / 24) for k in range(25))
    cz.add(hi)

    def fill(s, st):
        s = sorted(s)
        out = [s[0]]
        for a, b in zip(s, s[1:]):
            n = max(1, round((b - a) / st))
            out += [a + (b - a) * k / n for k in range(1, n + 1)]
        return out
    xs, zs = fill(cx, step), fill(cz, step)
    g = [[min(z, w.top(x)) for z in zs] for x in xs]

    def outer(co, z, top):
        k = (0.52 + 0.48 * ss(-0.1, 0.9, z)) * (0.6 + 0.4 * ss(0.0, 0.7, top - z)) * (0.92 + 0.3 * nz(co.x * 0.8 + sd, co.y * 0.8, z * 0.8))
        return mixc(mulc(c, k), MOSS, stain * ss(0.8, 0.0, z + 0.6 * nz(co.x + sd, co.y, z)))
    solid = lambda i, j: 0 <= i < len(xs) - 1 and 0 <= j < len(zs) - 1 and max(g[i][j + 1] - g[i][j], g[i + 1][j + 1] - g[i + 1][j]) > eps and not w.open((xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2)  # noqa: E731
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            if not solid(i, j):
                continue
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            tuv = [(xs[a] / uv + w.sd, g[a][b] / uv) for a, b in q]
            f = [w.at(xs[a], g[a][b]) for a, b in q]
            r = [w.at(xs[a], g[a][b], -w.thick) for a, b in q]
            cc = [(col or outer)(p, g[a][b], w.top(xs[a])) for p, (a, b) in zip(f, q)]
            dark = [mulc(x, inner) for x in cc]
            quad(m, f, mat, cc, w.n, tuv)
            quad(m, r, innermat or mat, dark, -w.n, tuv)
            for di, dj, e, o in ((-1, 0, (3, 0), -w.d), (1, 0, (1, 2), w.d), (0, 1, (2, 3), UP), (0, -1, (0, 1), -UP)):
                a, b = i + di, j + dj
                if solid(a, b) or j + dj < 0 or (not ends and not 0 <= a < len(xs) - 1):
                    continue
                k0, k1 = e
                quad(m, [f[k0], f[k1], r[k1], r[k0]], mat, [mulc(cc[k0], 0.75), mulc(cc[k1], 0.75), mulc(cc[k1], 0.3), mulc(cc[k0], 0.3)], o, [(0, tuv[k0][1] + tuv[k0][0]), (0, tuv[k1][1] + tuv[k1][0]), (w.thick / uv, tuv[k1][1] + tuv[k1][0]), (w.thick / uv, tuv[k0][1] + tuv[k0][0])])


def _rows(rng, w, h, wide, z0, over):
    """Courses of a wall: yields (x0, x1, z0, z1) of stones clear of the openings."""
    z, k = z0, 0
    hi = max(w.top(w.len * i / 24) for i in range(25))
    while z < hi:
        hh = h * rng.uniform(0.82, 1.2)
        cuts = sorted([(a, b) for a, b, c, d in w.holes if c < z + hh * 0.5 < d])
        spans, x = [], -over
        for a, b in cuts:
            spans.append((x, a))
            x = b
        spans.append((x, w.len + over))
        for a, b in spans:
            x = a
            while x < b - 0.02:
                ln = rng.uniform(*wide) * (1.25 if x == a and k % 2 else 1)
                if b - x - ln < wide[0] * 0.6:
                    ln = b - x
                yield x, x + ln, z, z + hh
                x += ln
        z += hh
        k += 1


def faced(m, rng, w, h=0.3, wide=(0.34, 0.72), depth=0.06, moss=0.4, base=STONE, z0=-0.12, zmax=99, mat="granite", skip=0.0):
    """Lays stones on a shell: each has its own face, tint and worn edges (8 triangles a stone)."""
    for x0, x1, a, b in list(_rows(rng, w, h, wide, z0, depth * 0.7)):
        T_ = lambda q: w.top(max(0.0, min(w.len, q)))  # noqa: E731
        for _ in range(12):  # under a slope a stone ends where the roof comes down on it
            sh_ = (x1 - x0) * 0.08
            x0, x1 = x0 + sh_ * (T_(x0) < a + 0.09), x1 - sh_ * (T_(x1) < a + 0.09)
        tl, tr = min(b, T_(x0)), min(b, T_(x1))
        if a > zmax or max(tl, tr) - a < 0.08 or x1 - x0 < 0.1 or rng.random() < skip:
            continue
        tl, tr = max(tl, a + 0.02), max(tr, a + 0.02)
        g = 0.012
        o = depth * rng.uniform(0.55, 1.25)
        i = min(0.045, (x1 - x0) * 0.2)
        j = lambda: rng.uniform(-0.014, 0.014)  # noqa: E731
        lo = [w.at(x, z, -0.01) for x, z in ((x0 + g, a + g), (x1 - g, a + g), (x1 - g, tr - g), (x0 + g, tl - g))]
        hi = [w.at(x + j(), z + j(), o + j()) for x, z in ((x0 + i, a + i), (x1 - i, a + i), (x1 - i, max(a + i, tr - i)), (x0 + i, max(a + i, tl - i)))]
        f = stone_tint(rng, base, moss)
        sh = lambda p, k=1.0, u=0.1: mulc(f(p, u), k * (0.62 + 0.38 * ss(0, 0.7, w.top(max(0, min(w.len, (x0 + x1) / 2))) - p.z)))  # noqa: E731
        u, vv = rng.random(), rng.random()
        uvs = [(u + x / 1.5, vv + z / 1.5) for x, z in ((x0, a), (x1, a), (x1, tr), (x0, tl))]
        quad(m, hi, mat, [sh(p) for p in hi], w.n, uvs)
        for k, (e, s) in enumerate(((-UP, 0.5), (w.d, 0.75), (UP, 1.0), (-w.d, 0.75))):
            if k == 0:
                continue  # nobody sees the under side
            n = (k + 1) % 4
            quad(m, [lo[k], lo[n], hi[n], hi[k]], mat, [sh(lo[k], s * 0.6), sh(lo[n], s * 0.6), sh(hi[n], s, 0.6 * (k == 2)), sh(hi[k], s, 0.6 * (k == 2))], w.n * 0.7 + e, [uvs[k], uvs[n], (uvs[n][0], uvs[n][1] + 0.04), (uvs[k][0], uvs[k][1] + 0.04)])


def blocks(m, rng, w, h=0.32, wide=(0.42, 0.85), moss=0.5, base=STONE, z0=-0.12, loose=0.0):
    """A wall of whole stones, seen from both sides and from above: for ruins. Its broken top is `w.top`."""
    for x0, x1, a, b in list(_rows(rng, w, h, wide, z0, 0.0)):
        x = (x0 + x1) / 2
        t = w.top(max(0, min(w.len, x)))
        if (a + b) / 2 > t or rng.random() < loose * (a > t - 0.8):
            continue
        p = w.at(x, (a + b) / 2, -w.thick / 2 + rng.uniform(-0.025, 0.025))
        stone(m, rng, p, ((x1 - x0) / 2 + 0.004, w.thick / 2 * rng.uniform(0.94, 1.1), (b - a) / 2 + 0.006), w.yaw + rng.uniform(-0.03, 0.03), moss=min(1, moss + 0.35 * (b > t - h * 0.8)), base=base)


def broken(rng, lo, hi, freq=0.5):
    s = rng.uniform(0, 50)
    return lambda x: lo + (hi - lo) * smooth01(0.5 + 0.9 * nz(x * freq + s) + 0.25 * nz(x * 2.3 + s, 3))


def boarded(m, rng, w, wd=(0.2, 0.32), tint=WOODS, gap=0.012, miss=0.04, z0=0.12, rag=0.12, t=0.022, slack=0.0, off=0.0, level=False, back=True):
    """Boards nailed on along a wall: upright, or lapped level ones (`level`)."""
    if level:
        z, hi = z0, max(w.top(w.len * i / 24) for i in range(25))
        while z < hi:
            h = rng.uniform(*wd)
            cuts = sorted([(a, b) for a, b, c, d in w.holes if c < z + h * 0.5 < d])
            x = -0.02
            for a, b in cuts + [(w.len + 0.02, 0)]:
                ok = [x + (a - x) * k / 24 for k in range(25) if w.top(max(0.0, min(w.len, x + (a - x) * k / 24))) > z + h * 0.6]
                if ok and ok[-1] - ok[0] > 0.12 and rng.random() > miss:
                    s = rng.uniform(-slack, slack)
                    board(m, rng, w.at(ok[0], z + h / 2 + s, off + t), w.at(ok[-1], z + h / 2 - s, off + t), h + 0.05, t, w.n + UP * -0.12, tint, jag=0.03, back=back)
                x = b
            z += h
        return
    x = 0.0
    while x < w.len - 0.03:
        b = min(rng.uniform(*wd), w.len - x)
        c = x + b / 2
        x += b
        spans, z = [], z0 - rng.uniform(0, rag) * 0.5 + (rng.uniform(0, rag * 3) if rng.random() < 0.2 else 0)
        for h in sorted([h for h in w.holes if h[0] - 0.02 < c < h[1] + 0.02], key=lambda h: h[2]):
            spans.append((z, h[2]))
            z = h[3]
        spans.append((z, w.top(c)))
        for a, e in spans:
            if e - a < 0.12 or rng.random() < miss:
                continue
            s = rng.uniform(-slack, slack)
            board(m, rng, w.at(c, a, off + t + rng.uniform(0, 0.012)), w.at(c + s, e, off + t + rng.uniform(0, 0.012)), b - gap, t, w.n, tint, jag=0.04, back=back)


def framed(m, rng, w, posts, rails=(0.1,), braces=(), wd=0.2, tint=BLACK, proud=0.045, hts=None):
    """Oak frame showing in a daub wall: posts = xs, rails = heights, braces = [(x0, z0, x1, z1)]."""
    o = lambda x, z: w.at(x, z, proud - 0.07)  # noqa: E731
    for x in posts:
        c = min(max(x, wd / 2 - 0.03), w.len - wd / 2 + 0.03)
        for h in [h for h in w.holes if h[0] - 0.05 < c < h[1] + 0.05]:
            stick(m, rng, o(c, h[3]), o(c, w.top(c)), wd, 0.14, up=w.n, tint=tint, ends=False)
            if h[2] > 0.3:
                stick(m, rng, o(c, 0), o(c, h[2]), wd, 0.14, up=w.n, tint=tint, ends=False)
            break
        else:
            stick(m, rng, o(c, 0), o(c + rng.uniform(-0.05, 0.05), w.top(c)), wd * rng.uniform(0.9, 1.15), 0.14, up=w.n, tint=tint, ends=False)
    for z in rails:
        x = 0.0
        for a, b in sorted([(h[0], h[1]) for h in w.holes if h[2] - 0.05 < z < h[3] + 0.02]) + [(w.len, 0)]:
            if a - x > 0.2:
                stick(m, rng, o(x, z), o(a, z + rng.uniform(-0.05, 0.05)), wd * 0.95, 0.13, up=w.n, tint=tint, ends=False)
            x = b
    for x0, z0, x1, z1 in braces:
        mid = ((x0 + x1) / 2 + (z1 - z0) * 0.07, (z0 + z1) / 2 - (x1 - x0) * 0.07)
        beam(m, rng, [o(x0, z0), o(*mid), o(x1, z1)], wd * 0.85, 0.12, up=w.n, tint=tint, ends=False)


# ================================================================ doors and windows

def leaf(m, rng, hinge, along, wd, h, z0=0.05, tint=WOODS, brace=True, t=0.03, miss=(), droop=0.0):
    """A door leaf of boards: hinge = foot of the hinge side, along = the way it opens to; droop = it hangs from one hinge."""
    a = V(along).normalized()
    n, k0 = a.cross(UP), len(m.verts)
    k = max(2, round(wd / 0.24))
    o = V(hinge) + UP * z0
    for i in range(k):
        if i not in miss:
            x = (i + 0.5) * wd / k
            board(m, rng, o + a * x + UP * rng.uniform(-0.03, 0.05), o + a * x + UP * (h - rng.uniform(0, 0.03)), wd / k - 0.012, t, n, tint, jag=0.02)
    for sg in (1, -1):
        for z in (0.22, 0.8):
            board(m, rng, o + a * 0.03 + UP * h * z + n * sg * t * 1.8, o + a * (wd - 0.03) + UP * h * z + n * sg * t * 1.8, 0.15, 0.022, n * sg, BLACK, back=False)
        if brace:
            board(m, rng, o + a * 0.08 + UP * h * 0.26 + n * sg * t * 1.8, o + a * (wd - 0.08) + UP * h * 0.76 + n * sg * t * 1.8, 0.12, 0.018, n * sg, BLACK, back=False)
    if droop:
        c, s = math.cos(droop), math.sin(droop)
        for i in range(k0, len(m.verts)):
            q = m.verts[i] - o
            x, z = q.dot(a), q.z
            m.verts[i] = o + n * q.dot(n) + a * (x * c + (z - h) * s) + UP * (h - x * s + (z - h) * c)


def casing(m, rng, w, h, wd=0.16, sill=True, tint=BLACK, lintel=None, proud=0.05, over=0.18):
    """Frame of an opening: jambs, a heavy head, a sill."""
    x0, x1, z0, z1 = h
    o = lambda x, z: w.at(x, z, proud - 0.09)  # noqa: E731
    for x in (x0 + wd * 0.35, x1 - wd * 0.35):
        stick(m, rng, o(x, z0 - 0.02), o(x, z1), wd, 0.2, up=w.n, tint=tint, ends=False)
    s = rng.uniform(-0.04, 0.04)
    if lintel == "stone":
        stone(m, rng, w.at((x0 + x1) / 2, z1 + 0.13, -0.08), ((x1 - x0) / 2 + over + 0.1, 0.2, 0.16), w.yaw, moss=0.6)
    else:
        stick(m, rng, o(x0 - over, z1 + 0.05 - s), o(x1 + over, z1 + 0.05 + s), wd * 1.35, 0.24, up=w.n, tint=tint)
    if sill:
        stick(m, rng, w.at(x0 - 0.12, z0 - 0.03, 0.03), w.at(x1 + 0.12, z0 - 0.03, 0.03), 0.09, 0.26, up=w.n, tint=tint)


def bars(m, rng, w, h, nx=1, nz_=1, r=0.045, depth=-0.12, broken_=()):
    """Mullions of a window."""
    x0, x1, z0, z1 = h
    for k in range(nx):
        if ("x", k) not in broken_:
            x = x0 + (x1 - x0) * (k + 1) / (nx + 1)
            stick(m, rng, w.at(x, z0, depth), w.at(x, z1, depth), r, r, up=w.n, tint=WOODS, ends=False)
    for k in range(nz_):
        z = z0 + (z1 - z0) * (k + 1) / (nz_ + 1)
        stick(m, rng, w.at(x0, z, depth), w.at(x1 if ("z", k) not in broken_ else (x0 + x1) / 2, z, depth), r, r, up=w.n, tint=WOODS, ends=False)


def shutter(m, rng, w, h, side=1, ang=0.0, droop=0.0, tint="#8b9a94"):
    """One leaf beside a window, open against the wall (ang = 0) or half shut."""
    x0, x1, z0, z1 = h
    wd = (x1 - x0) / 2 if x1 - x0 > 0.7 else x1 - x0
    d = (w.d * side * math.cos(ang) + w.n * math.sin(ang)).normalized()
    leaf(m, rng, w.at(x1 if side > 0 else x0, z0, 0.09), d, wd, z1 - z0, 0.0, tint, False, 0.02, droop=droop)


def nailed(m, rng, w, h, n=3, tint=WOODS):
    """Boards nailed across an opening by somebody in a hurry."""
    x0, x1, z0, z1 = h
    for k in range(n):
        z = z0 + (z1 - z0) * (k + 0.6 + rng.uniform(-0.15, 0.15)) / (n + 0.2)
        s = rng.uniform(-0.22, 0.22)
        board(m, rng, w.at(x0 - rng.uniform(0.12, 0.3), z - s, 0.1), w.at(x1 + rng.uniform(0.12, 0.3), z + s, 0.1), rng.uniform(0.16, 0.24), 0.02, w.n, tint, jag=0.05)


def candle_in(m, rng, p, h=0.16):
    """A candle that somebody has lit."""
    p = V(p)
    stick(m, rng, p, p + UP * h, 0.06, 0.06, tint="#fff6dc", col=lambda co, *_: C("#d9cfb0"))
    ball(m, p + UP * (h + 0.06), 0.05, C("#ffd890"), "glow_candle", 1.9, 1)


# ================================================================ roofs

class Roof:
    """The shape of a roof, its ridge along X. wf / wb = reach of the front / back slope from the ridge, ef / eb = heights of the eaves,
    h = height of the ridge, dips = [(x, depth, width)] of its tired back, hips = (left, right) height at which the end slopes back
    (None = a straight gable), curve > 1 = hollow slope."""

    def __init__(self, L_, wf, wb, h, ef, eb=None, dips=(), hips=(None, None), curve_=1.08, wob=0.06, seed=0.0, brow=None, steep=1.5):
        self.L, self.wf, self.wb, self.h, self.ef, self.eb = L_, wf, wb, h, ef, ef if eb is None else eb
        self.dips, self.hips, self.curve, self.wob, self.sd, self.brow, self.steep = dips, hips, curve_, wob, seed, brow, steep
        self.gone = None
        self.thick = 0.1

    def ridge(self, x):
        return self.h - sum(d * math.exp(-((x - c) / w) ** 2) for c, d, w in self.dips) + 0.05 * nz(x * 0.7 + self.sd)

    def z(self, x, y):
        w, e = (self.wf, self.ef) if y < 0 else (self.wb, self.eb)
        t = min(1.0, abs(y) / w)
        r = self.ridge(x)
        e = e - 0.3 * (self.h - r)
        q = e + (r - e) * (1 - t) ** self.curve
        q += self.wob * nz(x * 0.6 + self.sd, y * 0.6, 4) * ss(0, 0.3, t)
        if self.brow and (y < 0) == (self.brow[3] < 0):
            q += self.brow[2] * math.exp(-((x - self.brow[0]) / self.brow[1]) ** 2) * ss(0.35, 1.0, t)
        for hip, a in zip(self.hips, (x + self.L / 2, self.L / 2 - x)):
            if hip is not None:
                q = min(q, hip + max(0, a) * self.steep)
        return q

    def under(self, x, y):
        return self.z(x, y) - self.thick

    def slope(self, side):
        w, e = (self.wf, self.ef) if side < 0 else (self.wb, self.eb)
        return Slope(lambda x, q, s=side, w_=w, Q=math.hypot(w, self.h - e): V((x, s * w_ * q / Q, self.z(x, s * w_ * min(q / Q, 1.0)) - max(0.0, q / Q - 1) * (self.h - e))), -self.L / 2, self.L / 2, math.hypot(w, self.h - e))


class Slope:
    """One slope: f(x, q) -> point, q metres down from its top edge."""

    def __init__(self, f, x0, x1, Q):
        self.f, self.x0, self.x1, self.Q = f, x0, x1, Q

    def frame(self, x, q):
        e = 0.08
        p = self.f(x, q)
        a = (self.f(x + e, q) - self.f(x - e, q)).normalized()
        b = (self.f(x, min(self.Q, q + e)) - self.f(x, max(0, q - e))).normalized()
        n = a.cross(b).normalized()
        return p, a, b, n if n.z > 0 else -n


def straw(m, rng, p, d, wd, ln, k=1.0):
    card(m, p, V(d).normalized(), rand_unit(rng), ln, wd, "grass_short", mulc(C("#8d8674"), rng.uniform(0.6, 1.0) * k), normal=UP + V(d) * 0.3, segs=1)


def thatch(m, rng, R, thick=0.34, cell=0.62, gone=None, moss=0.5, fringe=26, ridge="riders", tint=STRAW_, tufts=8):
    """Covers a Roof with old thatch: three courses with a lip, a thick ragged rim, torn edges round the holes."""
    R.gone, R.thick = gone, thick * 0.8
    c0, c1, sd = C(tint), GREEN("#64805a"), rng.uniform(0, 90)
    lk = min(1.0, max(R.wf, R.wb) / 2.6)

    def col(p, k=1.0):
        q = mulc(c0, 0.84 + 0.55 * nz(p.x * 0.8 + sd, p.y * 0.8, p.z))
        return mulc(mixc(q, c1, moss * ss(-0.05, 0.45, nz(p.x * 0.45 + sd, p.y * 0.5, 7) + 0.12 * (p.y > 0))), k)
    n = round(R.L / cell)
    xs = [-R.L / 2 + R.L * k / n for k in range(n + 1)]
    for k, hp in enumerate(R.hips):
        if hp is not None:
            xs.append((-1, 1)[k] * (R.L / 2 - 0.14))
    xs.sort()
    n = len(xs) - 1
    ts = ((0.3, 0.16), (0.32, 0.01), (0.47, 0.08), (0.62, 0.16), (0.64, 0.01), (0.82, 0.08), (1.0, 0.14))
    rows = [(-t, l) for t, l in ts[::-1]] + [(0.0, 0.05)] + list(ts)
    rows = [(t, l * lk) for t, l in rows]
    y_ = lambda t: t * (R.wf if t < 0 else R.wb)  # noqa: E731
    nj = len(rows) - 1
    dead = [[bool(gone and gone((xs[i] + xs[i + 1]) / 2, y_((rows[j][0] + rows[j + 1][0]) / 2))) for j in range(nj)] for i in range(n)]
    ok = lambda i, j: 0 <= i < n and 0 <= j < nj and not dead[i][j]  # noqa: E731
    top, low = [], []
    for i, x in enumerate(xs):
        a, b = [], []
        for j, (t, l) in enumerate(rows):
            y = y_(t)
            z = R.z(x, y) + l + 0.05 * nz(x * 2.1 + sd, y * 2.1)
            xx, yy = x, y
            near = [ok(i - p, j - q) for p in (0, 1) for q in (0, 1)]
            if any(near) and not all(near) and 0 < i < n and 0 < j < nj:  # torn edge
                xx += rng.uniform(-0.2, 0.2)
                yy += rng.uniform(-0.12, 0.12)
                z -= rng.uniform(0.02, 0.16)
            for hp, end in zip(R.hips, (x + R.L / 2, R.L / 2 - x)):  # hipped ends are round
                if hp is not None:
                    yy *= 1 - 0.24 * t * t * ss(1.5, 0.0, end) ** 2
            if abs(t) == 1:
                yy += 0.09 * nz(x * 2.7 + sd, t) * 1.5
            if i in (0, n):
                xx += 0.1 * nz(y * 2.5 + sd, i)
            a.append(V((xx, yy, z)))
            pull = 0.14 if abs(t) == 1 else 0
            b.append(V((xx - (0.1 if i == n else -0.1 if i == 0 else 0), yy - math.copysign(pull, t), z - l - thick * (0.8 if abs(t) == 1 else 1))))
        top.append(a)
        low.append(b)

    def nrm(i, j):
        p = top[min(i + 1, n)][j] - top[max(i - 1, 0)][j]
        q = top[i][min(j + 1, nj)] - top[i][max(j - 1, 0)]
        v = p.cross(q).normalized()
        return v if v.z > 0 else -v
    N = [[nrm(i, j) for j in range(nj + 1)] for i in range(n + 1)]
    run = [0.0]
    for j in range(nj):
        run.append(run[-1] + (top[n // 2][j + 1] - top[n // 2][j]).length)
    for i in range(n):
        for j in range(nj):
            if not ok(i, j):
                continue
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            uv = [(xs[a] / 2.7 + sd, run[b] / 1.9 + 0.35 * nz(xs[a] * 0.5 + sd)) for a, b in q]
            p = [top[a][b] for a, b in q]
            lip = [1.0 if rows[b][1] > 0.03 * lk else 0.62 for a, b in q]
            quad(m, p, "thatch", [col(x, k) for x, k in zip(p, lip)], UP, uv, [N[a][b] for a, b in q])
            u = [low[a][b] for a, b in q]
            quad(m, u, "thatch", [col(x, 0.24) for x in u], -UP, uv)
            mid = sum(p, V()) / 4
            for di, dj, s in ((-1, 0, (0, 3)), (1, 0, (1, 2)), (0, -1, (0, 1)), (0, 1, (3, 2))):
                if ok(i + di, j + dj):
                    continue
                e = [p[s[0]], p[s[1]], u[s[1]], u[s[0]]]
                o = (e[0] + e[1]) / 2 - mid
                ln = (e[1] - e[0]).length / 2.1
                quad(m, e, "thatch", [col(e[0], 0.8), col(e[1], 0.8), col(e[2], 0.36), col(e[3], 0.36)], V((o.x, o.y, 0)), [(uv[s[0]][0], 0), (uv[s[0]][0] + ln, 0), (uv[s[0]][0] + ln, -thick / 2.1), (uv[s[0]][0], -thick / 2.1)])
                if 0 <= i + di < n and 0 <= j + dj < nj:
                    straw(m, rng, e[0].lerp(e[1], 0.5) - UP * 0.06, V((o.x, o.y, 0)).normalized() * 0.8 - UP * rng.uniform(0.2, 0.9), (e[1] - e[0]).length * 1.1 + 0.2, rng.uniform(0.3, 0.6), 0.9)
    for _ in range(fringe):
        i, s = rng.randrange(n), rng.choice((0, nj))
        if ok(i, 0 if s == 0 else nj - 1):
            p = top[i][s].lerp(top[i + 1][s], rng.random())
            straw(m, rng, p - UP * thick * rng.uniform(0.2, 0.7) - V((0, 0.05 if s else -0.05, 0)), V((0, 0.4 if s else -0.4, -1)) + rand_unit(rng) * 0.2, rng.uniform(0.35, 0.6), rng.uniform(0.2, 0.42))
    here = lambda x: not (gone and (gone(x, -0.1) or gone(x, 0.1))) and R.z(x, 0) > R.ridge(x) - 0.12  # noqa: E731
    if ridge == "riders":  # crossed oak billets riding on the ridge hold the last straw down
        x = -R.L / 2 + 0.35
        while x < R.L / 2 - 0.2:
            if here(x) and rng.random() < 0.88:
                for sg in (-1, 1):
                    y0, y1 = sg * R.wf * 0.24 if sg < 0 else R.wb * 0.24, -sg * 0.16
                    a = V((x + sg * 0.06, y0, R.z(x, y0) + 0.17))
                    b = V((x + sg * 0.06, y1, R.ridge(x) + 0.3 + rng.uniform(-0.05, 0.08)))
                    stick(m, rng, a + V((rng.uniform(-0.12, 0.12), 0, 0)), b, 0.022 * R.h, 0.02 * R.h, tint=WOODS)
            x += rng.uniform(0.75, 1.0)
        for sg in (-1, 1):  # a pole along each side ties them
            for a, b in ((-R.L / 2 + 0.15, 0), (0, R.L / 2 - 0.15)):
                k = 4
                lo_, hi_ = (min(q for q in xs if R.z(q, 0) > R.ridge(q) - 0.12), max(q for q in xs if R.z(q, 0) > R.ridge(q) - 0.12))
                a, b = max(a, lo_ + 0.1), min(b, hi_ - 0.1)
                pp = [V((a + (b - a) * i / k, sg * 0.55, R.z(a + (b - a) * i / k, sg * 0.55) + 0.15)) for i in range(k + 1)]
                if all(here(p.x) for p in pp):
                    beam(m, rng, pp, 0.055, tint=WOODS)
    elif ridge == "turf":  # sods along the ridge: grass grows there now
        k = n * 2
        for i in range(k):
            a, b = -R.L / 2 + R.L * i / k, -R.L / 2 + R.L * (i + 1) / k
            if not here((a + b) / 2):
                continue
            pr = [[V((x, t, R.z(x, t) + l + 0.04 * nz(x * 3 + sd, t * 4))) for t, l in ((-0.42, 0.04), (-0.36, 0.16), (0.0, 0.24), (0.36, 0.16), (0.42, 0.04))] for x in (a - 0.01, b + 0.01)]
            sod = lambda p, q=1.0: mulc(mixc(MOSS, C("#6a6250"), 0.5 + 0.6 * nz(p.x * 2, p.y * 3, sd)), q)  # noqa: E731
            for j in range(4):
                p = [pr[0][j], pr[1][j], pr[1][j + 1], pr[0][j + 1]]
                quad(m, p, "thatch", [sod(x, 0.8 if j in (0, 3) else 1.1) for x in p], V((0, (-1, -0.3, 0.3, 1)[j], 1)), [(x.x / 1.5, x.y / 1.5) for x in p])
            for e, s in ((pr[0], -1), (pr[1], 1)):
                quad(m, [e[0], e[1], e[2]], "thatch", sod(e[1], 0.6), (s, 0, 0))
                quad(m, [e[0], e[2], e[4]], "thatch", sod(e[1], 0.5), (s, 0, 0))
                quad(m, [e[2], e[3], e[4]], "thatch", sod(e[1], 0.6), (s, 0, 0))
            if rng.random() < 0.7:
                weed(m, rng, V((a, rng.uniform(-0.2, 0.2), R.ridge(a) + 0.15)), rng.uniform(0.3, 0.55), 1)
    for _ in range(tufts):
        x, y = rng.uniform(-0.46, 0.46) * R.L, rng.choice((-R.wf, R.wb)) * rng.uniform(0.15, 0.95)
        if not (gone and gone(x, y)):
            weed(m, rng, V((x, y, R.z(x, y) + 0.02)), rng.uniform(0.2, 0.42), 1)
    return col


def _dead(gone, p):
    return bool(gone and gone(p.x, p.y))


def under_boards(m, rng, S, gone=None, nx=None, nq=4, tint="#6a6966", dip=0.05):
    """The boarding under slates, seen from below and where slates are missing."""
    nx = nx or max(3, round((S.x1 - S.x0) / 0.7))
    f = wood(rng, tint, 0.8, 0)
    g = [[S.f(S.x0 + (S.x1 - S.x0) * i / nx, S.Q * j / nq) - UP * dip for j in range(nq + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for j in range(nq):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            p = [g[a][b] for a, b in q]
            if _dead(gone, sum(p, V()) / 4):
                continue
            uv = [(b * S.Q / nq / 1.3, a * 0.35) for a, b in q]
            quad(m, p, "planks", [f(x) for x in p], UP, uv)
            quad(m, [x - UP * 0.05 for x in p], "planks", [mulc(f(x), 0.3) for x in p], -UP, uv)


def slate(m, rng, S, e=0.34, wd=0.4, gone=None, miss=0.03, slip=0.05, moss=0.45, tint=SLATE, boards=True, lay=None, mat="slates", rough=1.0):
    """Lays slates one by one from the eaves up. gone(x, y) = where there is nothing left; round it slates are loose.
    lay = function of x, y where the boarding is still there although the slates are gone."""
    if boards:
        under_boards(m, rng, S, lay or gone)
    c, sd = C(tint), rng.uniform(0, 90)
    rows = max(2, round(S.Q / e))
    e = S.Q / rows
    for r in range(rows):
        q1 = S.Q - r * e + (0.07 if r == 0 else 0)
        ln = sum((S.f(S.x0 + (S.x1 - S.x0) * (k + 1) / 8, q1) - S.f(S.x0 + (S.x1 - S.x0) * k / 8, q1)).length for k in range(8))
        n = max(3, round(ln / wd))
        for k in range(-1 if r % 2 else 0, n):
            a = max(0.0, (k + (0.5 if r % 2 else 0)) / n)
            b = min(1.0, (k + 1 + (0.5 if r % 2 else 0)) / n)
            if b - a < 0.1 / n:
                continue
            xa, xb = S.x0 + (S.x1 - S.x0) * a, S.x0 + (S.x1 - S.x0) * b
            xm, qm = (xa + xb) / 2, max(0.03, q1 - e / 2)
            p, ax, dn, nn = S.frame(xm, qm)
            if _dead(gone, p) or rng.random() < miss:
                continue
            rim = gone and any(_dead(gone, p + V((dx, dy, 0))) for dx, dy in ((0.45, 0), (-0.45, 0), (0, 0.4), (0, -0.4)))
            if rim and rng.random() < 0.25:
                continue
            tw = rng.gauss(0, 0.02 * rough) + (rng.uniform(-0.3, 0.3) if rng.random() < slip * (4 if rim else 1) else 0)
            sl = rng.uniform(-0.02, 0.025) + (rng.uniform(0.05, 0.22) if rng.random() < slip * (4 if rim else 1) else 0)
            hw = (S.f(xb, q1) - S.f(xa, q1)).length / 2 - 0.006
            hw2 = (S.f(xb, max(0, q1 - e)) - S.f(xa, max(0, q1 - e))).length / 2 - 0.006
            l0 = 0.05 + rng.uniform(0, 0.02) * rough
            lo = S.f(xm, min(S.Q, q1)) + dn * (max(0, q1 - S.Q) + sl) + nn * l0
            hi = S.f(xm, max(0, q1 - e * 1.12)) + dn * sl + nn * 0.012
            x_ = ax * math.cos(tw) + dn * math.sin(tw)
            jj = [dn * rng.uniform(-0.02, 0.02) * rough for _ in (0, 1)]
            t = [lo - x_ * hw + jj[0], lo + x_ * hw + jj[1], hi + x_ * hw2, hi - x_ * hw2]
            tone_ = mulc(c, rng.uniform(0.68, 1.12))
            if rng.random() < 0.12:
                tone_ = mixc(tone_, C("#a89a8a"), 0.6)
            g = moss * ss(-0.05, 0.5, nz(p.x * 0.55 + sd, p.y * 0.55, p.z * 0.4)) + 0.25 * moss * rng.random()
            tone_ = mixc(tone_, MOSS, min(0.85, g))
            cr, cc = rng.randrange(10), rng.randrange(7)
            u0, v0 = (cc + (0.5 if cr % 2 else 0)) * 0.125 + 0.018, 1 - (cr + 1) * 0.1 + 0.014
            uv = [(u0, v0), (u0 + 0.09, v0), (u0 + 0.09, v0 + 0.07), (u0, v0 + 0.07)]
            quad(m, t, mat, [tone_, tone_, mulc(tone_, 0.62), mulc(tone_, 0.62)], nn, uv)
            quad(m, [t[0], t[1], t[1] - nn * 0.045, t[0] - nn * 0.045], mat, [mulc(tone_, 0.55)] * 4, dn, uv)


def shakes(m, rng, S, wd=(0.2, 0.34), gone=None, miss=0.05, tint=WOODS, t=0.02, over=0.08, slip=0.1, segs=2, moss=0.4):
    """A roof of long boards laid down the slope."""
    x, sd = S.x0, rng.uniform(0, 60)
    while x < S.x1 - 0.05:
        b = min(rng.uniform(*wd), S.x1 - x)
        c = x + b / 2
        x += b
        if rng.random() < miss:
            continue
        s = rng.uniform(0, 0.2) if rng.random() < slip else rng.uniform(-0.04, 0.04)
        q, run = [], []
        for k in range(segs * 3 + 1):
            p = S.f(c, S.Q * k / (segs * 3))
            if _dead(gone, p):
                run.append(q)
                q = []
            else:
                q.append(p)
        run.append(q)
        base = wood(rng, tint, 1.0, 0)
        cf = lambda co, *_, g=base: mixc(g(co), MOSS, moss * ss(0.0, 0.5, nz(co.x * 0.8 + sd, co.y * 0.8)))  # noqa: E731
        for q in run:
            if len(q) > 1:
                p = [q[0], q[len(q) // 2], q[-1]] if len(q) > 2 else q
                d = (p[-1] - p[0]).normalized()
                lift = UP * rng.uniform(0.02, 0.055)
                p = [v + lift for v in p]
                p[-1] = p[-1] + d * (over + s)
                beam(m, rng, p, b - 0.012, t * 2, up=S.frame(c, S.Q / 2)[3], col=cf, jag=rng.uniform(0, 0.05))


def rafters(m, rng, S, every=0.9, wd=0.13, drop=0.14, gone=None, tail=0.0, whole=0.5, tint=BLACK, only=None, battens=0):
    """Rafters under a slope; in the holes some are broken off. battens = how many laths still cross the holes."""
    n = max(1, round((S.x1 - S.x0 - 0.3) / every))
    for k in range(n + 1):
        x = S.x0 + 0.15 + (S.x1 - S.x0 - 0.3) * k / n
        if only and not only(x):
            continue
        ps = [S.f(x, S.Q * j / 5) for j in range(6)]
        pts = [p - UP * drop for p in ps]
        if tail:
            pts.append(pts[-1] + (pts[-1] - pts[-2]).normalized() * tail)
        if any(_dead(gone, p) for p in ps) and rng.random() > whole:
            cut = rng.randint(2, 4)
            beam(m, rng, pts[cut:], wd, wd * 1.3, tint=tint)
            if rng.random() < 0.5:
                beam(m, rng, pts[:max(2, cut - 1)], wd, wd * 1.3, tint=tint, jag=0.12)
        else:
            beam(m, rng, pts[::2] + ([pts[-1]] if len(pts) % 2 == 0 else []), wd, wd * 1.3, tint=tint)
    for k in range(battens):
        q = S.Q * (k + 0.5) / battens
        xs = [S.x0 + (S.x1 - S.x0) * i / 24 for i in range(25)]
        run = [x for x in xs if _dead(gone, S.f(x, q))]
        if len(run) > 2 and rng.random() < 0.8:
            a, b = run[0] - 0.3, run[-1] + 0.3
            if rng.random() < 0.5:
                a, b = (a, a + (b - a) * rng.uniform(0.3, 0.7)) if rng.random() < 0.5 else (b - (b - a) * rng.uniform(0.3, 0.7), b)
            a, b = max(a, S.x0), min(b, S.x1)
            stick(m, rng, S.f(a, q) - UP * 0.05, S.f(b, q + rng.uniform(-0.12, 0.12)) - UP * 0.05, 0.06, 0.04, sag=0.05, tint=WOODS)


def ridge_tiles(m, rng, R, gone=None, miss=0.12, w=0.24, tint="#a39c92", x0=None, x1=None, mat="slates"):
    """Bent stone or clay caps along the ridge, some lost."""
    x0, x1 = x0 if x0 is not None else -R.L / 2 - 0.04, x1 if x1 is not None else R.L / 2 + 0.04
    n = round((x1 - x0) / 0.5)
    for k in range(n):
        a, b = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n + 0.04
        if (gone and (gone((a + b) / 2, 0.1) or gone((a + b) / 2, -0.1))) or rng.random() < miss:
            continue
        c = mixc(mulc(C(tint), rng.uniform(0.75, 1.05)), MOSS, rng.uniform(0, 0.6))
        z = lambda x, y, l: V((x, y, R.z(x, y) + l))  # noqa: E731
        l = 0.1 + rng.uniform(0, 0.03)
        t = rng.uniform(-0.03, 0.03)
        for sg in (-1, 1):
            p = [z(a, t, l + 0.02), z(b, t, l + 0.05), z(b, sg * w + t, l), z(a, sg * w + t, l - 0.02)]
            quad(m, p, mat, [c, c, mulc(c, 0.8), mulc(c, 0.8)], V((0, sg, 1)), [(0.02, 0.01), (0.1, 0.01), (0.1, 0.08), (0.02, 0.08)])
            quad(m, [p[3], p[2], p[2] - UP * 0.07, p[3] - UP * 0.07], mat, mulc(c, 0.5), V((0, sg, 0)), [(0.02, 0.01), (0.1, 0.01), (0.1, 0.03), (0.02, 0.03)])
        for x, s in ((a, -1), (b, 1)):
            quad(m, [z(x, t, l + 0.05), z(x, w + t, l), z(x, t, -0.02)], mat, mulc(c, 0.4), (s, 0, 0))
            quad(m, [z(x, t, l + 0.05), z(x, -w + t, l), z(x, t, -0.02)], mat, mulc(c, 0.4), (s, 0, 0))


def verge(m, rng, S, x, wd=0.2, drop=0.06, tint=BLACK, gone=None, q1=None):
    """Barge board along the edge of a slope."""
    pts = [S.f(x, (q1 or S.Q + 0.05) * k / 3) - UP * drop for k in range(4)]
    if not (gone and any(_dead(gone, V((p.x * 0.97, p.y, 0))) for p in pts)):
        beam(m, rng, pts, 0.06, wd, tint=tint)


def chimney(m, rng, x, y, z0, z1, w=0.85, d=0.7, h=0.3, base=STONE, cap=True, ruin=0.0):
    """A stack of whole stones, dark inside."""
    z, k = z0, 0
    while z < z1:
        hh = h * rng.uniform(0.9, 1.12)
        for sg in (-1, 1):
            if ruin and sg > 0 and z > z1 - ruin:
                continue
            c, hf = ((x + sg * w / 4, y, z + hh / 2), (w / 4, d / 2, hh / 2)) if k % 2 else ((x, y + sg * d / 4, z + hh / 2), (w / 2, d / 4, hh / 2))
            stone(m, rng, c, [q * rng.uniform(0.98, 1.06) for q in hf], rng.uniform(-0.04, 0.04), base=base, moss=0.35)
        z += hh
        k += 1
    if ruin or not cap:
        quad(m, [V((x + a * w * 0.3, y + b * d * 0.25, z1 - ruin + 0.02)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], "granite", DIM, UP)
    if cap and not ruin:
        for sg in (-1, 1):
            stone(m, rng, (x + sg * w * 0.3, y, z + 0.06), (w * 0.3, d * 0.62, 0.07), base=base, moss=0.8, bottom=True)
        for sg in (-1, 1):
            stone(m, rng, (x, y + sg * d * 0.42, z + 0.2), (w * 0.5, d * 0.13, 0.09), base=base, moss=0.5)
        quad(m, [V((x + a * w * 0.45, y + b * d * 0.3, z + 0.14)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], "granite", DIM, UP)
    return z


# ================================================================ green things and leavings

def weed(m, rng, p, h=0.5, n=2, tone_=None, cell="grass_tall"):
    """Grass by the wall, on roofs; everything out of the one foliage picture, so that a house stays within six materials."""
    for _ in range(n):
        d = (UP + WIND * rng.uniform(0.1, 0.35) + rand_unit(rng) * 0.2).normalized()
        a, s = rng.uniform(0, math.pi), h * rng.uniform(0.75, 1.15)
        card(m, V(p) + V((rng.gauss(0, 0.07), rng.gauss(0, 0.07), -0.04)), d, (math.cos(a), math.sin(a), 0), s, s * 0.95, cell, mulc(leafc(tone_ or rng.choice(GREENS), rng), 0.85), normal=UP * 0.8 + d * 0.2, segs=1, ao_tip=0.5)


def foot(m, rng, line, n=14, off=0.25, h=(0.3, 0.75), nettles=0.25):
    """Weeds along the foot of walls: line = points (x, y) round the building."""
    pts = [V((*p[:2], 0)) for p in line]
    for _ in range(n):
        q, d = point_on(pts, rng.random())
        q = q + V((d.y, -d.x, 0)) * (0.06 + rng.random() ** 1.6 * off * 1.4)
        if rng.random() < nettles:
            weed(m, rng, q, rng.uniform(0.6, 1.0), 2, "nettle", "nettle")
        else:
            weed(m, rng, q, rng.uniform(*h), 2)


def ivy_on(m, rng, w, x, z1, n=16, wide=1.0, z0=0.0, size=(0.45, 0.8), out=0.1):
    """Ivy climbing a wall, thinner to the top."""
    for _ in range(n):
        t = rng.random() ** 0.8
        z = z0 + (z1 - z0) * t
        xx = x + rng.gauss(0, wide * (0.6 - 0.35 * t))
        xx = max(0.05, min(w.len - 0.05, xx))
        if z > w.top(xx) + 0.15 or w.open(xx, z):
            continue
        s = rng.uniform(*size)
        o = (w.n + rand_unit(rng) * 0.4).normalized()
        d = (UP * rng.choice((1, 1, -1)) + w.d * rng.uniform(-0.7, 0.7)).normalized()
        card(m, w.at(xx, z, out) - d * s * 0.45, d, w.d, s, s, "ivy", mulc(leafc(rng.choice(("ivy", "ivy", "gloom")), rng), 0.7 + 0.35 * t), normal=o + UP * 0.35, segs=1, face=o)


def ladder(m, rng, a, b, side, w=0.42, n=9, miss=0.1):
    a, b, s = V(a), V(b), V(side).normalized() * w / 2
    for k in (-1, 1):
        pole(m, rng, a + s * k, b + s * k * 0.85, 0.035, PALEWOOD)
    for k in range(n):
        if rng.random() > miss:
            p = a.lerp(b, (k + 0.6) / n)
            stick(m, rng, p - s * 1.15, p + s * 1.15, 0.04, 0.04, tint=PALEWOOD, ends=False)


def ivy_over(m, rng, pts, out, n=10, size=(0.4, 0.75)):
    """Ivy hanging over an edge or a roof."""
    pts = [V(p) for p in pts]
    for _ in range(n):
        p, d = point_on(pts, rng.random())
        s, o = rng.uniform(*size), (V(out) + UP * 0.5 + rand_unit(rng) * 0.5).normalized()
        dd = (V(out) * 0.6 - UP * 0.7 + rand_unit(rng) * 0.6).normalized()
        card(m, p + o * 0.08 - dd * s * 0.4, dd, d, s, s, "ivy", mulc(leafc("ivy", rng), 0.95), normal=o + UP * 0.4, segs=1, face=o)


def floor(m, rng, x0, x1, y0, y1, z=0.05, k=0.2, mat="planks", tint="#66625c"):
    """The trodden floor inside, dark."""
    nx, ny = max(1, round((x1 - x0) / 1.6)), max(1, round((y1 - y0) / 1.6))
    c = C(tint)
    for i in range(nx):
        for j in range(ny):
            p = [V((x0 + (x1 - x0) * a / nx, y0 + (y1 - y0) * b / ny, z)) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            quad(m, p, mat, [mulc(c, k * (1 + 0.6 * nz(q.x, q.y))) for q in p], UP, [(q.y / 1.4, q.x / 2) for q in p])


def wreck(m, rng, n, cx, cy, sx, sy, z=0.05, ln=(0.8, 2.2), wd=0.12, up=0.35, tint=BLACK):
    """Fallen timbers lying across each other."""
    for k in range(n):
        a = rng.uniform(0, math.pi)
        d, l = flat(a), rng.uniform(*ln) / 2
        p = V((cx + rng.uniform(-sx, sx), cy + rng.uniform(-sy, sy), z + wd * 0.5))
        stick(m, rng, p - d * l, p + d * l + UP * rng.uniform(0, up), wd * rng.uniform(0.7, 1.1), tint=tint, jag=0.1 if rng.random() < 0.5 else 0)


def thatch_heap(m, rng, at, r, h, squash=1.0, n=14, moss=0.5, fr=10):
    """Rotten thatch fallen in a heap."""
    sd, c = rng.uniform(0, 90), C(STRAW_)
    prof = ((1.0, -0.1), (0.86, 0.35), (0.55, 0.8), (0.0, 1.0))
    rows = [[V(at) + V((math.cos(k * math.tau / n) * r * t * (1 + 0.35 * nz(math.cos(k * math.tau / n) * 1.5 + sd, math.sin(k * math.tau / n) * 1.5)), math.sin(k * math.tau / n) * r * squash * t * (1 + 0.35 * nz(math.cos(k * math.tau / n) * 1.5, math.sin(k * math.tau / n) * 1.5, sd)), h * z * (1 + 0.4 * nz(math.cos(k * math.tau / n) * t * 2 + sd, math.sin(k * math.tau / n) * t * 2)))) for k in range(n)] for t, z in prof]
    top = rows[-1][0]
    rows[-1] = [top] * n
    f = lambda p: mixc(mulc(c, 0.6 + 0.4 * ss(0, h, p.z - at[2])), MOSS, moss * ss(-0.1, 0.4, nz(p.x + sd, p.y)))  # noqa: E731
    for a, b in zip(rows, rows[1:]):
        for k in range(n):
            p = [a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]]
            o = sum(p, V()) / 4 - V(at)
            nn = [((q - V(at)).normalized() * 0.6 + UP * 0.6).normalized() for q in p]
            quad(m, p, "thatch", [f(q) for q in p], o + UP * 0.5, [(q.x / 2, (q.y + q.z) / 2) for q in p], nn)
    for _ in range(fr):
        a = rng.uniform(0, 6.28)
        straw(m, rng, V(at) + V((math.cos(a) * r * 0.75, math.sin(a) * r * squash * 0.75, h * 0.3)), flat(a, 0.1) + rand_unit(rng) * 0.4, 0.6, 0.6)


def box(rng, x0, x1, y0, y1, top, thick=0.4, f=(), r=(), b=(), l=(), bulge=0.05, ridge=0.0):
    """Four walls (front, right, back, left) under a roof; top(x, y) = height; openings in metres along each wall, seen from outside
    from left to right."""
    t = lambda w: (lambda x: top(*(w.a + w.d * x).xy))  # noqa: E731
    out = []
    for a, c, h in (((x0, y0), (x1, y0), f), ((x1, y0), (x1, y1), r), ((x1, y1), (x0, y1), b), ((x0, y1), (x0, y0), l)):
        w = Wall(a, c, 1, thick, h, bulge, rng.uniform(0, 50), ())
        w.top = t(w)
        if a[0] == c[0]:
            w.marks = (abs(ridge - a[1]),)
        out.append(w)
    return out


def ring_(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]


def sheaf(m, rng, p, out, h=0.6):
    """A bunch of green barley hung upside down over a door."""
    for k in range(4):
        card(m, V(p) + V(out) * 0.06, (-UP + rand_unit(rng) * 0.25).normalized(), V(out).cross(UP), h, h * 0.7, "barley", leafc("barley", rng), normal=V(out) + UP * 0.3, segs=1, face=V(out) + rand_unit(rng) * 0.6)
    stick(m, rng, V(p) + V(out) * 0.1 - UP * 0.1 - V(out).cross(UP) * 0.1, V(p) + V(out) * 0.1 - UP * 0.12 + V(out).cross(UP) * 0.1, 0.05, 0.05, col=lambda *_: C("#6e3a34"))


# ================================================================ the farmhouses

def house_candle(rng):
    """A thatched longhouse, people at one end and cattle at the other. A candle still burns in one window."""
    m = M()
    R = Roof(10.6, 2.95, 3.2, 5.1, 2.25, 2.1, dips=((-1.6, 0.55, 1.9), (3.2, 0.12, 1)), hips=(2.35, 3.75), seed=rng.uniform(0, 50), brow=(-0.35, 0.9, 0.42, -1), curve_=1.12)
    gone = lambda x, y: (x + 2.9) ** 2 / 1.15 + (y - 1.35) ** 2 / 0.75 < 1  # noqa: E731
    thatch(m, rng, R, 0.36, gone=gone, moss=0.6)
    rafters(m, rng, R.slope(1), 0.62, 0.11, 0.36, gone, only=lambda x: -4.2 < x < -1.7, battens=5)
    S = R.slope(-1)  # somebody was mending it: a ladder on the roof, half a patch of boards
    ladder(m, rng, S.f(2.55, S.Q + 0.35) + UP * 0.2, S.f(2.7, 0.75) + UP * 0.26, X, n=10)
    for k in range(4):
        q = 1.0 + 0.27 * k
        board(m, rng, S.f(3.0 + rng.uniform(-0.1, 0.1), q) + UP * 0.2, S.f(4.1 + rng.uniform(-0.15, 0.2), q + rng.uniform(-0.05, 0.05)) + UP * 0.2, 0.25, 0.02, S.frame(3.5, q)[3], PALEWOOD, jag=0.04)
    F = [(0.75, 1.75, 0.0, 1.62), (3.75, 4.75, 0.0, 1.98), (5.75, 6.6, 0.95, 1.62), (7.7, 8.4, 0.95, 1.6)]
    W4 = box(rng, -4.65, 4.65, -2.35, 2.45, R.under, 0.42, f=F, b=[(2.0, 2.6, 1.0, 1.5)], r=[(2.0, 2.6, 2.75, 3.3)])
    f, r, b, l = W4
    for w in W4:
        shell(m, rng, w, inner=0.2)
        faced(m, rng, w, 0.26, (0.35, 0.8), 0.09, 0.6, zmax=0.34)
    framed(m, rng, f, (0.0, 2.75, 5.2, 7.15, 9.3), (0.42,), ((2.85, 0.5, 3.6, 1.75), (9.1, 0.5, 8.55, 1.6)))
    framed(m, rng, b, (0.0, 2.9, 5.6, 9.3), (0.42,), ((0.2, 0.5, 1.2, 1.8), (9.1, 0.5, 8.2, 1.8)))
    framed(m, rng, r, (0.0, 1.55, 3.1, 4.8), (0.42, 2.1))
    framed(m, rng, l, (0.0, 2.4, 4.8), (0.42,))
    casing(m, rng, f, F[1])
    casing(m, rng, f, F[0], sill=False)
    casing(m, rng, f, F[2], 0.1)
    casing(m, rng, f, F[3], 0.1)
    casing(m, rng, r, r.holes[0], 0.1)
    casing(m, rng, b, b.holes[0], 0.1)
    leaf(m, rng, f.at(3.82, 0, -0.14), f.d, 0.86, 1.92)  # shut tight
    leaf(m, rng, f.at(0.8, 0, 0.0), (f.d * 0.35 + f.n).normalized(), 0.9, 1.55, tint=PALEWOOD, miss=(1,), droop=0.05)
    bars(m, rng, f, F[2], 1, 1)
    bars(m, rng, f, F[3], 1, 1, broken_=(("z", 0),))
    shutter(m, rng, f, F[2], -1)
    shutter(m, rng, f, F[2], 1)
    shutter(m, rng, f, F[3], 1, 0.25, 0.22)
    candle_in(m, rng, f.at(6.02, 0.95, -0.2), 0.12)
    lit = [f.at(x, z, -0.44) for x, z in ((5.7, 0.9), (6.65, 0.9), (6.65, 1.66), (5.7, 1.66))]  # the wall behind it takes the light
    quad(m, lit, "plaster", [C("#a8743c"), C("#4a3018"), C("#3a2614"), C("#8a5c30")], f.n)
    sheaf(m, rng, f.at(4.25, 2.02, 0.12), f.n)
    stone(m, rng, f.at(4.25, 0.03, 0.5), (0.7, 0.32, 0.11), moss=0.3)
    stone(m, rng, f.at(4.2, -0.03, 1.1), (0.42, 0.26, 0.09), 0.2, moss=0.5)
    chimney(m, rng, 1.35, 0.25, 4.2, 6.15, 0.95, 0.8, ruin=0.0)
    floor(m, rng, -4.4, 4.4, -2.1, 2.2)
    line = ring_(-4.7, 4.7, -2.4, 2.5)
    foot(m, rng, line, 26)
    ivy_on(m, rng, r, 4.0, 3.0, 14, 0.8)
    return m


def house_wing(rng):
    """A stone house of better days, slated, on an L. The roof of the kitchen wing has fallen in."""
    m = M()
    R = Roof(9.3, 2.85, 2.85, 5.75, 2.75, dips=((-0.6, 0.3, 2.2),), curve_=1.03, seed=rng.uniform(0, 50), wob=0.05)
    g1 = lambda x, y: (x + 3.0) ** 2 / 0.5 + (y + 1.7) ** 2 / 0.3 < 1  # noqa: E731
    for sg in (-1, 1):
        slate(m, rng, R.slope(sg), 0.42, 0.52, g1 if sg < 0 else None, 0.02)
    rafters(m, rng, R.slope(-1), 0.6, 0.11, 0.14, g1, only=lambda x: -4.1 < x < -2.0)
    ridge_tiles(m, rng, R)
    F = [(1.1, 1.8, 1.0, 1.85), (3.1, 4.1, 0.0, 2.05)]
    ws = box(rng, -4.4, 4.4, -2.35, 2.35, R.under, 0.5, f=F, b=[(2.2, 2.9, 1.1, 1.8), (6.0, 6.7, 1.1, 1.8)], l=[(2.05, 2.65, 3.0, 3.7)], bulge=0.06)
    f, r, b, l = ws
    for w in ws:
        w.top = (lambda t: lambda x: t(x) + 0.04)(w.top)
        shell(m, rng, w, "granite", "#8e8a82", 0.2, step=1.4)
        faced(m, rng, w, 0.37, (0.5, 1.0), 0.07)
    s = M()  # the wing, its ridge along its own X, open end towards the house
    Q = Roof(6.4, 2.35, 2.35, 4.35, 2.2, dips=((-1.0, 0.45, 1.4),), curve_=1.03, seed=rng.uniform(0, 50))
    g2 = lambda x, y: x < 1.55 + 0.7 * nz(y * 1.2, 3) + 0.25 * abs(y) and not (y > 0.9 and x < -1.7 + 0.5 * nz(y * 2))  # noqa: E731
    for sg in (-1, 1):
        slate(s, rng, Q.slope(sg), 0.42, 0.5, g2, 0.03, 0.1)
        rafters(s, rng, Q.slope(sg), 0.8, 0.13, 0.12, g2, whole=0.45, only=lambda x: x < 2.0, battens=3)
    stick(s, rng, (-2.95, 0, Q.ridge(-2.9) - 0.16), (2.4, 0, Q.ridge(1) - 0.14), 0.16, 0.2, sag=0.12, tint=BLACK)
    ridge_tiles(s, rng, Q, g2)
    G = [(1.45, 2.55, 0, 1.95)]
    vs = box(rng, -2.95, 2.3, -1.95, 1.95, lambda x, y: Q.under(x, y) - (0.5 + 0.5 * nz(x * 2, y * 3)) * 0.35 * (x < 1), 0.45, f=[(1.3, 2.0, 0.95, 1.65)], b=[(2.2, 2.9, 0.95, 1.65)], l=[(1.5, 2.4, 0.0, 1.95)])
    for w in (vs[0], vs[2], vs[3]):
        shell(s, rng, w, "granite", "#8e8a82", 0.42, step=1.4)
        faced(s, rng, w, 0.37, (0.5, 1.0), 0.07)
        for h in w.holes:
            casing(s, rng, w, h, 0.13, h[2] > 0.3, lintel="stone")
    leaf(s, rng, vs[3].at(2.36, 0, -0.1), (-vs[3].d * 0.5 - vs[3].n), 0.85, 1.85, droop=0.0)
    floor(s, rng, -2.6, 2.4, -1.7, 1.7, k=0.4)
    heap(s, rng, 6, -1.2, 0, 1.6, 1.2, 0.2)
    wreck(s, rng, 5, -1.0, 0, 1.0, 0.9, up=1.5, ln=(1.5, 2.8))
    put(m, s, 2.35, -4.6, 0, math.pi / 2)
    for w, hs in ((f, F), (b, b.holes), (l, l.holes)):
        for h in hs:
            casing(m, rng, w, h, 0.13, h[2] > 0.3, lintel="stone")
    leaf(m, rng, f.at(3.17, 0, -0.2), (f.d * 0.6 - f.n * 0.8), 0.86, 1.98)
    bars(m, rng, f, F[0])
    bars(m, rng, b, b.holes[0])
    bars(m, rng, b, b.holes[1], broken_=(("x", 0),))
    shutter(m, rng, f, F[0], -1, tint="#7d8c8e")
    chimney(m, rng, -4.05, 0, 5.2, 7.0, 0.8, 1.0)
    chimney(m, rng, 4.05, 0, 5.2, 6.3, 0.8, 1.0, cap=False, ruin=0.7)
    stone(m, rng, f.at(3.6, 0.0, 0.42), (0.68, 0.3, 0.12), moss=0.3)
    floor(m, rng, -4.0, 4.0, -2, 2)
    ivy_on(m, rng, l, 1.4, 4.6, 34, 1.2)
    ivy_over(m, rng, [(-4.6, -1.8, R.z(-4.5, -1.8)), (-4.4, 0, R.z(-4.4, 0)), (-3.8, 0.9, R.z(-3.8, 0.9))], (-0.6, -0.3, 0.4), 14)
    foot(m, rng, [(4.6, -7.4), (4.6, 2.5), (-4.5, 2.5), (-4.5, -2.5), (0.2, -2.5), (0.2, -7.4), (4.6, -7.4)], 26)
    return m


def house_fallen(rng):
    """Oak frame and daub. The east half has gone down on its knees; the thatch slid off in one piece."""
    m = M()
    R = Roof(7.0, 2.75, 2.75, 4.95, 2.3, dips=((2.6, 0.7, 1.6), (-0.6, 0.12, 1.2)), hips=(3.3, None), seed=rng.uniform(0, 50))
    gone = lambda x, y: x > 2.15 + 1.1 * nz(y * 0.9, 5) + 0.25 * (y > 0)  # noqa: E731
    thatch(m, rng, R, 0.34, gone=gone, moss=0.45, fringe=18)
    for sg in (-1, 1):
        rafters(m, rng, R.slope(sg), 0.75, 0.13, 0.42, gone, only=lambda x: x > 1.2, whole=0.7, battens=3)
    stick(m, rng, (0.8, 0, R.ridge(0.8) - 0.45), (4.4, 0.1, R.ridge(3.5) - 0.95), 0.17, 0.2, sag=0.1, jag=0.2)
    F = [(1.1, 1.8, 0.95, 1.65), (3.0, 3.95, 0.0, 1.95)]
    top = lambda x, y: R.under(x, y) if x < 1.6 else max(0.25, R.under(x, y) - (x - 1.6) * 1.5 + 0.5 * nz(x * 2, y))  # noqa: E731
    f, r, b, l = box(rng, -3.1, 3.3, -2.15, 2.15, top, 0.36, f=F, b=[(4.2, 4.9, 1.0, 1.6)], l=[(1.8, 2.5, 2.3, 2.95)])
    for w in (f, b, l):
        shell(m, rng, w, inner=0.45, ends=w is not l)
        faced(m, rng, w, 0.26, (0.35, 0.8), 0.09, 0.6, zmax=0.34)
    framed(m, rng, f, (0.0, 2.3, 4.6), (0.42,), ((0.15, 1.7, 0.9, 0.5), (4.4, 1.8, 4.05, 0.5)))
    framed(m, rng, b, (6.4, 4.0, 1.9), (0.42,), ((6.2, 1.8, 5.2, 0.5),))
    framed(m, rng, l, (0.0, 1.4, 2.9, 4.3), (0.42, 2.1), ((0.15, 0.5, 1.2, 2.0), (4.15, 0.5, 3.1, 2.0)))
    # the skeleton that still stands on the fallen side
    for y in (-2.05, 2.05):
        stick(m, rng, (3.2, y, -0.1), (3.35, y * 0.98, 2.15 if y < 0 else 1.2), 0.2, tint=BLACK, jag=0 if y < 0 else 0.25)
        stick(m, rng, (1.5, y, 2.18), (3.5 if y < 0 else 5.4, y * 1.05, 2.1 if y < 0 else 0.1), 0.18, 0.2, tint=BLACK)
    stick(m, rng, (1.65, -2.1, 2.15), (1.65, 2.1, 2.2), 0.2, 0.22, tint=BLACK)
    # the thatch of the east half, slid down and lying askew on what is left of the wall
    s = M()
    Q = Roof(4.3, 2.7, 0.7, 2.3, 0.0, 1.8, dips=((0.4, 0.3, 1.0),), seed=rng.uniform(0, 50), wob=0.16)
    g2 = lambda x, y: x < -1.55 + 0.9 * nz(y * 1.1, 9) or (x - 0.7) ** 2 / 0.35 + (y + 1.2) ** 2 / 0.22 < 1  # noqa: E731
    thatch(s, rng, Q, 0.32, gone=g2, moss=0.65, fringe=10, ridge=None)
    rafters(s, rng, Q.slope(-1), 0.7, 0.12, 0.42, g2)
    put(m, s, 4.75, -0.9, -0.05, 0, rot(z=0.16) @ rot(x=-0.13, y=0.24))
    heap(m, rng, 14, 4.2, 1.9, 1.5, 1.0, 0.24)
    wreck(m, rng, 7, 4.6, 1.8, 1.0, 0.8, up=0.9)
    thatch_heap(m, rng, (3.4, 2.9, 0), 1.1, 0.5, 0.7)
    casing(m, rng, f, F[0], 0.1)
    casing(m, rng, f, F[1])
    casing(m, rng, l, l.holes[0], 0.09)
    casing(m, rng, b, b.holes[0], 0.1)
    bars(m, rng, f, F[0])
    leaf(m, rng, f.at(3.05, 0, 0.0), (f.d * 0.5 + f.n * 0.9), 0.86, 1.85, tint="#8b9a94", miss=(3,), droop=0.07)
    shutter(m, rng, f, F[0], -1, 0.3, -0.12)
    chimney(m, rng, 0.35, 0.3, 4.2, 5.9, 0.85, 0.75, ruin=0.6)
    floor(m, rng, -2.9, 4.0, -1.9, 1.9, k=0.45)
    stone(m, rng, f.at(3.5, 0.0, 0.4), (0.62, 0.3, 0.1), moss=0.4)
    foot(m, rng, [(6.9, 0.8), (3.4, 2.3), (-3.2, 2.3), (-3.2, -2.3), (2.4, -2.3), (4, -3.8), (6.9, -3.3)], 24)
    lean(m, 0, 0.035, 0.0)
    return m


def house_shut(rng):
    """Built on three times: a tall stone end with a stair to the loft, a low thatched middle, a boarded lean-to. Nailed up from
    outside, a red cross on the door."""
    m = M()
    s = M()  # the tall end, its ridge across the house
    R = Roof(5.6, 2.35, 2.35, 7.2, 4.5, dips=((0.4, 0.16, 1.2),), curve_=1.0, seed=rng.uniform(0, 50), wob=0.04)
    g = lambda x, y: (x - 1.2) ** 2 / 0.35 + (y + 0.9) ** 2 / 0.35 < 1  # noqa: E731
    for sg in (-1, 1):
        slate(s, rng, R.slope(sg), 0.42, 0.5, g if sg < 0 else None, 0.02)
    ridge_tiles(s, rng, R)
    rafters(s, rng, R.slope(-1), 0.6, 0.1, 0.14, g, only=lambda x: 0.2 < x < 2.2, battens=2)
    # its front gable is the left wall of this frame
    ws = box(rng, -2.4, 2.4, -1.9, 1.9, lambda x, y: R.under(x, y) + 0.05, 0.5, l=[(1.0, 1.75, 1.0, 1.85), (2.15, 2.9, 3.0, 4.7)], r=[(1.6, 2.2, 3.4, 4.1)], f=[(1.8, 2.4, 3.2, 3.9)])
    for w in ws:
        shell(s, rng, w, "granite", "#8e8a82", 0.2, step=1.5)
        faced(s, rng, w, 0.39, (0.52, 1.05), 0.07)
        for h in w.holes:
            casing(s, rng, w, h, 0.12, h[3] - h[2] < 1.2)
    gw = ws[3]
    leaf(s, rng, gw.at(2.2, 0, 0.02), (gw.d * 0.25 + gw.n), 0.66, 1.62, z0=3.05, tint="#8b9a94", droop=0.06)
    nailed(s, rng, gw, gw.holes[0], 3, PALEWOOD)
    nailed(s, rng, ws[1], ws[1].holes[0], 2)
    # outside stair along the gable up to the loft
    n, sw = 9, 1.0
    a0, d0 = gw.a + gw.n * sw, gw.d
    st = Wall((a0 - d0 * 0.35).xy, (a0 + d0 * 3.2).xy, lambda x: min(2.95, 0.15 + 2.95 * x / 2.55), sw, [(2.35, 3.0, -0.3, 1.5)], 0.03, 3.0, (2.42,))
    shell(s, rng, st, "granite", "#8e8a82", 0.25, step=1.2, ends=True)
    faced(s, rng, st, 0.33, (0.42, 0.8), 0.05, 0.6)
    faced(s, rng, Wall((a0 + d0 * 3.2).xy, (gw.a + d0 * 3.2).xy, 2.95, 0.3), 0.33, (0.42, 0.8), 0.05, 0.6)
    for k in range(n):
        stone(s, rng, st.at(0.12 + 0.283 * k, 3.02 * (k + 0.75) / n - 0.1, -sw / 2 + 0.03), (0.2, sw / 2 + 0.06, 0.12), st.yaw, moss=0.55, jit=0.012)
    stone(s, rng, st.at(3.0, 2.98, -sw / 2 + 0.03), (0.6, sw / 2 + 0.07, 0.1), st.yaw, moss=0.6, bottom=True)
    put(m, s, -3.0, -0.15, 0, math.pi / 2)
    # the middle: thatched, the back slope sweeping almost to the ground
    Q = Roof(6.4, 2.6, 4.1, 4.85, 2.2, 1.15, dips=((0.4, 0.4, 1.8),), hips=(None, 3.2), seed=rng.uniform(0, 50), brow=(-0.9, 0.7, 0.3, -1))
    t = M()
    thatch(t, rng, Q, 0.34, moss=0.55, ridge="turf", tufts=10)
    F = [(1.45, 2.4, 0.0, 1.92), (3.4, 4.15, 0.95, 1.6), (4.6, 5.3, 0.95, 1.6)]
    vs = box(rng, -3.0, 2.75, -2.05, 3.45, Q.under, 0.4, f=F, b=[(2.5, 3.1, 0.55, 0.95)])
    for w in vs[:3]:
        shell(t, rng, w)
        faced(t, rng, w, 0.26, (0.35, 0.8), 0.09, 0.6, zmax=0.34)
    end = Wall((-3.0, 3.45), (-3.0, 1.9), lambda q: Q.under(-2.9, 3.45 - q), 0.4)  # what the tall end leaves open behind it
    shell(t, rng, end)
    faced(t, rng, end, 0.26, (0.35, 0.8), 0.09, 0.6, zmax=0.34)
    f = vs[0]
    framed(t, rng, f, (1.2, 2.75, 5.75), (0.42,), ((2.85, 1.7, 3.3, 0.5),))
    framed(t, rng, vs[1], (0.0, 2.0, 3.7, 5.5), (0.42, 1.9))
    for h in F:
        casing(t, rng, f, h, 0.12, h[2] > 0)
        if h[2]:
            nailed(t, rng, f, h, 2, PALEWOOD)
    leaf(t, rng, f.at(1.5, 0, -0.06), f.d, 0.84, 1.86)
    red = lambda co, *_: mulc(C("#7c342c"), 0.8 + 0.4 * nz(co.x * 5, co.z * 5))  # noqa: E731
    for a, b in (((1.68, 0.75), (2.18, 1.6)), ((2.2, 0.72), (1.66, 1.55))):
        board(t, rng, f.at(a[0], a[1], 0.035), f.at(b[0], b[1], 0.035), 0.09, 0.006, f.n, col=red, back=False)
    for z in (0.5, 1.75):
        board(t, rng, f.at(1.2, z, 0.09), f.at(2.66, z + 0.1, 0.09), 0.17, 0.02, f.n, PALEWOOD, jag=0.05)
    put(m, t, 2.1, 0, 0)
    # the lean-to at the east end
    S = Slope(lambda x, q: V((4.72 + 2.2 * q / 2.45, -1.75 + (x - 4.7), 2.2 - 1.05 * q / 2.45 - 0.1 * math.sin(math.pi * min(1, q / 2.45)) + 0.03 * nz(x * 2, q))), 4.7, 7.6, 2.45)
    shakes(m, rng, S, moss=0.5)
    top = lambda x, y: 2.1 - 1.05 * (x - 4.72) / 2.2  # noqa: E731
    a, b_, c, _ = box(rng, 4.8, 6.6, -1.6, 1.0, top, 0.08, f=[(0.45, 1.2, 0, 1.5)], bulge=0.02)
    for w in (a, b_, c):
        boarded(m, rng, w, miss=0.06, slack=0.03, off=-0.03)
    leaf(m, rng, a.at(0.5, 0, 0.05), (a.d * 0.4 + a.n), 0.7, 1.4, droop=0.12)
    floor(m, rng, 4.7, 6.6, -1.6, 1.0)
    chimney(m, rng, 0.0, 0.35, 4.4, 6.0, 0.9, 0.8)
    floor(m, rng, -4.6, -0.8, -1.8, 2.0)
    floor(m, rng, -0.8, 4.5, -1.8, 3.2)
    stone(m, rng, V((1.0, -2.45, 0.03)), (0.66, 0.3, 0.1), moss=0.4)
    foot(m, rng, [(-5.0, -3.4), (-1.0, -2.6), (4.9, -2.2), (6.8, -1.8), (6.8, 1.1), (4.9, 3.5), (-1, 3.6), (-5.1, 2.4), (-5.0, -2.4)], 26)
    ivy_on(m, rng, Wall((-4.9, 2.2), (-4.9, -2.5), 4.4, 0.5), 1.4, 4.2, 22, 1.0)
    return m


def house_turf(rng):
    """The oldest of them: boulders, turf and rope, bent like a back. An apple tree has grown out through the roof."""
    m = M()
    R = Roof(10.8, 3.0, 3.0, 3.95, 1.3, dips=((1.3, 0.35, 1.7), (-3, 0.1, 1.0)), hips=(1.35, 1.3), steep=1.25, curve_=1.2, seed=rng.uniform(0, 50), wob=0.12, brow=(-1.0, 0.85, 0.75, -1))
    gone = lambda x, y: (x - 1.6) ** 2 / 0.8 + (y + 0.7) ** 2 / 0.9 < 1  # noqa: E731
    thatch(m, rng, R, 0.42, gone=gone, moss=0.95, ridge="turf", tufts=30, fringe=30)
    rafters(m, rng, R.slope(-1), 0.7, 0.1, 0.45, gone, only=lambda x: 0.3 < x < 3.0, battens=3)
    c = 1.0
    x, y = 4.75, 2.45
    pts = [(-x + c, -y), (x - c, -y), (x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c)]
    F = [(2.25, 3.25, 0.0, 1.62), (6.0, 6.5, 0.7, 1.15)]
    for k, p in enumerate(pts):
        q = pts[(k + 1) % 8]
        w = Wall(p, q, 1, 0.7, F if k == 0 else [(3.0, 3.4, 0.65, 1.05)] if k == 4 else (), 0.12, rng.uniform(0, 9))
        w.top = (lambda w_: lambda t: R.under(*(w_.a + w_.d * t).xy) + 0.02)(w)
        shell(m, rng, w, "granite", "#7e7a72", 0.22, step=1.3)
        faced(m, rng, w, 0.44, (0.5, 1.15), 0.14, 0.75)
        if k == 0:
            casing(m, rng, w, F[0], 0.17, False, over=0.3)
            casing(m, rng, w, F[1], 0.09, over=0.12)
            leaf(m, rng, w.at(2.3, 0, -0.35), (w.d * 0.75 - w.n * 0.65), 0.86, 1.5)
            stone(m, rng, w.at(2.75, 0.0, 0.5), (0.7, 0.34, 0.1), moss=0.5)
            for dx in (-0.85, 0.75):
                stone(m, rng, w.at(2.75 + dx, 0.55, 0.38), (0.2, 0.36, 0.68), w.yaw + dx * 0.15, moss=0.7)
    for x in (-4.0, -2.6, -0.1, 3.3, 4.4):  # ropes over the roof, held by stones
        k = lambda y_, l=0.14: V((x + 0.05 * math.sin(y_ * 3), y_, R.z(x, y_) + l))  # noqa: E731
        ps = [k(R.wf * t) for t in (-1.02, -0.66, -0.31, 0, 0.31, 0.66, 1.02)]
        hang = [ps[0] + V((0, -0.05, -0.62))] + ps + [ps[-1] + V((0, 0.05, -0.6))]
        beam(m, rng, hang, 0.05, tint="#9a8c70", ends=False)
        for p in (hang[0], hang[-1]):
            stone(m, rng, p - UP * 0.12, (0.17, 0.13, 0.15), rng.uniform(0, 3), moss=0.4, bottom=True)
    # the tree
    b = V((1.7, -0.5, 0))
    f = wood(rng, "#6e675f", 0.9, 0.3)
    trunk = [b, b + V((0.1, -0.1, 1.5)), b + V((-0.15, -0.25, 2.9)), b + V((0.25, -0.4, 3.9)), b + V((0.75, -0.35, 4.6))]
    tube(m, trunk, [0.24, 0.19, 0.17, 0.13, 0.08], "planks", sides=7, tex_w=9, colfn=lambda t, th, co: f(co))
    for i, tip in ((2, (-1.3, -0.6, 4.5)), (3, (1.6, -1.0, 4.9)), (3, (0.3, 0.7, 5.3)), (4, (1.9, 0.1, 5.4))):
        q = crook(rng, trunk[i], b + V(tip), 4, 0.16)
        tube(m, q, taper(5, 0.075, 0.02), "planks", sides=5, tex_w=9, colfn=lambda t, th, co: f(co))
        cloud(m, rng, q[-1], 0.85, 0.45, 13, "hawthorn", tones(rng, "hedge", "thorn", "gloom"), (0.6, 0.95))
    chimney(m, rng, -3.1, 0.2, 2.9, 4.3, 0.75, 0.75, cap=False, ruin=0.4)
    floor(m, rng, -4.2, 4.2, -2.0, 2.0)
    foot(m, rng, pts + [pts[0]], 40, 0.35, (0.35, 0.85), 0.35)
    warp(m, 0, lambda p: (p.x, p.y + 0.045 * (p.x * p.x - 6), p.z))
    return m


def gen_croft_house(rng, v):
    return (house_candle, house_wing, house_fallen, house_shut, house_turf)[v](rng)


def chain(pts, top, thick=0.45, holes=None, bulge=0.05, seed=1.0, closed=True):
    """Walls round a polygon (counter-clockwise from above); top(x, y); holes = {side: [(x0, x1, z0, z1)]}."""
    out, n = [], len(pts)
    for k in range(n if closed else n - 1):
        w = Wall(pts[k], pts[(k + 1) % n], 1, thick, (holes or {}).get(k, ()), bulge, seed + k)
        w.top = (lambda w_: lambda t: top(*(w_.a + w_.d * t).xy))(w)
        out.append(w)
    return out


def circle(r, n=12, cx=0.0, cy=0.0, a0=None, ry=None):
    """Points of a round plan; side 0 is the front."""
    a0 = -math.pi / 2 - math.pi / n if a0 is None else a0
    return [(cx + math.cos(a0 + math.tau * k / n) * r, cy + math.sin(a0 + math.tau * k / n) * (ry or r)) for k in range(n)]


def cone(m, rng, r, h, z0, thick=0.28, n=14, gone=None, moss=0.5, cx=0.0, cy=0.0, tip=(0, 0), fringe=16, brow=None, knot=True, tint=STRAW_):
    """A round thatch. gone(angle, t); brow = (angle, half width, lift). -> z(x, y) of its under side."""
    c0, c1, sd = C(tint), GREEN("#64805a"), rng.uniform(0, 90)
    ts = ((0.05, 0.05), (0.33, 0.14), (0.35, 0.01), (0.66, 0.14), (0.68, 0.01), (1.0, 0.12))

    def hgt(a, t):
        q = z0 + h * (1 - t) ** 1.12
        if brow:
            d = (a - brow[0] + math.pi) % math.tau - math.pi
            q += brow[2] * math.exp(-(d / brow[1]) ** 2) * ss(0.4, 1, t)
        return q

    def pt(a, t, l=0.0, k=1.0):
        rr = r * t * k * (1 + 0.06 * nz(math.cos(a) * 1.6 + sd, math.sin(a) * 1.6, t))
        s_ = (1 - t) ** 1.5
        return V((cx + math.cos(a) * rr + tip[0] * s_, cy + math.sin(a) * rr + tip[1] * s_, hgt(a, t) + l + 0.06 * nz(math.cos(a) * 3, math.sin(a) * 3, t * 4 + sd)))

    def col(p, k=1.0):
        q = mulc(c0, 0.84 + 0.5 * nz(p.x * 0.9 + sd, p.y * 0.9, p.z))
        return mulc(mixc(q, c1, moss * ss(-0.05, 0.45, nz(p.x * 0.6 + sd, p.y * 0.6, 7))), k)
    A = [math.tau * k / n for k in range(n + 1)]
    ok = lambda i, j: 0 <= j < len(ts) - 1 and not (gone and gone(A[i % n] + math.pi / n, (ts[j][0] + ts[j + 1][0]) / 2))  # noqa: E731
    g = [[pt(a, t, l) for t, l in ts] for a in A[:-1]]
    u = [[pt(a, t, l - thick, 0.94) for t, l in ts] for a in A[:-1]]
    for i in range(n):  # torn edges
        for j in range(1, len(ts) - 1):
            near = [ok((i - p) % n, j - q) for p in (0, 1) for q in (0, 1)]
            if not all(near):
                d = flat(A[i] + math.pi / 2) * rng.uniform(-0.12, 0.12) - UP * rng.uniform(0.0, 0.14) + flat(A[i]) * rng.uniform(-0.1, 0.1)
                g[i][j] += d
                u[i][j] += d
    for i in range(n):
        for j in range(len(ts) - 1):
            if not ok(i, j):
                continue
            q = [(i, j), ((i + 1) % n, j), ((i + 1) % n, j + 1), (i, j + 1)]
            uv = [(x * r * ts[-1][0] * math.tau / n / 2.4, -g[0][y].z / 1.8) for x, y in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            p, w = [g[a][b] for a, b in q], [u[a][b] for a, b in q]
            o = flat(A[i] + math.pi / n)
            ns = [(flat(A[a]) * h + UP * r).normalized() for a in (i, i + 1, i + 1, i)]
            quad(m, p, "thatch", [col(x, 1.0 if ts[b][1] > 0.03 else 0.62) for x, (a, b) in zip(p, q)], o + UP, uv, ns)
            quad(m, w, "thatch", [col(x, 0.24) for x in w], -UP - o, uv)
            for di, dj, e0, e1, out in ((0, 1, 3, 2, o), (0, -1, 0, 1, -o), (-1, 0, 0, 3, flat(A[i] - math.pi / 2)), (1, 0, 1, 2, flat(A[i + 1] + math.pi / 2))):
                if ok((i + di) % n, j + dj) or (j + dj < 0):
                    continue
                quad(m, [p[e0], p[e1], w[e1], w[e0]], "thatch", [col(p[e0], 0.8), col(p[e1], 0.8), col(w[e1], 0.35), col(w[e0], 0.35)], out, [(0, 0), (0.25, 0), (0.25, -0.15), (0, -0.15)])
                if gone and j + dj < len(ts) - 1:
                    straw(m, rng, (p[e0] + p[e1]) / 2, out * 0.8 - UP * 0.4, 0.7, 0.45)
    for _ in range(fringe):
        a = rng.uniform(0, math.tau)
        if ok(int(a / math.tau * n), len(ts) - 2):
            straw(m, rng, pt(a, 0.98) - UP * thick * 0.5, flat(a) * 0.4 - UP, 0.4, rng.uniform(0.2, 0.35))
    if knot:
        lathe(m, pt(0, 0) - UP * 0.25, [(0.4, -0.05), (0.34, 0.2), (0.13, 0.42), (0.11, 0.5), (0.2, 0.75), (0.1, 0.82), (0, 0.78)], lambda co, nn: col(co, 0.85), "thatch", n=8)
    return lambda x, y: hgt(math.atan2(y - cy, x - cx), min(1.0, math.hypot(x - cx, y - cy) / r)) - thick * 0.8


# ================================================================ the ruins

def cruck(m, rng, x, half, h, tilt=0.0, wd=0.26, tint=BLACK, broke=0.0, collar=True, y0=0.0):
    """A pair of curved oak blades, the bones of an old house. tilt = it leans along X; broke = one blade is snapped at that height."""
    k0 = len(m.verts)
    for sg in (-1, 1):
        pts = [V((x, sg * half * a, h * b)) for a, b in ((1.0, -0.04), (0.98, 0.22), (0.84, 0.48), (0.46, 0.77), (-0.03, 1.02))]
        if broke and sg > 0:
            n = 3 if broke > 0.5 else 2
            beam(m, rng, pts[:n + 1], wd, wd * 0.8, up=X, tint=tint, jag=0.3)
        else:
            beam(m, rng, pts, wd, wd * 0.8, up=X, tint=tint, taper_=0.8)
    if collar and not broke:
        stick(m, rng, (x + 0.05, -half * 0.7, h * 0.62), (x + 0.05, half * 0.7, h * 0.62), wd * 0.8, tint=tint)
    warp(m, k0, lambda p: (x + (p.x - x) + p.z * math.sin(tilt), p.y + y0, p.z * math.cos(tilt)))


def ruin_door(rng):
    """One gable with its chimney still stands; in the front, where the wall has gone, the door is still shut in its frame."""
    m = M()
    x0, x1, y0, y1 = -3.6, 3.9, -2.3, 2.3
    g = Wall((x0, y1), (x0, y0), 1, 0.55, [(1.0, 1.55, 2.9, 3.6)], 0.05, 3)
    gn = broken(rng, -0.7, 0.25, 0.8)
    g.top = lambda t: 2.5 + 2.75 * (1 - abs(t - 2.3) / 2.3) + gn(t) * 0.6
    blocks(m, rng, g, 0.4, (0.5, 0.95))
    for a, b, lo, hi, hole in (((x0, y0), (0.4, y0), 0.7, 2.6, [(1.5, 2.3, 0.9, 1.8)]), ((2.4, y0), (x1, y0), 0.3, 1.1, []), ((x1, y0), (x1, y1), 0.3, 1.3, []), ((x1, y1), (x0, y1), 0.2, 2.3, [])):
        w = Wall(a, b, 1, 0.5, hole, 0.05, rng.uniform(0, 9))
        t = broken(rng, lo, hi, 0.55)
        w.top = (lambda t_, w_, end: lambda q: t_(q) + (1.0 * ss(1.6, 0, abs((w_.a + w_.d * q).x - x0)) if end else 0))(t, w, True)
        blocks(m, rng, w, 0.38, (0.5, 0.95), loose=0.1)
        for h in hole:
            stick(m, rng, w.at(h[0] - 0.25, h[3] + 0.08, -0.2), w.at(h[1] + 0.25, h[3] + 0.05, -0.2), 0.3, 0.18, tint=BLACK)
    chimney(m, rng, x0 + 0.95, 0, 0, 5.9, 1.5, 0.95, 0.4, cap=False, ruin=0.7)  # breast
    quad(m, [V((x0 + 1.72, y, z)) for y, z in ((-0.42, 0.1), (0.42, 0.1), (0.42, 0.95), (-0.42, 0.95))], "granite", DIM, X)
    stick(m, rng, (x0 + 1.76, -0.75, 1.05), (x0 + 1.76, 0.75, 1.02), 0.2, 0.22, tint=CHAR)
    f = Wall((0.4, y0), (2.4, y0), 2.2, 0.3)
    d = (0.45, 1.5, 0.0, 2.05)
    f.holes = [d]
    casing(m, rng, f, d, 0.2, False)
    for a, b in (((0.4, 1.95), (-0.35, 0.1)), ((1.55, 1.95), (2.3, 0.1))):  # struts, or it would lie down too
        stick(m, rng, f.at(a[0], a[1], -0.1), f.at(b[0], b[1], -0.9), 0.1, tint=WOODS)
    leaf(m, rng, f.at(0.53, 0, -0.05), f.d, 0.9, 1.96, tint="#8b9a94")
    sheaf(m, rng, f.at(0.98, 1.95, 0.12), f.n)
    stone(m, rng, f.at(0.98, 0.02, 0.45), (0.66, 0.32, 0.1), moss=0.5)
    floor(m, rng, x0 + 0.4, x1 - 0.3, y0 + 0.3, y1 - 0.3, k=0.55)
    heap(m, rng, 14, 3.2, 1.2, 1.4, 1.2, 0.26, h=0.4)
    heap(m, rng, 8, 3.6, -2.7, 1.0, 0.8, 0.24)
    stick(m, rng, (x0 + 0.3, -0.2, 4.7), (2.0, 1.1, 0.15), 0.18, 0.22, sag=0.15, tint=BLACK, jag=0.15)
    wreck(m, rng, 5, 0.8, 0.8, 1.4, 0.9, up=0.8)
    ivy_on(m, rng, g, 3.2, 4.6, 34, 1.2)
    foot(m, rng, ring_(x0, x1, y0, y1), 26)
    for _ in range(12):
        weed(m, rng, (rng.uniform(-2, 3.4), rng.uniform(-1.7, 1.8), 0.05), rng.uniform(0.5, 1.0), 2, "nettle", "nettle")
    return m


def ruin_burnt(rng):
    """Burnt out: black crucks round a cold chimney."""
    m = M()
    for x, tl, br in ((-3.4, -0.05, 0), (-1.1, 0.03, 0), (1.2, 0.07, 0.6), (3.5, 0.22, 0)):
        cruck(m, rng, x, 2.35, 4.9, tl, 0.27, CHAR, br)
    stick(m, rng, (-4.1, 0, 4.98), (0.75, 0.05, 4.98), 0.2, sag=0.16, tint=CHAR, jag=0.3)
    stick(m, rng, (4.5, 0.1, 4.85), (0.9, 1.6, 0.1), 0.18, tint=CHAR, jag=0.2)
    for sg, a, b in ((-1, -3.4, 0.2), (1, -3.4, 1.4)):
        stick(m, rng, (a - 0.4, sg * 2.05, 2.4), (b, sg * 2.05, 2.35), 0.16, 0.18, tint=CHAR, jag=0.25)
    for k in range(7):  # what is left of the rafters
        x = -3.8 + k * 0.62
        sg = rng.choice((-1, 1))
        t = rng.uniform(0.25, 0.75)
        a, b = V((x, 0, 5.05)), V((x + 0.05, sg * 2.5, 2.2))
        stick(m, rng, a if k % 2 else b, a.lerp(b, t), 0.1, 0.12, tint=CHAR, jag=0.2)
    for w, lo, hi in ((Wall((-3.8, -2.6), (3.9, -2.6), 1, 0.5, [(3.3, 4.3, -1, 3)]), 0.4, 0.95), (Wall((3.9, -2.6), (3.9, 2.6), 1, 0.5), 0.3, 0.9), (Wall((3.9, 2.6), (-3.8, 2.6), 1, 0.5), 0.35, 1.1), (Wall((-3.8, 2.6), (-3.8, -2.6), 1, 0.5), 0.6, 1.9)):
        w.top = broken(rng, lo, hi, 0.6)
        blocks(m, rng, w, 0.34, (0.45, 0.95), base="#aaa59c")
    chimney(m, rng, 0.1, 0.55, 0, 5.4, 1.15, 0.95, 0.36, base="#a39d95", cap=False, ruin=0.7)
    quad(m, [V((x, 0.05, z)) for x, z in ((-0.36, 0.1), (0.36, 0.1), (0.36, 0.85), (-0.36, 0.85))], "granite", DIM, (0, -1, 0))
    floor(m, rng, -3.6, 3.7, -2.4, 2.4, k=0.22)
    wreck(m, rng, 12, 0.6, 0, 2.6, 1.6, tint=CHAR, up=0.7)
    heap(m, rng, 8, 2.8, 0.6, 1.0, 1.2, 0.2, 0.3)
    # an iron bed frame nobody carried out
    for x in (1.7, 2.9):
        for y in (-1.9, -0.95):
            stick(m, rng, (x, y, 0), (x, y, 0.95 if x < 2 else 0.6), 0.05, tint="#4a4644")
        for z in (0.35, 0.9 if x < 2 else 0.56):
            stick(m, rng, (x, -1.9, z), (x, -0.95, z), 0.04, tint="#4a4644", ends=False)
    for y in (-1.9, -0.95):
        stick(m, rng, (1.7, y, 0.35), (2.9, y, 0.35), 0.05, tint="#4a4644", ends=False)
    foot(m, rng, ring_(-3.9, 4, -2.7, 2.7), 30)
    for _ in range(12):  # willowherb and bracken like burnt ground
        weed(m, rng, (rng.uniform(-3, 3.4), rng.uniform(-2, 2), 0.05), rng.uniform(0.5, 0.95), 1, "fern", "fern")
    return m


def ruin_stair(rng):
    """The corner of a two-storey house: a stair goes up to a scrap of floor where a table still stands."""
    m = M()
    x0, x1, y0, y1 = -2.9, 2.9, -2.6, 2.6
    b = Wall((x1, y1), (x0, y1), 1, 0.55, [(1.3, 2.05, 0.95, 1.8), (3.7, 4.4, 3.4, 4.3)], 0.05, 1)
    l = Wall((x0, y1), (x0, y0), 1, 0.55, [(1.6, 2.35, 3.4, 4.3)], 0.05, 5)
    n1, n2 = broken(rng, 0, 1, 0.8), broken(rng, 0, 1, 0.8)
    b.top = lambda q: max(0.5, 0.6 + 5.2 * ss(0.2, 4.4, q) + n1(q) * 0.7)
    l.top = lambda q: 5.9 - 4.7 * ss(1.0, 5.2, q) + n2(q) * 0.6
    fr = Wall((x0, y0), (x1, y0), broken(rng, 0.25, 1.1), 0.5, [(2.4, 3.4, -1, 3)], 0.05, 9)
    rt = Wall((x1, y0), (x1, y1), broken(rng, 0.2, 0.9), 0.5, (), 0.05, 12)
    for w in (b, l, fr, rt):
        blocks(m, rng, w, 0.4, (0.5, 1.0), loose=0.08)
        for h in w.holes:
            if h[2] > 0:
                stick(m, rng, w.at(h[0] - 0.25, h[3] + 0.09, -0.27), w.at(h[1] + 0.25, h[3] + 0.09, -0.27), 0.42, 0.18, tint=BLACK)
    bars(m, rng, b, b.holes[1], depth=-0.25, broken_=(("z", 0),))
    # stair along the back wall, up to the left
    n, zt = 11, 2.75
    P_ = lambda t: V((2.0 - 2.75 * t, 1.5, 0.05 + zt * t))  # noqa: E731
    for y in (1.05, 1.95):
        beam(m, rng, [P_(0) + V((0.15, y - 1.5, 0)), P_(1) + V((-0.1, y - 1.5, 0))], 0.07, 0.28, tint=BLACK)
    for k in range(n):
        if k not in (3, 7):
            p = P_((k + 0.8) / n)
            board(m, rng, p + V((0, -0.52, 0)), p + V((0, 0.5, rng.uniform(-0.03, 0.03))), 0.28, 0.025, UP, WOODS)
    # the scrap of the upper floor
    for y in (-0.4, 0.7, 1.75):
        stick(m, rng, (x0 + 0.1, y, 2.6), (-0.4 + rng.uniform(-0.3, 0.9), y, 2.56), 0.16, 0.2, tint=BLACK, jag=0.2)
    for k in range(7):
        x = x0 + 0.35 + 0.3 * k
        board(m, rng, (x, 2.05, 2.74), (x + rng.uniform(-0.05, 0.05), -0.45 - rng.uniform(-0.5, 0.35) + 0.18 * k, 2.72 - 0.02 * k), 0.28, 0.025, UP, WOODS, jag=0.1)
    c = V((-2.05, 0.75, 2.76))  # table and a chair pushed back
    for a, d in ((-0.35, -0.28), (0.35, -0.28), (-0.35, 0.28), (0.35, 0.28)):
        stick(m, rng, c + V((a, d, 0)), c + V((a, d, 0.7)), 0.06, tint=WOODS, ends=False)
    for k in (-1, 0, 1):
        board(m, rng, c + V((-0.48, k * 0.23, 0.72)), c + V((0.48, k * 0.23, 0.72)), 0.22, 0.02, UP, PALEWOOD)
    candle_in(m, rng, c + V((0.1, 0.05, 0.74)), 0.1)
    # ragged rafters over it
    for k in range(4):
        y = -0.3 + k * 0.75
        stick(m, rng, (x0 + 0.1, y, 5.2 - 0.1 * k), (x0 + 1.5 + rng.uniform(-0.3, 0.7), y, 6.5), 0.11, 0.14, tint=BLACK, jag=0.2)
    stick(m, rng, (x0 + 0.9, -0.7, 5.85), (x0 + 0.95, 2.5, 5.95), 0.14, tint=BLACK, jag=0.2)
    heap(m, rng, 16, 1.6, -0.4, 1.6, 1.4, 0.27, h=0.5)
    heap(m, rng, 8, 3.3, 2.4, 1.0, 1.0, 0.25)
    wreck(m, rng, 6, 0.6, -0.8, 1.6, 1.0, up=0.9)
    floor(m, rng, x0 + 0.4, x1 - 0.3, y0 + 0.3, y1 - 0.4, k=0.5)
    ivy_on(m, rng, b, 4.9, 5.2, 28, 1.0)
    ivy_on(m, rng, l, 1.3, 5.0, 24, 1.0)
    foot(m, rng, ring_(x0, x1, y0, y1), 28)
    return m


def ruin_roof(rng):
    """The walls gave way and the great thatch sat down on the ground, like a beast asleep; the chimney looks out of its back."""
    m = M()
    R = Roof(8.6, 3.4, 3.4, 3.0, 0.28, dips=((1.6, 0.75, 1.5), (-2.4, 0.2, 1.2)), hips=(0.35, 0.5), steep=1.3, curve_=0.95, wob=0.3, seed=rng.uniform(0, 50), brow=(-1.7, 0.75, 1.0, -1))
    gone = lambda x, y: (x - 2.1) ** 2 / 1.0 + (y + 1.3) ** 2 / 1.1 < 1 or (x > 3.0 and y > 1.6 + 0.6 * nz(x, y))  # noqa: E731
    thatch(m, rng, R, 0.36, gone=gone, moss=0.85, ridge="turf", tufts=34, fringe=34)
    rafters(m, rng, R.slope(-1), 0.7, 0.12, 0.42, gone, tail=0.35, whole=0.6, battens=4)
    rafters(m, rng, R.slope(1), 1.2, 0.12, 0.42, gone, tail=0.5, only=lambda x: x > 1)
    warp(m, 0, lambda p: (p.x, p.y + 0.12 * p.z, p.z + 0.07 * p.x * (p.z > 0.6) * 0.4))
    chimney(m, rng, -0.5, 0.75, 0, 4.7, 1.0, 0.85, 0.34, cap=False, ruin=0.6)
    quad(m, [V((x, y, 0.06)) for x, y in ((-3.4, -2.9), (3.6, -2.7), (3.4, 2.4), (-3.4, 2.6))], "planks", DIM, UP)
    quad(m, [V((-2.5, -2.1, 0.0)), V((-0.9, -2.1, 0.0)), V((-0.9, -2.1, 1.3)), V((-2.5, -2.1, 1.3))], "planks", DIM, (0, -1, 0))
    for x, t in ((-2.35, 0.1), (-1.05, -0.06)):  # the door frame under the raised brow
        stick(m, rng, (x, -3.05, -0.1), (x + t, -2.95, 1.2), 0.18, tint=BLACK)
    stick(m, rng, (-2.6, -3.0, 1.18), (-0.8, -3.0, 1.1), 0.2, 0.16, tint=BLACK)
    leaf(m, rng, V((-0.75, -3.55, 0)), V((1, 0.2, 0)), 0.9, 1.5, 0.02, WOODS)
    for a, b, lo, hi in (((-4.0, -3.4), (-2.6, -3.5), 0.2, 0.7), ((4.2, -0.5), (4.3, 2.9), 0.25, 0.9), ((3.6, 3.4), (-2.0, 3.6), 0.15, 0.55)):
        blocks(m, rng, Wall(a, b, broken(rng, lo, hi), 0.45), 0.3, (0.4, 0.8), moss=0.7)
    heap(m, rng, 8, 4.2, -2.4, 0.9, 0.9, 0.24)
    foot(m, rng, ring_(-4.3, 4.4, -3.4, 3.5), 40, 0.2)
    return m


def gen_croft_ruin(rng, v):
    return (ruin_door, ruin_burnt, ruin_stair, ruin_roof)[v](rng)


# ================================================================ barns

def posts_in(m, rng, xs, y, z):
    """Arcade posts inside a barn, with braces."""
    for x in xs:
        for sg in (-1, 1):
            stick(m, rng, (x, sg * y, 0), (x, sg * y, z), 0.24, tint=BLACK, ends=False)
            stick(m, rng, (x, sg * y, z * 0.68), (x, sg * (y - 0.9), z), 0.15, tint=BLACK, ends=False)
        stick(m, rng, (x, -y - 0.2, z), (x, y + 0.2, z), 0.22, tint=BLACK, ends=False)


def barn_great(rng):
    """The tithe barn: black boards under a mountain of thatch, the great doors of its porch left open."""
    m = M()
    R = Roof(14.6, 4.5, 4.5, 7.9, 2.35, dips=((2.6, 0.55, 2.4), (-4.4, 0.25, 1.4)), hips=(4.7, 4.3), steep=1.6, curve_=1.1, seed=rng.uniform(0, 50), wob=0.12)
    porch = lambda x, y: abs(x) < 1.45 and y < -2.3  # noqa: E731
    gone = lambda x, y: porch(x, y) or (x - 4.2) ** 2 / 1.5 + (y + 2.2) ** 2 / 0.8 < 1  # noqa: E731
    thatch(m, rng, R, 0.42, 0.72, gone=gone, moss=0.55, ridge="riders", tufts=14, fringe=30)
    rafters(m, rng, R.slope(-1), 0.8, 0.13, 0.5, lambda x, y: gone(x, y) and x > 2, only=lambda x: 2.6 < x < 5.8, battens=6)
    bx = box(rng, -6.6, 6.6, -4.0, 4.0, R.under, 0.1, f=[(5.0, 8.2, -1, 9), (10.9, 11.5, 0.9, 2.0)], b=[(5.7, 7.5, 0.0, 2.3)], l=[(3.7, 4.3, 3.6, 4.3)], bulge=0.03)
    for k, w in enumerate(bx):
        boarded(m, rng, w, (0.24, 0.42), BLACK if k % 2 else WOODS, miss=0.035, z0=0.55, slack=0.03, off=-0.05)
        pl = Wall((w.a - w.d * 0.12 + w.n * 0.12).xy, (w.b + w.d * 0.12 + w.n * 0.12).xy, 0.62, 0.4, [h for h in w.holes if h[2] <= 0], 0.05, 3)
        shell(m, rng, pl, "granite", "#8e8a82", step=2.0, ends=True)
        faced(m, rng, pl, 0.3, (0.45, 0.95), 0.06, 0.55)
    for x in (-6.6, 6.6):
        for y in (-4.0, 4.0):
            stick(m, rng, (x, y, 0.5), (x, y, 2.3), 0.24, tint=BLACK, ends=False)
    posts_in(m, rng, (-4.0, -1.6, 1.6, 4.3), 2.4, 4.4)
    floor(m, rng, -6.5, 6.5, -3.9, 3.9, k=0.24)
    s = M()  # the porch, its ridge towards the front
    Q = Roof(5.4, 2.35, 2.35, 5.75, 3.55, dips=((-1.8, 0.12, 1.0),), hips=(5.0, None), steep=1.4, seed=rng.uniform(0, 50))
    thatch(s, rng, Q, 0.36, moss=0.5, ridge="riders", fringe=12, tufts=4)
    w0 = Wall((-2.05, 1.8), (-2.05, -1.8), lambda t: Q.under(-2.05, 1.8 - t), 0.1, [(0.25, 3.35, -1, 3.5)], 0.02)
    w1, w2 = Wall((-2.05, -1.8), (1.4, -1.8), lambda t: Q.under(t - 2.05, -1.8), 0.1, (), 0.02), Wall((1.4, 1.8), (-2.05, 1.8), lambda t: Q.under(1.4 - t, 1.8), 0.1, (), 0.02)
    for w in (w0, w1, w2):
        boarded(s, rng, w, (0.24, 0.4), WOODS, miss=0.02, z0=0.1, off=-0.05)
    casing(s, rng, w0, (0.25, 3.35, 0, 3.5), 0.26, False, over=0.2)
    leaf(s, rng, w0.at(0.32, 0, 0.12), (w0.n + w0.d * -0.45), 1.52, 3.35, tint=WOODS)
    leaf(s, rng, w0.at(3.28, 0, 0.12), (w0.n * 0.75 + w0.d * 0.75), 1.52, 3.35, tint=WOODS, miss=(2,), droop=0.07)
    put(m, s, 0, -4.6 - 0.35, 0, math.pi / 2)
    for x, y, z in ((-1.0, -3.6, 0.0), (0.9, -3.0, 0), (1.4, 0.8, 0)):
        thatch_heap(m, rng, (x + 2.2 * (y > 0), y + 2.5, 0.0), 0.9, 0.55, 0.8, moss=0.1, fr=6)
    foot(m, rng, [(1.9, -6.6), (2.0, -4.3), (6.8, -4.2), (6.8, 4.2), (-6.8, 4.2), (-6.8, -4.2), (-2, -4.3), (-1.9, -6.6)], 40)
    return m


def barn_stone(rng):
    """A tall stone barn with slits for the wind and holes for the doves; the slates are going."""
    m = M()
    R = Roof(11.6, 3.35, 3.35, 7.3, 4.1, dips=((1.0, 0.35, 2.2),), curve_=1.02, seed=rng.uniform(0, 50), wob=0.06)
    n0 = rng.uniform(0, 50)
    lay = lambda x, y: y < 0 and (x + 3.0) ** 2 / 0.6 + (y + 1.6) ** 2 / 0.4 < 1  # noqa: E731
    gone = lambda x, y: lay(x, y) or (y < 0 and nz(x * 0.55 + n0, y * 0.7) + 0.1 * (x < 0) > 0.26) or (y > 0 and (x - 2.5) ** 2 / 2.6 + (y - 1.7) ** 2 / 0.7 < 1)  # noqa: E731
    gb = lambda x, y: lay(x, y) or (y > 0 and (x - 2.6) ** 2 / 1.3 + (y - 1.7) ** 2 / 0.35 < 1)  # noqa: E731
    for sg in (-1, 1):
        slate(m, rng, R.slope(sg), 0.52, 0.62, gone, 0.02, lay=gb)
        rafters(m, rng, R.slope(sg), 0.7, 0.12, 0.14, gb, only=(lambda x: -4.2 < x < -1.9) if sg < 0 else (lambda x: 1.0 < x < 4.2), battens=3)
    ridge_tiles(m, rng, R, miss=0.2)
    slit = lambda *xs: [(x, x + 0.24, z, z + 0.85) for x in xs for z in (1.2,)]  # noqa: E731
    dove = [(2.35 + 0.45 * i, 2.35 + 0.45 * i + 0.24, 5.0 + 0.5 * j, 5.24 + 0.5 * j) for j, r_ in enumerate((3, 2)) for i in range(r_)]
    ws = box(rng, -5.4, 5.4, -2.8, 2.8, lambda x, y: R.under(x, y) + 0.05, 0.6, f=[(3.9, 6.7, 0.0, 3.3)] + slit(1.0, 2.4, 8.0, 9.4), b=slit(1.0, 3.0, 5.2, 7.5, 9.3), l=dove, r=[(2.3, 3.2, 2.9, 4.4)] + slit(0.9), bulge=0.07)
    f = ws[0]
    for w in ws:
        shell(m, rng, w, "granite", "#8e8a82", 0.2, step=1.8)
        faced(m, rng, w, 0.45, (0.6, 1.2), 0.07)
    casing(m, rng, f, f.holes[0], 0.24, False, over=0.35)
    casing(m, rng, ws[1], ws[1].holes[0], 0.14)
    for h in dove:
        board(m, rng, ws[3].at(h[0] - 0.05, h[2] - 0.03, 0.12), ws[3].at(h[1] + 0.05, h[2] - 0.03, 0.12), 0.2, 0.02, UP, back=True)
    leaf(m, rng, f.at(4.0, 0, 0.1), (f.n - f.d * 0.35), 1.34, 3.1, tint=WOODS, miss=(4,), droop=0.05)
    k0 = len(m.verts)
    leaf(m, rng, V((0, 0, 0)), X, 1.34, 3.1, 0, WOODS)  # the other leaf lies in the grass
    q = rot(z=0.3) @ rot(x=-math.pi / 2 + 0.05)
    warp(m, k0, lambda p: q @ V(p) + V((1.7, -6.4, 0.1)))
    for x in (-5.0, -2.2, 2.3, 5.0):  # buttresses
        for j, (dp, zt) in enumerate(((0.75, 1.1), (0.5, 2.3))):
            stone(m, rng, (x, -2.8 - dp / 2 + 0.05, zt - 0.6), (0.32, dp / 2, 0.62), moss=0.5, jit=0.03)
    # wing of the winch
    stick(m, rng, ws[1].at(2.75, 4.75, -0.3), ws[1].at(2.75, 4.85, 1.1), 0.16, 0.2, tint=BLACK)
    beam(m, rng, [ws[1].at(2.75, 4.75, 0.95), ws[1].at(2.75, 2.2, 0.95)], 0.03, tint="#9a8c70")
    floor(m, rng, -5.0, 5.0, -2.5, 2.5, k=0.22)
    posts_in(m, rng, (-1.6, 1.6), 1.9, 3.9)
    ivy_on(m, rng, ws[1], 4.6, 5.0, 26, 0.9, size=(0.55, 0.9))
    ivy_on(m, rng, f, 10.3, 4.2, 20, 0.8, size=(0.55, 0.9))
    foot(m, rng, ring_(-5.6, 5.6, -3.2, 2.9), 34)
    return m


def barn_down(rng):
    """The third barn lies on its side: its crucks lean on one another like the ribs of a stranded boat."""
    m = M()
    xs = (-5.4, -3.0, -0.6, 1.9, 4.6)
    tl = (0.02, 0.1, 0.26, 0.5, 0.92)
    for k, (x, t) in enumerate(zip(xs, tl)):
        cruck(m, rng, x, 3.3, 6.6, t, 0.32, BLACK, 0.7 if k == 3 else 0)
    ap = [V((x + 6.6 * math.sin(t), 0, 6.62 * math.cos(t))) for x, t in zip(xs, tl)]
    beam(m, rng, [ap[0] - X * 0.7, ap[0], ap[1], ap[2]], 0.22, tint=BLACK, jag=0.25)
    stick(m, rng, ap[2] + V((0.6, 0.4, -0.7)), ap[4] + V((-0.2, 0.6, 0.0)), 0.2, sag=0.2, tint=BLACK, jag=0.2)
    side = lambda k, t: V((xs[k], 0, 0)) + V((6.6 * (0.48 if t < 0.5 else 0.77) * math.sin(tl[k]), 0, 6.6 * (0.48 if t < 0.5 else 0.77) * math.cos(tl[k])))  # noqa: E731
    for sg in (-1, 1):
        for t, yy in ((0.3, 2.95), (0.7, 1.65)):
            n = 5 if sg > 0 else 4
            pts = [side(k, t) + V((0, sg * yy, 0.05)) for k in range(n)]
            beam(m, rng, [pts[0] - X * 0.6] + pts, 0.17, tint=BLACK, jag=0.2)
    # the west end keeps a last piece of roof and its boards
    R = Roof(3.6, 3.75, 3.75, 6.75, 2.0, dips=((1.8, 0.35, 1.2),), hips=(4.9, None), steep=1.6, curve_=0.82, seed=rng.uniform(0, 50), wob=0.1)
    g = lambda x, y: x > 0.2 + 1.3 * nz(y * 0.8, 2) + 0.18 * y  # noqa: E731
    s = M()
    thatch(s, rng, R, 0.4, 0.6, gone=g, moss=0.6, ridge=None, fringe=12)
    for sg in (-1, 1):
        rafters(s, rng, R.slope(sg), 0.7, 0.12, 0.46, g, whole=0.5, battens=4)
    put(m, s, -4.9, 0, 0)
    w = Wall((-6.1, 3.2), (-6.1, -3.2), lambda t: R.under(-1.2, 3.2 - t), 0.1, [(2.2, 4.2, 0, 2.9)], 0.03)
    boarded(m, rng, w, (0.26, 0.42), WOODS, miss=0.1, z0=0.3, slack=0.04, off=-0.05)
    casing(m, rng, w, w.holes[0], 0.24, False)
    leaf(m, rng, w.at(2.3, 0, 0.1), (w.n + w.d * 0.2), 0.95, 2.7, miss=(1,), droop=0.08)
    for a, b, lo, hi in (((-6.2, -3.5), (5.2, -3.5), 0.25, 0.9), ((5.2, 3.5), (-6.2, 3.5), 0.3, 1.0), ((5.4, -3.4), (5.4, 3.4), 0.2, 1.1)):
        blocks(m, rng, Wall(a, b, broken(rng, lo, hi, 0.45), 0.5), 0.36, (0.5, 1.0), moss=0.6, loose=0.15)
    thatch_heap(m, rng, (1.3, -1.6, 0), 2.6, 1.15, 0.75, 16, 0.7)
    thatch_heap(m, rng, (4.9, 1.3, 0), 2.3, 0.9, 0.9, 14, 0.7)
    wreck(m, rng, 14, 2.0, 0.2, 3.6, 2.4, ln=(1.6, 3.6), wd=0.16, up=1.5)
    for _ in range(26):
        weed(m, rng, (rng.uniform(-4, 5), rng.uniform(-3, 3), 0.1), rng.uniform(0.5, 1.0), 1, *(("nettle", "nettle") if rng.random() < 0.5 else (None, "grass_tall")))
    foot(m, rng, ring_(-6.3, 5.5, -3.6, 3.6), 34)
    return m


def gen_croft_barn(rng, v):
    return (barn_great, barn_stone, barn_down)[v](rng)


# ================================================================ byres, sheds and small houses for beasts and grain

def byre_open(rng):
    """A cow byre open to the yard: stalls, a manger, one post gone and the slates coming down with it."""
    m = M()
    R = Roof(9.0, 1.5, 3.2, 3.7, 2.55, 1.75, dips=((2.6, 0.5, 1.1), (-2, 0.1, 1.5)), curve_=1.0, seed=rng.uniform(0, 50), wob=0.05)
    g = lambda x, y: y > 0.2 and (x - 2.7) ** 2 / 0.9 + (y - 1.3) ** 2 / 0.5 < 1  # noqa: E731
    for sg in (-1, 1):
        S = R.slope(sg)
        f0 = S.f
        S.f = lambda x, q, f_=f0, k=sg, Q=S.Q: f_(x, q) - UP * (0.55 * math.exp(-((x - 2.4) / 1.1) ** 2) * max(0, q / Q) if k < 0 else 0)
        slate(m, rng, S, 0.44, 0.54, g if sg > 0 else None, 0.035, 0.1)
        rafters(m, rng, S, 0.9, 0.12, 0.13, g if sg > 0 else None, battens=3 if sg > 0 else 0)
    ridge_tiles(m, rng, R)
    top = lambda x, y: R.under(x, y) + 0.05  # noqa: E731
    f, r, b, l = box(rng, -4.2, 4.2, -1.1, 2.75, top, 0.45, b=[(1.5, 1.9, 0.8, 1.2), (5.6, 6.0, 0.8, 1.2)], ridge=1.1)
    for w in (r, b, l):
        shell(m, rng, w, "granite", "#8e8a82", 0.3, step=1.5, ends=True)
        faced(m, rng, w, 0.36, (0.48, 0.95), 0.07)
    stick(m, rng, (-4.3, -1.15, 2.38), (1.4, -1.15, 2.3), 0.2, 0.22, sag=0.06, tint=BLACK)
    stick(m, rng, (1.4, -1.15, 2.3), (3.0, -1.2, 1.75), 0.2, 0.22, tint=BLACK, jag=0.2)
    for x in (-2.1, 0.0, 1.35, 4.1):
        stone(m, rng, (x, -1.15, 0.05), (0.22, 0.22, 0.16), moss=0.5)
        stick(m, rng, (x, -1.15, 0.15), (x + rng.uniform(-0.05, 0.05), -1.15, 2.3), 0.2, tint=BLACK)
    stick(m, rng, (2.5, -2.0, 0.1), (3.6, -0.8, 0.25), 0.2, tint=BLACK, jag=0.15)  # the post that gave way
    for x in (-2.1, 0.0, 2.1):  # stalls
        n = 2 if x > 2 else 4
        for k in range(n):
            board(m, rng, (x, -0.7, 0.3 + k * 0.27), (x, 2.2, 0.32 + k * 0.27), 0.25, 0.022, X, WOODS, jag=0.05)
        stick(m, rng, (x, -0.7, 0), (x, -0.75, 1.5), 0.15, tint=BLACK)
    for x0, x1 in ((-3.7, -2.2), (-2.0, -0.1), (0.1, 2.0)):  # mangers with a hay rack over them
        board(m, rng, (x0, 1.75, 0.5), (x1, 1.75, 0.5), 0.36, 0.025, V((0, -1, 0.35)), WOODS)
        board(m, rng, (x0, 1.98, 0.36), (x1, 1.98, 0.36), 0.42, 0.025, UP, WOODS)
        for k in range(4):
            x = x0 + 0.2 + (x1 - x0 - 0.4) * k / 3
            stick(m, rng, (x, 2.25, 1.0), (x, 1.85, 1.6), 0.045, tint=PALEWOOD, ends=False)
        stick(m, rng, (x0, 1.85, 1.6), (x1, 1.85, 1.6), 0.07, tint=PALEWOOD)
    floor(m, rng, -4, 4, -1.0, 2.5, k=0.35)
    foot(m, rng, ring_(-4.3, 4.3, -1.3, 2.9), 26)
    heap(m, rng, 5, 3.4, -1.9, 0.8, 0.5, 0.2)
    return m


def wattle(m, rng, w, tint="#c9c0b4", z0=-0.1, back=True, inner=0.25):
    """Woven wall on stakes that stand proud of it."""
    shell(m, rng, w, "wicker", tint, inner, z0, uv=1.1, step=1.0, ends=True)
    n = max(2, round(w.len / 0.75))
    for k in range(n + 1):
        x = w.len * k / n
        if not w.open(x, 0.5):
            pole(m, rng, w.at(x, z0, 0.02), w.at(x + rng.uniform(-0.05, 0.05), w.top(x) + rng.uniform(0.0, 0.12), 0.02), 0.05, WOODS)


def byre_wattle(rng):
    """Round-ended byre of woven hazel; the daub has washed off. Something has pushed its way out through the wall."""
    m = M()
    R = Roof(8.0, 2.75, 2.75, 4.3, 1.55, dips=((-1.2, 0.3, 1.5),), hips=(1.6, 1.6), steep=1.5, curve_=1.15, seed=rng.uniform(0, 50), wob=0.12, brow=(2.0, 0.8, 0.45, -1))
    g = lambda x, y: y > 0 and (x + 1.2) ** 2 / 0.7 + (y - 1.5) ** 2 / 0.4 < 1  # noqa: E731
    thatch(m, rng, R, 0.36, gone=g, moss=0.65, ridge="riders", tufts=14)
    rafters(m, rng, R.slope(1), 0.7, 0.11, 0.4, g, only=lambda x: -2.6 < x < 0.3, battens=3)
    x, y, c = 3.35, 2.1, 1.0
    pts = [(-x + c, -y), (x - c, -y), (x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c)]
    ws = chain(pts, R.under, 0.14, {0: [(3.85, 4.75, 0, 1.75), (0.75, 1.9, -1, 1.05)]}, 0.07)
    for w in ws:
        wattle(m, rng, w)
    casing(m, rng, ws[0], ws[0].holes[0], 0.17, False)
    leaf(m, rng, ws[0].at(3.9, 0, 0.06), (ws[0].n - ws[0].d * 0.5), 0.84, 1.65, droop=0.08)
    for k in range(11):  # torn withies bent outwards round the hole
        a = rng.uniform(0, math.pi)
        p = ws[0].at(1.32 + math.cos(a) * 0.55, 0.1 + math.sin(a) * 0.9, 0)
        q = p + V((-math.cos(a) * 0.25, -rng.uniform(0.25, 0.6), -math.sin(a) * 0.2 - 0.05))
        pole(m, rng, p, q, 0.025, WOODS, 4, 2)
    for k in range(5):
        stone(m, rng, V((*pts[(k * 3) % 8], 0.05)), (0.3, 0.24, 0.16), rng.uniform(0, 3), moss=0.6)
    floor(m, rng, -3.0, 3.0, -1.7, 1.7, k=0.25)
    foot(m, rng, pts + [pts[0]], 30)
    return m


def gen_croft_byre(rng, v):
    return (byre_open, byre_wattle)[v](rng)


def shed_cart(rng):
    """An open cart shed under boards; one corner has come down to the ground."""
    m = M()
    S = Slope(lambda x, q: V((x, -1.9 + 3.9 * q / 4.1, 2.95 - 1.15 * q / 4.1 - 2.2 * ss(0.8, 3.2, x) ** 1.3 * ss(4.1, 0, q) + 0.04 * nz(x * 2, q))), -2.7, 2.9, 4.1)
    g = lambda x, y: (x + 0.8) ** 2 / 0.16 + (y - 0.3) ** 2 / 1.4 < 1  # noqa: E731
    shakes(m, rng, S, (0.24, 0.4), g, 0.05, segs=2, moss=0.55)
    for q in (0.25, 2.0, 3.9):
        beam(m, rng, [S.f(-2.75 + 5.7 * k / 5, q) - UP * 0.12 for k in range(6)], 0.14, 0.16, tint=BLACK)
    for x, y in ((-2.45, -1.65), (0.2, -1.65)):
        stick(m, rng, (x, y, -0.1), (x + 0.04, y, S.f(x, 0.25).z - 0.18), 0.18, tint=BLACK)
        stick(m, rng, (x + 0.02, y, 1.9), (x + 0.6, y, S.f(x + 0.6, 0.25).z - 0.2), 0.11, tint=BLACK, ends=False)
    stick(m, rng, (2.3, -2.3, 0.05), (0.7, -1.2, 0.6), 0.18, tint=BLACK, jag=0.2)
    under = lambda x, y: S.f(x, (y + 1.9) / 3.9 * 4.1).z - 0.12  # noqa: E731
    f, r, b, l = box(rng, -2.5, 2.6, -1.7, 1.75, under, 0.08, bulge=0.03)
    boarded(m, rng, b, (0.22, 0.36), WOODS, 0.012, 0.05, 0.05)
    boarded(m, rng, l, (0.22, 0.36), WOODS, 0.012, 0.12, 0.05)
    for k in range(3):
        board(m, rng, r.at(0.9, 0.3 + 0.3 * k, 0), r.at(3.4, 0.35 + 0.3 * k, 0), 0.27, 0.022, r.n, WOODS, jag=0.1)
    w = V((-1.55, 0.6, 0.62))  # a wheel left inside, waiting for its cart
    tube(m, [w + V((math.cos(a) * 0.6, 0.25 + 0.2 * math.sin(a), math.sin(a) * 0.6)) for a in [math.tau * k / 12 for k in range(13)]], [0.045] * 13, "planks", sides=4, tex_w=9, colfn=lambda t, th, co: C("#5e5a55"))
    for k in range(4):
        a = math.pi * k / 4 + 0.2
        d = V((math.cos(a) * 0.58, 0.2 * math.sin(a), math.sin(a) * 0.58))
        stick(m, rng, w + V((0, 0.25, 0)) - d, w + V((0, 0.25, 0)) + d, 0.05, tint=WOODS, ends=False)
    foot(m, rng, ring_(-2.6, 2.7, -1.8, 1.9), 22)
    return m


def shed_tall(rng):
    """A narrow tool shed that leans on two props like an old man on sticks."""
    m = M()
    R = Roof(2.9, 1.35, 1.35, 3.95, 2.45, dips=((0.2, 0.1, 0.7),), curve_=1.0, seed=rng.uniform(0, 50), wob=0.03)
    for sg in (-1, 1):
        slate(m, rng, R.slope(sg), 0.3, 0.36, (lambda x, y: (x + 0.6) ** 2 / 0.12 + (y + 0.7) ** 2 / 0.12 < 1) if sg < 0 else None, 0.05, 0.12)
        for x in (-1.42, 1.42):
            verge(m, rng, R.slope(sg), x, 0.18)
    ridge_tiles(m, rng, R, w=0.17)
    ws = box(rng, -1.15, 1.15, -0.95, 0.95, R.under, 0.08, f=[(0.35, 1.15, 0.1, 1.95), (1.5, 1.95, 1.3, 1.75)], r=[(0.7, 1.2, 2.55, 2.95)], bulge=0.02)
    for k, w in enumerate(ws):
        boarded(m, rng, w, (0.18, 0.28), WOODS, 0.01, 0.03, 0.06, level=k in (1, 3), slack=0.02)
        shell(m, rng, w, "planks", "#2a2826", 0.4, 0.1, step=2)
    for x in (-1.13, 1.13):
        for y in (-0.93, 0.93):
            stick(m, rng, (x, y, 0), (x, y, 2.55), 0.15, tint=BLACK)
            stone(m, rng, (x, y, 0.02), (0.2, 0.2, 0.12), moss=0.5)
    casing(m, rng, ws[0], ws[0].holes[0], 0.11, False, over=0.08)
    leaf(m, rng, ws[0].at(0.4, 0, 0.08), (ws[0].n + ws[0].d * 0.35), 0.74, 1.8, 0.1, "#8b9a94", droop=0.08)
    for k in range(4):  # rake and scythe handles against the wall
        x = 1.35 + 0.18 * k
        pole(m, rng, ws[0].at(x, 0.0, 0.35 + 0.05 * k), ws[0].at(x + 0.12, 1.75 + 0.12 * (k % 2), 0.09), 0.024, PALEWOOD, 4, 1)
    floor(m, rng, -1.1, 1.1, -0.9, 0.9, 0.1, 0.2)
    lean(m, 0, 0.13, 0.02, 0)
    for y in (-0.6, 0.65):
        stick(m, rng, (2.55, y, -0.05), (1.42, y, 1.95), 0.13, tint=WOODS)
        stone(m, rng, (2.62, y, 0.04), (0.2, 0.22, 0.14), 0.3, moss=0.5)
    foot(m, rng, ring_(-1.2, 1.3, -1.0, 1.0), 14)
    return m


def shed_turf(rng):
    """A wood store dug half into its bank: boulders, a turf roof that has become a meadow, logs still stacked in front."""
    m = M()
    R = Roof(4.9, 1.9, 2.9, 2.55, 1.75, 0.15, dips=((0.7, 0.3, 0.9),), curve_=1.0, seed=rng.uniform(0, 50), wob=0.1)
    thatch(m, rng, R, 0.34, 0.6, moss=1.0, ridge=None, tufts=34, fringe=16, tint="#a9b09a")
    ws = box(rng, -2.1, 2.1, -1.45, 1.8, R.under, 0.55, f=[(1.55, 2.6, 0, 1.45)], bulge=0.1)
    for w in ws:
        shell(m, rng, w, "granite", "#7e7a72", 0.2, step=1.4)
        faced(m, rng, w, 0.42, (0.45, 0.95), 0.12, 0.7)
    casing(m, rng, ws[0], ws[0].holes[0], 0.2, False, over=0.35)
    leaf(m, rng, ws[0].at(2.52, 0, 0.06), (ws[0].n * 0.8 + ws[0].d * 0.7), 0.94, 1.4)
    floor(m, rng, -1.7, 1.7, -1.5, 1.6, k=0.2)
    for row in range(4):  # logs
        for k in range(5 - row):
            c = V((1.0 + 0.27 * k + 0.13 * row, -1.95, 0.13 + 0.23 * row))
            pole(m, rng, c + V((0, -0.32, 0)), c + V((0, 0.33, 0)), rng.uniform(0.11, 0.14), rng.choice((WOODS, PALEWOOD)), 6, 1, 0, 1.0)
    for x in (-1.7, -0.9):
        pole(m, rng, (x, -2.1, 0), (x, -1.75, 1.9), 0.06)
    foot(m, rng, ring_(-2.4, 2.4, -1.7, 2.8), 26, 0.3)
    return m


def gen_croft_shed(rng, v):
    return (shed_cart, shed_tall, shed_turf)[v](rng)


def staddle(m, rng, x, y, h=0.72, tip=0.0):
    """A mushroom of stone that keeps rats out of the grain."""
    c = stone_tint(rng, STONE, 0.5)
    ax = V((math.sin(tip), 0.03, math.cos(tip)))
    lathe(m, (x, y, -0.12), [(0.25, 0), (0.16, h - 0.1), (0.16, h - 0.04), (0.33, h - 0.02), (0.31, h + 0.07), (0.17, h + 0.14), (0, h + 0.15)], lambda co, n: c(co, max(0, n.z)), "granite", n=9, axis=ax, bump=0.05, seed=rng.uniform(0, 50))


def granary_box(rng):
    """The Reeve's granary on nine stone mushrooms. Its door has three locks; a sack was dropped on the steps."""
    m = M()
    fl = 0.82
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            staddle(m, rng, i * 1.75, j * 1.3)
    for y in (-1.3, 0, 1.3):
        stick(m, rng, (-2.15, y, fl - 0.03), (2.15, y, fl - 0.03), 0.22, 0.2, tint=BLACK)
    k0 = len(m.verts)
    R = Roof(5.2, 2.15, 2.15, 5.1, 3.05, dips=((-0.4, 0.2, 1.3),), hips=(4.2, 4.2), steep=1.7, curve_=1.12, seed=rng.uniform(0, 50), wob=0.08)
    thatch(m, rng, R, 0.34, 0.55, gone=lambda x, y: 0.55 < x < 1.8 and -1.42 < y < -0.62, moss=0.55, tufts=8, fringe=18)
    rafters(m, rng, R.slope(-1), 0.45, 0.09, 0.46, None, only=lambda x: 0.6 < x < 1.8, battens=5)
    ws = box(rng, -2.05, 2.05, -1.55, 1.55, R.under, 0.08, f=[(1.55, 2.5, fl + 0.12, 2.65)], r=[(1.3, 1.8, 3.1, 3.6)], bulge=0.02)
    for w in ws:
        boarded(m, rng, w, (0.24, 0.34), WOODS, 0.01, 0.0, z0=fl + 0.08, level=True, slack=0.012, back=False)
        shell(m, rng, w, "planks", "#2a2826", 0.4, fl, step=2)
        for x in (0.05, w.len / 2, w.len - 0.05):
            if not w.open(x, 1.5):
                stick(m, rng, w.at(x, fl + 0.05, 0.06), w.at(x, w.top(x), 0.06), 0.17, 0.12, up=w.n, tint=BLACK, ends=False)
    f = ws[0]
    casing(m, rng, f, f.holes[0], 0.14, over=0.1)
    leaf(m, rng, f.at(1.6, 0, 0.03), f.d, 0.85, 1.72, fl + 0.13, BLACK)
    for z in (1.35, 1.75, 2.15):
        board(m, rng, f.at(2.1, z, 0.1), f.at(2.6, z, 0.1), 0.07, 0.015, f.n, col=lambda *_: C("#5a5450"))
    board(m, rng, (-2.05, 0, fl + 0.07), (2.05, 0, fl + 0.07), 3.0, 0.03, UP, BLACK)
    warp(m, k0, lambda p: (p.x + 0.05 * (p.z - fl), p.y, p.z - 0.05 * (p.x + 2) * 0.5))
    for k in range(3):  # steps standing clear of the wall
        stone(m, rng, (0.0, -2.75 + 0.28 * k, 0.12 + 0.23 * k), (0.5, 0.17, 0.13 + 0.02 * k), moss=0.45)
        if k:
            stone(m, rng, (0.0, -2.75 + 0.28 * k, 0.05 + 0.1 * k), (0.46, 0.16, 0.12 * k), moss=0.45)
    lathe(m, (0.95, -2.6, 0.2), [(0, 0), (0.17, 0.02), (0.27, 0.2), (0.26, 0.5), (0.18, 0.72), (0.06, 0.8), (0.13, 0.92), (0, 0.9)], lambda co, nn: mulc(C("#a8a294"), 0.6 + 0.4 * max(0, nn.z)), "sack", n=9, axis=V((0.8, -0.5, 0.15)), bump=0.15, seed=3.0)
    foot(m, rng, ring_(-2.0, 2.0, -1.5, 1.5), 20)
    return m


def granary_round(rng):
    """A round corn crib of wicker under a pointed hat, tipped where one stone has sunk."""
    m = M()
    fl = 0.72
    for k in range(6):
        a = math.tau * k / 6 + 0.3
        staddle(m, rng, math.cos(a) * 1.25, math.sin(a) * 1.25, 0.6)
    k0 = len(m.verts)
    for y in (-0.7, 0.0, 0.7):
        stick(m, rng, (-1.55, y, fl - 0.05), (1.55, y, fl - 0.05), 0.17, tint=BLACK)
    lathe(m, (0, 0, fl), [(0, 0), (1.62, 0), (1.62, 0.1), (0, 0.1)], wood(rng, BLACK), "planks", n=12)
    z = cone(m, rng, 2.15, 2.4, 2.5, 0.3, 14, gone=lambda a, t: 5.4 < a < 6.2 and 0.34 < t < 0.6, moss=0.55, tip=(0.35, 0.1))
    for a in (5.3, 5.62, 5.95, 6.25):  # poles of the hat, bare in the hole
        pole(m, rng, flat(a, z(math.cos(a) * 1.7, math.sin(a) * 1.7) - 0.05) * 1.0 + flat(a) * 0.7, V((0.3, 0.08, 4.3)), 0.045, WOODS, 5, 1)
    pts = circle(1.5, 10)
    ws = chain(pts, lambda x, y: z(x * 1.02, y * 1.02) + 0.06, 0.1, {0: [(0.18, 0.75, 1.25, 1.95)]}, 0.04)
    for w in ws:
        wattle(m, rng, w, z0=fl + 0.05)
    for h in (1.15, 2.0):
        pp = circle(1.58, 14)
        tube(m, [V((*p, h)) for p in pp + pp[:1]], [0.035] * 15, "planks", sides=4, tex_w=9, colfn=lambda t, th, co: C("#7a7064"))
    f = ws[0]
    casing(m, rng, f, f.holes[0], 0.1, over=0.08)
    leaf(m, rng, f.at(0.2, 0, 0.08), (f.n + f.d * -0.3), 0.54, 0.68, 1.26, PALEWOOD, False)
    warp(m, k0, lambda p: (p.x + 0.09 * (p.z - fl), p.y, p.z - 0.09 * p.x))
    ladder(m, rng, (-0.45, -2.6, -0.05), (0.05, -1.6, 1.3), X, 0.4, 5)
    foot(m, rng, circle(1.6, 8) + circle(1.6, 8)[:1], 16)
    return m


def gen_croft_granary(rng, v):
    return (granary_box, granary_round)[v](rng)


def hen_legs(rng):
    """A hen house on four crooked legs with a ladder for the hens."""
    m = M()
    fl = 0.85
    for x in (-0.95, 0.95):
        for y in (-0.6, 0.6):
            beam(m, rng, [V((x * 1.22, y * 1.35, -0.1)), V((x * 1.02 + rng.uniform(-0.08, 0.08), y * 1.05, 0.45)), V((x, y, fl + 0.1))], 0.12, tint=BLACK)
    k0 = len(m.verts)
    R = Roof(2.7, 1.1, 1.1, 2.75, 1.9, dips=((0.3, 0.1, 0.6),), curve_=1.0, seed=2.0, wob=0.02)
    for sg in (-1, 1):
        shakes(m, rng, R.slope(sg), (0.18, 0.3), None, 0.04, segs=1, moss=0.6)
    stick(m, rng, (-1.4, 0, R.ridge(-1) + 0.06), (1.4, 0, R.ridge(1) + 0.05), 0.16, 0.06, sag=0.05, tint=WOODS)
    ws = box(rng, -1.05, 1.05, -0.7, 0.7, R.under, 0.06, f=[(0.3, 0.72, fl + 0.06, 1.5), (1.3, 1.7, 1.4, 1.65)], bulge=0.01)
    for w in ws:
        boarded(m, rng, w, (0.17, 0.26), WOODS, 0.01, 0.0, z0=fl, slack=0.01, back=False)
        shell(m, rng, w, "planks", "#2a2826", 0.4, fl, step=2)
    board(m, rng, (-1.1, 0, fl), (1.1, 0, fl), 1.4, 0.04, UP, BLACK)
    f = ws[0]
    board(m, rng, f.at(0.51, 1.35, 0.08), f.at(0.51, 1.95, 0.08), 0.46, 0.02, f.n, PALEWOOD)  # trap door, pulled up
    a, b = V((-1.05, -2.15, 0.0)), f.at(0.51, fl + 0.02, 0.04)
    board(m, rng, a, b, 0.32, 0.025, UP - Y * 0.5, WOODS)
    for k in range(6):
        p = a.lerp(b, (k + 0.6) / 6.5)
        stick(m, rng, p + V((-0.15, -0.02, 0.04)), p + V((0.15, -0.02, 0.04)), 0.035, tint=PALEWOOD)
    # nest boxes on the side
    w = ws[1]
    board(m, rng, w.at(0.15, 1.42, 0.24), w.at(1.25, 1.42, 0.24), 0.52, 0.02, w.n * 0.5 + UP, WOODS)
    board(m, rng, w.at(0.2, 1.17, 0.42), w.at(1.2, 1.17, 0.42), 0.32, 0.02, w.n, WOODS)
    board(m, rng, w.at(0.2, 1.02, 0.22), w.at(1.2, 1.02, 0.22), 0.42, 0.02, UP, WOODS)
    for x in (0.2, 1.2):
        board(m, rng, w.at(x, 1.2, 0.0), w.at(x, 1.2, 0.42), 0.34, 0.02, w.d, WOODS)
    lean(m, k0, 0.06, -0.02, fl)
    for k in range(3):  # three eggs, and nobody came for them
        ball(m, (-0.2 + 0.09 * k, -1.35 + 0.04 * k, 0.05), 0.045, C("#c9c2ae"), "planks", 1.2, 1)
    straw(m, rng, (-0.1, -1.35, 0), (0.6, 0, 0.3), 0.5, 0.4)
    foot(m, rng, ring_(-1.2, 1.2, -0.8, 0.8), 14)
    return m


def hen_cask(rng):
    """A great split tun laid on its side, a hat of thatch over it: hens lived in what wine had left."""
    m = M()
    r, ln, zc = 0.92, 2.3, 1.18
    f = wood(rng, WOODS)
    n = 16
    for k in range(n):
        if k in (3,):
            continue
        a0, a1 = math.tau * k / n + 0.012, math.tau * (k + 1) / n - 0.012
        tint = mulc(C(WOODS), rng.uniform(0.6, 1.0))
        P_ = lambda a, t, q=1.0: V((ln * (t - 0.5), math.cos(a) * r * q * (0.84 + 0.16 * math.sin(math.pi * t)), zc + math.sin(a) * r * q * (0.84 + 0.16 * math.sin(math.pi * t))))  # noqa: E731
        for j in range(4):
            t0, t1 = j / 4, (j + 1) / 4
            o = P_((a0 + a1) / 2, (t0 + t1) / 2) - V((0, 0, zc))
            o.x = 0
            sh = lambda p: mixc(mulc(tint, 0.55 + 0.45 * ss(0.2, 1.4, p.z)), MOSS, 0.5 * ss(1.5, 2.1, p.z))  # noqa: E731
            uv = [(k * 0.2, t0 * 1.3), (k * 0.2, t1 * 1.3), (k * 0.2 + 0.19, t1 * 1.3), (k * 0.2 + 0.19, t0 * 1.3)]
            q = [P_(a0, t0), P_(a0, t1), P_(a1, t1), P_(a1, t0)]
            quad(m, q, "planks", [sh(p) for p in q], o, uv)
            q = [P_(a0, t0, 0.94), P_(a0, t1, 0.94), P_(a1, t1, 0.94), P_(a1, t0, 0.94)]
            quad(m, q, "planks", [mulc(tint, 0.2)] * 4, -o, uv)
    for t in (0.07, 0.3, 0.7, 0.93):
        rr = r * (0.84 + 0.16 * math.sin(math.pi * t)) + 0.012
        tube(m, [V((ln * (t - 0.5), math.cos(a) * rr, zc + math.sin(a) * rr)) for a in [math.tau * k / 16 for k in range(17)]], [0.032] * 17, "planks", sides=4, tex_w=9, colfn=lambda t_, th, co: C("#5c5450"))
    for sx in (-1, 1):  # heads; the right one has a round door
        x = sx * ln * 0.46
        for k in range(6):
            y0, y1 = -0.72 + 0.24 * k, -0.72 + 0.24 * (k + 1)
            hh = lambda y: math.sqrt(max(0, 0.76 ** 2 - y * y))  # noqa: E731
            h = min(hh(y0), hh(y1)) + 0.05
            y = (y0 + y1) / 2
            if sx > 0 and k in (2, 3):
                board(m, rng, (x, y, zc + 0.12), (x, y, zc + h), 0.23, 0.02, X * sx, WOODS)
                board(m, rng, (x, y, zc - h), (x, y, zc - 0.35), 0.23, 0.02, X * sx, WOODS)
            else:
                board(m, rng, (x, y, zc - h), (x, y, zc + h), 0.23, 0.02, X * sx, WOODS)
    for sx in (-1, 1):  # dark behind the cracks of the heads
        c = V((sx * (ln * 0.46 - 0.3), 0, zc))
        ring = [c + V((0, math.cos(a) * 0.8, math.sin(a) * 0.8)) for a in [math.tau * k / 10 for k in range(11)]]
        for k in range(10):
            quad(m, [c, ring[k], ring[k + 1]], "planks", mulc(C(BLACK), 0.12), X * sx)
    for x in (-0.75, 0.75):  # cradle
        for sg in (-1, 1):
            stick(m, rng, (x, sg * 0.95, -0.1), (x, sg * -0.55, 0.75), 0.14, tint=BLACK)
        stick(m, rng, (x, -0.8, 0.28), (x, 0.8, 0.28), 0.12, tint=BLACK)
    R = Roof(2.9, 1.25, 1.25, 2.85, 1.95, dips=((-0.4, 0.12, 0.7),), curve_=1.05, seed=rng.uniform(0, 50), wob=0.05)
    thatch(m, rng, R, 0.22, 0.42, moss=0.6, ridge=None, tufts=7, fringe=14, gone=lambda x, y: x < -0.7 and y < -0.6)
    for x in (-1.0, 1.0):
        for sg in (-1, 1):
            pole(m, rng, (x, sg * 0.98, 0), (x, sg * 0.95, 2.05), 0.05)
    a, b = V((2.35, -0.25, 0)), V((1.15, -0.02, zc - 0.33))
    board(m, rng, a, b, 0.3, 0.022, UP + X * 0.4, WOODS)
    for k in range(5):
        p = a.lerp(b, (k + 0.6) / 5.5)
        stick(m, rng, p + V((0.02, -0.14, 0.035)), p + V((0.02, 0.14, 0.035)), 0.035, tint=PALEWOOD)
    foot(m, rng, ring_(-1.0, 1.0, -1.0, 1.0), 14)
    return m


def gen_croft_henhouse(rng, v):
    if v:  # its door looks to the side: turned to the front
        s, m = hen_cask(rng), M()
        put(m, s, yaw=-1.05)
        return m
    return hen_legs(rng)


def sty_stone(rng):
    """A beehive of stones for the sow, a walled yard before it, the trough cracked."""
    m = M()
    r, h = 1.45, 2.05
    rows = 6
    for j in range(rows):
        t0 = j / rows
        z0, hh = h * t0, h / rows
        rr = r * math.sqrt(max(0.02, 1 - (t0 + 0.06) ** 2.1))
        n = max(5, round(math.tau * rr / 0.62))
        for k in range(n):
            a = math.tau * (k + 0.5 * (j % 2)) / n + 0.2
            d = (a + math.pi / 2 + math.pi) % math.tau - math.pi
            if j < 2 and abs(d) * rr < 0.42:
                continue
            tilt = 0.75 * t0 ** 1.6
            stone(m, rng, V((math.cos(a) * rr * 0.92, math.sin(a) * rr * 0.92, z0 + hh / 2 - 0.03)), (math.pi * rr / n * 1.03, 0.24, hh / 2 + 0.03), r=rot(z=a + math.pi / 2) @ rot(x=tilt), moss=0.4 + 0.5 * t0, jit=0.03, bottom=True)
    stone(m, rng, (0, 0, h - 0.06), (0.5, 0.45, 0.13), 0.4, moss=0.9, bottom=True)
    stone(m, rng, (0, -r * 0.93, 0.86), (0.72, 0.24, 0.14), moss=0.6, bottom=True)
    lathe(m, (0, 0, 0), [(r * 0.86, 0), (r * 0.78, h * 0.4), (r * 0.45, h * 0.75), (0, h * 0.88)], lambda *_: DIM, "granite", n=10)
    quad(m, [V((x, y, 0.02)) for x, y in ((-1.2, -1.45), (1.2, -1.45), (1.2, 1.2), (-1.2, 1.2))], "granite", mulc(C("#5a5248"), 0.3), UP)
    quad(m, [V((-0.42, -1.18, 0)), V((0.42, -1.18, 0)), V((0.42, -1.18, 0.8)), V((-0.42, -1.18, 0.8))], "granite", DIM, (0, -1, 0))
    pts = [(-1.35, -0.6), (-1.75, -2.2), (-1.3, -3.6), (0.15, -4.0), (1.0, -3.8)]
    top = lambda x, y: 0.85 + 0.16 * nz(x, y) - 0.5 * ss(0.9, 0, math.hypot(x + 1.6, y + 2.9))  # noqa: E731
    for w in chain(pts, top, 0.34, closed=False) + chain([(1.75, -3.0), (1.75, -1.8), (1.35, -0.6)], top, 0.34, closed=False):
        blocks(m, rng, w, 0.26, (0.4, 0.75), moss=0.6)
    leaf(m, rng, V((1.1, -3.75, 0)), V((0.35, 1, 0)), 0.8, 0.8, droop=0.06)
    # trough
    for (x, y), (a, b, c) in (((0.35, -2.42), (0.62, 0.07, 0.16)), ((0.35, -2.02), (0.62, 0.07, 0.16)), ((-0.24, -2.22), (0.07, 0.24, 0.16)), ((0.94, -2.22), (0.07, 0.24, 0.16)), ((0.35, -2.22), (0.6, 0.2, 0.06))):
        stone(m, rng, (x, y, c), (a, b, c), jit=0.012, ch=0.02, moss=0.4)
    foot(m, rng, [(1.8, -3.8), (1.9, -0.6), (1.4, 0.8), (0, 1.5), (-1.4, 0.7), (-1.9, -2), (-1.4, -3.8), (0, -4.2)], 26)
    return m


def sty_board(rng):
    """Two sties side by side under one slope of slates, rails before them. The left one was broken from inside."""
    m = M()
    S = Slope(lambda x, q: V((x, -0.95 + 2.3 * q / 2.4, 1.95 - 0.75 * q / 2.4 - 0.12 * math.sin(math.pi * (x + 2.1) / 4.2) + 0.02 * nz(x * 2, q))), -2.15, 2.15, 2.4)
    slate(m, rng, S, 0.36, 0.44, lambda x, y: (x + 1.2) ** 2 / 0.3 + (y - 0.5) ** 2 / 0.12 < 1, 0.04, 0.1, 0.6)
    under = lambda x, y: S.f(x, (y + 0.95) / 2.3 * 2.4).z - 0.07  # noqa: E731
    ws = box(rng, -1.95, 1.95, -0.72, 1.15, under, 0.3, f=[(0.55, 1.35, 0, 1.05), (2.5, 3.2, 0, 1.0)], bulge=0.05)
    for k, w in enumerate(ws):
        if k:
            shell(m, rng, w, "granite", "#8e8a82", 0.25, step=1.5)
            faced(m, rng, w, 0.3, (0.4, 0.8), 0.06)
        else:
            boarded(m, rng, w, (0.2, 0.3), WOODS, miss=0.02, z0=0.05, slack=0.03)
            shell(m, rng, w, "planks", "#2a2826", 0.35, 0.0, step=2)
            for h in w.holes:
                casing(m, rng, w, h, 0.12, False, over=0.1)
    leaf(m, rng, ws[0].at(2.55, 0, 0.05), ws[0].d, 0.62, 0.95)
    k0 = len(m.verts)
    leaf(m, rng, V((0, 0, 0)), X, 0.72, 0.98, 0, WOODS, miss=(1,))
    q = rot(z=-0.5) @ rot(x=-math.pi / 2 + 0.12)
    warp(m, k0, lambda p: q @ V(p) + V((-1.9, -1.9, 0.07)))
    pts = [(-1.95, -0.8), (-1.98, -2.7), (0.0, -2.75), (1.95, -2.7), (1.95, -0.8)]
    for k, (x, y) in enumerate(pts + [(0.0, -0.8)]):
        stick(m, rng, (x, y, -0.15), (x + rng.uniform(-0.06, 0.06), y, 1.05), 0.14, tint=BLACK)
    for a, b in list(zip(pts, pts[1:])) + [((0.0, -0.8), (0.0, -2.75))]:
        for j, z in enumerate((0.28, 0.58, 0.88)):
            broke = a == pts[1] and j < 2
            p0, p1 = V((*a, z)), V((*b, z + rng.uniform(-0.05, 0.05)))
            if broke:
                board(m, rng, p0, p0.lerp(p1, 0.35) + V((0, -0.35, -0.12)), 0.17, 0.02, Y, WOODS, jag=0.12)
                board(m, rng, p1, p1.lerp(p0, 0.3) + V((0, -0.25, -0.05)), 0.17, 0.02, Y, WOODS, jag=0.12)
            else:
                board(m, rng, p0, p1, 0.17, 0.02, (p1 - p0).cross(UP), WOODS, jag=0.05)
    for x in (-1.0, 1.0):  # log troughs
        c = V((x, -2.35, 0.12))
        board(m, rng, c + V((-0.5, 0.1, 0.05)), c + V((0.5, 0.1, 0.05)), 0.28, 0.03, V((0, -0.6, 1)), WOODS)
        board(m, rng, c + V((-0.5, -0.12, 0.05)), c + V((0.5, -0.12, 0.05)), 0.28, 0.03, V((0, 0.6, 1)), WOODS)
    floor(m, rng, -1.8, 1.8, -0.6, 1.0, 0.03, 0.2)
    foot(m, rng, ring_(-2.1, 2.1, -2.8, 1.3), 24)
    return m


def gen_croft_pigsty(rng, v):
    return (sty_stone, sty_board)[v](rng)


def gen_croft_cellar(rng, v):
    """A root cellar in its own green mound: a stone mouth, a thick door standing ajar, an old elder on its back."""
    m = M()
    a, b, h, sd = 3.3, 3.5, 2.55, rng.uniform(0, 50)
    f = lambda x, y: h * max(0, 1 - ((x / a) ** 2 + ((y - 0.9) / b) ** 2)) ** 0.62 + 0.16 * nz(x * 0.9 + sd, y * 0.9) - 0.12  # noqa: E731
    n, rows = 18, (0.0, 0.3, 0.55, 0.76, 0.9, 1.0, 1.08)
    c0, c1 = C("#a7ab98"), GREEN("#5f7c50")
    g = [[V((math.cos(math.tau * k / n) * a * t, max(-1.42, 0.9 + math.sin(math.tau * k / n) * b * t), 0)) for k in range(n + 1)] for t in rows]
    for row in g:
        for p in row:
            p.z = f(p.x, p.y) if (p.x / a) ** 2 + ((p.y - 0.9) / b) ** 2 < 1 else -0.15
    cl = lambda p: mulc(mixc(c0, c1, 0.75 + 0.6 * nz(p.x * 0.8, p.y * 0.8, sd)), 0.6 + 0.4 * ss(-0.1, 1.2, p.z))  # noqa: E731
    for r0, r1 in zip(g, g[1:]):
        for k in range(n):
            p = [r0[k], r0[k + 1], r1[k + 1], r1[k]]
            ns = [(V((q.x / a ** 2, (q.y - 0.9) / b ** 2, 0)) * 3.2 + UP * 0.7).normalized() for q in p]
            quad(m, p, "thatch", [cl(q) for q in p], UP + V((p[0].x, p[0].y - 0.9, 0)), [(q.x / 2.2, (q.y + q.z) / 2.2) for q in p], ns)
    w = Wall((-2.5, -1.45), (2.5, -1.45), lambda x: min(2.5, f(x - 2.5, -0.9) + 0.3 + 0.35 * ss(1.6, 0.5, abs(x - 2.5))), 0.6, [(1.95, 3.05, 0, 1.8)], 0.05, 3)
    shell(m, rng, w, "granite", "#8e8a82", 0.75, step=0.8, ends=True)
    faced(m, rng, w, 0.36, (0.45, 0.9), 0.1, 0.6)
    for k in range(7):  # an arch over the door
        t = math.pi * (k + 0.5) / 7
        stone(m, rng, w.at(2.5 - math.cos(t) * 0.76, 1.62 + math.sin(t) * 0.55, 0.0), (0.2, 0.26, 0.17), r=rot(y=t - math.pi / 2), moss=0.5, bottom=True)
    quad(m, [w.at(x, z, -1.1) for x, z in ((1.6, 0), (3.4, 0), (3.4, 2), (1.6, 2))], "granite", DIM, w.n)
    for x, o in ((1.75, w.d), (3.25, -w.d)):
        quad(m, [w.at(x, 0, -0.55), w.at(x, 0, -1.15), w.at(x, 2, -1.15), w.at(x, 2, -0.55)], "granite", DIM, o)
    quad(m, [V((x, y, 0.02)) for x, y in ((-0.8, -1.6), (0.8, -1.6), (0.8, -0.3), (-0.8, -0.3))], "granite", mulc(C("#8e8a82"), 0.18), UP)
    leaf(m, rng, w.at(2.0, 0, -0.12), (w.n * 0.75 + w.d * 0.6), 1.0, 1.72, tint=WOODS)
    for x0, y1, sg in ((-1.05, -3.3, 1), (1.05, -3.1, -1)):  # wing walls along the way in
        p, q = (V((x0 * 1.25, y1, 0)), V((x0, -1.5, 0)))
        if sg < 0:
            p, q = q, p
        ww = Wall(p.xy, q.xy, 1, 0.4)
        ww.top = lambda t, w_=ww, s_=sg: 0.35 + 0.75 * (t / w_.len if s_ > 0 else 1 - t / w_.len)
        blocks(m, rng, ww, 0.3, (0.4, 0.8), moss=0.6)
    for k in range(3):
        stone(m, rng, (rng.uniform(-0.1, 0.1), -1.75 - 0.6 * k, 0.0), (0.7, 0.3, 0.07), moss=0.4)
    stick(m, rng, (0.7, 1.3, f(0.7, 1.3) - 0.2), (0.7, 1.3, f(0.7, 1.3) + 0.75), 0.24, tint=BLACK)  # air shaft with a lid
    board(m, rng, (0.4, 1.3, f(0.7, 1.3) + 0.8), (1.0, 1.3, f(0.7, 1.3) + 0.9), 0.55, 0.025, UP, WOODS)
    b0 = V((-1.2, 1.5, f(-1.2, 1.5) - 0.15))
    bark = wood(rng, "#7a736a", 0.9, 0)
    for tip in ((-1.6, 0.3, 1.9), (0.5, -0.5, 2.1), (-0.2, 1.0, 2.3)):
        q = crook(rng, b0, b0 + V(tip), 5, 0.15)
        tube(m, q, taper(6, 0.12, 0.03), "planks", sides=5, tex_w=9, colfn=lambda t, th, co: bark(co))
        cloud(m, rng, q[-1] - UP * 0.1, 0.85, 0.5, 14, "hawthorn", tones(rng, "hedge", "gloom", "thorn"), (0.6, 0.95))
    for _ in range(34):
        t, u = rng.uniform(0, math.tau), math.sqrt(rng.random()) * 0.95
        x, y = math.cos(t) * a * u, 0.9 + math.sin(t) * b * u
        if y > -1.2:
            weed(m, rng, (x, y, f(x, y)), rng.uniform(0.3, 0.7), 2, *(("fern", "fern") if rng.random() < 0.3 else (None, "grass_tall")))
    ivy_on(m, rng, w, 1.0, 2.2, 10, 0.5)
    return m


def gen_croft_oast(rng, v):
    """The hop kiln: a round stone tower under a tall slated cone, its cowl still turning to the wind; drying floor and store beside
    it, a hop pocket hanging from the hoist."""
    m = M()
    r, n, ze, H = 2.45, 12, 4.7, 9.0
    ox = 2.6
    ze0 = lambda x, y: ze + 0.2  # noqa: E731
    pts = circle(r, n, ox, 0)
    for k, w in enumerate(chain(pts, ze0, 0.5, {0: [(0.2, 1.06, 0, 1.75)], 3: [(0.4, 0.9, 2.6, 3.2)], 11: [(0.4, 0.9, 2.9, 3.5)]}, 0.03)):
        if k == 9:  # inside the store
            continue
        shell(m, rng, w, "granite", "#8e8a82", 0.2, step=1.5)
        faced(m, rng, w, 0.4, (0.45, 0.85), 0.07, 0.4)
        for h in w.holes:
            casing(m, rng, w, h, 0.1, h[2] > 0, over=0.05)
        if k == 0:
            leaf(m, rng, w.at(0.25, 0, -0.1), w.d, 0.78, 1.7, tint=BLACK)
    rt = 0.62
    Q = math.hypot(H - ze, r + 0.35 - rt)
    S = Slope(lambda a, q: V((ox + 0.12 * (1 - q / Q) + math.cos(a) * (rt + (r + 0.35 - rt) * (q / Q) ** 1.06), math.sin(a) * (rt + (r + 0.35 - rt) * (q / Q) ** 1.06), H - (H - ze) * q / Q)), 0.0, math.tau - 1e-3, Q)
    g = lambda x, y: (x - ox - 0.9) ** 2 / 0.25 + (y + 1.35) ** 2 / 0.12 < 1  # noqa: E731
    slate(m, rng, S, 0.42, 0.46, g, 0.02, 0.05)
    # the cowl: a tilted wooden hood with a vane
    c = V((ox + 0.12, 0, H - 0.05))
    lathe(m, c, [(0.72, -0.1), (0.68, 0.12), (0.6, 0.14), (0, 0.14)], wood(rng, WOODS), "planks", n=12)
    tip = V((0.5, 0, 1.95))
    k = 12
    pale = wood(rng, "#d2cdc2", 1.0, 0)
    for j in range(k):
        a0, a1 = math.tau * j / k, math.tau * (j + 1) / k
        if math.cos((a0 + a1) / 2) > 0.55:  # open on the side away from the wind
            continue
        p = [c + V((math.cos(a) * 0.6, math.sin(a) * 0.6, 0.14)) for a in (a0, a1)]
        q = [c + tip + V((math.cos(a) * 0.07, math.sin(a) * 0.07, 0)) for a in (a1, a0)]
        o = flat((a0 + a1) / 2, 0.3)
        uv = [(j * 0.2, 0), (j * 0.2 + 0.19, 0), (j * 0.2 + 0.14, 0.9), (j * 0.2 + 0.05, 0.9)]
        quad(m, p + q, "planks", [pale(x) for x in p + q], o, uv)
        quad(m, p + q, "planks", [mulc(pale(x), 0.2) for x in p + q], -o, uv)
    stick(m, rng, c + V((0.35, 0, 1.4)), c + V((1.65, 0, 1.55)), 0.07, tint=BLACK)
    board(m, rng, c + V((1.2, 0, 1.52)), c + V((1.95, 0, 1.6)), 0.55, 0.02, Y, PALEWOOD)
    # the store
    s = M()
    R = Roof(6.6, 2.35, 2.35, 6.15, 4.1, dips=((-0.8, 0.22, 1.5),), curve_=1.02, seed=rng.uniform(0, 50), wob=0.04)
    for sg in (-1, 1):
        slate(s, rng, R.slope(sg), 0.46, 0.56, None, 0.03)
    ridge_tiles(s, rng, R)
    ws = box(rng, -3.0, 3.0, -1.95, 1.95, R.under, 0.4, f=[(0.9, 1.9, 0, 2.0), (3.2, 4.2, 2.75, 4.05), (3.4, 4.0, 0.9, 1.6)], l=[(1.6, 2.3, 2.9, 3.6)], b=[(2.0, 2.6, 2.8, 3.4)])
    for k, w in enumerate(ws):
        if k == 1:
            continue
        shell(s, rng, w, "granite", "#8e8a82", 0.2, step=1.6)
        faced(s, rng, w, 0.38, (0.5, 1.0), 0.06, zmax=2.2)
        up = Wall(w.a.xy, w.b.xy, 1, 0.1, w.holes, 0.02)
        up.top = w.top
        boarded(s, rng, up, (0.26, 0.36), WOODS, 0.0, 0.02, z0=2.35, level=True, slack=0.012, off=0.05, back=False)
        stick(s, rng, w.at(0, 2.4, 0.02), w.at(w.len, 2.42, 0.02), 0.2, 0.18, up=w.n, tint=BLACK)
        for h in w.holes:
            casing(s, rng, w, h, 0.12, h[2] > 0, proud=0.1, over=0.12)
    f = ws[0]
    leaf(s, rng, f.at(0.95, 0, -0.1), (f.d * 0.5 - f.n), 0.88, 1.92)
    leaf(s, rng, f.at(4.18, 0, 0.12), (f.n * 0.9 + f.d * 0.5), 0.9, 1.2, 2.8, WOODS, droop=0.05)
    stick(s, rng, f.at(3.7, 4.35, -0.4), f.at(3.7, 4.45, 1.15), 0.15, tint=BLACK)
    beam(s, rng, [f.at(3.7, 4.38, 0.98), f.at(3.7, 2.95, 0.98)], 0.03, tint="#9a8c70")
    lathe(s, f.at(3.7, 1.35, 0.98), [(0, 0), (0.2, 0.0), (0.33, 0.2), (0.34, 1.1), (0.3, 1.45), (0.07, 1.6), (0.13, 1.72), (0, 1.7)], lambda co, nn: mulc(C("#a8a294"), 0.7 + 0.3 * nn.z), "sack", n=9, bump=0.06)
    put(m, s, -1.65, 0, 0)
    floor(m, rng, -4.3, 1.1, -1.7, 1.7)
    ivy_on(m, rng, Wall(pts[1], pts[2], 5, 0.5), 0.7, 4.4, 14, 0.6)
    foot(m, rng, [(5.3, 0), (4.3, 2), (2.6, 2.6), (0.9, 2.1), (-4.75, 2.1), (-4.75, -2.1), (0.8, -2.1), (2.6, -2.6), (4.4, -2), (5.3, 0)], 34)
    # hop bine gone wild over the door
    for k in range(9):
        p = f.at(2.4 + rng.uniform(-0.3, 0.3), rng.uniform(0.3, 2.6), 0.15) + V((-1.65, 0, 0))
        card(m, p, UP + X * rng.uniform(-0.4, 0.4), X, 0.8, 0.7, "hop", leafc("hop", rng), normal=V((0, -1, 0.4)), segs=1, face=V((0, -1, 0)))
    return m


# ================================================================ the mills

RACE, RACE_X = 3.95, 4.75


def sail(m, rng, L_=5.2, w=1.5, cloth_=1.0, cut=None, twist=0.32):
    """One arm of a windmill's sails, standing along +Z from the hub, its face to -Y: whip, lattice, and the rags of its canvas.
    cloth_ = how much is left of the canvas, cut = broken off at that length."""
    end = cut or L_
    P_ = lambda x, z, o=0.0: (lambda a: V((x * math.cos(a), -0.12 - x * math.sin(a) - o, z)))(twist * (1.15 - 0.8 * z / L_))  # noqa: E731
    beam(m, rng, [V((0, 0, 0)), V((0, 0, end * 0.5)), V((0, 0.03, end))], 0.2, 0.2, up=Y, tint=WOODS, taper_=0.6, jag=0.35 if cut else 0)
    zs = []
    z = 1.05
    while z < end - 0.05:
        zs.append(z)
        z += 0.47
    lost = [rng.random() < 0.16 for _ in zs]
    for z, l in zip(zs, lost):
        b = w * (rng.uniform(0.25, 0.7) if l else 1.0)
        stick(m, rng, P_(-0.32, z), P_(b, z + rng.uniform(-0.03, 0.03)), 0.07, 0.07, up=Y, tint=PALEWOOD)
    for x in (-0.3, w * 0.52, w):
        q = [P_(x, zs[0] - 0.08), P_(x, (zs[0] + zs[-1]) / 2), P_(x, zs[-1] + (0.08 if not cut else -0.3))]
        if x == w and rng.random() < 0.4:
            q = q[:2]
        beam(m, rng, q, 0.065, 0.06, up=Y, tint=PALEWOOD, jag=0.05)
    if cloth_ <= 0:
        return
    sd, n, c = rng.uniform(0, 90), 4, C("#c9c4b4")
    g = [[P_(w * i / n, z, 0.05 + 0.09 * math.sin(math.pi * i / n) + 0.05 * nz(z * 1.5 + sd, i * 0.7)) + V((0, 0, 0.05 * nz(i * 0.9, z * 2, sd))) for i in range(n + 1)] for z in zs]
    there = lambda i, j: nz(i * 0.55 + sd, j * 0.32, 3) * 1.5 + 0.5 + (0.22 if i == 0 else 0) < cloth_ * 1.25 and not lost[j]  # noqa: E731
    f = lambda p, i: mulc(mixc(c, C("#7a7868"), ss(-0.2, 0.5, nz(p.x * 1.2 + sd, p.z * 0.8))), 0.95 - 0.1 * (i % 2))  # noqa: E731
    for j in range(len(zs) - 1):
        for i in range(n):
            if not there(i, j):
                if (there(i - 1, j) and i > 0) or (j + 1 < len(zs) - 1 and there(i, j + 1)):  # a torn tongue hangs on
                    a, b = g[j + 1][i], g[j + 1][i + 1]
                    if rng.random() < 0.75:
                        t = (a + b) / 2 - UP * rng.uniform(0.2, 0.5) + V((rng.uniform(-0.1, 0.2), rng.uniform(-0.12, 0.02), 0))
                        for o in (-Y, Y):
                            quad(m, [a, b, t], "homespun", [f(a, i), f(b, i), mulc(f(t, i), 0.8)], o, [(a.x, a.z), (b.x, b.z), (t.x, t.z)])
                continue
            p = [g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]]
            for o, k in ((-Y, 1.0), (Y, 0.62)):
                quad(m, p, "homespun", [mulc(f(x, i), k) for x in p], o, [(x.x / 1.3, x.z / 1.3) for x in p])


def trestle(m, rng, zt=3.35, a=2.75, sunk=None):
    """Crossed sleepers on stone piers, the great post, and the quarter bars that hold it."""
    for k in range(4):
        d = flat(math.pi / 4 + k * math.pi / 2)
        h = 0.62 if k % 2 else 0.86
        for j in range(3 if k % 2 else 4):
            hh = (h + 0.1) / (3 if k % 2 else 4)
            stone(m, rng, d * a * 0.96 + UP * (hh * (j + 0.5) - 0.1), (0.42 - 0.03 * j, 0.4 - 0.03 * j, hh / 2 + 0.01), k * math.pi / 2 + 0.78, moss=0.6)
    for k in (0, 1):
        d = flat(math.pi / 4 + k * math.pi / 2)
        z = 0.76 if k else 1.02
        stick(m, rng, d * (a + 0.4) + UP * z, d * -(a + 0.4) + UP * z, 0.34, 0.3, tint=BLACK)
        for sg in (-1, 1):
            stick(m, rng, d * sg * a * 0.9 + UP * (z + 0.1), d * sg * 0.28 + UP * zt * 0.93, 0.26, 0.26, tint=BLACK, ends=False)
            stick(m, rng, d * sg * a * 0.52 + UP * (z + 0.1), d * sg * 0.24 + UP * (zt * 0.6), 0.2, 0.2, tint=BLACK, ends=False)
    beam(m, rng, [(0, 0, 0.8), (0, 0, zt + 1.4)], 0.56, 0.56, up=Y, tint=WOODS, ends=True)


def buck(m, rng, z0=3.15, hz=5.0, gone=None, miss=0.05, holes=True, roofgone=None):
    """The turning body of a post mill, its breast (sails) to -X in this frame, the stair door to +X."""
    lx, ly = 2.15, 1.72
    R = Roof(5.0, 2.0, 2.0, z0 + hz + 2.35, z0 + hz - 0.05, dips=((0.7, 0.16, 1.1),), curve_=0.78, wob=0.04, seed=rng.uniform(0, 50))
    for sg in (-1, 1):
        S = R.slope(sg)
        shakes(m, rng, S, (0.24, 0.36), (lambda x, y, s_=sg: roofgone(x, y)) if roofgone else None, 0.03, segs=2, moss=0.5, slip=0.15)
        rafters(m, rng, S, 0.95, 0.12, 0.12, None)
    stick(m, rng, (-2.55, 0, R.ridge(-2) + 0.06), (2.55, 0, R.ridge(2) + 0.06), 0.26, 0.07, sag=0.12, tint=WOODS)
    H = dict(l=[(1.35, 2.1, z0 + 1.0, z0 + 1.6)], r=[(1.25, 2.15, z0 + 0.15, z0 + 2.0), (1.35, 2.05, z0 + 3.4, z0 + 4.0)], f=[(2.6, 3.1, z0 + 2.6, z0 + 3.2)], b=[(1.1, 1.6, z0 + 2.6, z0 + 3.2)]) if holes else {}
    ws = box(rng, -lx, lx, -ly, ly, R.under, 0.07, bulge=0.02, **H)
    f_ = lambda x, y: R.under(x, y)  # noqa: E731
    for w in ws:
        if gone:
            full = w.top
            w.top = (lambda w_, t_: lambda q: min(t_(q), gone((w_.a + w_.d * max(0, min(w_.len, q))))))(w, full)
        boarded(m, rng, w, (0.27, 0.36), "#d3d1ca" if w is not ws[2] else PALEWOOD, miss=miss, z0=z0, level=True, slack=0.02, off=0.0)
        for h in w.holes:
            if h[3] < w.top((h[0] + h[1]) / 2):
                casing(m, rng, w, h, 0.11, proud=0.09, over=0.08)
        if gone:
            w.top = full
        for x in (0.0, w.len / 2, w.len):
            t = min(w.top(x), gone(w.a + w.d * x) + 0.9) if gone else w.top(x)
            if t > z0 + 0.3:
                stick(m, rng, w.at(x, z0 - 0.15, -0.05), w.at(x, t, -0.05), 0.2, tint=BLACK, ends=bool(gone), jag=0.2 if gone else 0)
        for x0, x1 in ((0.1, w.len / 2 - 0.1), (w.len - 0.1, w.len / 2 + 0.1)):
            if not gone:
                stick(m, rng, w.at(x0, z0 + 0.1, -0.1), w.at(x1, z0 + hz * 0.6, -0.1), 0.15, 0.1, up=w.n, tint=BLACK, ends=False)
    board(m, rng, (-lx, 0, z0), (lx, 0, z0), ly * 2, 0.08, UP, BLACK)
    for y in (-ly, 0, ly):
        stick(m, rng, (-lx - 0.15, y, z0 - 0.16), (lx + 0.15, y, z0 - 0.16), 0.24, 0.22, tint=BLACK)
    return R


def mill_stair(m, rng, a, b, w=0.9, n=13, miss=()):
    """Open wooden stair with a rail from the ground a to the door b."""
    a, b = V(a), V(b)
    s = (b - a).cross(UP).normalized() * w / 2
    for k in (-1, 1):
        beam(m, rng, [a + s * k, a.lerp(b, 0.5) + s * k - UP * 0.06, b + s * k], 0.08, 0.26, tint=BLACK)
        for t in (0.08, 0.5, 0.94):
            p = a.lerp(b, t) + s * k
            stick(m, rng, p, p + UP * 0.95, 0.07, tint=WOODS)
        if k > 0 or not miss:
            stick(m, rng, a.lerp(b, 0.05) + s * k + UP * 0.93, a.lerp(b, 0.97) + s * k + UP * 0.93, 0.07, sag=0.04, tint=WOODS)
    for k in range(n):
        if k not in miss:
            p = a.lerp(b, (k + 0.7) / n)
            board(m, rng, p - s, p + s, 0.25, 0.025, UP, WOODS)


def gen_postmill(rng, v):
    """The post mill on its hill, 13 metres to the tip of its sails: grey boards, torn canvas; it has not turned with the wind for years."""
    m = M()
    trestle(m, rng)
    s = M()
    z0, hz = 3.2, 5.0
    buck(s, rng, z0, hz, miss=0.055)
    # windshaft and sails, leaning back a little
    hub = V((-2.62, 0, z0 + hz - 0.25))
    beam(s, rng, [hub + V((2.0, 0, -0.25)), hub + V((-0.55, 0, 0.06))], 0.46, 0.46, tint=BLACK)
    a0 = 0.36
    for k, (cl, cut) in enumerate(((0.75, None), (0.45, None), (0.9, None), (0.12, 3.3))):
        q = M()
        sail(q, rng, 5.2, 1.7, cl, cut)
        o = V((-0.36 if k % 2 else -0.14, 0, 0.04))
        into(s, q, hub + o, rot(z=-math.pi / 2) @ rot(x=-0.07) @ rot(y=a0 + k * math.pi / 2))
    # door, stair, tail pole with its cart wheel
    leaf(s, rng, V((2.2, -0.42, z0 + 0.12)), V((0.6, -0.75, 0)), 0.85, 1.8)
    mill_stair(s, rng, (5.7, 0.0, 0.0), (2.55, 0.0, z0 + 0.05), miss=(4, 9))
    board(s, rng, (2.2, 0, z0 + 0.02), (2.75, 0, z0 + 0.02), 1.4, 0.04, UP, WOODS)
    stick(s, rng, (1.5, 1.02, z0 - 0.35), (7.0, 1.02, 0.75), 0.24, 0.22, sag=0.12, tint=BLACK)
    c = V((6.6, 1.35, 0.55))
    tube(s, [c + V((math.cos(a) * 0.55, 0, math.sin(a) * 0.55)) for a in [math.tau * k / 12 for k in range(13)]], [0.05] * 13, "planks", sides=4, tex_w=9, colfn=lambda t, th, co: C("#5e5a55"))
    for k in range(4):
        d = V((math.cos(math.pi * k / 4), 0, math.sin(math.pi * k / 4))) * 0.54
        stick(s, rng, c - d, c + d, 0.055, tint=WOODS, ends=False)
    # hood over the sack hoist
    beam(s, rng, [(2.2, 0, z0 + hz + 0.9), (3.0, 0, z0 + hz + 0.95)], 0.16, tint=BLACK)
    beam(s, rng, [(2.9, 0, z0 + hz + 0.85), (2.9, 0.05, z0 + 2.4)], 0.03, tint="#9a8c70")
    put(m, s, yaw=math.pi / 2 + 0.0)
    for p, t in (((-2.0, -2.0), 0.0), ((2.1, 1.9), 0.4)):
        lathe(m, (p[0] * 1.25, p[1] * 1.1, 0.02), [(0, 0), (0.62, 0), (0.64, 0.04), (0.64, 0.2), (0.6, 0.24), (0.1, 0.24), (0.1, 0.12), (0, 0.12)], lambda co, nn, f=stone_tint(rng, STONE, 0.5): f(co, max(0, nn.z)), "granite", n=14, axis=(0.1, t, 1))
    foot(m, rng, circle(3.3, 10) + circle(3.3, 10)[:1], 34, 0.6, (0.35, 0.8))
    return m


def gen_postmill_ruin(rng, v):
    """Another mill, struck by a storm: the body hangs split on its post, a sail stands in the ground beside it."""
    m = M()
    trestle(m, rng, 3.0)
    s = M()
    z0 = 2.95
    top = lambda p: z0 + 3.1 + 1.5 * nz(p.x * 0.6 + 2, p.y * 0.6) + (1.6 if p.x > 0.2 else -0.9) * abs(p.x) / 2.1  # noqa: E731
    lx, ly = 2.15, 1.72
    ws = box(rng, -lx, lx, -ly, ly, lambda x, y: z0 + 6.2 - 0.5 * abs(y), 0.07, r=[(1.25, 2.15, z0 + 0.15, z0 + 2.0)], bulge=0.03)
    for w in ws:
        full = w.top
        w.top = (lambda w_: lambda q: max(z0 + 0.4, top(w_.a + w_.d * max(0, min(w_.len, q)))))(w)
        boarded(s, rng, w, (0.28, 0.38), "#cbc8c0", miss=0.13, z0=z0, level=True, slack=0.05, off=0.0)
        for x in (0.0, w.len / 3, w.len * 2 / 3, w.len):
            t = min(full(x), w.top(x) + rng.uniform(0.1, 1.4))
            stick(s, rng, w.at(x, z0 - 0.15, -0.06), w.at(x + rng.uniform(-0.1, 0.1), t, -0.06), 0.18, tint=BLACK, jag=0.22)
        if w is ws[1]:
            casing(s, rng, w, w.holes[0], 0.12, proud=0.09)
        stick(s, rng, w.at(0, z0 + 2.2, -0.06), w.at(w.len, z0 + 2.3, -0.06), 0.15, tint=BLACK)
    for k in range(9):  # floor with gaps
        if k not in (2, 5):
            x = -2.0 + 0.5 * k
            board(s, rng, (x, -1.7, z0), (x + rng.uniform(-0.06, 0.06), 1.7, z0), 0.42, 0.04, UP, WOODS)
    for y in (-1.72, 0, 1.72):
        stick(s, rng, (-2.35, y, z0 - 0.18), (2.35, y, z0 - 0.18), 0.24, 0.22, tint=BLACK)
    hub = V((-1.2, 0.2, z0 + 1.6))  # the shaft with its brake wheel has dropped to the floor
    beam(s, rng, [hub + V((2.4, 0.1, -1.0)), hub + V((-2.2, -0.1, 0.55))], 0.42, tint=BLACK)
    w0, ax = hub + V((0.4, 0, -0.18)), V((-4.6, -0.2, 1.55)).normalized()
    e1 = ax.cross(UP).normalized()
    e2 = ax.cross(e1)
    beam(s, rng, [w0 + (e1 * math.cos(a) + e2 * math.sin(a)) * 1.05 for a in [math.tau * k / 14 for k in range(15)]], 0.2, 0.26, up=ax, tint=WOODS, ends=False)
    for a in (0.3, 0.3 + math.pi / 2):
        d = e1 * math.cos(a) + e2 * math.sin(a)
        stick(s, rng, w0 - d, w0 + d, 0.15, 0.12, up=ax, tint=BLACK, ends=False)
    for k, cut in ((0, 1.6), (1, 2.3)):
        q = M()
        sail(q, rng, 5.0, 1.4, 0, cut)
        into(s, q, hub + V((-2.05, -0.1, 0.52)), rot(z=-math.pi / 2) @ rot(x=-0.3) @ rot(y=2.3 + k * 1.5))
    warp(s, 0, lambda p: rot(x=-0.13, y=-0.17) @ (V(p) - V((0, 0, 3))) + V((-0.1, -0.1, 3)))
    put(m, s, yaw=math.pi / 2)
    q = M()  # a whole sail, driven into the ground
    sail(q, rng, 5.3, 1.45, 0.6)
    into(m, q, (2.9, -3.3, 4.55), rot(z=0.35) @ rot(x=-0.34) @ rot(y=math.pi - 0.22))
    R = Roof(3.6, 1.7, 1.7, 1.9, 0.15, curve_=0.8, seed=4.0, wob=0.12)  # its roof lies behind, like a boat turned over
    t = M()
    g = lambda x, y: x > 0.5 + 0.8 * nz(y, 2) and y > -1.0  # noqa: E731
    for sg in (-1, 1):
        shakes(t, rng, R.slope(sg), (0.24, 0.36), g, 0.1, segs=2, moss=0.7, slip=0.3)
        rafters(t, rng, R.slope(sg), 0.7, 0.11, 0.11, g, whole=0.7)
    put(m, t, -3.4, 2.3, 0, r=rot(z=0.5) @ rot(x=0.1, y=0.06))
    wreck(m, rng, 11, 0.2, -0.8, 3.0, 2.8, ln=(0.9, 2.6), wd=0.15, up=0.8)
    for _ in range(9):
        a = rng.uniform(0, 6.28)
        p = flat(a) * rng.uniform(1.6, 3.6) + UP * 0.05
        board(m, rng, p, p + flat(rng.uniform(0, 6.28), 0.06) * rng.uniform(0.7, 1.6), 0.28, 0.02, UP + rand_unit(rng) * 0.2, WOODS, jag=0.1)
    foot(m, rng, circle(3.2, 10) + circle(3.2, 10)[:1], 40, 0.7, (0.4, 0.95), 0.35)
    return m


def gen_mill_sail(rng, v):
    """A pair of sails on their stock, come down in the field; one end rests on a stone."""
    m = M()
    s = M()
    q = M()
    sail(q, rng, 5.0, 1.45, 0.72)
    into(s, q)
    q = M()
    sail(q, rng, 5.0, 1.45, 0.3, 3.4)
    into(s, q, (0, 0, 0), rot(y=math.pi))
    stick(s, rng, (0, 0.05, -1.4), (0, 0.05, 1.4), 0.3, tint=BLACK)
    warp(s, 0, lambda p: (p.x, p.y + 0.012 * p.z * p.z * (1 if p.z > 0 else 1.6), p.z))
    into(m, s, (0, 0, 0.52), rot(y=0.1) @ rot(z=math.pi / 2 + 0.12) @ rot(x=-math.pi / 2 + 0.03))
    low = min(p.z for p in m.verts)
    warp(m, 0, lambda p: (p.x, p.y, p.z + max(0, -0.05 - low) * 0.75))
    stone(m, rng, (0.15, 0.0, 0.1), (0.5, 0.42, 0.26), 0.4, moss=0.7)
    for _ in range(26):
        weed(m, rng, (rng.uniform(-3.2, 4.8), rng.uniform(-1.2, 1.4), 0), rng.uniform(0.35, 0.8), 2)
    return m


def water_wheel(m, rng, c, r=2.0, w=0.95, n=18, lost=()):
    """Overshot wheel, axle along X."""
    c = V(c)
    P_ = lambda a, q, x: c + V((x, math.cos(a) * q, math.sin(a) * q))  # noqa: E731
    f = wood(rng, WOODS, 0.9, 0.5)
    for x in (-w / 2, w / 2):
        for k in range(n):
            a, b = math.tau * k / n, math.tau * (k + 1) / n
            if k in lost and x > 0:
                continue
            p = [P_(a, r * 0.82, x), P_(b, r * 0.82, x), P_(b, r, x), P_(a, r, x)]
            uv = [(0.02, k * 0.35), (0.02, k * 0.35 + 0.35), (0.19, k * 0.35 + 0.35), (0.19, k * 0.35)]
            for o, d in ((-1, -0.035), (1, 0.035)):
                quad(m, [q + X * d for q in p], "planks", [f(q) for q in p], X * o, uv)
            for i, j, o in ((3, 2, 1), (0, 1, -1)):
                e = [p[i] - X * 0.035, p[j] - X * 0.035, p[j] + X * 0.035, p[i] + X * 0.035]
                quad(m, e, "planks", [mulc(f(q), 0.8) for q in e], (p[i] - c) * o, [(0, 0), (0, 0.3), (0.04, 0.3), (0.04, 0)])
        for k in range(4):
            a = math.pi * k / 4 + 0.15
            stick(m, rng, P_(a, r * 0.88, x * 0.98), P_(a + math.pi, r * 0.88, x * 0.98), 0.13, 0.08, up=X, tint=BLACK, ends=False)
    for k in range(n):
        if k in lost:
            continue
        a = math.tau * k / n
        for q0, q1, da in ((0.8, 0.9, 0.0), (0.9, 1.02, 0.13)):  # bent buckets
            p = [P_(a + (0 if q0 < 0.85 else 0.02), r * q0, -w / 2), P_(a + (0 if q0 < 0.85 else 0.02), r * q0, w / 2), P_(a + da + 0.02, r * q1, w / 2), P_(a + da + 0.02, r * q1, -w / 2)]
            t = V((0, -math.sin(a), math.cos(a)))
            for o in (1, -1):
                quad(m, p, "planks", [mulc(f(q), 0.9) for q in p], t * o, [(0, 0), (0, 0.5), (0.18, 0.5), (0.18, 0)])
    beam(m, rng, [c - X * 1.25, c + X * 0.95], 0.3, tint=BLACK)


def gen_mill_house(rng, v):
    """The water mill: stone below, boards above, its great wheel stopped with three buckets torn out; the trough above still drips."""
    m = M()
    R = Roof(8.4, 3.0, 3.0, 7.7, 4.75, dips=((-1.3, 0.35, 1.8),), curve_=1.04, seed=rng.uniform(0, 50), wob=0.06, brow=(0.3, 0.75, 0.55, -1))
    g = lambda x, y: y > 0 and (x + 2.2) ** 2 / 0.6 + (y - 1.4) ** 2 / 0.35 < 1  # noqa: E731
    for sg in (-1, 1):
        slate(m, rng, R.slope(sg), 0.5, 0.6, g if sg > 0 else None, 0.03)
    rafters(m, rng, R.slope(1), 0.6, 0.11, 0.13, g, only=lambda x: -3.4 < x < -1.0, battens=3)
    ridge_tiles(m, rng, R, miss=0.1)
    F = [(1.0, 1.75, 1.0, 1.75), (3.0, 4.15, 0.0, 2.1), (3.35, 4.65, 3.05, 4.7), (1.1, 1.75, 3.4, 4.1), (5.9, 6.55, 3.4, 4.1), (5.7, 6.4, 1.0, 1.7)]
    ws = box(rng, -3.75, 3.75, -2.45, 2.45, R.under, 0.5, f=F, b=[(1.6, 2.3, 3.4, 4.1), (5.0, 5.7, 3.4, 4.1)], l=[(2.1, 2.8, 3.5, 4.3), (2.1, 2.8, 5.6, 6.2)], r=[(2.2, 2.7, 1.45, 1.95)])
    for w in ws:
        shell(m, rng, w, "granite", "#8e8a82", 0.2, step=1.6)
        faced(m, rng, w, 0.4, (0.55, 1.1), 0.07, 0.55, zmax=2.45)
        up = Wall(w.a.xy, w.b.xy, 1, 0.1, w.holes, 0.02)
        up.top = w.top
        boarded(m, rng, up, (0.28, 0.4), WOODS, miss=0.02, z0=2.72, level=True, slack=0.012, off=0.05, back=False)
        stick(m, rng, w.at(-0.05, 2.75, 0.02), w.at(w.len + 0.05, 2.78, 0.02), 0.26, 0.2, up=w.n, tint=BLACK)
        for h in w.holes:
            casing(m, rng, w, h, 0.13, h[2] > 0, proud=0.1 if h[2] > 2.5 else 0.06, over=0.12)
            if h[2] > 0 and h[1] - h[0] < 0.8 and h[3] - h[2] > 0.55:
                bars(m, rng, w, h, broken_=(("z", 0),) if rng.random() < 0.4 else ())
    f = ws[0]
    leaf(m, rng, f.at(3.07, 0, -0.18), (f.d * 0.55 - f.n), 1.0, 2.0)
    leaf(m, rng, f.at(3.4, 0, 0.14), (f.n + f.d * -0.5), 0.6, 1.6, 3.08, WOODS)
    leaf(m, rng, f.at(4.6, 0, 0.14), (f.n * 0.8 + f.d * 0.7), 0.6, 1.6, 3.08, WOODS, droop=0.1)
    nailed(m, rng, f, F[5], 2, PALEWOOD)
    stick(m, rng, f.at(4.0, 5.05, -0.5), f.at(4.0, 5.15, 1.25), 0.18, tint=BLACK)
    beam(m, rng, [f.at(4.0, 5.05, 1.1), f.at(4.0, 2.5, 1.1)], 0.03, tint="#9a8c70")
    stone(m, rng, f.at(3.6, 0.02, 0.5), (0.8, 0.36, 0.12), moss=0.4)
    # millstone by the door
    t = stone_tint(rng, "#cfcac0", 0.3)
    lathe(m, f.at(2.35, 0.62, 0.32), [(0.09, -0.02), (0.09, -0.1), (0.62, -0.1), (0.64, -0.06), (0.64, 0.08), (0.6, 0.11), (0.09, 0.11), (0.09, -0.02)], lambda co, nn: t(co), "granite", n=16, axis=V((0, -1, 0.25)))
    c = (RACE_X, 0.1, 1.72)
    water_wheel(m, rng, c, 2.0, 0.95, 18, (4, 5, 11))
    for x0, y0, y1 in ((5.75, 2.4, -2.4),):  # the outer wall of the wheel pit
        w = Wall((x0, y1), (x0, y0), lambda q: 0.65 + 0.75 * ss(1.5, 0.6, abs(q - 2.5)), 0.42)
        blocks(m, rng, w, 0.34, (0.5, 0.95), moss=0.7)
    stone(m, rng, (5.55, 0.1, 1.5), (0.22, 0.3, 0.18), moss=0.5)
    quad(m, [V((x, y, 0.06)) for x, y in ((3.85, -2.4), (5.4, -2.4), (5.4, 2.4), (3.85, 2.4))], "granite", mulc(C("#41514c"), 0.4), UP)
    trough(m, rng, RACE_X, 0.35, 3.1, RACE, end=True)
    for x in (RACE_X - 0.55, RACE_X + 0.55):
        stick(m, rng, (x + (0.3 if x > RACE_X else -0.1), 2.7, -0.1), (x, 2.6, RACE - 0.3), 0.18, tint=BLACK)
    stick(m, rng, (RACE_X - 0.75, 2.62, RACE - 0.36), (RACE_X + 0.8, 2.62, RACE - 0.36), 0.18, tint=BLACK)
    floor(m, rng, -3.4, 3.4, -2.1, 2.1)
    ivy_on(m, rng, ws[3], 1.0, 4.2, 26, 0.9)
    foot(m, rng, [(5.95, -2.3), (3.8, -2.7), (-3.9, -2.6), (-3.9, 2.6), (3.8, 2.6), (6, 2.4)], 34)
    return m


def trough(m, rng, x, y0, y1, z, w=0.9, end=False, wet=True, gap=None):
    """Wooden channel along Y, the water at height z."""
    for sg in (-1, 1):
        for k, h in ((0, -0.12), (1, 0.12)):
            a, b = V((x + sg * w / 2, y0 + rng.uniform(0, 0.1), z + h)), V((x + sg * w / 2, y1, z + h + rng.uniform(-0.02, 0.02)))
            if gap and sg == gap[0] and k == 1:
                board(m, rng, a, a.lerp(b, gap[1]), 0.24, 0.03, X, WOODS, jag=0.12)
                board(m, rng, b, a.lerp(b, gap[2]), 0.24, 0.03, X, WOODS, jag=0.12)
            else:
                board(m, rng, a, b, 0.24, 0.03, X, WOODS, jag=0.03)
    for k in (-1, 0, 1):
        board(m, rng, (x + k * w / 3, y0, z - 0.24), (x + k * w / 3, y1, z - 0.24), w / 3, 0.03, UP, BLACK)
    n = max(2, round((y1 - y0) / 1.2))
    for k in range(n + 1):
        y = y0 + 0.12 + (y1 - y0 - 0.24) * k / n
        for sg in (-1, 1):
            stick(m, rng, (x + sg * (w / 2 + 0.06), y, z - 0.34), (x + sg * (w / 2 + 0.06), y, z + 0.3), 0.08, tint=BLACK)
        stick(m, rng, (x - w / 2 - 0.15, y, z - 0.31), (x + w / 2 + 0.15, y, z - 0.31), 0.1, tint=BLACK)
        if k % 2:
            stick(m, rng, (x - w / 2 - 0.1, y, z + 0.3), (x + w / 2 + 0.1, y, z + 0.3), 0.07, tint=BLACK)
    if wet:
        c = C("#27332f")
        quad(m, [V((x - w / 2, y0 + 0.1, z)), V((x + w / 2, y0 + 0.1, z)), V((x + w / 2, y1, z)), V((x - w / 2, y1, z))], "gloss_water", [c] * 4, UP)


def race_wood(rng):
    """A length of the wooden race on trestles, green with weed, one board sprung: 5 m along Y."""
    m = M()
    trough(m, rng, 0, -2.5, 2.5, RACE, gap=(1, 0.3, 0.52))
    for y in (-1.7, 1.7):
        for sg in (-1, 1):
            stick(m, rng, (sg * 1.05, y + rng.uniform(-0.1, 0.1), -0.15), (sg * 0.45, y, RACE - 0.36), 0.2, tint=BLACK)
            stone(m, rng, (sg * 1.03, y, 0.02), (0.28, 0.28, 0.14), rng.uniform(0, 1), moss=0.7)
        stick(m, rng, (-0.85, y, RACE - 0.42), (0.85, y, RACE - 0.42), 0.2, tint=BLACK)
        stick(m, rng, (-0.95, y + 0.08, 0.75), (0.68, y + 0.08, 2.5), 0.12, tint=WOODS)
        stick(m, rng, (0.95, y - 0.08, 0.75), (-0.68, y - 0.08, 2.5), 0.12, tint=WOODS)
    for sg in (-1, 1):
        stick(m, rng, (sg * 0.62, -1.6, 2.9), (sg * 0.92, 1.6, 0.95), 0.11, tint=WOODS)
    for k in range(15):  # weed hanging where it leaks
        y, sg = rng.uniform(-2.3, 2.3), rng.choice((-1, 1))
        s_ = rng.uniform(0.35, 0.8)
        o = V((sg, 0, 0))
        card(m, (sg * 0.52, y, RACE - 0.1), -UP + o * 0.15, Y, s_, 0.4, "grass_short", mulc(leafc("gloom", rng), 0.8), normal=o + UP * 0.4, segs=1, face=o)
    quad(m, [V((math.cos(a) * 0.55 + 0.55, math.sin(a) * 0.4 - 0.4, 0.035)) for a in [math.tau * k / 8 for k in range(8)]][:4], "gloss_water", [C("#27332f")] * 4, UP)
    quad(m, [V((math.cos(a) * 0.55 + 0.55, math.sin(a) * 0.4 - 0.4, 0.035)) for a in [math.tau * k / 8 for k in (4, 5, 6, 7)]], "gloss_water", [C("#27332f")] * 4, UP)
    quad(m, [V((math.cos(a) * 0.55 + 0.55, math.sin(a) * 0.4 - 0.4, 0.035)) for a in [math.tau * k / 8 for k in (7, 0, 3, 4)]], "gloss_water", [C("#27332f")] * 4, UP)
    foot(m, rng, [(1.1, -2.0), (1.1, 2.0), (-1.1, 2.0), (-1.1, -2.0)], 18, 0.4, (0.4, 0.9))
    return m


def race_stone(rng):
    """The leat at the ground: a stone channel, black water, a sluice whose board is wedged half up."""
    m = M()
    for x in (-1.12, 0.62):
        blocks(m, rng, Wall((x, 2.5), (x, -2.5), broken(rng, 0.5, 0.72, 0.6), 0.5), 0.36, (0.5, 0.95), moss=0.75)
    c = C("#27332f")
    for k in range(4):
        y0, y1 = -2.5 + 1.25 * k, -1.25 + 1.25 * k
        quad(m, [V((-0.75, y0, 0.35)), V((0.75, y0, 0.35)), V((0.75, y1, 0.35)), V((-0.75, y1, 0.35))], "gloss_water", [c] * 4, UP)
    y = 0.25  # the sluice
    for sg in (-1, 1):
        stick(m, rng, (sg * 0.78, y, -0.1), (sg * 0.8, y, 2.15), 0.2, tint=BLACK)
        stick(m, rng, (sg * 0.8, y + 0.1, 1.3), (sg * 0.85, y + 1.0, 0.45), 0.12, tint=WOODS)
    stick(m, rng, (-1.1, y, 2.12), (1.1, y, 2.18), 0.24, 0.2, tint=BLACK)
    for k in range(3):
        board(m, rng, (-0.66, y, 0.62 + 0.27 * k), (0.66, y, 0.66 + 0.27 * k), 0.26, 0.03, Y, WOODS)
    for x in (-0.3, 0.3):
        stick(m, rng, (x, y - 0.05, 0.55), (x + 0.02, y - 0.05, 2.45), 0.08, tint=BLACK)
    stick(m, rng, (-0.55, y, 2.45), (0.6, y, 2.5), 0.09, tint=PALEWOOD)
    stick(m, rng, (0.45, y - 0.12, 1.2), (0.95, y - 0.2, 1.42), 0.1, tint=PALEWOOD)  # the wedge
    board(m, rng, (-1.2, -1.3, 0.76), (1.25, -1.35, 0.78), 0.34, 0.035, UP, WOODS)  # a plank to cross by
    board(m, rng, (-1.15, -1.66, 0.75), (1.2, -1.68, 0.78), 0.3, 0.035, UP, WOODS)
    for k in range(9):  # drowned grass
        p = V((rng.choice((-1, 1)) * rng.uniform(0.4, 0.62), rng.uniform(-2.3, 2.3), 0.33))
        weed(m, rng, p, rng.uniform(0.3, 0.7), 1, "sage")
    foot(m, rng, [(1.25, -2.4), (1.25, 2.4), (-1.25, 2.4), (-1.25, -2.4)], 26, 0.3, (0.35, 0.85))
    return m


def gen_mill_race(rng, v):
    return (race_wood, race_stone)[v](rng)


def millstone(m, rng, at, axis, r=0.75, h=0.26, chip=None, tint="#d8d2c6", half=None):
    """A dressed millstone: eye, harps of furrows, a worn iron-grey rim. half = (from, to) angles of a broken piece."""
    q = V(axis).to_track_quat("Z", "Y").to_matrix()
    at, n = V(at), 32
    f = stone_tint(rng, tint, 0.35)
    a0, a1 = half or (0.0, math.tau)
    P_ = lambda a, rr, z: at + q @ (flat(a) * rr * (1 - 0.13 * (math.exp(-((a - chip) / 0.22) ** 2) if chip is not None and rr > 0.6 * r else 0)) + UP * z)  # noqa: E731
    uvf = lambda p: (lambda l: ((l.x + l.z) / 1.5, (l.y + l.z) / 1.5))(q.transposed() @ (p - at))  # noqa: E731
    re = 0.13 * r / 0.75
    for k in range(n):
        a, b = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
        dent = -0.022 if k % 2 else 0.0
        sw = 0.42  # furrows run aslant
        top = [P_(a + sw, re, h), P_(b + sw, re, h), P_(b, r * 0.95, h + dent), P_(a, r * 0.95, h + dent)]
        kk = 0.55 if k % 2 else 1.0
        quad(m, top, "granite", [mulc(f(p, 0.3), kk) for p in top], q @ UP, [uvf(p) for p in top])
        bot = [P_(a, re, 0), P_(b, re, 0), P_(b, r * 0.97, 0), P_(a, r * 0.97, 0)]
        quad(m, bot, "granite", [mulc(f(p), 0.8) for p in bot], q @ -UP, [uvf(p) for p in bot])
        for z0, z1, r0, r1 in ((0.0, 0.03, 0.97, 1.0), (0.03, h - 0.04, 1.0, 1.0), (h - 0.04, h, 1.0, 0.95)):
            s_ = [P_(a, r * r0, z0), P_(b, r * r0, z0), P_(b, r * r1, z1 + (dent if z1 == h else 0)), P_(a, r * r1, z1 + (dent if z1 == h else 0))]
            quad(m, s_, "granite", [mulc(f(p, 0.2), 0.85) for p in s_], q @ flat((a + b) / 2), [uvf(p) for p in s_])
        e = [P_(a + sw, re, h), P_(b + sw, re, h), P_(b, re, 0), P_(a, re, 0)]
        quad(m, e, "granite", [mulc(f(p), 0.35) for p in e], q @ -flat((a + b) / 2), [uvf(p) for p in e])
    if half:
        for a, sg in ((a0, -1), (a1, 1)):
            e = [P_(a, re, 0), P_(a, r * 0.98, 0), P_(a, r * 0.96, h), P_(a + 0.42, re, h)]
            quad(m, e, "granite", [mulc(f(p), 1.1) for p in e], q @ flat(a + sg * math.pi / 2), [uvf(p) for p in e])


def gen_mill_grindstone(rng, v):
    m = M()
    if v == 0:  # stones waiting to be dressed: one leans on a post, one lies broken in two
        stick(m, rng, (-0.55, 0.62, -0.2), (-0.5, 0.55, 1.35), 0.2, tint=BLACK, jag=0.1)
        millstone(m, rng, (-0.45, 0.38, 0.66), V((-0.12, -1, 0.38)), 0.78, 0.26, 2.2)
        millstone(m, rng, (0.95, -0.35, 0.02), V((0.05, -0.06, 1)), 0.74, 0.24, half=(0.35, 0.35 + math.pi * 1.08))
        millstone(m, rng, (1.08, -0.72, 0.0), V((-0.1, -0.16, 1)), 0.74, 0.24, half=(3.85, 3.85 + math.pi * 0.86))
        stick(m, rng, (-1.5, -0.55, 0.07), (0.1, -0.85, 0.09), 0.09, tint=PALEWOOD)  # lever
        for k, (x, y) in enumerate(((-1.35, 0.15), (-1.6, -0.1), (0.2, -1.05))):
            stone(m, rng, (x, y, 0.05), (0.16, 0.13, 0.1), k, moss=0.5)
        foot(m, rng, ring_(-1.1, 1.6, -1.0, 0.8), 16, 0.15, (0.3, 0.65))
    else:  # an edge runner: the stone still stands in its round bed, the horse has gone from the beam
        n = 14
        f = stone_tint(rng, STONE, 0.5)
        for k in range(n):
            a = math.tau * k / n
            stone(m, rng, flat(a) * 1.52 + UP * 0.2, (0.33, 0.15, 0.27), a + math.pi / 2, moss=0.55, jit=0.02)
        lathe(m, (0, 0, 0.0), [(1.42, 0.14), (0.62, 0.12), (0.55, 0.3), (0.3, 0.34), (0, 0.34)], lambda co, nn: mulc(f(co, 0.4), 0.7), "granite", n=18)
        stick(m, rng, (0, 0, 0.2), (0.03, 0, 1.75), 0.24, tint=BLACK)
        millstone(m, rng, (0.93, 0.0, 0.82), V((-1, 0.03, 0.03)), 0.7, 0.28, 3.4)
        beam(m, rng, [(-0.35, 0, 0.86), (1.4, 0, 0.83), (3.0, 0.1, 0.92)], 0.15, 0.15, tint=WOODS)
        stick(m, rng, (2.8, 0.1, 0.9), (2.85, 0.15, 0.25), 0.05, tint=WOODS)
        beam(m, rng, [(2.7, 0.1, 0.92), (2.75, -0.3, 0.45), (2.6, -0.65, 0.06), (2.1, -0.8, 0.03)], 0.04, tint="#8a7c62")  # trace
        for k in range(8):
            a = rng.uniform(0, 6.28)
            ball(m, flat(a) * rng.uniform(0.8, 1.25) + UP * 0.19, 0.05, C(rng.choice(("#5c6a44", "#6b6a4a", "#4c4438"))), "granite", 0.85, 1)
        foot(m, rng, circle(1.7, 10) + circle(1.7, 10)[:1], 16, 0.15, (0.3, 0.6))
    return m


SETS = [("croft_house", gen_croft_house, 5), ("croft_ruin", gen_croft_ruin, 4), ("croft_barn", gen_croft_barn, 3), ("croft_byre", gen_croft_byre, 2),
        ("croft_shed", gen_croft_shed, 3), ("croft_granary", gen_croft_granary, 2), ("croft_henhouse", gen_croft_henhouse, 2),
        ("croft_pigsty", gen_croft_pigsty, 2), ("croft_cellar", gen_croft_cellar, 1), ("croft_oast", gen_croft_oast, 1),
        ("postmill", gen_postmill, 1), ("postmill_ruin", gen_postmill_ruin, 1), ("mill_sail", gen_mill_sail, 1), ("mill_house", gen_mill_house, 1),
        ("mill_race", gen_mill_race, 2), ("mill_grindstone", gen_mill_grindstone, 2)]

if __name__ == "__main__":
    P.run(SETS)

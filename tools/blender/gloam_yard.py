"""Yards of the Gloamfields: fences, dry stone walls, gates, carts, tools and everything else that stood about a farm when its people
stopped being quite awake. Rain-black wood, mossy stone, rust, sacking.
  tools/blender/blend.sh tools/blender/gloam_yard.py [only=yard_fence,yard_cart]
-> assets/source_models/gloam (see gloam.py, docs/gloam/GLOAM_PLAN.md). Fronts face -Y, feet at z = 0.

HOW THE PIECES JOIN  Fences, gates, stiles, walls and hurdles are 3 m long along X and join at x = -1.5 / +1.5.
  yard_fence_01..06    posts stand at x = +-1.42, so two pieces meet in a pair of posts; rails 1.1 m high
  yard_gate_01..03     fill 3 m between two pieces (01 field gate, 02 garden wicket, 03 stone posts, tied shut)
  yard_stile_01        goes between fences, _02 between walls
  yard_wall_01         straight, 1.25 m high;  _05 broken in the middle, _06 ends in a gate stone at x = +1.5 (put yard_gate_03 or nothing after it)
  yard_wall_02         low, 0.7 m (joins with itself)
  yard_wall_03         corner: arms end at x = -1.5 and at y = -1.5, the corner stands on the origin
  yard_wall_04         end: joins at x = -1.5, finished at x = +1.2
  yard_hurdle_01..04   1.1 m high wattle"""
import functools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gloam as P  # noqa: E402
from forest_finds import into  # noqa: E402
from gloam import *  # noqa: E402,F403
from gloam import C, GREEN, PUMPKIN, WIND, X, Y, math, noise  # noqa: E402,F401

V = Vector
OLD, GREY, BLACK, PALE = "#bebfbf", "#a6a9ab", "#767779", "#dcd9d2"  # washes over the dark board picture
CORD, RUST, IRON = "#6a604e", "#64483c", "#6e6c69"
ALGAE = C("#5c6e48")
FRONT = V((0, -1, 0))


def nz(p, k=1.0, s=0.0):
    return noise.noise(V((p[0] * k + s, p[1] * k, p[2] * k)))


def R3(x=0.0, y=0.0, z=0.0):
    return Matrix.Rotation(z, 3, "Z") @ Matrix.Rotation(y, 3, "Y") @ Matrix.Rotation(x, 3, "X")


WET = {"wood_end": (0.5, 0.66, 0.9), "sack": (0.74, 0.86, 1.08), "straw": (0.72, 0.84, 1.0), "thatch": (0.8, 0.9, 1.0), "wicker": (0.78, 0.88, 1.05), "soil": (0.72, 0.84, 1.0), "homespun": (0.84, 0.9, 1.0)}


def rain(c, mat):
    """Years of rain: what was golden is grey, what was bright is dull."""
    if mat in WET:
        return tuple(x * k for x, k in zip(c, WET[mat]))
    if mat in ("detail", "bone"):
        v = max(c[:3])
        k = 1 if v < 0.1 else (0.1 + (v - 0.1) * 0.5) / v
        return tuple(x * k for x in c[:3])
    return c


def light(most=6):
    """At most six materials: the rarest are folded into their nearest kin."""
    kin = {"bark_dead": "planks", "wood_end": "planks", "homespun": "sack", "stone_block": "granite", "gloss_wet": "detail", "straw": "thatch", "metal_rust": "detail", "gloss_water": "detail", "bark_oak": "planks", "bone": "detail"}

    def deco(fn):
        @functools.wraps(fn)
        def g(rng, v):
            m = fn(rng, v)
            while True:
                n = {}
                for f in m.faces:
                    n[f[3]] = n.get(f[3], 0) + len(f[0]) - 2
                can = [k for k in n if kin.get(k) in n]
                if len(n) <= most or not can:
                    m.faces = [(f[0], f[1], [rain(c, f[3]) for c in f[2]], *f[3:]) for f in m.faces]
                    return m
                a = min(can, key=lambda k: n[k])
                m.faces = [(*f[:3], kin[a], *f[4:]) if f[3] == a else f for f in m.faces]
        return g
    return deco


# ================================================================ surfaces

def quad(m, p, mat, cols, out, uv=None, nrm=None):
    """A face of 3 or 4 points turned towards `out`."""
    p = [V(x) for x in p]
    if not isinstance(cols, list):
        cols = [cols] * len(p)
    uv = uv or [(x.x + x.y * 0.5, x.z + x.y * 0.5) for x in p]
    fn = (p[1] - p[0]).cross(p[2] - p[0]) if len(p) == 3 else (p[2] - p[0]).cross(p[3] - p[1])
    if fn.length < 1e-9:
        return
    fn.normalize()
    if fn.dot(V(out)) < 0:
        p, cols, uv, fn, nrm = p[::-1], cols[::-1], uv[::-1], -fn, nrm[::-1] if nrm else None
    m.face([m.v(x) for x in p], uv, cols, mat, nrm or [fn] * len(p))


def turn(m, at, prof, col, mat="detail", n=12, axis=UP, tu=0.5, tv=0.5, wob=0.0, seed=0.0, squash=1.0, smooth=False):
    """Turned body from [(radius, height)]: smooth round, crisp along the profile. col(co) or a colour. Points run bottom to top on
    the outside; going on downwards inside gives the inner wall."""
    at, q = V(at), V(axis).normalized().to_track_quat("Z", "Y").to_matrix()
    f = col if callable(col) else (lambda co, *_: col)
    big = max(r for r, _ in prof)
    ur = max(1, round(big * math.tau / tu))
    pt = lambda i, r, z: at + q @ V((math.cos(i * math.tau / n) * r * (1 + wob * nz((math.cos(i * math.tau / n), math.sin(i * math.tau / n), z * 2), 1.4, seed)),  # noqa: E731
                                     math.sin(i * math.tau / n) * r * squash * (1 + wob * nz((math.cos(i * math.tau / n), math.sin(i * math.tau / n), z * 2), 1.4, seed)), z))
    run, seg = 0.0, []
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        e = max(math.hypot(r1 - r0, z1 - z0), 1e-6)
        seg.append(((z1 - z0) / e, -(r1 - r0) / e))
    for g_, ((r0, z0), (r1, z1)) in enumerate(zip(prof, prof[1:])):
        ln = math.hypot(r1 - r0, z1 - z0)
        nr, nzz = (z1 - z0) / max(ln, 1e-6), -(r1 - r0) / max(ln, 1e-6)
        for i in range(n):
            idx = [(i, r0, z0, 0), (i + 1, r0, z0, 0), (i + 1, r1, z1, 1), (i, r1, z1, 1)]
            if r0 < 1e-5:
                idx = idx[1:]
            elif r1 < 1e-5:
                idx = idx[:3]
            p = [pt(a, r, z) for a, r, z, _ in idx]
            ns = [q @ (flat(a * math.tau / n) * nr + UP * nzz) for a, *_ in idx]
            if smooth:
                near = [seg[max(0, min(len(seg) - 1, g_ + (1 if e else -1)))] for *_, e in idx]
                ns = [(x + q @ (flat(i_[0] * math.tau / n) * b[0] + UP * b[1])).normalized() if (x + q @ (flat(i_[0] * math.tau / n) * b[0] + UP * b[1])).length > 0.1 else x for x, i_, b in zip(ns, idx, near)]
            quad(m, p, mat, [f(x) for x in p], sum(ns, V()), [(a / n * ur, (run + ln * e) / tv) for a, _, _, e in idx] if abs(nr) > 0.3 else [(math.cos(a * math.tau / n) * r / tu, math.sin(a * math.tau / n) * r / tv) for a, r, _, _ in idx], ns)
        run += ln


def drape(m, rng, grid, tint="#a8a094", out=None, mat="homespun", uv=0.8, skip=None, foot=0.35, var=0.3):
    """Cloth over a grid of points, two sided, dirtier towards the ground."""
    c, sd = C(tint), rng.uniform(0, 60)
    sheet(m, grid, mat, lambda co, t: mulc(mixc(c, C("#5c5a46"), foot * smooth01(0.8 - co.z * 1.3 + nz(co, 1.8, sd) * 0.8)), 0.9 + var * nz(co, 1.6, sd)), uv, outward=out or (lambda q: FRONT), back=mulc(c, 0.6), skip=skip)


def leaning(m, k0, dx=0.0, dy=0.0, twist=0.0, z0=0.0):
    """Everything since vertex k0 leans: nothing stands straight here any more."""
    for i in range(k0, len(m.verts)):
        p = m.verts[i]
        h = max(0.0, p.z - z0)
        a = twist * h
        m.verts[i] = V((p.x * math.cos(a) - p.y * math.sin(a) + dx * h, p.x * math.sin(a) + p.y * math.cos(a) + dy * h, p.z))


# ================================================================ wood, rope, iron

def tone(rng, tint=OLD, damp=0.55):
    """Old wood: blotchy, black and green towards the ground."""
    c, sd = mulc(C(tint), rng.uniform(0.78, 1.12)), rng.uniform(0, 60)

    def f(co, *_):
        q = mulc(c, 0.95 + 0.35 * nz(co, 2.1, sd))
        t = damp * smooth01(0.5 - co.z * 0.9 + 0.5 * nz(co, 1.8, sd))
        return mixc(q, mulc(ALGAE, 0.95), t)
    return f


def board(m, rng, a, b, w=0.18, t=0.035, up=UP, tint=OLD, col=None, taper_=1.0, jag=0.0, bow=0.0, segs=1, damp=0.55, point=0.0, worn=0.0):
    """A board from a to b, w wide, t thick along `up`. bow bends it along `up`, jag = splintered end, point = pale-pointed end, worn = wavy edges."""
    a, b = V(a), V(b)
    d = b - a
    ln = d.length
    d.normalize()
    s = V(up).cross(d)
    s = (s if s.length > 1e-3 else d.orthogonal()).normalized()
    n = d.cross(s).normalized()
    f = col or tone(rng, tint, damp)
    st, v0, sd = rng.randrange(5) * 0.2, rng.random(), rng.uniform(0, 50)
    segs = max(segs, 3 if bow else 1)
    cut = [k / segs for k in range(segs + 1)]
    if point:
        cut = cut[:-1] + [1 - point / ln, 1.0]
    rings = []
    for k, e in enumerate(cut):
        ww = w / 2 * (1 + (taper_ - 1) * e)
        if point and k == len(cut) - 1:
            ww *= 0.12
        mid = a + d * ln * e + n * bow * math.sin(math.pi * e)
        r = []
        for i, j in ((-1, 1), (1, 1), (1, -1), (-1, -1)):
            p = mid + s * i * (ww * (1 + worn * nz((e * 5, i, sd), 1.3))) + n * j * t / 2
            if k == len(cut) - 1 and jag:
                p += d * jag * (1 if i > 0 else -0.6) * (1.0 if j > 0 else 0.5)
            r.append(p)
        rings.append(r)
    for k in range(len(rings) - 1):
        va, vb = v0 + cut[k] * ln / 1.7, v0 + cut[k + 1] * ln / 1.7
        for i, nn in enumerate((n, s, -n, -s)):
            j = (i + 1) % 4
            u0, u1 = (st + 0.012, st - 0.012 + 0.2 * max(1, round(w / 0.2 - 0.1))) if i % 2 == 0 else (st + 0.02, st + 0.07)
            q = [rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]]
            quad(m, q, "planks", [mulc(f(x), 1 if i % 2 == 0 else 0.8) for x in q], nn, [(u0, va), (u1, va), (u1, vb), (u0, vb)])
    for r, nn in ((rings[0], -d), (rings[-1], d)):
        quad(m, r, "planks", [mulc(f(x), 0.9) for x in r], nn, [(st + 0.02, v0), (st + 0.08, v0), (st + 0.08, v0 + 0.02), (st + 0.02, v0 + 0.02)])


def grain(m, n0, rng):
    """Round wood shows one board's grain only, not five boards wrapped round it."""
    o = rng.randrange(5) * 0.2 + 0.02
    for k in range(n0, len(m.faces)):
        f = m.faces[k]
        if f[3] == "planks" and len(f[0]) == 4:
            m.faces[k] = (f[0], tuple((o + 0.16 * (1 - abs(1 - 2 * (u % 1.0 if u != 1 else 1.0))), w) for u, w in f[1]), *f[2:])


def pole(m, rng, a, b, r=0.05, tint=OLD, sides=6, segs=3, sag=0.03, thin=0.85, caps=(None, "flat"), damp=0.55, col=None, tip=None):
    """Crooked round wood. tip = radius of a sharpened end."""
    a, b = V(a), V(b)
    f = col or tone(rng, tint, damp)
    d = (b - a).normalized()
    s = d.orthogonal().normalized()
    q = d.cross(s)
    wx, wy = rng.uniform(-1, 1) * sag, rng.uniform(-1, 1) * sag
    pts = [a.lerp(b, k / segs) + (s * wx + q * wy) * math.sin(math.pi * k / segs) + (s * wy - q * wx) * 0.5 * math.sin(math.tau * k / segs) for k in range(segs + 1)]
    rr = [r * (1 - (1 - thin) * k / segs) * rng.uniform(0.94, 1.07) for k in range(segs + 1)]
    if tip is not None:
        pts.append(pts[-1] + d * r * 2.2)
        rr.append(tip)
    n0 = len(m.faces)
    tube(m, pts, rr, "planks", sides=sides, tex_w=9, tex_h=1.6, colfn=lambda t, th, co: f(co), cap0=caps[0], cap1=caps[1], cap_mat="planks")
    grain(m, n0, rng)
    return pts


def rod(m, pts, r=0.012, col=CORD, sides=4, mat="detail", r1=None, twist=False, cap=None):
    """Rope, withy, wire or handle through points."""
    c = C(col) if isinstance(col, str) else col
    n = len(pts)
    tube(m, [V(p) for p in pts], [r + ((r1 or r) - r) * k / (n - 1) for k in range(n)], mat, sides=sides, colfn=(lambda f, th, co: mulc(c, 0.72 + 0.35 * (int(f * n * 2) % 2))) if twist else (lambda f, th, co: mulc(c, 0.85 + 0.2 * math.sin(th))), cap0=cap, cap1=cap, cap_mat=mat)


def slack(m, a, b, sag=0.12, r=0.012, col=CORD, n=5, sides=4):
    a, b = V(a), V(b)
    pts = [a.lerp(b, k / n) - UP * sag * math.sin(math.pi * k / n) for k in range(n + 1)]
    rod(m, pts, r, col, sides, twist=True)
    return pts


def lash(m, at, axis, r, turns=2, thick=0.016, col=CORD):
    """Rope wound round a joint."""
    ax = V(axis).normalized()
    s, c, n = ax.orthogonal().normalized(), C(col), 6
    tube(m, [V(at) + ax * (k / n - turns / 2) * thick * 2 + (Matrix.Rotation(k * math.tau / n, 3, ax) @ s) * r * 1.08 for k in range(turns * n + 1)], [thick] * (turns * n + 1), "detail", sides=3, colfn=lambda f, th, co: mulc(c, 0.8 + 0.2 * math.sin(f * 50)))


def rust(rng, k=1.0):
    a, b, sd = C(IRON, k), C(RUST, k), rng.uniform(0, 50)
    return lambda co, *_: mixc(a, b, smooth01(0.5 + 1.5 * nz(co, 5, sd)))


def strap(m, rng, a, b, w=0.05, up=FRONT, t=0.012):
    """Flat iron: hinges, tyres, bands."""
    n0 = len(m.faces)
    board(m, rng, a, b, w, t, up, col=rust(rng))
    m.faces[n0:] = [(*f[:3], "metal_rust", *f[4:]) for f in m.faces[n0:]]


def plate(m, pts, n, t, col, mat="metal_rust", edge=0.75):
    """A flat convex-ish blade from its outline, t thick along n."""
    n = V(n).normalized()
    pts = [V(p) for p in pts]
    c = sum(pts, V()) / len(pts)
    f = col if callable(col) else (lambda co, *_: col)
    k = len(pts)
    for s in (-1, 1):
        for i in range(k):
            q = [c + n * s * t / 2, pts[i] + n * s * t / 2, pts[(i + 1) % k] + n * s * t / 2]
            quad(m, q, mat, [f(x) for x in q], n * s)
    for i in range(k):
        a, b = pts[i], pts[(i + 1) % k]
        q = [a - n * t / 2, b - n * t / 2, b + n * t / 2, a + n * t / 2]
        quad(m, q, mat, [mulc(f(x), edge) for x in q], (a + b) / 2 - c)


def strip(m, a, b, n, t, col, mat="metal_rust"):
    """A bent blade between two rows of points (sickle, scythe, hoop): two sided."""
    f = col if callable(col) else (lambda co, *_: col)
    for i in range(len(a) - 1):
        q = [V(a[i]), V(a[i + 1]), V(b[i + 1]), V(b[i])]
        nn = V(n).normalized()
        for s in (-1, 1):
            p = [x + nn * s * t / 2 for x in q]
            quad(m, p, mat, [f(p[0]), f(p[1]), mulc(f(p[2]), 1.35), mulc(f(p[3]), 1.35)], nn * s)


# ================================================================ stone

def stonecol(rng, moss=0.4, tint=None):
    c, sd = mulc(C(tint or rng.choice(("#dedad2", "#c8c6c4", "#d2c8b8", "#b4b2b0"))), rng.uniform(0.75, 1.12)), rng.uniform(0, 60)
    g = GREEN(P.MOSS_GREEN, 1.3)

    def f(co, n):
        q = mulc(c, 0.62 + 0.38 * smooth01(co.z / 0.5 + 0.25))
        return mixc(q, g, min(0.9, moss * (smooth01((n.z - 0.4) * 2 + nz(co, 2.2, sd)) + 0.5 * smooth01(0.35 - co.z * 1.4 + nz(co, 2, sd) * 0.8))))
    return f


def stone(m, rng, c, half, r=None, moss=0.4, ch=0.03, ends=True, jit=0.018, tint=None, mat="granite", uv=0.9, two=True):
    """A hand-broken stone of the wall: worn edges on the faces towards +-Y (26 triangles)."""
    c, r = V(c), r or R3()
    hx, hy, hz = half
    ch = min(ch, hx * 0.4, hz * 0.4)
    f, o = stonecol(rng, moss, tint), V([rng.uniform(0, 9) for _ in range(3)])
    j = lambda: rng.uniform(-jit, jit)  # noqa: E731
    put = lambda q: c + r @ q  # noqa: E731
    loops = {}
    for s in (-1, 1):
        base = [V((x * hx + j(), s * (hy - ch) + j(), z * hz + j())) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        bulge = rng.uniform(0.0, 0.03)
        loops[s] = base
        if s == 1 and not two:
            continue
        inner = [V((q.x * (1 - ch / hx) + j() * 0.5, s * (hy + bulge) + j() * 0.6, q.z * (1 - ch / hz) + j() * 0.5)) for q in base]
        out = r @ V((0, s, 0))
        no = [r @ V((x * 0.62, s * 0.55, z * 0.62)).normalized() for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        ni = [(out * 0.86 + q * 0.3).normalized() for q in no]
        tex = lambda q: ((q.x + o.x) / uv, (q.z + o.z) / uv)  # noqa: E731
        quad(m, [put(q) for q in inner], mat, [f(put(q), n) for q, n in zip(inner, ni)], out, [tex(q) for q in inner], ni)
        for i in range(4):
            k = (i + 1) % 4
            q, nn = [base[i], base[k], inner[k], inner[i]], [no[i], no[k], ni[k], ni[i]]
            quad(m, [put(x) for x in q], mat, [mulc(f(put(x), n), 0.8 if e < 2 else 1) for e, (x, n) in enumerate(zip(q, nn))], out * 0.5 + nn[0] + nn[1], [tex(x) for x in q], nn)
    a, b = loops[-1], loops[1]
    for i, k, n in ((3, 2, V((0, 0, 1))), (1, 2, V((1, 0, 0))), (0, 3, V((-1, 0, 0)))):
        if n.z or ends:
            q, nn = [a[i], a[k], b[k], b[i]], r @ n
            quad(m, [put(x) for x in q], mat, [f(put(x), nn) for x in q], nn, [((x.x + x.z + o.x) / uv, (x.y + o.y) / uv) for x in q])


def drystone(m, rng, a, b, top, half=0.27, batter=0.09, moss=0.4, course=0.165, cope=0.0, gone=None, w=(0.2, 0.46), core=True):
    """Dry wall between two points on the ground, stones cut off exactly at both ends; top(x) = height where the courses stop,
    cope = height of the stones set on edge along the top."""
    a, b = V(a), V(b)
    d = (b - a)
    ln = d.length
    d.normalize()
    rz = R3(z=math.atan2(d.y, d.x))
    z, j = -0.06, 0
    while z < 2.4:
        h, x, any_ = course * rng.uniform(0.82, 1.2), 0.0, False
        x0 = -rng.uniform(0, 0.2)
        x = x0
        while x < ln - 0.01:
            ww = rng.uniform(*w)
            if ln - (x + ww) < 0.13:
                ww = ln - x
            lo = max(0.0, x)
            mid, hw = (lo + x + ww) / 2, (x + ww - lo) / 2
            if hw > 0.02 and z + h * 0.7 < top(mid) and not (gone and gone(mid, z + h / 2)):
                hy = half - batter * (z / 1.2) + rng.uniform(-0.02, 0.025)
                stone(m, rng, a + d * mid + UP * (z + h / 2), (hw - 0.004, hy, h / 2 - 0.003), rz @ R3(y=rng.uniform(-0.03, 0.03)), moss, ends=mid < 0.35 or mid > ln - 0.35 or z + h * 2 > top(mid) or bool(gone))
                any_ = True
            x += ww
        z += h
        j += 1
        if not any_:
            break
    if core:  # dark filling behind the joints
        n, dark = 8, C("#23231f")
        for k in range(n):
            x0, x1 = k * ln / n, (k + 1) * ln / n
            h = min(top(x0 + 0.02), top((x0 + x1) / 2), top(x1 - 0.02)) - course * 1.2
            if h > 0.1 and not (gone and gone((x0 + x1) / 2, 0.4)):
                q = [a + d * x0, a + d * x1, a + d * x1 + UP * h, a + d * x0 + UP * h]
                for s in (-1, 1):
                    quad(m, q, "granite", dark, rz @ V((0, s, 0)))
    if cope:
        x, lean = 0.0, rng.choice((-1, 1)) * 0.16
        while x < ln - 0.03:
            ww = rng.uniform(0.09, 0.17)
            ww = ln - x if ln - x - ww < 0.08 else ww
            h, mid = cope * rng.uniform(0.75, 1.2), x + ww / 2
            t = top(mid)
            if t > 0.3 and not (gone and gone(mid, t)):
                edge = min(1.0, mid / 0.2, (ln - mid) / 0.2)
                stone(m, rng, a + d * mid + UP * (t + h * 0.42), (ww / 2, (half - batter) * rng.uniform(0.9, 1.15), h / 2 + 0.02), rz @ R3(y=lean * edge + rng.uniform(-0.05, 0.05) * edge), moss + 0.25, ch=0.025, jit=0.014)
            x += ww


def loose(m, rng, at, half, r=None, moss=0.5, **kw):
    """A single stone, rounder than those of the wall."""
    k0 = len(m.verts)
    h = min(half)
    stone(m, rng, at, half, r, moss, ch=h * 0.45, jit=h * 0.16, **kw)
    c, n = V(at), (r or R3()) @ UP
    tw = [rng.uniform(-0.25, 0.25) for _ in range(2)]
    for i in range(k0, len(m.verts)):
        d = m.verts[i] - c
        t = d.dot(n) / half[2]
        m.verts[i] = c + n * d.dot(n) + (d - n * d.dot(n)) * (1 - 0.2 * t) + V((tw[0], tw[1], 0)) * h * t


def rocks(m, rng, n, cx, cy, sx, sy, s=0.13, moss=0.5):
    """Stones fallen into the grass."""
    for _ in range(n):
        k = s * rng.uniform(0.6, 1.4)
        loose(m, rng, (cx + rng.uniform(-sx, sx), cy + rng.uniform(-sy, sy), k * 0.45), (k * rng.uniform(0.9, 1.5), k, k * 0.7), R3(rng.uniform(-0.35, 0.35), rng.uniform(-0.3, 0.3), rng.uniform(0, 6)), moss)


# ================================================================ what grows over it

def sprout(m, rng, at, h=0.6, n=4, cell="nettle", tone_="nettle", spread=0.14, k=1.0):
    """Weeds standing at a place."""
    for i in range(n):
        d = (UP + WIND * 0.12 + rand_unit(rng) * 0.25).normalized()
        a, s = i * 2.4 + rng.uniform(-0.4, 0.4), h * rng.uniform(0.7, 1.1)
        card(m, V(at) + V((rng.gauss(0, spread), rng.gauss(0, spread), -0.03)), d, flat(a), s, s * 0.85, cell, mulc(leafc(tone_, rng), rng.uniform(0.8, 1.05) * k), normal=UP * 0.8 + d * 0.2, segs=1, ao_tip=0.55)


def creep(m, rng, pts, out, n=8, size=(0.3, 0.55), cell="ivy", tone_="ivy", spread=0.08):
    """Ivy or bindweed lying along a line of points, on the side `out`."""
    pts, out = [V(p) for p in pts], V(out).normalized()
    for k in range(n):
        p, d = point_on(pts, min(0.999, (k + rng.random()) / n))
        s = rng.uniform(*size)
        dd = (d * rng.choice((-0.6, 0.8)) - UP * 0.35 + rand_unit(rng) * 0.6)
        dd = (dd - out * dd.dot(out) + out * 0.18).normalized()
        card(m, p + out * 0.04 + rand_unit(rng) * spread, dd, dd.cross(out), s, s * 0.85, cell, mulc(leafc(tone_, rng), rng.uniform(0.75, 1.1)), normal=out + UP * 0.6, segs=1, ao_tip=0.8)


def web(m, at, right, up, s=0.4):
    n = V(right).cross(V(up))
    card(m, V(at), up, right, s, s, "cobweb", C("#8c908a"), normal=n, segs=1)


def moss_pad(m, rng, at, r, n=UP):
    """A cushion of moss."""
    c = GREEN(P.MOSS_GREEN, rng.uniform(0.5, 0.75))
    for k in range(3):
        ball(m, V(at) + flat(rng.uniform(0, 6.3)) * r * 0.7 * (k > 0) - UP * r * 0.1, r * rng.uniform(0.6, 1.1) * (1 if k == 0 else 0.7), c, squash=0.2, sub=1)


# ================================================================ fences

def posts(m, rng, xs=(-1.42, 1.42), h=1.2, r=0.075, lean=0.05, square=False, tint=OLD, y=0.0):
    tops = []
    for x in xs:
        t = V((x + rng.uniform(-lean, lean), y + rng.uniform(-lean, lean), h * rng.uniform(0.94, 1.08)))
        if square:
            board(m, rng, (x, y, -0.12), t, r * 1.9, r * 1.7, FRONT, tint, worn=0.1)
        else:
            pole(m, rng, (x, y, -0.12), t, r, tint, 7, 3, 0.02)
        tops.append(t)
    return tops


@light()
def gen_yard_fence(rng, v):
    """01 cleft rails through mortised posts, 02 pickets with gaps, 03 fallen and bramble-grown, 04 mended with the headboard of a bed,
    05 snake fence of stacked rails, 06 cleft pales bound with withy, boots on the posts."""
    m = M()
    if v == 0:
        posts(m, rng, (-1.42, 0.02, 1.42), 1.22, 0.09, 0.05, True)
        for k, z in enumerate((0.38, 0.7, 1.02)):
            for x0, x1 in ((-1.5, 0.06), (-0.04, 1.5)):
                s = rng.uniform(-0.05, 0.05)
                if k == 1 and x0 > -1:  # one end slipped out of its hole
                    board(m, rng, (x0, 0, z), (x1 - 0.12, -0.22, 0.12), 0.13, 0.055, FRONT, GREY, bow=0.03, worn=0.35, taper_=0.8)
                else:
                    board(m, rng, (x0, 0.02 * (k - 1), z), (x1, 0.02, z + s), 0.13, 0.055, FRONT, rng.choice((OLD, GREY)), bow=rng.uniform(-0.05, 0.05), worn=0.35)
        creep(m, rng, [(-1.42, -0.06, 0.1), (-1.4, -0.08, 0.9), (-1.0, -0.05, 1.05)], FRONT, 6, (0.22, 0.4))
        gf = [(-1.42, 0, 0), (0, 0, 0), (1.42, 0, 0)]
    elif v == 1:
        posts(m, rng, h=1.05, r=0.07, square=True)
        for z in (0.32, 0.8):
            board(m, rng, (-1.5, 0.05, z), (1.5, 0.05, z + rng.uniform(-0.04, 0.02)), 0.09, 0.045, FRONT, BLACK, bow=0.03)
        x, k = -1.4, 0
        while x < 1.42:
            w = rng.uniform(0.09, 0.13)
            h, ln = 1.1 + 0.12 * math.sin(x * 2.1 + 1) + rng.uniform(-0.05, 0.05), rng.uniform(-0.03, 0.03)
            if k == 9:
                board(m, rng, (x + 0.02, -0.02, 0.05), (x + 0.42, -0.1, 0.98), w, 0.025, FRONT, GREY, point=0.12)
            elif k == 10:
                board(m, rng, (x, 0.0, 0.0), (x, 0.0, 0.42), w, 0.025, FRONT, GREY, jag=0.1)
            elif k not in (4, 11):
                board(m, rng, (x, 0.005, 0.03), (x + ln, -0.005, h), w, 0.025, FRONT, rng.choice((PALE, OLD, GREY)), point=0.12)
            x += w + rng.uniform(0.045, 0.075)
            k += 1
        board(m, rng, (-0.95, -0.35, 0.03), (-0.1, -0.52, 0.03), 0.11, 0.025, UP, GREY, point=0.12)
        gf = [(-1.2, 0, 0), (-0.4, 0, 0), (0.5, 0, 0), (1.3, 0, 0)]
        sprout(m, rng, (0.62, 0.1, 0), 0.7, 4)
    elif v == 2:
        pole(m, rng, (-1.42, 0, -0.12), (-1.36, 0.04, 1.2), 0.085, OLD, 7)
        pole(m, rng, (0.1, 0, -0.1), (0.42, -0.5, 0.98), 0.08, GREY, 7)
        pole(m, rng, (1.42, 0, -0.12), (1.45, 0.02, 1.15), 0.085, OLD, 7)
        pole(m, rng, (-1.5, 0.05, 0.98), (0.4, -0.38, 0.72), 0.05, GREY, sag=0.07, segs=4, caps=("flat", "flat"))
        pole(m, rng, (-1.5, 0.05, 0.55), (-0.25, -0.3, 0.06), 0.05, OLD, sag=0.04, caps=("flat", "flat"))
        pole(m, rng, (0.3, -0.45, 0.06), (1.5, 0.05, 0.85), 0.048, OLD, sag=0.05, segs=4, caps=("flat", "flat"))
        pole(m, rng, (0.75, 0.3, 0.05), (1.5, 0.06, 0.4), 0.045, GREY, caps=("flat", "flat"))
        for k in range(5):  # brambles arch over it
            a = V((rng.uniform(-0.9, 0.9), rng.uniform(-0.1, 0.35), 0))
            b = a + V((rng.choice((-1, 1)) * rng.uniform(0.6, 1.0), rng.uniform(-0.6, 0.1), 0.05))
            pts = curve(rng, a, b, 0.95, 6, 0.04)
            rod(m, pts, 0.013, "#5c4a44", 4, r1=0.006)
            for t in range(6):
                p, d = point_on(pts, (t + 0.7) / 7)
                card(m, p, (d + rand_unit(rng) * 0.8 + UP * 0.3).normalized(), rand_unit(rng), 0.32, 0.3, "broadleaf_round", mulc(leafc("thorn", rng), rng.uniform(0.75, 1.1)), normal=UP, segs=1)
        gf = [(-1.42, 0, 0), (0, 0, 0), (1.42, 0, 0), (0.5, -0.4, 0)]
    elif v == 3:
        posts(m, rng, (-1.42, 1.42), 1.2, 0.085, 0.05)
        for z in (0.42, 0.92):
            pole(m, rng, (-1.5, 0.07, z), (-0.35, 0.07, z + 0.02), 0.045, OLD, caps=("flat", "flat"))
            pole(m, rng, (0.55, 0.07, z), (1.5, 0.07, z - 0.03), 0.045, OLD, caps=("flat", "flat"))
        s = M()  # the bed's head: two turned posts, boards between, a heart cut out
        for sx in (-1, 1):
            pole(s, rng, (sx * 0.52, 0, 0), (sx * 0.52, 0, 1.28), 0.042, GREY, 7, 1, 0, 1)
            turn(s, (sx * 0.52, 0, 1.28), [(0.03, 0), (0.06, 0.03), (0.065, 0.07), (0.035, 0.11), (0.0, 0.125)], tone(rng, GREY), "planks", 7)
        for k in range(7):
            x = -0.42 + 0.14 * k
            z = 1.28 - 0.32 * abs(x) ** 1.5
            if k == 3:
                board(s, rng, (x, 0, 0.42), (x, 0, 0.85), 0.135, 0.025, FRONT, OLD)
                board(s, rng, (x, 0, 1.02), (x, 0, z), 0.135, 0.025, FRONT, OLD)
            else:
                board(s, rng, (x, 0, 0.42 if k != 5 else 0.6), (x, 0, z), 0.135, 0.025, FRONT, OLD)
        board(s, rng, (-0.52, 0, 0.44), (0.52, 0, 0.44), 0.1, 0.05, FRONT, BLACK)
        board(s, rng, (-0.52, -0.01, 0.82), (0.52, -0.01, 0.82), 0.06, 0.04, FRONT, BLACK)
        into(m, s, (0.1, -0.02, -0.05), R3(x=-0.06, y=0.07))
        for x, z in ((-0.41, 0.88), (0.6, 0.86), (-0.42, 0.42)):
            lash(m, (x, 0.02, z), (0.3, 0, 1), 0.075, 2)
        gf = [(-1.42, 0, 0), (-0.4, 0, 0), (0.6, 0, 0), (1.42, 0, 0)]
        sprout(m, rng, (-0.8, -0.05, 0), 0.55, 4, "plant_leaves", "plant")
        creep(m, rng, [(0.6, -0.05, 0.1), (0.62, -0.07, 1.1), (0.3, -0.05, 1.25)], FRONT, 6, (0.2, 0.36), "hop", "ivy")
    elif v == 4:
        for k in range(6):  # rails laid across each other in a zigzag
            z = 0.1 + 0.185 * k
            for i, (a, b) in enumerate((((-1.62, -0.3), (0.12, 0.34)), ((-0.12, 0.34), (1.62, -0.3)))):
                if k == 4 and i == 1:
                    pole(m, rng, (0.0, 0.42, z), (1.35, 0.75, 0.05), 0.062, GREY, 6, 3, 0.05, caps=("flat", "flat"))
                    continue
                if k == 5 and i == 1:
                    z -= 0.18
                o = 0.09 * i
                pole(m, rng, (a[0], a[1], z + o), (b[0], b[1], z + o + rng.uniform(-0.02, 0.02)), rng.uniform(0.058, 0.078), rng.choice((OLD, GREY)), 6, 3, 0.05, caps=("flat", "flat"))
        for x, y in ((0, 0.34),):  # crossed stakes hold the corner
            pole(m, rng, (x - 0.1, y - 0.28, -0.1), (x + 0.12, y + 0.22, 1.55), 0.045, GREY, 5)
            pole(m, rng, (x + 0.1, y + 0.32, -0.1), (x - 0.1, y - 0.18, 1.5), 0.045, OLD, 5)
        gf = [(-1.4, -0.3, 0), (0, 0.35, 0), (1.4, -0.3, 0), (-0.7, 0, 0), (0.7, 0, 0)]
        sprout(m, rng, (0.1, 0.0, 0), 0.75, 5)
    else:
        tops = posts(m, rng, h=1.3, r=0.08, lean=0.09)
        x, k = -1.46, 0
        off = lambda q: 0.13 * math.sin(q * 1.9 + 0.6)  # noqa: E731
        while x < 1.5:  # cleft pales, standing in a wave
            if k not in (11, 12, 20):
                h = rng.uniform(0.95, 1.18) - 0.2 * math.exp(-((x - 0.3) / 0.4) ** 2)
                pole(m, rng, (x, off(x) * 0.4, -0.05), (x + rng.uniform(-0.06, 0.06), off(x) * 1.6 - 0.05, h), rng.uniform(0.026, 0.036), rng.choice((OLD, GREY, PALE)), 4, 1, 0, caps=(None, None), tip=0.006)
            x += rng.uniform(0.1, 0.125)
            k += 1
        for z in (0.35, 0.82):
            for s in (-1, 1):
                rod(m, [(-1.5 + 0.25 * i, off(-1.5 + 0.25 * i) * (0.4 + z) - 0.02 + s * 0.045 * (1 if i % 2 else -1), z + 0.02 * math.sin(i * 2.0)) for i in range(13)], 0.013, "#6c6052", 3)
        for t, yaw in zip(tops, (0.4, -0.5)):  # their boots, upside down, so that the rain stays out
            boot(m, rng, t + UP * 0.33, R3(x=math.pi, z=yaw) @ R3(y=0.1))
        gf = [(-1.42, 0, 0), (-0.5, 0, 0), (0.5, 0, 0), (1.42, 0, 0)]
    grass_foot(m, rng, gf, 11, 0.22, (0.3, 0.6))
    return m


def boot(m, rng, at, r=None, k=1.0, col="#443a32"):
    """An old boot; `at` = the middle of its sole, toe to -Y."""
    c, sd = C(col, rng.uniform(0.8, 1.1)), rng.uniform(0, 40)
    s = M()
    f = lambda co: mulc(c, 0.85 + 0.5 * nz(co, 7, sd))  # noqa: E731
    rings = [((0, 0.0, 0.0), 0.05, 0.13, 0), ((0, 0.0, 0.05), 0.056, 0.14, 0), ((0, 0.015, 0.1), 0.05, 0.105, 0), ((0, 0.05, 0.15), 0.05, 0.062, 0), ((0, 0.055, 0.24), 0.054, 0.062, 0), ((0.01, 0.05, 0.33), 0.066, 0.072, 0)]
    n = 8
    pts = [[V(o) + V((math.cos(i * math.tau / n) * a, math.sin(i * math.tau / n) * b, 0)) for i in range(n)] for o, a, b, _ in rings]
    for a, b in zip(pts, pts[1:]):
        for i in range(n):
            q = [a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]]
            quad(s, q, "detail", [f(x) for x in q], flat((i + 0.5) * math.tau / n), nrm=[flat(i * math.tau / n), flat((i + 1) * math.tau / n), flat((i + 1) * math.tau / n), flat(i * math.tau / n)])
    for i in range(1, n - 1):
        quad(s, [pts[0][0], pts[0][i], pts[0][i + 1]], "detail", C("#3a322c"), -UP)
        quad(s, [x - UP * 0.04 for x in (pts[-1][0], pts[-1][i], pts[-1][i + 1])], "detail", C("#1c1916"), UP)
    into(m, s, at, r or R3(), k)


# ================================================================ gates and stiles

def field_gate(m, rng, w=2.6, h=1.15, gone=()):
    """A five-barred gate in its own XZ plane, hung at x = 0, reaching to x = w."""
    board(m, rng, (0.05, 0, -0.02), (0.05, 0, h + 0.18), 0.12, 0.08, FRONT, BLACK)
    board(m, rng, (w - 0.04, 0, 0), (w - 0.04, 0, h + 0.02), 0.09, 0.07, FRONT, BLACK)
    for k, z in enumerate((0.08, 0.3, 0.54, 0.8, h - 0.04)):
        if k in gone:
            board(m, rng, (0.05, -0.02, z), (w * 0.42, -0.03, z - 0.02), 0.1, 0.03, FRONT, OLD, jag=0.12)
        else:
            board(m, rng, (0.05, 0, z), (w - 0.02, 0, z), 0.1, 0.035, FRONT, rng.choice((OLD, GREY)), bow=rng.uniform(-0.02, 0.02))
    board(m, rng, (0.12, -0.04, 0.06), (w * 0.62, -0.04, h - 0.02), 0.09, 0.03, FRONT, GREY)
    board(m, rng, (w * 0.62, -0.045, 0.02), (w * 0.62, -0.045, h), 0.08, 0.03, FRONT, OLD)
    for z in (0.3, h - 0.04):
        strap(m, rng, (-0.06, -0.06, z), (0.55, -0.06, z), 0.055)


@light()
def gen_yard_gate(rng, v):
    """01 field gate standing open, dropped on its corner; 02 garden wicket under a bent bough; 03 stone posts, a gate tied shut from this side."""
    m = M()
    if v == 0:
        for x, h in ((-1.42, 1.65), (1.42, 1.4)):
            board(m, rng, (x, 0, -0.12), (x + 0.03, 0.03, h), 0.19, 0.18, FRONT, BLACK, worn=0.12, segs=2)
            board(m, rng, (x + 0.03, 0.03, h - 0.02), (x + 0.03, 0.03, h + 0.04), 0.24, 0.22, FRONT, GREY)
        s = M()
        field_gate(s, rng, 2.62, 1.15, (2,))
        into(m, s, (-1.3, -0.04, 0.12), R3(z=0.75) @ R3(y=0.05))
        strap(m, rng, (1.3, -0.08, 0.95), (1.3, -0.08, 1.15), 0.05)
        sprout(m, rng, (0.4, 1.7, 0), 0.6, 4)
        grass_foot(m, rng, [(-1.42, 0, 0), (1.42, 0, 0), (0.5, 1.7, 0), (-0.4, 0.9, 0)], 14, 0.2, (0.3, 0.6))
    elif v == 1:
        for sx in (-1, 1):
            posts(m, rng, (sx * 0.62,), 1.45, 0.075, 0.03)
            pole(m, rng, (sx * 1.42, 0, -0.1), (sx * 1.42, 0, 1.12), 0.07)
            for z in (0.35, 0.85):
                board(m, rng, (sx * 0.6, 0.04, z), (sx * 1.5, 0.04, z), 0.08, 0.035, FRONT, BLACK)
            for k in range(5):
                x = sx * (0.76 + 0.155 * k)
                if not (sx > 0 and k == 2):
                    board(m, rng, (x, -0.01, 0.03), (x + rng.uniform(-0.03, 0.03), -0.01, 1.02 + 0.08 * math.sin(k)), 0.1, 0.025, FRONT, rng.choice((OLD, PALE, GREY)), point=0.1)
        arch = [V((math.cos(a) * 0.7 + 0.06 * math.sin(a * 3), 0.02 * math.sin(a * 5), 1.3 + math.sin(a) * 1.05)) for a in [math.pi * k / 10 for k in range(11)]]
        limb(m, rng, arch, 0.05, 0.036, "planks", C(GREY), 6)
        arch2 = [p + V((0.03 * math.sin(k * 1.9), 0.07 * math.cos(k * 1.9), 0.03)) for k, p in enumerate(arch)]
        rod(m, arch2, 0.02, "#6c6052", 4)
        for sx in (-1, 1):
            lash(m, (sx * 0.65, 0, 1.33), UP, 0.085, 3)
        for k in range(26):  # a rose that has forgotten to flower
            p, d = point_on(arch2, rng.uniform(0.02, 0.98))
            q = (d * rng.choice((-1, 1)) + rand_unit(rng) * 0.9).normalized()
            card(m, p, q, rand_unit(rng), rng.uniform(0.28, 0.45), 0.32, rng.choice(("broadleaf_round", "broadleaf_round", "deadtwig")), mulc(leafc("thorn", rng), rng.uniform(0.8, 1.15)), normal=(p - V((0, 0, 1.2))).normalized() + UP * 0.4, segs=1)
        s = M()
        for z in (0.3, 0.85):
            board(s, rng, (0, 0.03, z), (1.05, 0.03, z), 0.08, 0.03, FRONT, BLACK)
        board(s, rng, (0.08, 0.035, 0.32), (0.98, 0.035, 0.83), 0.07, 0.025, FRONT, GREY)
        for k in range(7):
            board(s, rng, (0.08 + 0.148 * k, 0, 0.08), (0.08 + 0.148 * k, 0, 0.98 + 0.12 * math.sin(math.pi * k / 6)), 0.11, 0.025, FRONT, PALE if k % 3 else OLD, point=0.09)
        into(m, s, (-0.54, -0.05, 0.02), R3(z=-0.7, y=0.03))
        for k in range(3):
            stone(m, rng, (rng.uniform(-0.1, 0.1), -0.55 + 0.55 * k, 0.0), (0.3, 0.22, 0.05), R3(z=rng.uniform(-0.3, 0.3)), 0.3)
        grass_foot(m, rng, [(-1.4, 0, 0), (1.4, 0, 0), (-0.8, 0, 0), (0.8, 0, 0)], 11, 0.2, (0.25, 0.5))
    else:
        for x, h in ((-1.36, 1.6), (1.36, 1.45)):
            menhir_post(m, rng, x, h)
        s = M()
        field_gate(s, rng, 2.3, 1.1)
        into(m, s, (-1.13, 0, 0.06), R3(y=0.02))
        for z in (0.55, 0.9, 1.0):  # rope, round and round, more than any gate needs
            for k in range(2):
                loop = [V((1.36 + 0.34 * math.cos(a) - 0.12, 0.27 * math.sin(a), z + 0.05 * k + 0.03 * math.sin(a * 2 + k))) for a in [math.tau * i / 10 for i in range(11)]]
                rod(m, loop, 0.018, "#7c7260", 4, twist=True)
        for k in range(3):  # knots, and little things hung on them
            p = V((0.98 + 0.05 * k, -0.24, 0.92 - 0.12 * k))
            ball(m, p, 0.045, C("#7c7260"), sub=1)
            rod(m, [p, p + V((0.02, -0.03, -0.12)), p + V((0.0, -0.02, -0.24))], 0.008, CORD, 3)
            turn(m, p + V((0, -0.02, -0.33)), [(0.02, 0), (0.035, 0.03), (0.028, 0.08), (0.008, 0.1)], rust(rng), "metal_rust", 6)
        ribbon(m, rng, (0.5, -0.06, 1.2), 0.5, 0.08)
        grass_foot(m, rng, [(-1.4, 0, 0), (1.4, 0, 0), (-0.6, 0, 0), (0.2, 0, 0), (0.8, 0, 0)], 15, 0.2, (0.3, 0.65))
        sprout(m, rng, (-0.5, 0.05, 0), 0.8, 5)
    return m


def menhir_post(m, rng, x, h, w=0.17, moss=0.5, y=0.0):
    """A rough upright stone, tapering."""
    bm = P._bm_box((w, w * 0.9, h / 2 + 0.1), 0.05, 1, 0.02, rng)
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > h * 0.6], cuts=3)
    sd = rng.uniform(0, 50)
    for q in bm.verts:
        t = (q.co.z / h + 0.5)
        q.co.x = q.co.x * (1.12 - 0.3 * t) + 0.05 * nz((sd, 0, q.co.z * 2))
        q.co.y = q.co.y * (1.12 - 0.25 * t) + 0.05 * nz((sd, 9, q.co.z * 2))
        q.co += rand_unit(rng) * 0.012
        q.co.z += 0.09 * q.co.x / w * (t > 0.9)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(V((x, y, h / 2 - 0.1))) @ Matrix.Rotation(rng.uniform(-0.04, 0.04), 4, "Y"), verts=bm.verts)
    bm.normal_update()
    m.add_bm(bm, "granite", P.box_uv(1.1), stonecol(rng, moss, "#d2cec8"), sharp=0.6)
    bm.free()


@light()
def gen_yard_stile(rng, v):
    """01 two steps and a hand-post over a fence, 02 long stones built into a wall, and a gap for a thin person."""
    m = M()
    if v == 0:
        posts(m, rng, (-1.42, 1.42), 1.2, 0.08)
        pole(m, rng, (-0.48, 0, -0.1), (-0.5, 0.02, 1.2), 0.075)
        pole(m, rng, (0.46, 0, -0.1), (0.5, -0.02, 1.95), 0.07, GREY, 7, 4, 0.05)  # worn by hands
        for z in (0.45, 0.8, 1.08):
            pole(m, rng, (-1.5, 0.05, z), (-0.42, 0.05, z + 0.02), 0.045, caps=("flat", "flat"))
            pole(m, rng, (0.4, 0.05, z), (1.5, 0.05, z), 0.045, caps=("flat", "flat"))
            if z < 1:
                pole(m, rng, (-0.55, 0.05, z), (0.55, 0.05, z - 0.02), 0.045, BLACK, caps=("flat", "flat"))
        for z, a, ln, yaw in ((0.3, 0.12, 0.78, 0.25), (0.62, -0.1, 0.62, -0.3)):
            r = R3(z=yaw)
            board(m, rng, V((a, 0, z)) + r @ V((0, -ln, 0)), V((a, 0, z + 0.01)) + r @ V((0, ln, 0)), 0.28, 0.055, UP, PALE, bow=-0.025, worn=0.2)
            for s in (-0.72, 0.72):
                p = V((a, 0, 0)) + r @ V((0, ln * s, 0))
                board(m, rng, p - UP * 0.08, p + UP * (z - 0.02), 0.13, 0.1, r @ Y, BLACK)
        turn(m, (0.5, -0.02, 1.93), [(0.066, 0), (0.09, 0.03), (0.085, 0.1), (0.04, 0.14), (0, 0.15)], tone(rng, GREY), "planks", 8)
        ribbon(m, rng, (0.52, -0.02, 1.85), 0.45, 0.07, "#4c5c68")
        creep(m, rng, [(1.42, -0.06, 0.1), (1.4, -0.08, 1.1), (0.9, 0, 1.1)], FRONT, 7, (0.22, 0.4))
        grass_foot(m, rng, [(-1.42, 0, 0), (-0.5, 0, 0), (0.5, 0, 0), (1.42, 0, 0)], 11, 0.2, (0.3, 0.55))
    else:
        top = lambda x: 1.08 if abs(x - 1.5) > 0.95 else 1.0  # noqa: E731
        drystone(m, rng, (-1.5, 0, 0), (1.5, 0, 0), top, moss=0.4, cope=0.2, gone=lambda x, z: 1.33 < x < 1.72 and z > 0.42)
        for sx in (-1, 1):
            menhir_post(m, rng, sx * 0.2 + 0.03 + sx * 0.12, 1.42 - 0.06 * sx, 0.1, 0.4)
        stone(m, rng, (0.03, 0, 0.42), (0.3, 0.36, 0.07), None, 0.2, tint="#dedad2")
        for k, (x, z) in enumerate(((-0.95, 0.24), (-0.55, 0.42))):
            stone(m, rng, (x, -0.42, z), (0.19, 0.24, 0.05), R3(z=0.06), 0.3, tint="#dedad2")
            stone(m, rng, (-x * 0.95, 0.42, z), (0.19, 0.24, 0.05), R3(z=0.06), 0.3, tint="#dedad2")
        rocks(m, rng, 4, 0.7, -0.6, 0.6, 0.2, 0.1)
        creep(m, rng, [(1.4, -0.24, 0.3), (1.1, -0.2, 1.15), (0.6, -0.2, 1.2)], FRONT, 8)
        grass_foot(m, rng, [(-1.3, -0.3, 0), (-0.4, -0.35, 0), (0.6, -0.3, 0), (1.3, 0.3, 0), (0, 0.4, 0)], 11, 0.2, (0.25, 0.5))
    return m


# ================================================================ walls

@light()
def gen_yard_wall(rng, v):
    """Dry stone: 01 straight, 02 low and robbed, 03 corner, 04 end, 05 fallen in the middle, 06 with a gate stone."""
    m = M()
    wav = rng.uniform(0, 9)
    full = lambda x: 1.06 + 0.03 * math.sin(x * 2 + wav) * min(1, x * 3, (3 - x) * 3)  # noqa: E731
    E0, E1 = V((-1.5, 0, 0)), V((1.5, 0, 0))
    if v == 0:
        drystone(m, rng, E0, E1, full, cope=0.21)
        creep(m, rng, [(-1.0, -0.24, 0.2), (-0.8, -0.2, 1.0), (-0.2, -0.17, 1.2)], FRONT, 9)
        spots = [(-1.2, -0.3, 0), (0, -0.3, 0), (1.2, -0.3, 0), (-0.5, 0.3, 0), (0.8, 0.3, 0)]
    elif v == 1:
        drystone(m, rng, E0, E1, lambda x: 0.62 + 0.1 * math.sin(x * 2.4 + 1) * min(1, x * 2, (3 - x) * 2), half=0.3, moss=0.75, w=(0.24, 0.55), course=0.19)
        rocks(m, rng, 8, 0.2, -0.65, 1.2, 0.2, 0.13, 0.7)
        rocks(m, rng, 4, -0.2, 0.6, 1.1, 0.2, 0.13, 0.7)
        for _ in range(4):
            tuft(m, rng, (rng.uniform(-1.3, 1.3), rng.uniform(-0.1, 0.1), 0.6), 0.32, 2)
        sprout(m, rng, (0.7, -0.45, 0), 0.6, 4, "fern", "fern")
        spots = [(-1.2, -0.4, 0), (0, -0.5, 0), (1.2, -0.4, 0), (0.2, 0.5, 0)]
    elif v == 2:
        t = lambda x: 1.06  # noqa: E731
        drystone(m, rng, E0, (0.24, 0, 0), t, cope=0.21)
        drystone(m, rng, (0, -0.2, 0), (0, -1.5, 0), t, cope=0.21)
        stone(m, rng, (0.0, 0.0, 1.25), (0.27, 0.25, 0.12), R3(z=0.1), 0.9)  # the corner carries a flat stone, and on it somebody's cup
        turn(m, (0.03, -0.04, 1.37), [(0.05, 0), (0.06, 0.05), (0.058, 0.12), (0.05, 0.12), (0.05, 0.04), (0, 0.04)], C("#8c8a80"), "detail", 9)
        sprout(m, rng, (-0.5, -0.5, 0), 0.75, 6)
        creep(m, rng, [(0.26, -0.4, 0.2), (0.26, -0.7, 0.9)], X, 6)
        spots = [(-1.2, -0.3, 0), (-0.7, -0.35, 0), (-0.35, -1.2, 0), (0.35, -0.8, 0), (-0.6, 0.35, 0)]
    elif v == 3:
        drystone(m, rng, E0, (0.98, 0, 0), lambda x: 1.06, cope=0.21)
        for k in range(5):  # long stones, turned by courses, close the end
            z = 0.1 + 0.225 * k
            stone(m, rng, (1.05 - 0.02 * k, 0, z), (0.2 - 0.05 * (k % 2), 0.31 - 0.018 * k, 0.108), None, 0.4, tint="#d8d4cc")
        stone(m, rng, (1.0, 0, 1.31), (0.24, 0.25, 0.1), R3(y=0.05), 0.8)
        rocks(m, rng, 3, 1.4, -0.2, 0.15, 0.3, 0.1)
        sprout(m, rng, (1.3, 0.2, 0), 0.6, 4)
        spots = [(-1.2, -0.3, 0), (0, -0.3, 0), (1.3, -0.1, 0), (-0.5, 0.3, 0)]
    elif v == 4:
        def brk(x):
            return 1.06 - 0.92 * smooth01(1.25 - abs(x - 1.55) * 1.25)
        drystone(m, rng, E0, E1, brk, cope=0.0, moss=0.5)
        s = M()
        drystone(s, rng, E0, E1, lambda x: 1.06, cope=0.21, core=False, gone=lambda x, z: z < 1.0 or 0.5 < x < 2.62)
        into(m, s)
        rocks(m, rng, 15, 0.05, -0.62, 0.75, 0.38, 0.13, 0.5)
        rocks(m, rng, 7, 0.05, 0.6, 0.7, 0.3, 0.13, 0.5)
        pole(m, rng, (-1.0, -0.36, 0.93), (1.15, -0.3, 0.72), 0.045, GREY, sag=0.05, segs=4, caps=("flat", "flat"))  # a pole across the gap: that will do
        lash(m, (-0.95, -0.34, 0.92), X, 0.05, 2)
        for sx, z in ((-0.93, 0.98), (1.02, 0.78)):
            pole(m, rng, (sx, -0.42, -0.05), (sx, -0.34, z + 0.1), 0.04, OLD, 5)
        spots = [(-1.2, -0.3, 0), (0, 0.1, 0), (0.3, -0.3, 0), (1.2, -0.3, 0), (0.0, 0.7, 0)]
        sprout(m, rng, (0.1, 0.1, 0.1), 0.8, 6)
    else:
        drystone(m, rng, E0, (1.14, 0, 0), lambda x: 1.06, cope=0.21)
        menhir_post(m, rng, 1.31, 1.72, 0.18, 0.55)
        for z in (0.45, 1.15):  # iron hooks where the gate hung
            rod(m, [(1.42, -0.06, z), (1.56, -0.06, z), (1.56, -0.06, z + 0.1)], 0.018, C(RUST), 5, "metal_rust")
        for k in range(6):  # days counted, five and one
            x = 1.2 + 0.035 * k
            quad(m, [(x, -0.176, 1.0), (x + 0.012, -0.176, 1.0), (x + 0.014, -0.17, 1.14), (x + 0.004, -0.17, 1.14)], "granite", C("#e8e4d8", 1.3), FRONT)
        creep(m, rng, [(0.4, -0.22, 0.3), (0.9, -0.2, 1.1), (1.25, -0.17, 1.55)], FRONT, 9)
        rocks(m, rng, 3, 0.2, -0.5, 0.8, 0.1, 0.1)
        spots = [(-1.2, -0.3, 0), (0, -0.3, 0), (1.3, -0.2, 0), (-0.5, 0.3, 0), (1.3, 0.2, 0)]
    grass_foot(m, rng, spots, 13, 0.22, (0.25, 0.5))
    return m


# ================================================================ wattle

def wattle(m, rng, at, ln=3.0, rows=13, dz=0.075, stakes=9, r=0.024, z0=0.08, skip=None, h=None, amp=0.045, live=False, droop=0.0):
    """Hazel rods woven between stakes. at(x) -> ground point; skip(row, x) leaves a hole."""
    xs = [-ln / 2 + 0.06 + (ln - 0.12) * k / (stakes - 1) for k in range(stakes)]
    top = z0 + rows * dz
    for k, x in enumerate(xs):
        p = at(x)
        q = p + UP * ((h or top) + rng.uniform(0.02, 0.16)) + V((rng.uniform(-0.04, 0.04), rng.uniform(-0.03, 0.03), 0))
        pole(m, rng, p - UP * 0.1, q, 0.032, rng.choice((OLD, BLACK)), 5, 2, 0.01, tip=0.012, caps=(None, None))
    for j in range(rows):
        z = z0 + j * dz
        run = []
        tint = tone(rng, rng.choice((OLD, OLD, PALE, GREY)), 0.5)
        ph = rng.uniform(0, 6)

        def flush():
            if len(run) > 1:
                n0 = len(m.faces)
                tube(m, run[:], [r * rng.uniform(0.85, 1.1) for _ in run], "planks", sides=4, tex_w=9, tex_h=0.8, colfn=lambda f, th, co: mulc(tint(co), 0.62 + 0.38 * math.sin(max(0.0, co.z - z) * 40 + 1)))
                grain(m, n0, rng)
            run.clear()
        pts = [-ln / 2 - 0.0] + xs + [ln / 2]
        for i, x in enumerate(pts):
            if skip and skip(j, x):
                if run:
                    run.append(run[-1] + V((0.09, -0.04 * (-1) ** j, 0.05)))
                flush()
                continue
            side = amp * (1 if (i + j) % 2 else -1)
            if i in (0, len(pts) - 1):
                side *= 0.2
            g = at(x)
            t = at(x + 0.05) - g
            nrm = V((-t.y, t.x, 0)).normalized()
            run.append(g + nrm * side + UP * (z + 0.014 * math.sin(x * 2 + ph) - droop * math.exp(-(x / 0.6) ** 2) * j / rows))
        flush()
    return xs, top


@light()
def gen_yard_hurdle(rng, v):
    """01 sound, 02 torn open low down (from the inside), 03 bowed out and propped, a rag on it, 04 its willow stakes have taken root."""
    m = M()
    if v == 0:
        wattle(m, rng, lambda x: V((x, 0.05 * math.sin(x * 1.3), 0)), rows=13)
        creep(m, rng, [(0.6, -0.06, 0.1), (0.8, -0.08, 0.9), (1.2, -0.06, 1.1)], FRONT, 6, (0.22, 0.4), "hop", "ivy")
    elif v == 1:
        wattle(m, rng, lambda x: V((x, 0.04 * math.sin(x), 0)), rows=13, skip=lambda j, x: abs(x - 0.18) < 0.62 - 0.05 * j and j < 9 and abs(x - 0.18) < 0.45, droop=0.12)
        for k in range(7):  # broken rods lie outside
            a = V((rng.uniform(-0.3, 0.6), rng.uniform(-0.75, -0.25), 0.03))
            d = flat(rng.uniform(-0.5, 0.5) - 1.2) * rng.uniform(0.25, 0.5)
            pole(m, rng, a, a + d + UP * 0.03, 0.02, PALE, 4, 1, 0)
        disc(m, (0.2, -0.4, 0), 0.42, C("#201f1a"), seed=3)
    elif v == 2:
        bow = lambda x: V((x, -0.42 * math.cos(x * math.pi / 3) ** 2, 0))  # noqa: E731
        k0 = len(m.verts)
        wattle(m, rng, bow, rows=12)
        for i in range(k0, len(m.verts)):
            p = m.verts[i]
            p.y -= 0.32 * max(0, p.z) * math.cos(p.x * math.pi / 3) ** 2
        for x in (-0.35, 0.5):
            pole(m, rng, (x, -1.35, -0.05), (x * 0.9, -0.66, 0.92), 0.045, GREY, caps=(None, "flat"))
        g = [[V((-0.95 + 0.09 * i, -0.36 - 0.045 * i - (0.09 if j > 2 else 0.05 * (j - 2.0)) - 0.04 * math.sin(i * 1.4 + j), 1.08 - 0.13 * abs(j - 2) - 0.01 * i)) for i in range(7)] for j in range(6)]
        drape(m, rng, g, "#8c8678", mat="homespun")
    else:
        xs, top = wattle(m, rng, lambda x: V((x, 0.03 * math.sin(x * 2), 0)), rows=11, h=1.0)
        for k, x in enumerate(xs):
            if k in (2, 5):
                continue
            for _ in range(3 + (k % 3 == 0) * 2):
                p = V((x, 0, rng.uniform(0.85, 1.1)))
                e = p + V((rng.uniform(-0.25, 0.3), rng.uniform(-0.2, 0.2), rng.uniform(0.3, 0.7) + 0.3 * (k % 3 == 0)))
                rod(m, [p, p.lerp(e, 0.5) + V((0.03, 0, 0.05)), e], 0.012, "#6a6a50", 3, r1=0.004)
                for t in (0.45, 0.95):
                    q = p.lerp(e, t)
                    card(m, q, ((e - p).normalized() + rand_unit(rng) * 0.35).normalized(), rand_unit(rng), rng.uniform(0.35, 0.5), 0.3, "willow", mulc(leafc("sage", rng), rng.uniform(0.55, 0.8)), normal=UP, segs=1)
    grass_foot(m, rng, [(-1.3, 0, 0), (-0.5, 0, 0), (0.6, 0, 0), (1.3, 0, 0)], 12, 0.2, (0.25, 0.5))
    return m


SETS = [("yard_fence", gen_yard_fence, 6), ("yard_gate", gen_yard_gate, 3), ("yard_stile", gen_yard_stile, 2), ("yard_wall", gen_yard_wall, 6), ("yard_hurdle", gen_yard_hurdle, 4)]


# ================================================================ things a farm is made of

def wheel_(m, rng, c, axis=X, r=0.62, w=0.075, spokes=10, n=16, lost=(), gap=None, tint=GREY):
    """Dished cart wheel: ash felloes with an iron tyre, tapering spokes, a turned hub. gap = (from, to) angles where the rim is gone."""
    c, ax = V(c), V(axis).normalized()
    s = (UP - ax * ax.z).normalized() if abs(ax.z) < 0.9 else X
    q = lambda a, k, o=0.0: c + (Matrix.Rotation(a, 3, ax) @ s) * k + ax * o  # noqa: E731
    f, ir = tone(rng, tint), rust(rng)
    for k in range(n):
        a, b = k * math.tau / n, (k + 1) * math.tau / n
        if gap and gap[0] < (a + b) / 2 < gap[1]:
            continue
        o = Matrix.Rotation((a + b) / 2, 3, ax) @ s
        for (r0, h0), (r1, h1), nn, mat in (((r, -w / 2), (r, w / 2), o, "metal_rust"), ((r, w / 2), (r * 0.86, w / 2), ax, "planks"), ((r * 0.86, w / 2), (r * 0.86, -w / 2), -o, "planks"), ((r * 0.86, -w / 2), (r, -w / 2), -ax, "planks")):
            p = [q(a, r0, h0), q(b, r0, h0), q(b, r1, h1), q(a, r1, h1)]
            quad(m, p, mat, [ir(x) if mat != "planks" else f(x) for x in p], nn, [(0.22, k * 0.14), (0.22, k * 0.14 + 0.14), (0.36, k * 0.14 + 0.14), (0.36, k * 0.14)])
    for k in range(spokes):
        a = (k + 0.5) * math.tau / spokes
        if k in lost:
            continue
        broke = gap and gap[0] < a < gap[1]
        board(m, rng, q(a, 0.06, 0.03), q(a, r * (rng.uniform(0.4, 0.7) if broke else 0.9)), 0.055, 0.035, ax, tint, taper_=0.75, jag=0.05 if broke else 0)
    turn(m, c - ax * 0.13, [(0.0, 0), (0.06, 0.0), (0.095, 0.05), (0.105, 0.13), (0.08, 0.2), (0.055, 0.27), (0, 0.27)], f, "planks", 9, ax)


def basket(m, rng, at, r=0.24, h=0.3, r0=0.74, fill=None, n=12, axis=UP, tint="#d8d0c0", handle=False, depth=0.7, sub=1, belly=0.0, piece=0.26):
    """Wicker basket; fill = (colours) of the round things in it."""
    at, q = V(at), V(axis).normalized().to_track_quat("Z", "Y").to_matrix()
    c, sd = C(tint, rng.uniform(0.8, 1.1)), rng.uniform(0, 40)
    f = lambda co, *_: mulc(c, 0.85 + 0.4 * nz(co, 3, sd))  # noqa: E731
    turn(m, at, [(r * r0, 0), (r * (r0 + 0.6 * (1 - r0) + belly), h * 0.5), (r, h)], f, "wicker", n, axis, 0.5, 0.42, 0.04, sd)
    turn(m, at, [(r, h), (r * 1.06, h + 0.012), (r * 1.0, h + 0.03), (r * 0.9, h + 0.01), (r * 0.84, h * depth)], lambda co, *_: mulc(f(co), 0.95), "wicker", n, axis, 0.5, 0.2, 0.04, sd)
    turn(m, at + q @ V((0, 0, h * depth)), [(r * 0.86, 0), (0, 0.001)], C("#2c2620") if fill is None else mulc(C(fill[0]), 0.4), "detail", n, axis)
    if handle:
        rod(m, [at + q @ V((math.cos(a) * r, 0, h + math.sin(a) * r * 1.05)) for a in [k * math.pi / 7 for k in range(8)]], 0.014, "#7c6c58", 4, "detail")
    if fill:
        for k in range(max(6, int(10 * (r / 0.24)))):
            o = flat(k * 2.4) * r * 0.72 * math.sqrt((k + 0.4) / 10 / (r / 0.24))
            s = r * piece * rng.uniform(0.85, 1.15)
            ball(m, at + q @ (o + UP * (h * depth + s * 0.7 + 0.05 * r * (1 - o.length / r))), s, mulc(C(rng.choice(fill)), rng.uniform(0.75, 1.05)), squash=0.88, sub=sub)


def chair(m, rng, at, r=None, tint=GREY, seat=True, k=1.0):
    """A ladder-back chair; front to -Y."""
    s = M()
    for x in (-0.2, 0.2):
        pole(s, rng, (x, -0.19, 0), (x, -0.19, 0.46), 0.022, tint, 6, 1, 0, 1)
        pole(s, rng, (x, 0.19, 0), (x * 0.92, 0.27, 1.05), 0.022, tint, 6, 2, 0.01, 0.8)
        for z in (0.16, 0.3):
            pole(s, rng, (x, -0.19, z), (x, 0.2, z), 0.012, tint, 4, 1, 0, 1)
    for z in (0.2, 0.42):
        pole(s, rng, (-0.2, -0.19, z), (0.2, -0.19, z), 0.013, tint, 4, 1, 0, 1)
    for z in (0.62, 0.78, 0.94):
        board(s, rng, (-0.2, 0.19 + (z - 0.42) * 0.12, z), (0.2, 0.19 + (z - 0.42) * 0.12, z), 0.085, 0.014, Y, tint, bow=-0.02)
    if seat:
        turn(s, (0, 0, 0.44), [(0.0, -0.01), (0.27, -0.01), (0.29, 0.015), (0.26, 0.035), (0, 0.015)], C("#a49a84"), "wicker", 4, UP, 0.5, 0.5)
    into(m, s, at, r or R3(), k)


def soil_ridge(m, rng, a, b, w=0.34, h=0.13, tint="#a4a09a", clods=6):
    """Turned earth from a to b."""
    a, b = V(a), V(b)
    d, sd = b - a, rng.uniform(0, 50)
    s = V((-d.y, d.x, 0)).normalized()
    n = max(4, int(d.length / 0.28))
    g = [[a + d * (i + 0.5 * nz((x * 2, i, 3), 1, sd)) / n + s * w * x * (1 - 0.45 * (i in (0, n)) + 0.7 * nz((i * 0.8, x, 7), 1, sd)) + UP * ((h * (1 - abs(x) ** 1.6) * (0.75 + 0.6 * nz((i * 0.9, x, 0), 1, sd)) * (0.35 if i in (0, n) else 1)) - 0.03 * (abs(x) > 0.9)) for x in (-1, -0.55, -0.1, 0.4, 1)] for i in range(n + 1)]
    c = C(tint)
    sheet(m, g, "soil", lambda co, t: mulc(c, 0.8 + 0.5 * nz(co, 4, sd)), 0.9, outward=lambda q: UP)
    for _ in range(clods):
        p = a + d * rng.random() + s * rng.uniform(-w, w)
        ball(m, p + UP * 0.03, rng.uniform(0.03, 0.07), mulc(C("#4a3e32"), rng.uniform(0.7, 1.1)), squash=0.7, sub=1)


def mound(m, rng, at, sx, sy, h, mat="straw", tint="#9aa098", n=12, rows=5, rough=0.2, power=1.5):
    """A soft heap (hay, dung, straw)."""
    at, sd, c = V(at), rng.uniform(0, 60), C(tint)

    def pt(i, j):
        a, t = i * math.tau / n, j / rows
        k = 1 + rough * 1.6 * nz((math.cos(a), math.sin(a), t), 1.5, sd)
        return at + V((math.cos(a) * sx * t * k, math.sin(a) * sy * t * k, h * (1 - t ** power) * (1 + rough * nz((math.cos(a) * t * 2, math.sin(a) * t * 2, 1), 1.4, sd)) - 0.03 * (j == rows)))
    for j in range(rows):
        for i in range(n):
            p = [pt(i, j), pt(i + 1, j), pt(i + 1, j + 1), pt(i, j + 1)]
            if j == 0:
                p = [p[0], p[2], p[3]]
            q = [mulc(c, (0.62 + 0.42 * smooth01((x.z - at.z) / max(0.1, h) + 0.15)) * (0.95 + 0.4 * nz(x, 3, sd))) for x in p]
            ns = [(V(((x.x - at.x) / sx ** 2, (x.y - at.y) / sy ** 2, 0)) * h + UP * 0.9).normalized() for x in p]
            quad(m, p, mat, q, UP, [(x.x / 1.5 + x.z * 0.3, x.y / 1.5 + x.z * 0.4) for x in p], ns)


def wisps(m, rng, where, n, s=(0.2, 0.4), tint="#8c8468"):
    """Loose straw sticking out."""
    for _ in range(n):
        p = V(where() if callable(where) else rng.choice(where))
        d = (flat(rng.uniform(0, 6.3)) + UP * rng.uniform(0.0, 0.7)).normalized()
        k = rng.uniform(*s)
        P.blade_card(m, p, d, rand_unit(rng), k, k, "grass_short", mulc(C(tint), rng.uniform(0.7, 1.1)), normal=UP, segs=1, sag=-UP * 0.3)


def tool(m, rng, kind, at, r=None, k=1.0, tint=GREY):
    """A hand tool, head at the bottom (z = 0), handle up; `at` = where its foot goes."""
    s, ir = M(), rust(rng)
    H = {"fork": 1.35, "spade": 1.0, "rake": 1.6, "hoe": 1.4, "woodfork": 1.7, "scythe": 0, "flail": 1.4, "shovel": 1.2, "billhook": 1.1}[kind]
    if H:
        pole(s, rng, (0, 0, 0.2), (rng.uniform(-0.03, 0.03), 0, 0.2 + H), 0.019, tint, 6, 3, 0.02, 0.9)
    if kind == "fork":
        rod(s, [(-0.1, 0.03, 0), (-0.1, 0, 0.17), (-0.05, 0, 0.27), (0, 0, 0.3), (0.05, 0, 0.27), (0.1, 0, 0.17), (0.1, 0.03, 0)], 0.009, ir((0, 0, 0)), 4, "metal_rust")
        rod(s, [(0, 0.03, 0), (0, 0, 0.17), (0, 0, 0.45)], 0.012, ir((1, 0, 0)), 4, "metal_rust")
    elif kind == "woodfork":  # grown in this shape
        for x in (-0.13, 0, 0.13):
            limb(s, rng, [V((0, 0, 0.55)), V((x * 0.7, 0.01, 0.35)), V((x, 0.05, 0.02))], 0.016, 0.007, "planks", C(tint), 5)
    elif kind in ("spade", "shovel"):
        w = 0.095 if kind == "spade" else 0.12
        plate(s, [(-w, 0, 0.3), (w, 0, 0.3), (w * 0.95, 0, 0.08), (w * 0.4, 0, 0.0), (-w * 0.4, 0, 0.0), (-w * 0.95, 0, 0.08)], FRONT, 0.012, ir)
        board(s, rng, (0, 0, 0.18), (0, 0, 0.45), 0.05, 0.03, FRONT, tint)
        pole(s, rng, (-0.07, 0, 0.2 + H), (0.07, 0, 0.2 + H), 0.017, tint, 5, 1, 0, 1, ("flat", "flat"))
    elif kind == "rake":
        board(s, rng, (-0.32, 0, 0.12), (0.32, 0, 0.12), 0.05, 0.04, UP, tint)
        for i in range(9):
            if i != 6:
                pole(s, rng, (-0.29 + 0.0725 * i, 0, 0.11), (-0.29 + 0.0725 * i, -0.02, 0.0), 0.008, tint, 3, 1, 0, 0.6, (None, None))
        for x in (-0.2, 0.2):
            pole(s, rng, (x, 0, 0.13), (0, 0, 0.55), 0.009, tint, 4, 1, 0, 1)
    elif kind == "hoe":
        plate(s, [(-0.08, -0.16, 0.0), (0.08, -0.16, 0.0), (0.05, -0.02, 0.17), (-0.05, -0.02, 0.17)], (0, -0.6, 0.6), 0.01, ir)
    elif kind == "billhook":
        plate(s, [(-0.03, 0, 0.35), (0.03, 0, 0.35), (0.05, 0, 0.1), (0.0, 0, -0.02), (-0.09, 0, 0.0), (-0.05, 0, 0.12)], FRONT, 0.012, ir)
    elif kind == "flail":
        rod(s, [(0, 0, 0.22), (0.03, 0, 0.17), (0.02, 0, 0.12)], 0.01, "#5c5044", 4)
        pole(s, rng, (0.02, 0, 0.12), (0.03, -0.38, -0.3), 0.028, tint, 6, 1, 0, 1, ("flat", "flat"))
    elif kind == "scythe":
        pts = [V(p) for p in ((0, 0, 0), (0.004, -0.02, 0.3), (0.01, -0.012, 0.65), (0.012, 0.02, 1.0), (0.008, 0.045, 1.3), (0, 0.05, 1.6))]
        limb(s, rng, pts, 0.021, 0.017, "planks", C(tint), 6)
        for z, y in ((0.78, 0.03), (1.22, 0.04)):
            pole(s, rng, (0.02, y, z), (-0.13, y - 0.05, z + 0.03), 0.014, tint, 5, 1, 0, 1)
        n = 8
        a = [V((0.86 * t, -0.05 * math.sin(t * 2.2), -0.01 + 0.15 * math.sin(t * 2.4) - 0.17 * t * t)) for t in [i / n for i in range(n + 1)]]
        b = [p - UP * 0.1 * (1 - (i / n) ** 2.2) for i, p in enumerate(a)]
        strip(s, a, b, FRONT, 0.008, ir)
    into(m, s, at, r or R3(), k)


def sickle(m, rng, at, r=None, k=1.0):
    s, ir = M(), rust(rng)
    pole(s, rng, (0, 0, -0.16), (0, 0, 0.0), 0.017, GREY, 6, 1, 0, 1, ("flat", "flat"))
    n = 9
    a = [V((0.17 - 0.17 * math.cos(t), 0, 0.02 + 0.2 * math.sin(t) * (1 + 0.15 * t))) for t in [i / n * 2.7 for i in range(n + 1)]]
    b = [p + (V((0.17, 0, 0.1)) - p).normalized() * 0.035 * (1 - (i / n) ** 3) for i, p in enumerate(a)]
    strip(s, a, b, FRONT, 0.007, ir)
    into(m, s, at, r or R3(), k)


def pail(m, rng, at, r=0.15, h=0.26, axis=UP, water=None, tint=GREY, drop=False):
    """Staved bucket with two hoops and a rope bail."""
    at, f = V(at), tone(rng, tint, 0.3)
    q = V(axis).normalized().to_track_quat("Z", "Y").to_matrix()
    turn(m, at, [(0, 0), (r * 0.8, 0), (r, h), (r * 0.9, h), (r * 0.76, h * 0.45)], f, "planks", 10, axis, 0.9, 0.6)
    turn(m, at + q @ V((0, 0, h * (0.8 if water else 0.45))), [(r * 0.9, 0), (0, 0.001)], C(water or "#1c1916"), "detail", 10, axis)
    for z in (0.2, 0.78):
        k = r * (0.8 + 0.2 * z)
        turn(m, at + q @ V((0, 0, h * z)), [(k + 0.004, -0.014), (k + 0.007, 0.014)], rust(rng), "metal_rust", 10, axis)
    b = -1 if drop else 1
    rod(m, [at + q @ V((math.cos(a) * r, 0.08 * math.sin(a) * drop, h + b * math.sin(a) * r * (0.7 if drop else 1.25))) for a in [k * math.pi / 6 for k in range(7)]], 0.009, CORD, 3)


def water_(m, pts, z, col="#26302a", weed=5, rng=None):
    """Still, dark water in an opening (convex outline), duckweed on it."""
    pts = [V((p[0], p[1], z)) for p in pts]
    c = sum(pts, V()) / len(pts)
    for i in range(len(pts)):
        quad(m, [c, pts[i], pts[(i + 1) % len(pts)]], "gloss_water", C(col), UP)
    for _ in range(weed):
        k = rng.randrange(len(pts))
        p = c.lerp(pts[k].lerp(pts[(k + 1) % len(pts)], rng.random()), rng.uniform(0.4, 0.86)) + UP * 0.006
        r = rng.uniform(0.03, 0.08)
        o = [p + flat(a * math.tau / 5 + rng.uniform(-0.3, 0.3)) * r * rng.uniform(0.7, 1.2) for a in range(5)]
        col_ = mulc(leafc("deep", rng), rng.uniform(0.35, 0.55))
        for i in range(1, 4):
            quad(m, [o[0], o[i], o[i + 1]], "detail", col_, UP)


# ================================================================ carts, plough, harrow, roller

def shafts(s, rng, y0=-2.6, y1=1.0, x=0.42, t=0.09):
    for sx in (-1, 1):
        board(s, rng, (sx * x, y1, 0), (sx * x * 0.92, y0, -0.02), t * 0.9, t, UP, BLACK, bow=0.05, taper_=0.75, segs=4)


@light()
def gen_yard_cart(rng, v):
    """01 tumbril dropped on its shafts, hay gone to moss in it; 02 harvest wain with a wheel off; 03 a hand cart packed for a journey nobody began."""
    m = M()
    if v == 0:
        s = M()
        shafts(s, rng, -2.75, 1.05)
        for k in range(8):
            y = -0.95 + 0.27 * k
            if k != 5:
                board(s, rng, (-0.58, y, 0.07), (0.58, y, 0.07), 0.25, 0.035, UP, OLD)
        for sx in (-1, 1):
            for k, z in enumerate((0.21, 0.42, 0.62)):
                broke = sx > 0 and k == 2
                x = sx * (0.6 + 0.1 * k)
                board(s, rng, (x, -1.08, z), (x, 0.3 if broke else 1.1, z + (0.04 if broke else 0)), 0.195, 0.03, V((sx, 0, -0.45)), rng.choice((OLD, GREY)), jag=0.15 if broke else 0)
            for y in (-0.95, 0.05, 1.0):
                board(s, rng, (sx * 0.62, y, 0.0), (sx * 0.88, y, 0.76), 0.06, 0.05, Y, BLACK)
        for k, z in enumerate((0.21, 0.42, 0.62)):
            board(s, rng, (-0.6 - 0.1 * k, -1.1, z), (0.6 + 0.1 * k, -1.1, z), 0.195, 0.03, FRONT, OLD)
        mound(s, rng, (0, 0.15, 0.1), 0.66, 1.0, 0.72, "straw", "#949a92", 12, 4)
        for k in range(7):
            tuft(s, rng, (rng.uniform(-0.35, 0.35), rng.uniform(-0.5, 0.8), 0.68), 0.35, 2)
        wisps(s, rng, lambda: (rng.uniform(-0.5, 0.5), rng.uniform(-0.6, 0.9), 0.55), 9)
        tool(s, rng, "woodfork", (0.15, 0.3, 0.45), R3(x=-0.95, z=0.5))
        into(m, s, (0, 0, 0.72), R3(x=0.245))
        pole(m, rng, (-0.95, 0, 0.7), (0.95, 0, 0.7), 0.045, BLACK, 7, 1, 0, 1, ("flat", "flat"))
        for sx in (-1, 1):
            wheel_(m, rng, (sx * 0.9, 0, 0.7), X * sx, 0.72, 0.085, 12, 18)
        board(m, rng, (-0.65, 1.55, 0.03), (0.6, 1.75, 0.04), 0.4, 0.035, UP, OLD)  # the tail board
        gf = [(-0.9, 0, 0), (0.9, 0, 0), (0.4, -2.5, 0), (-0.4, -2.5, 0), (0, 0.6, 0)]
        sprout(m, rng, (-1.0, 0.45, 0), 0.75, 5)
    elif v == 1:
        s = M()
        for sx in (-1, 1):
            board(s, rng, (sx * 0.36, -1.75, 0), (sx * 0.36, 1.75, 0), 0.09, 0.12, UP, BLACK, bow=-0.05)
            for k in range(2):  # open sides, like ladders
                board(s, rng, (sx * (0.7 + 0.2 * k), -1.8, 0.16 + 0.42 * k), (sx * (0.7 + 0.2 * k), 1.8, 0.16 + 0.42 * k), 0.07, 0.06, UP, OLD, bow=-0.07)
            for k in range(9):
                y = -1.6 + 0.4 * k
                if (sx, k) not in ((1, 2), (1, 3), (-1, 6)):
                    pole(s, rng, (sx * 0.68, y, 0.1), (sx * 0.92, y, 0.72), 0.02, GREY, 5, 1, 0, 0.9)
        for k in range(12):
            y = -1.62 + 0.295 * k
            if k not in (4, 9):
                board(s, rng, (-0.72, y, 0.09), (0.72, y, 0.09), 0.27, 0.035, UP, rng.choice((OLD, OLD, GREY)))
            elif k == 9:
                board(s, rng, (-0.72, y, 0.09), (-0.1, y, 0.02), 0.27, 0.035, UP, GREY, jag=0.14)
        for sy in (-1, 1):  # hay ladders at both ends
            for x in (-0.55, 0, 0.55):
                pole(s, rng, (x, sy * 1.7, 0.1), (x * 1.15, sy * 2.15, 1.15), 0.028, OLD, 5, 1, 0)
            for z in (0.5, 0.85, 1.1):
                y = sy * (1.7 + 0.43 * (z - 0.1))
                pole(s, rng, (-0.72, y, z), (0.72, y, z), 0.022, GREY, 5, 1, 0, 1, ("flat", "flat"))
        for y in (-1.15, 1.15):
            board(s, rng, (-0.78, y, -0.12), (0.78, y, -0.12), 0.14, 0.13, UP, BLACK)
        for k in range(5):
            tuft(s, rng, (rng.uniform(-0.5, 0.5), rng.uniform(-1.3, 0.2), 0.1), 0.5, 2)
        mound(s, rng, (-0.12, 0.6, 0.08), 0.5, 0.65, 0.28, "straw", "#949a92", 10, 3)
        into(m, s, (0, 0, 0.72), R3(x=-0.075, y=0.12))
        for sx, sy, r in ((-1, -1, 0.5), (-1, 1, 0.62), (1, 1, 0.62)):
            wheel_(m, rng, (sx * 0.95, sy * 1.15, r + (0.13 if sx < 0 else -0.1) - 0.05), V((sx, 0, 0.12 * sx * (1 if sx < 0 else -1))), r, 0.08, 10, 16)
        wheel_(m, rng, (1.42, -1.0, 0.44), V((1, 0.12, 0.42)), 0.5, 0.08, 10, 16, (3,))
        loose(m, rng, (0.72, -1.2, 0.18), (0.22, 0.2, 0.2), R3(z=0.3), 0.5)
        board(m, rng, (0, -1.7, 0.55), (0.3, -3.7, 0.06), 0.09, 0.09, UP, BLACK, bow=0.05)
        board(m, rng, (-0.35, -3.3, 0.12), (0.8, -3.45, 0.13), 0.07, 0.06, UP, BLACK)
        gf = [(-0.95, -1.15, 0), (-0.95, 1.15, 0), (0.95, 1.15, 0), (1.3, -1.2, 0), (0, 0, 0), (0.2, -3.5, 0)]
        creep(m, rng, [(-0.95, 0.9, 0.3), (-0.95, 0.2, 0.9), (-0.92, -0.9, 1.35)], (-1, 0, 0.5), 9, (0.3, 0.5), "hop", "ivy")
        sprout(m, rng, (0.1, 0.3, 0), 1.0, 7)
    else:
        s = M()
        for sx in (-1, 1):
            board(s, rng, (sx * 0.36, 0.95, 0), (sx * 0.3, -1.7, 0.0), 0.06, 0.06, UP, BLACK)
            board(s, rng, (sx * 0.42, -0.78, 0.16), (sx * 0.42, 0.95, 0.16), 0.2, 0.025, V((sx, 0, 0)), OLD)
        pole(s, rng, (-0.4, -1.66, 0), (0.4, -1.66, 0), 0.022, GREY, 6, 1, 0, 1, ("flat", "flat"))
        for k in range(6):
            board(s, rng, (-0.42, -0.64 + 0.29 * k, 0.045), (0.42, -0.64 + 0.29 * k, 0.045), 0.27, 0.025, UP, OLD)
        # a rolled mattress, tied
        turn(s, (-0.38, 0.62, 0.32), [(0, 0), (0.17, 0.0), (0.25, 0.04), (0.23, 0.2), (0.265, 0.38), (0.23, 0.56), (0.25, 0.72), (0.17, 0.76), (0, 0.76)], C("#a09a8c"), "homespun", 12, X, 0.5, 0.5, 0.08, 3, smooth=True)
        for x in (-0.18, 0.18):
            rod(s, [V((x, 0.62 + math.cos(a) * 0.245, 0.32 + math.sin(a) * 0.245)) for a in [math.tau * i / 10 for i in range(11)]], 0.012, CORD, 3)
        crate_(s, rng, (-0.17, 0.08, 0.06), 0.44, 0.42, 0.34, 0.05)
        chair(s, rng, (-0.12, 0.28, 0.62), R3(z=0.5) @ R3(x=-1.25), k=0.95)
        basket(s, rng, (0.23, -0.18, 0.06), 0.17, 0.24, fill=None, handle=True)
        clock(s, rng, (0.27, -0.55, 0.06), R3(z=0.3))
        drape(s, rng, [[V((-0.44 + 0.16 * i, -0.62 + 0.13 * j, 0.36 - 0.05 * abs(i - 2.3) - 0.07 * abs(j - 1.5) + 0.02 * math.sin(i * 2 + j) - (0.13 if j == 0 or i == 0 else 0))) for i in range(5)] for j in range(5)], "#74706c", out=lambda q: UP)
        rod(s, [(-0.45, 0.45, 0.2), (-0.43, 0.42, 0.4), (-0.2, 0.42, 0.68), (0.2, 0.5, 0.62), (0.42, 0.55, 0.42), (0.45, 0.55, 0.2)], 0.012, CORD, 4, twist=True)
        into(m, s, (0, 0, 0.47), R3(x=0.0))
        pole(m, rng, (-0.58, 0.18, 0.43), (0.58, 0.18, 0.43), 0.03, BLACK, 6, 1, 0, 1, ("flat", "flat"))
        for sx in (-1, 1):
            wheel_(m, rng, (sx * 0.55, 0.18, 0.43), X * sx, 0.45, 0.055, 8, 14)
            pole(m, rng, (sx * 0.33, -1.0, -0.04), (sx * 0.33, -0.95, 0.46), 0.025, GREY, 5, 1, 0)
        sprout(m, rng, (0.62, 0.35, 0), 0.65, 4)  # the nettles say how long ago
        sprout(m, rng, (-0.6, 0.0, 0), 0.6, 4)
        gf = [(-0.55, 0.2, 0), (0.55, 0.2, 0), (0.3, -1, 0), (-0.3, -1.0, 0), (0, 0.4, 0)]
    grass_foot(m, rng, gf, 13, 0.2, (0.28, 0.55))
    return m


def clock(m, rng, at, r=None, k=1.0):
    """A small wall clock that has stopped (at ten to three)."""
    s = M()
    f = C("#5c4a3c")
    for a, b, w, t, up in (((0, 0, 0), (0, 0, 0.42), 0.24, 0.12, FRONT), ((0, 0, 0.42), (0, 0, 0.52), 0.18, 0.1, FRONT), ((-0.15, 0, 0.42), (0.15, 0, 0.42), 0.15, 0.025, UP), ((-0.15, 0, 0.0), (0.15, 0, 0.0), 0.15, 0.03, UP)):
        board(s, rng, a, b, w, t, up, BLACK)
    n = 12
    c = V((0, -0.063, 0.29))
    for i in range(n):
        quad(s, [c, c + V((math.cos(i * math.tau / n), 0, math.sin(i * math.tau / n))) * 0.095, c + V((math.cos((i + 1) * math.tau / n), 0, math.sin((i + 1) * math.tau / n))) * 0.095], "detail", C("#c4bca4"), FRONT)
    for a, ln in ((2.62, 0.075), (0.09, 0.05)):
        d = V((math.cos(a), 0, math.sin(a)))
        o = V((-d.z, 0, d.x)) * 0.006
        quad(s, [c - Y * 0.003 - o, c - Y * 0.003 + d * ln, c - Y * 0.003 + o], "detail", f, FRONT)
    into(m, s, at, r or R3(), k)


def crate_(m, rng, at, w=0.5, d=0.4, h=0.32, yaw=0.0, tint=OLD, fill=None, slats=3, tilt=0.0, gap=0.72, lost=(), size=0.055, floor=True):
    """Slatted box, open above. fill = colours of the fruit in it."""
    s = M()
    k = 0
    for sy in (-1, 1):
        for j in range(slats):
            k += 1
            if k not in lost:
                z = h * (j + 0.5) / slats
                board(s, rng, (-w / 2, sy * d / 2, z), (w / 2, sy * d / 2, z), h / slats * gap, 0.016, V((0, sy, 0)), tint)
    for sx in (-1, 1):
        for j in range(slats):
            k += 1
            if k not in lost:
                z = h * (j + 0.5) / slats
                board(s, rng, (sx * w / 2, -d / 2, z), (sx * w / 2, d / 2, z), h / slats * gap, 0.016, V((sx, 0, 0)), tint)
        for sy in (-1, 1):
            board(s, rng, (sx * (w / 2 - 0.022), sy * (d / 2 - 0.022), 0), (sx * (w / 2 - 0.022), sy * (d / 2 - 0.022), h * 1.03), 0.04, 0.04, X, BLACK)
    if floor:
        board(s, rng, (-w / 2, 0, 0.02), (w / 2, 0, 0.02), d, 0.016, UP, BLACK)
    if fill:
        quad(s, [(-w / 2, -d / 2, h * 0.6), (w / 2, -d / 2, h * 0.6), (w / 2, d / 2, h * 0.6), (-w / 2, d / 2, h * 0.6)], "detail", mulc(C(fill[0]), 0.35), UP)
        nx, ny = max(2, int(w / size / 2.1)), max(2, int(d / size / 2.1))
        for i in range(nx):
            for j in range(ny):
                if rng.random() < 0.88:
                    ball(s, ((i + 0.5) / nx * w * 0.9 - w * 0.45 + rng.uniform(-0.01, 0.01), (j + 0.5) / ny * d * 0.9 - d * 0.45, h * 0.6 + size * rng.uniform(0.5, 1.1)), size * rng.uniform(0.85, 1.1), mulc(C(rng.choice(fill)), rng.uniform(0.75, 1.1)), squash=0.9, sub=1)
    into(m, s, at, R3(y=tilt, z=yaw))


@light()
def gen_yard_plough(rng, v):
    """01 left standing in the furrow it was drawing; 02 the heavy wheeled plough, tipped over, its yoke in the grass."""
    m, s, ir = M(), M(), rust(rng)
    board(s, rng, (0, 0.55, 0.42), (0, -1.55, 0.52), 0.1, 0.11, UP, BLACK, bow=0.1, taper_=0.8, segs=5)  # beam
    board(s, rng, (0, -0.42, 0.04), (0, 0.75, 0.04), 0.09, 0.09, UP, BLACK)  # sole
    board(s, rng, (0, 0.05, 0.05), (0, -0.08, 0.5), 0.1, 0.06, X, BLACK)
    for sx in (-1, 1):  # stilts
        limb(s, rng, [V((sx * 0.04, 0.45, 0.08)), V((sx * 0.13, 0.85, 0.42)), V((sx * 0.25, 1.3, 0.78)), V((sx * 0.29, 1.65, 0.86))], 0.036, 0.024, "planks", C(GREY), 6)
    pole(s, rng, (-0.18, 1.02, 0.56), (0.18, 1.02, 0.56), 0.02, GREY, 5, 1, 0, 1)
    plate(s, [(-0.06, -0.25, 0.02), (0.02, -0.78, 0.0), (0.2, -0.22, 0.02), (0.1, -0.12, 0.05)], (0, -0.1, 1), 0.02, ir)  # share
    g = [[V((0.03 + 0.24 * (i / 5) ** 1.6 * (0.6 + 0.6 * j / 3), -0.42 + 0.95 * i / 5, 0.04 + 0.33 * j / 3 * (0.75 + 0.25 * i / 5) + 0.05 * i / 5)) for i in range(6)] for j in range(4)]
    sheet(s, g, "metal_rust", lambda co, t: ir(co), 1, outward=lambda q: X, back=C("#4a4440"))  # mould board
    strap(s, rng, (0.0, -0.62, 0.72), (0.0, -0.75, 0.03), 0.06, X, 0.02)  # coulter
    rod(s, [(0, -1.55, 0.52), (0, -1.66, 0.52), (0.0, -1.68, 0.44)], 0.016, C(RUST), 5, "metal_rust")
    if v == 0:
        into(m, s, (0, 0, -0.06), R3(y=-0.1, x=-0.02))
        soil_ridge(m, rng, (0.36, -0.35, 0), (0.42, 2.0, 0), 0.26, 0.2, clods=8)
        soil_ridge(m, rng, (-0.3, 0.1, 0), (-0.3, 1.9, 0), 0.2, 0.1, clods=4)
        cl = [V((0, -1.7, 0.4)), V((0.05, -1.85, 0.12)), V((0.2, -2.05, 0.03)), V((0.45, -2.2, 0.02)), V((0.35, -2.4, 0.02))]
        chain(m, rng, cl)
        ribbon(m, rng, (0.29, 1.62, 0.86), 0.4, 0.07, "#5c5850")
        for y in (0.6, 1.3):  # it has been growing in the furrow for some time
            tuft(m, rng, (0.05, y, 0), 0.4, 3)
        sprout(m, rng, (0.0, -0.95, 0), 0.5, 3, "plant_leaves", "plant")
        gf = [(0, -0.5, 0), (-0.3, -0.9, 0), (0.6, 0.6, 0), (-0.5, 1.4, 0)]
    else:
        into(m, s, (0.1, 0.45, 0.13), R3(y=0.95, z=0.12) @ R3(x=0.02))
        for sx, r in ((-1, 0.3), (1, 0.38)):
            wheel_(m, rng, (sx * 0.4 - 0.05, -1.2, r - 0.03), V((sx, 0.05, 0.05)), r, 0.06, 6, 12)
        pole(m, rng, (-0.5, -1.2, 0.3), (0.42, -1.18, 0.36), 0.035, BLACK, 6, 1, 0, 1)
        board(m, rng, (-0.35, -1.2, 0.42), (0.3, -1.2, 0.45), 0.12, 0.08, UP, BLACK)
        # ox yoke
        yk = [V((-1.0 + 0.2 * i + 0.1, -2.0 - 0.03 * i, 0.12 + 0.07 * math.cos((i - 5) * 1.25) * (abs(i - 5) < 5))) for i in range(11)]
        tube(m, yk, [0.045, 0.06, 0.062, 0.058, 0.066, 0.075, 0.066, 0.058, 0.062, 0.06, 0.045], "planks", sides=7, tex_w=9, tex_h=1.6, colfn=lambda f, th, co: C(OLD), cap0="flat", cap1="flat", cap_mat="planks")
        for x in (-0.5, 0.45):
            rod(m, [V((x - 0.15, -2.05, 0.1)), V((x - 0.17, -2.25, 0.03)), V((x - 0.08, -2.5, 0.02)), V((x + 0.08, -2.5, 0.02)), V((x + 0.17, -2.25, 0.03)), V((x + 0.15, -2.05, 0.1))], 0.016, "#7c6c58", 5)
        creep(m, rng, [(0.1, -0.9, 0.6), (0.1, 0.0, 0.55), (0.4, 0.6, 0.3)], UP, 9, (0.25, 0.42), "hop", "ivy", 0.12)
        sprout(m, rng, (-0.25, 0.4, 0), 0.7, 5)
        gf = [(0, -1.2, 0), (0.3, 0.3, 0), (-0.6, -2, 0), (0.6, -2.1, 0), (0.5, 1.3, 0)]
    grass_foot(m, rng, gf, 13, 0.2, (0.28, 0.5))
    return m


def chain(m, rng, pts, link=0.07, r=0.009, col=RUST):
    """Chain along a line: flat links, one standing, one lying."""
    pts = [V(p) for p in pts]
    ln = sum((b - a).length for a, b in zip(pts, pts[1:]))
    n = max(2, int(ln / (link * 0.78)))
    c = C(col)
    for k in range(n):
        p, d = point_on(pts, (k + 0.5) / n)
        s = d.cross(UP) if abs(d.z) < 0.95 else X
        s = s.normalized()
        if k % 2:
            s = s.cross(d).normalized()
        o = [p + d * link * 0.5 * x + s * link * 0.27 * y for x, y in ((-1, -0.5), (-1, 0.5), (-0.5, 1), (0.5, 1), (1, 0.5), (1, -0.5), (0.5, -1), (-0.5, -1), (-1, -0.5))]
        tube(m, o[::2], [r] * 5, "metal_rust", sides=3, colfn=lambda f, th, co: c)


@light()
def gen_yard_harrow(rng, v):
    """A square harrow with its iron teeth, one side propped on a stone; grass through it."""
    m, s = M(), M()
    for k in range(5):
        board(s, rng, (-0.72 + 0.36 * k, -0.8, 0), (-0.66 + 0.33 * k, 0.8, 0), 0.075, 0.075, UP, rng.choice((OLD, BLACK, GREY)), jag=0.1 if k == 3 else 0)
        for j in range(5):
            if (k, j) not in ((1, 3), (3, 0), (4, 2)):
                x = -0.72 + 0.36 * k + 0.0075 * (j + 0.5) * (4 - k) * 0.6
                pole(s, rng, (x, -0.65 + 0.32 * j, 0.09), (x + 0.01, -0.62 + 0.32 * j, -0.17), 0.015, GREY, 4, 1, 0, 1, (None, "flat"), col=rust(rng), tip=0.003)
    for y in (-0.66, -0.02, 0.62):
        board(s, rng, (-0.84, y, 0.062), (0.8, y + 0.03, 0.062), 0.08, 0.05, UP, OLD, bow=0.015)
    into(m, s, (0, 0.1, 0.46), R3(x=0.3, y=-0.08, z=0.12))
    loose(m, rng, (-0.35, 0.72, 0.2), (0.2, 0.2, 0.26), R3(z=0.4), 0.5)
    loose(m, rng, (0.5, 0.8, 0.16), (0.24, 0.2, 0.22), R3(z=-0.3), 0.5)
    chain(m, rng, [(-0.7, -0.62, 0.3), (-0.5, -0.95, 0.05), (0.0, -1.15, 0.02), (0.5, -1.0, 0.04), (0.72, -0.72, 0.18)])
    for k in range(7):
        tuft(m, rng, (rng.uniform(-0.6, 0.6), rng.uniform(-0.5, 0.6), 0), rng.uniform(0.5, 0.8), 2)
    sprout(m, rng, (0.2, 0.25, 0), 0.75, 5)
    creep(m, rng, [(-0.8, -0.5, 0.35), (-0.3, 0.1, 0.55), (0.1, 0.6, 0.7)], UP, 5, (0.2, 0.32), "hop", "ivy")
    grass_foot(m, rng, [(-0.8, -0.6, 0), (0.8, -0.5, 0), (0.3, -1.0, 0)], 7, 0.15, (0.25, 0.45))
    return m


@light()
def gen_yard_roller(rng, v):
    """A stone field roller in its oak frame, sunk where it stopped."""
    m = M()
    f = stonecol(rng, 0.5, "#cfccc4")
    turn(m, (-0.68, 0.1, 0.3), [(0, 0), (0.27, 0.0), (0.325, 0.05), (0.33, 0.45), (0.325, 0.9), (0.33, 1.31), (0.27, 1.36), (0, 1.36)], lambda co: f(co, V((0, 0, (co.z - 0.3) / 0.33))), "granite", 16, X, 1.0, 1.0, 0.05, 4, smooth=True)
    for sx in (-1, 1):
        board(m, rng, (sx * 0.78, 0.55, 0.33), (sx * 0.78, -0.55, 0.36), 0.09, 0.11, UP, BLACK)
        turn(m, (sx * 0.72, 0.1, 0.32), [(0.03, -0.05), (0.03, 0.12), (0, 0.12)], C(RUST), "metal_rust", 7, X)
    for y in (0.52, -0.52):
        board(m, rng, (-0.86, y, 0.4), (0.86, y, 0.4), 0.09, 0.09, UP, OLD)
    for sx in (-1, 1):
        board(m, rng, (sx * 0.42, -0.5, 0.44), (sx * 0.38, -2.3, 0.06), 0.075, 0.08, UP, OLD, bow=0.05, taper_=0.8)
    strap(m, rng, (-0.78, 0.1, 0.42), (-0.78, 0.32, 0.42), 0.1, UP)
    g = [[V((-0.35 + 0.17 * i, 0.52 + (0.06 if j else -0.05) + 0.02 * math.sin(i * 2), 0.46 - 0.12 * j * (1 + 0.2 * math.sin(i)))) for i in range(5)] for j in range(4)]
    drape(m, rng, g, "#4c4840", out=lambda q: Y + UP * 0.2, mat="detail")
    soil_ridge(m, rng, (-0.7, -0.35, 0), (0.7, -0.35, 0), 0.18, 0.1, clods=3)
    for x in (-0.4, 0.1, 0.5):
        moss_pad(m, rng, (x, 0.15, 0.63), rng.uniform(0.06, 0.1))
    grass_foot(m, rng, [(-0.7, 0.4, 0), (0.7, 0.4, 0), (0, 0.5, 0), (0.4, -2.1, 0), (-0.4, -0.5, 0)], 12, 0.2, (0.28, 0.5))
    sprout(m, rng, (0.85, 0.35, 0), 0.6, 4)
    return m


# ================================================================ hand tools

@light()
def gen_yard_tools(rng, v):
    """01 the rack, each tool in its place but one; 02 fork and spade left in a half-dug bed, a hat on the fork; 03 long tools stood
    together like a tent; 04 threshing: a cloth, two flails, a winnowing basket."""
    m = M()
    if v == 0:
        for x in (-0.95, 0.95):
            pole(m, rng, (x, 0.12, -0.12), (x * 1.02, 0.12, 1.65), 0.065, OLD, 7)
        board(m, rng, (-1.08, 0.06, 1.38), (1.08, 0.06, 1.42), 0.13, 0.045, FRONT, BLACK, bow=-0.02)
        board(m, rng, (-1.0, 0.07, 0.4), (1.0, 0.07, 0.4), 0.1, 0.04, FRONT, BLACK)
        for k in range(7):
            pole(m, rng, (-0.84 + 0.28 * k, 0.05, 1.42), (-0.84 + 0.28 * k, -0.1, 1.47), 0.014, OLD, 5, 1, 0, 1)
        for x, kind, ro in ((-0.7, "rake", 0.05), (-0.36, "fork", -0.04), (-0.1, "spade", 0.03), (0.24, "scythe", -0.03), (0.78, "hoe", 0.06)):
            tool(m, rng, kind, (x, -0.05, 0.02), R3(x=-0.03, y=ro))
        board(m, rng, (0.42, 0.0, 1.22), (0.62, 0.0, 1.22), 0.1, 0.012, FRONT, PALE)  # a name board over the empty peg
        for sx in (-1, 1):  # small roof
            board(m, rng, (-1.2, 0.12 + sx * 0.14, 1.72), (1.2, 0.12 + sx * 0.14, 1.74), 0.34, 0.03, V((0, sx * 0.45, 1)), OLD, bow=-0.04)
        for k in range(4):
            moss_pad(m, rng, (rng.uniform(-1, 1), rng.uniform(0, 0.3), 1.75), rng.uniform(0.06, 0.1))
        gf = [(-0.95, 0.1, 0), (0.95, 0.1, 0), (0.5, 0, 0), (-0.4, 0.1, 0)]
    elif v == 1:
        soil_ridge(m, rng, (-0.9, 0.25, 0), (0.5, 0.3, 0), 0.32, 0.17, clods=8)
        soil_ridge(m, rng, (-0.9, -0.35, 0), (-0.05, -0.32, 0), 0.24, 0.12, clods=4)
        tool(m, rng, "fork", (-0.35, 0.18, -0.06), R3(x=0.08, y=-0.09))
        hat(m, rng, (-0.51, 0.05, 1.5), R3(x=0.12, y=-0.2))
        tool(m, rng, "spade", (0.35, 0.12, -0.05), R3(x=-0.12, y=0.14, z=0.5))
        pail(m, rng, (0.55, -0.5, 0.0), water="#3a3c34")
        for k in range(4):  # seed potatoes, still waiting
            ball(m, (-0.55 + 0.17 * k, -0.62 + 0.04 * (k % 2), 0.035), 0.045, C("#6a604a", rng.uniform(0.8, 1.1)), squash=0.8, sub=1)
        for x in (-0.7, -0.1):
            tuft(m, rng, (x, 0.35, 0.1), 0.35, 2)
        gf = [(-1.0, 0, 0), (0.7, 0.3, 0), (0.6, -0.4, 0)]
    elif v == 2:
        top = V((0, 0, 1.45))
        for k, (kind, a) in enumerate((("fork", 0.3), ("woodfork", 1.35), ("rake", 2.5), ("scythe", 3.6), ("hoe", 4.6), ("shovel", 5.4))):
            foot = flat(a) * 0.62
            ax = (top + flat(a + 2.6) * 0.05 - foot).normalized()
            q = UP.rotation_difference(ax).to_matrix() @ R3(z=a - math.pi / 2 + (1.6 if kind == "scythe" else 0))
            tool(m, rng, kind, foot, q)
        rod(m, [V((math.cos(a) * 0.085, math.sin(a) * 0.085, 1.33 + 0.007 * k)) for k, a in enumerate([i * 0.75 for i in range(18)])], 0.014, CORD, 3)
        ribbon(m, rng, (0.1, 0, 1.4), 0.45, 0.08)
        basket(m, rng, (0.05, 0.02, 0), 0.24, 0.24)
        gf = [(-0.6, 0, 0), (0.6, 0, 0), (0, 0.6, 0), (0, -0.6, 0)]
    else:
        g = [[V((-0.95 + 0.27 * i + 0.05 * math.sin(j * 1.7), -0.7 + 0.24 * j + 0.05 * math.sin(i * 1.3), 0.03 + 0.035 * (0.5 + 0.5 * math.sin(i * 2.1 + j * 1.6)) + (0.1 if (i, j) in ((7, 6), (7, 5), (6, 6)) else 0))) for i in range(8)] for j in range(7)]
        drape(m, rng, g, "#a4a4a2", out=lambda q: UP, mat="sack", foot=0.2)
        mound(m, rng, (-0.35, 0.1, 0.04), 0.42, 0.36, 0.17, "straw", "#949a92", 10, 3)
        wisps(m, rng, lambda: (rng.uniform(-0.8, 0.3), rng.uniform(-0.4, 0.5), 0.08), 7)
        tool(m, rng, "flail", (-0.75, -0.5, 0.09), R3(z=-0.5) @ R3(y=math.pi / 2))
        tool(m, rng, "flail", (0.75, -0.35, 0.09), R3(z=2.0) @ R3(y=math.pi / 2))
        turn(m, (0.45, 0.42, 0.1), [(0, 0), (0.24, 0.0), (0.36, 0.13), (0.34, 0.14), (0.22, 0.025), (0, 0.02)], C("#d8d0c0"), "wicker", 14, V((0.15, -0.3, 1)), 0.5, 0.3, 0.05, 2)
        sack_(m, rng, (0.85, 0.85, 0), 0.8)
        gf = [(-0.95, 0.6, 0), (0.95, -0.6, 0), (0.9, 0.9, 0), (-1.0, -0.5, 0)]
    grass_foot(m, rng, gf, 10, 0.18, (0.25, 0.5))
    return m


def hat(m, rng, at, r=None, k=1.0, tint="#6c6252"):
    """A wide felt hat that has kept somebody's shape."""
    s, c, sd = M(), C(tint), rng.uniform(0, 40)
    f = lambda co: mulc(c, 0.9 + 0.4 * nz(co, 5, sd))  # noqa: E731
    turn(s, (0, 0, 0), [(0.27, -0.045), (0.2, 0.0), (0.112, 0.015), (0.105, 0.1), (0.075, 0.155), (0, 0.135)], f, "homespun", 14, UP, 0.5, 0.5, 0.14, sd)
    turn(s, (0, 0, 0), [(0, 0.0), (0.11, 0.005), (0.2, -0.008), (0.27, -0.045)], lambda co: mulc(c, 0.45), "homespun", 14, UP, 0.5, 0.5, 0.14, sd)
    turn(s, (0, 0, 0.02), [(0.118, 0), (0.113, 0.035)], C("#4a2e2a"), "detail", 12, UP, wob=0.14, seed=sd)
    into(m, s, at, r or R3(), k)


def sack_(m, rng, at, k=1.0, lie=None, tint="#b4b0a6", tied=True, slump=0.12, patch=None):
    """A filled sack about 0.65 m high; lie = direction (angle) it lies along."""
    s, c, sd = M(), C(tint, rng.uniform(0.82, 1.08)), rng.uniform(0, 60)
    n, r = 12, 0.23
    prof = [(0, 0.0), (0.72, 0.0), (1.0, 0.06), (1.12, 0.2), (1.05, 0.36), (0.82, 0.5), (0.34, 0.58), (0.2, 0.605)]
    prof += [(0.36, 0.66), (0.42, 0.7), (0.25, 0.68), (0, 0.66)] if tied else [(0.7, 0.52), (0.62, 0.45), (0, 0.44)]
    if not tied:
        prof[6:8] = [(0.86, 0.56)]
    rows = []
    for q, z in prof:
        rows.append([V((math.cos(i * math.tau / n) * q * r * 1.08, math.sin(i * math.tau / n) * q * r * 0.9, z)) * (1 + slump * nz((math.cos(i * math.tau / n) * 1.2, math.sin(i * math.tau / n) * 1.2, z * 4), 1, sd))
                     * (1 + 0.05 * math.sin(i * 2.6 + sd) * (z > 0.45)) for i in range(n)])
    f = lambda p, e: mulc(c, (0.6 + 0.45 * smooth01(p.z * 2.2 + 0.25)) * (0.95 + 0.4 * nz(p, 4, sd)) * e)  # noqa: E731
    for j in range(len(rows) - 1):
        for i in range(n):
            a, b = rows[j], rows[j + 1]
            p = [a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]]
            uv = [((i + di) / n * 2, (prof[j + dj][1]) / 0.7) for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1))]
            if prof[j][0] == 0:
                p, uv = p[1:], uv[1:]
            elif prof[j + 1][0] == 0:
                p, uv = p[:3], uv[:3]
            mid = sum(p, V()) / len(p)
            dn = -1 if (not tied and j >= len(rows) - 3) else 1
            out = V((mid.x, mid.y, 0)).normalized() * dn * (prof[j + 1][1] >= prof[j][1] or not tied) + UP * (0.9 if prof[j + 1][0] < prof[j][0] else -0.5) * (1 if dn > 0 else -0.3)
            if not tied and j == len(rows) - 2:
                out = UP
            ns = [(V((x.x, x.y, 0)).normalized() * dn + UP * (prof[j][0] - prof[j + 1][0]) * r / max(0.02, abs(prof[j + 1][1] - prof[j][1])) * 0.8).normalized() for x in p] if tied and 0 < j < 7 else None
            quad(s, p, "sack", [f(x, 0.45 if dn < 0 else 1) for x in p], out, uv, ns)
    if tied:
        rod(s, [V((math.cos(a) * r * 0.24, math.sin(a) * r * 0.22, 0.603 + 0.004 * i)) for i, a in enumerate([i * 0.9 for i in range(10)])], 0.012, CORD, 3)
    if patch:
        q = [V((x, -0.255 + 0.05 * abs(x) * 4, z)) for x, z in ((-0.08, 0.12), (0.07, 0.14), (0.08, 0.3), (-0.06, 0.29))]
        quad(s, q, "homespun", C(patch), FRONT)
    rr = R3(z=rng.uniform(0, 6))
    if lie is not None:
        rr = R3(z=lie) @ R3(y=math.pi / 2 - 0.06)
        at = V(at) + UP * 0.21 * k
        into(m, s, at, rr, k)
        return
    into(m, s, at, R3(y=rng.uniform(-0.1, 0.1)) @ (R3() if patch else rr), k)


# ================================================================ barrow, trough, well

@light()
def gen_yard_barrow(rng, v):
    """01 loaded with turnips for a market that is no longer held; 02 turned over against the rain, a nest of grass under it."""
    m, s = M(), M()
    for sx in (-1, 1):
        board(s, rng, (sx * 0.13, -0.88, 0.02), (sx * 0.3, 1.0, 0.06), 0.055, 0.06, UP, BLACK)
        pole(s, rng, (sx * 0.27, 0.42, 0.0), (sx * 0.3, 0.5, -0.32), 0.026, GREY, 5, 1, 0)
    for k in range(5):
        y = -0.4 + 0.2 * k
        w = 0.24 + 0.035 * k
        board(s, rng, (-w, y, 0.06), (w, y, 0.06), 0.19, 0.022, UP, OLD)
    for sx in (-1, 1):
        for k in range(2):
            board(s, rng, (sx * (0.25 + 0.07 * k), -0.5, 0.15 + 0.17 * k), (sx * (0.43 + 0.07 * k), 0.52, 0.15 + 0.17 * k), 0.165, 0.022, V((sx, -0.15, -0.4)), rng.choice((OLD, GREY)))
    for k in range(2):
        board(s, rng, (-0.26 - 0.07 * k, -0.5 - 0.03 * k, 0.15 + 0.17 * k), (0.26 + 0.07 * k, -0.5 - 0.03 * k, 0.15 + 0.17 * k), 0.165, 0.022, V((0, -1, -0.2)), OLD)
    pole(s, rng, (-0.16, -0.85, 0.02), (0.16, -0.85, 0.02), 0.02, BLACK, 5, 1, 0, 1)
    if v == 0:
        wheel_(s, rng, (0, -0.85, 0.0), X, 0.3, 0.06, 6, 12)
        board(s, rng, (-0.42, 0.52, 0.12), (0.42, 0.52, 0.14), 0.16, 0.022, Y, GREY)
        for k in range(17):  # turnips, bone and mauve
            p = V((rng.uniform(-0.25, 0.25), -0.36 + 0.75 * (k / 17), 0.22 + 0.13 * rng.random() * (k % 2) + 0.06 * (k % 3)))
            turnip(s, rng, p, rng.uniform(0.07, 0.1))
        quad(s, [(-0.25, -0.45, 0.2), (0.25, -0.45, 0.2), (0.4, 0.5, 0.2), (-0.4, 0.5, 0.2)], "detail", C("#2e2a22"), UP)
        into(m, s, (0, 0, 0.3), R3(x=0.0))
        turnip(m, rng, (0.55, -0.4, 0.05), 0.08)
        turnip(m, rng, (0.42, -0.68, 0.05), 0.07)
        gf = [(0, -0.9, 0), (-0.3, 0.5, 0), (0.3, 0.5, 0)]
    else:
        wheel_(s, rng, (0, -0.85, 0.0), X, 0.3, 0.06, 6, 12, (2,))
        board(s, rng, (-0.42, 0.52, 0.12), (0.42, 0.52, 0.14), 0.16, 0.022, Y, GREY)
        into(m, s, (0, 0, 0.36), R3(z=0.35) @ R3(y=math.pi) @ R3(x=0.05))
        creep(m, rng, [(0.4, 0.5, 0.2), (0.2, 0.1, 0.36), (-0.1, -0.5, 0.45)], UP, 9, (0.25, 0.42), "hop", "ivy", 0.1)
        for k in range(3):
            moss_pad(m, rng, (rng.uniform(-0.15, 0.15), rng.uniform(-0.3, 0.3), 0.32), rng.uniform(0.06, 0.1))
        sprout(m, rng, (-0.5, -0.1, 0), 0.6, 5)
        gf = [(0.45, -0.3, 0), (-0.45, 0.3, 0), (0.4, 0.5, 0), (-0.3, -0.6, 0), (0, 0.7, 0)]
    grass_foot(m, rng, gf, 10, 0.18, (0.25, 0.48))
    return m


def turnip(m, rng, at, r=0.08, leaves=2):
    at = V(at)
    a, b = C("#8e8878", rng.uniform(0.8, 1.0)), C("#54404c", rng.uniform(0.8, 1.05))
    ax = (UP + rand_unit(rng) * 0.9).normalized()
    turn(m, at, [(0, -1.25 * r), (0.35 * r, -0.75 * r), (r, 0), (0.75 * r, 0.55 * r), (0, 0.65 * r)], lambda co: mixc(a, b, smooth01((co - at).dot(ax) / r * 1.3 + 0.2)), "detail", 8, ax, smooth=True)
    for _ in range(leaves):
        d = (ax + rand_unit(rng) * 0.6).normalized()
        card(m, at + ax * r * 0.5, d, rand_unit(rng), r * 2.6, r * 1.9, "plant_leaves", mulc(leafc("turnip", rng), 0.8), normal=UP, segs=1)


@light()
def gen_yard_trough(rng, v):
    """01 an oak trunk hollowed out for the beasts, 02 stone, fed by a wooden pipe that still drips."""
    m = M()
    if v == 0:
        L_, R_, n = 2.1, 0.33, 9
        f = tone(rng, OLD)
        wob = lambda x: 1 + 0.07 * nz((x * 1.5, 0, 3), 1, 7)  # noqa: E731
        xs = [-L_ / 2 + L_ * k / 6 for k in range(7)]
        c0 = V((0, 0, 0.5))
        sec = lambda x, r, dz: [c0 + V((x, math.cos(math.pi + math.pi * i / n) * r * wob(x), math.sin(math.pi + math.pi * i / n) * r * wob(x) + dz)) for i in range(n + 1)]  # noqa: E731
        O = [sec(x, R_, 0) for x in xs]
        xi = [max(-L_ / 2 + 0.17, min(L_ / 2 - 0.17, x)) for x in xs]
        Q = [sec(x, R_ - 0.075, 0.0) for x in xi]
        for k in range(6):
            for i in range(n):
                p = [O[k][i], O[k + 1][i], O[k + 1][i + 1], O[k][i + 1]]
                mid = sum(p, V()) / 4 - c0
                nn = V((0, mid.y, mid.z)).normalized()
                quad(m, p, "bark_oak", [mulc(f(x), 0.95) for x in p], nn, [(i / n * 1.5, xs[k] / 1.3), (i / n * 1.5, xs[k + 1] / 1.3), ((i + 1) / n * 1.5, xs[k + 1] / 1.3), ((i + 1) / n * 1.5, xs[k] / 1.3)], [(x - c0 - X * (x.x)).normalized() for x in p])
                p = [Q[k][i], Q[k + 1][i], Q[k + 1][i + 1], Q[k][i + 1]]
                quad(m, p, "planks", [mulc(f(x), 0.5) for x in p], -nn, [(0.02 + i * 0.02, xs[k]), (0.02 + i * 0.02, xs[k + 1]), (0.04 + i * 0.02, xs[k + 1]), (0.04 + i * 0.02, xs[k])])
            for i in (0, n):
                p = [O[k][i], O[k + 1][i], Q[k + 1][i], Q[k][i]]
                quad(m, p, "planks", [mulc(f(x), 1.05) for x in p], UP, [(0.02, xs[k]), (0.02, xs[k + 1]), (0.1, xs[k + 1]), (0.1, xs[k])])
        for e, sg in ((0, -1), (6, 1)):
            for i in range(n - 1):
                quad(m, [O[e][0], O[e][i + 1], O[e][i + 2]], "wood_end", [f(O[e][0])] * 3, X * sg, [(0.5 + (x.y) / R_ * 0.45, 0.75 + (x.z - 0.5) / R_ * 0.45) for x in (O[e][0], O[e][i + 1], O[e][i + 2])])
                quad(m, [Q[e][0], Q[e][i + 1], Q[e][i + 2]], "planks", [mulc(f(Q[e][0]), 0.5)] * 3, -X * sg)
            quad(m, [O[e][0], O[e][n], Q[e][n], Q[e][0]], "planks", [mulc(f(O[e][0]), 1.05)] * 4, UP)
        x1 = L_ / 2 - 0.17
        water_(m, [(-x1, -0.235), (x1, -0.235), (x1, 0.235), (-x1, 0.235)], 0.42, rng=rng, weed=9)
        for sx in (-0.7, 0.7):  # crossed feet
            pole(m, rng, (sx, -0.4, -0.05), (sx + 0.03, 0.36, 0.52), 0.05, GREY, 6, 1, 0)
            pole(m, rng, (sx + 0.1, 0.4, -0.05), (sx + 0.07, -0.36, 0.52), 0.05, OLD, 6, 1, 0)
        gf = [(-0.7, -0.3, 0), (0.7, -0.3, 0), (0, 0.2, 0), (0.7, 0.4, 0), (-0.8, 0.3, 0)]
        sprout(m, rng, (0.2, 0.35, 0), 0.65, 5)
        for x in (-0.6, 0.3):
            moss_pad(m, rng, (x, -0.31, 0.49), 0.07)
    else:
        for sy in (-1, 1):
            stone(m, rng, (0, sy * 0.36, 0.25), (0.85, 0.075, 0.27), None, 0.5, ch=0.04, tint="#d0ccc4")
        for sx in (-1, 1):
            stone(m, rng, (sx * 0.78, 0, 0.245), (0.08, 0.34, 0.265), None, 0.5, ch=0.03, tint="#d0ccc4")
        water_(m, [(-0.72, -0.3), (0.72, -0.3), (0.72, 0.3), (-0.72, 0.3)], 0.45, rng=rng, weed=7)
        menhir_post(m, rng, 0.35, 1.2, 0.16, 0.7, 0.68)
        pole(m, rng, (0.36, 0.95, 0.86), (0.34, 0.1, 0.8), 0.045, OLD, 7, 1, 0, 1, ("flat", "flat"))
        turn(m, (0.34, 0.102, 0.801), [(0.028, 0.006), (0, 0.007)], C("#15130f"), "detail", 7, V((0, -1, -0.07)))
        rod(m, [(0.34, 0.1, 0.78), (0.34, 0.07, 0.68), (0.34, 0.065, 0.46)], 0.008, "#9cacA8", 4, "gloss_water", r1=0.005)
        for x, y in ((-0.6, -0.55), (0.1, -0.58), (0.72, -0.5)):  # trodden paving, wet
            stone(m, rng, (x, y, 0.01), (0.3, 0.2, 0.05), R3(z=rng.uniform(-0.2, 0.2)), 0.6)
        for k in range(5):
            moss_pad(m, rng, (rng.uniform(-0.7, 0.8), rng.choice((-0.36, 0.36)), 0.52), rng.uniform(0.05, 0.08))
        pail(m, rng, (-0.95, -0.55, 0.0), axis=UP)
        sprout(m, rng, (0.75, 0.65, 0), 0.55, 4, "fern", "fern")
        sprout(m, rng, (-0.4, 0.6, 0), 0.6, 4, "fern", "fern")
        gf = [(-0.9, 0.3, 0), (0.95, 0.1, 0), (0.1, 0.9, 0)]
    grass_foot(m, rng, gf, 10, 0.2, (0.25, 0.48))
    return m


def curb(m, rng, r=0.78, rows=4, h=0.2, n=12, moss=0.5):
    """The round stone mouth of a well."""
    for j in range(rows):
        for i in range(n):
            a = (i + 0.5 * (j % 2)) * math.tau / n
            hh = h * rng.uniform(0.47, 0.53)
            stone(m, rng, flat(a) * r + UP * (h * (j + 0.5) - 0.04), (r * math.sin(math.pi / n) * 1.04, 0.14 + 0.03 * (j == rows - 1) + rng.uniform(-0.015, 0.015), hh), R3(z=a + math.pi / 2), moss * (0.6 if j < rows - 1 else 1), ch=0.03, ends=j == rows - 1)
    turn(m, (0, 0, -0.05), [(r, 0), (r, rows * h - 0.02)], C("#24241f"), "granite", 12)
    dark = lambda co: mulc(C("#26261f"), 0.3 + 0.9 * smooth01(co.z / (rows * h)))  # noqa: E731
    k = r - 0.13
    turn(m, (0, 0, rows * h - 0.1), [(k, 0), (k, -0.45), (0, -0.451)], lambda co: C("#101411") if co.z < rows * h - 0.5 else dark(co), "detail", 12)


@light()
def gen_yard_well(rng, v):
    """01 with a windlass and a slate cap that lets the rain in; 02 nailed shut, weighed down with stones; the rope still goes in, tight, with a bell on it."""
    m = M()
    curb(m, rng, rows=4 if v == 0 else 3)
    if v == 0:
        for sx in (-1, 1):
            board(m, rng, (sx * 0.95, 0, -0.1), (sx * 0.9, 0, 2.05), 0.14, 0.13, FRONT, BLACK, worn=0.1, segs=2)
        pole(m, rng, (-0.98, 0, 1.28), (0.98, 0, 1.28), 0.035, GREY, 7, 1, 0, 1)
        turn(m, (-0.55, 0, 1.28), [(0, 0), (0.1, 0), (0.1, 1.1), (0, 1.1)], tone(rng, OLD), "planks", 9, X, 0.8, 1.6)
        rod(m, [V((-0.2 + 0.035 * i / 8, math.cos(i * math.tau / 8) * 0.112, 1.28 + math.sin(i * math.tau / 8) * 0.112)) for i in range(57)], 0.014, CORD, 3)
        rod(m, [(0.98, 0, 1.28), (1.08, 0, 1.28), (1.1, 0.02, 1.02), (1.28, 0.02, 1.02)], 0.018, C(RUST), 5, "metal_rust")
        rod(m, [(0.05, -0.112, 1.28), (0.05, -0.11, 1.1), (0.05, -0.1, 1.02)], 0.013, CORD, 4)
        pail(m, rng, (0.05, -0.1, 0.6), 0.15, 0.25)
        for sy in (-1, 1):  # slate cap, a sagging ridge, three slates gone
            for j in range(3):
                for i in range(7):
                    if (sy, i, j) in ((-1, 4, 1), (-1, 5, 1), (-1, 5, 2), (1, 1, 2)):
                        continue
                    x = -1.02 + 0.34 * i + 0.17 * (j % 2) - 0.08
                    if x > 1.25:
                        continue
                    t0, t1 = 0.27 * j, 0.27 * j + 0.38
                    sag = -0.1 * (1 - (x / 1.15) ** 2)
                    slope = V((0, sy * 0.78, -0.62)).normalized()
                    a = V((x, 0, 2.38 + sag + 0.02)) + slope * t0
                    b = a + slope * (t1 - t0) + V((rng.uniform(-0.02, 0.02), 0, 0.035 + rng.uniform(0, 0.02)))
                    slab(m, rng, a, b, 0.33, 0.022, V((0, sy * 0.62, 0.78)), "slates", C(rng.choice(("#b8bcc0", "#a0a4a8", "#c4c4bc")), rng.uniform(0.8, 1.05)))
            for sx in (-1, 1):
                board(m, rng, (sx * 0.9, 0, 2.32), (sx * 0.9, sy * 0.72, 1.77), 0.08, 0.07, V((0, sy, 1)), BLACK)
        for sx in (-1, 1):
            board(m, rng, (sx * 0.9, 0, 2.0), (sx * 0.9, 0, 2.34), 0.1, 0.09, FRONT, BLACK)
        pole(m, rng, (-1.12, 0, 2.36), (1.12, 0, 2.36), 0.05, OLD, 6, 4, 0, 1, ("flat", "flat"))
        for k in range(6):
            moss_pad(m, rng, (rng.uniform(-1, 1), rng.uniform(-0.25, 0.25), 2.25), rng.uniform(0.06, 0.11))
        gf = [(math.cos(a) * 0.98, math.sin(a) * 0.98, 0) for a in (0.5, 1.6, 2.8, 3.6, 5.0, 5.8)]
    else:
        z = 0.61
        for k in range(8):
            y = -0.82 + 0.235 * k
            w = math.sqrt(max(0.1, 1 - (y / 1.02) ** 2)) * 0.98
            board(m, rng, (-w - rng.uniform(0, 0.12), y, z), (w + rng.uniform(0, 0.12), y + rng.uniform(-0.03, 0.03), z + rng.uniform(0, 0.02)), 0.2 if k != 4 else 0.12, 0.04, UP, rng.choice((OLD, GREY, PALE)))
        for x, r in ((-0.5, 0.12), (0.48, -0.16)):
            board(m, rng, (x - r, -0.92, z + 0.055), (x + r, 0.92, z + 0.055), 0.17, 0.045, UP, BLACK)
        for a, b in ((-0.75, 0.5), (0.8, -0.6)):  # crossed straps with big nails
            strap(m, rng, (a, -0.55, z + 0.09), (b, 0.6, z + 0.095), 0.06, UP)
        for x, y, k in ((-0.42, 0.1, 0.2), (-0.12, -0.42, 0.17), (0.5, 0.3, 0.21), (0.32, -0.32, 0.13), (-0.3, 0.52, 0.14)):
            loose(m, rng, (x, y, z + 0.08 + k * 0.6), (k * 1.25, k, k * 0.7), R3(z=rng.uniform(0, 6), x=rng.uniform(-0.1, 0.1)), 0.45)
        loose(m, rng, (-0.35, 0.12, z + 0.4), (0.18, 0.14, 0.09), R3(z=0.6), 0.5)
        p0, p1 = V((0.08, 0.02, z + 0.02)), V((1.62, -0.5, 0.42))  # the rope
        rod(m, [p0 - UP * 0.1, p0 + UP * 0.05, V((0.98, -0.28, z + 0.12)), p1], 0.018, CORD, 5, twist=True)
        pole(m, rng, (1.75, -0.54, -0.1), (1.6, -0.49, 0.62), 0.05, GREY, 6, 1, 0)
        lash(m, (1.63, -0.5, 0.42), UP, 0.055, 3)
        b = V((1.3, -0.392, 0.5))
        rod(m, [b + UP * 0.075, b + UP * 0.02], 0.007, CORD, 3)
        turn(m, b - UP * 0.1, [(0.0, 0.02), (0.05, 0.0), (0.065, 0.0), (0.042, 0.05), (0.036, 0.09), (0.0, 0.12)], C("#8c7c50"), "metal_rust", 9)
        for sx in (-1,):  # one post sawn off
            board(m, rng, (sx * 1.0, 0, -0.1), (sx * 0.98, 0, 0.85), 0.14, 0.13, FRONT, BLACK, jag=0.12)
        gf = [(math.cos(a) * 1.0, math.sin(a) * 1.0, 0) for a in (0.9, 1.6, 2.8, 3.6, 4.5, 5.6)] + [(1.7, -0.5, 0)]
        sprout(m, rng, (-0.95, -0.45, 0), 0.7, 5)
        creep(m, rng, [(-0.75, 0.6, 0.1), (-0.6, 0.7, 0.6), (0.1, 0.75, 0.68)], V((-0.3, 0.8, 0.6)), 6)
    grass_foot(m, rng, gf, 13, 0.18, (0.25, 0.5))
    return m


def slab(m, rng, a, b, w, t, up, mat, col, uv=0.9):
    """A thin flat piece (slate, tile, cut turf)."""
    a, b, up = V(a), V(b), V(up).normalized()
    d = (b - a).normalized()
    s = up.cross(d).normalized()
    n = d.cross(s)
    o = rng.uniform(0, 5)
    p = {(e, i, j): (b if e else a) + s * i * w / 2 * rng.uniform(0.92, 1.0) + n * j * t / 2 + d * rng.uniform(-0.015, 0.015) for e in (0, 1) for i in (-1, 1) for j in (-1, 1)}
    for ks, nn, k in ((((0, -1, 1), (0, 1, 1), (1, 1, 1), (1, -1, 1)), n, 1), (((0, -1, -1), (0, 1, -1), (1, 1, -1), (1, -1, -1)), -n, 0.5), (((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)), d, 0.6),
                      (((0, 1, -1), (0, 1, 1), (1, 1, 1), (1, 1, -1)), s, 0.7), (((0, -1, -1), (0, -1, 1), (1, -1, 1), (1, -1, -1)), -s, 0.7)):
        q = [p[x] for x in ks]
        if mat == "slates" and k == 1:
            cu, cv = int(o * 7) % 8, int(o * 13) % 10
            quad(m, q, mat, mulc(col, k), nn, [((cu + u) / 8, (cv + w_) / 10) for u, w_ in ((0.1, 0.9), (0.9, 0.9), (0.9, 0.15), (0.1, 0.15))])
            continue
        quad(m, q, mat, mulc(col, k), nn, [((x.x + x.y + o) / uv, (x.z + x.y * 0.4 + o) / uv) for x in q])


# ================================================================ wood

def billet(m, rng, at, r=None, ln=0.45, rad=0.11, arc=1.7, ends=(1, 1), side=True):
    """A split piece of firewood along Y, `at` = its middle, bark side up."""
    at, r = V(at), r or R3()
    ts = [math.pi / 2 - arc / 2 + arc * i / 3 for i in range(4)]
    sec = [V((math.cos(t), 0, math.sin(t))) * rad * rng.uniform(0.92, 1.08) for t in ts] + [V((rng.uniform(-0.2, 0.2) * rad, 0, 0))]
    c, bk, st = mulc(C("#cdbfa6"), rng.uniform(0.6, 1.05)), mulc(C("#8c857c"), rng.uniform(0.7, 1.1)), rng.randrange(5) * 0.2
    off = V((0, 0, -rad * 0.55))
    pt = lambda p, y: at + r @ (p + off + V((0, y, 0)))  # noqa: E731
    if side:
        for i in range(5):
            a, b = sec[i], sec[(i + 1) % 5]
            nn = r @ ((a + b) / 2 - V((0, 0, rad * 0.45)))
            bark = i < 3
            quad(m, [pt(a, -ln / 2), pt(b, -ln / 2), pt(b, ln / 2), pt(a, ln / 2)], "bark_oak" if bark else "planks", bk if bark else c, nn, [(st + i * 0.06, 0), (st + i * 0.06 + 0.06, 0), (st + i * 0.06 + 0.06, 0.3), (st + i * 0.06, 0.3)])
    for e, y in zip(ends, (-ln / 2, ln / 2)):
        if e:
            yy = y + rng.uniform(-0.02, 0.02)
            nn = r @ V((0, 1 if y > 0 else -1, 0))
            for i in range(3):
                q = [sec[4], sec[i], sec[i + 1]]
                quad(m, [pt(x, yy) for x in q], "wood_end", c, nn, [(0.5 + x.x / rad * 0.45, 0.5 + x.z / rad * 0.45) for x in q])


def axe(m, rng, at, r=None, k=1.0):
    """A felling axe: the edge bites at `at`, the handle goes along +Z -> +X side."""
    s, ir = M(), rust(rng, 1.1)
    plate(s, [(0.0, 0, -0.03), (0.0, 0, 0.13), (-0.06, 0, 0.1), (-0.19, 0, 0.09), (-0.19, 0, 0.01), (-0.06, 0, 0.0)], Y, 0.035, ir)
    limb(s, rng, [V((-0.15, 0, -0.03)), V((-0.15, 0, 0.12)), V((-0.17, 0, 0.45)), V((-0.13, 0, 0.8))], 0.02, 0.022, "planks", C(PALE), 6)
    into(m, s, at, r or R3(), k)


def log_block(m, rng, at, r=0.32, h=0.5, tint="#a8a098"):
    f = tone(rng, tint)
    at = V(at)
    pts = [at - UP * 0.08, at + UP * 0.1, at + UP * h * 0.6, at + UP * h]
    tube(m, pts, [r * 1.2, r * 1.06, r, r], "bark_oak", sides=13, tex_w=0.9, tex_h=1.2, colfn=lambda t, th, co: mulc(f(co), 0.95), rfn=lambda i, th: 1 + 0.06 * math.sin(th * 3 + 1) + 0.03 * math.sin(th * 7), cap1="flat", cap_mat="wood_end")


@light()
def gen_yard_chop(rng, v):
    """The chopping block, the axe left in it, the wood half done."""
    m = M()
    log_block(m, rng, (0, 0, 0), 0.33, 0.52)
    axe(m, rng, (-0.04, -0.02, 0.5), R3(z=-0.6) @ R3(y=1.2), 1.1)
    for k in range(3):  # cuts in the block
        a = rng.uniform(0, 3)
        p = V((rng.uniform(-0.12, 0.12), rng.uniform(-0.15, 0.15), 0.535))
        quad(m, [p - flat(a) * 0.08, p + flat(a + 1.5) * 0.007, p + flat(a) * 0.08, p - flat(a + 1.5) * 0.007], "detail", C("#2c241c"), UP)
    for k in range(9):
        a = rng.uniform(-0.6, 3.4) if k < 6 else rng.uniform(3.6, 5.4)
        d = rng.uniform(0.55, 1.05)
        billet(m, rng, flat(a) * d + UP * 0.07, R3(z=rng.uniform(0, 6)) @ R3(y=rng.choice((0.0, 2.0, 2.1, -2.0))), rng.uniform(0.38, 0.46), 0.11)
    for a in (0.55, 0.75):
        billet(m, rng, flat(a) * 0.72 + UP * 0.2, R3(z=a + 0.9), 0.42, 0.11)
    log_block(m, rng, (-0.72, 0.42, 0), 0.15, 0.4)
    log_block(m, rng, (-1.0, 0.1, 0), 0.13, 0.36)
    for _ in range(16):  # chips
        p = flat(rng.uniform(0, 6.3)) * rng.uniform(0.4, 0.95) + UP * 0.015
        a, s = rng.uniform(0, 6), rng.uniform(0.02, 0.045)
        quad(m, [p + flat(a) * s * 1.6, p + flat(a + 1.7) * s, p + flat(a + 3.3) * s + UP * 0.02], "planks", C("#d8cab0", rng.uniform(0.7, 1.0)), UP)
    pole(m, rng, (0.48, 0.52, 0), (0.42, 0.62, 0.35), 0.02, GREY, 5, 1, 0)
    grass_foot(m, rng, [(-0.35, 0.2, 0), (0.3, 0.3, 0), (-0.8, 0.3, 0), (0.7, -0.4, 0)], 8, 0.18, (0.22, 0.4))
    return m


@light()
def gen_yard_woodpile(rng, v):
    """01 stacked between stakes under boards and stones, 02 a round stack like a beehive, one side slid out."""
    m = M()
    if v == 0:
        z, W_ = 0.09, 1.12
        for sy in (-0.12, 0.14):
            pole(m, rng, (-1.2, sy, 0.03), (1.2, sy, 0.03), 0.045, BLACK, 5, 1, 0)
        prof = lambda x: 1.22 - 0.36 * smooth01((x - 0.35) / 0.7)  # noqa: E731
        j = 0
        while z < 1.3:
            x = -W_ + rng.uniform(0, 0.05) + 0.05 * (j % 2)
            while x < W_ - 0.05:
                rad = rng.uniform(0.075, 0.115)
                if z + rad < prof(x):
                    top = z + rad * 2.4 > prof(x) or x < -W_ + 0.1 or x > W_ - 0.24
                    if rng.random() < 0.3:
                        p = V((x + rad * 0.8, rng.uniform(-0.03, 0.03), z + rad * 0.72))
                        pole(m, rng, p - Y * 0.26, p + Y * 0.26, rad * 0.78, "#b8a890", 7, 1, 0, 1, ("flat", "flat"))
                    else:
                        billet(m, rng, (x + rad * 0.85, rng.uniform(-0.03, 0.03), z + rad * 0.65), R3(y=rng.uniform(-0.3, 0.3) + (math.pi if (j + int(x * 9)) % 2 else 0)), 0.5, rad * 1.18, 1.9, side=top or rng.random() < 0.3)
                x += rad * 1.75
            z += 0.15
            j += 1
        for y in (-0.12, 0.12):
            quad(m, [(-W_, y, 0.05), (W_, y, 0.05), (W_, y, 0.8), (-W_, y, 1.12)], "detail", C("#17140f"), V((0, y, 0)))
        for x in (-1.22, 1.2):
            for y in (-0.16, 0.17):
                pole(m, rng, (x, y, -0.1), (x * (1.04 if x < 0 else 1.1), y, 1.45 if x < 0 else 1.2), 0.04, OLD, 6)
        for k in range(2):  # boards against the rain, stones against the wind
            y = -0.2 + 0.36 * k
            board(m, rng, (-1.42, y, 1.34 + 0.04 * k), (0.9 + 0.2 * k, y + 0.03, 1.2 + 0.04 * k), 0.36, 0.035, V((0, -0.12, 1)), rng.choice((OLD, GREY)), bow=-0.06, segs=4)
        for x, y in ((-0.9, -0.1), (-0.1, 0.12), (0.55, -0.15)):
            loose(m, rng, (x, y, 1.43 - 0.065 * (x + 1)), (0.13, 0.11, 0.07), R3(z=x * 3), 0.6)
        for k in range(4):
            moss_pad(m, rng, (rng.uniform(-1.2, 0.6), rng.uniform(-0.25, 0.25), 1.34 - 0.04 * k), rng.uniform(0.05, 0.09))
        for k in range(4):
            billet(m, rng, (0.55 + 0.25 * k, -0.62 + 0.1 * (k % 2), 0.07), R3(z=0.5 + k) @ R3(y=2.0 * (k % 2)), 0.45, 0.11)
        web(m, (1.08, -0.33, 0.95), V((1, 0, 0.1)), V((0.1, 0, 1)), 0.34)
        gf = [(-1.2, -0.3, 0), (1.2, -0.3, 0), (0, -0.35, 0), (0.6, 0.35, 0)]
    else:
        R_, rows, dz = 0.92, 10, 0.12
        slid = lambda a, z: abs((a + 0.75 + math.pi) % math.tau - math.pi) < 0.62 - 0.12 * abs(z - 0.9) and z > 0.42  # noqa: E731
        for j in range(rows):
            z = 0.07 + dz * j
            r = R_ - 0.018 * j * j / rows * 1.6
            n = int(r * math.tau / 0.195)
            for i in range(n):
                a = (i + 0.5 * (j % 2) + rng.uniform(-0.1, 0.1)) * math.tau / n
                if slid(a, z):
                    continue
                billet(m, rng, flat(a) * (r - 0.2 + rng.uniform(-0.03, 0.03)) + UP * z, R3(z=a + math.pi / 2, y=0) @ R3(y=(math.pi if (i + j) % 2 else 0) + rng.uniform(-0.2, 0.2)), 0.42, 0.132, 1.75, ends=(1, 0), side=j == rows - 1 or slid(a + 0.25, z) or slid(a - 0.25, z) or slid(a, z + dz) or slid(a, z - dz))
        turn(m, (0, 0, 0), [(R_ - 0.38, 0), (R_ - 0.42, 1.25)], C("#1c1812"), "detail", 14)
        for i in range(24):
            for j in range(9):
                a, b, z0, z1 = i * math.tau / 24, (i + 1) * math.tau / 24, 0.14 * j, 0.14 * (j + 1)
                if not (slid((a + b) / 2, z0 + 0.03) or slid((a + b) / 2, z1 - 0.03)):
                    k0, k1 = R_ - 0.1 - 0.1 * z0, R_ - 0.1 - 0.1 * z1
                    quad(m, [flat(a) * k0 + UP * z0, flat(b) * k0 + UP * z0, flat(b) * k1 + UP * z1, flat(a) * k1 + UP * z1], "detail", C("#241e17"), flat((a + b) / 2))
        for j, (r, z, sl, n) in enumerate(((0.72, 1.3, 0.42, 20), (0.44, 1.44, 0.46, 13), (0.17, 1.56, 0.5, 7))):  # the roof: bark side up, laid like slates
            for i in range(n):
                a = (i + 0.5 * (j % 2)) * math.tau / n
                if j == 0 and slid(a, 1.0):
                    continue
                billet(m, rng, flat(a) * r + UP * z, R3(z=a - math.pi / 2) @ R3(x=-sl), 0.46, 0.13, 2.0, ends=(0, 1))
        for k in range(13):
            a, d = -0.75 + rng.uniform(-0.6, 0.6), 0.85 + 0.75 * (k / 13)
            billet(m, rng, flat(a) * d + UP * max(0.07, 0.42 - 0.42 * (d - 0.7)) * (1 if k % 3 else 0.4), R3(z=rng.uniform(0, 6), x=rng.uniform(-0.3, 0.3)) @ R3(y=rng.choice((0, 2.1))), 0.44, 0.11)
        for k in range(6):
            a = rng.uniform(1, 5)
            moss_pad(m, rng, flat(a) * rng.uniform(0.2, 0.8) + UP * 1.42, rng.uniform(0.06, 0.1))
        creep(m, rng, [flat(2.6) * 0.95 + UP * 0.1, flat(2.75) * 0.92 + UP * 0.8, flat(2.9) * 0.7 + UP * 1.45], flat(2.7), 7, (0.28, 0.45))
        gf = [flat(a) * 1.0 for a in (0.8, 1.6, 2.5, 3.4, 4.3)]
    grass_foot(m, rng, gf, 9, 0.18, (0.25, 0.45))
    return m


@light()
def gen_yard_ladder(rng, v):
    """The orchard ladder: wide at the foot, narrow above, standing on its own third leg; a picking basket on a hook."""
    m = M()
    top = V((0, 0.0, 3.1))
    foot = lambda sx: V((sx * 0.52, -0.62, -0.05))  # noqa: E731
    P_ = lambda sx, t: foot(sx).lerp(top + V((sx * 0.1, 0, 0)), t)  # noqa: E731
    for sx in (-1, 1):
        pole(m, rng, foot(sx), P_(sx, 1.03), 0.036, OLD, 7, 4, 0.03)
    for k in range(9):
        t = 0.1 + 0.1 * k
        if k == 5:  # one rung has given way
            board(m, rng, P_(-1, t), P_(-1, t) + V((0.12, -0.02, -0.06)), 0.045, 0.028, UP, PALE, jag=0.05)
            continue
        a, b = P_(-1, t), P_(1, t + rng.uniform(-0.01, 0.01))
        e = (b - a).normalized() * 0.05
        board(m, rng, a - e, b + e, 0.05, 0.03, UP, rng.choice((GREY, PALE)), bow=-0.012)
    pole(m, rng, (0.1, 0.95, -0.05), (0.0, 0.03, 3.08), 0.033, GREY, 7, 4, 0.05)
    pole(m, rng, (-0.17, 0, 3.04), (0.17, 0, 3.04), 0.025, BLACK, 6, 1, 0, 1, ("flat", "flat"))
    p = P_(1, 0.52) + V((0.05, -0.06, 0))
    rod(m, [p, p + V((0.06, -0.05, 0.03)), p + V((0.08, -0.06, -0.12))], 0.01, C(RUST), 4, "metal_rust")
    basket(m, rng, p + V((0.08, -0.06, -0.58)), 0.17, 0.24, fill=("#5c6c40", "#687048", "#4c5c38"), handle=True)
    for q in ((0.35, -0.95), (0.7, -0.75), (-0.2, -0.85), (0.5, -1.15), (0.05, -1.0)):
        ball(m, (q[0], q[1], 0.03), 0.04, C(rng.choice(("#5c6c40", "#54462f", "#687048"))), squash=0.9, sub=1)
    creep(m, rng, [(0.1, 0.93, 0.05), (0.07, 0.75, 0.75), (0.05, 0.55, 1.4)], V((0.3, 0.6, 0.2)), 7, (0.22, 0.38), "hop", "ivy")
    grass_foot(m, rng, [(-0.52, -0.6, 0), (0.52, -0.6, 0), (0.1, 0.95, 0)], 9, 0.15, (0.28, 0.5))
    return m


@light()
def gen_yard_grindstone(rng, v):
    """The whetstone in its frame, a treadle worn by one foot, a sickle laid ready."""
    m = M()
    for sx in (-1, 1):
        for sy in (-1, 1):
            board(m, rng, (sx * 0.26, sy * 0.58, -0.06), (sx * 0.17, sy * 0.36, 0.74), 0.085, 0.075, FRONT, BLACK)
        board(m, rng, (sx * 0.17, -0.62, 0.74), (sx * 0.17, 0.72, 0.74), 0.085, 0.08, UP, OLD, worn=0.1)
    for y in (-0.48, 0.48):
        board(m, rng, (-0.24, y * 1.12, 0.24), (0.24, y * 1.12, 0.24), 0.07, 0.05, UP, OLD)
    f = stonecol(rng, 0.15, "#d8d0c0")
    turn(m, (-0.07, 0, 0.8), [(0, 0), (0.39, 0), (0.405, 0.03), (0.4, 0.07), (0.405, 0.11), (0.39, 0.14), (0, 0.14)], lambda co: f(co, UP * 0.2), "granite", 20, X, 0.8, 0.8, 0.025, 5)
    pole(m, rng, (-0.3, 0, 0.8), (0.3, 0, 0.8), 0.022, GREY, 6, 1, 0, 1, col=rust(rng))
    rod(m, [(0.3, 0, 0.8), (0.33, 0, 0.8), (0.34, -0.17, 0.72), (0.4, -0.17, 0.72)], 0.014, C(RUST), 5, "metal_rust")
    rod(m, [(0.36, -0.17, 0.72), (0.34, -0.2, 0.12)], 0.012, C(RUST), 4, "metal_rust")
    board(m, rng, (0.34, -0.55, 0.05), (0.32, 0.4, 0.13), 0.12, 0.03, UP, PALE, bow=-0.03)
    board(m, rng, (-0.27, 0.68, 0.8), (0.27, 0.68, 0.8), 0.24, 0.04, UP, PALE, bow=-0.02)  # seat
    turn(m, (0, 0.0, 0.33), [(0.0, 0), (0.12, 0.0), (0.15, 0.1), (0.13, 0.1), (0.1, 0.03), (0, 0.03)], tone(rng, GREY), "planks", 10)
    sickle(m, rng, (-0.18, -0.52, 0.795), R3(z=0.3) @ R3(x=-math.pi / 2))
    pole(m, rng, (-0.17, -0.3, 0.76), (-0.16, -0.22, 1.32), 0.016, GREY, 5, 1, 0)
    turn(m, (-0.05, -0.16, 1.24), [(0.0, -0.09), (0.05, 0.0), (0.056, 0.13), (0.048, 0.13), (0, 0.07)], C("#7c766c"), "metal_rust", 8)
    rod(m, [(-0.16, -0.22, 1.32), (-0.1, -0.18, 1.33), (-0.05, -0.16, 1.24)], 0.008, C(RUST), 4, "metal_rust")
    grass_foot(m, rng, [(-0.25, -0.55, 0), (0.25, 0.55, 0), (-0.25, 0.5, 0)], 7, 0.15, (0.22, 0.42))
    return m


@light()
def gen_yard_scythes(rng, v):
    """Seven scythes hung on one beam, all the blades to the same side. The third peg is empty."""
    m = M()
    for x in (-1.35, 1.35):
        pole(m, rng, (x, 0.05, -0.15), (x * 1.01, 0.05, 2.25), 0.085, OLD, 8, 4, 0.05)
        pole(m, rng, (x, 0.75, -0.05), (x, 0.08, 1.35), 0.045, GREY, 6)
    pole(m, rng, (-1.62, 0.02, 2.02), (1.62, 0.02, 2.06), 0.065, BLACK, 7, 4, 0.05, 0.95, ("flat", "flat"))
    for x in (-1.35, 1.35):
        lash(m, (x, 0.04, 2.04), V((0.5, 0, 1)), 0.11, 3, 0.018)
    for k in range(7):
        x = -1.08 + 0.36 * k
        pole(m, rng, (x, 0.02, 2.02), (x, -0.15, 2.08), 0.016, GREY, 5, 1, 0, 1)
        if k != 2:  # hung by the blade's heel, handles down
            tool(m, rng, "scythe", (x, -0.12, 2.07), R3(z=rng.uniform(-0.1, 0.1) - 0.15, x=rng.uniform(0.0, 0.05)) @ R3(x=math.pi) @ R3(z=math.pi / 2), 0.98, rng.choice((OLD, GREY, PALE)))
    sprout(m, rng, (-0.35, 0.15, 0), 0.6, 4)
    grass_foot(m, rng, [(-1.35, 0, 0), (1.35, 0, 0), (-0.6, 0, 0), (0.5, 0, 0), (1.35, 0.7, 0)], 13, 0.2, (0.28, 0.5))
    return m


SETS += [("yard_cart", gen_yard_cart, 3), ("yard_plough", gen_yard_plough, 2), ("yard_harrow", gen_yard_harrow, 1), ("yard_roller", gen_yard_roller, 1), ("yard_tools", gen_yard_tools, 4), ("yard_barrow", gen_yard_barrow, 2),
         ("yard_trough", gen_yard_trough, 2), ("yard_well", gen_yard_well, 2), ("yard_chop", gen_yard_chop, 1), ("yard_woodpile", gen_yard_woodpile, 2), ("yard_ladder", gen_yard_ladder, 1),
         ("yard_grindstone", gen_yard_grindstone, 1), ("yard_scythes", gen_yard_scythes, 1)]


# ================================================================ sacks, baskets, barrels, crates

@light()
def gen_yard_sacks(rng, v):
    """01 a heap under a wet cloth, 02 a row that has burst and sprouted, 03 empty ones folded on a pallet, and on top a hood with two burnt holes."""
    m = M()
    if v == 0:
        for x, y, z, a in ((-0.42, 0.18, 0, 1.45), (0.02, 0.2, 0, 1.62), (0.46, 0.16, 0, 1.5), (-0.2, 0.16, 0.36, 1.6), (0.26, 0.2, 0.36, 1.4)):
            sack_(m, rng, (x, y - 0.28, z), 1.0, lie=a)
        sack_(m, rng, (-0.85, -0.05, 0), 0.95, patch="#7c8890")
        sack_(m, rng, (0.92, -0.18, 0), 0.9)
        g = [[V((-0.52 + 0.21 * i, 0.66 - 0.17 * j, 0.86 - 1.3 * (0.0 + abs(-0.52 + 0.21 * i - 0.03)) ** 2.4 - 0.45 * smooth01((j - 3) / 3) * 0.5 - (0.35 if j == 0 else 0) + 0.03 * math.sin(i * 2.2 + j))) for i in range(6)] for j in range(6)]
        drape(m, rng, g, "#76746e", out=lambda q: UP + FRONT * 0.3)
        gf = [(-0.9, 0.1, 0), (0.95, 0, 0), (0, 0.6, 0), (0.3, -0.4, 0)]
    elif v == 1:
        for k in range(2):
            board(m, rng, (-1.05, 0.3, 0.2 + 0.3 * k), (1.05, 0.34, 0.2 + 0.3 * k), 0.26, 0.03, FRONT, OLD, bow=0.02)
        for x in (-0.95, 0.95):
            pole(m, rng, (x, 0.38, -0.1), (x * 1.03, 0.4, 0.8), 0.045, BLACK, 6)
        sack_(m, rng, (-0.68, 0.05, 0), 1.08, patch="#6c7078")
        sack_(m, rng, (-0.16, 0.06, 0), 1.0, tied=False)
        for k in range(5):
            tuft(m, rng, (-0.16 + rng.uniform(-0.1, 0.1), 0.06 + rng.uniform(-0.08, 0.08), 0.42), rng.uniform(0.32, 0.45), 2)
        sack_(m, rng, (0.6, -0.05, -0.02), 1.05, lie=-1.2)
        mound(m, rng, (0.78, -0.66, 0), 0.36, 0.3, 0.12, "straw", "#a8a698", 10, 3)
        for k in range(8):  # the barley in it came up, green
            a = rng.uniform(0, 6.3)
            tuft(m, rng, V((0.78, -0.66, 0.05)) + flat(a) * rng.uniform(0, 0.28), rng.uniform(0.28, 0.42), 2)
        gf = [(-0.95, 0.3, 0), (0.95, 0.3, 0), (-0.4, -0.2, 0), (0.3, -0.3, 0)]
    else:
        for y in (-0.36, 0, 0.36):
            board(m, rng, (-0.62, y, 0.05), (0.62, y, 0.05), 0.1, 0.09, UP, BLACK)
        for k in range(6):
            board(m, rng, (-0.5 + 0.2 * k, -0.48, 0.115), (-0.5 + 0.2 * k, 0.48, 0.115), 0.17, 0.025, UP, OLD)
        for x, n in ((-0.28, 5), (0.3, 3)):  # folded
            for k in range(n):
                z, a = 0.13 + 0.055 * k, rng.uniform(-0.12, 0.12)
                hw, hd = 0.25 * rng.uniform(0.92, 1.05), 0.36 * rng.uniform(0.92, 1.05)
                rz = R3(z=a)
                q = lambda u, w, h: V((x, 0, z)) + rz @ V((u * hw, w * hd, h))  # noqa: E731, B023
                rim = [(-1, -1), (0, -1.03), (1, -1), (1.03, 0), (1, 1), (0, 1.03), (-1, 1), (-1.03, 0)]
                c = C(rng.choice(("#b0aca2", "#a09c90", "#b8b2a4")), rng.uniform(0.8, 1.05))
                for i in range(8):
                    a_, b_ = rim[i], rim[(i + 1) % 8]
                    quad(m, [q(*a_, 0), q(*b_, 0), q(*b_, 0.05), q(*a_, 0.05)], "sack", mulc(c, 0.75 if i % 3 else 0.6), rz @ V((a_[0] + b_[0], a_[1] + b_[1], 0)), [(i * 0.3, 0), (i * 0.3 + 0.3, 0), (i * 0.3 + 0.3, 0.07), (i * 0.3, 0.07)])
                    quad(m, [q(0, 0, 0.065), q(*a_, 0.05), q(*b_, 0.05)], "sack", c, UP, [(0.5, 0.5), (0.5 + a_[0] * 0.35, 0.5 + a_[1] * 0.5), (0.5 + b_[0] * 0.35, 0.5 + b_[1] * 0.5)])
        hood(m, rng, (-0.3, -0.2, 0.475), R3(z=0.35) @ R3(x=-1.25, y=0.12))
        rod(m, [(0.25, -0.2, 0.32), (0.34, -0.06, 0.34), (0.42, 0.08, 0.32), (0.3, 0.14, 0.33), (0.22, 0.0, 0.33)], 0.012, CORD, 4, twist=True)
        plate(m, [(0.7, -0.5, 0.03), (0.86, -0.42, 0.03), (0.8, -0.28, 0.05), (0.66, -0.34, 0.05)], UP, 0.014, tone(rng, PALE), "planks")
        pole(m, rng, (0.74, -0.33, 0.05), (0.62, -0.08, 0.1), 0.014, PALE, 5, 1, 0, 1, ("flat", "flat"))
        gf = [(-0.7, 0.2, 0), (0.7, 0.3, 0), (0.2, 0.55, 0)]
    grass_foot(m, rng, gf, 9, 0.18, (0.22, 0.45))
    return m


def hood(m, rng, at, r=None, k=1.0):
    """The sack hood of the Hexed, empty."""
    s = M()
    turn(s, (0, 0, 0), [(0.17, -0.02), (0.165, 0.1), (0.15, 0.22), (0.1, 0.31), (0.03, 0.34), (0, 0.335)], C("#b4aa96"), "sack", 12, UP, 0.5, 0.5, 0.3, 5, 0.42, smooth=True)
    turn(s, (0, 0, 0), [(0, 0.05), (0.16, 0.0), (0.17, -0.02)], C("#2a241c"), "detail", 12, UP, wob=0.3, seed=5, squash=0.42)
    for sx in (-1, 1):
        c = V((sx * 0.06, -0.077, 0.175 + 0.01 * sx))
        o = [c + V((math.cos(a) * 0.027, 0.006 * abs(math.cos(a)), math.sin(a) * 0.033)) * rng.uniform(0.65, 1.2) for a in [i * math.tau / 8 for i in range(8)]]
        for ring_, col, off in ((1.35, "#4c4030", 0.0), (1.0, "#0e0c0a", 0.003)):
            for i in range(8):
                quad(s, [c - Y * (off + 0.006), c + (o[i] - c) * ring_ - Y * off, c + (o[(i + 1) % 8] - c) * ring_ - Y * off], "detail", C(col), FRONT)
    into(m, s, at, r or R3(), k)


@light()
def gen_yard_baskets(rng, v):
    """01 bushel baskets stacked, one full of crab apples; 02 a back basket and an egg basket; 03 rotted through, turnips growing where they fell."""
    m = M()
    if v == 0:
        basket(m, rng, (-0.35, 0.1, 0), 0.32, 0.36)
        for k in range(3):
            basket(m, rng, (-0.35 + 0.012 * k, 0.1, 0.12 + 0.12 * k), 0.32, 0.36, axis=V((0.03 * k, 0.03, 1)))
        basket(m, rng, (0.4, 0.05, 0), 0.32, 0.34, fill=("#5c6c40", "#687048", "#4c5c38", "#584438"), piece=0.17)
        basket(m, rng, (0.1, -0.55, 0.23), 0.24, 0.3, axis=V((0.8, -0.55, -0.12)))
        for k in range(7):
            ball(m, V((0.42, -0.72, 0.035)) + flat(rng.uniform(-1.8, 1.2)) * rng.uniform(0.03, 0.35), 0.042, C(rng.choice(("#5c6c40", "#687048", "#54462f"))), squash=0.9, sub=1)
        gf = [(-0.6, 0.1, 0), (0.7, 0.2, 0), (0.0, 0.3, 0)]
    elif v == 1:
        turn(m, (0, 0.1, 0), [(0.17, 0), (0.24, 0.3), (0.31, 0.72), (0.33, 0.8), (0.3, 0.81), (0.27, 0.7), (0, 0.55)], C("#c8c4b8"), "wicker", 14, V((0.06, 0.1, 1)), 0.5, 0.42, 0.05, 2, 0.75)
        for sx in (-0.13, 0.13):  # carrying straps
            rod(m, [(sx, -0.1, 0.62), (sx * 1.2, -0.2, 0.5), (sx * 1.2, -0.21, 0.3), (sx, -0.08, 0.1)], 0.016, "#3c342e", 4)
        for k in range(9):  # faggots of kindling in it
            a = rng.uniform(0, 6.3)
            p = V((math.cos(a) * 0.17, 0.17 + math.sin(a) * 0.1, 0.55))
            pole(m, rng, p, p + V((math.cos(a) * 0.14 + 0.03, math.sin(a) * 0.1 + 0.05, rng.uniform(0.45, 0.75))), 0.016, rng.choice((GREY, BLACK, OLD)), 4, 2, 0.03, 0.6)
        basket(m, rng, (0.55, -0.28, 0), 0.2, 0.17, fill=("#8c8678", "#989284"), handle=True, piece=0.22)
        sickle(m, rng, (-0.4, -0.3, 0.05), R3(z=0.6) @ R3(x=-1.45))
        gf = [(-0.3, 0.2, 0), (0.3, 0.25, 0), (0.75, -0.2, 0)]
    else:
        k0 = len(m.faces)
        basket(m, rng, (-0.3, 0.12, 0.24), 0.34, 0.42, axis=V((-0.75, -0.6, 0.12)), depth=0.25)
        m.faces[k0:] = [f for f in m.faces[k0:] if not (f[3] == "wicker" and rng.random() < 0.13)]
        for k in range(9):
            a = rng.uniform(-0.6, 1.1)
            d = rng.uniform(0.15, 0.85)
            turnip(m, rng, V((-0.75, -0.3, 0.05)) + V((a * 0.9, -abs(d) * 0.6, 0)), rng.uniform(0.06, 0.09), 3)
        basket(m, rng, (0.5, 0.15, 0), 0.27, 0.2, depth=0.5)
        sprout(m, rng, (0.5, 0.15, 0.08), 0.5, 5)
        gf = [(-0.3, 0.45, 0), (0.7, 0.3, 0), (-0.6, 0, 0), (0.1, 0.0, 0)]
    grass_foot(m, rng, gf, 8, 0.15, (0.22, 0.42))
    return m


def cask(m, rng, at, r=0.32, h=0.85, axis=UP, tint=OLD, lid=True, water=None, n=14, lost=(), hoops=(0.12, 0.33, 0.67, 0.88)):
    """Coopered barrel, stave by stave; lid=False shows the inside, lost = staves missing."""
    at, ax = V(at), V(axis).normalized()
    q, f = ax.to_track_quat("Z", "Y").to_matrix(), tone(rng, tint)
    prof = ((0.84, 0), (0.95, 0.22), (1.0, 0.5), (0.95, 0.78), (0.85, 1.0))
    pt = lambda t, x, z: at + q @ V((math.cos(t) * r * x, math.sin(t) * r * x, z * h))  # noqa: E731
    for k in range(n):
        if k in lost:
            continue
        a, b, kk, st = k * math.tau / n, (k + 1) * math.tau / n, rng.uniform(0.75, 1.12), (k % 5) * 0.2
        o = q @ flat((a + b) / 2)
        nn = [q @ flat(a + 0.1), q @ flat(b - 0.1), q @ flat(b - 0.1), q @ flat(a + 0.1)]
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            p = [pt(a, r0, z0), pt(b, r0, z0), pt(b, r1, z1), pt(a, r1, z1)]
            quad(m, p, "planks", [mulc(f(x), kk) for x in p], o, [(st + 0.012, z0 * h / 1.6), (st + 0.188, z0 * h / 1.6), (st + 0.188, z1 * h / 1.6), (st + 0.012, z1 * h / 1.6)], nn)
            if lost or (not lid and z0 > 0.4):
                p = [pt(a, r0 - 0.08, z0), pt(b, r0 - 0.08, z0), pt(b, r1 - 0.08, z1), pt(a, r1 - 0.08, z1)]
                quad(m, p, "planks", [mulc(f(x), 0.4 * kk) for x in p], -o, [(st, 0), (st + 0.15, 0), (st + 0.15, 0.2), (st, 0.2)])
        p = [pt(a, 0.85, 1), pt(b, 0.85, 1), pt(b, 0.77, 1), pt(a, 0.77, 1)]
        quad(m, p, "planks", [f(x) for x in p], ax, [(st, 0), (st + 0.1, 0), (st + 0.1, 0.05), (st, 0.05)])
    for z, on in ((0.94 if lid else 0.9 if water else 0.06, 1), (0.02, -1)):
        if on < 0 and ax.z > 0.95:
            continue
        for k in range(n):
            p = [pt(0, 0, z), pt(k * math.tau / n, 0.8, z), pt((k + 1) * math.tau / n, 0.8, z)]
            loc = [q.transposed() @ (x - at) for x in p]
            wet = water and on > 0
            quad(m, p, "gloss_water" if wet else "planks", [C(water) if wet else mulc(f(x), 0.8 if lid or on < 0 else 0.35) for x in p], ax * on, [(x.x / 0.85 + 0.5, x.y / 1.6) for x in loc])
    for z in hoops:
        k = r * (0.845 + 0.155 * math.sin(math.pi * z) ** 0.8)
        turn(m, at, [(k + 0.003, z * h - 0.022), (k + 0.01, z * h), (k + 0.003, z * h + 0.022)], rust(rng), "metal_rust", n, axis)


@light()
def gen_yard_barrels(rng, v):
    """01 a rain butt that overflows, a dipper on its edge, a smaller cask; 02 cider cask on a cradle, another fallen to staves."""
    m = M()
    if v == 0:
        cask(m, rng, (-0.2, 0.1, 0.0), 0.38, 1.02, lid=False, water="#26302a")
        for k in range(5):
            p = V((-0.2, 0.1, 0.925)) + flat(rng.uniform(0, 6.3)) * rng.uniform(0.05, 0.24)
            o = [p + flat(a * 1.25) * rng.uniform(0.025, 0.05) for a in range(5)]
            for i in range(1, 4):
                quad(m, [o[0], o[i], o[i + 1]], "detail", mulc(leafc("deep", rng), 0.45), UP)
        turn(m, (-0.42, -0.24, 1.04), [(0, -0.07), (0.055, -0.05), (0.065, 0.02), (0.055, 0.02), (0, -0.03)], tone(rng, PALE), "planks", 8, V((0.2, 0.1, 1)))
        pole(m, rng, (-0.42, -0.24, 1.04), (-0.05, 0.12, 1.12), 0.012, PALE, 5, 2, 0.01, 1)
        cask(m, rng, (0.56, -0.1, 0), 0.25, 0.6, tint=GREY)
        stone(m, rng, (0.55, -0.08, 0.63), (0.13, 0.11, 0.05), R3(z=0.5), 0.7)
        for k in range(4):
            moss_pad(m, rng, V((-0.2, 0.1, 0.12 + 0.2 * k)) + flat(3.6 + 0.4 * k) * 0.36, 0.05)
        sprout(m, rng, (-0.65, 0.2, 0), 0.55, 4, "fern", "fern")
        gf = [(-0.5, -0.2, 0), (0.1, 0.4, 0), (0.8, 0, 0)]
    else:
        for y in (-0.3, 0.32):
            for sx in (-1, 1):
                pole(m, rng, (sx * 0.42, y, -0.05), (-sx * 0.3, y + 0.03, 0.62), 0.042, BLACK, 6, 1, 0)
        cask(m, rng, (0, -0.52, 0.72), 0.36, 1.05, Y)
        turn(m, (0, -0.53, 0.5), [(0.022, -0.14), (0.026, -0.02), (0.022, 0.0)], tone(rng, PALE), "planks", 6, Y)
        pole(m, rng, (0, -0.63, 0.46), (0, -0.63, 0.6), 0.014, PALE, 5, 1, 0, 1, ("flat", "flat"))
        pail(m, rng, (0.0, -0.68, 0), 0.13, 0.2, water="#4a3c2c")
        c = V((1.02, 0.1, 0))  # the one that gave up: a flower of staves in its hoops
        for k in range(12):
            a = k * math.tau / 12 + rng.uniform(-0.08, 0.08)
            if k in (2, 7):
                continue
            t = rng.uniform(0.45, 0.62)
            board(m, rng, c + flat(a) * 0.17 + UP * 0.02, c + flat(a) * (0.17 + t) + UP * rng.uniform(0.08, 0.4), 0.105, 0.02, UP - flat(a) * 0.5, rng.choice((OLD, GREY, BLACK)), bow=-0.05)
        for z, rr, tilt in ((0.12, 0.33, 0.12), (0.24, 0.36, -0.2)):
            turn(m, c + UP * z, [(rr, -0.02), (rr + 0.008, 0.02), (rr - 0.004, 0.02), (rr - 0.01, -0.02)], rust(rng), "metal_rust", 14, V((tilt, 0.1, 1)))
        turn(m, c + UP * 0.02, [(0.26, 0), (0.26, 0.03), (0, 0.03)], tone(rng, GREY), "planks", 12, UP, 0.85, 1.6)
        sprout(m, rng, c + UP * 0.05, 0.5, 4)
        gf = [(-0.45, 0.3, 0), (0.45, 0.35, 0), (1.5, 0.1, 0), (0.95, 0.6, 0), (-0.4, -0.35, 0)]
    grass_foot(m, rng, gf, 9, 0.16, (0.25, 0.45))
    return m


def cabbage(m, rng, at, r=0.12):
    """A tight small head with a few loose leaves."""
    at = V(at)
    c = mulc(leafc("cabbage", rng), 0.36)
    ball(m, at + UP * r * 0.7, r * 0.8, c, squash=0.9, sub=1)
    for k in range(4):
        a = k * 1.6 + rng.uniform(-0.3, 0.3)
        card(m, at + flat(a) * r * 0.25, (flat(a) + UP * 0.55).normalized(), flat(a + 1.57), r * 1.9, r * 2.0, "cabbage", mulc(leafc("cabbage", rng), rng.uniform(0.5, 0.7)), normal=UP + flat(a) * 0.4, segs=1)


@light()
def gen_yard_crates(rng, v):
    """01 apple boxes for a picker who is late, 02 a hen crate, open, some feathers, 03 cabbages packed and left, the bottom gone."""
    m = M()
    green = ("#5c6c40", "#687048", "#4c5c38", "#584438")
    if v == 0:
        crate_(m, rng, (-0.3, 0.1, 0), 0.62, 0.42, 0.3, 0.05)
        crate_(m, rng, (-0.27, 0.11, 0.31), 0.62, 0.42, 0.3, -0.07, fill=green, size=0.042)
        crate_(m, rng, (0.45, 0.0, 0), 0.62, 0.42, 0.3, 0.3, fill=green, size=0.042, lost=(2,))
        crate_(m, rng, (0.05, -0.58, 0.21), 0.56, 0.4, 0.28, 0.25, tilt=1.5, tint=GREY, lost=(8,))
        for k in range(6):
            ball(m, V((0.42, -0.62, 0.035)) + V((rng.uniform(-0.05, 0.35), rng.uniform(-0.25, 0.2), 0)), 0.042, C(rng.choice(green)), squash=0.9, sub=1)
        gf = [(-0.65, 0.1, 0), (0.8, 0.1, 0), (0, 0.35, 0)]
    elif v == 1:
        w, d, h = 0.95, 0.6, 0.48
        for z in (0.05, h):
            for sy in (-1, 1):
                board(m, rng, (-w / 2, sy * d / 2, z), (w / 2, sy * d / 2, z), 0.05, 0.04, UP, OLD)
            for sx in (-1, 1):
                board(m, rng, (sx * w / 2, -d / 2, z), (sx * w / 2, d / 2, z), 0.05, 0.04, UP, OLD)
        board(m, rng, (-w / 2, 0, 0.06), (w / 2, 0, 0.06), d, 0.02, UP, BLACK)
        for k in range(11):
            x = -w / 2 + w * k / 10
            for sy in (-1, 1):
                if (sy, k) != (-1, 7):
                    pole(m, rng, (x, sy * d / 2, 0.05), (x + rng.uniform(-0.01, 0.01), sy * d / 2, h), 0.013, GREY, 4, 1, 0, 1)
        for k in range(1, 6):
            y = -d / 2 + d * k / 6
            for sx in (-1, 1):
                pole(m, rng, (sx * w / 2, y, 0.05), (sx * w / 2, y, h), 0.013, GREY, 4, 1, 0, 1)
        for k in range(1, 9):
            x = -w / 2 + w * k / 9
            if k < 5:
                pole(m, rng, (x, -d / 2, h + 0.02), (x, d / 2, h + 0.02), 0.013, GREY, 4, 1, 0, 1)
        s = M()  # the lid stands open
        for sx in (0.0, 0.42):
            board(s, rng, (sx, -d / 2, 0), (sx, d / 2, 0), 0.05, 0.03, UP, PALE)
        for k in range(5):
            board(s, rng, (0.0, -d / 2 + 0.03 + 0.135 * k, 0.01), (0.42, -d / 2 + 0.03 + 0.135 * k, 0.01), 0.035, 0.018, UP, OLD)
        into(m, s, (w / 2, 0, h + 0.03), R3(y=-1.15))
        mound(m, rng, (0.0, 0.0, 0.07), 0.42, 0.26, 0.08, "straw", "#949a92", 10, 3)
        wisps(m, rng, lambda: (rng.uniform(-0.4, 0.4), rng.uniform(-0.25, 0.25), 0.12), 6, (0.15, 0.25))
        for e in ((0.1, -0.02), (0.17, 0.05)):  # two eggs, cold
            ball(m, (e[0], e[1], 0.17), 0.03, C("#a8a294"), squash=0.8, sub=1)
        for k in range(8):  # feathers, only outside
            p, a = V((0.25 + rng.uniform(-0.5, 0.6), -0.55 + rng.uniform(-0.25, 0.15), 0.02)), rng.uniform(0, 6)
            quad(m, [p - flat(a) * 0.07, p + flat(a + 1.57) * 0.017, p + flat(a) * 0.06 + UP * 0.03, p - flat(a + 1.57) * 0.017], "detail", C(rng.choice(("#a8a49c", "#5c544c", "#8c8880"))), UP)
        gf = [(-0.5, 0.2, 0), (0.55, 0.2, 0), (0, 0.4, 0)]
    else:
        crate_(m, rng, (-0.25, 0.05, 0), 0.7, 0.52, 0.34, 0.08, slats=2, gap=0.8)
        for i in range(3):
            for j in range(2):
                cabbage(m, rng, (-0.45 + 0.21 * i, -0.08 + 0.25 * j, 0.24), 0.13)
        crate_(m, rng, (0.55, 0.12, 0.14), 0.62, 0.46, 0.3, -0.35, tilt=0.42, slats=2, gap=0.8, tint=GREY, floor=False, lost=(4,))
        for p in ((0.42, -0.42, 0), (0.75, -0.3, 0), (0.15, -0.55, 0), (0.95, -0.02, 0)):
            cabbage(m, rng, p, rng.uniform(0.11, 0.15))
        sprout(m, rng, (0.55, 0.15, 0), 0.6, 4)
        board(m, rng, (-0.65, -0.5, 0.02), (-0.1, -0.62, 0.025), 0.12, 0.018, UP, OLD)
        gf = [(-0.6, 0.2, 0), (0.9, 0.3, 0), (0.1, 0.4, 0)]
    grass_foot(m, rng, gf, 9, 0.16, (0.22, 0.42))
    return m


# ================================================================ the wash

def garment(m, rng, at, w=0.5, h=0.8, tint="#a8a49c", sleeves="down", flare=0.35, ln=0.5, blow=0.16, neck=True, skip=None):
    """A shirt or gown pegged by its shoulders; sleeves "down", "wide" (pegged out along the line) or None. `at` = middle of the collar."""
    at, ph = V(at), rng.uniform(0, 6)
    nx, ny = 6, 7

    def pt(i, j):
        u, t = i / nx * 2 - 1, j / ny
        x = u * w / 2 * (1 + flare * t) + blow * t * t * h
        y = 0.05 * math.sin(u * 5 + ph + t * 2) * t + 0.07 * math.sin(t * 3 + ph) * t - 0.02
        return at + V((x, y, -h * t * (1 - 0.06 * t) - 0.035 * (abs(u) ** 2) * (1 - t) - (0.05 * (1 - abs(u) * 2.2) if neck and j == 0 and abs(u) < 0.4 else 0) + 0.03 * math.sin(u * 7 + ph) * (j == ny)))
    drape(m, rng, [[pt(i, j) for i in range(nx + 1)] for j in range(ny + 1)], tint, skip=skip or (lambda i, j: j == ny - 1 and i == 2))
    for sx in (-1, 1) if sleeves else ():
        a = pt(0 if sx < 0 else nx, 0)
        d = V((sx * 0.98, 0, 0.02)) if sleeves == "wide" else V((sx * 0.2 + 0.18, 0.05, -0.95))
        d.normalize()
        o = V((0, 0, -1)) if sleeves == "wide" else V((-sx, 0, -0.15))
        g = []
        for j in range(5):
            t = j / 4
            ww = 0.19 * (1 - 0.3 * t)
            c = a + d * ln * t + V((0, 0.03 * math.sin(t * 4 + ph + sx), -0.05 * math.sin(math.pi * t) * (sleeves == "wide")))
            g.append([c + o * ww * k / 2 + V((0, 0.035 * math.sin(k * 2 + j + ph), 0)) for k in range(3)])
        drape(m, rng, g, tint)


def peg(m, rng, at):
    board(m, rng, V(at) - UP * 0.05, V(at) + UP * 0.05, 0.022, 0.02, FRONT, PALE)


@light()
def gen_yard_laundry(rng, v):
    """01 a sheet, a shirt, an apron, small stockings; the sheet has slipped into the mud. 02 a whole family pegged out by the wrists."""
    m = M()
    if v == 0:
        x0, x1, z = -1.75, 1.75, 2.0
        for x in (x0, x1):
            pole(m, rng, (x, 0, -0.15), (x * 1.03, 0.02, z + 0.12), 0.055, OLD, 7, 4, 0.05)
            pole(m, rng, (x * 1.02, 0.02, z - 0.1), (x * 1.02 + 0.12, 0.12, z + 0.14), 0.03, OLD, 5, 1, 0)
        line = slack(m, (x0, 0.02, z), (x1, 0.02, z), 0.2, 0.01, CORD, 10, 3)
        at = lambda x: point_on(line, (x - x0) / (x1 - x0))[0]  # noqa: E731
        pole(m, rng, (0.12, -0.45, -0.05), (0.02, 0.0, 1.92), 0.028, GREY, 5, 3, 0.04)
        g = []
        for j in range(8):  # the sheet: held by one corner and the middle, the rest trails
            t = j / 7
            g.append([V((-1.5 + 1.25 * u + 0.12 * t * t, 0.06 * math.sin(u * 7 + t * 2) * (0.3 + t) - 0.35 * max(0, u * -1 + 0.35) * t, 0)) + UP * max(0.03, (at(-1.5 + 1.25 * u).z - (0.75 * max(0, 0.42 - u) ** 1.2 * 2.2)) - 1.55 * t) - Y * 0.5 * max(0, 1.55 * t - at(-1.5).z + 0.75 * max(0, 0.42 - u) ** 1.2 * 2.2) for u in [i / 8 for i in range(9)]])
        drape(m, rng, g, "#aaa8a2", foot=0.7)
        garment(m, rng, at(0.42) - UP * 0.01, 0.52, 0.78, "#8c98a0")
        g = [[at(0.95 + 0.4 * i / 4) + V((0.05 * j / 5 * j / 5 * 2, 0.04 * math.sin(i * 2 + j * 0.7) * j / 5, -0.62 * j / 5)) for i in range(5)] for j in range(6)]
        drape(m, rng, g, "#6c6e74")
        for x in (1.44, 1.58):  # stockings, a child's
            p = at(x)
            drape(m, rng, [[p + V((0.055 * (k - 0.5) + (0.07 if j == 4 else 0.02 * j / 4), 0.01 * j, -0.085 * j)) for k in (0, 1)] for j in range(5)], "#a09c94")
        for x in (-0.95, -0.3, 0.22, 0.62, 0.96, 1.34, 1.45, 1.6):
            peg(m, rng, at(x))
        basket(m, rng, (0.75, -0.65, 0), 0.3, 0.24, handle=False)
        ball(m, (0.75, -0.65, 0.2), 0.2, C("#8c8a84"), "homespun", 0.5, 1)
        gf = [(x0, 0, 0), (x1, 0, 0), (0.1, -0.4, 0), (0.6, -0.4, 0)]
    else:
        x0, x1, z = -2.1, 2.1, 2.15
        for x in (x0, x1):
            pole(m, rng, (x, 0, -0.15), (x * 1.04, 0, z + 0.1), 0.06, BLACK, 7, 4, 0.05)
            pole(m, rng, (x * 1.18, 0.0, -0.05), (x * 1.03, 0, z - 0.3), 0.035, GREY, 5, 2, 0.03)
        line = slack(m, (x0, 0, z), (x1, 0, z), 0.1, 0.012, CORD, 12, 3)
        at = lambda x: point_on(line, (x - x0) / (x1 - x0))[0]  # noqa: E731
        for x, w, h, ln, tint, fl in ((-1.3, 0.5, 1.12, 0.42, "#8a8c8c", 0.25), (0.08, 0.42, 1.35, 0.4, "#a4a098", 0.75), (1.22, 0.3, 0.68, 0.26, "#a8a49a", 0.6)):
            garment(m, rng, at(x) - UP * 0.015, w, h, tint, "wide", fl, ln, 0.12)
            for sx in (-1, 1):
                peg(m, rng, at(x + sx * (w / 2 + ln - 0.03)))
                peg(m, rng, at(x + sx * w * 0.4))
        # and one more place, with the pegs already on it
        for x in (1.72, 1.92):
            peg(m, rng, at(x))
        gf = [(x0, 0, 0), (x1, 0, 0), (-0.8, 0, 0), (0.6, 0.1, 0), (1.3, 0, 0)]
    grass_foot(m, rng, gf, 11, 0.2, (0.28, 0.5))
    return m


# ================================================================ bees, bread, butter

def skep(m, rng, at, r=0.24, h=0.42, tint="#8e908a", door=0.0):
    """Beehive of coiled straw rope."""
    at, c, sd = V(at), C(tint, rng.uniform(0.85, 1.08)), rng.uniform(0, 40)
    prof, n = [], 7
    for k in range(n):
        t = k / n
        q = r * (1 - t ** 2.6) ** 0.55
        prof += [(q * 0.95, h * t + 0.004), (q * 1.03, h * (t + 0.5 / n))]
    turn(m, at, prof + [(0.03, h * 0.985), (0.0, h)], lambda co: mulc(c, (0.7 + 0.35 * smooth01((co.z - at.z) / h * 1.4)) * (0.95 + 0.4 * nz(co, 6, sd))), "straw", 13, UP, 0.5, 0.5)
    d = R3(z=door) @ FRONT
    s = d.cross(UP)
    p = at + d * r * 1.02 + UP * 0.055
    for i in range(6):
        a, b = math.pi * i / 6, math.pi * (i + 1) / 6
        quad(m, [p, p + (s * math.cos(a) + UP * math.sin(a) - d * 0.12 * math.sin(a)) * 0.05, p + (s * math.cos(b) + UP * math.sin(b) - d * 0.12 * math.sin(b)) * 0.05], "detail", C("#0e0c0a"), d)


@light()
def gen_yard_skeps(rng, v):
    """01 three on a bench under a lean roof, 02 one alone, a black ribbon round it: somebody told the bees."""
    m = M()
    if v == 0:
        for x in (-1.05, 1.05):
            pole(m, rng, (x, 0.28, -0.1), (x * 1.02, 0.3, 1.62), 0.055, OLD, 7)
            pole(m, rng, (x, -0.28, -0.1), (x, -0.3, 1.32), 0.05, OLD, 7)
            board(m, rng, (x, -0.34, 0.52), (x, 0.36, 0.52), 0.09, 0.07, UP, BLACK)
            board(m, rng, (x, -0.36, 1.35), (x, 0.45, 1.67), 0.08, 0.06, UP, BLACK)
        for y in (-0.17, 0.14):
            board(m, rng, (-1.18, y, 0.58), (1.18, y, 0.58), 0.3, 0.045, UP, OLD, bow=-0.03)
        for x, r, h in ((-0.68, 0.25, 0.45), (0.02, 0.27, 0.5), (0.7, 0.24, 0.42)):
            skep(m, rng, (x, -0.1, 0.58), r, h, door=rng.uniform(-0.2, 0.2))
        for k in range(8):  # roof boards run down the slope
            if k != 5:
                x = -1.13 + 0.32 * k
                board(m, rng, (x, 0.55, 1.75), (x + rng.uniform(-0.03, 0.03), -0.24 + rng.uniform(-0.05, 0.05), 1.44), 0.29, 0.028, V((0, -0.36, 1)), rng.choice((OLD, GREY, OLD)), bow=-0.02)
        for k in range(6):
            t = rng.random()
            moss_pad(m, rng, (rng.uniform(-1.05, 0.2), 0.55 - 0.75 * t, 1.76 - 0.29 * t), rng.uniform(0.07, 0.12))
        creep(m, rng, [(1.08, -0.32, 0.1), (1.1, -0.34, 0.8), (1.0, -0.4, 1.35)], FRONT, 6, (0.24, 0.4), "hop", "ivy")
        sprout(m, rng, (-0.4, 0.1, 0), 0.5, 4, "clover", "plant")
        sprout(m, rng, (0.4, 0.1, 0), 0.5, 4, "clover", "plant")
        gf = [(-1.05, 0, 0), (1.05, 0, 0), (0, 0.2, 0), (-0.5, 0.2, 0)]
    else:
        log_block(m, rng, (0, 0, 0), 0.26, 0.5)
        turn(m, (0, 0, 0.51), [(0, -0.01), (0.34, 0), (0.34, 0.035), (0, 0.036)], tone(rng, GREY), "planks", 12, UP, 1.0, 1.6)
        skep(m, rng, (0, 0, 0.54), 0.27, 0.5)
        c = C("#1c1a1c")  # crape
        n = 14
        ringp = [[flat(i * math.tau / n) * (0.272 - 0.004 * j) + UP * (0.72 + 0.05 * j + 0.012 * math.sin(i * 1.8)) for i in range(n + 1)] for j in range(2)]
        for i in range(n):
            quad(m, [ringp[0][i], ringp[0][i + 1], ringp[1][i + 1], ringp[1][i]], "detail", c, flat((i + 0.5) * math.tau / n))
        for a, ln in ((-1.2, 0.42), (-1.05, 0.34)):
            ribbon(m, rng, flat(a) * 0.29 + UP * 0.765, ln, 0.06, "#1c1a1c", 1.6)
        ball(m, flat(-1.13) * 0.285 + UP * 0.745, 0.04, c, sub=1)
        turn(m, (0, 0, 0.99), [(0.2, -0.06), (0.09, 0.08), (0.035, 0.17), (0.06, 0.27), (0.0, 0.22)], C("#8c8c80"), "thatch", 10, UP, 0.5, 0.5, 0.15, 3)  # straw hackle
        rod(m, [flat(a * 0.9) * 0.042 + UP * (1.155 + 0.004 * a) for a in range(9)], 0.012, CORD, 3)
        turn(m, (0.47, -0.42, 0.0), [(0.06, 0), (0.12, 0.035), (0.11, 0.035), (0.05, 0.01), (0, 0.01)], C("#8c8a80"), "detail", 10)  # a dish set out for them
        for a in (1.2, 2.6, 4.2):
            loose(m, rng, flat(a) * 0.45 + UP * 0.05, (0.12, 0.1, 0.08), R3(z=a), 0.6)
        sprout(m, rng, (-0.38, 0.2, 0), 0.45, 4, "clover", "plant")
        gf = [flat(a) * 0.4 for a in (0.4, 1.9, 3.3, 5.6)]
    grass_foot(m, rng, gf, 9, 0.14, (0.22, 0.42))
    return m


@light()
def gen_yard_oven(rng, v):
    """The bread oven: a clay dome on fieldstone. The bread was never taken in; the ashes are still warm."""
    m = M()
    dk = 0.62
    for j in range(3):  # footing
        z = 0.1 + 0.205 * j
        n = 13
        for i in range(n):
            a = (i + 0.5 * (j % 2)) * math.tau / n
            stone(m, rng, flat(a) * 0.86 + UP * z + V((0, 0.12, 0)), (0.215, 0.16, 0.098), R3(z=a + math.pi / 2), 0.45, ends=j == 2, two=True)
    turn(m, (0, 0.12, 0), [(0.86, 0), (0.86, dk - 0.03), (0, dk - 0.02)], C("#6a665c"), "granite", 13)
    for x, w in ((-0.33, 0.33), (0.32, 0.32)):  # the shelf before the mouth
        stone(m, rng, (x, -0.86, dk - 0.02), (w, 0.2, 0.06), None, 0.2, tint="#d2cec6")
        stone(m, rng, (x * 1.3, -0.84, 0.26), (0.13, 0.17, 0.27), None, 0.4)
    c, sd = C("#cfc6b8"), 4.2
    soot = lambda co: smooth01(1.1 - ((co.x) ** 2 * 5 + (co.y + 0.72) ** 2 * 3 + (co.z - 1.12) ** 2 * 4))  # noqa: E731
    f = lambda co: mixc(mixc(mulc(c, 0.85 + 0.4 * nz(co, 2, sd)), GREEN(P.MOSS_GREEN, 1.0), 0.6 * smooth01(nz(co, 1.7, 9) * 2.4 + (co.y - 0.1) * 0.8 - 0.1)), C("#1c1814"), 0.85 * soot(co))  # noqa: E731
    turn(m, (0, 0.12, dk - 0.02), [(0.86, 0), (0.87, 0.16), (0.8, 0.38), (0.64, 0.6), (0.4, 0.75), (0.15, 0.82), (0, 0.825)], f, "plaster", 18, UP, 1.0, 1.0, 0.09, 2, smooth=True)
    R_, cy = 0.31, dk + 0.03  # mouth: a clay collar with an arch of stones
    for k in range(8):
        a0 = math.pi * k / 7 - math.pi / 14
        p = V((math.cos(a0) * (R_ + 0.075), -0.74, cy + math.sin(a0) * (R_ + 0.075)))
        if a0 > -0.1:
            stone(m, rng, p, (0.075, 0.13, 0.085), R3(y=-a0 + math.pi / 2) @ R3(y=math.pi / 2), 0.25, tint="#c4bcb0")
    arc = [V((math.cos(a), 0, math.sin(a))) for a in [math.pi * i / 10 for i in range(11)]]
    for i in range(10):  # the hollow behind
        quad(m, [V((0, -0.815, cy + 0.0)), V((0, -0.815, cy)) + arc[i] * R_, V((0, -0.815, cy)) + arc[i + 1] * R_], "detail", [C("#0c0908"), C("#1c1511"), C("#1c1511")], FRONT)
    for k in range(9):  # embers and ash inside the lip
        p = V((rng.uniform(-0.2, 0.2), -0.845 + rng.uniform(-0.02, 0.02), cy + 0.015))
        ball(m, p, rng.uniform(0.022, 0.045), C("#ff8a40") if k % 3 == 0 else C(rng.choice(("#3c3632", "#58524c"))), "glow_ember" if k % 3 == 0 else "detail", 0.7, 1)
    turn(m, (0.1, 0.35, dk + 0.68), [(0.15, 0), (0.12, 0.3), (0.135, 0.36), (0.09, 0.36), (0.08, 0.2), (0, 0.2)], lambda co: mixc(mulc(c, 0.8), C("#1c1814"), smooth01((co.z - 1.45) * 3.5)), "plaster", 9, UP, 1, 1, 0.12, 3)  # vent
    board(m, rng, (0.75, -1.02, 0.02), (0.63, -0.82, 0.55), 0.5, 0.045, V((0, -1, 0.35)), BLACK)  # wooden door set aside
    pole(m, rng, (0.66, -0.98, 0.32), (0.76, -1.0, 0.33), 0.02, GREY, 5, 1, 0, 1, ("flat", "flat"))
    s = M()  # the peel, three loaves on the shelf gone grey
    pole(s, rng, (0, 0, 0), (0, 0, 1.5), 0.02, GREY, 6, 3, 0.02, 0.9)
    plate(s, [(-0.13, 0, 1.45), (0.13, 0, 1.45), (0.15, 0, 1.75), (0.09, 0, 1.88), (-0.09, 0, 1.88), (-0.15, 0, 1.75)], FRONT, 0.018, tone(rng, PALE), "planks")
    into(m, s, (-1.12, -0.5, -0.03), R3(x=-0.2, y=0.17))
    for x, y in ((-0.5, -0.9), (-0.28, -0.96), (0.44, -0.92)):
        turn(m, (x, y, dk + 0.035), [(0.085, 0), (0.115, 0.035), (0.09, 0.085), (0, 0.1)], lambda co: mixc(C("#5c4c3a"), C("#7c8478"), smooth01(0.4 + nz(co, 14, 1) * 2)), "detail", 9, UP, wob=0.15, seed=x * 9, smooth=True)
    for k in range(3):
        billet(m, rng, (-0.95 + 0.1 * k, -0.95 - 0.12 * k, 0.07), R3(z=0.6 + k * 0.9), 0.42, 0.1)
    grass_foot(m, rng, [flat(a) * 1.05 + V((0, 0.12, 0)) for a in (0.2, 0.9, 1.6, 2.3, 3.0)], 10, 0.16, (0.28, 0.5))
    return m


@light()
def gen_yard_churn(rng, v):
    """Butter churn with its dasher, a three-legged stool pushed back, a bowl gone sour."""
    m = M()
    n, f = 12, tone(rng, PALE)
    for k in range(n):
        a, b, kk, st = k * math.tau / n, (k + 1) * math.tau / n, rng.uniform(0.75, 1.1), (k % 5) * 0.2
        for (r0, z0), (r1, z1) in (((0.21, 0.0), (0.17, 0.45)), ((0.17, 0.45), (0.145, 0.82))):
            p = [flat(a) * r0 + UP * z0, flat(b) * r0 + UP * z0, flat(b) * r1 + UP * z1, flat(a) * r1 + UP * z1]
            quad(m, p, "planks", [mulc(f(x), kk) for x in p], flat((a + b) / 2), [(st + 0.012, z0 / 1.6), (st + 0.188, z0 / 1.6), (st + 0.188, z1 / 1.6), (st + 0.012, z1 / 1.6)], [flat(a), flat(b), flat(b), flat(a)])
    for z, r in ((0.07, 0.206), (0.33, 0.183), (0.6, 0.161), (0.77, 0.15)):
        turn(m, (0, 0, z), [(r + 0.002, -0.02), (r + 0.008, 0), (r, 0.02)], rust(rng), "metal_rust", n)
    turn(m, (0, 0, 0.8), [(0.15, 0), (0.175, 0.01), (0.175, 0.045), (0.05, 0.05), (0.035, 0.08), (0, 0.08)], tone(rng, OLD), "planks", 12, UP, 0.9, 1.6)
    pole(m, rng, (0, 0, 0.8), (0.03, -0.02, 1.38), 0.018, PALE, 6, 2, 0.01, 1)
    pole(m, rng, (-0.09, -0.02, 1.36), (0.15, -0.02, 1.37), 0.017, PALE, 6, 1, 0, 1, ("flat", "flat"))
    s = M()
    turn(s, (0, 0, 0.36), [(0, 0), (0.17, 0), (0.18, 0.02), (0.17, 0.045), (0, 0.035)], tone(rng, OLD), "planks", 11, UP, 0.85, 1.6)
    for a in (0.3, 2.4, 4.5):
        pole(s, rng, flat(a) * 0.2, flat(a) * 0.1 + UP * 0.37, 0.022, GREY, 6, 1, 0, 1)
    into(m, s, (0.62, 0.22, 0.17), R3(z=0.8) @ R3(y=1.35))
    turn(m, (-0.45, -0.22, 0), [(0.08, 0), (0.17, 0.08), (0.19, 0.12), (0.175, 0.12), (0.15, 0.09), (0, 0.085)], lambda co: C("#7c8474") if (co.xy - V((-0.45, -0.22))).length < 0.151 and co.z > 0.07 else C("#7a7064"), "detail", 12, smooth=False)
    turn(m, (-0.5, 0.28, 0), [(0.07, 0), (0.12, 0.1), (0.11, 0.2), (0.06, 0.27), (0.075, 0.32), (0.06, 0.32), (0, 0.24)], lambda co: mulc(C("#6c7478"), 0.7 + 0.9 * co.z), "detail", 10, smooth=True)
    rod(m, [(-0.5, 0.35, 0.29), (-0.5, 0.44, 0.26), (-0.5, 0.45, 0.16), (-0.5, 0.39, 0.12)], 0.013, "#6c7478", 5)
    grass_foot(m, rng, [(-0.2, 0.2, 0), (0.25, 0.15, 0), (0.6, 0.3, 0), (-0.6, 0.1, 0)], 8, 0.12, (0.2, 0.38))
    return m


# ================================================================ furniture in the rain

def plate_(m, at, r=0.11, col="#8a8880"):
    turn(m, at, [(r * 0.6, 0), (r, 0.018), (r * 0.95, 0.02), (r * 0.6, 0.006), (0, 0.006)], C(col), "detail", 10)


@light()
def gen_yard_furniture(rng, v):
    """01 a table laid for two, one chair thrown over; 02 a bed, made, grass growing through it; 03 a wardrobe standing open, an armchair turned towards it."""
    m = M()
    if v == 0:
        for sx in (-1, 1):
            for sy in (-1, 1):
                board(m, rng, (sx * 0.62, sy * 0.33, -0.06 - 0.05 * (sx > 0)), (sx * 0.6, sy * 0.3, 0.74 - 0.05 * (sx > 0)), 0.075, 0.075, FRONT, BLACK)
        for sy in (-1, 1):
            board(m, rng, (-0.6, sy * 0.31, 0.68), (0.6, sy * 0.31, 0.63), 0.03, 0.11, UP, BLACK)
        for k in range(4):
            y = -0.36 + 0.235 * k
            board(m, rng, (-0.82, y, 0.765), (0.82 - 0.05 * (k % 2), y, 0.7), 0.225, 0.035, UP, rng.choice((OLD, GREY)), bow=0.012 * (k - 1))
        g = [[V((-0.42 + 0.21 * i, -0.52 + 0.2 * j, 0.79 - 0.04 * (-0.42 + 0.21 * i) - (0.2 if j == 0 else 0) + 0.008 * math.sin(i * 3 + j))) for i in range(5)] for j in range(6)]
        for i in range(5):
            g[-1][i] = V((g[-1][i].x, 0.47, g[-1][i].z - 0.16))
        drape(m, rng, g, "#96948e", out=lambda q: UP)
        for x, y in ((-0.22, -0.27), (0.18, 0.24)):
            plate_(m, (x, y, 0.805 - 0.04 * x), 0.12)
            rod(m, [(x + 0.17, y - 0.08, 0.808), (x + 0.17, y + 0.09, 0.805)], 0.008, "#6e6c69", 4, "metal_rust")
        turn(m, (0.02, 0.0, 0.795), [(0.05, 0), (0.09, 0.07), (0.08, 0.15), (0.045, 0.2), (0.055, 0.24), (0.045, 0.24), (0, 0.18)], lambda co: mulc(C("#5c6c74"), 0.8 + 0.4 * (co.z - 0.8) * 3), "detail", 10, smooth=True)
        for x, y in ((-0.42, -0.1), (0.4, 0.1)):
            turn(m, (x, y, 0.8 - 0.04 * x), [(0.03, 0), (0.036, 0.08), (0.03, 0.08), (0, 0.03)], C("#7c766c"), "detail", 8)
        turn(m, (0.28, -0.08, 0.785), [(0.05, 0), (0.05, 0.01), (0.02, 0.012), (0.02, 0.07), (0, 0.075)], C("#a49c88"), "detail", 8)
        chair(m, rng, (-0.12, -0.85, -0.02), R3(z=math.pi + 0.12, x=0.03))
        chair(m, rng, (0.55, 0.78, 0.2), R3(z=0.6) @ R3(x=-1.62))
        gf = [(-0.6, -0.3, 0), (0.6, 0.3, 0), (0, 0.1, 0), (0.6, -0.3, 0), (0.4, 0.9, 0)]
        sprout(m, rng, (0.1, 0.1, 0), 0.6, 4, "plant_leaves", "plant")
    elif v == 1:
        L_, W_ = 1.0, 0.52
        for sy, h in ((1, 1.12), (-1, 0.72)):
            for sx in (-1, 1):
                pole(m, rng, (sx * W_, sy * L_, -0.08), (sx * W_, sy * L_, h), 0.045, BLACK, 7, 1, 0, 1)
                turn(m, (sx * W_, sy * L_, h), [(0.03, 0), (0.06, 0.03), (0.06, 0.08), (0.02, 0.12), (0, 0.12)], tone(rng, BLACK), "planks", 8)
            for k in range(3 if sy > 0 else 2):
                z = 0.42 + 0.22 * k
                board(m, rng, (-W_, sy * L_, z), (W_, sy * L_, z), 0.2, 0.03, Y, OLD if k != 1 else GREY)
        for sx in (-1, 1):
            board(m, rng, (sx * W_, -L_, 0.34), (sx * W_, L_, 0.32), 0.05, 0.17, UP, BLACK)
        n = 9
        g = [[V((-0.5 + i / 6, -0.96 + 1.9 * j / n, 0.44 + 0.06 * math.sin(math.pi * i / 6) - 0.09 * math.exp(-((j - 4) / 1.7) ** 2 - ((i - 3) / 1.6) ** 2) + 0.012 * math.sin(i * 2 + j * 1.7) - (0.09 if i in (0, 6) else 0))) for i in range(7)] for j in range(n + 1)]
        drape(m, rng, g, "#8c897e", out=lambda q: UP, foot=0.75)
        g = [[V((-0.58 + 1.16 * i / 7, -0.98 + 1.28 * j / 6, 0.5 + 0.06 * math.sin(math.pi * i / 7) - 0.07 * math.exp(-((j - 4) / 1.5) ** 2 - ((i - 3.5) / 1.6) ** 2) + 0.015 * math.sin(i * 2.6 + j) - (0.26 + 0.05 * math.sin(j * 2) if i in (0, 7) else 0))) for i in range(8)] for j in range(7)]
        drape(m, rng, g, "#6c7480", out=lambda q: UP, foot=0.6)  # blanket, turned back neatly
        drape(m, rng, [[V((-0.5 + 1.0 * i / 5, 0.28 + 0.1 * j, 0.555 + 0.05 * math.sin(math.pi * i / 5) + 0.012 * math.sin(i * 3) - 0.02 * j)) for i in range(6)] for j in range(3)], "#a4a29a", out=lambda q: UP, foot=0.2)
        turn(m, (-0.36, 0.72, 0.55), [(0, 0), (0.07, 0.02), (0.115, 0.14), (0.12, 0.36), (0.115, 0.58), (0.07, 0.7), (0, 0.72)], C("#98968c"), "homespun", 10, X, 0.5, 0.5, 0.2, 3, smooth=True)
        for k in range(8):
            tuft(m, rng, (rng.uniform(-0.32, 0.32), rng.uniform(-0.6, 0.45), 0.42), rng.uniform(0.4, 0.62), 2)
        sprout(m, rng, (0.2, -0.3, 0.4), 0.6, 4)
        boot(m, rng, (0.82, -0.32, 0.02), R3(z=0.2), 0.95)
        boot(m, rng, (0.83, -0.12, 0.02), R3(z=0.05), 0.95)
        creep(m, rng, [(-0.55, -1.03, 0.1), (-0.5, -1.05, 0.7), (0.0, -1.03, 0.8)], FRONT, 6, (0.24, 0.4), "hop", "ivy")
        gf = [(-0.55, -0.9, 0), (0.55, -0.9, 0), (-0.6, 0.4, 0), (0.6, 0.8, 0), (-0.5, 1.05, 0)]
    else:
        s = M()  # wardrobe: 1.15 wide, 1.95 high
        w, d, h = 0.56, 0.27, 1.92
        for sx in (-1, 1):
            for k in range(2):
                board(s, rng, (sx * w, -d / 2 + d * k, 0.08), (sx * w, -d / 2 + d * k, h), 0.265, 0.03, X, OLD)
        for k in range(5):
            x = -0.45 + 0.225 * k
            board(s, rng, (x, d, 0.1), (x, d, h), 0.215, 0.022, Y, BLACK)
        for z, up in ((0.12, 1), (h, 1), (1.62, 1)):
            board(s, rng, (-w, 0, z), (w, 0, z), d * 2, 0.03, UP, BLACK if z < 1.7 else OLD)
        board(s, rng, (-w - 0.06, -d - 0.02, h + 0.04), (w + 0.06, -d - 0.02, h + 0.04), 0.1, 0.05, FRONT, GREY)
        for sx in (-1, 1):
            board(s, rng, (sx * (w + 0.05), -d, h + 0.04), (sx * (w + 0.05), d, h + 0.04), 0.1, 0.03, X, GREY)
            board(s, rng, (sx * (w - 0.03), -d, 0.0), (sx * (w - 0.03), -d, h), 0.06, 0.05, FRONT, OLD)
        board(s, rng, (-w, -d - 0.01, 0.07), (w, -d - 0.01, 0.07), 0.15, 0.04, FRONT, GREY)
        door = M()
        for k in range(2):
            board(door, rng, (0.13 + 0.25 * k, 0, 0.0), (0.13 + 0.25 * k, 0, 1.7), 0.245, 0.025, FRONT, OLD)
        for z in (0.1, 0.85, 1.6):
            board(door, rng, (0.0, -0.02, z), (0.5, -0.02, z), 0.09, 0.02, FRONT, GREY)
        into(s, door, (-w + 0.01, -d - 0.02, 0.16), R3(z=-1.95, y=0.0))
        door2 = M()
        for k in range(2):
            board(door2, rng, (-0.13 - 0.25 * k, 0, 0.0), (-0.13 - 0.25 * k, 0, 1.7), 0.245, 0.025, FRONT, GREY)
        for z in (0.1, 0.85, 1.6):
            board(door2, rng, (0.0, -0.02, z), (-0.5, -0.02, z), 0.09, 0.02, FRONT, OLD)
        into(s, door2, (w - 0.01, -d - 0.02, 0.13), R3(z=0.5, y=0.05))
        pole(s, rng, (-w, 0, 1.52), (w, 0, 1.52), 0.014, GREY, 5, 1, 0, 1)
        garment(s, rng, (-0.18, -0.02, 1.5), 0.42, 1.05, "#7c7478", "down", 0.25, 0.5, 0.0)  # one good dress
        into(m, s, (0.1, 0.55, -0.04), R3(x=-0.03, y=-0.045))
        a = M()  # armchair
        for sx in (-1, 1):
            board(a, rng, (sx * 0.29, -0.25, 0), (sx * 0.29, -0.25, 0.62), 0.06, 0.06, FRONT, BLACK)
            board(a, rng, (sx * 0.27, 0.26, 0), (sx * 0.25, 0.4, 1.12), 0.06, 0.05, FRONT, BLACK)
            board(a, rng, (sx * 0.29, -0.32, 0.63), (sx * 0.27, 0.33, 0.66), 0.085, 0.035, UP, OLD)
            board(a, rng, (sx * 0.28, -0.25, 0.38), (sx * 0.28, 0.27, 0.36), 0.03, 0.09, UP, BLACK)
        board(a, rng, (0, -0.3, 0.42), (0, 0.29, 0.4), 0.56, 0.03, UP, OLD)
        board(a, rng, (0, 0.27, 0.45), (0, 0.4, 1.1), 0.46, 0.025, Y, OLD)
        board(a, rng, (-0.31, 0.41, 1.12), (0.31, 0.41, 1.12), 0.12, 0.045, Y, GREY)
        drape(a, rng, [[V((-0.24 + 0.12 * i, -0.33 + 0.6 * min(1, j / 3) + 0.03 * max(0, j - 3) * 1.6, 0.46 + 0.018 * math.sin(i * 2 + j) + (0.17 * (j - 3) if j > 3 else 0) - (0.12 if j == 0 else 0))) for i in range(5)] for j in range(7)], "#7c6c68", out=lambda q: UP - Y * 0.4)
        into(m, a, (0.2, -0.95, -0.03), R3(z=math.pi + 0.2, x=0.02))
        sprout(m, rng, (-0.65, 0.4, 0), 0.75, 5)
        creep(m, rng, [(0.7, 0.4, 0.1), (0.7, 0.45, 1.0), (0.6, 0.35, 1.95)], X, 9)
        for k in range(4):
            moss_pad(m, rng, (rng.uniform(-0.4, 0.6), rng.uniform(0.35, 0.75), 1.91), rng.uniform(0.06, 0.1))
        gf = [(-0.5, 0.3, 0), (0.7, 0.4, 0), (0.45, -0.7, 0), (-0.1, -0.9, 0), (0.1, 0.9, 0)]
    grass_foot(m, rng, gf, 11, 0.16, (0.25, 0.48))
    return m


# ================================================================ heaps

@light()
def gen_yard_midden(rng, v):
    """01 the dung heap, a fork in it, nettles round it; 02 the kitchen's: bones, shards, a boot, in a bin of wattle."""
    m = M()
    if v == 0:
        mound(m, rng, (0, 0.1, 0), 1.25, 0.95, 0.85, "soil", "#a09c92", 16, 6, 0.28, 1.3)
        mound(m, rng, (0.15, 0.2, 0.42), 0.72, 0.58, 0.5, "straw", "#7c7c70", 12, 4, 0.3)
        wisps(m, rng, lambda: (lambda a, d: (math.cos(a) * d, 0.1 + math.sin(a) * d * 0.75, 0.8 - 0.5 * d * d))(rng.uniform(0, 6.3), rng.uniform(0.2, 1.0)), 18, (0.22, 0.42), "#746e58")
        tool(m, rng, "fork", (-0.42, -0.15, 0.55), R3(x=0.25, y=-0.28))
        for a, b in (((-1.35, 0.95, 0.12), (1.25, 1.05, 0.12)), ((-1.35, 0.95, 0.33), (1.0, 1.08, 0.31)), ((-1.4, 0.9, 0.12), (-1.3, -0.45, 0.12))):
            board(m, rng, a, b, 0.2, 0.04, Y if a[0] < -1.3 and b[0] > 0 else X, OLD, bow=0.05)
        for p in ((-1.42, 1.02), (1.1, 1.13), (-1.36, -0.4)):
            pole(m, rng, (*p, -0.1), (*p, 0.62), 0.045, BLACK, 6)
        for x, y in ((1.05, -0.3), (-0.95, -0.62), (0.5, -0.72), (1.15, 0.45)):
            sprout(m, rng, (x, y, 0), rng.uniform(0.6, 0.85), 4)
        for k in range(3):
            p = V((-0.55 + 0.6 * k, -0.62 + 0.1 * (k % 2), 0.14))
            tuft(m, rng, p, 0.4, 2)
        disc(m, (0.3, -0.9, 0), 0.5, C("#171611"), seed=2)
        gf = [(1.1, 0.1, 0), (-1.1, -0.5, 0), (0.6, -0.7, 0)]
    else:
        n = 11  # round bin of wattle, open in front
        R_ = 0.88
        a0, a1 = -math.pi / 2 + 0.55, math.pi * 1.5 - 0.55
        st = [a0 + (a1 - a0) * k / (n - 1) for k in range(n)]
        for a in st:
            pole(m, rng, flat(a) * R_ - UP * 0.1, flat(a) * R_ * 1.05 + UP * rng.uniform(0.62, 0.8), 0.03, OLD, 5, 2, 0.02)
        for j in range(8):
            t = tone(rng, rng.choice((OLD, GREY, PALE)))
            pts = [flat(a) * (R_ + (0.04 if (k + j) % 2 else -0.04)) + UP * (0.06 + 0.07 * j) for k, a in enumerate(st)]
            n0 = len(m.faces)
            tube(m, pts, [0.023] * n, "planks", sides=4, tex_w=9, tex_h=0.8, colfn=lambda f, th, co: t(co))  # noqa: B023
            grain(m, n0, rng)
        mound(m, rng, (0, 0, 0), 0.85, 0.85, 0.52, "soil", "#a8a498", 13, 5, 0.25, 1.4)
        put = lambda a, d: V((math.cos(a) * d, math.sin(a) * d - 0.05, 0.54 * (1 - (d / 0.85) ** 1.4) + 0.02))  # noqa: E731
        for k in range(9):  # bones, long ones and small
            p, a = put(rng.uniform(0, 6.3), rng.uniform(0.1, 0.7)), rng.uniform(0, 6.3)
            e = p + flat(a) * rng.uniform(0.13, 0.26) + UP * rng.uniform(0.0, 0.1)
            rod(m, [p, p.lerp(e, 0.12), p.lerp(e, 0.88), e], 0.017, C("#a49c88", rng.uniform(0.75, 1.05)), 5, "bone")
            for q in (p, e):
                ball(m, q, 0.026, C("#a49c88"), "bone", 1, 1)
        for k in range(10):  # shards
            p, a = put(rng.uniform(0, 6.3), rng.uniform(0.1, 0.75)) + UP * 0.02, rng.uniform(0, 6.3)
            s_ = rng.uniform(0.04, 0.08)
            quad(m, [p + flat(a) * s_, p + flat(a + 1.9) * s_ + UP * 0.03, p + flat(a + 3.6) * s_, p + flat(a + 5) * s_ * 0.8 + UP * 0.02], "detail", C(rng.choice(("#5c6c74", "#7c7468", "#6c4c40", "#8a8880"))), UP)
        turn(m, put(-1.2, 0.35) + UP * 0.05, [(0.07, 0), (0.12, 0.1), (0.1, 0.2), (0.07, 0.24), (0.06, 0.2), (0, 0.1)], C("#5c5850"), "detail", 9, V((0.7, -0.6, 0.35)), smooth=True)  # broken jug
        boot(m, rng, put(2.6, 0.3) + UP * 0.05, R3(z=1.0, y=1.2), 0.95)
        for k in range(3):
            cabbage(m, rng, put(0.6 + 1.7 * k, 0.45), 0.09)
        sprout(m, rng, (0.75, 0.65, 0), 0.7, 5)
        sprout(m, rng, (-0.95, 0.3, 0), 0.65, 5)
        gf = [flat(a) * 0.95 for a in (0.2, 1.2, 2.2, 3.2, 4.1)] + [(0.2, -0.95, 0)]
    grass_foot(m, rng, gf, 9, 0.18, (0.25, 0.48))
    return m


# ================================================================ loom, cradle, bench, kennel

@light()
def gen_yard_loom(rng, v):
    """A great loom carried out of a house, the web still on it and half woven. Something else has begun to weave as well."""
    m = M()
    W_, D_ = 0.78, 0.62
    for sx in (-1, 1):
        for sy, h in ((-1, 0.86), (1, 1.75)):
            board(m, rng, (sx * W_, sy * D_, -0.08), (sx * W_, sy * D_ + 0.02, h), 0.11, 0.1, FRONT, BLACK)
        board(m, rng, (sx * W_, -D_ - 0.08, 0.36), (sx * W_, D_ + 0.08, 0.36), 0.08, 0.1, UP, OLD)
        board(m, rng, (sx * W_, -D_ - 0.08, 0.84), (sx * W_, D_ + 0.08, 0.84), 0.08, 0.1, UP, OLD)
        board(m, rng, (sx * W_, D_, 1.72), (sx * W_, -0.12, 1.72), 0.08, 0.1, UP, OLD)
        board(m, rng, (sx * W_, -0.05, 0.86), (sx * W_, -0.05, 1.74), 0.07, 0.07, FRONT, BLACK)
    for y, z, w in ((D_, 0.2, 0.1), (D_, 1.72, 0.12), (-0.1, 1.76, 0.12)):
        board(m, rng, (-W_ - 0.12, y, z), (W_ + 0.12, y, z), w, 0.08, FRONT, OLD)
    for y, z in ((-D_, 0.86), (D_, 0.92)):  # cloth beam, warp beam
        pole(m, rng, (-W_ - 0.1, y, z), (W_ + 0.1, y, z), 0.058, PALE, 8, 1, 0, 1, ("flat", "flat"))
    turn(m, (-0.55, -D_, 0.86), [(0.06, 0), (0.088, 0.02), (0.092, 0.55), (0.088, 1.08), (0.06, 1.1)], C("#7c8088"), "homespun", 10, X, 0.5, 0.5)
    zt = lambda t: 0.93 + 0.05 * t  # noqa: E731
    cols = ("#7c8894", "#8c7488", "#a09c94", "#7c8894", "#68786c")
    n = 8
    for j in range(5):  # the web: bands of dyed wool, then bare warp
        y0, y1 = -D_ + 0.085 * j, -D_ + 0.085 * (j + 1)
        g = [[V((-0.53 + 1.06 * i / n, y, 0.948 + 0.006 * math.sin(i * 2 + j) - 0.02 * math.sin(math.pi * i / n))) for i in range(n + 1)] for y in (y0, y1)]
        if j == 4:
            for i in range(n + 1):
                g[1][i].y += 0.035 * math.sin(i * 2.7)
        drape(m, rng, g, cols[j], out=lambda q: UP, foot=0, uv=0.5)
    for i in range(23):
        x = -0.52 + 1.04 * i / 22
        if i in (13, 17):  # a thread broken
            rod(m, [(x, -0.24, 0.95), (x + 0.03, -0.1, 0.86), (x + 0.05, -0.06, 0.6)], 0.0045, "#8c8880", 3)
            continue
        rod(m, [(x, -0.24, 0.95), (x, 0.08, 1.0 + 0.045 * (i % 2)), (x, D_, 0.975)], 0.0045, "#8c8880", 3)
    for y in (0.05, 0.14):  # heddles
        for z in (0.82, 1.22):
            pole(m, rng, (-0.62, y, z), (0.62, y, z + 0.01), 0.014, PALE, 5, 1, 0, 1, ("flat", "flat"))
        for i in range(12):
            x = -0.55 + 0.1 * i
            rod(m, [(x, y, 0.82), (x, y, 1.22)], 0.004, "#6c6a64", 3)
        for x in (-0.45, 0.45):
            rod(m, [(x, y, 1.22), (x * 0.95, 0.0, 1.76)], 0.007, CORD, 3)
    board(m, rng, (-0.68, -0.16, 1.0), (0.68, -0.18, 1.0), 0.1, 0.05, FRONT, GREY)  # the beater
    for x in (-0.66, 0.66):
        board(m, rng, (x, -0.17, 0.95), (x, -0.1, 1.76), 0.045, 0.03, FRONT, GREY)
    for x in (-0.18, 0.05):
        board(m, rng, (x, -0.55, 0.05), (x, 0.4, 0.17), 0.09, 0.025, UP, OLD)
    web(m, (0.52, 0.52, 1.0), V((-1, 0, 0.05)), V((0, 0.1, 1)), 0.62)
    web(m, (-0.55, -0.02, 1.25), V((1, 0.1, 0)), V((0.05, 0, 1)), 0.45)
    board(m, rng, (-0.55, -1.08, 0.5), (0.5, -1.1, 0.48), 0.24, 0.04, UP, OLD, bow=-0.02)
    for x in (-0.42, 0.38):
        board(m, rng, (x, -1.09, -0.04), (x, -1.09, 0.47), 0.2, 0.04, X, BLACK)
    basket(m, rng, (0.98, -0.75, 0), 0.19, 0.2, fill=("#5c6874", "#6c5868", "#7c7870"), piece=0.36)
    grass_foot(m, rng, [(-W_, -D_, 0), (W_, -D_, 0), (-W_, D_, 0), (W_, D_, 0), (0, 0.2, 0)], 11, 0.16, (0.25, 0.45))
    return m


@light()
def gen_yard_cradle(rng, v):
    """A cradle with a hood; in it, well tucked in, not a child but a small sheaf of barley."""
    m, s = M(), M()
    for sx in (-1, 1):
        for k in range(2):
            board(s, rng, (sx * (0.2 + 0.035 * k), -0.45, 0.2 + 0.15 * k), (sx * (0.2 + 0.035 * k), 0.45, 0.2 + 0.15 * k), 0.15, 0.022, V((sx, 0, -0.25)), OLD if k else GREY)
        board(s, rng, (sx * 0.24, 0.3, 0.38), (sx * 0.255, 0.3, 0.66), 0.32, 0.022, X, OLD)
    for y, h, w in ((-0.45, 0.4, 0.44), (0.46, 0.72, 0.48)):
        for k in range(3):
            x = (k - 1) * w / 3
            board(s, rng, (x * 0.85, y, 0.13), (x, y * 1.02, h + (0.06 if k == 1 else 0)), w / 3 - 0.004, 0.022, Y, rng.choice((OLD, GREY)))
    for k in range(5):  # bent hood
        a, b = math.pi * k / 5, math.pi * (k + 1) / 5
        p = lambda t: V((math.cos(t) * 0.255, 0, 0.65 + math.sin(t) * 0.17))  # noqa: E731
        mid = (p(a) + p(b)) / 2
        board(s, rng, mid + Y * 0.13, mid + Y * 0.49, (p(a) - p(b)).length + 0.012, 0.02, mid - V((0, 0, 0.6)), rng.choice((OLD, PALE, GREY)))
    board(s, rng, (0, -0.45, 0.14), (0, 0.45, 0.14), 0.38, 0.02, UP, BLACK)
    for y in (-0.36, 0.36):  # rockers
        n = 8
        a = [V((0.36 * math.sin(t), y, 0.52 - 0.5 * math.cos(t * 0.9))) for t in [(-1 + 2 * i / n) for i in range(n + 1)]]
        for p, q in zip(a, a[1:]):
            board(s, rng, p, q, 0.035, 0.06, V((0, 1, 0)).cross(q - p), BLACK)
    g = [[V((-0.21 + 0.42 * i / 5, -0.42 + 0.56 * j / 4, 0.36 + 0.09 * math.sin(math.pi * i / 5) + 0.012 * math.sin(i * 2.4 + j) - (0.02 if j == 0 else 0))) for i in range(6)] for j in range(5)]
    drape(s, rng, g, "#7c8890", out=lambda q: UP, foot=0)
    drape(s, rng, [[V((-0.2 + 0.4 * i / 5, 0.12 + 0.06 * j, 0.375 + 0.09 * math.sin(math.pi * i / 5) - 0.015 * j)) for i in range(6)] for j in range(2)], "#a4a29a", out=lambda q: UP, foot=0)
    for t in range(3):
        board(s, rng, (-0.19, 0.2 + 0.09 * t, 0.29), (0.19, 0.2 + 0.09 * t, 0.29), 0.09, 0.05, UP, col=lambda co, *_: C("#8c8a80"))
    c = C("#9a9a82")
    tube(s, [V((0, -0.05, 0.41)), V((0, 0.14, 0.43)), V((0, 0.2, 0.43)), V((0, 0.3, 0.42))], [0.07, 0.062, 0.05, 0.075], "straw", sides=8, tex_w=0.5, tex_h=0.5, colfn=lambda f, th, co: mulc(c, 0.8 + 0.25 * math.sin(th * 4)))
    rod(s, [V((math.cos(a) * 0.055, 0.2, 0.43 + math.sin(a) * 0.055)) for a in [i * math.tau / 8 for i in range(9)]], 0.012, "#6e3a34", 4)
    for k in range(9):  # the ears lie on the pillow
        d = V((rng.uniform(-0.45, 0.45), 1, rng.uniform(-0.05, 0.4))).normalized()
        card(s, V((0, 0.2, 0.42)), d, V((1, 0, rng.uniform(-0.4, 0.4))), 0.24, 0.2, "barley", mulc(leafc("barley_pale", rng), rng.uniform(0.8, 1.0)), normal=UP, segs=1)
    into(m, s, (0, 0, 0.0), R3(z=0.25) @ R3(y=0.05))
    sprout(m, rng, (-0.3, 0.45, 0), 0.45, 3, "clover", "plant")
    grass_foot(m, rng, [(-0.35, 0, 0), (0.35, 0.1, 0), (0, 0.55, 0)], 7, 0.12, (0.2, 0.36))
    return m


@light()
def gen_yard_bench(rng, v):
    """01 a high-backed settle, a hat on its corner; 02 half a log on two stones, a pair of clogs under it, side by side."""
    m = M()
    if v == 0:
        w = 0.82
        for sx in (-1, 1):
            board(m, rng, (sx * w, 0.0, -0.05), (sx * w, 0.02, 0.72), 0.46, 0.04, X, BLACK)
            board(m, rng, (sx * w, 0.17, 0.6), (sx * w * 1.01, 0.27, 1.48), 0.2, 0.04, X, BLACK, taper_=0.75)
            board(m, rng, (sx * w, -0.24, 0.72), (sx * w, 0.24, 0.73), 0.07, 0.04, UP, OLD)
        for k in range(2):
            board(m, rng, (-w, -0.12 + 0.21 * k, 0.45), (w, -0.12 + 0.21 * k, 0.45), 0.2, 0.035, UP, PALE if k == 0 else OLD, bow=-0.025)
        for k in range(8):
            x = -w + 0.11 + 0.203 * k
            if k == 5:
                board(m, rng, (x, 0.16, 0.46), (x, 0.2, 0.86), 0.19, 0.022, Y, GREY, jag=0.12)
                continue
            board(m, rng, (x, 0.16, 0.46), (x + 0.005, 0.27, 1.4 + 0.07 * math.sin(math.pi * k / 7)), 0.19, 0.022, Y, rng.choice((OLD, GREY, OLD)))
        board(m, rng, (-w, 0.235, 1.3), (w, 0.235, 1.3), 0.09, 0.03, Y, BLACK)
        hat(m, rng, (w - 0.02, 0.26, 1.47), R3(x=0.15, y=0.25))
        drape(m, rng, [[V((-0.7 + 0.12 * i, -0.26 + 0.1 * j, 0.485 + 0.006 * math.sin(i + j) - (0.15 if j == 0 else 0))) for i in range(5)] for j in range(5)], "#6c7480", out=lambda q: UP)
        for k in range(3):
            moss_pad(m, rng, (rng.uniform(-0.6, 0.6), 0.27, 1.44), 0.06)
        creep(m, rng, [(-0.85, 0.2, 0.1), (-0.84, 0.28, 0.9), (-0.5, 0.3, 1.45)], V((-0.4, 0.3, 0.5)), 7, (0.22, 0.4))
        gf = [(-0.8, 0.2, 0), (0.8, 0.2, 0), (0, 0.25, 0), (-0.8, -0.2, 0)]
    else:
        f = tone(rng, PALE, 0.3)
        n, L_ = 7, 1.9
        xs = [-L_ / 2 + L_ * k / 5 for k in range(6)]
        sec = [[V((x, math.cos(math.pi + math.pi * i / n) * 0.21 * (1 + 0.1 * nz((x, i, 2), 1.3)), 0.46 - 0.02 * math.cos(x * 1.4) + math.sin(math.pi + math.pi * i / n) * 0.17)) for i in range(n + 1)] for x in xs]
        for k in range(5):
            for i in range(n):
                p = [sec[k][i], sec[k + 1][i], sec[k + 1][i + 1], sec[k][i + 1]]
                quad(m, p, "bark_oak", [mulc(f(x), 0.85) for x in p], sum(p, V()) / 4 - V((p[0].x, 0, 0.47)), [(i / n, xs[k]), (i / n, xs[k + 1]), ((i + 1) / n, xs[k + 1]), ((i + 1) / n, xs[k])])
            quad(m, [sec[k][0], sec[k + 1][0], sec[k + 1][n], sec[k][n]], "planks", [f(x) for x in (sec[k][0], sec[k + 1][0], sec[k + 1][n], sec[k][n])], UP, [(0.02, xs[k] / 1.7), (0.02, xs[k + 1] / 1.7), (0.19, xs[k + 1] / 1.7), (0.19, xs[k] / 1.7)])
        for e, sg in ((0, -1), (5, 1)):
            for i in range(n - 1):
                quad(m, [sec[e][0], sec[e][i + 1], sec[e][i + 2]], "wood_end", f(sec[e][0]), X * sg, [(0.5 + x.y * 2.1, 0.5 + (x.z - 0.46) * 2.1) for x in (sec[e][0], sec[e][i + 1], sec[e][i + 2])])
        for x in (-0.62, 0.6):
            loose(m, rng, (x, 0.02, 0.13), (0.2, 0.2, 0.18), R3(z=x), 0.5)
        for x in (-0.12, 0.05):  # clogs
            s = M()
            turn(s, (0, 0.1, 0.045), [(0, 0), (0.045, 0.01), (0.05, 0.08), (0.052, 0.18), (0.03, 0.26), (0, 0.28)], tone(rng, PALE, 0.2), "planks", 8, -Y, 0.5, 1.2, squash=0.9, smooth=True)
            quad(s, [(-0.034, 0.08, 0.093), (0.034, 0.08, 0.093), (0.03, -0.03, 0.095), (-0.03, -0.03, 0.095)], "detail", C("#17130f"), UP)
            into(m, s, (x, -0.33, 0), R3(z=0.04))
        basket(m, rng, (0.68, -0.02, 0.44), 0.16, 0.15, fill=("#5c6874", "#7c7870"), piece=0.42)
        rod(m, [(0.7, -0.1, 0.6), (0.62, -0.2, 0.5), (0.6, -0.26, 0.2), (0.45, -0.4, 0.02), (0.2, -0.55, 0.015), (0.35, -0.7, 0.015)], 0.006, "#5c6874", 3)
        gf = [(-0.7, 0.2, 0), (0.7, 0.2, 0), (0.0, 0.25, 0), (-0.9, -0.1, 0)]
        sprout(m, rng, (-0.95, 0.15, 0), 0.5, 4, "fern", "fern")
    grass_foot(m, rng, gf, 9, 0.15, (0.22, 0.42))
    return m


@light()
def gen_yard_kennel(rng, v):
    """The dog's house, its bowl, the chain pulled out to its full length, and the collar, burst."""
    m = M()
    w, d, h, rh = 0.42, 0.55, 0.52, 0.86
    for sx in (-1, 1):
        for k in range(3):
            z = 0.1 + 0.17 * k
            board(m, rng, (sx * w, -d, z), (sx * w, d, z), 0.172, 0.025, X, rng.choice((OLD, GREY)))
        for y in (-d, d):
            board(m, rng, (sx * (w - 0.02), y * 0.97, -0.05), (sx * (w - 0.02), y * 0.97, h + 0.02), 0.07, 0.06, FRONT, BLACK)
    prof = lambda x: h + (rh - h) * (1 - abs(x) / w)  # noqa: E731
    for y in (-d, d):
        for k in range(6):
            x = -0.35 + 0.14 * k
            z0 = 0.0
            if y < 0 and abs(x) < 0.25:  # the round door
                z0 = 0.5 + 0.06 * (1 - abs(x) / 0.25)
            board(m, rng, (x, y, z0), (x, y, prof(x) - 0.01), 0.138, 0.024, Y, rng.choice((OLD, GREY)))
    for y in (-d + 0.05,):
        quad(m, [(-0.4, y, 0), (0.4, y, 0), (0.4, y, 0.6), (-0.4, y, 0.6)], "detail", C("#0e0c0a"), FRONT)
    for sx in (-1, 1):
        for k in range(3):
            t0, t1 = k * 0.31, k * 0.31 + 0.4
            a, b = V((sx * (w + 0.12) * t0, 0, rh + 0.06 - 0.44 * t0 )), V((sx * (w + 0.12) * t1, 0, rh + 0.06 - 0.44 * t1 + 0.03))
            mid = (a + b) / 2
            board(m, rng, mid - Y * (d + 0.12), mid + Y * (d + 0.1), (a - b).length, 0.024, V((sx * 0.44, 0, 0.54)), rng.choice((OLD, GREY, OLD)), bow=-0.02)
    board(m, rng, (0, -d - 0.13, rh + 0.08), (0, d + 0.1, rh + 0.08), 0.12, 0.03, UP, BLACK)
    for k in range(5):
        x = rng.uniform(-0.35, 0.35)
        moss_pad(m, rng, (x, rng.uniform(-0.4, 0.5), rh + 0.1 - 0.8 * abs(x)), rng.uniform(0.06, 0.1))
    board(m, rng, (-0.16, -d - 0.02, 0.665), (0.16, -d - 0.02, 0.665), 0.1, 0.015, Y, PALE)
    wisps(m, rng, lambda: (rng.uniform(-0.2, 0.2), -d - 0.05, 0.03), 5, (0.2, 0.3))
    strap(m, rng, (0.5, -0.62, -0.02), (0.5, -0.62, 0.16), 0.03, FRONT, 0.02)
    pts = [(0.5, -0.64, 0.1), (0.42, -0.85, 0.025), (0.2, -1.2, 0.02), (-0.05, -1.55, 0.02), (-0.25, -1.95, 0.02), (-0.42, -2.3, 0.02)]
    chain(m, rng, pts, 0.09, 0.012)
    n = 9  # collar
    c = V((-0.5, -2.42, 0.03))
    a = [c + flat(0.5 + i / n * 5.2) * 0.1 + UP * 0.0 for i in range(n + 1)]
    strip(m, [p + UP * 0.045 for p in a], a, FRONT, 0.012, C("#4a3a30"), "detail")
    for i in range(1, n, 2):
        ball(m, a[i] + UP * 0.022 + (a[i] - c).normalized() * 0.01, 0.012, C(IRON), "metal_rust", 1, 0)
    disc(m, (0.0, -1.15, 0), 0.62, C("#1d1b16"), seed=5)
    turn(m, (0.62, -0.95, 0), [(0.1, 0), (0.13, 0.06), (0.115, 0.06), (0.09, 0.02), (0, 0.02)], C("#6c6a62"), "detail", 10)
    grass_foot(m, rng, [(-0.45, 0, 0), (0.45, 0.2, 0), (0, 0.6, 0), (0.55, -0.6, 0), (-0.45, -0.5, 0)], 10, 0.12, (0.22, 0.42))
    sprout(m, rng, (-0.6, 0.35, 0), 0.6, 4)
    return m


SETS += [("yard_sacks", gen_yard_sacks, 3), ("yard_baskets", gen_yard_baskets, 3), ("yard_barrels", gen_yard_barrels, 2), ("yard_crates", gen_yard_crates, 3), ("yard_laundry", gen_yard_laundry, 2), ("yard_skeps", gen_yard_skeps, 2),
         ("yard_oven", gen_yard_oven, 1), ("yard_furniture", gen_yard_furniture, 3), ("yard_midden", gen_yard_midden, 2), ("yard_churn", gen_yard_churn, 1), ("yard_loom", gen_yard_loom, 1), ("yard_cradle", gen_yard_cradle, 1),
         ("yard_bench", gen_yard_bench, 2), ("yard_kennel", gen_yard_kennel, 1)]
if __name__ == "__main__":
    P.run(SETS)

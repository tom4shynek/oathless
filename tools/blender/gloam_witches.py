"""The hedge witches of the Gloamfields: crooked cottages under bent roofs, a tower on an old dovecote, and what lies about such a
household: besoms, jars, herbs on a wheel, poppets, small clothes on a line, a cold oven that is a bit too big.
  tools/blender/blend.sh tools/blender/gloam_witches.py [only=witch_cottage,witch_jars]
-> assets/source_models/gloam (see gloam.py, docs/gloam/GLOAM_PLAN.md)

How the houses are made: everything is built straight and square, as a carpenter would, and then `warp` bends the finished
work (lean, twist, sag), so that boards, frames and windows stay joined however crooked the house is."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gloam as P  # noqa: E402
from gloam import *  # noqa: E402,F403
from gloam import C, FF, GREEN, L, R, W, WIND, _bm_box, _bm_cyl  # noqa: E402,F401
from forest_finds import into  # noqa: E402
from items3d import lathe  # noqa: E402

V = Vector
ID = Matrix.Identity(3)
WOODS = ("#7c7268", "#6e655c", "#857a6c", "#645c54")
OLDWOOD, DARKWOOD, PALE = "#7a7066", "#4e4841", "#988c7a"
MOSSY = "#5c7644"
NIGHT = (0.018, 0.02, 0.022)
STEM = "#a49c86"
CAPS = ("#6e4a40", "#7c6a54", "#5e5a50", "#8c8472")  # dull toadstools


# ================================================================ technique

def spline(ctrl, k=5):
    q = [V(p) for p in ctrl]
    out = []
    for a, b, c, d in zip([q[0]] + q, q, q[1:], q[2:] + [q[-1]]):
        for t in [i / k for i in range(k)]:
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [q[-1]]


def ramp(keys, t):
    """Value between (t, value) keys, soft."""
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1:
            return a + (b - a) * smooth01((t - t0) / (t1 - t0))
    return keys[-1][1]


def lin(keys, t):
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1:
            return a + (b - a) * (t - t0) / (t1 - t0)
    return keys[-1][1]


def warp(m, fn, v0=0, f0=0):
    """Bends finished work: fn(point) -> point; normals follow."""
    h = 0.01
    old = m.verts[v0:]
    m.verts[v0:] = [V(fn(p)) for p in old]
    jac = {}

    def turn(i, n):
        if i not in jac:
            p = old[i - v0]
            j = Matrix([(V(fn(p + e * h)) - V(fn(p - e * h))) / (2 * h) for e in (X, Y, UP)])  # rows = columns of J, i.e. J transposed
            jac[i] = j.inverted_safe()
        return (jac[i] @ n).normalized()
    for k in range(f0, len(m.faces)):
        f = m.faces[k]
        if f[4] is not None:
            m.faces[k] = (*f[:4], tuple(turn(i, V(n)) for i, n in zip(f[0], f[4])))


def fold(m, **to):
    """Fewer materials: small plain things ("detail") are painted on a quiet spot of a texture the model has anyway."""
    spot = {"planks": (0.1, 0.62, 2.1), "plaster": (0.42, 0.42, 1.35), "thatch": (0.03, 0.75, 2.6), "bark_thorn": (0.4, 0.4, 2.2), "stone_block": (0.3, 0.3, 1.6), "granite": (0.3, 0.3, 1.6), "wicker": (0.3, 0.3, 2.4), "slates": (0.06, 0.02, 1.7)}
    for i, f in enumerate(m.faces):
        if f[3] in to:
            if to[f[3]] not in spot:
                g = {"granite": 0.4, "metal_iron": 0.75, "homespun": 0.6, "sack": 0.55, "rind": 0.72, "bone": 0.9, "wicker": 0.45}.get(f[3], 1.0) if to[f[3]] == "detail" else 1.0
                m.faces[i] = (f[0], f[1], tuple(mulc(c, g) for c in f[2]), to[f[3]], f[4])
                continue
            u, v, g = spot[to[f[3]]]
            m.faces[i] = (f[0], tuple((u + (a % 1) * 0.02, v + (b % 1) * 0.02) for a, b in f[1]), tuple(tuple(min(1.0, x * g) for x in c[:3]) for c in f[2]), to[f[3]], f[4])
    return m


def thrifty(fn, most=6):
    """At most six materials: what a model has least of is painted plain."""
    def make(rng, v):
        m = fn(rng, v)
        while True:
            n = {}
            for f in m.faces:
                n[f[3]] = n.get(f[3], 0) + 1
            few = sorted((k for k in n if k in ("sack", "homespun", "granite", "metal_iron", "wicker", "rind", "bone")), key=lambda k: n[k])
            if len(n) > most and "planks" in n and "bark_thorn" in n:  # wood to wood
                a, b = sorted(("planks", "bark_thorn"), key=lambda k: n[k])
                m.faces = [(*f[:3], b, f[4]) if f[3] == a else f for f in m.faces]
                continue
            if len(n) <= most or "detail" not in n or not few:
                break
            fold(m, **{few[0]: "detail"})
        # nothing out here is clean: plain paint is dulled
        m.faces = [(f[0], f[1], tuple(mulc(c, 0.7) for c in f[2]), f[3], f[4]) if f[3] == "detail" else f for f in m.faces]
        # old glass is dull: only what is pale is taken down, the brew and the ponds stay
        m.faces = [(f[0], f[1], tuple(mulc(c, 0.62) if max(c[:3]) > 0.16 else c for c in f[2]), f[3], f[4]) if f[3] == "gloss_wet" else f for f in m.faces]
        return m
    return make


def aged(rng, tint, moss=0.3, foot=0.5, var=0.14):
    """Colour of old wood, stone, daub: blotchy, dark and damp below, moss on what looks up."""
    c = C(tint, rng.uniform(1 - var, 1.02)) if isinstance(tint, str) else tint
    s, g = V((rng.uniform(0, 90), rng.uniform(0, 90), 0)), C(MOSSY)

    def f(co, n=UP):
        k = (0.6 + 0.4 * smooth01(co.z / foot)) * (0.92 + 0.3 * noise.noise(co * 1.7 + s))
        return mixc(mulc(c, k), g, min(0.85, moss * (smooth01((n.z - 0.35) * 2 + noise.noise(co * 2.3 + s) * 1.1) + 0.5 * smooth01(0.7 - co.z * 1.6 + noise.noise(co * 1.6 - s)))))
    return f


def quad(m, q, uv, cols, mat, n=None):
    n = n or (q[1] - q[0]).cross(q[-1] - q[0]).normalized()
    m.face([m.v(p) for p in q], uv, cols, mat, [n] * len(q))


def board(m, rng, a, b, w, t, up=UP, tint=OLDWOOD, segs=2, wear=1.0, moss=0.25, taper_=1.0, mat="planks", col=None):
    """A hand-hewn board from a to b: w across, t thick along up, the grain lengthwise."""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    s = V(up).cross(d)
    s = (s if s.length > 1e-3 else (X if abs(d.x) < 0.9 else Y).cross(d)).normalized()
    u = d.cross(s)
    u0, sd, ln = rng.randrange(5) * 0.2 + 0.012, rng.uniform(0, 90), (b - a).length
    col = col or aged(rng, mulc(C(tint), 1.38), moss)
    rows = []
    for i in range(segs + 1):
        k = i / segs
        o = a + d * ln * k + (u * math.sin(sd + k * 4) + s * math.sin(sd * 2 + k * 3)) * 0.012 * wear * min(1, ln)
        ww = w / 2 * (1 + 0.1 * wear * noise.noise(V((k * 3, sd, 0)))) * (1 + (taper_ - 1) * k)
        rows.append([o - s * ww - u * t / 2, o + s * ww - u * t / 2, o + s * ww + u * t / 2, o - s * ww + u * t / 2])
    span = min(0.17, w * 0.7)
    for i, (x, y) in enumerate(zip(rows, rows[1:])):
        v0, v1 = sd + ln * i / segs / 1.5, sd + ln * (i + 1) / segs / 1.5
        for j, n in enumerate((-u, s, u, -s)):
            uu = u0 + (span if j % 2 == 0 else min(0.17, t * 0.7))
            q = [x[j], x[(j + 1) % 4], y[(j + 1) % 4], y[j]]
            quad(m, q, [(u0, v0), (uu, v0), (uu, v1), (u0, v1)], [col(p, n) for p in q], mat, n)
    for r_, n in ((rows[0][::-1], -d), (rows[-1], d)):
        quad(m, r_, [(u0, 0), (u0 + 0.1, 0), (u0 + 0.1, 0.03), (u0, 0.03)], [mulc(col(p, n), 1.15) for p in r_], mat, n)


def pole(m, rng, pts, r0, r1=None, tint=OLDWOOD, sides=6, mat="bark_thorn", caps=(None, "flat"), moss=0.25):
    """A stick with its bark, along points (or crooked between two)."""
    pts = [V(p) for p in pts]
    if len(pts) == 2:
        ln = (pts[1] - pts[0]).length
        pts = [pts[0], pts[0].lerp(pts[1], 0.35) + rand_unit(rng) * ln * 0.03, pts[0].lerp(pts[1], 0.7) + rand_unit(rng) * ln * 0.03, pts[1]]
    c = aged(rng, mulc(C(tint), 1.25), moss, 0.4)
    tube(m, pts, taper(len(pts), r0, r0 if r1 is None else r1), mat, sides=sides, colfn=lambda f, th, co: c(co, V((0, 0, math.sin(th) * 0.4))), cap0=caps[0], cap1=caps[1], cap_mat=mat, rng=rng)
    return pts


def cordage(m, a, b, r=0.008, sag=0.0, col="#8c8068", mat="detail", segs=4):
    a, b, c = V(a), V(b), C(col)
    segs = segs if sag else 1
    tube(m, [a.lerp(b, i / segs) - UP * sag * math.sin(math.pi * i / segs) for i in range(segs + 1)], [r] * (segs + 1), mat, sides=3 if r < 0.012 else 5, colfn=lambda f, th, co: c)


def tie(m, at, axis, r, turns=3, thick=0.008, col="#968a70", mat="detail"):
    ax = V(axis).normalized()
    s = ax.orthogonal().normalized()
    n = turns * 7
    c = C(col)
    tube(m, [V(at) + ax * (k / 7 - turns / 2) * thick * 1.8 + (Matrix.Rotation(k * math.tau / 7, 3, ax) @ s) * r for k in range(n + 1)], [thick] * (n + 1), mat, sides=3, colfn=lambda f, th, co: mulc(c, 0.8 + 0.25 * math.sin(f * 90)))


def shell(m, rows, mat, col, uv=1.2, closed=True, soft=False, v0=0.0):
    """Skin over rings of points (anticlockwise, going up = the outside is out). soft smooths across the rows too."""
    n = len(rows[0])
    per = [sum((r[(j + 1) % n] - r[j]).length for j in range(n if closed else n - 1)) for r in rows]
    rep = max(1, round(max(per) / uv)) if closed else max(per) / uv
    e = n if closed else n - 1

    def side(i, j):
        r = rows[i]
        return (r[(j + 1) % n] - r[j - 1]) if closed else (r[min(j + 1, n - 1)] - r[max(j - 1, 0)])
    vv = [v0]
    for a, b in zip(rows, rows[1:]):
        vv.append(vv[-1] + sum((b[j] - a[j]).length for j in range(0, n, 3)) / len(range(0, n, 3)) / uv)
    for i in range(len(rows) - 1):
        for j in range(e):
            k = (j + 1) % n
            q, w = [(i, j), (i, k), (i + 1, k), (i + 1, j)], [j, j + 1, j + 1, j]
            ns = []
            for a, b in q:
                up = (rows[min(a + 1, len(rows) - 1)][b] - rows[max(a - 1, 0)][b]) if soft else rows[i + 1][b] - rows[i][b]
                t = side(a, b)
                if t.length < 1e-5:
                    t = side(i if a != i else i + 1, b)
                nn = t.cross(up)
                ns.append(nn.normalized() if nn.length > 1e-9 else UP)
            pts = [rows[a][b] for a, b in q]
            m.face([m.v(p) for p in pts], [(w[c] / e * rep, vv[q[c][0]]) for c in range(4)], [col(p, nn, q[c][0], q[c][1]) for c, (p, nn) in enumerate(zip(pts, ns))], mat, ns)


def turned(m, at, prof, col, mat="detail", n=10, axis=UP, wob=0.0, seed=0.0):
    """Cheap turned body from [(radius, height)] with soft normals; col(k, co) by row."""
    q = V(axis).to_track_quat("Z", "Y").to_matrix()
    rows = [[V(at) + q @ (V((math.cos(j * math.tau / n) * r, math.sin(j * math.tau / n) * r, z)) * (1 + wob * noise.noise(V((math.cos(j * math.tau / n), math.sin(j * math.tau / n), z * 3 + seed))))) for j in range(n)] for r, z in prof]
    shell(m, rows, mat, lambda co, nn, i, j: col(i, co), 0.5, True, True)


# ---------------------------------------------------------------- roofs

class Hat:
    """The surface of a tall roof that bends like an old hat: point(angle, t 0..1), normal."""

    def __init__(self, spine, radius, plan=((0, 4.0), (0.35, 2.2), (1, 2.0)), aspect=(1, 1), wave=None):
        self.s, self.r, self.plan, self.aspect, self.wave = spline(spine, 6), radius, plan, aspect, wave

    def point(self, a, t, out=0.0):
        t = min(max(t, 0), 1)
        c, d = point_on(self.s, min(t, 0.9999))
        _, d2 = point_on(self.s, min(t + 0.06, 0.9999))
        n = UP.lerp((d + d2).normalized(), smooth01(t * 2.2)).normalized()
        u = (X - n * X.dot(n)).normalized()
        w = n.cross(u)
        p = lin(self.plan, t)
        k = (abs(math.cos(a)) ** p + abs(math.sin(a)) ** p) ** (-1 / p)
        r = lin(self.r, t) + out
        q = c + (u * math.cos(a) * self.aspect[0] + w * math.sin(a) * self.aspect[1]) * k * r
        return q + (self.wave(a, t) if self.wave else V())

    def normal(self, a, t):
        x = self.point(a + 0.05, t) - self.point(a - 0.05, t)
        y = self.point(a, min(1, t + 0.02)) - self.point(a, max(0, t - 0.02))
        return x.cross(y).normalized()

    __call__ = lambda self, u, v: self.point(u * math.tau, v)  # noqa: E731


def thatched(m, rng, hat, courses=10, sides=30, thick=0.17, tint="#dcd2bc", moss=0.6, rag=0.06, under=0.75, power=1.15):
    """Thatch in courses, each hanging a little over the one below, ragged at the eaves."""
    sd = V((rng.uniform(0, 90), rng.uniform(0, 90), 0))
    ts = [(k / courses) ** power for k in range(courses + 1)]
    A = [j * math.tau / sides for j in range(sides)]
    rows, kind = [[hat.point(a, 0.02).lerp(V((*hat.s[0].xy, hat.point(a, 0).z)), 1 - under) + UP * 0.02 for a in A]], [0]
    for k in range(courses):
        w = 1 - 0.8 * (k / courses) ** 1.4
        jag = [rag * w * (2.4 if k == 0 else 1.0) * (noise.noise(sd + V((math.cos(a) * 3, math.sin(a) * 3, k * 5.0))) + 0.5 * (-1) ** j) for j, a in enumerate(A)]
        rows.append([hat.point(a, max(0, ts[k] - 0.012), thick * w * (1.5 if k == 0 else 1)) - UP * (0.06 * w + jag[j]) for j, a in enumerate(A)])
        kind.append(1)
        rows.append([hat.point(a, ts[k] + (ts[k + 1] - ts[k]) * 0.3, thick * w * 1.05) for a in A])
        kind.append(2)
        rows.append([hat.point(a, ts[k + 1], 0) for a in A])
        kind.append(3)
    c, g = C(tint), C("#8aa070")

    def col(co, n, i, j):
        mm = moss * smooth01(noise.noise(co * 0.75 + sd) * 1.7 + 0.25 + 0.4 * (n.z - 0.4) + (0.25 if co.x < 0 else 0))
        k = {0: 0.2, 1: 0.62, 2: 1.1, 3: 0.5}[kind[i]] * (0.9 + 0.3 * noise.noise(co * 2.1 + sd))
        return mixc(mulc(c, k), mulc(g, k), mm)
    shell(m, rows, "thatch", col, 1.5)
    for k in range(int(sides * 1.6)):  # wisps that have come loose at the eaves
        a = rng.uniform(0, math.tau)
        p = hat.point(a, 0, thick * 0.9) + UP * 0.1
        d = (flat(a) * 0.35 - UP + rand_unit(rng) * 0.25).normalized()
        card(m, p, d, flat(a + math.pi / 2), rng.uniform(0.3, 0.5), 0.42, "grass_short", mulc(leafc("dead", rng), rng.uniform(0.6, 0.95)), normal=(flat(a) + UP * 0.4).normalized(), segs=1)


def tiles(m, rng, S, rows, cols, mat="slates", tint="#a8aeb0", lift=0.035, miss=0.03, slip=0.1, moss=0.5, closed=True, v0=0.0, v1=1.0, overlap=0.35, sides=True):
    """Slates or shakes laid one by one on a surface S(u, v); cols(v) = how many in a row."""
    sd = V((rng.uniform(0, 90), 0, 0))
    g = C(MOSSY, 1.1)
    for i in range(rows):
        va, vb = v0 + (v1 - v0) * i / rows, min(1.0, v0 + (v1 - v0) * (i + 1 + overlap) / rows)
        n = max(3, int(cols(va)))
        for j in range(n):
            if rng.random() < miss:
                continue
            u0, u1 = (j + 0.5 * (i % 2)) / n, (j + 1 + 0.5 * (i % 2)) / n
            if not closed:
                u0, u1 = min(1, max(0, u0 - 0.25 / n)), min(1, max(0, u1 - 0.25 / n))
                if u1 - u0 < 0.25 / n:
                    continue
            g_ = (u1 - u0) * 0.04
            sl = rng.uniform(-1, 1) * slip * (vb - va) * 0.5
            q = [S(u0 + g_, max(0, va + sl)), S(u1 - g_, max(0, va + sl * 0.3 + rng.uniform(-0.1, 0.1) * (vb - va))), S(u1 - g_, vb), S(u0 + g_, vb)]
            nn = (q[1] - q[0]).cross(q[3] - q[0])
            if nn.length < 1e-7:
                continue
            nn.normalize()
            up = lift * rng.uniform(0.8, 1.5)
            top = [q[0] + nn * up, q[1] + nn * up * rng.uniform(0.7, 1.2), q[2] + nn * 0.006, q[3] + nn * 0.006]
            mm = moss * smooth01(noise.noise((q[0]) * 0.9 + sd) * 2 + 0.2)
            c = mixc(C(tint, rng.uniform(0.66, 1.08)), g, mm)
            if mat == "slates":
                a, b = rng.randrange(20) / 20 + 0.02, rng.randrange(10) / 10 + 0.015
                uv = [(a, b), (a + 0.08, b), (a + 0.08, b + 0.075), (a, b + 0.075)]
            else:
                a, b = rng.randrange(5) * 0.2 + rng.uniform(0.01, 0.05), rng.random()
                uv = [(a, b), (a + 0.13, b), (a + 0.13, b + 0.3), (a, b + 0.3)]
            quad(m, top, uv, [c, c, mulc(c, 0.55), mulc(c, 0.55)], mat, nn)
            dk = [mulc(c, 0.5)] * 4
            quad(m, [q[0] - nn * 0.01, q[1] - nn * 0.01, top[1], top[0]], [(uv[0][0], uv[0][1]), (uv[1][0], uv[1][1]), (uv[1][0], uv[1][1] + 0.01), (uv[0][0], uv[0][1] + 0.01)], [mulc(c, 0.75)] * 4, mat)
            if sides:
                quad(m, [q[1], q[2], top[2], top[1]], uv, dk, mat)
                quad(m, [q[3], q[0], top[0], top[3]], uv, dk, mat)


def masonry(m, rng, S, rows, cols, col, th=0.05):
    """Rough courses, every stone its own face and tone, dark joints between."""
    for i in range(rows):
        n = cols(i / rows)
        cut = [(j + rng.uniform(-0.22, 0.22) + 0.5 * (i % 2)) / n for j in range(n)]
        for j in range(n):
            u0, u1 = cut[j] + 0.0025, (cut[j + 1] if j + 1 < n else cut[0] + 1) - 0.0025
            g = 0.06 / rows
            v0, v1 = (i + rng.uniform(0.02, 0.08)) / rows, (i + 1 - rng.uniform(0.02, 0.08)) / rows
            q = [S(u0, v0), S(u1, v0), S(u1, v1), S(u0, v1)]
            nn = (q[1] - q[0]).cross(q[3] - q[0]).normalized()
            c = sum(q, V()) / 4
            t = th * rng.uniform(0.3, 1.2)
            top = [p.lerp(c, 0.1) + nn * t + rand_unit(rng) * 0.012 for p in q]
            k, a, b = rng.uniform(0.72, 1.12), rng.random(), rng.random()
            uv = lambda p: (a + (p - c).dot((q[1] - q[0]).normalized()) / 1.6, b + (p.z - c.z) / 1.6)  # noqa: E731
            quad(m, top, [uv(p) for p in top], [mulc(col(p, nn), k) for p in top], "stone_block")
            for e in range(4):
                f = (e + 1) % 4
                w = [q[e], q[f], top[f], top[e]]
                quad(m, w, [uv(p) for p in w], [mulc(col(p, nn), k * (0.95 if e == 2 else 0.6)) for p in w], "stone_block")


def lining(m, S, nu, nv, mat="planks", col=(0.05, 0.048, 0.045), closed=True, both=True, v1=1.0):
    """What lies under the slates: dark, so that a missing one is a dark gap. both = also seen from inside."""
    rows = [[S(j / nu, v1 * i / nv) for j in range(nu + (0 if closed else 1))] for i in range(nv + 1)]
    shell(m, rows, mat, lambda co, n, i, j: col, 1.0, closed)
    if both:
        shell(m, [[p - UP * 0.03 for p in r[::-1]] for r in rows], mat, lambda co, n, i, j: col, 1.0, closed)


# ---------------------------------------------------------------- walls, windows, doors

class Room:
    """A storey between two outlines (anticlockwise), side i from corner i to i + 1. at(i, s, t) = a point on that wall."""

    def __init__(self, low, high):
        self.lo, self.hi = [V(p) for p in low], [V(p) for p in high]
        self.n = len(self.lo)

    def at(self, i, s, t, out=0.0):
        j = (i + 1) % self.n
        return self.lo[i].lerp(self.lo[j], s).lerp(self.hi[i].lerp(self.hi[j], s), t) + self.out(i) * out

    def out(self, i):
        j = (i + 1) % self.n
        return ((self.lo[j] - self.lo[i]).cross(self.hi[i] - self.lo[i])).normalized()

    def width(self, i):
        return (self.lo[(i + 1) % self.n] - self.lo[i]).length


def rect(w, d, z, x=0.0, y=0.0):
    """side 0 = front (-Y), 1 = right, 2 = back, 3 = left"""
    return [V((x - w / 2, y - d / 2, z)), V((x + w / 2, y - d / 2, z)), V((x + w / 2, y + d / 2, z)), V((x - w / 2, y + d / 2, z))]


def ngon(n, r, z, x=0.0, y=0.0, a0=None):
    a0 = -math.pi / 2 - math.pi / n if a0 is None else a0
    return [V((x + math.cos(a0 + k * math.tau / n) * r, y + math.sin(a0 + k * math.tau / n) * r, z)) for k in range(n)]


def daubed(m, rng, room, tint="#c0bcae", studs=2, brace=True, post=0.17, frame="#5c544c", mid=True, skip=()):
    """Timber frame with daub between."""
    col = aged(rng, tint, 0.12, 1.4)
    for i in range(room.n):
        nu, nv = 3, 3
        rows = [[room.at(i, a / nu, b / nv) for a in range(nu + 1)] for b in range(nv + 1)]
        zz = room.lo[i].z
        shell(m, rows, "plaster", lambda co, n, a, b: mulc(col(co, n), 0.72 + 0.28 * smooth01((co.z - zz) / 0.8) - 0.2 * (a == nv)), 2.2, False, v0=rng.random())
        w = room.width(i)
        board(m, rng, room.at(i, 0, -0.02), room.at(i, 0, 1.02), post * 1.1, post * 1.1, room.out(i) + room.out(i - 1), frame, 2)
        for t in (0.02, 0.98):
            board(m, rng, room.at(i, 0, t), room.at(i, 1, t), post * 0.95, 0.12, room.out(i), frame, 2)
        if i in skip:
            continue
        if mid:
            board(m, rng, room.at(i, 0, 0.52), room.at(i, 1, 0.5 + rng.uniform(-0.04, 0.04)), post * 0.75, 0.09, room.out(i), frame, 2)
        for k in range(studs):
            s = (k + 1) / (studs + 1) + rng.uniform(-0.03, 0.03)
            board(m, rng, room.at(i, s, 0), room.at(i, s + rng.uniform(-0.02, 0.02), 1), post * 0.75, 0.09, room.out(i), frame, 2)
        if brace:
            f = rng.random() < 0.5
            board(m, rng, room.at(i, 0.02 if f else 0.98, 0.5), room.at(i, 0.3 if f else 0.7, 0.98), post * 0.7, 0.08, room.out(i), frame, 2)


def boarded(m, rng, room, tints=WOODS, w=0.3, skip=(), post=0.16, only=None):
    """Upright boards, no two alike, some mended; corner posts."""
    for i in range(room.n):
        if only is not None and i not in only:
            continue
        rows = [[room.at(i, a, b, -0.03) for a in (0, 0.5, 1)] for b in (0, 0.5, 1)]
        shell(m, rows, "planks", lambda co, n, a, b: (0.04, 0.038, 0.035), 1, False)
        n = max(2, round(room.width(i) / w))
        for k in range(n):
            s = (k + 0.5) / n
            lo, hi = -0.03 + rng.uniform(-0.03, 0.02), 1.0
            board(m, rng, room.at(i, s, lo), room.at(i, s + rng.uniform(-0.015, 0.015), hi), room.width(i) / n * rng.uniform(0.92, 1.0), 0.05, room.out(i), rng.choice(tints), 2, 1.2)
        board(m, rng, room.at(i, 0, -0.04), room.at(i, 0, 1.02), post, post, room.out(i) + room.out(i - 1), "#5c544c", 2)
        for _ in range(1):
            s = rng.uniform(0.15, 0.6)
            t = rng.uniform(0.25, 0.8)
            board(m, rng, room.at(i, s, t, 0.045), room.at(i, s + 0.3, t + rng.uniform(-0.05, 0.05), 0.045), 0.17, 0.03, room.out(i), PALE, 1)


def axes(out):
    out = V(out).normalized()
    r = UP.cross(out).normalized()
    return r, out.cross(r).normalized(), out


def window(m, rng, c, out, w=0.6, h=0.7, nx=2, ny=3, lit=True, shutters=True, sill=True, tint="#5a5148", open_=(0.9, 0.35)):
    """Small panes in a crooked frame; behind some of them somebody has lit a candle."""
    r, u, o = axes(out)
    c = V(c)
    at = lambda x, z, y=0.0: c + r * x + u * z + o * y  # noqa: E731
    quad(m, [at(-w / 2, -h / 2, 0.03), at(w / 2, -h / 2, 0.03), at(w / 2, h / 2, 0.03), at(-w / 2, h / 2, 0.03)], [(0.1, 0.1), (0.2, 0.1), (0.2, 0.2), (0.1, 0.2)], [NIGHT] * 4, "planks", o)
    for i in range(nx):
        for j in range(ny):
            if lit and not (i == nx - 1 and j == ny - 1 and nx * ny > 3):
                x0, x1, z0, z1 = -w / 2 + w * i / nx, -w / 2 + w * (i + 1) / nx, -h / 2 + h * j / ny, -h / 2 + h * (j + 1) / ny
                g = 0.022
                quad(m, [at(x0 + g, z0 + g, 0.04), at(x1 - g, z0 + g, 0.04), at(x1 - g, z1 - g, 0.04), at(x0 + g, z1 - g, 0.04)], [(0, 0), (0.1, 0), (0.1, 0.1), (0, 0.1)], [C("#ffd9a0", 0.75 + 0.25 * rng.random())] * 4, "glow_candle", o)
    for i in range(1, nx):
        x = -w / 2 + w * i / nx
        board(m, rng, at(x, -h / 2, 0.05), at(x, h / 2, 0.05), 0.03, 0.03, o, "#3c3630", 1, 0)
    for j in range(1, ny):
        z = -h / 2 + h * j / ny
        board(m, rng, at(-w / 2, z, 0.05), at(w / 2, z, 0.05), 0.03, 0.03, o, "#3c3630", 1, 0)
    for s in (-1, 1):
        board(m, rng, at(s * (w / 2 + 0.03), -h / 2 - 0.05, 0.05), at(s * (w / 2 + 0.03), h / 2 + 0.05, 0.05), 0.09, 0.1, o, tint, 1)
        if shutters:
            a = open_[(s + 1) // 2]
            hinge = at(s * (w / 2 + 0.07), 0, 0.09)
            d = (r * s * math.cos(a) + o * math.sin(a)).normalized()
            nn = (o * math.cos(a) - r * s * math.sin(a)).normalized()
            dz = u * (h / 2 + 0.02)
            for k in (0.25, 0.75):
                q = hinge + d * w * 0.52 * k
                board(m, rng, q - dz, q + dz * rng.uniform(0.95, 1.05), w * 0.25, 0.03, nn, "#6a6e62", 1)
            board(m, rng, hinge + dz * 0.5 + nn * 0.025, hinge + d * w * 0.5 + dz * 0.6 + nn * 0.025, 0.07, 0.02, nn, "#4e4a42", 1)
    board(m, rng, at(-w / 2 - 0.12, h / 2 + 0.07, 0.07), at(w / 2 + 0.12, h / 2 + 0.05, 0.07), 0.11, 0.13, o, tint, 1)
    if sill:
        board(m, rng, at(-w / 2 - 0.12, -h / 2 - 0.05, 0.1), at(w / 2 + 0.12, -h / 2 - 0.07, 0.1), 0.24, 0.06, u, tint, 1)


def roundwindow(m, rng, c, out, r0=0.4, lit=True, tint="#564d44", spokes=6):
    r, u, o = axes(out)
    c = V(c)
    at = lambda a, q, y=0.0: c + (r * math.cos(a) + u * math.sin(a)) * q + o * y  # noqa: E731
    n = spokes * 2
    for k in range(n):
        a, b = k * math.tau / n, (k + 1) * math.tau / n
        quad(m, [at(a, 0, 0.02), at(a, r0, 0.02), at(b, r0, 0.02)], [(0.1, 0.1), (0.12, 0.1), (0.1, 0.12)], [NIGHT] * 3, "planks", o)
    for k in range(spokes):
        a, b = k * math.tau / spokes + 0.08, (k + 1) * math.tau / spokes - 0.08
        md = (a + b) / 2
        if lit and k != 1:
            for q0, q1 in ((0.17, 0.5), (0.58, 0.94)):
                pts = [at(a + 0.03 / q0 * 0.3, r0 * q0, 0.03), at(a, r0 * q1, 0.03), at(md, r0 * q1, 0.03), at(b, r0 * q1, 0.03), at(b - 0.03 / q0 * 0.3, r0 * q0, 0.03)]
                quad(m, pts, [(0, 0)] * 5, [C("#ffd9a0", 0.75 + 0.25 * rng.random())] * 5, "glow_candle", o)
        board(m, rng, at(a - 0.08, 0, 0.04), at(a - 0.08, r0, 0.04), 0.03, 0.03, o, "#3c3630", 1, 0)
    for q, rr in ((r0 * 0.54, 0.014), (r0 * 1.04, 0.06)):
        pts = [at(k * math.tau / 14, q * (1 + 0.03 * math.sin(k * 2.7)), 0.04) for k in range(15)]
        cc = aged(rng, tint, 0.3)
        tube(m, pts, [rr] * 15, "planks", sides=5, colfn=lambda f, th, co: cc(co))


def door(m, rng, c, out, w=0.85, h=1.8, tint="#5e6458", ajar=0.0, frame="#564d44", hatch=True):
    """Round-headed plank door on long straps; c = middle of its threshold."""
    r, u, o = axes(out)
    c = V(c)
    at = lambda x, z, y=0.0: c + r * x + u * z + o * y  # noqa: E731
    head = lambda x: h - w * 0.5 + math.sqrt(max(0, (w * 0.5) ** 2 - x * x))  # noqa: E731
    n = 8
    arc = [(-w / 2, 0)] + [(-w / 2 * math.cos(math.pi * k / n), h - w / 2 + w / 2 * math.sin(math.pi * k / n)) for k in range(n + 1)] + [(w / 2, 0)]
    for (x0, z0), (x1, z1) in zip(arc, arc[1:]):  # the dark behind, and the frame
        quad(m, [at(0, h * 0.4, 0.015), at(x1, z1, 0.015), at(x0, z0, 0.015)], [(0.1, 0.1), (0.12, 0.1), (0.1, 0.12)], [NIGHT] * 3, "planks", o)
        k0, k1 = 1.09, 1.09
        board(m, rng, at(x0 * k0, z0 + (0.06 if z0 > 0 else -0.05), 0.05), at(x1 * k1, z1 + (0.06 if z1 > 0 else -0.05), 0.05), 0.13, 0.15, o, frame, 1, 0.5)
    leaf = M()
    k = 4
    for i in range(k):
        x = w * (i + 0.5) / k
        board(leaf, rng, (x, 0, 0.02), (x, 0, head(x - w / 2) - 0.02), w / k * 0.97, 0.05, -Y, tint, 1, 0.6)
    for z in (0.3, 0.68):
        board(leaf, rng, (0.0, -0.035, h * z), (w * 0.85, -0.035, h * z + 0.02), 0.07, 0.02, -Y, "#38342f", 1, taper_=0.4)
    if hatch:
        quad(leaf, [V((w * 0.38, -0.03, h * 0.78)), V((w * 0.62, -0.03, h * 0.78)), V((w * 0.6, -0.03, h * 0.86)), V((w * 0.4, -0.03, h * 0.86))], [(0.1, 0.1)] * 4, [NIGHT] * 4, "planks", -Y)
    board(leaf, rng, (w * 0.86, -0.06, h * 0.42), (w * 0.86, -0.06, h * 0.52), 0.04, 0.05, -Y, "#2e2b28", 1)
    q = Matrix((r, -o, u)).transposed()
    into(m, leaf, at(-w / 2, 0, 0.06), q @ Matrix.Rotation(-ajar, 3, "Z"))


def stones(m, rng, pts, size=0.24, mat="stone_block", moss=0.5, flat_=0.6, tint="#b8b8b0"):
    """Rough stones at the given places."""
    for p in pts:
        s = size * rng.uniform(0.75, 1.2)
        place(m, _bm_box((s, s * rng.uniform(0.7, 0.95), s * flat_), s * 0.3, 1, s * 0.09, rng), mat, V(p), (rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), rng.uniform(0, 3)), aged(rng, tint, moss, 0.4), uv=1.3, sharp=0.7)


def cobble(m, rng, size, at, moss=0.5):
    """A small worn stone, cheap."""
    x, y, z = size
    place(m, _bm_box((x, y, z * 0.75), min(size) * 0.42, 1, min(size) * 0.12, rng), "granite", V(at) + UP * z * 0.4, (rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), rng.uniform(0, 3)), aged(rng, "#b0b0a6", moss, 0.3), uv=1.6, sharp=0.9)


def front(m, x, z, w=0.09):
    """The foremost point of what is built, near x and z."""
    near = sorted((v for v in m.verts if abs(v.x - x) < w and abs(v.z - z) < w), key=lambda v: v.y)
    return V((x, near[0].y if near else 0, z))


def stack(m, rng, pts, r0, r1, pots=2, tint="#b4b2a8", mat="stone_block", course=0.26, squash=0.85, cap=True, wake=None):
    """A chimney of fieldstone along a crooked line: courses that do not quite lie on each other, a slab over the mouth."""
    ln = sum((V(b) - V(a)).length for a, b in zip(pts, pts[1:]))
    line = spline(pts, 8)
    n = int(ln / course)
    c = aged(rng, tint, 0.4, 0.5)
    rows, dark = [], []
    for k in range(n):
        p, d = point_on(line, k / n)
        p2, _ = point_on(line, min(0.9999, (k + 0.9) / n))
        r = r0 + (r1 - r0) * min(1, k / n * 1.4)
        grow = 1.22 if cap and k == n - 1 else 1.0
        off, tw = V((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)) * 0.035, rng.uniform(-0.09, 0.09)
        j = [rng.uniform(0.95, 1.06) for _ in range(8)]
        for q, e in ((p, 0.97), (p2, 1.0)):
            rows.append([q + off + V((math.cos(a + tw) * r * grow * (1.12 if i % 2 == 0 else 1.18) * j[i] * e, math.sin(a + tw) * r * grow * (1.12 if i % 2 == 0 else 1.18) * j[i] * e * squash, 0)) for i, a in enumerate([math.pi / 8 + i * math.pi / 4 + (0.22 if i % 2 else -0.22) for i in range(8)])])
            dark.append(k)
    var = [rng.uniform(0.72, 1.08) for _ in range(n)]
    top = rows[-1]
    mid = sum(top, V()) / 8
    rows.append([mid.lerp(p, 0.55) for p in top])
    dark.append(-1)
    rows.append([mid.lerp(p, 0.5) - UP * 0.25 for p in top])
    dark.append(-2)
    shell(m, rows, mat, lambda co, nn, i, j: mulc(C("#1a1815") if dark[i] == -2 else c(co, nn), 1 if dark[i] < 0 else var[dark[i]] * (0.85 if nn.z < -0.3 else 1)), 1.3)
    for k in range(pots):
        x = (k - (pots - 1) / 2) * r1 * 0.95
        q = mid + V((x, rng.uniform(-0.03, 0.03), -0.08))
        h, r = rng.uniform(0.3, 0.55), r1 * 0.34
        t = C("#8c6a58", rng.uniform(0.7, 0.9))
        turned(m, q, [(r * 1.1, 0), (r, h * 0.2), (r * 0.8, h * 0.8), (r * 1.05, h * 0.92), (r, h), (r * 0.65, h), (r * 0.6, h * 0.6)], lambda i, co: mulc(t, (0.7, 0.9, 1, 1, 1, 0.3, 0.1)[i]), "detail", 8, (UP + rand_unit(rng) * 0.12).normalized())
    return mid


# ---------------------------------------------------------------- growth

def shroom(m, rng, at, up=UP, h=0.2, r=0.12, cap=None, mat="detail", sides=9):
    """A toadstool, dull and a bit eaten."""
    at, up = V(at), V(up).normalized()
    ax = (up * 0.5 + UP * 0.8 + rand_unit(rng) * 0.25).normalized()
    c, st = C(cap or rng.choice(CAPS), rng.uniform(0.85, 1.1)), C(STEM)
    mid = at + up * h * 0.5 + ax * h * 0.1
    top = mid + ax * h * 0.45
    tube(m, [at - up * h * 0.15, mid, top], [r * 0.24, r * 0.18, r * 0.15], mat, sides=5, colfn=lambda f, th, co: mulc(st, 0.55 + 0.45 * f))
    turned(m, top, [(r * 0.12, r * 0.06), (r * 0.95, -r * 0.14), (r, -r * 0.04), (r * 0.8, r * 0.26), (r * 0.42, r * 0.5), (0.001, r * 0.6)],
           lambda i, co: [mulc(st, 0.35), mulc(st, 0.75), mulc(c, 1.15), c, mulc(c, 0.9), mulc(c, 0.75)][i], mat, sides, ax, 0.08, rng.uniform(0, 50))


def shrooms(m, rng, at, up=UP, n=4, spread=0.25, size=(0.1, 0.22), cap=None):
    up = V(up).normalized()
    a = up.orthogonal().normalized()
    b = up.cross(a)
    for _ in range(n):
        s = rng.uniform(*size)
        shroom(m, rng, V(at) + (a * rng.gauss(0, 1) + b * rng.gauss(0, 1)) * spread * 0.5, up, s * rng.uniform(1.1, 1.8), s * rng.uniform(0.7, 1), cap)


def grass(m, rng, pts, n=10, spread=0.25, size=(0.35, 0.7), cells=("grass_tall", "grass_short", "grass_tall", "fern", "plant_leaves"), tone="grass"):
    """Weeds at the foot of things (all in the one leaf picture)."""
    for _ in range(n):
        p = V(rng.choice(pts)) + V((rng.uniform(-spread, spread), rng.uniform(-spread, spread), 0))
        cell = rng.choice(cells)
        s = rng.uniform(*size)
        for _ in range(2):
            d = (UP + WIND * 0.15 + rand_unit(rng) * 0.35).normalized()
            card(m, p - UP * 0.04, d, rand_unit(rng), s, s * 0.95, cell, mulc(leafc(tone, rng), rng.uniform(0.6, 0.85)), normal=(UP * 0.85 + d * 0.15), segs=1, ao_tip=0.6)


def sprout(m, rng, at, n=3, s=0.4, cell="fern", tone="fern", up=UP):
    for _ in range(n):
        d = (V(up) + rand_unit(rng) * 0.7).normalized()
        k = s * rng.uniform(0.7, 1.2)
        card(m, V(at) - d * 0.03, d, rand_unit(rng), k, k, cell, mulc(leafc(tone, rng), rng.uniform(0.6, 0.85)), normal=(UP * 0.7 + d * 0.3), segs=2, sag=-UP * 0.25, ao_tip=0.6)


def ivy(m, rng, at, out, n=6, spread=0.4, ln=(0.5, 0.9), tone="ivy"):
    r, u, o = axes(out)
    for _ in range(n):
        p = V(at) + r * rng.gauss(0, spread) + o * rng.uniform(0.02, 0.09)
        k = rng.uniform(*ln)
        card(m, p, (-UP + r * rng.uniform(-0.4, 0.4) + o * 0.1).normalized(), r, k, k * 0.75, "ivy", mulc(leafc(tone, rng), rng.uniform(0.7, 1.05)), normal=(o + UP * 0.6).normalized(), segs=2, sag=o * 0.08)


# ---------------------------------------------------------------- household

def gourd(m, rng, at, r=0.16, tint=None, lit="glow_witch", face=(0, -1, 0), tall=1.35, hang=None):
    """A bottle gourd with two slits cut in it and a pale light inside: the witches' lamp."""
    at, c = V(at), C(tint or rng.choice(("#7c8c6c", "#8c9880", "#6c7a54")))
    n, ph = 16, rng.uniform(0, 6)
    prof = [(0.25, -0.78), (0.72, -0.62), (0.98, -0.2), (0.92, 0.2), (0.6, 0.55), (0.36, 0.8), (0.3, 1.0), (0.16, 1.14)]
    f = V(face).normalized()
    yaw = math.atan2(f.y, f.x)
    rows = [[at + V((math.cos(a) * q * r * (0.93 + 0.07 * math.cos(a * 8)), math.sin(a) * q * r * (0.93 + 0.07 * math.cos(a * 8)), z * r * tall)) for a in [yaw + j * math.tau / n for j in range(n)]] for q, z in prof]
    shell(m, rows, "rind", lambda co, nn, i, j: mulc(c, (0.55, 0.65, 0.85, 1, 1, 0.95, 0.8, 0.6)[i] * (1.05 if j % 2 == 0 else 0.8)), 0.6, True, True)
    top = at + UP * r * tall * 1.12
    d = flat(ph)
    tube(m, [top, top + UP * r * 0.25 + d * r * 0.08, top + UP * r * 0.35 + d * r * 0.4], [r * 0.12, r * 0.09, r * 0.05], "rind", sides=5, colfn=plain("#6c6a50"))
    if lit:
        s = UP.cross(f).normalized()
        for sx, w, z, tw in ((-0.4, 0.2, 0.05, 0.3), (0.4, 0.2, 0.05, -0.3), (0, 0.13, -0.36, 0)):
            o = f * math.sqrt(1 - sx * sx) * (0.98 if z > -0.2 else 0.9) + s * sx
            t = UP.cross(o).normalized()
            p = at + o * r * 1.01 + UP * z * r * tall
            quad(m, [p - t * r * w - UP * r * tw * 0.25, p - UP * r * 0.1, p + t * r * w + UP * r * tw * 0.25, p + UP * r * 0.13], [(0, 0), (0.1, 0), (0.1, 0.1), (0, 0.1)], [C("#e4f4c4")] * 4, lit, o)
    if hang:
        cordage(m, top + UP * r * 0.2, V(hang), 0.007)


GLASS = ("#8ca094", "#7c8c78", "#94907c", "#788890")
FILL = ("#4a5438", "#5c4a38", "#6a6450", "#3c4a48", "#5a3c36", "#4c4454")


def jar(m, rng, at, r=0.08, h=0.2, fill=None, glass=None, top=None, glow=False, n=9):
    """Thick old glass; what is in it shows as a dark band. top = cloth / cork / wax."""
    at, g, f = V(at), C(glass or rng.choice(GLASS)), C(fill or rng.choice(FILL))
    lv = rng.uniform(0.45, 0.75)
    prof = [(r * 0.75, 0), (r, h * 0.07), (r * 1.02, h * lv), (r * 1.02, h * (lv + 0.02)), (r * 0.98, h * 0.78), (r * 0.72, h * 0.9), (r * 0.74, h)]
    turned(m, at, prof, lambda i, co: (mulc(f, 0.6), f, mulc(f, 1.2), g, mulc(g, 1.1), g, mulc(g, 0.8))[i], "gloss_wet", n, wob=0.03, seed=at.x * 7)
    top = top or rng.choice(("cloth", "cork", "wax", "cloth"))
    q = at + UP * h
    if top == "cloth":
        c = C(rng.choice(("#a89c86", "#8c8478", "#7c5048", "#74807c")), rng.uniform(0.8, 1))
        turned(m, q, [(r * 1.12, -h * 0.17), (r * 0.8, -h * 0.06), (r * 0.8, 0.004), (r * 0.5, 0.018), (0.001, 0.02)], lambda i, co: mulc(c, (0.65, 0.8, 1, 1.05, 1.05)[i]), "detail", n, wob=0.2, seed=at.y * 9)
    else:
        c = C("#a08a68" if top == "cork" else "#6e3a34")
        turned(m, q, [(r * 0.62, -0.005), (r * 0.68, h * 0.1), (0.001, h * 0.11)], lambda i, co: mulc(c, (0.6, 0.95, 1)[i]), "detail", 7)
    if glow:
        ball(m, at + UP * h * lv * 0.55 + V((0, -r * 0.75, 0)), r * 0.38, C("#d8f0b0"), "glow_witch", 1.1, 1)


def bottle(m, rng, at, axis=UP, r=0.05, h=0.26, tint=None, n=8, cork=True):
    c = C(tint or rng.choice(("#54685a", "#5c6c78", "#7c6c50", "#6c7c68", "#485c50")), rng.uniform(0.85, 1.15))
    turned(m, at, [(0.001, 0), (r * 0.9, 0.0), (r, h * 0.08), (r, h * 0.5), (r * 0.4, h * 0.72), (r * 0.34, h * 0.95), (r * 0.46, h), (0.001, h)], lambda i, co: mulc(c, (0.5, 0.6, 0.8, 1.1, 1.25, 1.1, 1.0, 0.3)[i]), "gloss_wet", n, axis)
    if cork:
        ax = V(axis).normalized()
        tube(m, [V(at) + ax * h * 0.97, V(at) + ax * h * 1.08], [r * 0.3, r * 0.36], "detail", sides=5, colfn=plain("#a08a68"), cap1="flat", cap_mat="detail")


def crock(m, rng, at, r=0.12, h=0.22, tint="#8c7c68", lid=True, n=11):
    c = C(tint, rng.uniform(0.85, 1.05))
    prof = [(r * 0.7, 0), (r, h * 0.35), (r * 0.98, h * 0.7), (r * 0.78, h * 0.92), (r * 0.88, h)] + ([(r * 0.86, h * 1.03), (r * 0.3, h * 1.12), (r * 0.12, h * 1.14), (r * 0.18, h * 1.25), (0.001, h * 1.28)] if lid else [(r * 0.74, h), (r * 0.7, h * 0.75), (0.001, h * 0.72)])
    turned(m, at, prof, lambda i, co: mulc(c, (0.6, 0.8, 1.05, 0.8, 1.05, 1, 1, 0.8, 1, 1)[i] if lid else (0.6, 0.8, 1.05, 0.8, 1.05, 0.6, 0.25, 0.2)[i]), "detail", n)


def wax(m, rng, at, h=0.12, r=0.025, lit="glow_candle", tint="#c8bfa4"):
    """A dripped candle; a flame no bigger than a thumb."""
    at, c = V(at), C(tint)
    turned(m, at, [(r * 1.9, 0), (r * 1.3, h * 0.1), (r * 0.95, h * 0.5), (r * 1.05, h * 0.92), (r * 0.7, h), (0.001, h * 0.95)], lambda i, co: mulc(c, (0.55, 0.65, 0.85, 1.05, 1.1, 0.8)[i]), "detail", 7, (UP + rand_unit(rng) * 0.06).normalized(), 0.12, at.x * 20 + at.y)
    if lit:
        turned(m, at + UP * h, [(0.001, 0), (0.010, 0.014), (0.008, 0.028), (0.001, 0.055)], lambda i, co: C("#ffe0a8"), lit, 5)


def bunch(m, rng, at, ln=0.34, cell="nettle", tone="sage", n=4, wide=0.6, col=None):
    """Herbs tied by their stalks, hanging heads down."""
    at = V(at)
    for k in range(n):
        d = (-UP + rand_unit(rng) * 0.2).normalized()
        a = k * math.pi / n
        card(m, at, d, (math.cos(a), math.sin(a), 0), ln * rng.uniform(0.85, 1.1), ln * wide, cell, mulc(col or leafc(tone, rng), rng.uniform(0.75, 1.05)), normal=(UP * 0.5 + flat(a) * 0.5), segs=1, ao_tip=0.8)
    tube(m, [at + UP * 0.03, at - UP * 0.05], [0.016, 0.022], "detail", sides=5, colfn=plain("#8c8068"))


BUNCHES = (("nettle", "sage"), ("plant_leaves", "dead"), ("willow", "sage"), ("birch", "gloom"), ("fern", "dead"), ("hop", "hop"), ("barley", "barley_pale"), ("twigs", "mauve"))


def anybunch(m, rng, at, ln=0.34, k=None):
    c, t = BUNCHES[(rng.randrange(99) if k is None else k) % len(BUNCHES)]
    bunch(m, rng, at, ln, c, t)


def roots(m, rng, at, n=4, ln=0.22, tint="#94826a"):
    """Roots tied in a bundle: forked, a little like legs."""
    for _ in range(n):
        p = V(at) + V((rng.uniform(-0.04, 0.04), rng.uniform(-0.03, 0.03), 0))
        k = ln * rng.uniform(0.8, 1.15)
        c = grade(tint, "#5c5040")
        fork = p - UP * k * 0.5
        tube(m, [p + UP * 0.02, p - UP * k * 0.15, fork], [0.012, 0.026, 0.02], "detail", sides=6, colfn=c)
        for s in (-1, 1):
            tube(m, [fork, fork + V((s * 0.03, rng.uniform(-0.02, 0.02), -k * 0.25)), fork + V((s * 0.025, 0, -k * 0.55))], [0.016, 0.01, 0.003], "detail", sides=4, colfn=c)


def besom(m, rng, a, b, tint=PALE, bush=0.5, n=26, r=0.017, mat="bark_thorn", twig="#7c6e5c"):
    """A birch broom, the handle from a to b, the twigs beyond b."""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    s = d.orthogonal().normalized()
    w = d.cross(s)
    pole(m, rng, [a, a.lerp(b, 0.3) + s * 0.02, a.lerp(b, 0.7) - s * 0.02, b + d * 0.1], r, r * 1.1, tint, 6, mat, ("flat", None), 0.05)
    sw = rand_unit(rng) * 0.05
    for k in range(n):
        g = k * 2.4
        q = math.sqrt((k + 0.5) / n)
        o = s * math.cos(g) + w * math.sin(g)
        ln = bush * rng.uniform(0.82, 1.08)
        c = C(twig, rng.uniform(0.65, 1.1))
        tube(m, [b - d * 0.05 + o * q * 0.04, b + d * ln * 0.35 + o * q * 0.075, b + d * ln + o * (q * 0.13 + 0.01) + sw], [0.008, 0.009, 0.003], mat, sides=3, colfn=lambda f, th, co: mulc(c, 0.7 + 0.4 * f))
    turned(m, b - d * 0.07, [(r, 0), (0.05, 0.03), (0.062, 0.12), (0.06, 0.22)], lambda i, co: C(twig, (0.5, 0.7, 0.8, 0.7)[i]), mat, 8, d)
    for z in (0.02, 0.1):
        tie(m, b + d * z, d, 0.062 + z * 0.1, 2, 0.008, "#a09478")


def hatlet(m, rng, at, r=0.3, h=0.5, tint="#4c4a48", band="#6e3a34", axis=UP, flop=1.0):
    """A crooked felt hat."""
    ax = V(axis).normalized()
    s = ax.orthogonal().normalized()
    a0 = rng.uniform(0, 6)
    side = Matrix.Rotation(a0, 3, ax) @ s
    c = C(tint)
    at = V(at)
    H = [(1.0, 0.0, -0.02), (0.98, 0.012, 0.0), (0.56, 0.03, 0.0), (0.51, 0.06, 0), (0.525, 0.06, 0), (0.5, 0.15, 0), (0.485, 0.15, 0), (0.36, 0.42, 0.04), (0.3, 0.5, 0.05), (0.27, 0.66, 0.15), (0.16, 0.84, 0.36), (0.05, 0.9, 0.62)]
    rows = []
    for q, z, o in H:
        rows.append([at + ax * (z * h + (0.09 * r * math.sin(2 * j * math.tau / 14 + a0) if q > 0.9 else 0)) + side * o * h * flop + (Matrix.Rotation(j * math.tau / 14, 3, ax) @ s) * q * r * (1 + 0.05 * math.sin(j * 2.3)) for j in range(14)])
    shell(m, [[at.lerp(p, 0.5) for p in rows[0]]] + rows, "homespun", lambda co, nn, i, j: mulc(C(band) if i in (5, 6) else c, (0.4, 0.8, 1.1, 0.9, 0.6, 0.9, 0.9, 0.7, 1.05, 0.7, 1.1, 1.0, 1.1)[i]), 0.6, True, True)


def poppet(m, rng, at, r=ID, s=1.0, cloth_="#94866c", dress=None, pins=0, hair="dead", sit=False, arms=0.25):
    """A stitched doll of sacking, twigs and straw, button eyes. at = its seat (or feet)."""
    k = M()
    c, d = C(cloth_), C(dress) if dress else None
    col = lambda a: (lambda i, co: mulc(a, 0.7 + 0.4 * min(1, i / 3)))  # noqa: E731
    z = 0.0 if sit else 0.17
    turned(k, (0, 0, z), [(0.03, 0), (0.085, 0.03), (0.09, 0.09), (0.065, 0.17), (0.03, 0.21)], col(d or c), "sack", 9, wob=0.12, seed=rng.uniform(0, 9))
    turned(k, (0, 0, z + 0.2), [(0.025, 0), (0.068, 0.035), (0.075, 0.075), (0.055, 0.125), (0.001, 0.145)], col(mulc(c, 1.1)), "sack", 9, (rng.uniform(-0.2, 0.2), -0.05, 1), 0.08, rng.uniform(0, 9))
    for sx in (-1, 1):
        if sit:
            leg = [(sx * 0.045, -0.03, z + 0.04), (sx * 0.06, -0.13, z + 0.045), (sx * 0.065, -0.2, z - 0.01)]
        else:
            leg = [(sx * 0.04, 0, z + 0.03), (sx * 0.05, 0, z - 0.07), (sx * 0.055, -0.01, 0.0)]
        tube(k, [V(p) for p in leg], [0.03, 0.026, 0.028], "sack", sides=6, colfn=lambda f, th, co: mulc(c, 0.9 - 0.2 * f), cap1="flat", cap_mat="sack")
        a = arms * (1 if sx < 0 else rng.uniform(0.3, 1.4))
        tube(k, [V((sx * 0.055, 0, z + 0.165)), V((sx * 0.12, -0.02, z + 0.165 + a * 0.15)), V((sx * 0.185, -0.03, z + 0.13 + a * 0.35))], [0.024, 0.02, 0.022], "sack", sides=6, colfn=lambda f, th, co: mulc(d or c, 0.85), cap1="flat", cap_mat="sack")
        turned(k, (sx * 0.03, -0.066, z + 0.283), [(0.016, 0), (0.016, 0.007), (0.001, 0.009)], lambda i, co: C("#26221f" if sx < 0 else "#5c564c"), "detail", 6, -Y)
    tube(k, [V((-0.028, -0.071, z + 0.243)), V((0, -0.075, z + 0.237)), V((0.03, -0.07, z + 0.247))], [0.003] * 3, "detail", sides=3, colfn=plain("#3a2a24"))
    for i in range(6):
        card(k, (rng.uniform(-0.03, 0.03), 0.02, z + 0.33), (rng.uniform(-0.9, 0.9), 0.4, rng.uniform(-0.1, 0.9)), rand_unit(rng), 0.15, 0.09, "grass_tall", leafc(hair, rng), normal=UP, segs=1)
    for i in range(pins):
        p = V((rng.uniform(-0.05, 0.05), -0.08, z + rng.uniform(0.05, 0.15)))
        q = p + V((rng.uniform(-0.03, 0.03), -0.07, rng.uniform(-0.01, 0.05)))
        tube(k, [p, q], [0.002] * 2, "detail", sides=3, colfn=plain("#8c8c88"))
        ball(k, q, 0.007, C("#7a3a34"), "detail", 1, 0)
    into(m, k, at, r, s)


def tome(m, rng, at, yaw=0.0, w=0.24, d=0.32, t=0.07, tint="#5a4438", lean=0.0):
    """A closed book, its pages swollen with damp."""
    k = M()
    c = aged(rng, tint, 0.1, 0.01)
    for z in (0.006, t):
        place(k, _bm_box((w / 2, d / 2, 0.006), 0.0), "detail", (0, 0, z), col=lambda co, n: c(co + UP, n))
    place(k, _bm_box((w / 2 - 0.012, d / 2 - 0.012, t / 2 - 0.006), 0.0), "detail", (0.005, 0, t / 2 + 0.003), col=lambda co, n: mulc(C("#b4a888"), 0.75 + 0.2 * math.sin(co.z * 700)))
    tube(k, [V((-w / 2, -d / 2, t / 2)), V((-w / 2, d / 2, t / 2))], [t * 0.56] * 2, "detail", sides=8, colfn=lambda f, th, co: C(tint, 0.85), cap0="flat", cap1="flat", cap_mat="detail")
    into(m, k, at, rot(y=lean, z=yaw))


def openbook(m, rng, at, r=ID, s=1.0, tint="#4c3a32"):
    """An open book, one page standing up in the draught; a drawing and lines of writing."""
    k = M()
    for sx in (-1, 1):
        place(k, _bm_box((0.17, 0.21, 0.008), 0.0), "detail", (sx * 0.17, 0, 0.008), col=C(tint))
        prof = [(0.0, 0.03), (0.04, 0.062), (0.12, 0.06), (0.23, 0.046), (0.32, 0.03)]
        rows = [[V((sx * x, y, z)) for x, z in (prof if sx > 0 else prof[::-1])] for y in (-0.195, 0.195)]
        page = C("#b8ac8c")
        shell(k, rows, "detail", lambda co, n, i, j: mulc(page, 0.62 if abs(co.x) < 0.03 else 1), 1, False)
        for y in (-0.195, 0.195):
            for (x0, z0), (x1, z1) in zip(prof, prof[1:]):
                q = [V((sx * x0, y, 0.014)), V((sx * x1, y, 0.014)), V((sx * x1, y, z1)), V((sx * x0, y, z0))]
                quad(k, q if (y < 0) == (sx > 0) else q[::-1], [(0, 0)] * 4, [mulc(page, 0.6)] * 4, "detail")
        q = [V((sx * 0.32, -0.195, 0.014)), V((sx * 0.32, 0.195, 0.014)), V((sx * 0.32, 0.195, 0.03)), V((sx * 0.32, -0.195, 0.03))]
        quad(k, q if sx > 0 else q[::-1], [(0, 0)] * 4, [mulc(page, 0.6)] * 4, "detail")
        for i in range(7):
            y = 0.15 - i * 0.045
            if sx < 0 and i < 4:
                continue
            x1 = rng.uniform(0.22, 0.28)
            pts = [V((sx * 0.05, y, 0.0655)), V((sx * 0.13, y, 0.0615)), V((sx * x1, y, 0.046))]
            for a, b in zip(pts, pts[1:]):
                q = [a - Y * 0.006, b - Y * 0.006, b + Y * 0.006, a + Y * 0.006]
                quad(k, q if sx > 0 else q[::-1], [(0, 0)] * 4, [C("#54463a")] * 4, "detail", UP)
    ink = [V((-0.15 + math.cos(a) * 0.055, 0.09 + math.sin(a) * 0.055, 0.0625 + math.cos(a) * 0.012)) for a in [i * math.tau / 10 for i in range(11)]]
    tube(k, ink, [0.004] * 11, "detail", sides=3, colfn=plain("#6e3a34"))
    for a in (0.5, 1.6, 2.6):
        tube(k, [V((-0.15 + math.cos(a) * q, 0.09 + math.sin(a) * q, 0.0625 + math.cos(a) * q * 0.2)) for q in (-0.055, 0.055)], [0.003] * 2, "detail", sides=3, colfn=plain("#6e3a34"))
    into(m, k, at, r, s)


def pot_iron(m, rng, at, r=0.4, brew="#38482c", axis=UP, level=1.12, legs=True, bubbles=5, tint="#3e3f40", glow=True):
    """A round-bellied iron cauldron, rust round the rim, something green standing in it."""
    k = M()
    c, ru = C(tint), C("#5c4436")
    sd = V((rng.uniform(0, 50), 0, 0))

    def col(i, co):
        return mulc(mixc(c, ru, 0.75 * smooth01(noise.noise(co * 5 / max(0.3, r) * 0.6 + sd) * 1.8 + (0.35 if i in (6, 7, 8) else -0.1))), (0.6, 0.65, 0.8, 0.95, 1, 0.9, 1.1, 1.15, 1, 0.4)[min(i, 9)])
    turned(k, (0, 0, 0), [(0.001, 0), (r * 0.5, r * 0.03), (r * 0.86, r * 0.3), (r, r * 0.7), (r * 0.94, r * 1.08), (r * 0.8, r * 1.26), (r * 0.94, r * 1.38), (r * 0.94, r * 1.44), (r * 0.8, r * 1.4), (r * 0.8, r * 0.95)], col, "metal_iron", 18)
    if brew:
        b = C(brew)
        turned(k, (0, 0, r * level), [(r * 0.86, 0), (r * 0.45, 0.004), (0.001, 0.0)], lambda i, co: mulc(b, (0.45, 0.9, 1.3)[i]), "gloss_wet", 14)
        for i in range(bubbles):
            a, q = rng.uniform(0, 6.28), rng.uniform(0.1, 0.62) * r
            s = rng.uniform(0.02, 0.05) * (0.6 + r)
            ball(k, V((math.cos(a) * q, math.sin(a) * q, r * level)), s, C("#b8d890") if glow and i % 2 == 0 else mulc(b, 2), "glow_witch" if glow and i % 2 == 0 else "gloss_wet", 0.6, 1)
    if legs:
        for i in range(3):
            d = flat(i * math.tau / 3 + 0.4)
            tube(k, [d * r * 0.7 + UP * r * 0.2, d * r * 0.82 - UP * r * 0.12, d * r * 0.92 - UP * r * 0.3], [r * 0.1, r * 0.07, r * 0.08], "metal_iron", sides=5, colfn=plain(tint), cap1="flat", cap_mat="metal_iron")
    for s in (-1, 1):
        tube(k, [V((s * r * 0.92, q * r * 0.13, r * (1.25 - 0.16 * (1 - q * q) ** 0.5))) + V((s * r * 0.12 * (1 - q * q), 0, 0)) for q in (-1, -0.5, 0, 0.5, 1)], [r * 0.03] * 5, "metal_iron", sides=5, colfn=plain(tint))
    into(m, k, at, UP.rotation_difference(V(axis).normalized()).to_matrix())


def chain(m, a, b, link=0.09, r=0.009, tint="#4c4844"):
    a, b = V(a), V(b)
    n = max(1, round((b - a).length / (link * 0.72)))
    d = (b - a).normalized()
    s = d.orthogonal().normalized()
    c = C(tint)
    for i in range(n):
        o = a.lerp(b, (i + 0.5) / n)
        w = s if i % 2 else d.cross(s)
        tube(m, [o + d * math.cos(t) * link * 0.5 + w * math.sin(t) * link * 0.27 for t in [j * math.tau / 7 for j in range(8)]], [r] * 8, "metal_iron", sides=4, colfn=lambda f, th, co: c)


# ================================================================ cottages

def crookedness(h, lean=(0.0, 0.0), s=0.0, twist=0.0, sag=0.0, seed=0.0, tilt=(0, 0)):
    """A house that has stood too long: leans more the higher, an S in its back, a slow twist, a floor that sank."""
    def f(p):
        t = p.z / h
        a = twist * t
        x, y = p.x * math.cos(a) - p.y * math.sin(a), p.x * math.sin(a) + p.y * math.cos(a)
        k = smooth01(t * 3) if t > 0 else 0
        return V((x + lean[0] * t * abs(t) * h + s * math.sin(t * math.pi * 1.5) * k, y + lean[1] * t * abs(t) * h, p.z + (sag * math.sin(p.x * 1.1 + seed) * k + tilt[0] * p.x + tilt[1] * p.y) * (1 if t > 0 else 0)))
    return f


def cottage_hat(rng):
    """The bent hat: a small framed house under a thatch far too tall for it, folded over by the wind; where a hat has its buckle, a lit dormer."""
    m = M()
    lo, hi = rect(3.7, 3.4, 0.35), rect(4.2, 3.9, 2.45)
    room = Room(lo, hi)
    daubed(m, rng, room, studs=2, skip=(0,))
    for s in (0.42, 0.56):  # front: door left, small window right
        board(m, rng, room.at(0, s, 0), room.at(0, s, 1), 0.13, 0.09, room.out(0), "#5c544c", 2)
    board(m, rng, room.at(0, 0.56, 0.36), room.at(0, 1, 0.36), 0.13, 0.09, room.out(0), "#5c544c", 2)
    door(m, rng, room.at(0, 0.235, 0.02), room.out(0), 0.9, 1.82, ajar=0.0)
    window(m, rng, room.at(0, 0.78, 0.62), room.out(0), 0.62, 0.6, 2, 2, False)
    window(m, rng, room.at(1, 0.4, 0.62), room.out(1), 0.55, 0.6, 2, 2, False, open_=(0.25, 0.7))
    ps = [room.at(i, (k + 0.5) / 7, -0.09) for i in range(4) for k in range(7) if not (i == 0 and k == 1)]
    stones(m, rng, ps, 0.29, flat_=0.75, moss=0.6)
    warp(m, crookedness(2.45, (0.05, 0.0), 0.05, 0.05, 0.05, 1.0))
    wave = lambda a, t: V((0, 0, (0.13 * math.sin(a * 3 + 0.6) + 0.12 * math.sin(a * 2 + 2.2) + (0.34 * math.exp(-((a - 4.32) / 0.32) ** 2))) * max(0, 1 - t * 5)))  # noqa: E731
    hat = Hat([(0.1, 0, 2.2), (0.1, 0.02, 3.3), (0.05, 0.05, 4.6), (0.15, 0.05, 5.8), (0.6, 0, 6.8), (1.35, -0.1, 7.35), (2.05, -0.2, 7.2), (2.45, -0.25, 6.75)],
              [(0, 2.95), (0.05, 2.62), (0.13, 2.1), (0.3, 1.52), (0.5, 1.02), (0.68, 0.7), (0.83, 0.42), (0.95, 0.2), (1, 0.05)], wave=wave)
    thatched(m, rng, hat, 12, 32)
    # the hat band: a thick plait of straw rope that ties the thatch down
    for t0, r in ((0.185, 0.075), (0.205, 0.075)):
        pts = [hat.point(a, t0 + 0.004 * math.sin(a * 5), 0.12) for a in [j * math.tau / 30 for j in range(31)]]
        c = aged(rng, "#7c6c54", 0.3)
        tube(m, pts, [r * (1 + 0.25 * (j % 2)) for j in range(31)], "thatch", sides=5, colfn=lambda f, th, co: c(co))
    dormer(m, rng, hat, -math.pi / 2 + 0.12, 0.2, 0.72, 0.85)
    # chimney up the left wall, leaning on its elbow, propped by a pole
    top = stack(m, rng, [(-2.35, 0.35, -0.1), (-2.4, 0.35, 1.6), (-2.2, 0.3, 3.0), (-2.45, 0.25, 4.3), (-2.25, 0.2, 5.4)], 0.55, 0.32, 2)
    pole(m, rng, [(-3.5, 0.9, -0.1), (-2.62, 0.4, 3.6)], 0.075, 0.06, mat="planks")
    # porch step, broom, washing-up
    stones(m, rng, [(-1.1, -2.25, 0.1), (-1.0, -2.65, 0.0), (-0.75, -3.15, -0.05)], 0.36, flat_=0.35)
    besom(m, rng, (0.12, -2.05, 1.75), (-0.02, -2.35, 0.55), mat="planks", n=18)
    for x, k in ((0.35, 0), (0.72, 4), (1.75, 2), (2.15, 5)):
        p = V((x, -2.32, 2.2))
        cordage(m, p + UP * 0.3, p, 0.008)
        anybunch(m, rng, p, 0.42, k)
    crock(m, rng, (1.35, -2.3, 0), 0.2, 0.36, lid=False)
    for a, t in ((3.5, 0.1), (5.4, 0.14), (0.4, 0.1), (2.2, 0.13), (3.9, 0.34), (5.9, 0.42), (1.2, 0.3)):
        shrooms(m, rng, hat.point(a, t, 0.1), hat.normal(a, t), 3 if t < 0.2 else 2, 0.35, (0.12, 0.24))
    for a, t in ((4.0, 0.08), (5.8, 0.1), (0.9, 0.09), (2.7, 0.1), (5.1, 0.3), (3.3, 0.27), (1.9, 0.33), (0.1, 0.55)):
        sprout(m, rng, hat.point(a, t, 0.1), 3, 0.45, rng.choice(("fern", "grass_short", "clover")), up=hat.normal(a, t))
    ivy(m, rng, (1.7, -2.1, 2.0), (0.4, -1, 0), 0)
    ivy(m, rng, (2.25, 0.9, 2.2), (1, 0, 0), 9, 0.45, (0.7, 1.2))
    ivy(m, rng, (-2.85, 0.1, 2.6), (-1, -0.3, 0), 7, 0.25, (0.6, 1.1))
    grass(m, rng, [room.at(i, s, 0, 0.35) * 1 - UP * 0.35 for i in range(4) for s in (0.1, 0.5, 0.75, 0.95) if not (i == 0 and s < 0.3)] + [V((-2.9, 0.3, 0))], 26, 0.2)
    return fold(m, detail="plaster", bark_thorn="planks")


def dormer(m, rng, hat, a, t, w, h, lit=True, mat="thatch"):
    """A small gabled window out of the roof."""
    p, n = hat.point(a, t, 0.05), hat.normal(a, t)
    o = V((n.x, n.y, 0)).normalized()
    r, u, _ = axes(o)
    f = p + o * 0.42 + UP * 0.1
    s = M()
    # local: x = r, y = -o (so the front is -Y)
    q = Matrix((r, -o, UP)).transposed()
    window(s, rng, (0, -0.01, h * 0.5), -Y, w, h, 2, 3, lit, False)
    for sx in (-1, 1):
        for k in range(3):
            board(s, rng, (sx * (w / 2 + 0.08), 0.05, h * (0.12 + 0.36 * k)), (sx * (w / 2 + 0.05), 1.5, h * (0.16 + 0.36 * k)), h * 0.36, 0.05, X * sx, OLDWOOD, 1)
        nv = 6
        L_ = [V((sx * (w / 2 + 0.28), 0, h * 0.86)), V((sx * (w / 2 - 0.02), 0, h * 1.2)), V((sx * 0.12, 0, h * 1.58)), V((0, 0, h * 1.72))]
        for i, (e0, e1) in enumerate(zip(L_, L_[1:])):
            ys = [-0.24, 0.35, 1.0, 1.7]
            rows = [[V((e.x, y, e.z + 0.05 * math.sin(y * 3) + (0.05 if i == 0 else 0) * 0)) for y in ys] for e in (e0, e1)]
            if sx < 0:
                rows = [rw[::-1] for rw in rows]
            sd = rng.uniform(0, 50)
            cc = lambda co, nn, a_, b_: mixc(mulc(C("#c8beaa"), 0.9), C("#8aa070"), 0.8 * smooth01(noise.noise(co * 1.6 + V((sd, 0, 0))) * 1.6 + 0.3))  # noqa: E731
            shell(s, rows, mat, cc, 1.5, False)
            # thick front edge and dark inside
            a0, a1 = V((e0.x, -0.24, e0.z)), V((e1.x, -0.24, e1.z))
            b0, b1 = a0 + V((-sx * 0.1, 0.02, -0.13)), a1 + V((0, 0.02, -0.16))
            fq = [a0, b0, b1, a1] if sx < 0 else [a1, b1, b0, a0]
            quad(s, fq, [(0, 0), (0, 0.1), (0.3, 0.1), (0.3, 0)], [mulc(C("#c8beaa"), 0.75)] * 4, mat, -Y)
            iq = [b0, b0 + Y * 1.2, b1 + Y * 1.2, b1]
            quad(s, iq if sx > 0 else iq[::-1], [(0, 0), (0.3, 0), (0.3, 0.3), (0, 0.3)], [mulc(C("#c8beaa"), 0.2)] * 4, mat)
    quad(s, [V((-w / 2 - 0.1, -0.02, h)), V((w / 2 + 0.1, -0.02, h)), V((0, -0.02, h * 1.6))], [(0, 0), (0.17, 0), (0.1, 0.3)], [C("#5c544c")] * 3, "planks", -Y)
    into(m, s, V((f.x, f.y, p.z - h * 0.42)), q @ rot(y=0.05))


def gable(m, rng, S0, S1, z_lo):
    pass


def cottage_root(rng):
    """Grown into a root: a great tree went over in a storm, and somebody built a house against its root plate. The roots went on growing and hold it now."""
    m = M()
    cz = 2.7
    # the plate: earth and roots standing on edge
    def disc_pt(a, q, y):
        r = q * (2.35 + 0.35 * math.sin(a * 3 + 1) + 0.22 * math.sin(a * 5))
        return V((math.cos(a) * r, y + 0.25 * noise.noise(V((math.cos(a) * q * 2, math.sin(a) * q * 2, y * 3))), max(-0.3, cz + math.sin(a) * r)))
    A = [-j * math.tau / 26 for j in range(26)]  # the outside looks to -Y
    rows = [[disc_pt(a, q, y) for a in A] for q, y in ((0.35, 3.3), (0.75, 2.5), (1.0, 1.9), (0.97, 1.35), (0.7, 1.0), (0.3, 0.9), (0.02, 0.9))]
    sd = V((rng.uniform(0, 50), 0, 0))
    shell(m, rows, "bark_thorn", lambda co, n, i, j: mixc(mulc(C("#6a5c4e"), 0.75 + 0.5 * noise.noise(co * 2 + sd)), C(MOSSY), 0.8 * smooth01(n.z * 1.5 + noise.noise(co + sd))), 1.3, True, True)
    # the trunk lying away behind, broken off, mossy
    tp = [V((0, 1.6, cz)), V((0.05, 3.0, 2.35)), V((0.25, 4.6, 1.75)), V((0.6, 6.2, 1.2)), V((0.95, 7.0, 0.85))]
    bc = lambda f, th, co: mixc(mulc(C("#7c7064"), 0.8 + 0.4 * noise.noise(co * 1.5 + sd)), C(MOSSY), 0.85 * smooth01((co.z - (cz - 1.7 * f)) * 1.3 + noise.noise(co * 1.3 + sd) * 0.8))  # noqa: E731
    tube(m, spline(tp, 2), taper(9, 1.35, 0.72), "bark_thorn", sides=13, colfn=bc, rfn=lambda i, th: 1 + 0.09 * math.sin(th * 4 + i * 0.4))
    e, ed = tp[-1], (tp[-1] - tp[-2]).normalized()
    u_ = ed.cross(UP).normalized()
    w_ = u_.cross(ed) * -1
    if u_.cross(w_).dot(ed) < 0:
        w_ = -w_
    jag = [rng.uniform(0.05, 0.45) + 0.5 * (math.sin(j * math.tau / 13 + 1) > 0.5) for j in range(13)]
    ring_ = lambda q, f: [e + (u_ * math.cos(j * math.tau / 13) + w_ * math.sin(j * math.tau / 13)) * 0.72 * q + ed * f(j) for j in range(13)]  # noqa: E731
    shell(m, [ring_(1.03, lambda j: -0.1), ring_(0.97, lambda j: jag[j]), ring_(0.72, lambda j: jag[j] * 0.8), ring_(0.62, lambda j: -0.7), ring_(0.02, lambda j: -0.9)], "bark_thorn",
          lambda co, n_, i, j: mulc(C("#8c7e6c"), (0.9, 1.0, 0.8, 0.12, 0.05)[i]), 1.0)
    for k, (x, y, z, s) in enumerate(((0.9, 3.8, 2.6, 1), (-0.75, 5.2, 2.0, -1))):
        pole(m, rng, crook(rng, (x * 0.4, y, z - 0.4), (x * 1.9, y + 0.8, z + 1.3), 5, 0.12), 0.2, 0.05, "#7c7064", 7, caps=(None, "flat"))
    # roots radiating like a ragged halo; those above the house bend forward and hold it
    for k in range(15):
        a = math.pi * (-0.12 + 1.24 * k / 14) + rng.uniform(-0.05, 0.05)
        over = 0.3 < a < 2.84
        q0 = disc_pt(a, 0.75, 1.5)
        ln = rng.uniform(1.4, 2.2) * (0.9 if over else 0.8)
        o = V((math.cos(a), 0, math.sin(a)))
        tip = q0 + o * ln + V((rng.uniform(-0.3, 0.3), rng.uniform(-0.9, 0.3), rng.uniform(-0.2, 0.3)))
        pts = crook(rng, q0, tip, 6, 0.1, start=o)
        limb(m, rng, pts, rng.uniform(0.17, 0.26), 0.03, "bark_thorn", "#74685c", 7)
        for _ in range(1 + k % 2):
            p, d = point_on(pts, rng.uniform(0.4, 0.8))
            limb(m, rng, crook(rng, p, p + (d + rand_unit(rng) * 0.9).normalized() * rng.uniform(0.5, 0.9), 3, 0.12, start=d), 0.06, 0.012, "bark_thorn", "#74685c", 5)
    # the house: gable to the front, ridge running back into the roots
    s = M()
    w, y0, y1 = 3.0, -2.0, 1.2
    yc, dd = (y0 + y1) / 2, y1 - y0
    room = Room(rect(w, dd, 0.3, 0, yc), rect(w + 0.35, dd + 0.2, 2.35, 0, yc))
    boarded(s, rng, room, only=(0, 1, 3))
    zt, zr = 2.3, 5.1
    hw = (w + 0.35) / 2

    def slope(sx):
        def S(u, v):  # u runs along the ridge, v from eave to ridge
            y = (yc - dd / 2 - 0.55) + (dd + 0.75) * (u if sx > 0 else 1 - u)
            sag = 0.32 * math.sin(math.pi * min(1, max(0, (y - y0 + 0.5) / 3.6))) * (0.3 + 0.7 * v)
            x = (hw + 0.5) * (1 - v) ** 0.8
            z = zt - 0.42 + (zr - zt + 0.42) * v ** 1.12
            tilt = 0.4 * math.exp(-((y - y0 + 0.55) / 0.7) ** 2) * v  # the front of the ridge lifts like a prow
            return V((sx * x, y - tilt * 0.9, z - sag + tilt))
        return S
    for sx in (-1, 1):
        S = slope(sx)
        lining(s, S, 5, 4, closed=False)
        tiles(s, rng, S, 8, lambda v: 9, "planks", "#c2bcae", 0.045, 0.04, 0.5, 0.75, closed=False)
    fr = V((0, y0 - 0.1, 0))
    n = 11
    for k in range(n):  # boards of the gable
        x = -hw + 2 * hw * (k + 0.5) / n
        v = 1 - (min(1, abs(x) / (hw + 0.5))) ** 1.25
        z = zt - 0.42 + (zr - zt + 0.42) * v ** 1.12 - 0.12
        if z > 2.35:
            board(s, rng, (x, y0 - 0.12, 2.25), (x * 0.98, y0 - 0.16, z), 2 * hw / n * 0.96, 0.05, -Y, rng.choice(WOODS), 1)
    for sx in (-1, 1):  # barge boards
        S = slope(sx)
        pts = [S(0.0 if sx > 0 else 1.0, v) for v in (0, 0.25, 0.5, 0.75, 1)]
        for a, b in zip(pts, pts[1:]):
            board(s, rng, a - V((0, 0.03, 0.08)), b - V((0, 0.03, 0.08)) + (b - a) * 0.05, 0.2, 0.06, -Y, "#5c544c", 1)
    rp = [slope(1)(u, 1.0) + UP * 0.05 for u in (0, 0.25, 0.5, 0.75, 1)]
    for a, b in zip(rp, rp[1:]):
        board(s, rng, a, b, 0.24, 0.09, UP, "#6a6258", 1, moss=0.8)
    board(s, rng, room.at(0, -0.06, 1.0, 0.1), room.at(0, 1.06, 1.0, 0.1), 0.2, 0.16, -Y, "#564e46", 2)
    door(s, rng, room.at(0, 0.36, 0.01, 0.03), -Y, 0.92, 1.8, "#5c5548")
    roundwindow(s, rng, (0.08, y0 - 0.19, 3.22), -Y, 0.42, True)
    window(s, rng, room.at(0, 0.8, 0.6, 0.03), -Y, 0.42, 0.5, 1, 2, False, False)
    window(s, rng, room.at(1, 0.45, 0.6, 0.03), X, 0.6, 0.6, 2, 2, False)
    top = stack(s, rng, [(1.35, 0.35, 2.6), (1.4, 0.3, 3.8), (1.75, 0.25, 4.8), (1.62, 0.25, 5.75)], 0.42, 0.3, 1)
    stones(s, rng, [room.at(i, (k + 0.5) / 6, -0.07) for i in (0, 1, 3) for k in range(6) if not (i == 0 and k == 2)], 0.26, flat_=0.75, moss=0.6)
    for x, z, k in ((-1.45, 2.2, 1), (0.35, 2.2, 3), (1.45, 2.2, 6)):
        cordage(s, (x, y0 - 0.32, z), (x, y0 - 0.32, z - 0.15), 0.008)
        anybunch(s, rng, (x, y0 - 0.32, z - 0.15), 0.4, k)
    warp(s, crookedness(5.1, (-0.10, 0.0), 0.14, -0.08, 0.05, 0.4))
    into(m, s)
    # three great roots gripping over the roof
    for pts, r in (([(-1.5, 1.4, 4.6), (-1.9, 0.6, 5.0), (-1.95, -0.3, 4.1), (-2.2, -0.75, 2.9), (-2.55, -1.0, 1.5), (-2.9, -1.4, -0.2)], 0.24),
                   ([(1.4, 1.5, 4.5), (1.2, 0.8, 4.9), (1.05, -0.6, 4.15), (1.55, -1.35, 3.0), (2.15, -1.6, 1.7), (2.5, -2.1, -0.2)], 0.2),
                   ([(-2.0, 1.4, 2.3), (-2.7, 0.7, 1.9), (-2.9, 0.1, 1.0), (-3.5, -0.4, -0.2)], 0.24), ([(2.1, 1.5, 2.0), (2.8, 0.9, 1.6), (3.1, 0.3, 0.7), (3.7, 0.0, -0.2)], 0.22)):
        q = spline(pts, 3)
        limb(m, rng, [p + rand_unit(rng) * 0.05 for p in q], r, r * 0.35, "bark_thorn", "#7c7064", 8)
    stones(m, rng, [(-0.45, -2.55, 0.03), (-0.3, -3.05, -0.03)], 0.36, flat_=0.35)
    for a, t, up in ((V((-1.15, -1.0, 3.45)), 3, (-0.7, 0, 0.7)), (V((1.2, -1.6, 3.0)), 3, (0.7, 0, 0.7)), (V((-1.3, 0.4, 3.2)), 2, (-0.7, 0, 0.7)), (V((-1.6, 1.5, 4.65)), 2, UP), (V((0.2, 3.3, 3.3)), 4, UP), (V((0.45, 5.0, 2.45)), 3, UP), (V((-2.75, -1.6, 0)), 4, UP), (V((2.0, -2.2, 0)), 3, UP)):
        shrooms(m, rng, a, up, t, 0.4, (0.12, 0.26))
    for p in ((0, 2.6, 3.7), (0.1, 3.8, 3.1), (0.5, 5.2, 2.3), (-1.9, 1.6, 4.5), (1.7, 1.6, 4.5), (0.0, 1.6, 5.1), (0.8, 6.3, 1.9)):
        sprout(m, rng, p, 4, 0.55)
    ivy(m, rng, (-1.6, 0.9, 4.4), (-0.4, -1, 0), 5, 0.4, (0.6, 1.1))
    ivy(m, rng, (2.1, 1.0, 3.6), (0.5, -1, 0), 6, 0.35, (0.6, 1.2))
    for x in (-1.9, 0.3, 1.9, 2.3):  # hair roots and lichen hanging from the plate
        curtain(m, rng, V((x, 1.1, 4.8 - abs(x) * 0.5)), -Y, 0.9, "deadtwig", leafc("dead", rng), 0.7)
    grass(m, rng, [V((-1.9, -2.1, 0)), V((1.2, -2.4, 0)), V((2.0, -1.0, 0)), V((-2.5, 0.2, 0)), V((2.6, 1.5, 0)), V((-2.2, 2.2, 0)), V((1.6, 4.4, 0)), V((-0.9, 4.6, 0)), V((1.7, 6.6, 0)), V((0.2, 6.9, 0))], 26, 0.35)
    return fold(m, detail="planks")


def cottage_bog(rng):
    """On the bog: a thin house on bent legs, one corner going under, so she nailed on another room, and another prop, and another."""
    m = M()
    # black water, mud, sedge
    n = 40
    rr = [3.7 + 0.45 * math.sin(k * math.tau / n * 3) + 0.3 * math.sin(k * math.tau / n * 5 + 1) + rng.uniform(-0.06, 0.06) for k in range(n)]
    pts = [V((math.cos(k * math.tau / n) * rr[k] - 0.1, math.sin(k * math.tau / n) * rr[k] * 0.9 + 0.1, 0.02)) for k in range(n)]
    wc = C("#2c3630")
    for k in range(n):
        a, b = pts[k], pts[(k + 1) % n]
        quad(m, [V((0, 0, 0.03)), a * 0.85, b * 0.85], [(0, 0), (1, 0), (1, 1)], [wc] * 3, "gloss_water", UP)
        quad(m, [a * 0.85, a, b, b * 0.85], [(0, 0), (1, 0), (1, 1), (0, 1)], [wc, mulc(C("#4c4a3a"), 0.6), mulc(C("#4c4a3a"), 0.6), wc], "gloss_water", UP)
    s = M()
    z0 = 1.35
    P0 = [(-1.45, -1.55), (1.45, -1.55), (1.45, 1.55), (-1.45, 1.55), (-1.5, 0), (1.5, 0), (0, -1.9)]
    for x in range(12):  # platform, wider to the front
        xx = -1.95 + 3.9 * (x + 0.5) / 12
        board(s, rng, (xx, -2.7 + rng.uniform(-0.12, 0.12), z0), (xx, 1.75 + rng.uniform(-0.1, 0.1), z0), 0.31, 0.07, UP, rng.choice(WOODS), 2, moss=0.45)
    for y in (-2.3, -0.4, 1.5):
        board(s, rng, (-2.05, y, z0 - 0.12), (2.05, y, z0 - 0.12), 0.2, 0.18, UP, "#564e46", 1)
    low = Room(rect(2.5, 2.7, z0, 0, 0.2), rect(2.6, 2.8, z0 + 1.95, 0, 0.2))
    boarded(s, rng, low, w=0.32)
    zb = z0 + 1.95
    up_ = Room(rect(3.2, 3.5, zb + 0.12, 0, 0.1), rect(3.35, 3.7, zb + 1.7, 0, 0.1))
    for y in (-1.6, -0.5, 0.6, 1.75):
        board(s, rng, (-1.75, y, zb + 0.03), (1.75, y, zb + 0.03), 0.18, 0.16, UP, "#5c544c", 1)
    quad(s, up_.lo[::-1], [(0, 0), (0.9, 0), (0.9, 1), (0, 1)], [(0.05, 0.048, 0.045)] * 4, "planks", -UP)
    boarded(s, rng, up_, ("#8c8474", "#7c7468", "#969080", "#6e665c"), 0.36)
    zt, zr = zb + 1.65, zb + 4.9
    hw = 1.7

    def slope(sx):
        def S(u, v):
            y = -2.3 + 4.75 * (u if sx > 0 else 1 - u)
            k = (y + 2.3) / 4.75
            sag = 0.45 * math.sin(math.pi * k) * (0.25 + 0.75 * v)
            x = (hw + 0.5) * (1 - v) ** 0.78 * (1 + 0.18 * (1 - v) ** 4)
            z = zt - 0.38 + (zr - zt + 0.38) * v ** 1.1
            curl = max(0, 1 - k * 2.6) ** 2 * v ** 2
            return V((sx * x + 0.35 * curl, y - 1.05 * curl, z - sag + 0.75 * curl))
        return S
    for sx in (-1, 1):
        S = slope(sx)
        lining(s, S, 6, 5, closed=False)
        tiles(s, rng, S, 13, lambda v: 12, "slates", "#c4cacc", 0.03, 0.05, 0.35, 0.6, closed=False, sides=False)
        for uu in (0.0, 1.0):
            pts = [S(uu, v) for v in (0, 0.2, 0.4, 0.6, 0.8, 1)]
            fr = uu == (0.0 if sx > 0 else 1.0)
            for a, b in zip(pts, pts[1:]):
                e = V((0, -0.03 if fr else 0.03, -0.07))
                board(s, rng, a + e, b + e + (b - a) * 0.05, 0.19, 0.06, -Y if fr else Y, "#564e46", 1)
    rp = [slope(1)(u, 1.0) + UP * 0.05 for u in (0, 0.12, 0.25, 0.5, 0.75, 1)]
    for a, b in zip(rp, rp[1:]):
        board(s, rng, a, b, 0.24, 0.1, UP, "#5e574e", 1, moss=0.8)
    ball(s, rp[0] + V((0, -0.08, 0.02)), 0.13, C("#6e665c"), "planks", 1.0, 1)
    for yy, o in ((-1.82, -Y), (1.95, Y)):  # gables
        for k in range(9):
            x = -hw + 2 * hw * (k + 0.5) / 9
            v = 1 - (min(1, abs(x) / (hw + 0.5))) ** 1.28
            z = zt - 0.38 + (zr - zt + 0.38) * v ** 1.1 - 0.45 * math.sin(math.pi * (0.1 if o.y < 0 else 0.93)) - 0.1
            if z > zt:
                board(s, rng, (x, yy, zt - 0.02), (x, yy + o.y * 0.05, z), 2 * hw / 9 * 0.97, 0.05, o, rng.choice(WOODS), 1)
    # one lit window high in the gable, others dark
    window(s, rng, (0.1, -1.87, zt + 0.85), -Y, 0.62, 0.85, 2, 3, True, True, open_=(0.6, 1.1))
    window(s, rng, up_.at(0, 0.3, 0.55, 0.03), -Y, 0.5, 0.6, 2, 2, False)
    window(s, rng, up_.at(1, 0.6, 0.55, 0.03), X, 0.6, 0.65, 2, 2, False)
    door(s, rng, low.at(0, 0.6, 0.02, 0.03), low.out(0), 0.86, 1.72, "#565c54")
    # the room nailed on: hangs on the left wall on two struts, a roof of its own
    nook = Room(rect(1.15, 1.5, zb - 0.35, -2.15, 0.6), rect(1.25, 1.6, zb + 1.15, -2.15, 0.6))
    boarded(s, rng, nook, w=0.36, only=(0, 2, 3), post=0.12)
    quad(s, nook.lo[::-1], [(0, 0), (0.4, 0), (0.4, 0.4), (0, 0.4)], [(0.05, 0.048, 0.045)] * 4, "planks", -UP)
    lean = lambda u, v: V((-3.05 + 1.5 * v, 1.65 - 2.1 * u, zb + 0.95 + 1.0 * v + 0.05 * math.sin(u * 5)))  # noqa: E731
    lining(s, lean, 2, 2, closed=False)
    tiles(s, rng, lean, 5, lambda v: 6, "slates", "#c4cacc", 0.03, 0.02, 0.3, 0.7, closed=False)
    window(s, rng, nook.at(3, 0.5, 0.55, 0.03), nook.out(3), 0.36, 0.42, 1, 2, False, False)
    for y in (0.0, 1.2):
        board(s, rng, (-1.3, y, zb - 1.35), (-2.6, y, zb - 0.35), 0.13, 0.13, UP, "#564e46", 1)
    stack(s, rng, [(1.75, 0.9, zb + 0.4), (1.85, 0.9, zb + 1.6), (1.65, 0.85, zb + 2.9), (2.0, 0.8, zb + 4.1), (1.95, 0.8, zb + 4.7)], 0.38, 0.28, 1)
    for y in (0.65, 1.15):
        board(s, rng, (1.3, y, zb - 0.5), (1.95, y, zb + 0.4), 0.14, 0.14, UP, "#564e46", 1)
    for x, y, k in ((-1.4, -1.95, 1), (-0.9, -1.95, 4), (1.35, -1.95, 6)):
        cordage(s, (x, y, zb + 0.05), (x, y, zb - 0.2), 0.008)
        anybunch(s, rng, (x, y, zb - 0.2), 0.42, k)
    roots(s, rng, (-0.55, -1.95, zb - 0.1), 3, 0.24)
    for sx in (-1, 1):
        for v, u in ((0.25, 0.3), (0.5, 0.65), (0.15, 0.75)):
            p = slope(sx)(u, v)
            shrooms(s, rng, p, (sx * 0.7, 0, 0.7), 2, 0.3, (0.1, 0.2))
        sprout(s, rng, slope(sx)(0.45, 0.35), 4, 0.42, "fern", up=(sx * 0.6, 0, 0.6))
        sprout(s, rng, slope(sx)(0.8, 0.12), 4, 0.42, "clover", up=(sx * 0.6, 0, 0.6))
    ivy(s, rng, (1.75, -0.6, zb + 1.5), X, 8, 0.4, (0.6, 1.2))
    crock(s, rng, (-1.6, -2.1, z0 + 0.03), 0.2, 0.36, lid=True)
    besom(s, rng, (-0.62, -1.28, z0 + 1.5), (-0.75, -1.6, z0 + 0.5), mat="planks", n=16)
    f = crookedness(8.0, (0.12, -0.02), -0.2, 0.1, 0.05, 0.0)
    g = lambda p: f(p) + UP * (-0.085 * p.x - 0.03 * p.y)  # noqa: E731  sinking to the right
    warp(s, g)
    into(m, s)
    # legs: bent alder piles, no two in the same direction
    for k, (x, y) in enumerate([(-1.75, -2.3), (1.75, -2.3), (1.8, 1.5), (-1.75, 1.5), (-1.8, -0.4), (1.85, -0.4), (0, 1.5)]):
        t = g(V((x, y, z0 - 0.2)))
        ft = V((x * 1.22 + rng.uniform(-0.25, 0.25), y * 1.12 + rng.uniform(-0.2, 0.2), -0.35))
        pole(m, rng, [ft, ft.lerp(t, 0.4) + V((0.16 * (1 if x > 0 else -1), rng.uniform(-0.15, 0.15), 0)), t + UP * 0.05], 0.14, 0.11, "#6a6056", 8, "planks")
    for a, b in ((V((3.4, -0.9, -0.3)), g(V((1.75, -0.9, zb + 0.9)))), (V((3.1, 2.0, -0.3)), g(V((1.7, 1.4, zb + 0.4))))):  # props against the lean
        pole(m, rng, [a, b], 0.1, 0.08, "#786e62", 7, "planks")
    a, b = g(V((-0.4, -2.7, z0))), V((-1.1, -4.6, 0.05))  # the way up: a bent ramp with cleats
    for o in (-0.32, 0, 0.32):
        board(m, rng, a + X * o, b + X * o, 0.3, 0.06, UP, rng.choice(WOODS), 3, 2.0, 0.4)
    for k in range(6):
        p = a.lerp(b, (k + 0.6) / 6.4) + UP * 0.05
        board(m, rng, p - X * 0.45, p + X * 0.45, 0.07, 0.05, UP, DARKWOOD, 1)
    p = g(V((1.75, -2.5, z0)))  # post with her lamp
    pole(m, rng, [p - UP * 0.2, p + V((0.05, 0, 1.0)), p + V((-0.02, -0.1, 1.75)), p + V((-0.1, -0.4, 2.0))], 0.06, 0.03, "#6a6056", 6, "planks")
    lantern_p = p + V((-0.1, -0.4, 1.62))
    gourd(m, rng, lantern_p, 0.15, hang=p + V((-0.1, -0.4, 2.0)))
    for k in range(16):
        a = rng.uniform(0, 6.28)
        if -2.1 < a - math.tau < -1.5 or 4.2 < a < 4.75:
            continue
        q = pts_on(pts0=None, a=a, n=n, rr=rr)
        tuftlet(m, rng, q)
    for k in range(9):
        a, q = rng.uniform(0, 6.28), rng.uniform(1.8, 3.2)
        card(m, V((math.cos(a) * q, math.sin(a) * q, 0.045)), flat(a * 3), flat(a * 3 + 1.57), 0.55, 0.55, "clover", leafc("gloom", rng), normal=UP, segs=1)
    return fold(m, detail="planks", bark_thorn="planks", rind="planks", stone_block="slates")


def pts_on(pts0, a, n, rr):
    k = int(a / math.tau * n) % n
    return V((math.cos(a) * rr[k], math.sin(a) * rr[k] * 0.9, 0)) * 0.97


def tuftlet(m, rng, p, n=5, h=(0.6, 1.1), cell="grass_tall", tone="reed"):
    for _ in range(n):
        s = rng.uniform(*h)
        d = (UP + WIND * 0.2 + rand_unit(rng) * 0.25).normalized()
        card(m, V(p) + V((rng.gauss(0, 0.12), rng.gauss(0, 0.12), -0.04)), d, rand_unit(rng), s, s * 0.7, cell, mulc(leafc(tone, rng), rng.uniform(0.8, 1.05)), normal=(UP * 0.8 + d * 0.2), segs=2, sag=WIND * 0.2, ao_tip=0.55)


def gen_witch_cottage(rng, v):
    return [cottage_hat, cottage_root, cottage_bog][v](rng)


def gen_witch_tower(rng, v):
    """An old dovecote of fieldstone; on it a framed storey, on that a smaller one, each set down a little beside the last, and a slate hat that has given way."""
    m = M()
    H = 4.0
    n = 20
    c = aged(rng, "#b4b2a8", 0.45, 0.8)
    rows, var = [], []
    for k in range(11):
        z = -0.1 + (H + 0.1) * k / 10
        r = 1.95 - 0.4 * (k / 10) ** 0.7 + (0.18 if k == 0 else 0)
        ring_ = [V((math.cos(a) * r, math.sin(a) * r, z)) * 1 + flat(a) * 0.05 * noise.noise(V((math.cos(a) * 2, math.sin(a) * 2, z * 2))) for a in [j * math.tau / n for j in range(n)]]
        rows.append(ring_)
    shell(m, rows, "stone_block", lambda co, nn, i, j: mulc(c(co, nn), 0.34), 2.0, True, True)
    masonry(m, rng, lambda u, v: flat(u * math.tau, 0) * (1.95 - 0.4 * v ** 0.7 + 0.03) + UP * (H * v), 11, lambda v: 14, c)
    stones(m, rng, [flat(k * math.tau / 13 + 0.1) * 1.95 for k in range(13)], 0.27, moss=0.7)
    for k in range(9):  # pigeon holes, long empty
        a = -1.1 + (k % 3) * 0.42 + 0.21 * ((k // 3) % 2)
        z = 1.7 + (k // 3) * 0.55
        o = flat(a)
        rad = 1.95 - 0.4 * (z / H) ** 0.7 + 0.03
        r_, u_, _ = axes(o)
        p = o * rad + UP * z
        quad(m, [p - r_ * 0.09 - u_ * 0.1, p + r_ * 0.09 - u_ * 0.1, p + r_ * 0.08 + u_ * 0.1, p - r_ * 0.08 + u_ * 0.1], [(0.1, 0.1)] * 4, [NIGHT] * 4, "planks", o)
        board(m, rng, p - r_ * 0.15 - u_ * 0.13 + o * 0.05, p + r_ * 0.15 - u_ * 0.12 + o * 0.05, 0.16, 0.035, UP, OLDWOOD, 1)
    # first storey, eight sided
    s = M()
    cx, cy = 0.12, -0.08
    a0 = -math.pi / 2 - math.pi / 8
    lo = Room(ngon(8, 1.98, H + 0.2, cx, cy), ngon(8, 2.12, H + 2.1, cx, cy))
    for k in range(8):
        a = a0 + k * math.tau / 8
        o = flat(a)
        board(s, rng, o * 0.6 + V((cx, cy, H + 0.1)), o * 2.12 + V((cx, cy, H + 0.1)), 0.18, 0.2, UP, "#564e46", 1)
        board(s, rng, o * 1.55 + UP * (H - 0.75), o * 1.98 + V((cx, cy, H + 0.02)), 0.13, 0.13, UP, "#564e46", 1)
    quad(s, lo.lo[::-1], [(0.5 + p.x * 0.2, 0.5 + p.y * 0.2) for p in lo.lo[::-1]], [(0.05, 0.048, 0.045)] * 8, "planks", -UP)
    daubed(s, rng, lo, studs=1, mid=False, post=0.15)
    door(s, rng, lo.at(1, 0.5, 0.01, 0.03), lo.out(1), 0.78, 1.65, "#5e6458", frame="#564d44")
    window(s, rng, lo.at(0, 0.5, 0.58, 0.02), lo.out(0), 0.6, 0.75, 2, 3, True, True, open_=(0.8, 0.5))
    window(s, rng, lo.at(6, 0.5, 0.58, 0.02), lo.out(6), 0.5, 0.6, 2, 2, False)
    # skirt roof of slates between the storeys
    z1 = H + 2.0
    x2, y2 = 0.42, 0.12
    sk = lambda u, v: V((lerp2(cx, x2, v), lerp2(cy, y2, v), 0)) + flat(a0 + u * math.tau) * lerp2(2.5, 1.28, v) * poly8(u) + UP * (z1 - 0.12 + 0.72 * v ** 0.85)  # noqa: E731
    lining(s, sk, 16, 2)
    tiles(s, rng, sk, 5, lambda v: 30 - 12 * v, "slates", "#c4cacc", 0.03, 0.04, 0.35, 0.6, sides=False)
    hi = Room(ngon(6, 1.34, z1 + 0.5, x2, y2), ngon(6, 1.42, z1 + 1.95, x2, y2))
    daubed(s, rng, hi, studs=1, mid=False, post=0.13)
    window(s, rng, hi.at(0, 0.5, 0.6, 0.02), hi.out(0), 0.44, 0.56, 2, 2, False)
    window(s, rng, hi.at(4, 0.5, 0.6, 0.02), hi.out(4), 0.44, 0.5, 2, 2, False, False)
    z2 = z1 + 1.8
    hat = Hat([(x2, y2, z2 - 0.12), (x2 - 0.02, y2, z2 + 1.0), (x2 - 0.12, y2, z2 + 2.1), (x2 - 0.55, y2 - 0.05, z2 + 3.0), (x2 - 1.25, y2 - 0.12, z2 + 3.45), (x2 - 1.85, y2 - 0.2, z2 + 3.3)],
              [(0, 1.98), (0.1, 1.5), (0.3, 1.0), (0.55, 0.62), (0.8, 0.3), (1, 0.05)], plan=((0, 2.3), (1, 2.0)))
    lining(s, hat, 14, 8, both=False)
    tiles(s, rng, hat, 15, lambda v: 26 * max(0.16, 1 - v * 1.15), "slates", "#c4cacc", 0.03, 0.03, 0.3, 0.55, sides=False)
    tipd = (hat.point(0, 1) - hat.point(0, 0.93)).normalized()
    tip = hat.s[-1]
    pole(s, rng, [tip - tipd * 0.15, tip + tipd * 0.3, tip + tipd * 0.45 - UP * 0.12], 0.05, 0.025, "#4a4640", 6, "planks")
    cordage(s, tip + tipd * 0.4 - UP * 0.1, tip + tipd * 0.4 - UP * 0.55, 0.008)
    gourd(s, rng, tip + tipd * 0.4 - UP * 0.86, 0.2, lit="glow_candle")
    stack(s, rng, [(1.75, 0.95, H + 0.6), (1.85, 1.0, H + 2.2), (1.7, 0.95, H + 3.6), (2.0, 0.95, H + 4.9), (1.9, 0.95, H + 5.5)], 0.36, 0.26, 1)
    for x, k in ((0.35, 2), (0.62, 4)):
        i = 7
        p = lo.at(i, x, 1, 0.3)
        cordage(s, p, p - UP * 0.25, 0.008)
        anybunch(s, rng, p - UP * 0.25, 0.42, k)
    for a, t in ((4.2, 0.12), (5.6, 0.2), (0.6, 0.15), (2.6, 0.2), (4.9, 0.45)):
        shrooms(s, rng, hat.point(a, t), hat.normal(a, t), 2, 0.25, (0.1, 0.18))
    for u in (0.15, 0.4, 0.62, 0.9):
        sprout(s, rng, sk(u, 0.4), 4, 0.42, "fern")
        shrooms(s, rng, sk(u + 0.06, 0.3), flat(a0 + u * math.tau) + UP, 2, 0.25, (0.1, 0.2))
    f = crookedness(11.0, (0.045, -0.015), -0.22, 0.12, 0.04, 0.0)
    warp(s, lambda p: f(p) + UP * (-0.05 * p.x))
    into(m, s)
    # stair of planks let into the stone, winding up to the door
    d_a = math.atan2(lo.out(1).y, lo.out(1).x)
    steps = 15
    prev = None
    for k in range(steps):
        a = d_a - 0.05 - (steps - 1 - k) * 0.27
        z = 0.22 + (H - 0.12) * k / (steps - 1)
        o = flat(a)
        side_ = flat(a + math.pi / 2)
        q0, q1 = o * 1.45 + UP * z, o * (2.72 + 0.06 * math.sin(k * 2.1)) + UP * (z + rng.uniform(-0.03, 0.03))
        board(m, rng, q0, q1, 0.42 if k < steps - 1 else 0.75, 0.07, UP, rng.choice(WOODS), 1, moss=0.4)
        if k > 2:
            board(m, rng, o * 1.75 + UP * (z - 0.62), o * 2.45 + UP * (z - 0.05), 0.09, 0.09, UP, "#564e46", 1)
        if k % 2 == 0:
            t = o * 2.66 + UP * (z + 0.95) + side_ * 0.02
            pole(m, rng, [o * 2.64 + UP * (z - 0.05), t], 0.035, 0.03, OLDWOOD, 5, "planks")
            if prev:
                cordage(m, prev, t, 0.016, 0.07, "#8a7e68", "planks")
            prev = t
    shrooms(m, rng, (-1.9, -1.3, 0), UP, 4, 0.4, (0.14, 0.26))
    ivy(m, rng, (-1.45, -0.9, 2.9), (-1, -0.6, 0), 9, 0.5, (0.8, 1.4))
    ivy(m, rng, (-1.6, -0.6, 1.9), (-1, -0.4, 0), 9, 0.5, (0.8, 1.4))
    ivy(m, rng, (0.3, 1.65, 2.8), (0.2, 1, 0), 10, 0.5, (0.8, 1.4))
    grass(m, rng, [flat(k * 0.42) * 2.25 for k in range(15)], 24, 0.2)
    return fold(m, detail="plaster", bark_thorn="planks", rind="plaster")


def lerp2(a, b, t):
    return a + (b - a) * t


def poly8(u):
    """1 at the corners of an eight-sided roof, less on its sides."""
    x = (u * 8) % 1 - 0.5
    return math.cos(math.pi / 8) / math.cos(x * math.pi / 4)


# ================================================================ about the house

def shard_pot(m, rng, at):
    crock(m, rng, at, 0.14, 0.2, lid=False)


def forked(m, rng, foot, top, r=0.05, tint=OLDWOOD, prong=0.28):
    """A forked stake, the fork open to +-X."""
    foot, top = V(foot), V(top)
    pole(m, rng, crook(rng, foot, top, 4, 0.05), r, r * 0.75, tint, 7, caps=(None, None))
    for sx in (-1, 1):
        pole(m, rng, [top - UP * 0.04, top + V((sx * prong * 0.4, 0, prong * 0.4)), top + V((sx * prong * 0.5, 0, prong))], r * 0.62, r * 0.35, tint, 5)


def gen_witch_cauldron(rng, v):
    """1 on a chain under three crossed boughs, 2 cracked and sunk into the ground, toadstools for soup, 3 let into a little hearth of stones, its lid propped by a spoon."""
    m = M()
    if v == 0:
        top = V((0.05, 0, 2.35))
        for k in range(3):
            f = flat(k * math.tau / 3 + 0.5) * 1.15
            d = (top - f).normalized()
            pole(m, rng, crook(rng, f - UP * 0.1, top + d * rng.uniform(0.35, 0.7), 6, 0.035, start=d), 0.06, 0.03, OLDWOOD, 7)
            if k != 1:
                p = f.lerp(top, 0.9)
                pole(m, rng, [p, p + V((f.x * 0.35, f.y * 0.35, 0.35))], 0.025, 0.01, OLDWOOD, 5)
        tie(m, top + UP * 0.02, UP, 0.1, 5, 0.014)
        tie(m, top + UP * 0.02, (1, 0.3, 0.6), 0.11, 3, 0.014)
        chain(m, top - UP * 0.1, (0.05, 0, 1.6), 0.13, 0.012)
        for sx in (-1, 1):
            tube(m, [V((0.05, 0, 1.62)), V((0.05 + sx * 0.25, 0, 1.42)), V((0.05 + sx * 0.5, 0, 1.06))], [0.014] * 3, "metal_iron", sides=5, colfn=plain("#4c4844"))
        pot_iron(m, rng, (0.05, 0, 0.42), 0.52)
        for k in range(9):
            a = k * math.tau / 9 + rng.uniform(-0.1, 0.1)
            cobble(m, rng, (0.17, 0.13, 0.13), flat(a) * 0.72, 0.4)
        for k in range(6):
            a = rng.uniform(0, 6.28)
            pole(m, rng, [flat(a) * 0.55 + UP * 0.03, flat(a + 0.4) * 0.05 + UP * 0.12], 0.04, 0.03, "#2e2926", 6)
        pole(m, rng, [(0.3, -0.1, 1.0), (0.62, -0.42, 1.75)], 0.022, 0.018, PALE, 6, caps=("flat", "flat"))
        crock(m, rng, (-1.0, -0.75, 0), 0.14, 0.24)
        anybunch(m, rng, top + V((-0.25, -0.1, -0.35)), 0.36, 0)
        cordage(m, top - UP * 0.05, top + V((-0.25, -0.1, -0.33)), 0.006, mat="detail")
        grass(m, rng, [flat(k) * 1.15 for k in range(6)], 10, 0.2, (0.25, 0.45))
        return m
    if v == 1:
        pot_iron(m, rng, (0, 0, -0.12), 0.62, None, (0.42, -0.35, 1), legs=False)
        c = C("#4a4030")
        q = UP.rotation_difference(V((0.42, -0.35, 1)).normalized()).to_matrix()
        turned(m, V((0, 0, -0.12)) + q @ V((0, 0, 0.62 * 0.95)), [(0.62 * 0.92, 0), (0.62 * 0.72, 0.045), (0.62 * 0.5, 0.07), (0.62 * 0.25, 0.085), (0.001, 0.09)], lambda i, co: mulc(mixc(c, C(MOSSY), 0.5 * smooth01(noise.noise(co * 3) * 2 + 0.4)), (0.6, 0.9, 1, 1.1, 1.1)[i]), "detail", 14, (0.42, -0.35, 1), 0.05)
        mid = V((0, 0, -0.12)) + q @ V((0, 0, 0.62 * 1.05))
        shrooms(m, rng, mid, (0.2, -0.2, 1), 7, 0.55, (0.1, 0.24), "#7c6a54")
        sprout(m, rng, mid + V((-0.2, 0.15, 0)), 5, 0.45, "fern")
        sprout(m, rng, mid + V((0.2, 0.1, -0.05)), 4, 0.3, "clover", "sage")
        shrooms(m, rng, (0.75, 0.35, 0), UP, 4, 0.3, (0.08, 0.16))
        boulder(m, rng, (0.28, 0.2, 0.16), (0.7, -0.35, 0), 0.7, 2)
        boulder(m, rng, (0.2, 0.18, 0.13), (-0.6, 0.4, 0), 0.7, 2)
        ivy(m, rng, (0.35, 0.42, 0.62), (0.5, 0.8, 0), 4, 0.2, (0.4, 0.6))
        grass(m, rng, [flat(k * 0.8) * 0.75 for k in range(8)], 14, 0.15, (0.3, 0.6))
        return m
    # 3: the wash-copper
    S = lambda u, z: flat(u * math.tau) * (0.72 - 0.08 * z) + UP * z * 0.62  # noqa: E731
    c = aged(rng, "#b8b4a8", 0.45, 0.4)
    shell(m, [[S(j / 16, z) for j in range(16)] for z in (-0.05, 1)] + [[flat(j * math.tau / 16) * 0.3 + UP * 0.62 for j in range(16)]], "stone_block", lambda co, n, i, j: (0.05, 0.045, 0.04), 1)
    masonry(m, rng, S, 3, lambda z: 10, c, 0.09)
    for k in range(11):  # rim stones
        a = k * math.tau / 11
        stones(m, rng, [flat(a) * 0.62 + UP * 0.63], 0.16, flat_=0.45)
    r_, u_, o = axes((-0.35, -1, 0))  # fire hole
    p = o * 0.88 + UP * 0.2
    quad(m, [p - r_ * 0.2 - UP * 0.18, p + r_ * 0.2 - UP * 0.18, p + r_ * 0.16 + UP * 0.12, p - r_ * 0.16 + UP * 0.12], [(0, 0)] * 4, [NIGHT] * 4, "detail", o)
    for k in range(3):
        ball(m, p + r_ * (k - 1) * 0.1 - UP * 0.15 + o * 0.02, 0.035, C("#ffb070"), "glow_ember", 0.7, 1)
    stones(m, rng, [p + UP * 0.2 + o * 0.02], 0.24, flat_=0.35)
    pot_iron(m, rng, (0, 0, 0.22), 0.5, "#4c5838", bubbles=7, legs=False)
    lid = V((0.1, 0.08, 1.06))
    ax = V((-0.28, 0.32, 1)).normalized()
    turned(m, lid, [(0.001, 0), (0.44, -0.02), (0.45, 0.015), (0.1, 0.06), (0.05, 0.07), (0.06, 0.12), (0.001, 0.13)], lambda i, co: mulc(C("#8a7a64"), (0.3, 0.5, 0.8, 1, 0.7, 1, 1)[i]), "detail", 14, ax)
    pole(m, rng, [(-0.12, -0.32, 0.84), (-0.5, -0.72, 1.22)], 0.02, 0.017, PALE, 6, mat="detail", caps=("flat", "flat"))
    turned(m, (-0.13, -0.33, 0.8), [(0.001, -0.02), (0.06, 0.0), (0.07, 0.03), (0.05, 0.02), (0.001, 0.0)], lambda i, co: C(PALE, 0.8), "detail", 8)
    crock(m, rng, (0.95, -0.35, 0), 0.15, 0.28, "#747a70")
    stones(m, rng, [(-0.6, -1.1, 0.02)], 0.3, flat_=0.3)
    grass(m, rng, [flat(k) * 0.9 for k in (0, 1, 2, 3, 5.4)], 11, 0.15, (0.25, 0.45))
    return m


def stool(m, rng, at, h=0.4, r=0.17, tint=OLDWOOD):
    at = V(at)
    yaw = rng.uniform(0, 6)
    for k in range(3):
        d = flat(yaw + k * math.tau / 3)
        pole(m, rng, [at + d * r * 0.55 + UP * (h - 0.02), at + d * r * 1.15], 0.022, 0.018, tint, 5)
    c = aged(rng, mulc(C(tint), 1.3), 0.4, 0.2)
    turned(m, at + UP * (h - 0.05), [(0.001, 0), (r * 0.95, 0), (r, 0.03), (r * 0.94, 0.055), (0.001, 0.05)], lambda i, co: mulc(c(co, UP if i > 2 else X), (0.4, 0.5, 0.9, 1, 1)[i]), "planks", 9, (UP + rand_unit(rng) * 0.06).normalized())


def gen_witch_circle(rng, v):
    """1 the place where they meet: seven stools of different height round a line of flour, one of them lying on its side;
    2 a wreath of thorn laid on the grass, candles in it, a spiral of white pebbles, and something small asleep in the middle."""
    m = M()
    if v == 0:
        R0 = 1.75
        fl = C("#b4b0a0")
        for j in range(42):
            if j in (9, 10, 30):
                continue
            a0, a1 = j * math.tau / 42, (j + 1.0) * math.tau / 42
            w0, w1 = 0.05 + 0.025 * math.sin(j * 2.3), 0.05 + 0.025 * math.sin(j * 2.3 + 2.3)
            q = [flat(a0) * (R0 * 0.72 - w0), flat(a0) * (R0 * 0.72 + w0), flat(a1) * (R0 * 0.72 + w1), flat(a1) * (R0 * 0.72 - w1)]
            quad(m, [p + UP * 0.03 for p in q], [(0, 0), (0.1, 0), (0.1, 0.1), (0, 0.1)], [mulc(fl, 0.85 + 0.2 * rng.random())] * 4, "detail", UP)
        for k in range(7):  # strokes between, like the hands of a clock
            a = k * math.tau / 7 + 0.22
            q0, q1, s_ = flat(a) * R0 * 0.3, flat(a) * R0 * 0.68, flat(a + math.pi / 2) * 0.03
            quad(m, [p + UP * 0.03 for p in (q0 - s_, q1 - s_ * 1.6, q1 + s_ * 1.6, q0 + s_)], [(0, 0), (0.1, 0), (0.1, 0.1), (0, 0.1)], [mulc(fl, 0.9)] * 4, "detail", UP)
        for k in range(7):
            a = k * math.tau / 7 - 0.22
            p = flat(a) * R0
            if k == 4:
                s = M()
                stool(s, rng, (0, 0, 0), 0.42)
                into(m, s, p + UP * 0.16, rot(x=1.62, z=a))
            elif k == 1:  # a stump for the eldest, with her cushion and hat
                c = aged(rng, "#8c8072", 0.5, 0.3)
                turned(m, p - UP * 0.05, [(0.36, 0), (0.29, 0.12), (0.26, 0.5), (0.24, 0.52), (0.001, 0.5)], lambda i, co: mulc(c(co), (0.6, 0.8, 1, 1.2, 1.2)[i]), "bark_thorn", 11, wob=0.1, seed=3)
                hatlet(m, rng, p + UP * 0.46, 0.3, 0.52)
            else:
                stool(m, rng, p, rng.uniform(0.28, 0.5), rng.uniform(0.15, 0.2))
                if k in (0, 3, 5):
                    wax(m, rng, flat(a + 0.35) * R0 * 0.8, rng.uniform(0.1, 0.2), 0.03)
        crock(m, rng, (0, 0, 0), 0.2, 0.3, "#6c6a60", lid=False)
        for k in range(5):  # one spoon each, two are missing
            a = k * 1.2 + 0.4
            pole(m, rng, [flat(a) * 0.08 + UP * 0.2, flat(a) * 0.23 + UP * 0.47], 0.011, 0.013, PALE, 4, "planks")
        shrooms(m, rng, flat(5.2) * 2.05, UP, 4, 0.35, (0.08, 0.16))
        grass(m, rng, [flat(k * 0.63) * 2.05 for k in range(10)], 16, 0.15, (0.2, 0.42))
        return fold(m, homespun="homespun")
    R0 = 1.35
    for q in range(5):
        pts = []
        for j in range(25):
            a = j * math.tau / 24
            tw = j * 1.05 + q * math.tau / 5
            r = R0 + 0.09 * math.cos(tw) + (0.03 * math.sin(a * 5 + q))
            pts.append(V((math.cos(a) * r, math.sin(a) * r, 0.11 + 0.08 * math.sin(tw))))
        pts[-1] = pts[0]
        limb(m, rng, pts, 0.032, 0.026, "bark_thorn", "#8a7c6c", 5)
    for k in range(34):  # thorns and dead twigs
        a = rng.uniform(0, math.tau)
        p = flat(a) * R0 + UP * 0.15
        o = (flat(a) * rng.uniform(-1, 1) + UP * rng.uniform(0.1, 1) + flat(a + 1.57) * rng.uniform(-1, 1)).normalized()
        tube(m, [p, p + o * rng.uniform(0.09, 0.2)], [0.014, 0.002], "bark_thorn", sides=4, colfn=plain("#94846c"))
    for k in range(10):
        a = k * 0.63 + 0.2
        card(m, flat(a) * R0 + UP * 0.1, (flat(a + 1.4) + UP * 0.35).normalized(), rand_unit(rng), 0.42, 0.42, "deadtwig" if k % 3 else "hawthorn", leafc("dead" if k % 3 else "thorn", rng), normal=UP, segs=1)
    for k in range(9):
        a = k * math.tau / 9 + 0.15
        wax(m, rng, flat(a) * R0 + UP * 0.16, rng.uniform(0.09, 0.24), 0.032, None if k in (2, 6) else "glow_candle")
    for k in range(40):  # pebbles curling inwards
        t = k / 40
        a = t * math.tau * 1.8 + 1.0
        p = flat(a) * (1.1 - 0.72 * t)
        s = rng.uniform(0.032, 0.05)
        ball(m, p + UP * 0.02, s, C("#b8b4a4", rng.uniform(0.75, 1.0)), "detail", 0.6, 1)
    c = aged(rng, "#7c705c", 0, 0.01)  # a nest of moss with a poppet lying in it
    turned(m, (0, 0, 0), [(0.34, 0), (0.33, 0.06), (0.24, 0.12), (0.16, 0.06), (0.001, 0.04)], lambda i, co: mixc(c(co), C(MOSSY), 0.5 if i in (1, 2) else 0.2), "bark_thorn", 14, wob=0.2, seed=2)
    poppet(m, rng, (0.0, 0.2, 0.13), rot(x=-1.45, z=0.0), 0.95, "#a49878", "#5c5a56")
    grass(m, rng, [flat(k * 0.63) * 1.6 for k in range(10)], 14, 0.12, (0.2, 0.45))
    return m


def goatskull(m, rng, at, r=ID, s=1.0, horns=True):
    """Long narrow skull with ribbed horns swept back; faces -Y."""
    k = M()
    b, dk = C("#c4bca4"), C("#2a241e")
    prof = [(0.0, 0.12, 0.085, 0.08), (0.05, 0.05, 0.1, 0.095), (0.05, -0.05, 0.095, 0.085), (0.02, -0.14, 0.07, 0.065), (-0.02, -0.24, 0.05, 0.045), (-0.05, -0.32, 0.04, 0.032), (-0.055, -0.355, 0.02, 0.015)]
    n = 10
    rows = []
    for z, y, w, h in prof[::-1]:
        rows.append([V((-math.cos(j * math.tau / n) * w, y, z + math.sin(j * math.tau / n) * h * (1 if math.sin(j * math.tau / n) > 0 else 0.7))) for j in range(n)])
    rows.append([V((0, 0.14, 0))] * n)

    def col(co, nn, i, j):
        d = min((co - V((sx * 0.088, -0.045, 0.045))).length for sx in (-1, 1))
        e = (co - V((0, -0.35, -0.035))).length
        return mixc(mulc(b, 0.8 + 0.25 * nn.z), dk, max(smooth01((0.055 - d) / 0.02), smooth01((0.04 - e) / 0.02)))
    shell(k, rows, "bone", col, 0.4, True, True)
    for sx in (-1, 1):
        turned(k, (sx * 0.083, -0.052, 0.045), [(0.036, -0.008), (0.03, 0.006), (0.001, -0.002)], lambda i, co: mulc(b, 0.9) if i == 0 else dk, "bone", 8, (sx, -0.45, 0.2))
        if horns:
            pts = spline([(sx * 0.05, 0.03, 0.08), (sx * 0.08, 0.06, 0.2), (sx * 0.14, 0.18, 0.31), (sx * 0.23, 0.33, 0.3), (sx * 0.3, 0.42, 0.2)], 4)
            tube(k, pts, [0.034 * (1 - 0.85 * i / 16) * (1.12 if i % 2 else 0.95) for i in range(17)], "bone", sides=6, colfn=lambda f, th, co: mixc(C("#5e5444"), C("#8c806a"), 0.5 + 0.5 * math.sin(f * 50)))
    into(m, k, at, r, s)


def gen_witch_altar(rng, v):
    """A cracked millstone laid on a root stump: the last sheaf, a loaf with a sickle in it, candles, and a goat's skull that watches."""
    m = M()
    pts = [V((0, 0, -0.1)), V((0.03, 0, 0.3)), V((0, 0.02, 0.72))]
    c = bark_col(rng, "#9a8e80", 0.6, height=3)
    tube(m, pts, [0.5, 0.38, 0.46], "bark_thorn", sides=12, colfn=c, rfn=lambda i, th: 1 + 0.12 * math.sin(th * 4 + i))
    for k in range(7):
        a = k * math.tau / 7 + 0.3
        limb(m, rng, [flat(a) * 0.3 + UP * 0.38, flat(a) * 0.62 + UP * 0.16, flat(a + 0.15) * rng.uniform(0.95, 1.25) - UP * 0.08], 0.13, 0.04, "bark_thorn", "#94887a", 7)
    s = M()  # the millstone, in two halves that have slid a little
    for h, off, tilt in ((0, V((0, 0, 0)), 0.02), (1, V((0.035, -0.02, -0.03)), -0.05)):
        k = M()
        arc = [math.pi * h + 0.45 + math.pi * i / 12 for i in range(13)]
        o = [flat(a) * 0.95 * (1 + 0.012 * math.sin(a * 9)) for a in arc]
        i_ = [flat(a) * 0.13 for a in arc]
        g = aged(rng, "#c4c2b6", 0.35, 0.01)
        for a, b, p, q in zip(o, o[1:], i_, i_[1:]):
            for z, sg in ((0.17, 1), (0, -1)):
                w = [a + UP * z, b + UP * z, q + UP * z, p + UP * z]
                quad(k, w if sg > 0 else w[::-1], [(x.x / 1.5, x.y / 1.5) for x in (w if sg > 0 else w[::-1])], [mulc(g(x, UP), 1 if sg > 0 else 0.4) for x in w], "granite", UP * sg)
            quad(k, [a, b, b + UP * 0.17, a + UP * 0.17], [(a.x, 0), (b.x, 0), (b.x, 0.12), (a.x, 0.12)], [mulc(g(x, X), 0.75) for x in (a, b, b, a)], "granite")
        for e in (0, -1):
            w = [i_[e], o[e], o[e] + UP * 0.17, i_[e] + UP * 0.17]
            quad(k, w if e == 0 else w[::-1], [(0, 0), (0.5, 0), (0.5, 0.1), (0, 0.1)], [mulc(C("#8c8a80"), 0.5)] * 4, "granite")
        into(s, k, off, rot(x=tilt))
    into(m, s, (0, 0, 0.7), rot(y=0.03))
    top = 0.885
    goatskull(m, rng, (0.02, 0.38, top + 0.16), rot(x=0.08, z=0.05), 1.25)
    k = M()  # loaf and sickle
    turned(k, (0, 0, 0), [(0.13, 0), (0.17, 0.04), (0.14, 0.1), (0.06, 0.13), (0.001, 0.135)], lambda i, co: mulc(C("#8a6c4c"), (0.5, 0.8, 1, 1.1, 1.1)[i]), "detail", 11, wob=0.12, seed=4)
    into(m, k, (-0.32, -0.3, top))
    arc = [V((-0.32, -0.3, top + 0.12)) + V((math.sin(t) * 0.24, 0.1 * math.cos(t) - 0.1, 0.24 - math.cos(t) * 0.24)) for t in [i * 0.42 for i in range(7)]]
    tube(m, arc, [0.004, 0.012, 0.017, 0.02, 0.02, 0.018, 0.014], "detail", sides=4, colfn=lambda f, th, co: mixc(C("#7c7c78"), C("#6c4c3c"), f))
    pole(m, rng, [arc[-1], arc[-1] + V((-0.17, 0, 0.03))], 0.018, 0.02, OLDWOOD, 6)
    for k in range(9):  # the sheaf, green, tied with a red thread
        d = V((0.75, 0.25, 0.12)) + rand_unit(rng) * 0.13
        card(m, V((0.1, -0.42, top + 0.05)), d, rand_unit(rng), 0.62, 0.35, "barley", leafc("barley_pale", rng), normal=UP, segs=1)
    tie(m, V((0.26, -0.36, top + 0.07)), (0.75, 0.25, 0.12), 0.06, 3, 0.009, "#7a3a34")
    for x, y, h in ((-0.62, 0.22, 0.2), (-0.5, 0.42, 0.12), (0.52, 0.42, 0.24), (0.68, 0.2, 0.1), (0.62, 0.32, 0.15)):
        wax(m, rng, (x, y, top + 0.0), h, 0.034, None if h == 0.12 else "glow_candle")
    shrooms(m, rng, (0.55, -0.5, 0.1), (0.5, -0.8, 0.3), 4, 0.25, (0.08, 0.15))
    grass(m, rng, [flat(k * 0.7) * 0.9 for k in range(9)], 16, 0.15, (0.25, 0.5))
    return m


def gen_witch_brooms(rng, v):
    """1 besoms leaned on a rail, and one that stands by itself; 2 the broom maker's trestle: birch twigs in bundles, a broom half bound."""
    m = M()
    if v == 0:
        forked(m, rng, (-0.95, 0.2, -0.15), (-0.9, 0.22, 1.0), 0.05)
        forked(m, rng, (0.7, 0.25, -0.15), (0.72, 0.22, 0.9), 0.05)
        pole(m, rng, [(-1.15, 0.22, 1.12), (0.95, 0.22, 1.0)], 0.035, 0.03, OLDWOOD, 7, caps=("flat", "flat"))
        for x, lean, tw, h in ((-0.7, 0.12, "#7c6e5c", 1.72), (-0.2, -0.1, "#6a5e50", 1.55), (0.38, 0.16, "#8a7c68", 1.85)):
            f = V((x, -0.18, 0.02))
            t = V((x + lean, 0.24 + 0.1, h))
            b = f.lerp(t, 0.36)
            besom(m, rng, t, b, bush=(b - f).length, twig=tw)
        besom(m, rng, (1.38, -0.35, 1.9), (1.36, -0.32, 0.62), bush=0.62, twig="#746656", n=30)  # nobody holds it
        ribbon(m, rng, (1.38, -0.35, 1.45), 0.4, 0.05, "#6e3a34", 0.9)
        hatlet(m, rng, V((-0.98, 0.22, 1.24)), 0.28, 0.5, axis=(0.15, -0.2, 1))
        for x in (-0.95, 0.7, 1.36):
            grass(m, rng, [(x, 0.1, 0)], 4, 0.2, (0.22, 0.42))
        return m
    for x in (-0.6, 0.6):  # trestle
        for sy in (-1, 1):
            pole(m, rng, [(x + rng.uniform(-0.05, 0.05), sy * 0.33, -0.04), (x, sy * 0.06, 0.74)], 0.04, 0.035, OLDWOOD, 6)
        board(m, rng, (x, -0.2, 0.3), (x, 0.2, 0.3), 0.07, 0.04, UP, DARKWOOD, 1)
    board(m, rng, (-0.95, 0, 0.78), (0.95, 0, 0.76), 0.3, 0.07, UP, OLDWOOD, 3, moss=0.2)
    besom(m, rng, (-1.2, 0.0, 0.88), (0.25, -0.02, 0.89), bush=0.58, n=24)
    c = grade("#746656", "#8c7e6a")
    for (x, y, yaw), n in (((-0.35, -0.72, 0.25), 20), ((0.5, -0.8, -0.3), 18), ((0.05, -0.68, 0.05), 14)):
        d = flat(yaw)
        for k in range(n):
            o = V((0, math.cos(k * 2.4), abs(math.sin(k * 2.4)))) * 0.11 * math.sqrt((k + 0.5) / n)
            z = 0.06 if n > 14 else 0.2
            p = V((x, y, z)) + o - d * 0.5
            tube(m, [p, p + d * 0.55 + o * 0.2, p + d * rng.uniform(1.0, 1.2) + o * 1.1 + rand_unit(rng) * 0.03], [0.009, 0.008, 0.003], "bark_thorn", sides=3, colfn=c)
        tie(m, V((x, y, (0.1 if n > 14 else 0.24))) - d * 0.22, d, 0.115, 3, 0.012)
    for k in range(3):  # peeled handles
        pole(m, rng, [(0.95 + k * 0.09, 0.35, -0.02), (0.62 + k * 0.11, 0.06, 1.5 + 0.12 * k)], 0.018, 0.017, PALE, 6, caps=(None, "flat"))
    tube(m, [V((0.5 + math.cos(t) * 0.09, 0.02 + math.sin(t) * 0.09, 0.82 + t * 0.002)) for t in [i * 0.7 for i in range(24)]], [0.011] * 24, "detail", sides=4, colfn=plain("#968a70"))
    blade_ = [V((0.72, -0.08, 0.815)), V((0.9, -0.11, 0.815))]
    tube(m, blade_, [0.012, 0.01], "detail", sides=5, colfn=plain("#5a4a3c"))
    grass(m, rng, [(-0.6, 0.35, 0), (0.6, 0.35, 0), (0.95, -0.3, 0), (-1, -0.5, 0)], 9, 0.2, (0.22, 0.4))
    return m


def gen_witch_shelf(rng, v):
    """1 a kitchen dresser carried out of doors, leaning into the ground; 2 shelves hung between two dead trees that still grow a leaf or two."""
    m = M()
    if v == 0:
        s = M()
        W_, D, H_ = 1.4, 0.42, 1.95
        for sx in (-1, 1):
            board(s, rng, (sx * W_ / 2, D / 2 - 0.02, 0), (sx * W_ / 2, D / 2 - 0.02, H_), 0.06, 0.3, Y, OLDWOOD, 2)
            board(s, rng, (sx * W_ / 2, 0, 0), (sx * W_ / 2, 0, 0.85), D, 0.05, X, OLDWOOD, 2)
        for k in range(5):
            x = -W_ / 2 + W_ * (k + 0.5) / 5
            if k != 3:
                board(s, rng, (x, D / 2, 0.1), (x, D / 2, H_ - 0.05), W_ / 5 * 0.96, 0.025, -Y, rng.choice(WOODS), 1)
        board(s, rng, (-W_ / 2 - 0.1, -0.06, 0.88), (W_ / 2 + 0.1, -0.06, 0.88), 0.62, 0.06, UP, "#847a6c", 2, moss=0.1)
        for z in (1.3, 1.65):
            board(s, rng, (-W_ / 2, 0.08, z), (W_ / 2, 0.08, z - (0.05 if z > 1.5 else 0)), 0.28, 0.035, UP, OLDWOOD, 2, moss=0.1)
        board(s, rng, (-W_ / 2 - 0.12, 0.05, H_ + 0.02), (W_ / 2 + 0.12, 0.05, H_ + 0.05), 0.42, 0.07, UP, "#6a6056", 2, moss=0.9)
        board(s, rng, (-W_ / 2, -0.02, H_ - 0.09), (W_ / 2, -0.02, H_ - 0.09), 0.12, 0.03, -Y, DARKWOOD, 2)
        for sx, a in ((-1, 0.0), (1, 0.9)):  # two doors, one hangs open
            d = V((math.cos(a) * -sx, -math.sin(a), 0))
            n = V((-math.sin(a) * sx, -math.cos(a), 0)) if a else -Y
            h0 = V((sx * W_ / 2, -D / 2 - 0.01, 0))
            for k in (0.25, 0.75):
                board(s, rng, h0 + d * 0.66 * k + UP * 0.1, h0 + d * 0.66 * k + UP * 0.82, 0.33, 0.03, n, "#60665a", 1)
            p = h0 + d * 0.58 + n * 0.025 + UP * 0.5
            ball(s, p, 0.022, C("#4c4844"), "detail", 1, 1)
        shell(s, [[V((x, -0.05, z)) for x in (0.02, W_ / 2)] for z in (0.08, 0.84)], "planks", lambda co, n, i, j: NIGHT, 1, False)
        jar(s, rng, (0.35, -0.1, 0.1), 0.1, 0.24)
        x = -0.55
        for z, y in ((1.32, 0.08), (1.64, 0.08)):
            x = -W_ / 2 + 0.12
            while x < W_ / 2 - 0.1:
                k = rng.random()
                w = rng.uniform(0.05, 0.075)
                zz = z - (0.05 * (x / W_ + 0.5) if z > 1.5 else 0)
                if k < 0.62:
                    jar(s, rng, (x + w, y + rng.uniform(-0.04, 0.03), zz), w, rng.uniform(0.13, 0.22), glow=False, n=7)
                elif k < 0.82:
                    bottle(s, rng, (x + w, y, zz), UP, w * 0.8, rng.uniform(0.18, 0.24), n=7)
                x += w * 2 + rng.uniform(0.01, 0.07)
        crock(s, rng, (-0.48, -0.1, 0.91), 0.12, 0.2, "#7c8078")
        tome(s, rng, (-0.12, -0.12, 0.91), 0.3)
        tome(s, rng, (-0.1, -0.1, 0.99), -0.15, 0.2, 0.26, 0.05, "#4c5048")
        wax(s, rng, (0.2, -0.18, 0.91), 0.14)
        turned(s, (0.5, -0.12, 0.91), [(0.05, 0), (0.1, 0.03), (0.115, 0.13), (0.09, 0.13), (0.06, 0.05), (0.001, 0.04)], lambda i, co: mulc(C("#8c8a80"), (0.6, 0.8, 1, 0.8, 0.4, 0.3)[i]), "detail", 10)
        pole(s, rng, [(0.5, -0.12, 0.97), (0.6, -0.2, 1.14)], 0.018, 0.026, "#8c8a80", 6, "detail", ("flat", "flat"))
        for x, k in ((-0.74, 3), (0.72, 0)):
            anybunch(s, rng, (x, -0.13, H_ - 0.08), 0.34, k)
        shrooms(s, rng, (0.45, 0.05, H_ + 0.07), UP, 3, 0.2, (0.06, 0.12))
        into(m, s, (0, 0, -0.05), rot(y=0.055, x=-0.03))
        grass(m, rng, [(-0.7, -0.2, 0), (0.7, -0.2, 0), (0, 0.35, 0), (-0.6, 0.3, 0)], 12, 0.2, (0.25, 0.5))
        return fold(m)
    for sx in (-1, 1):
        f = V((sx * 1.05, 0.05, -0.15))
        t = V((sx * 0.95, 0.05, 2.0))
        pts = crook(rng, f, t, 6, 0.05)
        limb(m, rng, pts, 0.11, 0.05, tint="#9a8e80")
        for k in range(4):
            p, d = point_on(pts, 0.6 + 0.12 * k)
            e = p + V((sx * rng.uniform(0.1, 0.5) if k != 1 else -sx * 0.4, rng.uniform(-0.3, 0.3), rng.uniform(0.35, 0.7)))
            limb(m, rng, crook(rng, p, e, 4, 0.12, start=d), 0.035, 0.008, tint="#9a8e80", sides=5)
            if k % 2:
                card(m, e, (e - p).normalized(), rand_unit(rng), 0.45, 0.45, "deadtwig", leafc("dead", rng), normal=UP, segs=1)
        sprout(m, rng, pts[-1], 3, 0.36, "broadleaf_round", "gloom")
    for i, z in enumerate((0.55, 1.05, 1.55)):
        tl = (0.0, 0.05, -0.04)[i]
        board(m, rng, (-0.98, -0.02, z - tl), (0.98, -0.02, z + tl), 0.32, 0.045, UP, rng.choice(WOODS), 3, 1.4, 0.3)
        for sx in (-1, 1):
            tie(m, V((sx * 0.97, 0.03, z + sx * tl)), (0, 0.2, 1), 0.12, 2, 0.013)
        x = -0.78
        while x < 0.78:
            k = rng.random()
            w = rng.uniform(0.05, 0.095)
            p = V((x + w, -0.02 + rng.uniform(-0.04, 0.04), z + 0.02 + tl * (x + w)))
            if k < 0.5:
                jar(m, rng, p, w, w * rng.uniform(2, 2.9), n=7, glow=(i == 1 and 0.0 < x < 0.35))
            elif k < 0.68:
                bottle(m, rng, p, UP, w * 0.7, 0.25, n=7)
            elif k < 0.8:
                crock(m, rng, p, w * 1.1, w * 2, "#8c8474", True, 9)
            elif k < 0.88:
                goatskull(m, rng, p + UP * 0.05, rot(z=0.3), 0.45, False)
                x += 0.06
            x += w * 2 + rng.uniform(0.0, 0.08)
    for x, k in ((-0.6, 1), (-0.1, 4), (0.45, 2)):
        anybunch(m, rng, (x, -0.16, 0.52), 0.32, k)
    grass(m, rng, [(-1.05, 0, 0), (1.05, 0, 0)], 11, 0.22, (0.25, 0.5))
    return fold(m, bone="detail")


def gen_witch_jars(rng, v):
    """1 a family of jars on the ground, one of them has a light in it; 2 a plank on two stones with the big pickling crock; 3 a cart box of packed jars, straw between, one broken."""
    m = M()
    if v == 0:
        for x, y, r, h, g in ((0, 0.05, 0.17, 0.46, 0), (0.33, -0.08, 0.12, 0.27, 1), (-0.29, -0.06, 0.14, 0.31, 0), (0.08, -0.31, 0.09, 0.19, 0), (-0.14, -0.33, 0.075, 0.23, 0), (0.42, 0.24, 0.1, 0.38, 0), (-0.36, 0.26, 0.09, 0.2, 0)):
            jar(m, rng, (x, y, -0.02), r, h, glow=bool(g), n=11)
        bottle(m, rng, (-0.52, -0.3, 0.05), (0.75, -0.55, 0.05), 0.055, 0.28)
        shrooms(m, rng, (0.6, -0.15, 0), UP, 3, 0.2, (0.06, 0.12))
        grass(m, rng, [flat(k * 0.8) * 0.5 for k in range(8)], 13, 0.12, (0.2, 0.4))
        return m
    if v == 1:
        cobble(m, rng, (0.27, 0.25, 0.32), (-0.6, 0, -0.03))
        cobble(m, rng, (0.28, 0.23, 0.31), (0.6, 0.02, -0.03))
        board(m, rng, (-0.95, 0, 0.36), (0.95, 0, 0.33), 0.36, 0.055, UP, OLDWOOD, 3, 1.3)
        z = 0.375
        crock(m, rng, (0.0, 0.0, z - 0.01), 0.21, 0.36, "#7c8078", False, 13)  # cabbage under a plate and a stone
        turned(m, (0, 0, z + 0.3), [(0.001, 0), (0.17, 0.005), (0.175, 0.02), (0.001, 0.02)], lambda i, co: C("#8a7a64", (0.5, 0.6, 1, 1)[i]), "detail", 11)
        cobble(m, rng, (0.1, 0.09, 0.09), (0.01, 0, z + 0.32), 0)
        for x, r, h, g in ((-0.78, 0.085, 0.22, 0), (-0.55, 0.1, 0.17, 0), (-0.34, 0.07, 0.25, 0), (0.36, 0.09, 0.2, 1), (0.57, 0.07, 0.15, 0), (0.77, 0.085, 0.24, 0)):
            jar(m, rng, (x, rng.uniform(-0.05, 0.05), z + (0.005 if x < 0 else -0.015)), r, h, glow=bool(g), n=10)
        roots(m, rng, (-0.4, -0.2, 0.33), 3, 0.2)
        jar(m, rng, (0.25, -0.3, 0), 0.11, 0.28, n=10)
        wax(m, rng, (-0.18, -0.12, z), 0.07)
        grass(m, rng, [(-0.7, -0.1, 0), (0.7, 0, 0), (0, 0.25, 0)], 13, 0.25, (0.2, 0.42))
        return m
    s = M()
    w, d, h = 0.95, 0.6, 0.36
    for sx in (-1, 1):
        for z in (0.09, 0.27):
            board(s, rng, (sx * w / 2, -d / 2, z), (sx * w / 2, d / 2, z), 0.17, 0.03, X, OLDWOOD, 1)
            board(s, rng, (-w / 2, sx * d / 2, z), (w / 2, sx * d / 2, z), 0.17, 0.03, Y, rng.choice(WOODS), 2)
        for sy in (-1, 1):
            board(s, rng, (sx * (w / 2 - 0.04), sy * (d / 2 + 0.02), 0), (sx * (w / 2 - 0.04), sy * (d / 2 + 0.02), h + 0.05), 0.07, 0.03, Y, DARKWOOD, 1)
    quad(s, rect(w, d, 0.2), [(0, 0), (0.6, 0), (0.6, 0.4), (0, 0.4)], [C("#8c8468", 0.8)] * 4, "straw", UP)
    for i in range(4):
        for j in range(2):
            if (i, j) == (2, 0):
                continue
            jar(s, rng, (-0.35 + i * 0.235, -0.14 + j * 0.28, 0.17), rng.uniform(0.08, 0.1), rng.uniform(0.24, 0.32), glow=(i, j) == (3, 0))
    for k in range(16):
        d_ = (UP * 0.5 + rand_unit(rng)).normalized()
        card(s, (rng.uniform(-0.42, 0.42), rng.uniform(-0.25, 0.25), 0.22), d_, rand_unit(rng), 0.2, 0.2, "grass_short", leafc("straw", rng), normal=UP, segs=1)
    into(m, s, (0, 0, 0.02), rot(y=-0.05, z=0.15))
    k = M()  # the broken one
    prof = [(0.001, 0), (0.08, 0.0), (0.1, 0.02), (0.1, 0.12)]
    turned(k, (0, 0, 0), prof, lambda i, co: C("#8ca094", (0.5, 0.6, 0.9, 1.1)[i]), "gloss_wet", 9)
    turned(k, (0, 0, 0.004), [(0.092, 0.12), (0.092, 0.02), (0.001, 0.01)], lambda i, co: C("#5c6c60", 0.7), "gloss_wet", 9)
    into(m, k, (0.68, -0.42, 0.07), rot(x=1.2, z=0.8))
    for k in range(5):
        p = V((0.62 + rng.uniform(-0.15, 0.2), -0.6 + rng.uniform(-0.12, 0.1), 0.012))
        a = rng.uniform(0, 6)
        quad(m, [p, p + flat(a) * 0.07, p + flat(a + 0.8) * 0.09], [(0, 0)] * 3, [C("#94a89c")] * 3, "gloss_wet", (UP + rand_unit(rng) * 0.3).normalized() if False else UP)
    roots(m, rng, (0.56, -0.62, 0.05), 1, 0.12)
    grass(m, rng, [(-0.5, 0.2, 0), (0.5, 0.3, 0), (-0.3, -0.35, 0), (0.75, -0.3, 0)], 12, 0.15, (0.2, 0.42))
    return m


def gen_witch_drying(rng, v):
    """1 a cart wheel on a pole, herbs and roots hanging from every spoke; 2 a ladder laid over two crossed sticks, bunches, strings of mushrooms, a row of socks among them."""
    m = M()
    if v == 0:
        pole(m, rng, crook(rng, (0, 0, -0.2), (0.06, 0, 2.15), 5, 0.02), 0.075, 0.055, OLDWOOD, 8)
        c = V((0.06, 0, 2.1))
        tl = rot(x=0.1, y=0.12)
        at = lambda a, q, z=0.0: c + tl @ (flat(a) * q + UP * z)  # noqa: E731
        n = 16
        w = aged(rng, mulc(C(OLDWOOD), 1.3), 0.5, 0.1)
        gap = 13
        tube(m, [at(k * math.tau / n, 0.8) for k in range(n + 1)], [0.045] * (n + 1), "planks", sides=6, colfn=lambda f, th, co: w(co, UP * 0.8))
        for k in range(8):
            a = (k + 0.5) * math.tau / 8
            if k != 5:
                pole(m, rng, [at(a, 0.06), at(a, 0.8)], 0.028, 0.022, OLDWOOD, 5)
        turned(m, at(0, 0, -0.12), [(0.06, 0), (0.12, 0.05), (0.12, 0.18), (0.07, 0.24), (0.001, 0.24)], lambda i, co: mulc(w(co, UP), (0.6, 0.8, 1, 1, 1)[i]), "planks", 9)
        for k in range(13):
            a = k * math.tau / 13 + 0.1
            p = at(a, 0.8, -0.04)
            ln = rng.uniform(0.08, 0.3)
            cordage(m, p, p - UP * ln, 0.006)
            if k in (3, 9):
                roots(m, rng, p - UP * ln, 3, 0.22)
            else:
                anybunch(m, rng, p - UP * ln, rng.uniform(0.32, 0.46), k)
        gourd(m, rng, at(0, 0, 0.27), 0.13, "#7c8c6c")
        for k in range(4):
            a = k * math.tau / 4 + 0.4
            cobble(m, rng, (0.17, 0.14, 0.13), flat(a) * 0.16, 0.6)
        crock(m, rng, (0.5, -0.35, 0), 0.15, 0.2, lid=False)
        grass(m, rng, [(0, 0, 0), (0.3, 0.2, 0), (-0.3, -0.1, 0)], 9, 0.25, (0.22, 0.45))
        return fold(m, homespun="planks")
    for x in (-1.15, 1.15):
        for s in (-1, 1):
            pole(m, rng, [(x + rng.uniform(-0.06, 0.06), s * 0.5, -0.12), (x, -s * 0.13, 1.95)], 0.042, 0.03, OLDWOOD, 7)
        tie(m, (x, 0, 1.55), Y, 0.06, 4, 0.013)
    z = 1.68
    for y in (-0.17, 0.17):
        pole(m, rng, [(-1.45, y, z + 0.04), (-0.4, y, z - 0.03), (0.5, y, z - 0.04), (1.45, y, z)], 0.035, 0.03, OLDWOOD, 6, caps=("flat", "flat"))
    for k in range(8):
        x = -1.25 + k * 0.36
        pole(m, rng, [(x, -0.2, z), (x, 0.2, z)], 0.018, 0.018, PALE, 5, caps=("flat", "flat"))
    for k in range(9):
        x = -1.2 + k * 0.3
        y = -0.17 if k % 2 else 0.17
        p = V((x, y, z - 0.02))
        ln = rng.uniform(0.04, 0.16)
        cordage(m, p, p - UP * ln, 0.006)
        if k in (2, 6):  # mushrooms on a string
            for j in range(7):
                q = p - UP * (ln + j * 0.075)
                turned(m, q, [(0.001, -0.02), (0.045, 0), (0.03, 0.02), (0.001, 0.03)], lambda i, co: C("#8c7c64", (0.6, 0.8, 1, 1)[i]), "detail", 7, (UP + rand_unit(rng) * 0.6).normalized())
            cordage(m, p, p - UP * 0.65, 0.005)
        elif k == 4:
            roots(m, rng, p - UP * ln, 4, 0.26)
        else:
            anybunch(m, rng, p - UP * ln, rng.uniform(0.36, 0.5), k)
    for k, c in enumerate(("#7c746a", "#7a4a44", "#6c7468")):  # three odd socks
        sock(m, rng, (0.35 + k * 0.2, -0.21, z - 0.0), 0.3, c)
    fur(m, rng, (0.1, -0.1, 0.0), 0.05, 0.75, 0.35, "#8c8474", 0.02)
    grass(m, rng, [(-1.15, 0.4, 0), (1.15, 0.4, 0), (-1.15, -0.4, 0), (1.15, -0.4, 0)], 12, 0.2, (0.22, 0.45))
    m.faces = [(*f[:3], "homespun", f[4]) if f[3] == "hide" else f for f in m.faces]
    return m


def sock(m, rng, at, h=0.3, tint="#7c746a", toe=1):
    """A striped sock hanging by its top."""
    p, c = V(at), C(tint)
    pts = [p, p - UP * h * 0.4, p - UP * h * 0.75, p + V((toe * 0.05, 0, -h * 0.98)), p + V((toe * 0.16, 0, -h * 1.02)), p + V((toe * 0.2, 0, -h * 1.0))]
    tube(m, pts, [0.05, 0.045, 0.04, 0.045, 0.038, 0.012], "homespun", sides=7, tex_w=0.3, tex_h=0.5, colfn=lambda f, th, co: mulc(c, 1.15 if int(f * 9) % 2 else 0.7))


def gen_witch_charms(rng, v):
    """1 keys, spoons and hagstones on a crooked staff, 2 a wreath of thorn with a straw star, 3 a bent sapling with bones and bottles that knock together, 4 a cord of horseshoes and holed stones between two stakes."""
    m = M()
    foot = [(0, 0, 0)]
    if v == 0:
        pts = pole(m, rng, crook(rng, (0, 0, -0.2), (0.12, 0, 2.2), 6, 0.05), 0.05, 0.03, OLDWOOD, 7)
        a, b = V((-0.52, -0.03, 1.86)), V((0.62, -0.03, 1.98))
        pole(m, rng, [a, V((0.0, -0.05, 1.88)), b], 0.03, 0.02, OLDWOOD, 6, caps=("flat", "flat"))
        tie(m, (0.1, -0.02, 1.9), (0.2, 0, 1), 0.06, 4, 0.012)
        for k in range(8):
            p = a.lerp(b, (k + 0.4) / 8)
            ln = rng.uniform(0.2, 0.6)
            q = p - UP * ln
            cordage(m, p, q, 0.006)
            if k % 4 == 0:  # key
                turned(m, q - UP * 0.05, [(0.045, -0.006), (0.045, 0.006), (0.022, 0.006), (0.022, -0.006), (0.045, -0.006)], lambda i, co: C("#5c4e44"), "metal_iron", 9, Y)
                tube(m, [q - UP * 0.09, q - UP * 0.27], [0.009] * 2, "metal_iron", sides=5, colfn=plain("#5c4e44"), cap1="flat", cap_mat="metal_iron")
                place(m, _bm_box((0.026, 0.006, 0.022), 0), "metal_iron", q + V((0.026, 0, -0.24)), col=C("#5c4e44"))
            elif k % 4 == 1:  # holed stone
                hagstone(m, rng, q - UP * 0.07, 0.075)
            elif k % 4 == 2:  # spoon
                tube(m, [q, q - UP * 0.16], [0.007, 0.009], "detail", sides=5, colfn=plain(PALE))
                turned(m, q - UP * 0.2, [(0.001, -0.012), (0.035, 0), (0.028, 0.002), (0.001, -0.004)], lambda i, co: C(PALE, (0.7, 1, 0.8, 0.6)[i]), "detail", 8, -Y)
            else:
                feather(m, rng, q, 0.26)
                feather(m, rng, q, 0.22)
        ribbon(m, rng, (0.12, 0, 2.12), 0.5, 0.06, "#6e3a34", 0.7)
    elif v == 1:
        pole(m, rng, crook(rng, (0, 0.05, -0.2), (0.0, 0.05, 2.25), 5, 0.02), 0.05, 0.035, OLDWOOD, 7)
        c = V((0, -0.05, 1.68))
        R0 = 0.44
        for q in range(4):
            pts = [c + V((math.cos(j * math.tau / 20) * (R0 + 0.045 * math.cos(j * 1.3 + q * 1.57)), 0.045 * math.sin(j * 1.3 + q * 1.57), math.sin(j * math.tau / 20) * (R0 + 0.045 * math.cos(j * 1.3 + q * 1.57)))) for j in range(20)]
            limb(m, rng, pts + [pts[0]], 0.018, 0.018, tint="#8c7e6c", sides=5)
        for k in range(26):
            a = rng.uniform(0, math.tau)
            p = c + V((math.cos(a), 0, math.sin(a))) * R0
            d = (V((math.cos(a), 0, math.sin(a))) * rng.uniform(-0.6, 1) + rand_unit(rng) * 0.8).normalized()
            tube(m, [p, p + d * rng.uniform(0.07, 0.15)], [0.01, 0.002], "bark_thorn", sides=4, colfn=plain("#9a8a72"))
        for k in range(9):
            a = 3.6 + k * 0.27
            p = c + V((math.cos(a), -0.05, math.sin(a))) * R0
            card(m, p, (V((-math.sin(a), 0, math.cos(a))) + rand_unit(rng) * 0.5).normalized(), rand_unit(rng), 0.26, 0.26, "hawthorn", leafc("thorn", rng), normal=(-Y + UP * 0.5), segs=1, face=-Y)
            if k % 2:
                ball(m, p + V((0, -0.05, 0.03)), 0.02, C("#7a3a34"), "detail", 1, 1)
        for k in range(4):  # a straw star, eight rays, bound in the middle
            a = k * math.pi / 4 + 0.1
            o = V((math.cos(a), 0, math.sin(a)))
            for w in (-0.02, 0.0, 0.02):
                n_ = V((-o.z, 0, o.x)) * w
                tube(m, [c - o * R0 * (0.95 - abs(w) * 6) - n_ * 2.2 - Y * 0.01 * k, c - Y * (0.02 + 0.01 * k), c + o * R0 * (0.95 - abs(w) * 6) + n_ * 2.2 - Y * 0.01 * k], [0.006, 0.008, 0.006], "detail", sides=4, colfn=plain("#b0a884"))
        for q in (0.4, 0.44):
            tube(m, [c + V((math.cos(j * math.tau / 16) * R0 * q, -0.045 + 0.012 * (-1) ** j, math.sin(j * math.tau / 16) * R0 * q)) for j in range(17)], [0.006] * 17, "detail", sides=3, colfn=plain("#7a3a34"))
        for x, ln in ((-0.2, 0.32), (0.02, 0.45), (0.22, 0.28)):
            p = c + V((x, 0, -math.sqrt(R0 * R0 - x * x)))
            cordage(m, p, p - UP * ln, 0.005)
            feather(m, rng, p - UP * ln, 0.24)
            ball(m, p - UP * ln, 0.022, C("#b4aa90"), "detail", 1, 1)
        anybunch(m, rng, (0.0, -0.02, 2.2), 0.3, 3)
    elif v == 2:
        pts = spline([(-0.35, 0, -0.2), (-0.4, 0, 0.8), (-0.3, 0.02, 1.7), (0.1, 0.03, 2.3), (0.65, 0, 2.3), (0.98, -0.02, 1.95)], 3)
        limb(m, rng, pts, 0.07, 0.014, tint="#9a8e80")
        for i, s in ((8, 1), (11, -1)):
            limb(m, rng, crook(rng, pts[i], pts[i] + V((s * 0.3 - 0.1, 0.2, 0.45)), 4, 0.12), 0.024, 0.006, tint="#9a8e80", sides=5)
        for k in range(9):
            p, _ = point_on(pts, 0.6 + 0.4 * k / 9)
            ln = rng.uniform(0.25, 0.75)
            q = p - UP * ln
            cordage(m, p, q, 0.005)
            if k % 3 == 1:
                bottle(m, rng, q, -UP, 0.045, 0.24, cork=False)
            elif k % 3 == 2:
                d = V((rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), -1)).normalized()
                tube(m, [q, q + d * 0.03, q + d * 0.17, q + d * 0.2], [0.016, 0.011, 0.01, 0.017], "bone", sides=6, colfn=plain(BONE), cap0="flat", cap1="flat", cap_mat="bone")
            else:
                tube(m, [q, q - UP * 0.22], [0.012, 0.012], "bone", sides=6, colfn=plain("#b0a68c"), cap0="flat", cap1="flat", cap_mat="bone")
        goatskull(m, rng, (-0.42, -0.1, 1.25), rot(x=0.25), 0.8, False)
        foot = [(-0.35, 0, 0)]
    else:
        for x in (-0.95, 0.95):
            pole(m, rng, crook(rng, (x, 0, -0.2), (x * 1.05, 0, 1.45), 4, 0.05), 0.05, 0.035, OLDWOOD, 7)
        P_ = [V((-0.98 + 1.96 * i / 14, 0, 1.36 - 0.3 * math.sin(math.pi * i / 14))) for i in range(15)]
        tube(m, P_, [0.013] * 15, "detail", sides=5, colfn=plain("#8c8068"))
        for x in (-0.99, 0.99):
            tie(m, (x, 0, 1.36), UP, 0.045, 3, 0.013)
        for k, i in enumerate((2, 4, 6, 8, 10, 12)):
            p = P_[i]
            q = p - UP * (0.1 + 0.05 * (k % 2))
            cordage(m, p, q, 0.006)
            if k % 2 == 0:
                hagstone(m, rng, q - UP * 0.1, rng.uniform(0.09, 0.13))
            else:
                horseshoe(m, q, 0.09)
        for i in (3, 7, 11):
            ribbon(m, rng, P_[i], 0.3, 0.05, ("#6e3a34", "#6c7a80", "#7c6c78")[i // 4], 1.1)
        wax(m, rng, (-0.7, -0.15, 0), 0.12)
        foot = [(-0.95, 0, 0), (0.95, 0, 0)]
    for p in foot:
        for k in range(3):
            cobble(m, rng, (0.13, 0.11, 0.1), V(p) + flat(k * 2.1) * 0.13, 0.6)
    grass(m, rng, foot, 8, 0.25, (0.2, 0.42))
    return m


def feather(m, rng, at, ln=0.25, tint="#5c5a58"):
    a = rng.uniform(0, 3)
    R.blade(m, V(at), (V((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), -1))).normalized(), flat(a), ln, ln * 0.24, "feather", C(tint), C("#8c8880"), 0.2)


def hagstone(m, rng, c, r, col="#a4a69c", mat="granite", axis=Y, hole=0.36, flat_=0.4):
    """A stone with a hole worn through it."""
    q = V(axis).to_track_quat("Z", "Y").to_matrix()
    n, k = 12, 8
    sd = rng.uniform(0, 50)
    rows = []
    for i in range(k + 1):
        t = i * math.tau / k
        row = []
        for j in range(n):
            a = j * math.tau / n
            out = 1 + 0.35 * noise.noise(V((math.cos(a) * 1.2, math.sin(a) * 1.2, sd)))
            mid = (1 + hole) / 2
            w = (1 - hole) / 2
            rr = mid - w * math.cos(t)
            rr = rr * (out if rr > mid else 1)
            row.append(V(c) + q @ V((math.cos(a) * rr * r, math.sin(a) * rr * r, -math.sin(t) * w * r * flat_ * 1.6)))
        rows.append(row)
    cc = aged(rng, col, 0.2, 0.01)
    shell(m, rows[::-1], mat, lambda co, nn, i, j: cc(co, nn), 0.9, True, True)


def horseshoe(m, at, r=0.08, tint="#5e4a40", mat="metal_iron"):
    at = V(at) - UP * r
    pts = [at + V((math.sin(t) * r * (0.92 if abs(t) > 2 else 1), 0, math.cos(t) * r * 1.15)) for t in [-2.5 + 5.0 * i / 10 for i in range(11)]]
    tube(m, pts, [r * 0.16] * 11, mat, sides=5, colfn=plain(tint), cap0="flat", cap1="flat", cap_mat=mat)


def gen_witch_poppet(rng, v):
    """1 sits on a stump and looks at who comes, 2 nailed to a post by its coat, pins in it, 3 a father, a mother and a child on a tiny bench; there is room for one more."""
    m = M()
    if v == 0:
        c = bark_col(rng, "#9a8e80", 0.6, height=3)
        tube(m, [V((0, 0, -0.1)), V((0, 0, 0.15)), V((0.01, 0, 0.42))], [0.3, 0.21, 0.2], "bark_thorn", sides=11, colfn=c, rfn=lambda i, th: 1 + 0.1 * math.sin(th * 4 + i), cap1="flat", cap_mat="planks")
        poppet(m, rng, (0.0, 0.0, 0.43), rot(z=0.15), 1.5, "#9c8f74", "#5e6a5c", 0, "straw", True, 0.1)
        hatlet(m, rng, (0.0, 0.02, 0.43 + 0.33 * 1.5), 0.17, 0.26, axis=(0.15, 0.2, 1))
        shrooms(m, rng, (0.2, -0.15, 0.05), (0.5, -0.5, 0.6), 3, 0.15, (0.05, 0.1))
        wax(m, rng, (-0.32, -0.25, 0), 0.08)
        grass(m, rng, [flat(k) * 0.3 for k in range(6)], 9, 0.1, (0.18, 0.35))
    elif v == 1:
        pole(m, rng, crook(rng, (0, 0, -0.2), (0.05, 0.02, 1.7), 5, 0.02), 0.085, 0.07, OLDWOOD, 8)
        board(m, rng, (-0.3, -0.09, 1.36), (0.36, -0.09, 1.42), 0.13, 0.035, -Y, OLDWOOD, 1)
        poppet(m, rng, (0.03, -0.17, 0.86), rot(y=0.12), 1.5, "#94866c", "#6a4440", 7, "dead", False, 0.38)
        tube(m, [V((0.03, -0.1, 1.33)), V((0.02, -0.3, 1.36))], [0.011, 0.016], "metal_iron", sides=5, colfn=plain("#5a4a40"), cap1="flat", cap_mat="metal_iron")
        for x in (-0.28, 0.34):
            cordage(m, (x, -0.1, 1.36), (x * 1.0, -0.12, 1.16), 0.006)
            feather(m, rng, (x, -0.12, 1.16), 0.2)
        horseshoe(m, (0.04, -0.09, 1.66), 0.07)
        grass(m, rng, [(0, 0, 0)], 7, 0.18, (0.2, 0.4))
    else:
        board(m, rng, (-0.5, 0, 0.26), (0.5, 0, 0.27), 0.22, 0.04, UP, OLDWOOD, 2)
        for x in (-0.42, 0.42):
            board(m, rng, (x, 0, -0.03), (x, 0, 0.25), 0.18, 0.04, X, DARKWOOD, 1)
        poppet(m, rng, (-0.34, 0, 0.28), rot(z=0.1), 1.15, "#94866c", "#5c5e5a", 0, "dead", True, 0.3)
        poppet(m, rng, (-0.08, 0, 0.28), rot(z=-0.1), 1.05, "#a49878", "#6e4a48", 0, "straw", True, 0.3)
        poppet(m, rng, (0.13, 0, 0.28), rot(z=-0.05, y=0.12), 0.7, "#9c8f74", "#6c7a6c", 0, "straw", True, 0.3)
        for x in (0.05, 0.13):  # tiny cups
            turned(m, (x - 0.12, -0.24, 0), [(0.02, 0), (0.032, 0.03), (0.034, 0.05), (0.026, 0.05), (0.001, 0.02)], lambda i, co: mulc(C("#a49c88"), (0.6, 0.9, 1, 0.6, 0.3)[i]), "detail", 8)
        grass(m, rng, [(-0.45, 0.1, 0), (0.45, 0.1, 0), (0, 0.2, 0)], 9, 0.15, (0.16, 0.32))
    return m


def gen_witch_candles(rng, v):
    """1 a stump under years of wax, 2 a candle tree made of a root, 3 stones, a skull, and candles where the draught does not reach."""
    m = M()
    if v == 0:
        c = bark_col(rng, "#94887a", 0.6, height=3)
        tube(m, [V((0, 0, -0.1)), V((0, 0, 0.15)), V((0.02, 0, 0.5))], [0.42, 0.3, 0.27], "bark_thorn", sides=12, colfn=c, rfn=lambda i, th: 1 + 0.12 * math.sin(th * 5 + i), cap1="flat", cap_mat="bark_thorn")
        w = C("#b4ab92")
        turned(m, (0.02, 0, 0.49), [(0.26, -0.02), (0.24, 0.03), (0.12, 0.05), (0.001, 0.05)], lambda i, co: mulc(w, (0.6, 0.9, 1, 1)[i]), "detail", 14, wob=0.2, seed=5)
        for k in range(13):  # drips
            a = rng.uniform(0, 6.28)
            p = V((0.02, 0, 0.5)) + flat(a) * 0.265
            ln = rng.uniform(0.08, 0.3)
            tube(m, [p - flat(a) * 0.04 + UP * 0.02, p + flat(a) * 0.01 - UP * 0.02, p + flat(a) * 0.02 - UP * ln], [0.02, 0.022, 0.012], "detail", sides=5, colfn=lambda f, th, co: mulc(w, 0.95 - 0.25 * f), cap1="flat", cap_mat="detail")
        for x, y, h, l_ in ((0, 0.05, 0.34, 1), (0.13, -0.05, 0.2, 1), (-0.12, -0.02, 0.24, 1), (0.02, -0.14, 0.11, 1), (-0.05, 0.17, 0.16, 0), (0.16, 0.1, 0.13, 1), (-0.17, 0.11, 0.09, 0)):
            wax(m, rng, (0.02 + x, y, 0.53), h, rng.uniform(0.03, 0.042), "glow_candle" if l_ else None)
        wax(m, rng, (0.45, -0.2, 0), 0.13, 0.035)
        shrooms(m, rng, (-0.27, -0.17, 0.04), (-0.4, -0.3, 0.8), 3, 0.14, (0.06, 0.12))
        grass(m, rng, [flat(k) * 0.42 for k in range(6)], 9, 0.1, (0.18, 0.36))
    elif v == 1:
        pts = crook(rng, (0, 0, -0.1), (0.05, 0, 0.9), 5, 0.07)
        limb(m, rng, pts, 0.075, 0.05, tint="#94887a")
        for k in range(4):
            a = k * math.tau / 4 + 0.5
            limb(m, rng, [UP * 0.12, flat(a) * 0.2 + UP * 0.07, flat(a + 0.3) * 0.42 - UP * 0.06], 0.05, 0.018, tint="#94887a", sides=6)
        for k in range(6):
            a = k * math.tau / 5
            e = V((0.05, 0, 1.0)) + flat(a) * (0.36 if k < 5 else 0) + UP * (0.28 + 0.12 * (k % 2) + (0.22 if k == 5 else 0))
            q = curve(rng, pts[-1] - UP * 0.1 * (k % 2), e, 0.2, 5, 0.03, start=flat(a) if k < 5 else UP)
            limb(m, rng, q, 0.035, 0.018, tint="#94887a", sides=6)
            turned(m, e, [(0.015, -0.02), (0.055, 0.0), (0.06, 0.02), (0.001, 0.015)], lambda i, co: C("#6c5c50", (0.5, 0.8, 1, 0.8)[i]), "detail", 9)
            wax(m, rng, e + UP * 0.012, rng.uniform(0.08, 0.17), 0.026, None if k == 2 else "glow_candle")
            if k % 2:
                tube(m, [e, e - UP * rng.uniform(0.06, 0.13)], [0.015, 0.006], "detail", sides=5, colfn=plain("#b4ab92"))
        ribbon(m, rng, (0.03, 0, 0.75), 0.25, 0.05, "#6e3a34", 1.0)
        grass(m, rng, [(0, 0, 0)], 6, 0.25, (0.18, 0.32))
    else:
        boulder(m, rng, (0.36, 0.3, 0.3), (0, 0.12, 0), 0.6, 2)
        boulder(m, rng, (0.24, 0.2, 0.15), (0.38, -0.12, 0), 0.6, 2)
        boulder(m, rng, (0.2, 0.18, 0.11), (-0.36, -0.14, 0), 0.6, 2)
        goatskull(m, rng, (0.0, 0.05, 0.44), rot(x=0.05), 0.95)
        for x, y, z, h in ((0.24, 0.12, 0.33, 0.14), (-0.24, 0.16, 0.33, 0.2), (0.4, -0.15, 0.17, 0.12), (-0.37, -0.14, 0.12, 0.17), (0.02, -0.3, 0, 0.09), (0.2, -0.34, 0, 0.15), (-0.13, -0.36, 0, 0.06), (0.52, -0.02, 0.13, 0.07)):
            wax(m, rng, (x, y, z), h, 0.03, None if h == 0.17 else "glow_candle")
        grass(m, rng, [flat(k) * 0.5 for k in range(6)], 10, 0.12, (0.18, 0.36))
    return m


def gen_witch_book(rng, v):
    """1 the big book on a lectern grown of a root, 2 a stool with books on it, spectacles, a candle; the uppermost open."""
    m = M()
    if v == 0:
        pts = spline([(0.05, 0.1, -0.1), (-0.05, 0.12, 0.35), (0.04, 0.08, 0.7), (0, 0.02, 0.98)], 3)
        limb(m, rng, pts, 0.1, 0.055, tint="#94887a", sides=8)
        for k in range(5):
            a = k * math.tau / 5 + 0.2
            limb(m, rng, [V((0, 0.1, 0.2)), V((0, 0.1, 0)) + flat(a) * 0.24 + UP * 0.08, V((0, 0.1, 0)) + flat(a + 0.3) * 0.48 - UP * 0.05], 0.06, 0.02, tint="#94887a", sides=6)
        for sx in (-1, 1):
            limb(m, rng, [pts[-2], V((sx * 0.2, 0.0, 1.0)), V((sx * 0.36, -0.12, 0.97))], 0.035, 0.018, tint="#94887a", sides=6)
        r = rot(x=0.45)
        board(m, rng, V((0, 0, 1.05)) + r @ V((-0.38, 0, 0)), V((0, 0, 1.05)) + r @ V((0.38, 0, 0)), 0.5, 0.035, r @ UP, OLDWOOD, 1, 0.4)
        board(m, rng, V((0, 0, 1.05)) + r @ V((-0.38, -0.25, 0.03)), V((0, 0, 1.05)) + r @ V((0.38, -0.25, 0.03)), 0.06, 0.06, r @ UP, DARKWOOD, 1, 0.4)
        openbook(m, rng, V((0, 0, 1.05)) + r @ V((0, 0, 0.02)), r, 1.05)
        ribbon(m, rng, V((0.02, -0.24, 1.0)), 0.25, 0.035, "#6e3a34", 1.6)
        wax(m, rng, V((0.34, 0.2, 1.16)), 0.1, 0.024)
        crock(m, rng, (0.35, -0.25, 0), 0.09, 0.13, lid=False)
        feather(m, rng, (0.36, -0.25, 0.3), 0.24)
        grass(m, rng, [flat(k) * 0.35 for k in range(6)], 8, 0.12, (0.18, 0.34))
        return m
    stool(m, rng, (0, 0, 0), 0.46, 0.3)
    z = 0.465
    for k, (w, d, t, c, a) in enumerate(((0.36, 0.44, 0.09, "#5a4438", 0.1), (0.3, 0.4, 0.07, "#4c5450", -0.22), (0.32, 0.4, 0.08, "#6a4440", 0.3))):
        tome(m, rng, (0.0, 0.0, z), a, w, d, t, c)
        z += t + 0.012
    openbook(m, rng, (0, 0, z), rot(z=0.15), 0.72)
    for sx in (-1, 1):  # spectacles on the page
        c = V((sx * 0.045 + 0.1, -0.06, z + 0.052))
        tube(m, [c + flat(j * math.tau / 9) * 0.032 for j in range(10)], [0.004] * 10, "detail", sides=3, colfn=plain("#4c443c"))
    tube(m, [V((0.085, -0.06, z + 0.053)), V((0.115, -0.06, z + 0.053))], [0.004] * 2, "detail", sides=3, colfn=plain("#4c443c"))
    wax(m, rng, (0.4, -0.1, 0), 0.16)
    tome(m, rng, (-0.42, -0.18, 0), 0.7, 0.28, 0.36, 0.08, "#54503c")
    tome(m, rng, (-0.38, 0.2, 0.13), 0.1, 0.26, 0.34, 0.06, "#4c4048", 1.1)
    shrooms(m, rng, (-0.45, -0.2, 0.09), UP, 2, 0.12, (0.05, 0.08))
    grass(m, rng, [flat(k) * 0.4 for k in range(6)], 9, 0.12, (0.18, 0.34))
    return m


def cup(m, at, r=0.045, tint="#a49c88", tea="#4c3c2c"):
    turned(m, at, [(r * 0.6, 0), (r, r * 0.9), (r * 1.05, r * 1.5), (r * 0.85, r * 1.5), (r * 0.8, r * 1.15), (0.001, r * 1.15)], lambda i, co: C(tint, (0.55, 0.9, 1.05, 0.8, 1, 1)[i]) if i < 4 else C(tea), "detail", 9)


def gen_witch_table(rng, v):
    """1 her work table: mortar, roots, a knife stuck in the wood, jars; 2 a slice of a great tree laid for tea, three stools and four cups."""
    m = M()
    if v == 0:
        z = 0.78
        for k in range(4):
            y = -0.33 + k * 0.22
            board(m, rng, (-0.95 + rng.uniform(-0.05, 0.05), y, z), (0.95 + rng.uniform(-0.05, 0.05), y, z), 0.215, 0.055, UP, rng.choice(WOODS), 2, moss=0.1)
        for x in (-0.75, 0.75):
            for y in (-0.3, 0.3):
                pole(m, rng, crook(rng, (x * 1.08, y * 1.15, -0.05), (x, y, z - 0.03), 3, 0.06), 0.045, 0.04, OLDWOOD, 7)
            board(m, rng, (x, -0.36, z - 0.09), (x, 0.36, z - 0.09), 0.09, 0.08, UP, DARKWOOD, 1)
        board(m, rng, (-0.75, 0.05, 0.22), (0.75, 0.05, 0.25), 0.24, 0.04, UP, OLDWOOD, 2)
        t = z + 0.03
        c = C("#94948a")
        turned(m, (-0.1, -0.08, t), [(0.08, 0), (0.09, 0.03), (0.13, 0.08), (0.15, 0.17), (0.12, 0.17), (0.09, 0.08), (0.001, 0.07)], lambda i, co: mulc(c, (0.5, 0.7, 0.9, 1.1, 0.8, 0.4, 0.35)[i]), "detail", 12)
        pole(m, rng, [(-0.1, -0.08, t + 0.08), (0.06, -0.18, t + 0.3)], 0.024, 0.032, "#8c8c84", 7, "detail", ("flat", "flat"))
        for x, y, r, h, g in ((0.35, 0.22, 0.08, 0.22, 0), (0.55, 0.25, 0.065, 0.16, 1), (0.74, 0.2, 0.085, 0.26, 0), (0.16, 0.27, 0.055, 0.18, 0)):
            jar(m, rng, (x, y, t), r, h, glow=bool(g))
        bottle(m, rng, (-0.3, 0.28, t), UP, 0.05, 0.26)
        for k in range(3):  # roots laid out in order of size
            s = M()
            roots(s, rng, (0, 0, 0), 1, 0.3 - k * 0.05)
            into(m, s, (0.25 + k * 0.13, -0.1, t + 0.03), rot(x=-1.5, z=0.1))
        k0 = V((-0.45, -0.22, t))
        quad(m, [k0 + V((-0.015, 0, 0)), k0 + V((0.012, 0, 0)), k0 + V((0.045, 0, 0.13)), k0 + V((0.01, 0, 0.14))], [(0, 0)] * 4, [C("#7c7e7c")] * 4, "detail")
        quad(m, [k0 + V((0.01, 0, 0.14)), k0 + V((0.045, 0, 0.13)), k0 + V((0.012, 0, 0)), k0 + V((-0.015, 0, 0))], [(0, 0)] * 4, [C("#7c7e7c")] * 4, "detail")
        pole(m, rng, [k0 + V((0.027, 0, 0.135)), k0 + V((0.055, 0, 0.25))], 0.014, 0.016, "#5a4a3c", 6, "detail", ("flat", "flat"))
        wax(m, rng, (-0.78, 0.2, t), 0.13)
        wax(m, rng, (-0.68, 0.27, t), 0.07, lit=None)
        tome(m, rng, (-0.72, -0.12, t), 0.2, 0.22, 0.3, 0.06)
        crock(m, rng, (-0.45, 0.05, 0.25), 0.15, 0.26)
        turned(m, (0.35, 0.05, 0.27), [(0.12, 0), (0.17, 0.1), (0.18, 0.2), (0.155, 0.2), (0.001, 0.08)], lambda i, co: C("#8c8068", (0.6, 0.9, 1, 0.6, 0.3)[i]), "wicker", 11)
        pole(m, rng, [(-0.95, -0.02, z), (-1.0, -0.05, z + 0.62), (-0.85, -0.05, z + 0.78)], 0.03, 0.02, OLDWOOD, 6)
        anybunch(m, rng, (-0.85, -0.05, z + 0.76), 0.32, 2)
        grass(m, rng, [(-0.8, 0.3, 0), (0.8, 0.3, 0), (0.8, -0.3, 0), (-0.8, -0.3, 0)], 10, 0.2, (0.2, 0.42))
        return m
    c = bark_col(rng, "#9a8e80", 0.5, height=3)
    tube(m, [V((0, 0, -0.1)), V((0, 0, 0.2)), V((0, 0, 0.55))], [0.36, 0.22, 0.26], "bark_thorn", sides=11, colfn=c, rfn=lambda i, th: 1 + 0.14 * math.sin(th * 4 + i))
    g = aged(rng, "#7c7c78", 0.15, 0.01)
    n = 22
    e = [flat(j * math.tau / n) * 0.72 * (1 + 0.06 * math.sin(j * 1.9) + (-0.1 if j == 4 else 0)) for j in range(n)]
    shell(m, [[p * 0.9 + UP * 0.53 for p in e], [p + UP * 0.55 for p in e], [p + UP * 0.63 for p in e]], "bark_thorn", lambda co, nn, i, j: mulc(C("#94887a"), (0.5, 0.8, 1)[i]), 0.8)
    for j in range(n):
        a, b = e[j] + UP * 0.63, e[(j + 1) % n] + UP * 0.63
        quad(m, [V((0, 0, 0.63)), a, b], [(0.5, 0.5), (0.5 + a.x * 0.62, 0.5 + a.y * 0.62), (0.5 + b.x * 0.62, 0.5 + b.y * 0.62)], [mulc(g(p, X), 0.85) for p in (V(), a, b)], "wood_end", UP)
    for a in (0.6, 2.6, 4.4):
        stool(m, rng, flat(a) * 1.12, rng.uniform(0.34, 0.44), 0.18)
    for a in (0.6, 2.6, 4.4, 5.6):
        cup(m, flat(a) * 0.52 + UP * 0.632, 0.05)
    k = M()  # the pot, dented, its spout like a bird
    t = C("#74786e")
    turned(k, (0, 0, 0), [(0.08, 0), (0.14, 0.05), (0.15, 0.11), (0.1, 0.18), (0.06, 0.19), (0.05, 0.21), (0.015, 0.22), (0.022, 0.245), (0.001, 0.255)], lambda i, co: mulc(t, (0.5, 0.75, 1, 1.1, 0.8, 1, 0.8, 1, 1)[i]), "detail", 12, wob=0.06)
    tube(k, spline([(0.13, 0, 0.07), (0.2, 0, 0.1), (0.22, 0, 0.17), (0.27, 0, 0.19)], 2), [0.03, 0.028, 0.022, 0.018, 0.016, 0.014, 0.012], "detail", sides=6, colfn=plain(t))
    tube(k, spline([(-0.12, 0, 0.15), (-0.22, 0, 0.16), (-0.22, 0, 0.07), (-0.14, 0, 0.04)], 2), [0.012] * 7, "detail", sides=5, colfn=plain(t))
    into(m, k, (0.03, 0.05, 0.632), rot(z=0.7))
    turned(m, (-0.17, -0.2, 0.632), [(0.05, 0), (0.12, 0.012), (0.12, 0.02), (0.001, 0.012)], lambda i, co: C("#a49c88", (0.6, 1, 1, 0.8)[i]), "detail", 11)  # a plate of small dark biscuits
    for j in range(5):
        ball(m, V((-0.17, -0.2, 0.66)) + flat(j * 1.26) * 0.055, 0.03, C("#5c4636"), "detail", 0.4, 1)
    wax(m, rng, (0.2, -0.25, 0.632), 0.1)
    grass(m, rng, [flat(j * 0.9) * 0.55 for j in range(7)], 11, 0.2, (0.18, 0.38))
    shrooms(m, rng, (0.35, 0.2, 0.05), (0.7, 0.4, 0.4), 3, 0.15, (0.06, 0.1))
    return m


def gen_witch_chair(rng, v):
    """Her rocking chair of bent boughs, too tall in the back, a shawl over it, knitting left on the seat; it still moves a little."""
    s = M()
    for sx in (-1, 1):
        x = sx * 0.29
        rk = [V((x, y, 0.045 + 0.32 * (y / 0.85) ** 4 * 0.6 + 0.055 * (y / 0.6) ** 2)) for y in [-0.62 + 1.4 * i / 9 for i in range(10)]]
        c = aged(rng, mulc(C(OLDWOOD), 1.3), 0.3, 0.2)
        tube(s, rk, [0.03] * 10, "bark_thorn", sides=6, colfn=lambda f, th, co: c(co, UP), cap0="flat", cap1="flat", cap_mat="bark_thorn")
        pole(s, rng, [(x, -0.27, 0.07), (x * 1.05, -0.3, 0.45), (x * 1.12, -0.31, 0.72)], 0.028, 0.026, OLDWOOD, 6)
        pole(s, rng, spline([(x, 0.27, 0.07), (x, 0.26, 0.45), (x * 1.06, 0.36, 1.0), (x * 0.95, 0.5, 1.5), (x * 0.35, 0.55, 1.78 + 0.05 * sx)], 2), 0.032, 0.02, OLDWOOD, 6)
        pole(s, rng, spline([(x * 1.0, 0.31, 0.8), (x * 1.3, 0.0, 0.76), (x * 1.22, -0.36, 0.73)], 2), 0.026, 0.028, OLDWOOD, 6, caps=("flat", "flat"))
    for k in range(5):
        x = -0.24 + k * 0.12
        pole(s, rng, spline([(x, 0.27, 0.46), (x * 1.1, 0.38, 1.0), (x * 0.95, 0.52, 1.45), (x * 0.3, 0.57, 1.72)], 2), 0.014, 0.01, PALE, 5)
    for z, y in ((0.98, 0.365), (1.42, 0.49)):
        pole(s, rng, [(-0.31, y, z), (0.31, y, z)], 0.017, 0.017, OLDWOOD, 5)
    for k in range(4):
        y = -0.25 + k * 0.165
        board(s, rng, (-0.34, y, 0.46), (0.34, y, 0.46), 0.155, 0.03, UP, rng.choice(WOODS), 1)
    for y in (-0.27, 0.27):
        pole(s, rng, [(-0.29, y, 0.24), (0.29, y, 0.24)], 0.017, 0.017, OLDWOOD, 5)
    # shawl over the back
    c = C("#6e4a48")
    grid = []
    for i in range(11):
        t = i / 10
        row = []
        for j in range(8):
            x = (-0.12 + 0.5 * j / 7) * (1 - 0.25 * abs(t - 0.5))
            z = 1.62 - abs(t - 0.45) * (1.25 if t > 0.45 else 1.0) - 0.05 * j / 7 - 0.03 * math.sin(j * 1.7)
            y = 0.52 - (1.62 - z) * 0.27 + (0.05 if t > 0.45 else -0.05) * (1 + min(1, abs(t - 0.45) * 4) * (1 + 0.4 * math.sin(j * 2.2 + i * 0.4)))
            row.append(V((x, y, z)))
        grid.append(row)
    sheet(s, grid, "homespun", lambda co, t: mulc(c, 0.75 + 0.35 * (math.sin(co.x * 50) > 0.3) * 0.5 + 0.3 * noise.noise(co * 4)), 0.6, outward=lambda q: V((0, -1 if q.y < 0.54 - (1.62 - q.z) * 0.27 else 1, 0.3)), back=mulc(c, 0.5))
    for i in range(7):  # fringe
        p = grid[0][i].lerp(grid[0][i + 1], 0.5)
        cordage(s, p, p - UP * 0.09, 0.006, col="#6e4a48")
    for k, (p, col_) in enumerate((((-0.12, -0.02, 0.55), "#7c8478"), ((0.03, 0.08, 0.535), "#6e3a34"))):  # wool
        ball(s, p, 0.075 - 0.01 * k, C(col_), "homespun", 0.9, 2)
    tube(s, [V((-0.22, -0.12, 0.56)), V((0.02, 0.05, 0.62))], [0.006] * 2, "detail", sides=4, colfn=plain(BONE))
    tube(s, [V((0.05, -0.14, 0.55)), V((-0.16, 0.06, 0.63))], [0.006] * 2, "detail", sides=4, colfn=plain(BONE))
    sock(s, rng, (0.17, -0.3, 0.5), 0.26, "#7c8478")
    m = M()
    into(m, s, (0, 0, 0), rot(x=-0.05))
    basket(m, rng, (0.68, -0.05, 0), 0.19, 0.2)
    for k, col_ in enumerate(("#6c7a80", "#8c8068", "#6e4a48")):
        ball(m, V((0.68, -0.05, 0.2)) + flat(k * 2.1) * 0.08, 0.07, C(col_), "homespun", 0.9, 1)
    grass(m, rng, [(-0.4, 0.4, 0), (0.4, 0.5, 0), (0.7, 0.2, 0)], 8, 0.2, (0.18, 0.36))
    return m


def basket(m, rng, at, r=0.2, h=0.2, handle=True, tint="#a89a80"):
    at = V(at)
    c = aged(rng, tint, 0.15, 0.2)
    turned(m, at, [(r * 0.75, 0), (r * 0.95, h * 0.5), (r * 1.05, h), (r * 1.1, h * 1.04), (r * 0.98, h * 1.04), (r * 0.88, h * 0.5), (0.001, h * 0.35)], lambda i, co: mulc(c(co), (0.6, 0.9, 1, 1.15, 0.9, 0.4, 0.25)[i]), "wicker", 12)
    if handle:
        tube(m, [at + V((math.cos(t) * r * 1.03, 0, h + math.sin(t) * r * 1.3)) for t in [math.pi * i / 8 for i in range(9)]], [0.013] * 9, "wicker", sides=5, colfn=plain(c(at + UP)))


def bars(m, rng, base, r, h, n=11, mat="bark_thorn", dome=0.35, gap=(), tint="#8a7c6c", th=0.012, rings=(0.0, 0.5, 1.0)):
    """A cage of bent withies."""
    base = V(base)
    top = base + UP * h
    for k in range(n):
        a = k * math.tau / n
        if k in gap:
            continue
        pts = [base + flat(a) * r * 0.92, base + flat(a) * r * 1.05 + UP * h * 0.4, base + flat(a) * r * 0.95 + UP * h * (1 - dome * 0.7), base + flat(a) * r * 0.5 + UP * h * 0.96, top]
        limb(m, rng, [p + rand_unit(rng) * r * 0.025 for p in pts[:-1]] + [top], th, th * 0.8, mat, tint, 4)
    for q in rings:
        z = h * q * (1 - dome * 0.7)
        rr = r * (0.94 + 0.12 * math.sin(math.pi * min(1, q * 0.9 + 0.05)))
        for o in (0, 0.018):
            tube(m, [base + flat(a) * (rr + o * 0.4) + UP * (z + o + 0.004 * math.sin(a * 5)) for a in [j * math.tau / 16 for j in range(17)]], [th * 0.9] * 17, mat, sides=4, colfn=plain(C(tint, 0.95)))


def gen_witch_cage(rng, v):
    """1 a withy cage on a crook, its door open, a few black feathers; 2 one as high as a child, a bowl in it, a crust, a small shoe, and the door tied with a bow."""
    m = M()
    if v == 0:
        pts = spline([(-0.45, 0.05, -0.2), (-0.5, 0.05, 0.9), (-0.42, 0.03, 1.75), (-0.15, 0, 2.15), (0.15, 0, 2.12)], 3)
        limb(m, rng, pts, 0.06, 0.025, tint="#94887a")
        limb(m, rng, crook(rng, pts[8], pts[8] + V((-0.35, 0.1, 0.45)), 3, 0.12), 0.025, 0.007, tint="#94887a", sides=5)
        b = V((0.13, 0, 1.02))
        chain(m, pts[-1], b + UP * 0.72, 0.09, 0.008)
        turned(m, b - UP * 0.02, [(0.001, 0), (0.25, 0), (0.26, 0.02), (0.001, 0.025)], lambda i, co: C("#7c7060", (0.4, 0.6, 1, 0.9)[i]), "planks", 12)
        bars(m, rng, b, 0.25, 0.72, 13, gap=(9, 10))
        s = M()  # the little door
        for x in (0, 0.07, 0.14):
            tube(s, [V((x, 0, 0)), V((x, 0, 0.3))], [0.009] * 2, "bark_thorn", sides=4, colfn=plain("#8a7c6c"))
        for z in (0.02, 0.28):
            tube(s, [V((-0.01, 0, z)), V((0.15, 0, z))], [0.009] * 2, "bark_thorn", sides=4, colfn=plain("#8a7c6c"))
        a = 8 * math.tau / 13
        into(m, s, b + flat(a) * 0.255 + UP * 0.1, rot(z=-2.3))
        pole(m, rng, [b + V((-0.22, 0, 0.33)), b + V((0.22, 0.02, 0.31))], 0.011, 0.011, PALE, 5)
        for k in range(3):
            card(m, b + V((0, 0, 0.05)) + flat(k * 2) * 0.08, flat(k * 2.1) + UP * 0.12, UP, 0.16, 0.045, "plant_leaves", C("#3c3c40"), normal=UP, segs=1)
        feather(m, rng, (0.3, -0.3, 0.06), 0.2, "#38383c")
        cup(m, b + V((0.1, 0.08, 0.0)), 0.04)
        grass(m, rng, [(-0.45, 0.05, 0)], 6, 0.2, (0.2, 0.4))
        return m
    for k in range(5):
        board(m, rng, (-0.55, -0.44 + k * 0.22, 0.1), (0.55, -0.44 + k * 0.22, 0.1), 0.21, 0.04, UP, rng.choice(WOODS), 1)
    for y in (-0.35, 0.35):
        pole(m, rng, [(-0.65, y, 0.04), (0.65, y, 0.04)], 0.05, 0.05, OLDWOOD, 6, caps=("flat", "flat"))
    bars(m, rng, (0, 0, 0.12), 0.56, 1.3, 17, th=0.018, rings=(0, 0.35, 0.72, 1.0), gap=(12, 13))
    d = [flat(11.6 * math.tau / 17) * 0.6, flat(14.4 * math.tau / 17) * 0.6]  # door, tied
    for t in (0.05, 0.35, 0.65, 0.95):
        p = d[0].lerp(d[1], t)
        pole(m, rng, [p + UP * 0.14, p + UP * 0.92], 0.017, 0.017, "#8a7c6c", 4)
    for z in (0.18, 0.52, 0.88):
        pole(m, rng, [d[0] + UP * z, d[1] + UP * z], 0.017, 0.017, "#8a7c6c", 4)
    p = d[1] + UP * 0.6 + V((0.02, -0.04, 0))
    red = C("#7a3a34")
    for sx in (-1, 1):  # the bow
        tube(m, [p, p + V((sx * 0.07, -0.02, 0.045)), p + V((sx * 0.1, -0.02, 0.0)), p + V((sx * 0.06, -0.02, -0.03)), p], [0.01, 0.016, 0.016, 0.013, 0.01], "detail", sides=4, colfn=plain(red))
        tube(m, [p, p + V((sx * 0.04, -0.02, -0.09)), p + V((sx * 0.05, -0.02, -0.17))], [0.011, 0.012, 0.008], "detail", sides=4, colfn=plain(mulc(red, 0.85)))
    turned(m, (0.12, -0.12, 0.12), [(0.06, 0), (0.12, 0.05), (0.125, 0.07), (0.1, 0.06), (0.001, 0.025)], lambda i, co: C(PALE, (0.6, 0.9, 1.05, 0.6, 0.4)[i]), "detail", 10)
    shoe(m, rng, (-0.18, -0.12, 0.12), 0.5)
    ball(m, (0.0, -0.3, 0.14), 0.045, C("#8a6c4c"), "detail", 0.6, 1)
    for k in range(12):
        card(m, (rng.uniform(-0.35, 0.35), rng.uniform(0, 0.35), 0.13), (flat(rng.uniform(0, 6)) + UP * 0.25).normalized(), rand_unit(rng), 0.32, 0.25, "grass_short", leafc("straw", rng), normal=UP, segs=1)
    grass(m, rng, [(-0.6, 0.4, 0), (0.6, 0.4, 0), (0.6, -0.4, 0)], 9, 0.15, (0.2, 0.42))
    return m


def shoe(m, rng, at, yaw=0.0, s=1.0, tint="#5e4c3e"):
    k = M()
    rows = []
    for y, w, z in ((0.09, 0.025, 0.05), (0.07, 0.036, 0.065), (0.02, 0.036, 0.075), (-0.03, 0.038, 0.05), (-0.08, 0.042, 0.036), (-0.115, 0.03, 0.028), (-0.125, 0.004, 0.015)):
        rows.append([V((math.cos(j * math.tau / 8) * w, y, max(0.0, z * 0.5 + math.sin(j * math.tau / 8) * z * 0.5))) for j in range(8)])
    c = C(tint)
    shell(k, rows, "detail", lambda co, nn, i, j: mulc(c, 0.55 + 0.5 * max(0, nn.z)) if i else mulc(c, 0.4), 0.3, True, True)
    turned(k, (0, 0.045, 0.06), [(0.032, 0), (0.034, 0.03), (0.024, 0.03), (0.001, 0.0)], lambda i, co: mulc(c, (0.8, 1.1, 0.5, 0.15)[i]), "detail", 8)
    into(m, k, at, rot(z=yaw), s)


def gen_witch_garden(rng, v):
    """1 a bed edged with wattle, rows of henbane and one mandrake that has pulled itself half out, 2 a round bed like a plate of toadstools about a hawthorn stick, 3 whatever holds earth: a tub, a boot, a kettle, a cracked pot."""
    m = M()
    if v == 0:
        w, d = 2.3, 1.2
        cs = [V((-w / 2, -d / 2, 0)), V((w / 2, -d / 2, 0)), V((w / 2, d / 2, 0)), V((-w / 2, d / 2, 0))]
        for a, b in zip(cs, cs[1:] + cs[:1]):
            n = max(3, round((b - a).length / 0.38))
            for k in range(n):
                p = a.lerp(b, k / n)
                pole(m, rng, [p - UP * 0.1, p + V((rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), rng.uniform(0.36, 0.5)))], 0.026, 0.02, OLDWOOD, 5)
            o = (b - a).normalized().cross(UP)
            for j in range(5):
                pts = [a.lerp(b, i / (n * 2)) + o * 0.032 * math.cos(math.pi * i / 2 + math.pi * j) * (1 if i % 2 == 0 else 0) + UP * (0.05 + j * 0.055 + rng.uniform(-0.006, 0.006)) for i in range(n * 2 + 1)]
                limb(m, rng, pts, 0.021, 0.019, tint=rng.choice(("#94866f", "#7c7060")), sides=4)
        sd = V((3, 7, 0))
        rows = [[V((-w / 2 + 0.03 + (w - 0.06) * i / 12, -d / 2 + 0.03 + (d - 0.06) * j / 9, 0.25 + 0.05 * math.sin(j * 2.1) + 0.03 * noise.noise(V((i, j, 0)) * 0.7 + sd))) for i in range(13)] for j in range(10)]
        shell(m, rows, "soil", lambda co, nn, i, j: mulc(C("#a09080"), 0.8 + 6 * (co.z - 0.25)), 1.0, False, True)
        for j, (cell, tone, s) in enumerate((("nettle", "nettle", 0.42), ("plant_leaves", "cabbage_blue", 0.34), ("bushleaf", "gloom", 0.5))):
            y = -0.38 + j * 0.38
            for i in range(7):
                p = V((-0.95 + i * 0.32 + rng.uniform(-0.05, 0.05), y, 0.27))
                if j == 1 and i == 4:
                    continue
                for q in range(3):
                    dd = (UP + flat(q * 2.1 + i) * (0.35 if cell != "plant_leaves" else 0.8)).normalized()
                    card(m, p - UP * 0.02, dd, rand_unit(rng), s, s * 0.8, cell, mulc(leafc(tone, rng), rng.uniform(0.7, 1)), normal=(UP * 0.8 + dd * 0.2), segs=1, ao_tip=0.6)
                if j == 2 and i % 2:
                    for q in range(3):
                        ball(m, p + UP * rng.uniform(0.25, 0.4) + rand_unit(rng) * 0.12, 0.024, C("#3c3440"), "detail", 1, 1)
        k = M()  # the mandrake on its elbows
        c = grade("#9a8a6e", "#7c6c54")
        tube(k, [V((0, 0, -0.12)), V((0, 0, 0.05)), V((0, 0, 0.2)), V((0, 0, 0.3))], [0.08, 0.1, 0.075, 0.03], "detail", sides=8, colfn=c)
        for sx in (-1, 1):
            tube(k, [V((sx * 0.07, 0, 0.12)), V((sx * 0.19, -0.03, 0.13)), V((sx * 0.22, -0.1, -0.02))], [0.032, 0.024, 0.012], "detail", sides=5, colfn=c)
            ball(k, (sx * 0.032, -0.075, 0.2), 0.013, C("#2a241e"), "detail", 1, 0)
        ball(k, (0, -0.092, 0.14), 0.016, C("#2a241e"), "detail", 1.3, 0)
        for q in range(6):
            card(k, (0, 0, 0.27), (flat(q * 1.05) * 0.7 + UP).normalized(), rand_unit(rng), 0.34, 0.2, "plant_leaves", leafc("sage", rng), normal=UP, segs=1)
        into(m, k, (0.33, 0.0, 0.27), rot(x=0.15, z=0.2))
        for x, y in ((-1.05, -0.45), (-1.05, 0.0)):  # labels
            pole(m, rng, [(x, y, 0.2), (x, y, 0.5)], 0.01, 0.01, PALE, 4)
            board(m, rng, (x - 0.07, y - 0.01, 0.5), (x + 0.07, y - 0.01, 0.52), 0.09, 0.015, -Y, PALE, 1)
        grass(m, rng, cs + [V((0, -0.65, 0)), V((0, 0.65, 0))], 12, 0.15, (0.2, 0.4))
        return m
    if v == 1:
        for k in range(17):
            a = k * math.tau / 17
            cobble(m, rng, (0.16, 0.13, 0.16), flat(a) * 0.98, 0.6)
        rows = [[flat(j * math.tau / 20) * q + UP * z for j in range(20)] for q, z in ((0.95, 0.06), (0.75, 0.16), (0.4, 0.27), (0.01, 0.32))]
        shell(m, rows, "soil", lambda co, nn, i, j: mixc(C("#a09080", 0.9), C(MOSSY, 1.4), 0.6 * smooth01(noise.noise(co * 3) * 2 + 0.2)), 1.0, True, True)
        n = 0
        for q, cnt, cap, sz in ((0.78, 13, "#7c6a54", 0.13), (0.55, 9, "#6e4a40", 0.19), (0.28, 4, "#8c8472", 0.24)):
            for k in range(cnt):
                a = k * math.tau / cnt + q * 3
                z = 0.13 if q > 0.7 else 0.2 if q > 0.5 else 0.28
                shroom(m, rng, flat(a) * q + UP * z, UP, sz * rng.uniform(1.2, 1.8), sz * rng.uniform(0.6, 0.85), cap, sides=8)
        limb(m, rng, crook(rng, (0, 0, 0.2), (0.08, 0.04, 1.35), 5, 0.06), 0.035, 0.014, tint="#94887a", sides=6)
        for k in range(3):
            card(m, (0.06, 0.03, 1.0 + k * 0.1), (flat(k * 2.2) + UP * 0.7).normalized(), rand_unit(rng), 0.5, 0.45, "hawthorn", leafc("thorn", rng), normal=UP, segs=1)
        ribbon(m, rng, (0.05, 0.02, 0.95), 0.35, 0.05, "#6e3a34", 0.8)
        ribbon(m, rng, (0.05, 0.02, 1.12), 0.3, 0.05, "#7c6c78", 0.7)
        crock(m, rng, (1.05, -0.65, 0), 0.13, 0.22, lid=False)
        grass(m, rng, [flat(k * 0.7) * 1.1 for k in range(9)], 12, 0.1, (0.2, 0.36))
        return m
    # tub
    c = aged(rng, mulc(C(OLDWOOD), 1.3), 0.3, 0.3)
    turned(m, (0, 0.1, 0), [(0.36, 0), (0.42, 0.2), (0.46, 0.42), (0.42, 0.42), (0.4, 0.34), (0.001, 0.37)], lambda i, co: mulc(c(co) if i < 4 else C("#5c4c3c"), (0.7, 1, 1.1, 0.8, 0.8, 1)[i]), "planks", 16)
    for z, r in ((0.1, 0.395), (0.33, 0.45)):
        tube(m, [V((0, 0.1, z)) + flat(j * math.tau / 16) * r for j in range(17)], [0.017] * 17, "metal_iron", sides=4, colfn=plain("#5c4c42"))
    for k in range(6):
        p = V((0, 0.1, 0.36)) + flat(k * 1.05) * 0.24
        foxglove(m, rng, p, rng.uniform(0.7, 1.1), ("#a487a0", "#b8ae9e", "#8c7488")[k % 3])
        sprout(m, rng, p + UP * 0.02, 3, 0.24, "plant_leaves", "sage")
    sprout(m, rng, (0, 0.1, 0.38), 7, 0.36, "plant_leaves", "green")
    # boot
    k = M()
    tube(k, [V((0, 0.06, 0.03)), V((0, 0.06, 0.18)), V((0, 0.07, 0.34))], [0.075, 0.07, 0.085], "detail", sides=9, colfn=lambda f, th, co: C("#54463a", 0.7 + 0.4 * f))
    shell(k, [[V((math.cos(j * math.tau / 9) * w, y, max(0, z * 0.5 + math.sin(j * math.tau / 9) * z * 0.5))) for j in range(9)] for y, w, z in ((0.14, 0.05, 0.1), (0.05, 0.07, 0.17), (-0.05, 0.07, 0.12), (-0.14, 0.075, 0.09), (-0.2, 0.05, 0.07), (-0.22, 0.005, 0.03))], "detail", lambda co, nn, i, j: C("#54463a", 0.55 + 0.5 * max(0, nn.z)), 0.3, True, True)
    sprout(k, rng, (0, 0.07, 0.33), 6, 0.32, "clover", "sage")
    shroom(k, rng, (0.03, 0.04, 0.3), UP, 0.2, 0.07)
    into(m, k, (0.72, -0.2, 0), rot(z=0.5), 1.15)
    # kettle
    k = M()
    turned(k, (0, 0, 0), [(0.13, 0), (0.18, 0.07), (0.17, 0.17), (0.11, 0.24), (0.1, 0.24), (0.08, 0.2), (0.001, 0.2)], lambda i, co: mixc(C("#54504c", (0.6, 0.8, 1, 1, 0.6, 0.4, 0.4)[i]), C("#6c4c3c"), 0.6 * smooth01(noise.noise(co * 9) * 2)), "metal_iron", 13)
    tube(k, [V((0.15, 0, 0.08)), V((0.25, 0, 0.14)), V((0.3, 0, 0.23))], [0.035, 0.025, 0.018], "metal_iron", sides=6, colfn=plain("#54504c"))
    tube(k, [V((0, math.cos(t) * 0.13, 0.2 + math.sin(t) * 0.17)) for t in [math.pi * i / 7 for i in range(8)]], [0.01] * 8, "metal_iron", sides=4, colfn=plain("#54504c"))
    sprout(k, rng, (0, 0, 0.2), 7, 0.4, "nettle", "nettle")
    into(m, k, (-0.68, -0.22, 0), rot(z=-0.6))
    crock(m, rng, (0.2, -0.55, 0), 0.17, 0.24, "#8c6c5c", False)
    sprout(m, rng, (0.2, -0.55, 0.2), 6, 0.36, "fern", "sage")
    crock(m, rng, (-0.28, -0.58, 0), 0.12, 0.17, "#7c8078", False)
    shrooms(m, rng, (-0.28, -0.58, 0.12), UP, 4, 0.1, (0.07, 0.11))
    grass(m, rng, [flat(k * 0.8) * 0.75 for k in range(8)], 10, 0.15, (0.18, 0.34))
    return m


def foxglove(m, rng, p, h, tint):
    p = V(p)
    t = p + V((rng.uniform(-0.08, 0.14), rng.uniform(-0.08, 0.08), h))
    pts = [p, p.lerp(t, 0.5) + rand_unit(rng) * 0.03, t]
    tube(m, pts, [0.012, 0.01, 0.004], "detail", sides=4, colfn=plain("#6c8458"))
    for k in range(15):
        f = 0.3 + 0.66 * k / 15
        q, _ = point_on(pts, f)
        a = -math.pi / 2 + (1 if k % 2 else -1) * rng.uniform(0.1, 1.5)
        d = (flat(a) - UP * 0.5).normalized()
        s = 1.7 - f * 1.1
        c = C(tint, rng.uniform(0.85, 1.1))
        turned(m, q, [(0.006, 0), (0.02 * s, 0.03 * s), (0.026 * s, 0.075 * s), (0.036 * s, 0.09 * s)], lambda i, co: mulc(c, (0.6, 0.85, 1, 1.15)[i]), "detail", 6, d)


def gen_witch_fence(rng, v):
    """1 pickets of every length, jars, a gourd and a skull on them, 2 old broomsticks, spindles and a chair back wired together, 3 thorn woven through leaning stakes."""
    m = M()
    ln = 2.6
    if v == 0:
        for k in range(12):
            x = -ln / 2 + ln * (k + 0.5) / 12
            h = 0.85 + 0.4 * abs(math.sin(k * 1.7 + 0.5)) + rng.uniform(-0.05, 0.1)
            lean = rng.uniform(-0.07, 0.07)
            a, b = V((x, 0, -0.1)), V((x + lean, rng.uniform(-0.04, 0.04), h))
            if k in (2, 9):
                pole(m, rng, [a, b], 0.04, 0.03, OLDWOOD, 7)
            else:
                board(m, rng, a, b, rng.uniform(0.11, 0.16), 0.03, -Y, rng.choice(WOODS), 2, 1.4, 0.35, 0.7)
            if k == 2:
                goatskull(m, rng, b + V((0, -0.02, 0.05)), rot(x=0.1, z=0.2), 0.95)
            elif k == 9:
                gourd(m, rng, b + UP * 0.15, 0.13, hang=None)
            elif k in (0, 6):
                turned(m, b + UP * 0.02, [(0.07, -0.14), (0.085, -0.1), (0.085, 0.02), (0.05, 0.06), (0.001, 0.065)], lambda i, co: C("#8ca094", (0.6, 0.9, 1.1, 1, 0.9)[i]), "gloss_wet", 9)  # a jar put over the end
            elif k == 4:
                shoe(m, rng, b - UP * 0.02, 0.4, 1.1)
        for z in (0.3, 0.72):
            pole(m, rng, [(-ln / 2 - 0.1, 0.045, z + 0.03), (0, 0.05, z - 0.03), (ln / 2 + 0.1, 0.045, z + 0.02)], 0.026, 0.022, OLDWOOD, 6, caps=("flat", "flat"))
        anybunch(m, rng, (0.12, -0.06, 0.78), 0.32, 1)
    elif v == 1:
        for x in (-ln / 2, ln / 2):
            pole(m, rng, [(x, 0, -0.2), (x + 0.04, 0, 1.25)], 0.055, 0.045, OLDWOOD, 7)
        for z in (0.25, 0.85):
            pole(m, rng, [(-ln / 2, -0.02, z), (0, 0.0, z + 0.05), (ln / 2, -0.02, z - 0.02)], 0.024, 0.022, OLDWOOD, 6, caps=("flat", "flat"))
        besom(m, rng, (-0.98, 0.03, -0.05), (-1.02, 0.03, 0.82), bush=0.42, n=18)
        besom(m, rng, (0.93, 0.03, -0.05), (1.0, 0.03, 0.95), bush=0.42, n=18, twig="#6a5e50")
        for x, h in ((-0.7, 1.05), (0.68, 0.95), (0.42, 1.2)):  # turned spindles
            c = aged(rng, mulc(C(PALE), 1.1), 0.2, 0.3)
            turned(m, (x, 0.03, -0.05), [(0.022, 0), (0.022, 0.3), (0.045, 0.36), (0.025, 0.42), (0.04, h * 0.6), (0.025, h * 0.72), (0.03, h * 0.75), (0.02, h * 0.95), (0.035, h), (0.001, h + 0.04)], lambda i, co: c(co), "planks", 7, (rng.uniform(-0.05, 0.05), 0, 1))
        s = M()  # the back of a chair
        for sx in (-1, 1):
            pole(s, rng, [(sx * 0.2, 0, -0.05), (sx * 0.21, 0, 0.6), (sx * 0.19, 0, 1.22)], 0.024, 0.02, "#6c6a5c", 6)
        for z in (0.55, 0.85, 1.12):
            board(s, rng, (-0.2, 0, z), (0.2, 0, z + 0.01), 0.1, 0.022, -Y, "#6a6e62", 1)
        into(m, s, (-0.15, 0.03, 0), rot(y=-0.08))
        for x, z in ((-1.0, 0.85), (0.98, 0.85), (-0.35, 0.86), (0.06, 0.88), (0.42, 0.87), (0.68, 0.85), (-0.7, 0.86)):
            tie(m, (x, 0.01, z), (1, 0, 0.3), 0.045, 2, 0.008, "#6c5a4c")
        bottle(m, rng, (ln / 2 + 0.04, 0, 1.22), -UP + V((0.05, 0, 0)), 0.06, -0.26, "#5c6c78", cork=False) if False else bottle(m, rng, (ln / 2 + 0.04, 0, 1.42), (0.03, 0, -1), 0.055, 0.26, "#5c6c78", cork=False)
        bottle(m, rng, (-ln / 2 + 0.04, 0, 1.42), (0.0, 0.02, -1), 0.055, 0.26, "#54685a", cork=False)
        ribbon(m, rng, (0.42, 0.0, 1.1), 0.3, 0.05, "#7c6c78", 0.8)
    else:
        st = []
        for k in range(7):
            x = -ln / 2 + ln * k / 6
            a, b = V((x, 0, -0.15)), V((x + rng.uniform(-0.05, 0.22), rng.uniform(-0.06, 0.06), rng.uniform(1.0, 1.35)))
            pole(m, rng, [a, b], 0.042, 0.03, OLDWOOD, 7, caps=(None, "point" if k % 2 else "flat"))
            st.append((a, b))
        for j in range(6):
            z = 0.14 + j * 0.15
            pts = []
            for k, (a, b) in enumerate(st):
                p = a.lerp(b, (z + 0.15) / (b.z + 0.15))
                pts += [p + Y * 0.055 * (1 if (k + j) % 2 else -1)] + ([p.lerp(st[k + 1][0].lerp(st[k + 1][1], (z + 0.15) / (st[k + 1][1].z + 0.15)), 0.5) + UP * rng.uniform(-0.03, 0.03)] if k < 6 else [])
            pts = [pts[0] - X * 0.12] + pts + [pts[-1] + X * 0.12]
            limb(m, rng, pts, 0.022, 0.014, tint=rng.choice(("#8a7c6c", "#766a5e")), sides=5)
            for q in range(8):
                p, d = point_on(pts, rng.random())
                o = (rand_unit(rng) + UP * 0.4).normalized()
                tube(m, [p, p + o * rng.uniform(0.07, 0.13)], [0.01, 0.002], "bark_thorn", sides=3, colfn=plain("#a08e76"))
        for k in range(9):
            p = V((rng.uniform(-ln / 2, ln / 2), 0, rng.uniform(0.6, 1.05)))
            card(m, p, (rand_unit(rng) + UP * 0.6).normalized(), rand_unit(rng), 0.45, 0.45, "hawthorn" if k % 2 else "deadtwig", leafc("thorn" if k % 2 else "dead", rng), normal=(UP + rand_unit(rng) * 0.4), segs=1)
        for k in range(3):  # wool and a scrap of cloth caught on it
            ribbon(m, rng, (-0.9 + k * 0.85, -0.05, 0.75 + 0.1 * k), 0.2, 0.06, ("#a49c8c", "#6e3a34", "#8c8478")[k], 1.2)
    grass(m, rng, [(-ln / 2 + ln * k / 8, 0, 0) for k in range(9)], 16, 0.12, (0.22, 0.5))
    return fold(m, rind="detail", bone="detail") if v == 0 else m


def gen_witch_gate(rng, v):
    """The way into her garden: two leaning trees woven into a round gate, a roof over it like a hat brim, a wicket in the ring, and her lamp."""
    m = M()
    c = V((0, 0, 1.18))
    R0 = 1.02
    for q in range(4):
        pts = []
        for j in range(27):
            a = -math.pi / 2 + 0.42 + (math.tau - 0.84) * j / 26
            tw = j * 0.75 + q * math.tau / 4
            rr = R0 + 0.075 * math.cos(tw) + 0.03 * math.sin(a * 3)
            pts.append(c + V((math.cos(a) * rr, 0.07 * math.sin(tw), math.sin(a) * rr * 1.05)))
        for e, s in ((0, 1), (-1, -1)):
            f = pts[e]
            g = [f + V((s * 0.12, 0.05 * (q - 1.5), -0.1)), f + V((s * (0.25 + 0.08 * q), 0.1 * (q - 1.5), -0.35 - 0.0))]
            pts = (g[::-1] + pts) if e == 0 else (pts + g)
        limb(m, rng, pts, 0.055, 0.045, tint=("#94887a", "#8a7e70")[q % 2], sides=6)
    for k in range(9):  # twigs that got away
        a = rng.uniform(0.1, math.pi - 0.1) if k < 6 else rng.choice([-0.4, math.pi + 0.4])
        p = c + V((math.cos(a), 0, math.sin(a) * 1.05)) * (R0 + 0.05)
        o = V((math.cos(a), rng.uniform(-0.4, 0.4), math.sin(a))).normalized()
        q = crook(rng, p, p + o * rng.uniform(0.35, 0.7) + UP * 0.1, 4, 0.12, start=o)
        limb(m, rng, q, 0.028, 0.007, tint="#94887a", sides=5)
        card(m, q[-2], o, rand_unit(rng), 0.4, 0.4, "deadtwig" if k % 2 else "hawthorn", leafc("dead" if k % 2 else "thorn", rng), normal=UP, segs=1)
    # little thatched saddle, bent like a brim
    S = lambda sx: (lambda u, w: V(((u - 0.5) * 2.5 * (1 if sx < 0 else -1), sx * 0.62 * (1 - w), 2.42 + 0.62 * w ** 0.9 - 0.28 * abs((u - 0.5) * 2) ** 2.2 + 0.05 * math.sin(u * 7))))  # noqa: E731
    sd = V((4, 2, 0))
    tc = lambda k: (lambda co, nn, i, j: mixc(mulc(C("#dcd2bc"), k * (0.85 + 0.4 * noise.noise(co * 2 + sd))), C("#8aa070", k), 0.75 * smooth01(noise.noise(co * 1.3 + sd) * 1.8 + 0.3)))  # noqa: E731
    for sx in (-1, 1):
        f = S(sx)
        for i in range(3):  # three courses
            w0, w1 = i / 3, (i + 1) / 3
            lift = UP * 0.1 + V((0, sx * 0.05, 0))
            rows = [[f(j / 12, w0) + UP * 0.0 for j in range(13)], [f(j / 12, w0) + lift - UP * (0.05 * (j % 2)) for j in range(13)], [f(j / 12, w1) + UP * 0.03 for j in range(13)]]
            shell(m, rows[:2], "thatch", tc(0.55), 1.5, False)
            shell(m, rows[1:], "thatch", tc(1.0), 1.5, False)
        shell(m, [[f(1 - j / 6, w) for j in range(7)] for w in (0, 1)], "thatch", tc(0.3), 1.5, False)
    ridge = [V((-1.3 + 2.6 * i / 10, 0, 2.42 + 0.66 - 0.28 * abs((i / 10 - 0.5) * 2) ** 2.2)) for i in range(11)]
    tube(m, ridge, [0.09] * 11, "thatch", sides=6, colfn=lambda f, th, co: tc(0.8)(co, UP, 0, 0), cap0="flat", cap1="flat", cap_mat="thatch")
    for sx in (-1, 1):
        pole(m, rng, [(sx * 0.72, 0.0, 1.95), (sx * 0.82, 0.38, 2.42)], 0.03, 0.025, OLDWOOD, 5)
        pole(m, rng, [(sx * 0.72, 0.0, 1.95), (sx * 0.82, -0.38, 2.42)], 0.03, 0.025, OLDWOOD, 5)
    s = M()  # wicket, ajar
    for k in range(6):
        x = 0.06 + k * 0.255 * 0.92
        h = 0.78 + 0.22 * math.sin(math.pi * (k + 0.5) / 6)
        board(s, rng, (x, 0, 0.12), (x + rng.uniform(-0.02, 0.02), 0, h), 0.1, 0.03, -Y, rng.choice(WOODS), 1, taper_=0.75)
    for z in (0.28, 0.66):
        board(s, rng, (0, -0.03, z), (1.3, -0.03, z + 0.02), 0.08, 0.025, -Y, DARKWOOD, 1)
    board(s, rng, (0.05, 0.03, 0.26), (1.22, 0.03, 0.66), 0.07, 0.022, Y, DARKWOOD, 1)
    into(m, s, (-0.72, -0.02, 0), rot(z=-0.55))
    gourd(m, rng, (0.05, -0.14, 1.72), 0.14, hang=(0.05, -0.05, 2.2))
    shrooms(m, rng, (0.35, -0.45, 2.75), (0, -0.7, 0.7), 3, 0.25, (0.08, 0.15))
    sprout(m, rng, (-0.5, 0.3, 2.8), 4, 0.35, "fern")
    ivy(m, rng, (0.95, -0.08, 1.7), (0.4, -1, 0), 6, 0.2, (0.4, 0.8))
    stones(m, rng, [(-0.3, -0.35, 0), (0.25, 0.1, 0), (-0.1, 0.55, 0)], 0.24, "thatch", flat_=0.3) if False else None
    grass(m, rng, [(-0.85, 0, 0), (0.85, 0, 0), (-1.0, 0.1, 0), (1.0, -0.1, 0)], 14, 0.2, (0.25, 0.5))
    return fold(m, rind="detail")


def gen_witch_lantern(rng, v):
    """1 a gourd with a pale light on a crooked staff, 2 a jar of it hung in an iron ring, 3 three small gourds on a yoke for carrying."""
    m = M()
    if v == 0:
        pts = spline([(0, 0, -0.2), (0.04, 0, 0.8), (-0.05, 0, 1.6), (0.05, 0, 2.05), (0.3, 0, 2.2), (0.45, 0, 2.05)], 3)
        limb(m, rng, pts, 0.042, 0.016, tint="#94887a")
        for i, d in ((8, (-0.3, 0.1, 0.3)), (11, (-0.1, -0.1, 0.35))):
            limb(m, rng, crook(rng, pts[i], pts[i] + V(d), 3, 0.12), 0.016, 0.005, tint="#94887a", sides=5)
        gourd(m, rng, (0.45, -0.0, 1.66), 0.17, "#7c8c6c", hang=pts[-1])
        for x, k in ((0.2, 0),):
            p = V((x, 0, 2.17))
            cordage(m, p, p - UP * 0.2, 0.005)
            feather(m, rng, p - UP * 0.2, 0.2)
        ribbon(m, rng, (-0.03, 0, 1.5), 0.3, 0.05, "#6e3a34", 0.9)
        foot = (0, 0, 0)
    elif v == 1:
        pole(m, rng, crook(rng, (0, 0, -0.2), (0.0, 0, 1.75), 4, 0.025), 0.05, 0.04, OLDWOOD, 7)
        q = [V((0, 0, 1.7)), V((0.02, 0, 1.92)), V((0.2, 0, 2.0)), V((0.36, 0, 1.9))]
        tube(m, spline(q, 3), [0.014] * 10, "metal_iron", sides=5, colfn=plain("#54483f"))
        at = V((0.36, 0, 1.42))
        chain(m, q[-1], at + UP * 0.33, 0.07, 0.006)
        for s in (-1, 1):
            tube(m, [at + V((0, 0, 0.35)), at + V((s * 0.125, 0, 0.2)), at + V((s * 0.13, 0, 0.0))], [0.007] * 3, "metal_iron", sides=4, colfn=plain("#54483f"))
        for z in (0.0, 0.16):
            tube(m, [at + UP * z + flat(j * math.tau / 12) * 0.13 for j in range(13)], [0.009] * 13, "metal_iron", sides=4, colfn=plain("#54483f"))
        jar(m, rng, at - UP * 0.03, 0.115, 0.27, "#5c7048", "#94a898", "cloth")
        for k in range(5):
            a = -math.pi / 2 + rng.uniform(-1.6, 1.6)
            ball(m, at + flat(a) * 0.108 + UP * rng.uniform(0.02, 0.13), rng.uniform(0.016, 0.03), C("#e0f4c0"), "glow_witch", 1.2, 1)
        moth(m, rng, at + V((0.17, -0.12, 0.25)))
        moth(m, rng, at + V((-0.1, -0.2, 0.05)))
        anybunch(m, rng, (0.0, -0.06, 1.62), 0.3, 0)
        foot = (0, 0, 0)
    else:
        pole(m, rng, crook(rng, (0, 0, -0.2), (0.0, 0, 1.45), 4, 0.03), 0.055, 0.045, OLDWOOD, 7)
        y = [V((-0.72, 0, 1.36)), V((-0.4, 0, 1.52)), V((0, 0, 1.47)), V((0.4, 0, 1.55)), V((0.72, 0, 1.42))]
        c = aged(rng, mulc(C(PALE), 1.1), 0.2, 0.2)
        tube(m, spline(y, 3), [0.03 + 0.03 * math.sin(math.pi * i / 12) for i in range(13)], "planks", sides=7, colfn=lambda f, th, co: c(co, UP * 0.5), cap0="flat", cap1="flat", cap_mat="planks")
        tie(m, (0, 0, 1.44), (0.3, 0, 1), 0.07, 4, 0.012)
        for x, z, ln, r, t in ((-0.68, 1.36, 0.3, 0.13, "#8c9880"), (0.68, 1.42, 0.42, 0.15, "#6c7a54"), (0.33, 1.52, 0.22, 0.1, "#94928c")):
            gourd(m, rng, (x, 0, z - ln - r * 1.4), r, t, hang=(x, 0, z), face=(rng.uniform(-0.4, 0.4), -1, 0))
        foot = (0, 0, 0)
    for k in range(4):
        cobble(m, rng, (0.12, 0.1, 0.1), V(foot) + flat(k * 1.6) * 0.12, 0.6)
    grass(m, rng, [foot], 7, 0.22, (0.18, 0.4))
    return fold(m, granite="detail", rind="detail")


def moth(m, rng, at, s=0.05):
    at = V(at)
    a = rng.uniform(0, 6)
    d, w = flat(a), flat(a + math.pi / 2)
    c = C("#a49c88")
    for sx in (-1, 1):
        q = [at, at + d * s * 0.9 + w * sx * s * 1.1 + UP * s * 0.5, at + w * sx * s * 1.4 + UP * s * 0.5 - d * s * 0.2, at - d * s * 0.7 + w * sx * s * 0.6 + UP * s * 0.2]
        for p in (q, q[::-1]):
            quad(m, p, [(0, 0)] * 4, [mulc(c, k) for k in (0.6, 1, 0.9, 0.8)], "detail", UP)


def gen_witch_totem(rng, v):
    """1 she who watches the path: gourds and baskets one on another in a shawl and a hat, 2 a goat's skull on a pole in a cloak of rags, 3 an owl of thatch and twigs."""
    m = M()
    if v == 0:
        z = 0.0
        pole(m, rng, [(0, 0, -0.2), (0.03, 0, 1.1)], 0.05, 0.04, OLDWOOD, 7)
        prof = lambda r, h: [(r * 0.55, 0), (r * 0.95, h * 0.25), (r, h * 0.55), (r * 0.7, h * 0.9), (r * 0.3, h)]  # noqa: E731
        for i, (r, h, t, x) in enumerate(((0.42, 0.5, "#4c5644", 0.0), (0.31, 0.44, "#747f78", 0.04), (0.26, 0.46, "#a8a48e", -0.01))):
            c = C(t)
            n = 24
            rows = [[V((x + math.cos(j * math.tau / n) * q * (0.93 + 0.07 * math.cos(j * math.pi * 2 / 3)), math.sin(j * math.tau / n) * q * (0.93 + 0.07 * math.cos(j * math.pi * 2 / 3)), z + zz)) for j in range(n)] for q, zz in prof(r, h)]
            shell(m, rows, "rind", lambda co, nn, a, b: mulc(c, (0.5, 0.8, 1, 0.95, 0.7)[a] * (1.0 if b % 3 == 0 else 0.85)), 0.7, True, True)
            if i == 2:  # her face, sewn rather than cut
                f = V((x, 0, z + h * 0.5))
                for sx in (-1, 1):
                    turned(m, f + V((sx * 0.085, -0.235, 0.05)), [(0.034, 0), (0.034, 0.012), (0.001, 0.015)], lambda k, co: C("#2e2a26" if sx < 0 else "#5a5650"), "detail", 8, (sx * 0.35, -1, 0.1))
                tube(m, [f + V((-0.1, -0.21, -0.055)), f + V((-0.03, -0.235, -0.075)), f + V((0.04, -0.235, -0.07)), f + V((0.11, -0.205, -0.04))], [0.006] * 4, "detail", sides=4, colfn=plain("#3a2c26"))
                for k in range(5):
                    p = f + V((-0.08 + k * 0.04, -0.232 + 0.02 * abs(k - 2) * 0.5, -0.066))
                    tube(m, [p + UP * 0.02, p - UP * 0.02], [0.004] * 2, "detail", sides=3, colfn=plain("#3a2c26"))
                tube(m, [f + V((0, -0.23, 0.02)), f + V((0.015, -0.3, 0.0)), f + V((0.035, -0.33, -0.03))], [0.03, 0.022, 0.006], "bark_thorn", sides=6, colfn=plain("#8a7c6c"))
            z += h * 0.9
        # shawl
        c = C("#6a5a58")
        rows = [[V((0.02 + math.cos(a) * q, math.sin(a) * q * 0.95 - 0.02, zz + 0.03 * math.sin(a * 5) + (0.12 * max(0, -math.sin(a)) if k == 2 else 0))) for a in [j * math.tau / 20 for j in range(20)]] for k, (q, zz) in enumerate(((0.47, 0.42), (0.38, 0.62), (0.22, 0.8)))]
        shell(m, rows, "homespun", lambda co, nn, i, j: mulc(c, (0.7, 1, 0.8)[i] * (1.15 if j % 4 < 2 else 0.8)), 0.6, True, True)
        for sx in (-1, 1):
            limb(m, rng, crook(rng, (sx * 0.25, 0, 0.66), (sx * 0.85, -0.15, 0.85 + 0.25 * sx), 4, 0.1), 0.028, 0.014, sides=6)
            for k in range(3):
                e = V((sx * 0.85, -0.15, 0.85 + 0.25 * sx))
                tube(m, [e, e + V((sx * 0.13, -0.03, 0.1 * (k - 1)))], [0.012, 0.003], "bark_thorn", sides=4, colfn=plain("#94887a"))
        hatlet(m, rng, (0.0, 0.05, z - 0.03), 0.34, 0.66, axis=(0.05, 0.22, 1))
        besom(m, rng, (0.92, -0.15, 1.75), (0.8, -0.16, 0.55), n=18)
        shrooms(m, rng, (-0.5, -0.25, 0), UP, 3, 0.2, (0.06, 0.12))
        grass(m, rng, [flat(k) * 0.45 for k in range(6)], 9, 0.12, (0.2, 0.4))
        return m
    if v == 1:
        pole(m, rng, crook(rng, (0, 0.05, -0.2), (0.0, 0.05, 2.1), 5, 0.02), 0.06, 0.045, OLDWOOD, 7)
        pole(m, rng, [(-0.6, 0.03, 1.62), (0, 0.0, 1.72), (0.62, 0.03, 1.58)], 0.032, 0.026, OLDWOOD, 6, caps=("flat", "flat"))
        goatskull(m, rng, (0, -0.1, 2.12), rot(x=0.28), 1.6)
        for sx in (-1, 1):
            c = C("#46423e")
            grid = [[V((sx * (0.06 + 0.52 * u) + 0.05 * math.sin(w * 4 + u * 3) + WIND.x * 0.14 * w * w, -0.02 + 0.18 * math.sin(u * 9 + w) * (0.25 + w * 0.6) - 0.05, 1.7 - 0.1 * u - w * (1.35 + 0.18 * math.sin(u * 17 + sx)))) for u in [i / 8 for i in range(9)]] for w in [k / 6 for k in range(7)]]
            sheet(m, grid, "homespun", lambda co, t: mixc(mulc(c, 0.8 + 0.5 * noise.noise(co * 3)), C(MOSSY), 0.3 * smooth01(t * 2 - 1.2)), 0.7, outward=lambda q: -Y, back=mulc(c, 0.5), skip=lambda i, k: k == 5 and (i * 3 + (sx > 0)) % 4 == 1)
        for x, ln in ((-0.5, 0.3), (0.5, 0.25), (0.3, 0.4)):
            p = V((x, -0.08, 1.62))
            cordage(m, p, p - UP * ln, 0.006)
            feather(m, rng, p - UP * ln, 0.26)
        for k in range(9):  # a collar of bones
            a = math.pi + 0.35 + k * (math.pi - 0.7) / 8
            p = V((0, 0.0, 1.74)) + V((math.cos(a) * 0.25, math.sin(a) * 0.12 - 0.06, -0.07 * math.sin(-a) * 1.6))
            tube(m, [p, p - UP * 0.13], [0.013, 0.006], "bone", sides=5, colfn=plain("#b8ae96"))
        wax(m, rng, (-0.35, -0.4, 0), 0.12)
        wax(m, rng, (0.3, -0.45, 0), 0.07)
        grass(m, rng, [(0, 0, 0), (0.2, 0.2, 0)], 8, 0.25, (0.2, 0.42))
        return m
    pole(m, rng, crook(rng, (0, 0, -0.2), (0.02, 0, 1.05), 4, 0.03), 0.075, 0.06, OLDWOOD, 8)
    pole(m, rng, [(-0.45, 0, 0.98), (0.5, 0, 1.02)], 0.04, 0.03, OLDWOOD, 7, caps=("flat", "flat"))
    c0 = V((0.02, 0, 1.02))
    body = Hat([c0, c0 + UP * 0.35, c0 + V((0, -0.02, 0.75)), c0 + V((0, -0.05, 1.02))], [(0, 0.17), (0.2, 0.31), (0.45, 0.33), (0.62, 0.27), (0.72, 0.285), (0.88, 0.22), (1, 0.03)], plan=((0, 2), (1, 2)), aspect=(1, 0.85))
    sd = V((8, 1, 0))
    rows = []
    kk = []
    for i in range(9):  # thatch like feathers in tiers
        t0, t1 = i / 9, (i + 1) / 9
        rows += [[body.point(a, max(0, t0 - 0.02), 0.045) - UP * (0.045 * (j % 2)) for j, a in enumerate([q * math.tau / 20 for q in range(20)])], [body.point(q * math.tau / 20, t1, 0.0) for q in range(20)]]
        kk += [1.05, 0.5]
    shell(m, rows, "thatch", lambda co, nn, i, j: mixc(mulc(C("#dcd2bc"), kk[i] * (0.8 + 0.4 * noise.noise(co * 5 + sd))), C("#8aa070"), 0.4 * smooth01(noise.noise(co * 3) * 2)), 0.8)
    for sx in (-1, 1):  # eyes of sliced wood, ears of twigs, wings
        e = c0 + V((sx * 0.13, -0.27, 0.78))
        turned(m, e, [(0.1, -0.03), (0.105, 0.012), (0.06, 0.016), (0.052, 0.014), (0.001, 0.008)], lambda i, co: C(("#4c4238", "#7c705e", "#8c806a", "#2c2824", "#141210")[i]), "detail", 12, (sx * 0.3, -1, 0.12))
        ball(m, e + V((sx * 0.006, -0.012, 0.0)), 0.014, C("#e0f4c0"), "glow_witch", 1, 1)
        for k in range(4):
            p = c0 + V((sx * 0.16, -0.04, 0.95))
            tube(m, [p, p + V((sx * (0.06 + 0.035 * k), 0.02 * k, 0.24 - 0.03 * k))], [0.013, 0.003], "bark_thorn", sides=4, colfn=plain("#8a7c6c"))
        for k in range(7):
            p = c0 + V((sx * 0.29, 0.02 + 0.02 * k, 0.6 - 0.02 * k))
            q = p + V((sx * (0.14 - 0.012 * k), 0.08 + 0.03 * k, -0.58 + 0.05 * k))
            tube(m, [p, p.lerp(q, 0.5) + X * sx * 0.05, q], [0.02, 0.017, 0.005], "bark_thorn", sides=4, colfn=plain(C("#94866f", 0.75 + 0.06 * k)))
        for k in range(3):
            p = c0 + V((sx * 0.12 + (k - 1) * 0.04, -0.1, -0.02))
            tube(m, [p + UP * 0.06, p + V((0, -0.05, 0.02)), p + V((0, -0.07, -0.05))], [0.018, 0.015, 0.004], "bark_thorn", sides=5, colfn=plain("#5c5046"))
    tube(m, [c0 + V((0, -0.28, 0.72)), c0 + V((0, -0.36, 0.68)), c0 + V((0, -0.35, 0.6))], [0.035, 0.024, 0.004], "bark_thorn", sides=6, colfn=plain("#4c443c"))
    for x, k in ((-0.4, 1), (0.43, 5)):
        anybunch(m, rng, (x, -0.02, 0.96), 0.3, k)
    grass(m, rng, [(0, 0, 0)], 8, 0.25, (0.2, 0.42))
    return m


def gen_witch_oven(rng, v):
    """Her oven. It is cold, swept out, and a bit too big; two steps lead up to the door."""
    m = M()
    S = lambda u, z: flat(u * math.tau) * (1.32 - 0.04 * z) + UP * (z * 0.62) + Y * 0.25  # noqa: E731
    c = aged(rng, "#b8b4a8", 0.5, 0.5)
    shell(m, [[S(j / 20, z) for j in range(20)] for z in (-0.05, 1.0)] + [[flat(j * math.tau / 20) * 1.0 + V((0, 0.25, 0.66)) for j in range(20)]], "stone_block", lambda co, n, i, j: (0.05, 0.045, 0.04) if i < 2 else C("#8c887c"), 1.2)
    masonry(m, rng, S, 3, lambda z: 17, c, 0.08)
    stones(m, rng, [flat(k * math.tau / 18) * 1.22 + V((0, 0.25, 0.63)) for k in range(18)], 0.19, flat_=0.35, moss=0.6)
    # the dome, cracked daub over clay
    n = 40
    H_ = 1.42
    sd = V((3, 9, 0))
    rows = []
    for i in range(12):
        t = i / 11 * math.pi / 2
        rows.append([V((0.015 * i, 0.27, 0.62)) + V((math.cos(a) * math.cos(t) ** 0.75 * 1.12, math.sin(a) * math.cos(t) ** 0.75 * 1.12, math.sin(t) * H_)) * (1 + 0.05 * noise.noise(V((math.cos(a) * math.cos(t), math.sin(a) * math.cos(t), t)) * 1.8 + sd)) for a in [j * math.tau / n for j in range(n)]])

    rows = [[V((p.x, max(p.y, 0.05), p.z)) if abs(p.x) < 0.56 and p.y < 0.2 and p.z < 1.62 - 1.2 * p.x * p.x else p for p in row] for row in rows]  # dented in behind the mouth

    def dc(co, nn, i, j):
        so = smooth01(1 - (co - V((0, -0.95, 1.55))).length / 0.6)
        g = mixc(mulc(C("#b8ae9c"), 0.85 + 0.35 * noise.noise(co * 1.8 + sd)), C(MOSSY, 1.1), 0.6 * smooth01(nn.z * 1.6 - 0.9 + noise.noise(co * 2) * 1.0))
        return mixc(g, C("#2a2520"), 0.8 * so)
    shell(m, rows, "plaster", dc, 1.8, True, True)
    # the mouth: a man could stoop through it
    w, h = 0.98, 0.95
    base = V((0, -0.9, 0.66))
    arc = [(-w / 2, 0)] + [(-w / 2 * math.cos(math.pi * k / 9), h * 0.5 + h * 0.5 * math.sin(math.pi * k / 9)) for k in range(10)] + [(w / 2, 0)]
    at = lambda x, z, y=0.0: base + V((x, y, z))  # noqa: E731
    for (x0, z0), (x1, z1) in zip(arc, arc[1:]):  # a real hollow, black with soot
        q = [at(x0, z0), at(x1, z1), at(x1 * 0.85, 0.05 + z1 * 0.85, 0.75), at(x0 * 0.85, 0.05 + z0 * 0.85, 0.75)]
        quad(m, q, [(0, 0), (0.2, 0), (0.2, 0.5), (0, 0.5)], [C("#4c443c"), C("#4c443c"), NIGHT, NIGHT], "stone_block")
        quad(m, [at(0, 0.3, 0.75), at(x0 * 0.85, 0.05 + z0 * 0.85, 0.75), at(x1 * 0.85, 0.05 + z1 * 0.85, 0.75)][::-1], [(0, 0)] * 3, [NIGHT] * 3, "stone_block", -Y)
    quad(m, [at(-w / 2, 0.005), at(w / 2, 0.005), at(w / 2 * 0.85, 0.05, 0.75), at(-w / 2 * 0.85, 0.05, 0.75)], [(0, 0), (0.6, 0), (0.6, 0.5), (0, 0.5)], [C("#7c766c"), C("#7c766c"), NIGHT, NIGHT], "stone_block", UP)
    for k in range(9):  # voussoirs; they reach back into the dome
        a = math.pi * (k + 0.5) / 9
        p = at(-math.cos(a) * (w / 2 + 0.1), h * 0.5 + math.sin(a) * (h * 0.5 + 0.1), 0.05)
        place(m, _bm_box((0.1, 0.24, 0.13), 0.025, 1, 0.012, rng), "stone_block", p, (0, a - math.pi / 2, 0), aged(rng, "#a8a498" if k != 4 else "#8c8880", 0.1, 0.01), uv=1.2)
    for sx in (-1, 1):
        for z in (0.12, 0.36):
            place(m, _bm_box((0.11, 0.24, 0.12), 0.025, 1, 0.012, rng), "stone_block", at(sx * (w / 2 + 0.1), z, 0.05), (0, 0, 0), aged(rng, "#a8a498", 0.1, 0.01), uv=1.2)
    # iron door, open on its hinge, a small grille in it and a very stout bolt outside
    s = M()
    ir = lambda co, n_=None: mixc(C("#4c4a48", 0.85 + 0.4 * noise.noise(co * 4)), C("#6c4c3c"), 0.6 * smooth01(noise.noise(co * 6 + sd) * 2 + 0.1))  # noqa: E731
    pts = [V((x + w / 2, 0, z)) for x, z in arc]
    for y, sg in ((-0.02, 1), (0.02, -1)):
        q = [p + Y * y for p in pts]
        mid = V((w / 2, y, h * 0.4))
        for a, b in zip(q + [q[-1]], q[1:] + [q[0]]):
            tri = [mid, b, a] if sg > 0 else [mid, a, b]
            if (b - a).length > 1e-5:
                quad(s, tri, [(p.x * 0.5, p.z * 0.5) for p in tri], [ir(p) for p in tri], "metal_iron", -Y * sg)
    tube(s, pts + [pts[0]], [0.026] * (len(pts) + 1), "metal_iron", sides=5, colfn=lambda f, th, co: ir(co))
    for z in (0.2, 0.62):
        board(s, rng, (-0.03, -0.035, z), (w * 0.8, -0.035, z), 0.07, 0.02, -Y, mat="metal_iron", segs=1, wear=0, col=ir, tint="#4c4a48")
    board(s, rng, (w * 0.35, -0.06, 0.42), (w * 1.05, -0.06, 0.42), 0.09, 0.05, -Y, mat="metal_iron", segs=1, wear=0, col=ir, tint="#4c4a48")
    into(m, s, at(-w / 2 - 0.02, 0, -0.2), rot(z=-2.0))
    # steps, just the right height for short legs
    place(m, _bm_box((0.55, 0.22, 0.12), 0.03, 1, 0.015, rng), "stone_block", (0, -1.75, 0.09), (0, 0, 0.03), aged(rng, "#b8b4a8", 0.4, 0.2), uv=1.2)
    place(m, _bm_box((0.52, 0.24, 0.2), 0.03, 1, 0.015, rng), "stone_block", (0, -1.38, 0.2), (0, 0, -0.02), aged(rng, "#b8b4a8", 0.3, 0.2), uv=1.2)
    place(m, _bm_box((0.6, 0.18, 0.06), 0.02, 1, 0.01, rng), "stone_block", (0, -1.08, 0.61), (0, 0, 0), aged(rng, "#b8b4a8", 0.1, 0.2), uv=1.2)
    stack(m, rng, [(0.1, 0.75, 1.65), (0.05, 0.8, 2.3), (0.28, 0.82, 2.9), (0.2, 0.85, 3.25)], 0.34, 0.24, 1)
    # a roof on two posts, slumped, the peel, a broom, cakes on a shelf
    pole(m, rng, [(1.55, -1.45, 0), (1.32, -0.85, 1.9)], 0.028, 0.026, PALE, 6, "planks")
    board(m, rng, (1.33, -0.88, 1.85), (1.22, -0.6, 2.5), 0.4, 0.03, (0.3, -1, 0.4), PALE, 1, 0.3)
    besom(m, rng, (-1.25, -0.75, 1.75), (-1.45, -1.15, 0.62), mat="planks", n=18)
    board(m, rng, (0.72, -1.3, 0.7), (1.55, -0.95, 0.72), 0.34, 0.05, UP, OLDWOOD, 1)
    pole(m, rng, [(0.85, -1.3, 0), (0.85, -1.27, 0.7)], 0.04, 0.035, OLDWOOD, 6, "planks")
    for k in range(4):  # gingerbread men, one bitten
        p = V((0.88 + k * 0.15, -1.22 + k * 0.065, 0.735))
        gc = C("#7c5a42")
        for a, b, r in (((0, 0.03, 0), (0, 0.045, 0), 0.026), ((0, 0, 0), (0, -0.04, 0), 0.022), ((-0.045, 0.005, 0), (0.045 if k != 2 else 0, 0.005, 0), 0.013), ((0, -0.04, 0), (-0.025, -0.085, 0), 0.013), ((0, -0.04, 0), (0.025, -0.085, 0), 0.013)):
            tube(m, [p + V(a), p + V(b)], [r, r], "detail", sides=5, colfn=plain(gc), cap0="flat", cap1="flat", cap_mat="detail")
    shoe(m, rng, (-0.38, -1.8, 0.21), 0.6, 1.0)
    shrooms(m, rng, (0.6, 0.6, 1.95), (0.5, 0.4, 0.8), 3, 0.3, (0.1, 0.18))
    shrooms(m, rng, (-0.75, 0.4, 1.75), (-0.7, 0, 0.7), 2, 0.2, (0.1, 0.16))
    ivy(m, rng, (-1.0, 0.7, 1.7), (-1, 0.4, 0), 8, 0.35, (0.5, 0.9))
    grass(m, rng, [flat(k * 0.52) * 1.45 + Y * 0.25 for k in range(12) if k not in (8, 9, 10)], 18, 0.12, (0.25, 0.5))
    return fold(m, detail="planks", bark_thorn="planks")


def gen_witch_mirror(rng, v):
    """A tall glass in a frame of roots, dark, cracked from one corner, half covered; the cloth is turned to the wall."""
    m = M()
    c = V((0, 0, 1.18))
    n = 24
    rx, rz = 0.5, 0.86
    e = lambda a, k=1.0, y=0.0: c + V((math.cos(a) * rx * k, y, math.sin(a) * rz * k * (1 + 0.05 * math.sin(a * 2))))  # noqa: E731
    g = C("#4c5c5e")
    s = M()
    for j in range(n):
        a, b = j * math.tau / n, (j + 1) * math.tau / n
        for k0, k1 in ((0.0, 0.55), (0.55, 1.0)):
            q = [e(a, k0), e(a, k1), e(b, k1), e(b, k0)]
            sh = lambda p: mulc(g, 0.55 + 0.75 * smooth01(0.5 + (p.z - c.z) * 0.6 + p.x * 0.8))  # noqa: E731
            if k0 == 0:
                quad(s, [q[0], q[1], q[2]], [(0, 0)] * 3, [sh(p) for p in q[:3]], "gloss_wet", -Y)
            else:
                quad(s, q, [(0, 0)] * 4, [sh(p) for p in q], "gloss_wet", -Y)
        quad(s, [e(a, 1, 0.03), e(b, 1, 0.03), c + Y * 0.03][::-1], [(0, 0), (0.2, 0), (0.1, 0.2)], [C(DARKWOOD)] * 3, "planks", Y)
    k0 = e(0.7, 1.0, -0.004)
    for pts in ([k0, c + V((0.12, -0.004, 0.32)), c + V((-0.1, -0.004, 0.22)), c + V((-0.42, -0.004, -0.02))], [c + V((0.12, -0.004, 0.32)), c + V((0.06, -0.004, 0.0)), c + V((0.16, -0.004, -0.35))], [c + V((-0.1, -0.004, 0.22)), c + V((-0.2, -0.004, 0.5))]):
        tube(s, [V(p) for p in pts], [0.004] * len(pts), "gloss_wet", sides=3, colfn=plain("#a4b0ac"))
    for q in range(4):  # frame
        pts = []
        for j in range(29):
            a = -math.pi / 2 + j * math.tau / 28
            tw = j * 0.9 + q * math.tau / 4
            pts.append(e(a, 1.06, 0) + V((math.cos(a) * 0.045 * math.cos(tw), 0.05 * math.sin(tw), math.sin(a) * 0.045 * math.cos(tw))))
        limb(s, rng, pts, 0.032, 0.03, tint=("#94887a", "#7c7064")[q % 2], sides=6)
    for k in range(9):  # a crown of twigs
        a = math.pi / 2 + (k - 4) * 0.17
        p = e(a, 1.1)
        o = V((math.cos(a), rng.uniform(-0.2, 0.2), math.sin(a))).normalized()
        limb(s, rng, crook(rng, p, p + o * (0.42 - 0.06 * abs(k - 4)), 3, 0.1, start=o), 0.022, 0.005, tint="#94887a", sides=5)
    for sx in (-1, 1):  # roots for feet
        for y in (-1, 1):
            limb(s, rng, [e(-math.pi / 2 + sx * 0.6, 1.08), V((sx * 0.42, y * 0.16, 0.2)), V((sx * 0.62, y * 0.4, -0.06))], 0.05, 0.025, tint="#94887a", sides=6)
    # the cloth hangs over the upper left
    col = C("#5c5a5c")
    grid = []
    for i in range(10):
        w = i / 9
        row = []
        for j in range(9):
            u = j / 8
            x = -0.66 + 0.72 * u + 0.03 * math.sin(w * 6)
            top = c.z + rz * 1.1 * math.sqrt(max(0.05, 1 - (x / 0.72) ** 2)) + 0.03
            back = w < 0.3
            z = top - (0.3 - w) * 1.6 if back else top - (w - 0.3) * (1.5 + 0.35 * u + 0.12 * math.sin(j * 2.0))
            y = (0.09 if back else -0.09 - 0.045 * math.sin(j * 1.9 + w * 2) * min(1, (w - 0.3) * 4)) if abs(w - 0.3) > 0.08 else 0.0
            row.append(V((x, y, z)))
        grid.append(row)
    sheet(s, grid, "homespun", lambda co, t: mulc(col, 0.8 + 0.5 * noise.noise(co * 3) - 0.15 * (co.z < 0.8)), 0.6, outward=lambda q: V((0, -1 if q.y < 0.03 else 1, 0.4)), back=mulc(col, 0.55))
    into(m, s, (0, 0, 0), rot(x=-0.08))
    wax(m, rng, (0.45, -0.4, 0), 0.12)
    grass(m, rng, [(-0.55, 0.2, 0), (0.55, 0.2, 0), (0, 0.2, 0)], 8, 0.2, (0.2, 0.4))
    ivy(m, rng, (0.52, -0.05, 1.1), (0.3, -1, 0), 4, 0.08, (0.3, 0.55))
    return m


def gen_witch_stones(rng, v):
    """1 a holed stone, ribbons through the hole, 2 three crooked fingers of stone wound with red thread, 3 a heap of flat stones that wears a hat."""
    m = M()
    if v == 0:
        s = M()
        hagstone(s, rng, (0, 0, 0.72), 0.74, "#b4b6ac", axis=(0.1, -1, 0.05), hole=0.3, flat_=0.34)
        into(m, s, (0, 0, 0), rot(y=0.08))
        c = V((0.05, 0, 0.72))
        for k, t in enumerate(("#6e3a34", "#8c8478", "#6c7a80")):
            a = -0.9 + k * 0.35
            q = [c + V((-0.02 + k * 0.03, 0.2, -0.13)), c + V((0.0 + k * 0.04, 0.0, -0.17)), c + V((0.02 + k * 0.05, -0.23, -0.2)), c + V((0.03 + k * 0.06, -0.27, -0.42 - 0.08 * k))]
            tube(m, spline(q, 3), [0.009] * 10, "detail", sides=5, colfn=plain(t))
            ribbon(m, rng, q[-1] + UP * 0.03, 0.3, 0.05, t, 1.4)
        boulder(m, rng, (0.3, 0.24, 0.18), (0.55, 0.12, 0), 0.7, 2)
        boulder(m, rng, (0.24, 0.24, 0.15), (-0.52, 0.1, 0), 0.7, 2)
        boulder(m, rng, (0.4, 0.26, 0.12), (0.05, -0.42, 0), 0.4, 2)
        turned(m, (0.05, -0.42, 0.12), [(0.05, 0), (0.09, 0.035), (0.07, 0.03), (0.001, 0.015)], lambda i, co: C(PALE, (0.6, 1, 0.6, 0.4)[i]), "detail", 9)
        wax(m, rng, (-0.16, -0.42, 0.1), 0.1)
        grass(m, rng, [flat(k * 0.8) * 0.62 for k in range(8)], 13, 0.12, (0.2, 0.42))
        return m
    if v == 1:
        for x, y, h, r, lean in ((-0.42, 0.1, 1.5, 0.2, (0.2, 0, 0)), (0.12, 0.2, 1.95, 0.23, (-0.12, -0.1, 0)), (0.6, -0.08, 1.15, 0.17, (-0.28, 0.05, 0))):
            sd = V((x * 9, 3, 0))
            rows = []
            nn_ = 11
            f = lambda z: V((x, y, -0.1)) + V(lean) * (z * z) * h * 0.5 + UP * (h + 0.1) * z + X * 0.07 * math.sin(z * 5 + x * 8)  # noqa: E731
            for i in range(10):
                z = i / 9
                rr = r * (1.1 - 0.55 * z ** 1.6) * (0.55 if i == 9 else 1) * (1 + 0.12 * math.sin(z * 14 + x))
                rows.append([f(z) + V((math.cos(a) * rr, math.sin(a) * rr * 0.8, 0.12 * math.cos(a) * z * r)) * (1.0 + 0.0) + flat(a) * 0.09 * r * 3 * noise.noise(flat(a) * 1.4 + sd + UP * z * 3) for a in [j * math.tau / nn_ for j in range(nn_)]])
            rows.append([sum(rows[-1], V()) / nn_ + UP * 0.03] * nn_)
            cc = aged(rng, "#b8bab0", 0.6, 0.5)
            shell(m, rows, "granite", lambda co, nn, i, j: cc(co, nn), 1.4, True, True)
            for z in ((0.5, 0.56) if x < 0.5 else (0.6,)):
                pts = []
                for j in range(34):
                    k = min(8.9, z * 9 + j * 0.016 + 0.12 * math.sin(j * 0.6))
                    a_, b_ = rows[int(k)], rows[int(k) + 1]
                    q = a_[j % nn_].lerp(b_[j % nn_], k % 1)
                    mid = (sum(a_, V()) / nn_).lerp(sum(b_, V()) / nn_, k % 1)
                    pts.append(q + (q - mid).normalized() * 0.006)
                tube(m, pts, [0.009] * 34, "detail", sides=3, colfn=plain("#7a3a34"))
        for k, z in enumerate((0.75, 0.9, 1.05)):  # chalk marks
            for sx in range(k + 1):
                p = V((0.02 + sx * 0.06, -0.035 - 0.02 * z, z + 0.05))
        a, b = V((-0.3, 0.02, 0.86)), V((0.1, 0.06, 1.12))
        cordage(m, a, b, 0.008, 0.12, "#7a3a34", segs=6)
        for t in (0.3, 0.55, 0.75):
            p = a.lerp(b, t) - UP * 0.12 * math.sin(math.pi * t)
            feather(m, rng, p, 0.2)
        wax(m, rng, (0.1, -0.35, 0), 0.13)
        wax(m, rng, (-0.12, -0.32, 0), 0.07)
        shrooms(m, rng, (0.8, 0.1, 0), UP, 3, 0.2, (0.06, 0.12))
        grass(m, rng, [(-0.45, 0, 0), (0.1, 0.35, 0), (0.6, 0, 0), (-0.2, 0.3, 0)], 13, 0.2, (0.2, 0.45))
        return m
    z = 0.0
    for k in range(8):
        r = 0.46 - 0.035 * k + rng.uniform(-0.03, 0.03)
        t = rng.uniform(0.1, 0.15)
        boulder(m, rng, (r, r * 0.85, t), (rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), z), 0.4, 2, cuts=7)
        z += t * 1.15 if k else t * 1.0
    hatlet(m, rng, (0.0, 0.0, z - 0.01), 0.42, 0.62)
    p = V((0, -0.42, 0.42))
    for sx in (-1, 1):  # two pebbles for eyes, a stick for a nose
        ball(m, front(m, sx * 0.09, z - 0.14, 0.07) + Y * 0.012, 0.03, C("#c4c0b0"), "detail", 1, 1)
    q = front(m, 0.01, z - 0.26, 0.08)
    pole(m, rng, [q + Y * 0.06, q + V((0.03, -0.17, -0.03))], 0.024, 0.01, OLDWOOD, 5)
    wax(m, rng, (0.38, -0.38, 0), 0.12)
    crock(m, rng, (-0.45, -0.35, 0), 0.09, 0.12, lid=False)
    grass(m, rng, [flat(k * 0.8) * 0.5 for k in range(8)], 10, 0.12, (0.2, 0.4))
    return m


def gen_witch_bottletree(rng, v):
    """1 a dead crab tree with a bottle on every twig, to catch what goes about at night; in one of them something was caught, 2 a post with a wheel rim, bottles on its pegs."""
    m = M()
    if v == 0:
        pts = crook(rng, (0, 0, -0.2), (0.15, 0, 1.25), 6, 0.05)
        limb(m, rng, pts, 0.13, 0.085, tint="#94887a", sides=9)
        for k in range(5):
            a = k * 1.3 + 0.4
            limb(m, rng, [UP * 0.15 + flat(a) * 0.05, flat(a) * 0.22 + UP * 0.03, flat(a + 0.2) * 0.42 - UP * 0.08], 0.07, 0.02, tint="#94887a", sides=6)
        i = 0
        for k in range(7):
            a = k * math.tau / 7 + rng.uniform(-0.25, 0.25)
            e = pts[-1] + flat(a) * rng.uniform(0.5, 0.95) + UP * rng.uniform(0.35, 1.15)
            b = crook(rng, pts[-1] - UP * rng.uniform(0, 0.2), e, 5, 0.1, start=flat(a) + UP * 0.4)
            limb(m, rng, b, 0.055, 0.014, tint="#94887a", sides=6)
            tips = [(e, (b[-1] - b[-2]).normalized())]
            for q in range(2):
                p, d = point_on(b, rng.uniform(0.45, 0.85))
                t = p + (d + rand_unit(rng) * 0.9 + UP * 0.5).normalized() * rng.uniform(0.3, 0.5)
                limb(m, rng, crook(rng, p, t, 3, 0.1, start=d), 0.02, 0.009, tint="#94887a", sides=5)
                tips.append((t, (t - p).normalized()))
            for t, d in tips:
                d = (d + UP * 0.5).normalized()
                bottle(m, rng, t + d * 0.17, -d, 0.052, 0.25, cork=False, n=7)
                if i == 7:
                    ball(m, t + d * 0.07 + V((0, -0.045, 0)), 0.022, C("#e0f4c0"), "glow_witch", 1.3, 1)
                i += 1
        for k in range(3):
            p = pts[-1] + flat(k * 2.1) * 0.6 + UP * 0.45
            cordage(m, p, p - UP * 0.3, 0.005)
            hagstone(m, rng, p - UP * 0.37, 0.07)
        grass(m, rng, [flat(k) * 0.35 for k in range(6)], 10, 0.15, (0.2, 0.42))
        return fold(m, granite="detail")
    pole(m, rng, crook(rng, (0, 0.08, -0.2), (0.0, 0.08, 2.1), 5, 0.02), 0.08, 0.06, OLDWOOD, 8)
    c = V((0, -0.02, 1.5))
    r = 0.62
    n = 16
    w = aged(rng, mulc(C(OLDWOOD), 1.3), 0.35, 0.1)
    at = lambda a, q: c + V((math.cos(a) * q, 0, math.sin(a) * q))  # noqa: E731
    tube(m, [at(j * math.tau / n, r) for j in range(n + 1)], [0.04] * (n + 1), "planks", sides=6, colfn=lambda f, th, co: w(co, UP * 0.3))
    for k in range(6):
        a = k * math.tau / 6 + 0.25
        if k != 4:
            pole(m, rng, [at(a, 0.05), at(a, r)], 0.024, 0.02, OLDWOOD, 5)
    turned(m, c + Y * 0.1, [(0.06, 0), (0.1, 0.05), (0.1, 0.18), (0.05, 0.24), (0.001, 0.24)], lambda i, co: mulc(w(co), (0.6, 0.8, 1, 0.9, 0.9)[i]), "planks", 9, -Y)
    for k in range(13):
        a = k * math.tau / 13 + 0.1
        d = V((math.cos(a), -0.12, math.sin(a))).normalized()
        if k == 9:
            tube(m, [at(a, r), at(a, r + 0.12)], [0.01, 0.008], "planks", sides=4, colfn=plain(PALE))
            continue
        bottle(m, rng, at(a, r) + d * 0.3, -d, 0.056, 0.28, cork=False)
        if k == 2:
            ball(m, at(a, r) + d * 0.18 - Y * 0.045, 0.024, C("#e0f4c0"), "glow_witch", 1.2, 1)
    ribbon(m, rng, (0, 0.05, 2.05), 0.4, 0.06, "#6e3a34", 0.8)
    anybunch(m, rng, (0.0, -0.05, 0.85), 0.34, 0)
    for k in range(4):
        cobble(m, rng, (0.16, 0.14, 0.13), V((0, 0.08, 0)) + flat(k * 1.6) * 0.17, 0.6)
    grass(m, rng, [(0, 0.08, 0)], 8, 0.25, (0.2, 0.42))
    return fold(m, granite="planks")


def cobweb(m, rng, c, ends, rings=6, col="#a8aca4", r=0.0035, hole=0.08):
    """Threads from a middle to the given ends; dew on some of them."""
    c = V(c)
    cc = C(col)
    n = len(ends)
    ends = [V(e) for e in ends]
    for e in ends:
        tube(m, [c, c.lerp(e, 0.5) - UP * 0.01, e], [r * 1.2] * 3, "detail", sides=3, colfn=lambda f, th, co: cc)
    for j in range(1, rings + 1):
        f = 0.12 + 0.8 * j / (rings + 0.5)
        for k in range(n):
            if rng.random() < hole:
                continue
            a, b = c.lerp(ends[k], f), c.lerp(ends[(k + 1) % n], f)
            md = (a + b) / 2
            tube(m, [a, md.lerp(c, 0.08) - UP * 0.008, b], [r] * 3, "detail", sides=3, colfn=lambda f_, th, co: mulc(cc, 0.9))


def gen_witch_web(rng, v):
    """1 a window frame set up in the grass, a web for a pane, 2 a web between the arms of an old reel, and she has begun to wind it up."""
    m = M()
    if v == 0:
        w, h, z0 = 0.95, 1.3, 0.35
        s = M()
        for sx in (-1, 1):
            board(s, rng, (sx * w / 2, 0, -0.2), (sx * w / 2, 0, z0 + h + 0.08), 0.1, 0.1, -Y, OLDWOOD, 2)
        for z in (z0, z0 + h):
            board(s, rng, (-w / 2 - 0.12, 0, z), (w / 2 + 0.12, 0, z + 0.02), 0.11, 0.12, -Y, OLDWOOD, 2)
        board(s, rng, (-w / 2 - 0.16, -0.05, z0 - 0.07), (w / 2 + 0.16, -0.05, z0 - 0.06), 0.24, 0.05, UP, OLDWOOD, 1)
        board(s, rng, (0.03, 0, z0), (0.0, 0, z0 + 0.28), 0.04, 0.04, -Y, DARKWOOD, 1)
        board(s, rng, (0.0, 0, z0 + h - 0.2), (0.0, 0, z0 + h), 0.04, 0.04, -Y, DARKWOOD, 1)
        for sx, a in ((1, 1.1),):  # one shutter left
            hinge = V((sx * (w / 2 + 0.06), -0.05, 0))
            d = V((math.cos(a), -math.sin(a), 0))
            for k in (0.2, 0.6):
                board(s, rng, hinge + d * 0.45 * k + UP * (z0 + 0.03), hinge + d * 0.45 * k + UP * (z0 + h), 0.17, 0.03, V((math.sin(a), math.cos(a), 0)), "#60665a", 1)
        c = V((0.05, 0, z0 + h * 0.54))
        ends = []
        for k in range(15):
            a = k * math.tau / 15 + rng.uniform(-0.05, 0.05)
            q = min((w / 2 - 0.05) / max(1e-3, abs(math.cos(a))), (h * 0.48) / max(1e-3, abs(math.sin(a))))
            ends.append(V((math.cos(a) * q, 0, z0 + h * 0.52 + math.sin(a) * q)))
        cobweb(s, rng, c, ends, 8)
        for k in range(14):
            e = ends[rng.randrange(15)]
            ball(s, c.lerp(e, rng.uniform(0.2, 0.9)), 0.009, C("#dce4dc"), "gloss_wet", 1, 0)
        spider(s, rng, c + V((0.14, -0.02, 0.2)), 0.05)
        wax(s, rng, (-0.3, -0.08, z0 - 0.035), 0.11)
        cup(s, (0.3, -0.08, z0 - 0.035), 0.045)
        into(m, s, (0, 0, 0), rot(y=0.06))
        grass(m, rng, [(-w / 2, 0, 0), (w / 2, 0, 0), (0, 0.05, 0)], 11, 0.2, (0.22, 0.45))
        return m
    for sx in (-1, 1):
        pole(m, rng, crook(rng, (sx * 0.85 - 0.2, 0.05, -0.2), (sx * 0.7 - 0.2, 0.05, 1.7), 5, 0.05), 0.055, 0.035, OLDWOOD, 7)
        limb(m, rng, crook(rng, (sx * 0.74 - 0.2, 0.05, 1.45), (sx * 1.0 - 0.2, 0.1, 1.95), 3, 0.1), 0.022, 0.006, tint="#94887a", sides=5)
    pole(m, rng, [(-1.05, 0.05, 1.58), (0.62, 0.05, 1.52)], 0.03, 0.025, OLDWOOD, 6, caps=("flat", "flat"))
    pole(m, rng, [(-1.05, 0.05, 0.28), (0.66, 0.05, 0.24)], 0.026, 0.022, OLDWOOD, 6, caps=("flat", "flat"))
    c = V((-0.24, 0.05, 0.94))
    ends = []
    for k in range(17):
        a = k * math.tau / 17
        q = min(0.72 / max(1e-3, abs(math.cos(a))), 0.6 / max(1e-3, abs(math.sin(a))))
        ends.append(c + V((math.cos(a) * q, 0, math.sin(a) * q)))
    cobweb(m, rng, c, ends, 9, hole=0.12)
    for k in range(12):
        ball(m, c.lerp(ends[rng.randrange(17)], rng.uniform(0.2, 0.9)), 0.009, C("#dce4dc"), "gloss_wet", 1, 0)
    spider(m, rng, c + V((-0.02, -0.02, 0.03)), 0.06)
    # the spindle and bobbins of finished web, on a stool
    stool(m, rng, (0.95, -0.35, 0), 0.42, 0.2)
    top = V((0.95, -0.35, 0.42))
    for x, y, s in ((-0.08, 0.02, 1), (0.08, 0.06, 0.85), (0.03, -0.09, 0.7)):
        turned(m, top + V((x, y, 0)), [(0.055 * s, 0), (0.055 * s, 0.015), (0.03 * s, 0.02), (0.045 * s, 0.07 * s), (0.03 * s, 0.13 * s), (0.05 * s, 0.135 * s), (0.05 * s, 0.15 * s), (0.001, 0.15 * s)], lambda i, co: C(PALE) if i in (0, 1, 5, 6, 7) else C("#b4b8b0"), "detail", 9)
    a, b = ends[1], top + V((0.08, 0.06, 0.08))
    cordage(m, a, b, 0.004, 0.1, "#a8aca4", segs=6)
    grass(m, rng, [(-1.05, 0.05, 0), (0.65, 0.05, 0), (0.95, -0.2, 0)], 11, 0.2, (0.2, 0.42))
    return m


def spider(m, rng, at, r=0.05):
    at = V(at)
    ball(m, at + UP * r * 0.9, r, C("#3c3834"), "detail", 1.1, 1)
    ball(m, at - UP * r * 0.2, r * 0.55, C("#4a443e"), "detail", 1, 1)
    for sx in (-1, 1):
        for k in range(4):
            a = 0.95 - k * 0.62
            p = at + V((sx * math.cos(a), 0, math.sin(a))) * r * 0.4
            q = at + V((sx * math.cos(a) * r * 1.7, -r * 0.8, math.sin(a) * r * 1.9))
            tube(m, [p, q, at + V((sx * math.cos(a * 1.1) * r * 3, 0, math.sin(a * 1.15) * r * 3.2))], [r * 0.1, r * 0.08, r * 0.03], "detail", sides=3, colfn=plain("#38332e"))


def gen_witch_bones(rng, v):
    """1 bones sorted by size and tied in bundles, with labels, 2 a basket of small skulls and a clothes line's worth of wishbones on a rack."""
    m = M()
    bn = lambda a, b, r: tube(m, [V(a), V(a).lerp(V(b), 0.12), V(a).lerp(V(b), 0.5), V(a).lerp(V(b), 0.88), V(b)], [r * 1.7, r * 1.15, r * 0.85, r * 1.15, r * 1.7], "bone", sides=6, colfn=lambda f, th, co: C(BONE, 0.75 + 0.2 * math.sin(f * 3.1)), cap0="flat", cap1="flat", cap_mat="bone")  # noqa: E731
    if v == 0:
        board(m, rng, (-0.85, 0.12, 0.05), (0.85, 0.12, 0.05), 0.36, 0.05, UP, OLDWOOD, 2)
        board(m, rng, (-0.85, -0.22, 0.05), (0.85, -0.22, 0.05), 0.33, 0.05, UP, rng.choice(WOODS), 2)
        for k, (x, ln, r, n) in enumerate(((-0.62, 0.62, 0.026, 7), (-0.2, 0.46, 0.021, 9), (0.18, 0.32, 0.016, 9), (0.48, 0.21, 0.011, 9))):
            for i in range(n):
                row, col_ = (0, i) if i < (n + 1) // 2 else (1, i - (n + 1) // 2)
                xx = x + (col_ - (n / 2 - 1) / 2) * r * 2.6 - row * 0.0 + (r * 1.3 if row else 0)
                z = 0.08 + r * 1.3 + row * r * 2.3
                bn((xx, -0.05 - ln / 2 + rng.uniform(-0.012, 0.012), z), (xx + rng.uniform(-0.01, 0.01), -0.05 + ln / 2, z), r)
            for y in (-0.05 - ln * 0.22, -0.05 + ln * 0.22):
                w = r * (n / 2 + 1) * 1.4
                pts = [V((x + math.cos(t) * w, y, 0.085 + r * 2.2 + math.sin(t) * r * 2.9)) for t in [j * math.tau / 10 for j in range(11)]]
                tube(m, pts, [0.008] * 11, "detail", sides=4, colfn=plain("#7a3a34"))
            p = V((x, -0.05 - ln * 0.22, 0.09 + r * 5.2))
            tube(m, [p, p + V((0.02, -0.06, -0.01))], [0.004] * 2, "detail", sides=3, colfn=plain("#7a3a34"))
            quad(m, [p + V((-0.02, -0.14, 0.0)), p + V((0.06, -0.13, 0)), p + V((0.05, -0.06, 0.01)), p + V((-0.03, -0.07, 0.01))], [(0, 0)] * 4, [C("#a89c80")] * 4, "detail", UP)
        for k in range(4):  # teeth in a dish
            pass
        turned(m, (0.74, -0.12, 0.075), [(0.05, 0), (0.09, 0.03), (0.08, 0.03), (0.001, 0.015)], lambda i, co: C(PALE, (0.6, 1, 0.7, 0.5)[i]), "detail", 10)
        for k in range(8):
            q = flat(k * 2.4) * 0.05 * math.sqrt(k / 8)
            ball(m, V((0.74, -0.12, 0.1)) + q, 0.012, C("#d0c8b0"), "bone", 1.3, 0)
        goatskull(m, rng, (0.68, 0.2, 0.14), rot(z=0.35), 0.8)
        grass(m, rng, [(-0.85, 0.2, 0), (0.85, 0.2, 0), (0, 0.35, 0), (-0.7, -0.4, 0)], 10, 0.12, (0.18, 0.36))
        return m
    for sx in (-1, 1):
        for s in (-1, 1):
            pole(m, rng, [(sx * 0.75, s * 0.28, -0.05), (sx * 0.72, -s * 0.05, 1.25)], 0.028, 0.022, OLDWOOD, 6)
        tie(m, (sx * 0.73, 0, 1.08), Y, 0.04, 3, 0.01)
    pole(m, rng, [(-0.95, 0, 1.13), (0, 0.01, 1.09), (0.95, 0, 1.12)], 0.025, 0.022, OLDWOOD, 6, caps=("flat", "flat"))
    for k in range(9):
        x = -0.6 + k * 0.15
        s = rng.uniform(0.75, 1.2)
        p = V((x, 0, 1.08))
        cordage(m, p, p - UP * 0.1, 0.004)
        t = p - UP * 0.1
        if k in (2, 6):
            bn(t, t - UP * 0.26, 0.012)
            continue
        for sx in (-1, 1):
            tube(m, [t, t + V((sx * 0.035 * s, 0, -0.06 * s)), t + V((sx * 0.045 * s, 0, -0.13 * s)), t + V((sx * 0.02 * s, 0, -0.19 * s))], [0.011, 0.009, 0.008, 0.006], "bone", sides=5, colfn=plain(BONE))
        ball(m, t, 0.016, C(BONE), "bone", 1.4, 0)
    basket(m, rng, (0.1, -0.12, 0), 0.3, 0.26, False)
    for k in range(6):
        q = V((0.1, -0.12, 0.27)) + flat(k * 1.26) * (0.17 if k < 5 else 0) + UP * (0.09 if k == 5 else 0)
        goatskull(m, rng, q, rot(x=rng.uniform(-0.2, 0.4), z=rng.uniform(-1, 1)), 0.55, False)
    bn((-0.55, -0.3, 0.03), (-0.2, -0.42, 0.03), 0.018)
    bn((-0.5, -0.42, 0.03), (-0.3, -0.25, 0.06), 0.015)
    grass(m, rng, [(-0.75, 0.2, 0), (0.75, 0.2, 0), (0.2, 0.2, 0)], 10, 0.15, (0.18, 0.38))
    return m


def garment(m, rng, at, kind, tint, s=1.0, sway_=0.12):
    """Small clothes on a line, pegged at the top, lifted a little by the wind. at = middle of the top."""
    at, c = V(at), C(tint)
    ph = rng.uniform(0, 6)
    def pt(x, z):  # x across, z down from the line
        return at + V((x * s + sway_ * (z * s) ** 1.5, 0.05 * math.sin(x * 14 + ph) * min(1, z * 3) - 0.10 * (z * s) ** 2 + 0.02 * math.sin(z * 9 + ph), -z * s))
    sd = V((ph, 0, 0))
    col = lambda co, t: mulc(c, 0.86 + 0.35 * noise.noise(co * 4 + sd))  # noqa: E731
    parts = {"dress": [[(-0.13, 0.13, 0), (-0.13, 0.13, 0.14), (-0.12, 0.12, 0.24), (-0.18, 0.18, 0.42), (-0.24, 0.24, 0.62)]],
             "shirt": [[(-0.15, 0.15, 0), (-0.15, 0.15, 0.15), (-0.155, 0.155, 0.3), (-0.16, 0.16, 0.42)]],
             "trousers": [[(-0.13, 0.13, 0), (-0.14, 0.14, 0.13)], [(-0.14, 0.0, 0.13), (-0.15, -0.03, 0.3), (-0.15, -0.045, 0.46)], [(0.0, 0.14, 0.13), (0.03, 0.15, 0.3), (0.045, 0.15, 0.4)]]}[kind]
    if kind in ("shirt", "dress"):
        for sx in (-1, 1):
            e = [(0.13, 0.0, 0.09), (0.2, 0.06, 0.16), (0.27, 0.14, 0.24)] if kind == "shirt" else [(0.12, 0.0, 0.08), (0.18, 0.05, 0.13)]
            grid = [[pt(sx * x, a), pt(sx * (x - 0.005), (a + b) / 2), pt(sx * (x - 0.02), b)] for x, a, b in e]
            sheet(m, grid, "homespun", col, 0.4, outward=lambda q: -Y, back=mulc(c, 0.7))
    for part in parts:
        grid = []
        for a, b, z in part:
            grid.append([pt(a + (b - a) * j / 6, z) for j in range(7)])
        sheet(m, grid, "homespun", col, 0.4, outward=lambda q: -Y, back=mulc(c, 0.7))
    if kind != "trousers":  # a patch
        q = [pt(-0.02, 0.24), pt(0.06, 0.24), pt(0.055, 0.33), pt(-0.025, 0.32)]
        quad(m, [p - Y * 0.012 for p in q][::-1], [(0, 0), (0.1, 0), (0.1, 0.1), (0, 0.1)], [mulc(C("#8c7c6c"), 0.9)] * 4, "homespun", -Y)
    w = 0.11
    for sx in (-1, 1):  # pegs
        p = pt(sx * w, 0)
        tube(m, [p + UP * 0.03, p - UP * 0.05], [0.01, 0.008], "bark_thorn", sides=4, colfn=plain(PALE), cap0="flat", cap_mat="bark_thorn")


def gen_witch_wash(rng, v):
    """Washing day: a line of small clothes, none of them hers, none of them the same size. One peg is free."""
    m = M()
    A, B = V((-1.75, 0, 1.62)), V((1.75, 0, 1.55))
    forked(m, rng, (-1.85, 0, -0.2), (-1.76, 0, 1.55), 0.055)
    forked(m, rng, (1.9, 0.05, -0.2), (1.77, 0, 1.48), 0.055)
    line = lambda t: A.lerp(B, t) - UP * 0.24 * math.sin(math.pi * t)  # noqa: E731
    tube(m, [line(i / 16) for i in range(17)], [0.009] * 17, "bark_thorn", sides=4, colfn=plain("#a89c80"))
    pole(m, rng, [(0.25, -0.45, -0.03), (0.12, 0.02, 1.42)], 0.024, 0.02, PALE, 5)
    for t, k, c, s in ((0.13, "shirt", "#8c8878", 0.95), (0.29, "dress", "#7c6470", 0.9), (0.44, "trousers", "#5c625c", 0.85), (0.66, "dress", "#94907c", 0.68), (0.79, "shirt", "#6e4a44", 0.62)):
        garment(m, rng, line(t), k, c, s)
    for t, c in ((0.88, "#7c8478"), (0.925, "#7c8478")):
        sock(m, rng, line(t), 0.2, c)
    p = line(0.555)
    tube(m, [p + UP * 0.03, p - UP * 0.05], [0.01, 0.008], "bark_thorn", sides=4, colfn=plain(PALE))
    basket(m, rng, (-0.75, -0.55, 0), 0.27, 0.24)
    for k in range(4):
        ball(m, V((-0.75, -0.55, 0.23)) + flat(k * 1.6) * 0.11, 0.1, C(("#8c8878", "#6c7a80", "#7c6470", "#a49c88")[k]), "homespun", 0.6, 1)
    poppet(m, rng, (-0.38, -0.62, 0.0), rot(z=0.4), 1.0, "#9c8f74", "#5c5e5a", 0, "straw", True, 0.2)
    grass(m, rng, [(-1.85, 0, 0), (1.88, 0, 0), (0.25, -0.4, 0)], 12, 0.2, (0.2, 0.45))
    return fold(m, sack="homespun")


SETS = [("witch_cottage", gen_witch_cottage, 3), ("witch_tower", gen_witch_tower, 1),
        ("witch_cauldron", gen_witch_cauldron, 3), ("witch_circle", gen_witch_circle, 2), ("witch_altar", gen_witch_altar, 1), ("witch_brooms", gen_witch_brooms, 2), ("witch_shelf", gen_witch_shelf, 2),
        ("witch_jars", gen_witch_jars, 3), ("witch_drying", gen_witch_drying, 2), ("witch_charms", gen_witch_charms, 4), ("witch_poppet", gen_witch_poppet, 3), ("witch_candles", gen_witch_candles, 3),
        ("witch_book", gen_witch_book, 2), ("witch_table", gen_witch_table, 2), ("witch_chair", gen_witch_chair, 1), ("witch_cage", gen_witch_cage, 2), ("witch_garden", gen_witch_garden, 3),
        ("witch_fence", gen_witch_fence, 3), ("witch_gate", gen_witch_gate, 1), ("witch_lantern", gen_witch_lantern, 3), ("witch_totem", gen_witch_totem, 3), ("witch_oven", gen_witch_oven, 1),
        ("witch_mirror", gen_witch_mirror, 1), ("witch_stones", gen_witch_stones, 3), ("witch_bottletree", gen_witch_bottletree, 2), ("witch_web", gen_witch_web, 2), ("witch_bones", gen_witch_bones, 2), ("witch_wash", gen_witch_wash, 1)]
if __name__ == "__main__":
    P.run([(n, thrifty(fn), k) for n, fn, k in SETS])

"""Trees, hedges, deadwood and rocks of the Gloamfields: old orchards, thorn hedges run wild, small dark woods in the fog.
  tools/blender/blend.sh tools/blender/gloam_wood.py [only=crabtree,hedgerow]
-> assets/source_models/gloam (see gloam.py, docs/gloam/GLOAM_PLAN.md)
A tree = trunk() with roots + lobed() limbs into the lobes of its crown + leafmass() shingled over the lobes. lobe = (centre, radius, half height)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gloam as P  # noqa: E402
from gloam import *  # noqa: E402,F403
from gloam import C, GREEN, W, WIND, _bm_cyl  # noqa: E402,F401

V = Vector
MOSS = "#4e6238"
STONE = "#8c8a80"  # fieldstone as it lies: damp, dull
OAK, ASH, THORN, DEAD = "#7a7068", "#94908a", "#80766c", "#8a847c"

# ================================================================ parts of trees


def stem(rng, h, lean=0.05, wind=0.05, bend=0.04, segs=8, at=(0, 0, 0), sink=0.3):
    """Axis of a trunk: leans, bends twice, gives way to the wind."""
    a, ph = rng.uniform(0, 6.28), rng.uniform(0, 6.28)
    o = flat(a)
    s = flat(a + 1.57)
    return [V(at) + (o * lean * t + WIND * wind * t * t + s * bend * (math.sin(t * 4.6 + ph) - math.sin(ph)) + o * bend * 0.7 * (math.sin(t * 6.1 + ph * 2) - math.sin(ph * 2))) * h + UP * (h * t - sink * (1 - t))
            for t in [i / segs for i in range(segs + 1)]]


def flute(rng, lobes=4, amount=0.12, foot=0.8, rings=3, twist=0.25, at=0.0):
    """Cross-section of an old trunk: ribs that run up from the roots, slowly turning, and a wide foot."""
    ph, q = rng.uniform(0, 6.28), rng.uniform(0, 99)
    fl = flare(max(4, lobes + 1), foot, rng, rings)
    return lambda i, th: fl(i, th) * (1 + amount * math.cos(lobes * th + ph + i * twist) + amount * 1.1 * noise.noise(V((math.cos(th) * 1.3, math.sin(th) * 1.3, i * 0.45 + q))))


def rooted(m, rng, r, n=6, reach=2.4, bark="bark_oak", tint=OAK, at=(0, 0, 0), a0=None, thick=0.42, rise=1.0):
    """Roots that leave the foot of a trunk, run over the ground and dive."""
    a0 = rng.uniform(0, 6) if a0 is None else a0
    for k in range(n):
        a = a0 + k * math.tau / n + rng.uniform(-0.3, 0.3)
        ln = r * reach * rng.uniform(0.7, 1.25)
        b = rng.uniform(-0.7, 0.7)
        z = r * rng.uniform(0.75, 1.25) * rise
        pts = [V(at) + flat(a + b * t * t) * (r * 0.55 + ln * t) + UP * (z * (1 - t) ** 2.6 + r * 0.1 * (1 - t) - 0.13 * t * t) for t in (0, 0.18, 0.4, 0.68, 1.0)]
        rr = r * thick * rng.uniform(0.75, 1.1)
        tube(m, pts, [rr, rr * 0.86, rr * 0.62, rr * 0.4, rr * 0.14], bark, sides=6, colfn=bark_col(rng, tint, moss=0.7, moss_col=MOSS, height=4))


def trunk(m, rng, pts, r0, r1, bark="bark_oak", tint=OAK, sides=12, lobes=4, amount=0.1, foot=0.7, roots=6, reach=2.4, moss=0.7, cap=None, power=1.0, height=None):
    h = height or pts[-1].z * 2.5
    tube(m, pts, taper(len(pts), r0, r1, power), bark, sides=sides, colfn=bark_col(rng, tint, moss=moss, moss_col=MOSS, height=h), rfn=flute(rng, lobes, amount, foot), cap1=cap, rng=rng)
    if cap is None and r1 > 0.05:  # close the head of the trunk between its limbs
        d = (pts[-1] - pts[-2]).normalized()
        tube(m, [pts[-1] - d * 0.02, pts[-1] + d * r1 * 0.55, pts[-1] + d * r1 * 0.95], [r1 * 0.98, r1 * 0.75, r1 * 0.15], bark, sides=8, colfn=plain(mulc(C(tint), 0.75)))
    if roots:
        rooted(m, rng, r0, roots, reach, bark, tint, V((pts[0].x, pts[0].y, 0)))
    return pts


def leafmass(m, rng, lobes, cell, tone, size, dens=1.7, fringe=0.4, under=0.45, fill=0.12, light=1.0, low=-0.55, rough=0.28, droop=0.0):
    """Leaves shingled over the lobes of a crown, so that it reads as one mass with bulges: light on top, dark below, between and inside."""
    tot = sum(l[1] ** 2 for l in lobes)
    gc = sum((l[0] * l[1] ** 2 for l in lobes), V()) / tot
    zlo, zhi = min(l[0].z - l[2] for l in lobes), max(l[0].z + l[2] for l in lobes)
    sd = V((rng.uniform(0, 99), rng.uniform(0, 99), 0))
    s2 = ((size[0] + size[1]) / 2) ** 2
    for i, (c, r, rz) in enumerate(lobes):
        lt = rng.uniform(0.9, 1.07) * light
        n = max(6, int(dens * 4.19 * (r * r + 2 * r * rz) * (1 - low) / 2 / s2))
        a0 = rng.uniform(0, 6)
        for k in range(n):
            z = 1 - (1 - low) * (k + rng.random()) / n
            q = flat(a0 + k * 2.39996 + rng.uniform(-0.3, 0.3)) * math.sqrt(max(0, 1 - z * z)) + UP * z
            g = min(1.12, 1 + rough * 1.6 * noise.noise(q * 1.9 + sd + UP * i * 7)) * rng.uniform(0.82, 1.0)
            p = c + V((q.x * r, q.y * r, q.z * rz * (1 if z > 0 else 0.7))) * g
            if any(j != i and (((p.x - o[0].x) / o[1]) ** 2 + ((p.y - o[0].y) / o[1]) ** 2 + ((p.z - o[0].z) / o[2]) ** 2) < 0.5 for j, o in enumerate(lobes)):
                continue
            out = V((q.x / r, q.y / r, q.z / rz)).normalized()
            s = rng.uniform(*size)
            if rng.random() < fringe:
                d = (out + rand_unit(rng) * 0.55 + UP * (0.2 - droop)).normalized()
                face = facing(out, rng)
                b = p - d * s * 0.55
            else:
                t = V((q.x, q.y, 0.15 - droop)) + rand_unit(rng) * 0.9
                t = t - out * t.dot(out)
                d = (t.normalized() + out * 0.35).normalized()
                face = out + rand_unit(rng) * 0.35
                b = p - d * s * 0.5
            sh = (under + (1 - under) * smooth01(0.5 + 0.62 * z)) * (0.82 + 0.18 * (p.z - zlo) / max(0.1, zhi - zlo))
            card(m, b, d, rand_unit(rng), s, s, cell, mulc(tone(), sh * lt), normal=out * 0.7 + (p - gc).normalized() * 0.35 + UP * 0.2, segs=1, face=face)
        for k in range(int(n * fill)):
            s = size[1] * 1.15
            q = rand_unit(rng)
            p = c + V((q.x * r, q.y * r, q.z * rz)) * rng.uniform(0.2, 0.6)
            card(m, p - q * s * 0.5, q, rand_unit(rng), s, s, cell, mulc(tone(), 0.4), normal=q + UP * 0.4, segs=1)


def lobed(m, rng, pts, r0, lobes, bark="bark_oak", tint=OAK, bend=0.07, thick=0.5, subs=4, attach=(0.72, 1.0), start=0.7, sides=8, segs=6, sub_r=0.13):
    """Limbs from the trunk into every lobe of the crown, and smaller ones that spread inside it. -> their paths"""
    rmax = max(l[1] for l in lobes)
    out = []
    zt = pts[-1].z
    for c, r, rz in lobes:
        e = c - UP * rz * 0.25
        f = max(attach[0], min(attach[1], attach[0] + (attach[1] - attach[0]) * (e.z - zt * 0.8) / max(0.5, zt))) - rng.uniform(0, 0.05)
        a, td = point_on(pts, max(0.05, min(0.995, f)))
        o = V((e.x - a.x, e.y - a.y, 0))
        o = o.normalized() if o.length > 0.1 else V()
        k = r0 * thick * (0.55 + 0.45 * r / rmax)
        q_ = curve(rng, a, e, 0.38, segs, 0, td + o * start)  # elbows, but none where it leaves the trunk
        bp = limb(m, rng, [w + rand_unit(rng) * (e - a).length * bend * (0.5 + 0.5 * (i % 2 == 0)) * (1 < i < segs) for i, w in enumerate(q_)], k, k * 0.28, bark, tint, sides)
        out.append(bp)
        for q in range(subs):
            p, d = point_on(bp, rng.uniform(0.5, 0.97))
            u = flat(q * math.tau / subs + rng.uniform(-0.5, 0.5), rng.uniform(-0.15, 0.7))
            t = c + V((u.x * r, u.y * r, u.z * rz)) * 0.85
            limb(m, rng, crook(rng, p, t, 4, 0.09, start=d + u * 0.5), k * sub_r * 2.2, k * sub_r * 0.5, bark, tint, 5 if r0 > 0.3 else 4)
    return out


def grow(m, rng, a, d, ln, r, depth, bark="bark_dead", tint=DEAD, tips=None, spread=(0.4, 0.95), up=0.12, wob=0.2, kids=(2, 3), ratio=0.66, segs=5, grav=0.0):
    """Bare branches that divide: the limb goes on in its first child, the others leave it on the way. tips collects (point, direction)."""
    bp = path(a, d, ln, segs if depth else 3, rng, wobble=wob, up=up, gravity=grav)
    c = C(tint) if isinstance(tint, str) else tint
    tube(m, bp, taper(len(bp), r, r * (0.6 if depth else 0.12)), bark, sides=[3, 4, 6, 8, 9][min(4, depth)], colfn=lambda f, th, co: mulc(c, 0.85 + 0.15 * f))
    if not depth:
        if tips is not None:
            tips.append((bp[-1], (bp[-1] - bp[-2]).normalized()))
        return bp
    e, ed = bp[-1], (bp[-1] - bp[-2]).normalized()
    grow(m, rng, e - ed * r * 0.3, rotate_towards(ed, None, rng.uniform(0.1, 0.4), rng), ln * ratio * rng.uniform(0.85, 1.15), r * 0.6, depth - 1, bark, tint, tips, spread, up, wob, kids, ratio, segs, grav)
    for _ in range(rng.randint(*kids) - 1):
        p, pd = point_on(bp, rng.uniform(0.35, 0.9))
        grow(m, rng, p, rotate_towards(pd, None, rng.uniform(*spread), rng), ln * ratio * rng.uniform(0.6, 1.1), r * rng.uniform(0.4, 0.55), depth - 1, bark, tint, tips, spread, up, wob, kids, ratio, segs, grav)
    return bp


def ivied(m, rng, pts, r, n, lo=0.05, hi=0.8, s=(0.5, 0.8), tone="ivy"):
    """Ivy climbing a trunk, thinner towards its top."""
    for k in range(n):
        f = lo + (hi - lo) * rng.random() ** 1.4
        p, d = point_on(pts, f)
        o = flat(rng.uniform(0, 6.28))
        ss = rng.uniform(*s)
        card(m, p + o * r * (1.1 - 0.4 * f) - d * ss * 0.4, (d + o * 0.25 + rand_unit(rng) * 0.35).normalized(), rand_unit(rng), ss, ss, "ivy", mulc(leafc(tone, rng), rng.uniform(0.65, 1.0)), normal=o + UP * 0.35, segs=1, face=o + rand_unit(rng) * 0.3)


def lichen(m, rng, p, o, ln, tone="sage"):
    curtain(m, rng, p, o, ln, "willow" if rng.random() < 0.5 else "ivy", mulc(leafc(tone, rng), rng.uniform(0.75, 1.0)), 0.4)


def twigged(m, rng, tips, s=(0.6, 1.0), share=1.0, tint="dead_dark"):
    for p, d in tips:
        if rng.random() < share:
            ss = rng.uniform(*s)
            card(m, p - d * ss * 0.25, (d + rand_unit(rng) * 0.25).normalized(), rand_unit(rng), ss, ss, rng.choice(["twigs", "deadtwig"]), leafc(tint, rng), normal=UP + d * 0.5, segs=1)


def footgrass(m, rng, r, n=6, h=(0.3, 0.55)):
    for k in range(n):
        tuft(m, rng, flat(k * 2.4 + rng.uniform(-0.4, 0.4)) * r * rng.uniform(0.9, 1.3), rng.uniform(*h), 2, tone=rng.choice(["grass", "deep"]))


def bracket(m, rng, at, out, r, col="#5e5242"):
    """Shelf fungus, dark with a paler lip."""
    n = len(m.faces)
    FF.shelf(m, rng, at, out, r, col)
    lip = mulc(C(col), 1.35)
    m.faces[n:] = [(f[0], f[1], tuple(lip if c[0] > 0.4 else c for c in f[2]), *f[3:]) for f in m.faces[n:]]


def old_cuts(gen):
    """Cut ends of wood are grey here, never fresh."""
    def f(rng, v):
        m = gen(rng, v)
        g = C("#5c6a72")  # takes the orange out of the picture
        m.faces = [(x[0], x[1], tuple(mixc(c, g, 0.85) for c in x[2]), *x[3:]) if x[3] == "wood_end" else x for x in m.faces]
        return m
    f.__doc__ = gen.__doc__
    return f


def ringlobes(rng, h, n, z, reach, r, flatness=0.7, off=(0, 0), a0=None, jitter=0.04):
    """n lobes round the axis: z, reach and radius = (from, to) in parts of h."""
    a0 = rng.uniform(0, 6) if a0 is None else a0
    out = []
    for k in range(n):
        rr = h * rng.uniform(*r)
        out.append((V((off[0], off[1], 0)) * h + flat(a0 + k * 2.39996 + rng.uniform(-0.25, 0.25)) * h * rng.uniform(*reach) + UP * h * (z[0] + (z[1] - z[0]) * k / max(1, n - 1) + rng.uniform(-jitter, jitter)), rr, rr * flatness * rng.uniform(0.9, 1.1)))
    return out


# ================================================================ trees

def gen_crabtree(rng, v):
    """The orchard trees nobody prunes any more: low, elbowed, half dead, small green apples that never ripen."""
    m = M()
    h = [4.4, 5.2, 4.0, 5.0, 4.6][v]
    lean = [0.16, -0.1, 0.42, 0.1, 0.05][v]
    pts = stem(rng, h * [0.36, 0.3, 0.34, 0.42, 0.24][v], lean * 0.6, lean, 0.09, 7)
    r0 = h * 0.052
    trunk(m, rng, pts, r0, r0 * 0.75, "bark_thorn", "#8a8074", 11, 3, 0.14, 0.6, 5, 2.0)
    n = [5, 5, 5, 3, 6][v]
    lobes = ringlobes(rng, h, n, (0.58, 0.8), (0.2, 0.31), (0.16, 0.2), 0.72, (lean * 0.55, 0))
    lobes.append((V((lean * h * 0.6, 0, h * 0.88)), h * 0.19, h * 0.13))
    lobed(m, rng, pts, r0, lobes, "bark_thorn", "#8a8074", 0.11, 0.62, 4, (0.8, 1.0))
    leafmass(m, rng, lobes, "broadleaf_round", tones(rng, *[("green", "olive"), ("bush", "deep"), ("sage", "green")][v % 3]), (0.6, 0.85), 1.8, light=0.88)
    for k in range([1, 2, 1, 4, 1][v]):  # dead limbs
        tips = []
        grow(m, rng, pts[-1] - UP * 0.1, flat(k * 1.7 + 0.8, rng.uniform(0.5, 1.2)).normalized(), h * 0.24, r0 * 0.42, 2, "bark_dead", DEAD, tips, wob=0.28)
        twigged(m, rng, tips, (0.5, 0.8), 0.7)
    for _ in range(26):
        c, r, rz = rng.choice(lobes)
        q = flat(rng.uniform(0, 6.28)) * r * rng.uniform(0.5, 1.0) - UP * rz * rng.uniform(0.1, 0.6)
        ball(m, c + q, 0.05, mixc(C("#7c8c4c"), C("#8c5c50"), rng.random() ** 2), "gloss_horn", sub=1)
    for _ in range(4):
        c, r, rz = rng.choice(lobes)
        lichen(m, rng, c - UP * rz * 0.4 + flat(rng.uniform(0, 6)) * r * 0.5, flat(rng.uniform(0, 6)), 0.75)
    return m


def gen_haw(rng, v):
    """Lone hawthorn of the field edges, combed by the wind, dense and dark, a few dull red haws."""
    m = M()
    h = [3.8, 4.8, 3.4, 5.2][v]
    lean = [0.25, 0.12, 0.5, 0.3][v]
    r0 = h * 0.05
    pts = stem(rng, h * 0.36, 0.05, lean, 0.09, 7)
    trunk(m, rng, pts, r0, r0 * 0.75, "bark_thorn", THORN, 10, 3, 0.16, 0.5, 5, 1.8)
    if v in (1, 3):  # a second stem wound round the first
        q = [p + flat(i * 0.8 + 1) * r0 * 1.5 for i, p in enumerate(pts)]
        trunk(m, rng, q, r0 * 0.7, r0 * 0.5, "bark_thorn", THORN, 8, 3, 0.12, 0.5, 0)
    lobes = []
    for k in range(6 + v % 2):  # a wedge: low on the windward side, tail blown out to the lee
        t = k / (5 + v % 2)
        r = h * (0.2 + 0.05 * math.sin(t * math.pi))
        lobes.append((V((h * (-0.2 + 0.62 * t + lean * 0.4), (-1) ** k * h * rng.uniform(0.08, 0.17), h * (0.44 + 0.4 * math.sin(0.35 + t * 2.1) + rng.uniform(-0.04, 0.04)))), r, r * 0.9))
    for k in range(3):  # and low skirts, so that it is a thorn tree of the north and no acacia
        lobes.append((V((h * (-0.16 + 0.24 * k + lean * 0.4), (-1) ** k * h * 0.2, h * rng.uniform(0.36, 0.44))), h * 0.17, h * 0.15))
    lobed(m, rng, pts, r0, lobes, "bark_thorn", THORN, 0.1, 0.55, 3, (0.75, 1.0))
    leafmass(m, rng, lobes, "hawthorn", tones(rng, "hedge", "deep" if v % 2 else "thorn"), (0.6, 0.85), 1.9, fringe=0.45)
    for _ in range(46):
        c, r, rz = rng.choice(lobes)
        q = rand_unit(rng)
        ball(m, c + V((q.x * r, q.y * r, q.z * rz)) * 0.98, 0.032, C("#6e3630"), "gloss_horn", sub=0)
    return m


def gen_gloamoak(rng, v):
    """The great dark oak that stands alone in a field: thick short trunk, long level boughs, a broad broken dome."""
    m = M()
    h = [10.5, 9.5, 11.5, 8.8][v]
    r0 = [0.78, 0.86, 0.72, 0.8][v]
    pts = stem(rng, h * [0.27, 0.3, 0.33, 0.25][v], 0.06, [0.05, 0.05, 0, 0.3][v], 0.05, 7, sink=0.4)
    trunk(m, rng, pts, r0, r0 * 0.78, "bark_oak", OAK, 14, 5, 0.12, 0.7, 7, 2.6)
    tail = [0.0, 0.0, 0.0, 0.12][v]
    if v == 2:  # two heads on one body
        lobes = ringlobes(rng, h, 4, (0.52, 0.72), (0.16, 0.26), (0.17, 0.2), 0.72, (-0.26, 0.05)) + ringlobes(rng, h, 4, (0.5, 0.8), (0.16, 0.26), (0.17, 0.21), 0.72, (0.24, -0.04))
        lobes += [(V((-0.24 * h, 0, 0.8 * h)), 0.2 * h, 0.14 * h), (V((0.24 * h, 0, 0.9 * h)), 0.2 * h, 0.14 * h)]
    else:
        lobes = ringlobes(rng, h, 6 if v != 1 else 4, (0.44, 0.6), (0.4, 0.54), (0.17, 0.21), 0.68, (tail, 0), a0=[0.4, 1.0, 0, 2.6][v]) + ringlobes(rng, h, 4 if v != 1 else 3, (0.66, 0.76), (0.18, 0.28), (0.2, 0.24), 0.7, (tail, 0))
        lobes.append((V((tail * h, 0, h * 0.86)), h * 0.24, h * 0.15))
    bps = lobed(m, rng, pts, r0, lobes, "bark_oak", OAK, 0.06, 0.52, 4, (0.7, 1.0), 1.1, 8, 7)
    leafmass(m, rng, lobes, "broadleaf", tones(rng, *[("deep", "gloom"), ("deep", "bush"), ("deep", "gloom", "hedge"), ("gloom", "deep")][v]), (1.25, 1.75), 1.75)
    dead = [(2.6, 0.5)] if v == 0 else [(-2.4, 0.45), (-1.2, 0.8), (-1.7, 1.6)] if v == 1 else [(-1.6, 0.35)] if v == 2 else [(3.3, 0.6)]
    for a, z in dead:  # dead boughs that nobody saws off
        tips = []
        grow(m, rng, pts[-2], flat(a, z).normalized(), h * 0.26, r0 * 0.36, 2, "bark_dead", DEAD, tips, wob=0.22, spread=(0.4, 0.8))
        twigged(m, rng, tips, (0.8, 1.2), 0.5)
    LOW = -2.75
    if v == 3:  # one bough has come down to the ground to rest on its elbow
        e = flat(LOW) * h * 0.52 - UP * 0.1
        bp = limb(m, rng, curve(rng, pts[-2], e, 0.45, 8, 0.03, start=flat(LOW, 0.35)), r0 * 0.46, r0 * 0.24, "bark_oak", OAK, 8)
        up = [e - UP * 0.1, e + flat(LOW) * 0.8 + UP * 0.35, e + flat(LOW + 0.2) * 1.5 + UP * 1.3]
        limb(m, rng, up, r0 * 0.27, r0 * 0.1, "bark_oak", OAK, 7)
        leafmass(m, rng, [(up[-1] + UP * 0.2, 1.4, 0.95), (up[1] + V((-0.2, 0.9, 1.0)), 1.0, 0.7)], "broadleaf", tones(rng, "gloom", "deep"), (1.0, 1.4), 1.6)
    for bp in bps[:6]:
        for f in (0.45, 0.65):
            if rng.random() < 0.6:
                p, d = point_on(bp, f)
                lichen(m, rng, p - UP * 0.08, flat(rng.uniform(0, 6)), rng.uniform(0.7, 1.2))
    if v in (0, 2):
        ivied(m, rng, pts, r0 * 1.05, 26, 0.0, 0.95)
    footgrass(m, rng, r0 * 2.0, 7)
    return m


def gen_ashtree(rng, v):
    """Slim and tall, grey, limbs swept up and tips bent down, an open crown one can see the fog through."""
    m = M()
    h = [13.5, 12.0, 14.5, 12.5][v]
    r0 = h * 0.024
    tone = tones(rng, *[("hedge", "deep"), ("deep", "bush"), ("bush", "hedge"), ("sage", "deep")][v])
    stems = [(pt, k) for pt, k in ([((0, 0, 0), 1.0)] if v != 1 else [((-0.35, 0, 0), 1.0), ((0.4, 0.15, 0), 0.82)])]
    for at, k in stems:
        hh = h * k
        pts = stem(rng, hh * 0.86, 0.03 if v != 1 else 0.0, 0.05 + (0.06 if at[0] > 0 else -0.04 if v == 1 else 0), 0.022, 11, at)
        trunk(m, rng, pts, r0 * (0.6 + 0.4 * k), r0 * 0.2, "bark_oak", ASH, 10, 3, 0.08, 0.7, 5 if at[0] <= 0 else 3, 2.6, 0.5, height=hh)
        n = [7, 5, 8, 6][v]
        lobes = []
        for i in range(n):
            t = i / (n - 1)
            p, _ = point_on(pts, 0.5 + 0.46 * t)
            r = hh * (0.125 - 0.035 * t) * rng.uniform(0.9, 1.12)
            o = flat(i * 2.4 + v) * hh * (0.17 - 0.12 * t)
            lobes.append((p + o + UP * hh * 0.05, r, r * 0.95))
        gone = {n - 1, n - 2} if v == 3 else {1} if v == 2 else set()
        live = [l for i, l in enumerate(lobes) if i not in gone]
        for i, (c, r, rz) in enumerate(lobes):
            a, d = point_on(pts, max(0.3, 0.32 + 0.6 * i / (n - 1)))
            dead = i in gone
            bp = limb(m, rng, crook(rng, a, c, 6, 0.04, start=d * 0.8 + (c - a).normalized() * 0.4), r0 * 0.4 * (1.1 - 0.5 * i / n), r0 * 0.1, "bark_dead" if dead else "bark_oak", DEAD if dead else ASH, 6)
            for q in range(4):
                p, dd = point_on(bp, rng.uniform(0.45, 0.98))
                e = c + V((*(flat(q * 1.57 + i) * r * 0.9).xy, rng.uniform(-0.1, 0.7) * rz))
                limb(m, rng, curve(rng, p, e, 0.45, 4, 0.05, start=dd), r0 * 0.11, r0 * 0.03, "bark_dead" if dead else "bark_oak", DEAD if dead else ASH, 4)
                if dead:
                    twigged(m, rng, [(e, (e - p).normalized())], (0.9, 1.3))
        leafmass(m, rng, live, "cedar", tone, (0.95, 1.35), 2.0, fringe=0.55, droop=0.35, fill=0.2)
        if v in (1, 2) and at[0] <= 0:
            ivied(m, rng, pts, r0 * 1.05, 60, 0.0, 0.62, (0.6, 0.95))
    footgrass(m, rng, r0 * 2.6, 5)
    return m


def knobs(m, rng, c, r, n, tint):
    """The fist of a pollard: swollen scars of a hundred years of cutting."""
    for k in range(n):
        q = flat(k * 2.4, rng.uniform(-0.25, 0.75))
        lump_ = V((q.x * r, q.y * r, q.z * r * 0.7))
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r * rng.uniform(0.42, 0.62))
        sd = V((rng.uniform(0, 99), 0, 0))
        for w in bm.verts:
            w.co = w.co * (1 + 0.45 * noise.noise(w.co * 3 / r + sd)) + c + lump_ * 0.75
        bm.normal_update()
        cc = C(tint)
        m.add_bm(bm, "bark_oak", box_uv(0.9), lambda co, nn: mixc(mulc(cc, 0.62 + 0.3 * (nn.z > 0) + 0.2 * noise.noise(co * 4)), C(MOSS), 0.5 * smooth01(nn.z * 1.6 - 0.4)))
        bm.free()


def gen_pollard(rng, v):
    """Pollard willow of the ditches: a thick, cracked trunk with a fist for a head, and rods standing up out of it like hair."""
    m = M()
    h = [2.3, 2.6, 2.1, 2.4, 3.0][v]
    r0 = [0.46, 0.5, 0.62, 0.42, 0.52][v]
    lean = [0.05, -0.06, 0.02, 0.5, 0.12][v]
    tint = "#857c70"
    pts = stem(rng, h, 0.02, lean, 0.07, 8)
    if v == 2:  # split open: two shells lean apart, daylight between them
        for s in (-1, 1):
            q = [p + V((s * (0.3 + 0.4 * i / 8), 0.06 * s, 0)) for i, p in enumerate(pts)]
            trunk(m, rng, q, r0 * 0.6, r0 * 0.5, "bark_oak", tint, 10, 3, 0.25, 0.7, 3, 1.8, 0.8)
        heads = [(pts[-1] + V((s * 0.72, 0, 0.02)), 0.4) for s in (-1, 1)]
    else:
        trunk(m, rng, pts, r0, r0 * 0.88, "bark_oak", tint, 13, 4, 0.18, 0.6, 6, 1.9, 0.8)
        heads = [(pts[-1], r0 * 1.12)]
    t = tones(rng, "sage", *[("bush", "hedge"), ("hedge",), ("bush", "deep"), ("hedge", "willow"), ("bush", "deep")][v])
    for hc, hr in heads:
        knobs(m, rng, hc, hr, 8 if len(heads) == 1 else 5, tint)
        rods = [22, 30, 13, 24, 13][v]
        ln = [2.6, 0.8, 2.3, 2.8, 4.2][v]
        for k in range(rods):
            f = (k + 0.5) / rods
            tilt = (0.15 + 1.0 * f) * [1, 1, 1, 0.9, 0.85][v]
            o = flat(k * 2.4 + rng.uniform(-0.2, 0.2))
            a = hc + o * hr * 0.75 * f ** 0.5 + UP * hr * 0.45 * (1 - 0.6 * f)
            d = (UP * math.cos(tilt) + o * math.sin(tilt) + WIND * 0.1).normalized()
            L_ = ln * rng.uniform(0.75, 1.15) * (1 - 0.2 * f)
            if v == 1 and k % 3:  # cut last winter: stubs
                limb(m, rng, [a, a + d * 0.42], 0.05, 0.045, "bark_oak", tint, 5)
                m_end = a + d * 0.425
                ball(m, m_end, 0.046, C("#8c8474"), "wood_end", squash=0.3, sub=1)
                continue
            rr = [0.035, 0.022, 0.04, 0.032, 0.085][v]
            droop = [0.2, 0.0, 0.2, 0.5, 0.35][v]
            bp = [a + d * L_ * u + (o * 0.25 - UP * droop) * L_ * u * u * f for u in (0, 0.3, 0.65, 1.0)]
            limb(m, rng, bp, rr, rr * 0.25, "bark_oak", "#8c8468", 4 if v != 4 else 6)
            for q in range([8, 4, 9, 8, 13][v]):  # leaves along the rod
                p, dd = point_on(bp, 0.28 + 0.7 * (q + rng.random()) / [8, 4, 9, 8, 13][v])
                s = rng.uniform(0.6, 0.95) if v != 4 else rng.uniform(0.8, 1.2)
                dr = (dd * 0.55 + o * 0.3 + rand_unit(rng) * 0.85 - UP * droop * 0.6).normalized()
                n = (p - hc).normalized()
                card(m, p - dr * s * 0.15, dr, rand_unit(rng), s, s, "willow", mulc(t(), 0.55 + 0.45 * smooth01(0.35 + (p.z - hc.z) / ln)), normal=n + UP * 0.4, segs=1, face=facing(n, rng))
    if v == 4:  # a rod as thick as a leg has torn off and hangs
        a = heads[0][0]
        bp = [a + V((-0.4, -0.2, 0)), a + V((-1.0, -0.5, 0.15)), a + V((-1.7, -0.8, -1.1)), a + V((-2.3, -1.0, -2.9))]
        limb(m, rng, bp, 0.13, 0.03, "bark_dead", DEAD, 7)
        for q in range(9):
            p, dd = point_on(bp, rng.uniform(0.5, 1.0))
            card(m, p, (dd + rand_unit(rng) * 0.7).normalized(), rand_unit(rng), 0.9, 0.9, "deadtwig", leafc("dead", rng), normal=UP, segs=1)
    footgrass(m, rng, r0 * 1.9, 8, (0.4, 0.7))
    return m


def gen_alder(rng, v):
    """Alders of the wet corners: several straight dark stems out of one stool, narrow blunt crowns."""
    m = M()
    n = [3, 1, 3][v]
    t = tones(rng, *[("deep", "gloom"), ("gloom", "hedge"), ("deep", "bush")][v])
    for s in range(n):
        o = flat(s * 2.2 + 0.5) * (0.5 if n > 1 else 0)
        h = [9.0, 10.5, 7.5][v] * (1 - 0.13 * s)
        a = math.atan2(o.y, o.x)
        r0 = h * 0.021
        pts = [o + (flat(a) * (0.09 if n > 1 else 0.0) + WIND * 0.03) * h * u ** 1.4 + flat(u * 5 + s) * 0.012 * h * u + UP * (h * 0.94 * u - 0.3 * (1 - u)) for u in [i / 10 for i in range(11)]]
        trunk(m, rng, pts, r0, r0 * 0.25, "bark_oak", "#6c645c", 9, 3, 0.08, 0.6, 4 if n > 1 else 6, 2.4, 0.7, height=h)
        k_ = 7
        lobes = []
        for k in range(k_):
            f = k / (k_ - 1)
            p, d = point_on(pts, 0.36 + 0.61 * f)
            r = h * (0.135 - 0.07 * f) * rng.uniform(0.85, 1.15) * (0.85 if n > 1 else 1.1)
            c = p + flat(k * 2.4 + s) * r * 0.75 * (1 - 0.6 * f)
            lobes.append((c, r, r * 0.8))
            for q in range(3):
                a_, dd = point_on(pts, 0.3 + 0.6 * f)
                e = c + flat(q * 2.1 + k) * r * 0.8
                limb(m, rng, curve(rng, a_, e, 0.25, 3, 0.04, start=(e - a_)), r0 * 0.22, r0 * 0.05, "bark_oak", "#6c645c", 4)
        leafmass(m, rng, lobes, "broadleaf_round", t, (0.8, 1.15), 1.55 if n < 3 else 1.15)
        for k in range(10):
            c, r, rz = rng.choice(lobes)
            q = flat(rng.uniform(0, 6)) * r * 0.95 - UP * 0.2 * rz
            for j in range(2):
                ball(m, c + q + rand_unit(rng) * 0.08, 0.035, C("#463a30"), "gloss_horn", sub=0)
    footgrass(m, rng, 0.9, 7, (0.4, 0.7))
    return m


def gen_yew(rng, v):
    """Black-green and older than the kirk: many stems grown into one, a low heavy crown that lets no light through."""
    m = M()
    h = [6.2, 5.2, 7.0][v]
    tint = "#7c6458"
    n = [6, 8, 5][v]
    r = [0.55, 0.8, 0.5][v]
    tops = []
    for k in range(n):
        o = flat(k * math.tau / n + rng.uniform(-0.2, 0.2))
        b = o * r * rng.uniform(0.6, 1.1)
        e = o * h * rng.uniform(0.14, 0.24) + UP * h * rng.uniform(0.42, 0.55)
        pts = crook(rng, b - UP * 0.3, e, 7, 0.06, start=UP + o * [0.2, 0.5, 0.1][v])
        tube(m, pts, taper(8, r * 0.52, r * 0.2), "bark_thorn", sides=9, colfn=bark_col(rng, tint, moss=0.5, moss_col=MOSS, height=6), rfn=flute(rng, 3, 0.15, 0.6, 3))
        tops.append(pts)
    rooted(m, rng, r * 1.1, 8, 1.8, "bark_thorn", tint, thick=0.3)
    lobes = ringlobes(rng, h, [7, 9, 6][v], (0.38, 0.5), (0.3, 0.42) if v != 2 else (0.24, 0.32), (0.17, 0.2), 0.75) + ringlobes(rng, h, 5, (0.6, 0.72), (0.14, 0.24), (0.19, 0.23), 0.8)
    lobes.append((V((0.03 * h, 0, h * [0.82, 0.76, 0.86][v])), h * 0.21, h * 0.17))
    if v == 2:
        lobes.append((V((0.05 * h, 0.03 * h, h * 0.98)), h * 0.12, h * 0.13))
    for i, (c, rr, rz) in enumerate(lobes):
        pts = min(tops, key=lambda q: (q[-1] - c).length)
        a, d = point_on(pts, rng.uniform(0.6, 0.98))
        limb(m, rng, crook(rng, a, c, 5, 0.07, start=d + (c - a).normalized() * 0.5), r * 0.2, r * 0.06, "bark_thorn", tint, 6)
    leafmass(m, rng, lobes, "fir", tones(rng, "yew", "yew", "gloom"), (0.75, 1.1), 2.7, fringe=0.45, under=0.36, droop=0.25, fill=0.2, light=0.95)
    for _ in range(26):
        c, rr, rz = rng.choice(lobes)
        q = rand_unit(rng)
        ball(m, c + V((q.x * rr, q.y * rr, abs(q.z) * rz)) * 0.97, 0.028, C("#7c342e"), "gloss_horn", sub=0)
    return m


def gen_blackpine(rng, v):
    """Tall dark pine with a bare, crooked mast; its crown stands in a few heavy irregular clumps, the old limbs below are dead."""
    m = M()
    h = [13.0, 11.5, 14.5, 10.0][v]
    lean = [0.05, 0.22, 0.02, 0.12][v]
    r0 = h * 0.025
    pts = stem(rng, h * 0.93, 0.03, lean, 0.028, 12)
    if v == 3:  # the top is gone, a side limb has taken over
        pts = pts[:9]
    trunk(m, rng, pts, r0, r0 * (0.3 if v != 3 else 0.55), "bark_pine", "#7c706a", 10, 3, 0.06, 0.6, 5, 2.4, 0.35, cap="broken" if v == 3 else None, height=h)
    n = [6, 6, 7, 5][v]
    lobes = []
    for k in range(n):
        f = k / (n - 1)
        z0 = [0.5, 0.55, 0.42, 0.6][v]
        p, d = point_on(pts, z0 + (0.97 - z0) * f)
        r = h * (0.155 - 0.05 * f) * rng.uniform(0.85, 1.15)
        reach = h * (0.17 - 0.13 * f) * (1.5 if v == 3 and k == n - 2 else 1)
        c = p + (flat(k * 2.4 + v * 1.3) + WIND * 0.35) * reach + UP * r * (0.35 if v != 3 else 0.6)
        lobes.append((c, r, r * 0.5))
        bp = limb(m, rng, crook(rng, p - d * r * 0.4, c - UP * r * 0.15, 5, 0.07, start=(c - p).normalized() + UP * 0.2), r0 * 0.36, r0 * 0.12, "bark_pine", "#7c706a", 6)
        for q in range(4):
            a, dd = point_on(bp, rng.uniform(0.55, 1.0))
            limb(m, rng, curve(rng, a, c + flat(q * 1.57 + k) * r * 0.8 + UP * r * 0.1, 0.3, 3, 0.05, start=dd), r0 * 0.13, r0 * 0.04, "bark_pine", "#7c706a", 4)
    leafmass(m, rng, lobes, "pine", tones(rng, "spruce_dark", "pine", "yew"), (0.85, 1.2), 2.5, fringe=0.6, under=0.42, low=-0.35, fill=0.25)
    for k in range(7):  # dead stubs of old limbs
        p, d = point_on(pts, rng.uniform(0.18, 0.5))
        o = flat(rng.uniform(0, 6.28), rng.uniform(-0.15, 0.2))
        L_ = rng.uniform(0.4, 1.6)
        bp = path(p, o, L_, 4, rng, wobble=0.16)
        limb(m, rng, bp, 0.05, 0.012, "bark_dead", DEAD, 5)
        if L_ > 1:
            twigged(m, rng, [(bp[-1], (bp[-1] - bp[-2]).normalized())], (0.6, 0.9))
    footgrass(m, rng, r0 * 2.4, 4)
    return m


def gen_gloamspruce(rng, v):
    """Ragged spruce, hung with grey lichen: gaps where the storms were, dead whorls below, a thin crooked top."""
    m = M()
    h = [13.0, 10.5, 15.0, 11.5, 8.5][v]
    r0 = h * 0.022
    pts = stem(rng, h, 0.015, [0.04, 0.1, 0.02, 0.05, 0.06][v], 0.012, 12)
    if v == 3:
        pts = pts[:9]
    top = pts[-1].z
    trunk(m, rng, pts, r0, r0 * (0.1 if v != 3 else 0.5), "bark_pine", "#786c66", 9, 3, 0.05, 0.7, 5, 2.4, 0.4, cap="broken" if v == 3 else None, height=h)
    rmax = h * [0.2, 0.25, 0.16, 0.22, 0.27][v]
    z, w = h * [0.14, 0.1, 0.2, 0.16, 0.07][v], 0
    bald = rng.uniform(0, 6.28)
    tone = tones(rng, "spruce_dark", "spruce", "yew")
    while z < top * 0.965:
        t = z / h
        R_ = (rmax * (1 - t) ** 0.8 + 0.22) * (1.0 if w % 3 else 0.78) * rng.uniform(0.86, 1.12)
        nb = 5 if t < 0.75 else 4
        ph = rng.uniform(0, 6.28)
        dead_row = t < [0.24, 0.2, 0.3, 0.24, 0.12][v]
        for k in range(nb):
            a = ph + k * math.tau / nb + rng.uniform(-0.35, 0.35)
            o = flat(a)
            ln = R_ * rng.uniform(0.72, 1.12) * (0.62 if math.cos(a - bald) > 0.55 and v in (0, 1, 3) else 1)
            p, _ = point_on(pts, min(0.995, z / top))
            dr = 0.28 + 0.3 * (1 - t)
            bp = [p + o * ln * u + UP * ln * (0.12 * u - dr * u * u + 0.16 * u ** 4) for u in (0, 0.35, 0.7, 1.0)]
            for q in bp:
                q.z = max(q.z, 0.35)
            dead = dead_row or rng.random() < 0.1
            limb(m, rng, bp, max(0.02, r0 * 0.26 * (1 - t)), 0.008, "bark_dead" if dead else "bark_pine", DEAD if dead else "#6c6058", 3)
            if dead:
                if rng.random() < 0.55:
                    twigged(m, rng, [(bp[-1], o)], (0.6, 1.0))
            else:
                nf = max(1, round(ln / 0.72))
                for j in range(nf):
                    f = (j + 1) / nf
                    q, dd = point_on(bp, min(0.99, f * 0.9))
                    s = (0.95 + 0.55 * (1 - t)) * rng.uniform(0.85, 1.12) * (0.75 + 0.25 * f)
                    col = mulc(tone(), (0.5 + 0.5 * f) * (0.72 + 0.28 * t) * 1.02)
                    fd = (dd + o * 0.3 - UP * rng.uniform(0.0, 0.25)).normalized()
                    card(m, q - fd * s * 0.45, fd, o.cross(UP) + UP * rng.uniform(-0.35, 0.35), s * 1.12, s, "spruce", col, normal=o * 0.75 + UP * 0.6, segs=2, sag=V((0, 0, -0.22)))
                    if j % 2 == 0:  # hanging spray, closes the side view
                        card(m, q, (o * 0.45 - UP * 0.8).normalized(), o.cross(UP), s * 0.95, s * 0.85, "spruce", mulc(col, 0.72), normal=o + UP * 0.3, segs=1)
            if rng.random() < (0.3 if not dead else 0.42):
                q, _ = point_on(bp, rng.uniform(0.35, 0.9))
                lichen(m, rng, q, o, rng.uniform(0.6, 1.15), rng.choice(["sage", "sage", "ghost"]))
        w += 1
        z += rng.uniform(0.42, 0.6) * (0.72 + 0.5 * (1 - t)) * (h / 11.5) ** 0.6 * (1.7 if w % 7 == 5 and v in (0, 2) else 1)
    if v != 3:
        for k in range(3):
            o = flat(k * 2.1)
            card(m, pts[-1] - UP * 0.75, (UP + o * 0.12).normalized(), o, 1.15, 0.6, "spruce", tone(), normal=UP + o, segs=1)
    footgrass(m, rng, r0 * 2.4, 4)
    return m


def shell(m, rng, axis, R, cols, bark, col, mouth=None, thick=0.16, inner=True, focus=0.0, dark="#241d18"):
    """A trunk as a wall one can look into: axis points, R(i, th, z) its radius; mouth(z) = half width (radians) of the opening towards -Y,
    0 where the wall is closed. focus = how much denser the grid is in front. -> ring of outer points at the top"""
    rows = len(axis) - 1
    outer, inn, ws, pin = [], [], [], []
    for i, c in enumerate(axis):
        w = mouth(c.z) if mouth else 0.0
        ro, ri, rp = [], [], []
        for j in range(cols + 1):
            f = math.tau * j / cols
            f -= focus * math.sin(f)
            th = -math.pi / 2 + w + (math.tau - 2 * w) * f / math.tau
            if j == cols and w <= 0:
                ro.append(ro[0]), rp.append(rp[0]), ri.extend(ri[:1])
                continue
            r = R(i, th, c.z)
            q = c + flat(th) * r
            if i == rows:
                q = q + UP * jagged(rng, j) * (1 if inner else 0)
            ro.append(m.v(q))
            rp.append((q, th))
            if inner:
                ri.append(m.v(V((c.x, c.y, q.z)) + flat(th) * r * (1 - thick)))
        outer.append(ro), inn.append(ri), ws.append(w), pin.append(rp)
    dk = C(dark)
    u = lambda j: j / cols * max(1, round(math.tau * R(rows, 0, 1) / 0.9))  # noqa: E731
    zz = lambda i: axis[i].z / 1.8  # noqa: E731
    cc = lambda i, j: col(i / rows, pin[i][j][1], pin[i][j][0])  # noqa: E731
    for i in range(rows):
        for j in range(cols):
            k = ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))
            m.face([outer[a][b] for a, b in k], [(u(b), zz(a)) for a, b in k], [cc(a, b) for a, b in k], bark)
            if inner:
                k = k[::-1]
                m.face([inn[a][b] for a, b in k], [(u(b), zz(a)) for a, b in k], [mulc(dk, 0.6 + 0.9 * a / rows) for a, b in k], "bark_dead")
        if inner and (ws[i] > 0 or ws[i + 1] > 0):
            for j, flip in ((0, False), (cols, True)):
                q = [inn[i][j], outer[i][j], outer[i + 1][j], inn[i + 1][j]]
                uv = [(0, zz(i)), (0.2, zz(i)), (0.2, zz(i + 1)), (0, zz(i + 1))]
                c4 = [mulc(dk, 1.2), cc(i, j), cc(i + 1, j), mulc(dk, 1.2)]
                m.face(q[::-1] if flip else q, uv[::-1] if flip else uv, c4[::-1] if flip else c4, "bark_dead")
    if inner:
        for j in range(cols):
            m.face([outer[rows][j], outer[rows][j + 1], inn[rows][j + 1], inn[rows][j]], [(u(j), 0), (u(j + 1), 0), (u(j + 1), 0.15), (u(j), 0.15)], [cc(rows, j), cc(rows, j + 1), dk, dk], "bark_dead")
    return [p for p, _ in pin[rows]]


def jagged(rng, j):
    return rng.uniform(0.0, 0.25) + (0.45 if j % 4 == 1 else 0) * rng.random()


def earth(m, at, r, col="#6c5c4c", seed=0.0, wob=0.2):
    """Bare trodden earth."""
    n = len(m.faces)
    disc(m, at, r, C(col), seed=seed, wob=wob)
    m.faces[n:] = [(*f[:3], "soil", *f[4:]) for f in m.faces[n:]]


def stub_candle(m, rng, at, h=0.12, lit=False):
    tube(m, [V(at) - UP * 0.02, V(at) + UP * h], [0.035, 0.028], "detail", sides=6, colfn=plain("#988c70"), cap1="flat", cap_mat="detail")
    if lit:
        ball(m, V(at) + UP * (h + 0.03), 0.017, C("#ffd890"), "glow_candle", 1.8, 1)


def gen_deadtree(rng, v):
    """Dead trees nobody felled. 1 a great oak like antlers, 2 combed by the wind, 3 split by lightning, 4 a hollow hulk with shelves of fungus, 5 a drowned spruce pole, 6 a hand reaching up."""
    m = M()
    tips = []
    if v == 0:
        pts = stem(rng, 3.4, 0.05, 0.05, 0.06, 7)
        trunk(m, rng, pts, 0.62, 0.46, "bark_dead", DEAD, 13, 4, 0.16, 0.8, 7, 2.6, 0.7)
        for k in range(5):
            a = k * math.tau / 5 + rng.uniform(-0.3, 0.3)
            grow(m, rng, pts[-1] - UP * 0.25, flat(a, [1.5, 0.45, 0.8, 0.4, 0.9][k]).normalized(), 2.7, 0.25, 3, "bark_dead", DEAD, tips, (0.45, 1.0), 0.16, 0.24, (2, 2), 0.68, 5)
        twigged(m, rng, tips, (0.7, 1.1), 0.35)
    elif v == 1:
        pts = stem(rng, 4.2, 0.0, 0.32, 0.05, 8)
        trunk(m, rng, pts, 0.36, 0.24, "bark_dead", "#7c766e", 10, 3, 0.14, 0.8, 5, 2.6, 0.6)
        for k in range(5):
            p, d = point_on(pts, 0.6 + 0.1 * k)
            grow(m, rng, p, (X * 1.0 + UP * rng.uniform(0.25, 1.0) + Y * rng.uniform(-0.8, 0.8)).normalized(), 2.0, 0.13, 3, "bark_dead", "#7c766e", tips, (0.3, 0.7), 0.02, 0.17, (2, 2), 0.7, 4)
        twigged(m, rng, tips, (0.7, 1.0), 0.5)
    elif v == 2:
        char = lambda f, th, co: mixc(C("#1e1a18"), C(DEAD), smooth01(0.4 + 1.6 * abs(co.x) - 0.35 * co.z + noise.noise(co * 1.7) * 0.8))  # noqa: E731
        for s in (-1, 1):
            hh = 5.4 if s > 0 else 3.9
            pts = [V((s * (0.2 + 0.13 * t * hh + (0.55 if s < 0 else 0.15) * t * t * hh * 0.5), 0.1 * s * t, hh * t - 0.35 * (1 - t))) for t in [i / 8 for i in range(9)]]
            tube(m, pts, taper(9, 0.42, 0.17), "bark_dead", sides=10, colfn=char, rfn=flute(rng, 3, 0.2, 0.8), cap1="broken", rng=rng)
            for k in range(3):
                p, d = point_on(pts, 0.55 + 0.17 * k)
                grow(m, rng, p, (X * s + flat(k * 2.2) * 0.6 + UP * 0.6).normalized(), 1.5, 0.11, 2, "bark_dead", DEAD, tips, wob=0.25)
        rooted(m, rng, 0.55, 7, 2.4, "bark_dead", DEAD)
        bp = [V((-1.5, -1.0, 0.1)), V((-2.6, -1.3, 0.14)), V((-3.7, -1.1, 0.1))]  # what the bolt threw down
        tube(m, bp, [0.16, 0.14, 0.09], "bark_dead", sides=7, colfn=char, cap0="broken", cap1="broken", rng=rng)
        for k in range(7):
            q = flat(rng.uniform(0, 6)) * rng.uniform(1.0, 1.9)
            log_between(m, rng, q + UP * 0.03, q + flat(rng.uniform(0, 6)) * rng.uniform(0.3, 0.7) + UP * 0.04, 0.035, segs=1, sides=4, col=char)
        twigged(m, rng, tips, (0.5, 0.8), 0.4)
    elif v == 3:
        axis = [V((0.13 * z, 0.04 * math.sin(z * 2), z)) for z in (-0.3, 0, 0.25, 0.55, 0.9, 1.3, 1.7, 2.05, 2.4, 2.9, 3.4)]
        fl = flute(rng, 5, 0.12, 1.0, 3)
        bc = bark_col(rng, DEAD, 0.9, MOSS, height=8)
        shell(m, rng, axis, lambda i, th, z: 0.72 * (1 - 0.055 * z) * fl(i, th), 18, "bark_dead", bc, lambda z: 0.42 * max(0.0, 1 - ((z - 1.35) / 0.9) ** 2) ** 0.5)
        rooted(m, rng, 0.75, 6, 2.2, "bark_dead", DEAD, a0=0.3)
        grow(m, rng, V((0.8, 0.1, 2.5)), V((1, 0.2, 0.5)).normalized(), 1.7, 0.2, 2, "bark_dead", DEAD, tips, wob=0.24)
        for k in range(9):
            a = -0.4 - 0.25 * (k % 3) + (2.6 if k > 5 else 0)
            z = 0.7 + 0.24 * k
            bracket(m, rng, V((0.13 * z, 0, z)) + flat(a) * 0.68, flat(a), rng.uniform(0.13, 0.26), rng.choice(["#5e5242", "#6c6350", "#4c463c"]))
        ivied(m, rng, axis[1:], 0.76, 22, 0.0, 0.9)
        twigged(m, rng, tips, (0.6, 0.9), 0.5)
    elif v == 4:
        pts = stem(rng, 11.0, 0.03, 0.03, 0.012, 11)
        trunk(m, rng, pts, 0.24, 0.025, "bark_dead", "#8c8880", 9, 3, 0.06, 0.8, 5, 2.6, 0.5, cap="broken")
        for k in range(58):
            f = 0.17 + 0.78 * k / 58
            p, d = point_on(pts, f)
            o = flat(k * 2.4 + rng.uniform(-0.3, 0.3))
            ln = (2.4 * (1 - f) + 0.4) * rng.uniform(0.35, 1.1)
            bp = [p + o * ln * t + UP * ln * (0.05 * t - 0.42 * t * t) for t in (0, 0.5, 1)]
            limb(m, rng, bp, 0.034, 0.008, "bark_dead", "#8c8880", 3)
            if ln > 0.7:
                twigged(m, rng, [(bp[1], (bp[2] - bp[1]).normalized())], (0.7, 1.1), 0.6)
            if k % 3 == 0:
                lichen(m, rng, bp[1], o, rng.uniform(0.6, 1.2), "ghost" if k % 2 else "sage")
    else:
        pts = [V((0.35 * math.sin(t * 5), 0.25 * math.cos(t * 5) - 0.25, 2.9 * t - 0.3 * (1 - t))) for t in [i / 9 for i in range(10)]]
        trunk(m, rng, pts, 0.46, 0.36, "bark_thorn", "#746c64", 12, 5, 0.2, 0.8, 7, 2.8, 0.7)
        for k in range(5):  # palm and five fingers
            a = [2.7, 1.7, 0.75, -0.25, -1.5][k]
            ln = [1.5, 2.6, 3.0, 2.7, 2.3][k]
            o = flat(a)
            b = pts[-1] - UP * 0.15
            f = [b, b + o * 0.5 + UP * 0.45, b + o * ln * 0.34 + UP * ln * 0.5, b + o * ln * 0.36 + UP * ln * 0.8, b + o * ln * 0.2 + UP * ln * 1.08]
            f = [p + rand_unit(rng) * 0.09 * (i > 0) for i, p in enumerate(f)]
            limb(m, rng, f, 0.21, 0.05, "bark_thorn", "#746c64", 8)
            for q in range(3):
                p, d = point_on(f, 0.45 + 0.25 * q)
                grow(m, rng, p, (d + rand_unit(rng) * 0.8).normalized(), 0.75, 0.05, 1, "bark_thorn", "#746c64", tips, wob=0.28, kids=(2, 3))
            grow(m, rng, f[-1], (f[-1] - f[-2]).normalized(), 0.7, 0.05, 1, "bark_thorn", "#746c64", tips, wob=0.25)
        twigged(m, rng, tips, (0.45, 0.7), 0.35)
    if v in (0, 2, 3, 5):
        footgrass(m, rng, 1.1, 7)
    return m


def gen_hangingtree(rng, v):
    """Landmark: the bare black oak where the Reeve's law was done. One great level bough, worn smooth where the ropes ran; the ropes were cut long ago. Somebody still brings candles."""
    m = M()
    tint = "#6e675f"
    pts = stem(rng, 4.6, 0.0, -0.1, 0.05, 10, sink=0.5)
    trunk(m, rng, pts, 0.95, 0.66, "bark_oak", tint, 18, 5, 0.17, 0.75, 9, 3.0, 0.7)
    tips = []
    for a, z, ln, r in ((2.5, 1.2, 3.3, 0.36), (0.9, 2.2, 3.5, 0.38), (-2.2, 1.5, 2.9, 0.3), (3.6, 0.55, 2.6, 0.24)):
        grow(m, rng, pts[-1] - UP * 0.35, flat(a, z).normalized(), ln, r, 4, "bark_oak", tint, tips, (0.45, 0.95), 0.12, 0.23, (2, 2), 0.7, 5)
    b = pts[-2]
    bough = [b, b + V((1.1, -0.35, 0.55)), b + V((2.3, -0.6, 0.62)), b + V((3.5, -0.75, 0.42)), b + V((4.7, -0.7, 0.5)), b + V((5.8, -0.9, 0.85)), b + V((6.8, -1.2, 1.5))]
    worn = [0.36, 0.52, 0.68]
    base = C(tint)
    tube(m, bough, [0.44, 0.36, 0.3, 0.26, 0.21, 0.15, 0.07], "bark_oak", sides=10, colfn=lambda f, th, co: mulc(base, 0.85 + 0.15 * f), rfn=flute(rng, 3, 0.1, 0.2))
    grow(m, rng, bough[-1], (bough[-1] - bough[-2]).normalized(), 1.3, 0.07, 2, "bark_oak", tint, tips, wob=0.25)
    for f in (0.3, 0.62, 0.8, 0.9):
        p, d = point_on(bough, f)
        grow(m, rng, p, (UP * 0.9 + Y * rng.uniform(-0.8, 0.8) + X * 0.5).normalized(), 1.5, 0.09, 2, "bark_oak", tint, tips, wob=0.25)
    for k, f in enumerate(worn):
        p, d = point_on(bough, f)
        i = f * 6
        r = [0.44, 0.36, 0.3, 0.26, 0.21, 0.15, 0.07][int(i)] * 1.06
        s = d.orthogonal().normalized()
        n2 = d.cross(s)
        for j in range(3):  # three turns of the rope round the bough
            c = p + d * (j - 1) * 0.05
            tube(m, [c + (s * math.cos(q * math.tau / 10) + n2 * math.sin(q * math.tau / 10)) * (r + 0.015) for q in range(11)], [0.024] * 11, "detail", sides=4, colfn=plain("#6c6048"))
        ln = [1.3, 0.55, 2.0][k]
        e = p + V((0.05 * ln, -0.03, -r - ln))
        rp = [p - UP * r, p.lerp(e, 0.5) + V((0.03, 0, -r * 0.5)), e]
        tube(m, rp, [0.022, 0.022, 0.024], "detail", sides=5, colfn=plain("#7c7058"))
        for q in range(5):
            tube(m, [e, e + (rand_unit(rng) * 0.5 - UP).normalized() * 0.13], [0.009, 0.003], "detail", sides=3, colfn=plain("#8c8068"))
    twigged(m, rng, tips, (0.8, 1.3), 0.45)
    for k in range(4):
        p, d = point_on(bough, 0.2 + 0.2 * k)
        lichen(m, rng, p - UP * 0.15, flat(rng.uniform(0, 6)), rng.uniform(0.7, 1.2))
    for k in range(6):  # what people still bring
        q = flat(-1.0 + 0.3 * k + rng.uniform(-0.08, 0.08)) * rng.uniform(1.6, 2.1)
        stub_candle(m, rng, q, rng.uniform(0.06, 0.2), k == 3)
    for k, c in enumerate(("#6e3a34", "#8c8470", "#6c7480")):
        p, d = point_on(pts, 0.4 + 0.04 * k)
        ribbon(m, rng, p + flat(-0.9 + 0.35 * k) * 0.95, 0.7, 0.08, c, 0.9)
    boulder(m, rng, (0.55, 0.5, 0.42), bough[4].xy.to_3d() + V((0.75, -0.2, 0)), 0.8, 2, cuts=5, tint=STONE)  # the stone they stood on
    footgrass(m, rng, 1.8, 10)
    return m


def gen_hollowtree(rng, v):
    """1 a squat old oak one can step into, half of it still alive; 2 a tall leaning chimney of a tree, split from the ground up."""
    m = M()
    if v == 0:
        axis = [V((0.05 * z, 0.05 * z, z)) for z in (-0.35, 0, 0.25, 0.55, 0.9, 1.25, 1.6, 1.9, 2.15, 2.5, 2.9, 3.3)]
        r0, top, half = 1.2, 2.1, 0.62
        R = lambda i, th, z: r0 * (1 - 0.05 * z) * fl(i, th)  # noqa: E731
        mouth = lambda z: half * max(0.0, 1 - (max(z, 0) / top) ** 2.6)  # noqa: E731
    else:
        axis = [V((0.02 + 0.13 * z + 0.02 * z * z, 0.05 * math.sin(z), z)) for z in (-0.35, 0, 0.3, 0.6, 1.0, 1.4, 1.85, 2.3, 2.75, 3.2, 3.6, 4.1, 4.7, 5.4)]
        r0, top, half = 0.86, 3.6, 0.5
        R = lambda i, th, z: r0 * (1 - 0.07 * z) * fl(i, th)  # noqa: E731
        mouth = lambda z: half * max(0.0, 1 - max(z, 0) / top) ** 0.7 * (1 + 0.25 * math.sin(z * 4))  # noqa: E731
    fl = flute(rng, 6, 0.09, 0.45, 3, 0.12)
    tint = "#7a7066" if v == 0 else "#807a72"
    bc = bark_col(rng, tint, 0.9, MOSS, height=9)
    shell(m, rng, axis, R, 24, "bark_oak", bc, mouth, 0.17)
    for k in range(7):  # roots, none before the door
        a = -math.pi / 2 + 0.95 + (math.tau - 1.9) * k / 6
        ln = r0 * rng.uniform(1.2, 1.9)
        q = [flat(a + 0.3 * t * t * rng.uniform(-1, 1)) * (r0 * 0.75 + ln * t) + UP * (r0 * 0.75 * (1 - t) ** 2.4 + 0.1 * (1 - t) - 0.13 * t * t) for t in (0, 0.2, 0.42, 0.7, 1)]
        tube(m, q, [r0 * x for x in (0.3, 0.27, 0.2, 0.13, 0.05)], "bark_oak", sides=6, colfn=bc)
    t = tones(rng, "deep", "gloom")
    tips = []
    if v == 0:
        lobes = [(V((2.6, 0.9, 4.1)), 1.5, 1.0), (V((1.2, 1.9, 5.1)), 1.6, 1.1), (V((-0.4, 1.4, 5.9)), 1.35, 0.95), (V((3.6, -0.6, 4.9)), 1.15, 0.8), (V((1.4, 0.2, 6.1)), 1.2, 0.8)]
        for c, r, rz in lobes:
            a = math.atan2(c.y, c.x)
            s = axis[-2] + flat(a) * r0 * 0.68 - UP * 0.5
            bp = limb(m, rng, crook(rng, s, c, 6, 0.06, start=UP + flat(a) * 0.5), 0.27, 0.08, "bark_oak", tint, 8)
            for q in range(4):
                p, d = point_on(bp, rng.uniform(0.55, 0.95))
                limb(m, rng, crook(rng, p, c + flat(q * 1.57) * r * 0.8 + UP * rz * 0.3, 4, 0.08, start=d), 0.07, 0.015, "bark_oak", tint, 4)
        leafmass(m, rng, lobes, "broadleaf", t, (0.95, 1.35), 1.8)
        grow(m, rng, axis[-1] + V((-0.75, -0.2, -0.3)), V((-0.9, -0.2, 0.8)).normalized(), 1.9, 0.24, 2, "bark_dead", DEAD, tips, wob=0.24)
        for k in range(4):  # somebody sat here
            stub_candle(m, rng, V((0.35 - 0.24 * k, 0.45 + 0.08 * (k % 2), 0.03)), 0.08 + 0.05 * (k % 3), k == 1)
        for k in range(7):
            tuft(m, rng, V((rng.uniform(-0.6, 0.6), rng.uniform(-0.4, 0.5), 0)), 0.22, 1, "grass_short", "dead", 1.6, 0.5)
    else:
        for k in range(4):
            a = [0.3, 2.0, 3.6, 5.0][k]
            grow(m, rng, axis[-1] + flat(a) * 0.45 - UP * 0.3, flat(a, 1.1).normalized(), [2.0, 1.4, 1.0, 1.5][k], 0.15, 2, "bark_dead", DEAD, tips, wob=0.25)
        c = axis[-1] + V((2.0, 0.5, 1.5))
        limb(m, rng, crook(rng, axis[-1] + V((0.4, 0.1, -0.4)), c, 5, 0.06, start=V((0.7, 0.1, 1))), 0.15, 0.04, "bark_oak", tint, 7)
        leafmass(m, rng, [(c, 1.0, 0.7), (c + V((0.8, -0.7, -0.4)), 0.7, 0.5)], "broadleaf", t, (0.8, 1.15), 1.7)
        ivied(m, rng, axis[1:], r0 * 0.95, 50, 0.0, 0.85, (0.5, 0.85))
        for k in range(8):
            z = 0.5 + 0.35 * k
            a = -math.pi / 2 + (-1) ** k * (mouth(z) + 0.5)
            i = next(i for i, p in enumerate(axis) if p.z >= z)
            bracket(m, rng, V((0.02 + 0.13 * z + 0.02 * z * z, 0, z)) + flat(a) * R(i, a, z) * 0.95, flat(a), rng.uniform(0.12, 0.24), rng.choice(["#5e5242", "#6c6350"]))
    twigged(m, rng, tips, (0.6, 1.0), 0.5)
    footgrass(m, rng, r0 * 1.6, 8)
    return m


def gen_facetree(rng, v):
    """Two knots, a broken limb and a crack. One sees it only the second time one passes. 1 a sad old oak, 2 a dead one that sleeps."""
    m = M()
    r0 = [0.72, 0.6][v]
    zs = [-0.35, 0, 0.25, 0.5, 0.75, 0.95] + [1.03 + 0.06 * i for i in range(20)] + [2.3, 2.6, 2.95, 3.3, 3.5, 3.68, 3.76]
    axis = [V((0.05 * math.sin(z * 1.4) + (0.0 if v == 0 else -0.06 * z), 0.03 * z, z)) for z in zs]
    fl = flute(rng, 5, 0.07, 0.7, 3, 0.03)
    ez, mz = 1.86, 1.3
    ex = [0.215, 0.18][v]

    def feat(th, z):
        """(relief, darkness) of the face; x along the bark, tilted a little: it grew, nobody carved it"""
        x = ((th + math.pi / 2 + math.pi) % math.tau - math.pi) * r0
        x, z = (x + 0.1 * (z - 1.6)) / 1.75, 1.6 + (z - 1.68 - 0.06 * x) / 1.75
        d, k = 0.0, 0.0
        for s in (-1, 1):
            q = ((x - s * ex) / (0.105 if s < 0 else 0.092)) ** 2 + ((z - ez - 0.03 * s - s * 0.25 * (x - s * ex)) / ((0.075 if s < 0 else 0.062) if v == 0 else 0.03)) ** 2
            d += -0.13 * math.exp(-q * 1.1) + 0.05 * math.exp(-(math.sqrt(q) - 1.75) ** 2 * 3.0)
            k = max(k, math.exp(-q * 0.8))
            d += 0.055 * math.exp(-((x - s * ex) / 0.13) ** 2 - ((z - ez - 0.15 + s * (x - s * ex) * 0.35) / 0.045) ** 2)  # brow, sad: low outside
        curve_ = mz - (0.55 if v == 0 else 0.2) * x * x * 4 + 0.02 * math.sin(x * 21)
        q = ((z - curve_) / 0.034) ** 2 + (x / 0.25) ** 6
        d += -0.085 * math.exp(-q) + 0.035 * math.exp(-((z - curve_ + 0.09) / 0.045) ** 2 - (x / 0.18) ** 2)
        k = max(k, 0.95 * math.exp(-q))
        d += 0.09 * math.exp(-(x / 0.055) ** 2) * smooth01((z - 1.45) / 0.12) * smooth01((ez + 0.06 - z) / 0.3)  # nose = the scar under a lost limb
        return d * 1.7, k
    bc = bark_col(rng, ["#7a7066", "#847e76"][v], 0.55, MOSS, height=8)

    def col(f, th, co):
        return mixc(bc(f, th, co), C("#100c0a"), 0.97 * feat(th, co.z)[1] ** 0.7)
    shell(m, rng, axis, lambda i, th, z: (r0 * (1 - 0.06 * z) * fl(i, th) + feat(th, z)[0]) * (1 if z < 3.4 else 0.84 if z < 3.6 else 0.5 if z < 3.7 else 0.08), 36, ["bark_oak", "bark_dead"][v], col, None, inner=False, focus=0.5)
    rooted(m, rng, r0, 7, 2.5, ["bark_oak", "bark_dead"][v], "#7a7066", a0=-0.9)
    axis = axis[:-3]
    tips = []
    if v == 0:
        h = 8.0
        lobes = ringlobes(rng, h, 5, (0.55, 0.68), (0.26, 0.38), (0.17, 0.2), 0.7, a0=0.4) + [(V((0.1, 0.5, 6.9)), 1.7, 1.15), (V((1.0, -0.2, 6.2)), 1.3, 0.9)]
        lobed(m, rng, axis[12:], r0, lobes, "bark_oak", "#7a7066", 0.07, 0.5, 4, (0.82, 1.0))
        leafmass(m, rng, lobes, "broadleaf", tones(rng, "gloom", "deep"), (1.0, 1.45), 1.8)
        for k in range(5):  # hair of lichen
            lichen(m, rng, axis[-2] + flat(-2.6 + 0.5 * k) * 0.68, flat(-2.6 + 0.5 * k), 0.8)
    else:
        for k in range(5):
            a = 0.6 + k * 1.25
            grow(m, rng, axis[-1] - UP * 0.35 + flat(a) * 0.1, flat(a, [1.3, 0.8, 1.6, 0.5, 1.0][k]).normalized(), 1.8, 0.21, 3 if k < 3 else 2, "bark_dead", "#847e76", tips, wob=0.25, kids=(2, 2))
        ivied(m, rng, [a + Y * 0.35 for a in axis[1:]], 0.45, 26, 0, 0.9)
        twigged(m, rng, tips, (0.6, 0.9), 0.4)
    footgrass(m, rng, r0 * 2, 8)
    return m


def gen_youngtree(rng, v):
    """Young trees: 1 an orchard whip still tied to its stake, 2 an oak bent by the wind, 3 two ash rods, 4 a small ragged spruce, 5 one that died at the top and began again below."""
    m = M()
    h = [3.0, 3.4, 4.2, 2.8, 3.2][v]
    if v == 3:
        pts = stem(rng, h, 0.03, 0.05, 0.015, 6)
        limb(m, rng, pts, 0.05, 0.01, "bark_pine", "#786c66", 6)
        t = tones(rng, "spruce_dark", "spruce")
        for k in range(38):
            f = 0.17 + 0.8 * k / 38
            p, _ = point_on(pts, f)
            o = flat(k * 2.4)
            s = (1.15 * (1 - f) + 0.3) * rng.uniform(0.75, 1.15)
            card(m, p, (o - UP * rng.uniform(-0.1, 0.3 * f)).normalized(), o.cross(UP) + UP * rng.uniform(-0.4, 0.4), s, s * 0.85, "spruce", mulc(t(), 0.6 + 0.4 * f), normal=o + UP * 0.6, segs=2, sag=V((0, 0, -0.2)))
        card(m, pts[-1] - UP * 0.45, UP, X, 0.65, 0.4, "spruce", t(), normal=UP, segs=1)
        return m
    for s in range(2 if v == 2 else 1):
        pts = stem(rng, h * (1 - 0.2 * s), 0.02, [0.02, 0.28, 0.05 + 0.1 * s, 0, 0.0][v], 0.03, 7, (0.18 * s, 0.1 * s, 0), 0.15)
        limb(m, rng, pts, [0.04, 0.055, 0.04, 0, 0.06][v], 0.012, ["bark_thorn", "bark_oak", "bark_oak", "", "bark_dead"][v], ["#8c8276", OAK, ASH, "", DEAD][v], 6)
        cell = ["broadleaf_round", "broadleaf", "cedar", "", "broadleaf_round"][v]
        t = tones(rng, *[("green", "olive"), ("deep", "hedge"), ("bush", "hedge"), (), ("deep", "sage")][v])
        lobes = []
        for k in range([8, 8, 6, 0, 5][v]):
            f = ([0.5, 0.45, 0.45, 0, 0.12][v]) + ([0.48, 0.52, 0.52, 0, 0.35][v]) * k / ([8, 8, 6, 0, 5][v] - 1)
            p, d = point_on(pts, min(0.99, f))
            r = h * [0.12, 0.115, 0.11, 0, 0.12][v] * rng.uniform(0.8, 1.25) * (1.3 - 0.55 * f)
            c = p + flat(k * 2.4 + v) * r * 0.85 + UP * r * 0.3
            limb(m, rng, curve(rng, p - UP * 0.1, c, 0.3, 3, 0.05, start=d), 0.018, 0.006, "bark_oak" if v != 0 else "bark_thorn", OAK, 4)
            lobes.append((c, r, r * 0.8))
        leafmass(m, rng, lobes, cell, t, (0.45, 0.65), 1.7, fringe=0.5)
    if v == 0:
        log_between(m, rng, V((-0.22, 0.02, -0.2)), V((-0.17, 0, 1.75)), 0.04, "bark_dead", segs=2, sides=6)
        p, _ = point_on(pts, 0.5)
        for z in (1.35, 1.42):
            tube(m, [V((-0.24, 0, z)), V((-0.1, -0.07, z + 0.02)), V((p.x + 0.05, -0.02, z)), V((-0.1, 0.07, z - 0.02)), V((-0.24, 0, z))], [0.014] * 5, "detail", sides=4, colfn=plain("#8c8068"))
        ribbon(m, rng, V((-0.12, -0.07, 1.4)), 0.35, 0.05, "#8c8470", 1.0)
    if v == 4:
        tips = []
        grow(m, rng, pts[-1], UP, 0.6, 0.02, 1, "bark_dead", DEAD, tips)
        for f in (0.6, 0.72, 0.84):
            p, d = point_on(pts, f)
            grow(m, rng, p, flat(f * 20, 0.7).normalized(), 0.6, 0.018, 1, "bark_dead", DEAD, tips)
        twigged(m, rng, tips, (0.4, 0.6), 0.8)
    footgrass(m, rng, 0.3, 3)
    return m


def gen_treeline(rng, v):
    """Far away, in the fog: a row of trees 20 m wide for the horizon. Cheap; not for looking at from near."""
    m = M()
    n = [10, 11, 9][v]
    for k in range(n):
        x = -10 + 20 * (k + 0.5) / n + rng.uniform(-0.6, 0.6)
        y = rng.uniform(-1.6, 1.6)
        spr = [k in (2, 3, 8), k % 3 != 0, k == 5][v]
        h = rng.uniform(8, 13) * (1.15 if spr else 0.9)
        b = V((x, y, -0.3))
        dark = rng.uniform(0.62, 0.85)
        tube(m, [b, b + UP * h * (0.9 if spr else 0.6) + X * rng.uniform(-0.4, 0.8)], [h * 0.02, h * 0.003 if spr else h * 0.009], "bark_oak", sides=4, colfn=plain("#5c544c"))
        a0 = rng.uniform(0, 3)
        if spr:
            for i in range(20):
                f = 0.16 + 0.78 * i / 20
                o = flat(a0 + i * 2.4)
                s = h * (0.3 * (1 - f) + 0.1)
                card(m, b + UP * h * f, (o - UP * 0.35).normalized(), o.cross(UP) + UP * rng.uniform(-0.9, 0.9), s, s * 1.5, "spruce", mulc(leafc("spruce_dark", rng), dark), normal=o + UP * 0.4, segs=1)
            for i in range(2):
                card(m, b + UP * h * 0.72, UP, flat(a0 + i * 1.57), h * 0.32, h * 0.16, "fir", mulc(leafc("spruce_dark", rng), dark), normal=UP + flat(a0), segs=1)
        elif v == 2 and k in (3, 7):  # a bare one
            for i in range(5):
                card(m, b + UP * h * 0.42, (UP + flat(a0 + i * 1.3) * 0.5).normalized(), flat(a0 + i * 1.3 + 1.57), h * 0.55, h * 0.5, "twigs", leafc("dead_dark", rng), normal=UP, segs=1)
        else:
            c, r = b + UP * h * 0.66, h * rng.uniform(0.26, 0.34)
            for i in range(17):
                q = rand_unit(rng)
                q.z = q.z * 0.8 + 0.1
                s = r * rng.uniform(0.85, 1.2)
                p = c + V((q.x * r, q.y * r * 0.8, q.z * r)) * 0.75
                card(m, p - q * s * 0.4, (q + UP * 0.3 + rand_unit(rng) * 0.4).normalized(), rand_unit(rng), s, s, "broadleaf", mulc(leafc("gloom" if i % 2 else "deep", rng), dark * (0.75 + 0.3 * q.z)), normal=q + UP * 0.4, segs=1, face=q + Y * rng.choice([-1, 1]) * 0.6)
    return m


# ================================================================ bushes and hedges

def canes(m, rng, n, r, h, th=0.02, at=(0, 0, 0), bark="bark_thorn", tint=THORN, arch=0.5, a0=None):
    """Arching stems out of one stool. -> their paths"""
    out = []
    a0 = rng.uniform(0, 6) if a0 is None else a0
    for k in range(n):
        o = flat(a0 + k * 2.4 + rng.uniform(-0.3, 0.3))
        hh, rr = h * rng.uniform(0.7, 1.1), r * rng.uniform(0.5, 1.1)
        b = V(at) + o * r * 0.12
        pts = [b + o * rr * t ** 1.3 + UP * (hh * (1 + arch * 0.6) * t - hh * arch * 1.1 * t ** 2.6 - 0.1 * (1 - t)) + rand_unit(rng) * h * 0.035 * (0 < t < 1) for t in (0, 0.25, 0.5, 0.75, 1)]
        limb(m, rng, pts, th, th * 0.25, bark, tint, 4)
        out.append(pts)
    return out


def thorns(m, rng, paths, n, ln=0.08, tint="#5c5048"):
    for _ in range(n):
        p, d = point_on(rng.choice(paths), rng.uniform(0.1, 0.95))
        o = d.cross(rand_unit(rng)).normalized()
        tube(m, [p, p + (o + d * 0.4).normalized() * ln], [0.012, 0.001], "bark_thorn", sides=3, colfn=plain(tint))


def gen_thornbush(rng, v):
    """Thorn scrub. 1 a dense cushion, 2 a black leafless tangle, 3 low and creeping, 4 tall with sloes, 5 half dead."""
    m = M()
    r, h = [(1.0, 1.4), (1.3, 1.3), (1.5, 0.8), (1.1, 2.3), (1.2, 1.5)][v]
    bare = v == 1
    pp = canes(m, rng, [9, 17, 12, 9, 13][v], r, h, [0.03, 0.035, 0.025, 0.045, 0.03][v], tint="#5c534c" if bare else THORN, arch=[0.4, 0.95, 0.9, 0.25, 0.6][v])
    thorns(m, rng, pp, 70 if bare else 24, 0.13 if bare else 0.08)
    if bare:
        for k in range(26):
            p, d = point_on(rng.choice(pp), rng.uniform(0.3, 1.0))
            s = rng.uniform(0.45, 0.75)
            card(m, p, (d + rand_unit(rng) * 0.8).normalized(), rand_unit(rng), s, s, "deadtwig", leafc("dead_dark", rng), normal=UP, segs=1)
        for k in range(9):
            p, d = point_on(rng.choice(pp), rng.uniform(0.2, 0.7))
            card(m, p, rand_unit(rng), rand_unit(rng), 0.4, 0.4, "hawthorn", mulc(leafc("thorn", rng), 0.7), normal=UP, segs=1)
        return m
    n = [5, 0, 7, 6, 4][v]
    lobes = [(flat(k * 2.4 + 0.6) * r * (0.5 if k else 0) + UP * h * ([0.55, 0, 0.45, 0.35 + 0.1 * k, 0.55][v] * (1 if k else 1.15)), r * rng.uniform(0.45, 0.6), h * [0.4, 0, 0.42, 0.24, 0.36][v]) for k in range(n)]
    if v == 4:
        lobes = [l for l in lobes if l[0].x > -0.2]
        for k in range(16):
            p, d = point_on(rng.choice(pp), rng.uniform(0.5, 1.0))
            card(m, p, (d + UP * 0.4 + rand_unit(rng) * 0.6).normalized(), rand_unit(rng), 0.6, 0.6, "deadtwig", leafc("dead", rng), normal=UP, segs=1)
    leafmass(m, rng, lobes, "hawthorn", tones(rng, *[("hedge", "deep"), (), ("thorn", "deep"), ("deep", "gloom"), ("thorn", "sage")][v]), (0.4, 0.62), 1.8, fringe=0.55, under=0.38)
    if v == 3:
        for _ in range(34):
            c, rr, rz = rng.choice(lobes)
            q = rand_unit(rng)
            ball(m, c + V((q.x * rr, q.y * rr, q.z * rz)), 0.026, C("#39405a"), "gloss_horn", sub=0)
    return m


def gen_elderbush(rng, v):
    """Elder by the wall of every farm, a witch's tree: hollow crooked stems, flat heads. 1 pale in flower, 2 dark in berry, 3 old and split."""
    m = M()
    h = [2.7, 3.2, 3.6][v]
    pp = canes(m, rng, [7, 6, 5][v], h * 0.45, h * 0.95, [0.05, 0.06, 0.09][v], bark="bark_oak", tint="#8c8474", arch=0.35)
    lobes = []
    for p in pp:
        r = h * rng.uniform(0.17, 0.22)
        lobes.append((p[-1] + UP * r * 0.1, r, r * 0.7))
        if v != 2:
            lobes.append((p[2] + flat(rng.uniform(0, 6)) * r * 0.6, r * 0.8, r * 0.6))
    if v == 2:
        tips = []
        for a in (0.5, 3.4):
            grow(m, rng, V((0, 0, 0.5)), flat(a, 1.6).normalized(), 1.3, 0.07, 2, "bark_dead", DEAD, tips)
        twigged(m, rng, tips, (0.5, 0.8), 0.7)
    leafmass(m, rng, lobes, "bushleaf", tones(rng, "bush", "hedge" if v != 1 else "deep"), (0.5, 0.75), 1.8, fringe=0.5)
    for k in range(12 if v == 1 else 20):
        c, r, rz = rng.choice(lobes)
        a = rng.uniform(0, 6.28)
        k_ = rng.uniform(0.1, 0.95)
        p = c + flat(a) * r * k_ + UP * rz * (1 - k_ * k_) ** 0.5 * 1.08
        up = (UP + flat(a) * k_ * 0.8).normalized()
        if v != 1:  # flower: a flat lace plate
            for j in range(2):
                card(m, p + up * 0.02 - flat(a + 1.5 * j) * 0.16, flat(a + 1.5 * j), up.cross(flat(a)), 0.32, 0.32, "clover", C("#c8ccb4", rng.uniform(0.85, 1.05)), normal=up, segs=1, face=up)
        else:
            for j in range(6):
                q = p + flat(j * 1.05) * rng.uniform(0.03, 0.09) - UP * (0.12 + 0.05 * rng.random())
                ball(m, q, 0.03, C("#2c2430"), "gloss_horn", sub=0)
    footgrass(m, rng, 0.5, 5)
    return m


def gen_holly(rng, v):
    """Dark, stiff and shining: 1 a narrow cone, 2 an old one, browsed bare below, with three heads."""
    m = M()
    t = tones(rng, "yew", "gloom", "deep")
    if v == 0:
        h = 3.8
        pts = stem(rng, h * 0.95, 0.02, 0.03, 0.02, 7)
        limb(m, rng, pts, 0.09, 0.02, "bark_thorn", "#8c8880", 7)
        lobes = [(point_on(pts, 0.14 + 0.84 * k / 8)[0] + flat(k * 2.4) * 0.38 * (1 - k / 9), 0.72 * (1 - k / 9) + 0.22, 0.46) for k in range(9)]
    else:
        h = 4.6
        lobes = []
        for s in range(3):
            o = flat(s * 2.1 + 0.4)
            pts = [o * (0.1 + 0.75 * t ** 1.3) + UP * (h * (0.92 - 0.12 * s) * t - 0.2 * (1 - t)) for t in [i / 7 for i in range(8)]]
            trunk(m, rng, pts, 0.12, 0.03, "bark_thorn", "#8c8880", 7, 3, 0.1, 0.5, 3, 2.2, 0.6)
            for k in range(5):
                f = k / 4
                p, _ = point_on(pts, 0.42 + 0.56 * f)
                lobes.append((p + flat(k * 2.4 + s) * 0.35 * (1 - f), 0.62 - 0.3 * f, 0.48))
    leafmass(m, rng, lobes, "bushleaf", t, (0.45, 0.68), 1.9, fringe=0.5, under=0.36, fill=0.2)
    for _ in range(18):
        c, r, rz = rng.choice(lobes)
        q = rand_unit(rng)
        p = c + V((q.x * r, q.y * r, abs(q.z) * rz)) * 0.98
        for j in range(3):
            ball(m, p + rand_unit(rng) * 0.05, 0.026, C("#7c2c28"), "gloss_horn", sub=0)
    footgrass(m, rng, 0.4, 4)
    return m


def gen_dogrose(rng, v):
    """Wild rose: a fountain of long arching canes. 1 pale flowers, 2 dull hips, 3 it has pulled an old post down."""
    m = M()
    r, h = [(1.4, 1.5), (1.2, 1.8), (1.5, 1.7)][v]
    pp = canes(m, rng, [13, 11, 13][v], r, h, 0.022, tint="#74784f", arch=0.85)
    thorns(m, rng, pp, 26, 0.05)
    if v == 2:
        log_between(m, rng, V((-0.15, 0.1, -0.2)), V((0.45, 0.0, 1.9)), 0.085, "bark_dead", segs=3, sides=8)
        log_between(m, rng, V((0.25, 0.05, 1.35)), V((1.9, -0.35, 0.1)), 0.05, "bark_dead", segs=3, sides=6)
    t = tones(rng, "hedge", "bush" if v else "sage")
    for p in pp:
        for k in range(11):
            q, d = point_on(p, rng.uniform(0.15, 1.0))
            s = rng.uniform(0.32, 0.55)
            o = V((q.x, q.y, 0.25)).normalized()
            card(m, q - UP * 0.03, (d * 0.5 + rand_unit(rng) * 0.8 + UP * 0.2).normalized(), rand_unit(rng), s, s, "hawthorn" if k % 3 else "bushleaf", mulc(t(), 0.5 + 0.5 * smooth01(q.z / h)), normal=o + UP * 0.4, segs=1, face=facing(o, rng))
        for k in range([3, 5, 3][v]):
            q, d = point_on(p, rng.uniform(0.45, 1.0))
            o = (V((q.x, q.y, 0)).normalized() * 0.6 + UP + rand_unit(rng) * 0.3).normalized()
            if v != 1:
                petal_flower(m, rng, q + o * 0.09, o, 0.066, C(rng.choice(["#a89496", "#b4aca4", "#98808a"])), C("#a89868"), 5, 0.35)
            else:
                ball(m, q + rand_unit(rng) * 0.06, 0.028, C("#80382e"), "gloss_horn", 1.4, 0)
    footgrass(m, rng, 0.6, 5)
    return m


def hedge(m, rng, x0, x1, h, w=0.55, z0=0.0, y0=0.0, dens=1.6, tone=("hedge", "thorn", "deep"), wave=0.14, stems=True, ends=(False, False)):
    """A length of thorn hedge from x0 to x1 (both open to the next piece, or rounded off where ends says so)."""
    ln = x1 - x0
    n = max(2, round(ln / 0.62))
    lobes = []
    ph = rng.uniform(0, 6)
    for k in range(n):
        x = x0 + ln * (k + 0.5) / n + rng.uniform(-0.08, 0.08)
        hh = h * (1 + wave * math.sin(x * 2.1 + ph) + rng.uniform(-wave, wave) * 0.6)
        if (k == 0 and ends[0]) or (k == n - 1 and ends[1]):
            hh *= 0.72
        lobes.append((V((x, y0 + rng.uniform(-0.1, 0.1), z0 + hh * 0.36)), w * rng.uniform(0.95, 1.2), hh * 0.3))
        lobes.append((V((x + rng.uniform(-0.15, 0.15), y0 + rng.uniform(-0.12, 0.12), z0 + hh * 0.73)), w * rng.uniform(0.75, 1.0), hh * 0.27))
        if stems:
            a = V((x + 0.1, y0 + rng.uniform(-0.15, 0.15), z0 - 0.12))
            limb(m, rng, crook(rng, a, a + V((rng.uniform(-0.3, 0.5), rng.uniform(-0.25, 0.25), hh * 0.85)), 4, 0.1), 0.05, 0.015, "bark_thorn", THORN, 5)
    leafmass(m, rng, lobes, "hawthorn", tones(rng, *tone), (0.48, 0.74), dens, fringe=0.5, under=0.36, fill=0.1, low=-0.7)
    for k in range(int(ln * 1.3)):  # long shoots and dead wood standing out of it
        x = rng.uniform(x0, x1)
        s = rng.uniform(0.6, 0.95)
        dead = rng.random() < 0.55
        card(m, V((x, y0 + rng.uniform(-0.25, 0.25), z0 + h * rng.uniform(0.55, 0.8))), (UP + rand_unit(rng) * 0.45).normalized(), rand_unit(rng), s, s * 0.8, "deadtwig" if dead else "hawthorn", leafc("dead" if dead else tone[0], rng), normal=UP, segs=1)
    return lobes


def gen_hedgerow(rng, v):
    """A field hedge run wild, 4 m: gaps, thorn stems below, old stakes of the hedge-layer in it."""
    m = M()
    h = [1.5, 1.9, 1.3, 2.4, 1.7, 1.15][v % 6]
    gap = [None, None, (0.2, 1.1), None, (-1.0, -0.1), None][v % 6]
    if gap:
        hedge(m, rng, -2, gap[0], h, ends=(False, True))
        hedge(m, rng, gap[1], 2, h * 0.85, ends=(True, False))
        x = sum(gap) / 2
        limb(m, rng, crook(rng, V((x - 0.5, 0.1, 0.1)), V((x + 0.7, -0.1, 0.55)), 5, 0.08, start=X), 0.055, 0.02, "bark_thorn", THORN, 6)
    else:
        hedge(m, rng, -2, 2, h, [0.55, 0.6, 0, 0.62, 0, 0.5][v % 6], wave=[0.1, 0.16, 0, 0.22, 0, 0.12][v % 6])
    if v == 3:  # a tree has got away out of the hedge
        bp = limb(m, rng, crook(rng, V((0.7, 0, 0)), V((1.1, 0, 3.1)), 6, 0.05), 0.085, 0.03, "bark_thorn", THORN, 7)
        leafmass(m, rng, [(bp[-1], 0.8, 0.55), (bp[-1] + V((-0.6, 0.2, -0.5)), 0.6, 0.42)], "hawthorn", tones(rng, "hedge", "deep"), (0.5, 0.75), 1.8)
    if v % 2:
        for k in range(3):
            x = -1.5 + k * 1.4 + rng.uniform(-0.2, 0.2)
            log_between(m, rng, V((x, 0.05, -0.2)), V((x + rng.uniform(-0.25, 0.25), 0.05, h * rng.uniform(0.95, 1.25))), 0.045, mat="bark_dead", segs=2, sides=6)
    if v == 5:
        for k in range(2):  # laid pleachers
            log_between(m, rng, V((-1.9 + 1.7 * k, -0.42, 0.25)), V((0.0 + 1.7 * k, -0.45, 0.8)), 0.035, mat="bark_thorn", segs=3, sides=5)
    for x in range(-4, 5):
        for s in (-1, 1):
            tuft(m, rng, V((x * 0.48 + rng.uniform(-0.15, 0.15), s * rng.uniform(0.5, 0.68), 0)), rng.uniform(0.35, 0.6), 1, tone=rng.choice(["grass", "deep"]))
    return m


def bank(m, rng, ln, w, h, seg=18, prof=12, top=0.3):
    """A ridge of earth along X: bare soil and roots on the shaded face, grass over the rest."""
    sd = V((rng.uniform(0, 99), 0, 0))
    so, gr = C("#3c3026"), C("#33441f")
    ids, ps = [], []
    for i in range(seg + 1):
        x = -ln / 2 + ln * i / seg
        row, pr = [], []
        for j in range(prof + 1):
            y = -w / 2 + w * j / prof
            t = abs(y) / (w / 2)
            z = h * (1 - smooth01((t - top) / (1 - top))) * (1 + 0.25 * noise.noise(V((x * 0.8, y, 0)) + sd)) - 0.06 * (t > 0.98)
            p = V((x, y + 0.12 * noise.noise(V((x * 1.1, 5, 0)) + sd), z + 0.05 * noise.noise(V((x * 3, y * 3, 0)) + sd)))
            row.append(m.v(p)), pr.append(p)
        ids.append(row), ps.append(pr)

    def col(p):
        k = smooth01(0.72 + 1.5 * noise.noise(p * 1.5 + sd) + 0.5 * noise.noise(p * 5 + sd) - (0.65 if p.y < -0.1 and 0.12 < p.z < h * 0.85 else 0.0))
        return mulc(mixc(so, gr, k), (0.65 + 0.35 * min(1, max(0, p.z / h))) * (1 + 0.45 * noise.noise(p * 4 + sd)))
    for i in range(seg):
        for j in range(prof):
            q = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            m.face([ids[a][b] for a, b in q], [(ps[a][b].x / 1.5, (ps[a][b].y + ps[a][b].z) / 1.5) for a, b in q], [col(ps[a][b]) for a, b in q], "detail")
    return ps


def gen_hedgebank(rng, v):
    """The old boundary: a bank of earth faced with stones, thorns on its back, roots washed bare. 1 whole, 2 fallen in, a badger's hole, 3 stony, only stumps of the hedge left."""
    m = M()
    h = [0.85, 0.75, 0.9][v]
    bank(m, rng, 4.0, 2.3, h)
    for k in range([7, 5, 12][v]):
        x = -1.8 + 3.6 * (k + rng.uniform(0.2, 0.8)) / [7, 5, 12][v]
        s = rng.uniform(0.18, 0.32)
        lv = k % 2
        boulder(m, rng, (s * 1.3, s, s * 0.85), (x, -0.95 + 0.28 * lv, 0.0 + 0.3 * lv), 0.8, 2 if v != 2 else 1, cuts=4, tint=STONE)
    for k in range(6):  # roots over the washed-out face
        x = rng.uniform(-1.8, 1.8)
        limb(m, rng, [V((x, -0.3, h * 0.98)), V((x + 0.1, -0.62, h * 0.72)), V((x + rng.uniform(-0.3, 0.3), -0.85, h * 0.34)), V((x + rng.uniform(-0.5, 0.5), -1.08, -0.05))], 0.045, 0.012, "bark_thorn", THORN, 5)
    if v == 0:
        hedge(m, rng, -2, 2, 1.25, 0.5, h * 0.9)
    elif v == 1:
        hedge(m, rng, -2, -0.35, 1.2, 0.48, h * 0.85, ends=(False, True))
        hedge(m, rng, 1.1, 2, 1.0, 0.45, h * 0.85, ends=(True, False))
        ball(m, V((0.42, -0.72, 0.28)), 0.27, C("#17120e"), "detail", 0.8, 2)
        for k in range(11):
            a = math.pi * (k / 10)
            ball(m, V((0.42 + 0.34 * math.cos(a), -0.88, 0.2 + 0.3 * math.sin(a))), rng.uniform(0.07, 0.11), C("#6c5c4a"), "soil", 0.8, 1)
        for k in range(6):
            ball(m, V((0.42 + rng.uniform(-0.5, 0.5), -1.25 - rng.uniform(0, 0.35), 0.02)), rng.uniform(0.09, 0.18), C("#6c5c4a"), "soil", 0.5, 1)
    else:
        for k in range(4):
            x = -1.5 + k * 1.0 + rng.uniform(-0.2, 0.2)
            q = limb(m, rng, crook(rng, V((x, 0, h * 0.8)), V((x + rng.uniform(-0.1, 0.5), 0, h + rng.uniform(0.4, 0.9))), 4, 0.1), 0.085, 0.05, "bark_thorn", THORN, 7)
            for j in range(5):
                card(m, q[2 + j % 3], (UP + rand_unit(rng) * 0.8).normalized(), rand_unit(rng), 0.55, 0.55, "hawthorn" if j % 2 else "deadtwig", leafc("thorn" if j % 2 else "dead", rng), normal=UP, segs=1)
    for k in range(52):
        x, y = rng.uniform(-1.9, 1.9), rng.choice([rng.uniform(-1.0, -0.3), rng.uniform(0.2, 1.1), rng.uniform(-1.25, -1.0), rng.uniform(-0.35, 0.2)])
        z = h * (1 - smooth01((abs(y) / 1.15 - 0.3) / 0.7)) * 0.95
        tuft(m, rng, (x, y, z), rng.uniform(0.3, 0.55), 1, tone=rng.choice(["grass", "deep"]))
    return m


def gen_hedgegap(rng, v):
    """Where people went through. 1 the gate is gone, its post hangs in the thorns, a hurdle trodden into the mud; 2 closed in haste with poles and a thorn bough, sacking caught on it."""
    m = M()
    hedge(m, rng, -2, -0.85, [1.6, 1.8][v], ends=(False, True))
    hedge(m, rng, 0.85, 2, [1.8, 1.5][v], ends=(True, False))
    earth(m, (0, 0, 0), 0.95, seed=v * 7.0)
    for s in (-1, 1):
        ln = 0.1 if s < 0 else (0.42 if v == 0 else -0.05)
        log_between(m, rng, V((s * 0.78, 0, -0.25)), V((s * 0.78 + ln, 0.05, 1.35)), 0.09, "bark_dead", segs=3, sides=8, col=log_col(rng, "#a09a90", 0.5), caps=(None, "broken"))
    if v == 0:
        a = 0.5
        d, e = flat(a), flat(a + 1.57)
        o = V((0.05, -0.45, 0.05))
        for k in range(6):  # the hurdle lies on the ground
            b = o + d * (-0.62 + 0.25 * k)
            log_between(m, rng, b - e * 0.42 + UP * 0.02, b + e * rng.uniform(0.3, 0.5) + UP * rng.uniform(0.02, 0.07), 0.022, segs=1, sides=5, caps=(None, None))
        for k in range(5):
            b = o + e * (-0.32 + 0.16 * k)
            tube(m, [b + d * (-0.75 + 0.3 * j) + UP * (0.035 + 0.025 * (-1) ** (j + k)) for j in range(6)], [0.014] * 6, "bark_thorn", sides=4, colfn=plain("#8c8070"))
        tube(m, [V((0.86, -0.08, 1.05)), V((0.92, -0.14, 0.95)), V((0.95, -0.1, 0.55))], [0.014, 0.014, 0.01], "metal_rust", sides=5, colfn=plain("#6c4a3a"))  # the hinge
    else:
        for z0, z1 in ((0.45, 0.6), (0.95, 0.8)):
            log_between(m, rng, V((-0.95, -0.1, z0)), V((0.98, -0.12, z1)), 0.045, "bark_dead", segs=3, sides=7, caps=("broken", "broken"))
        bp = limb(m, rng, crook(rng, V((-0.9, -0.25, 0.1)), V((0.9, -0.3, 1.15)), 6, 0.08, start=X), 0.05, 0.015, "bark_thorn", THORN, 6)
        thorns(m, rng, [bp], 14, 0.09)
        for k in range(12):
            p, d = point_on(bp, rng.uniform(0.2, 1))
            card(m, p, (d + rand_unit(rng)).normalized(), rand_unit(rng), 0.6, 0.6, "deadtwig", leafc("dead", rng), normal=UP, segs=1)
        g = [[V((-0.35 + 0.13 * j, -0.17 - 0.03 * math.sin(j * 2 + i), 0.93 - 0.15 * i - (0.12 * (j % 2) if i == 4 else 0))) for j in range(5)] for i in range(5)]
        cloth(m, rng, g, "#6c675c", out=lambda c: -Y)
    for k in range(10):
        x = rng.choice([-1, 1]) * rng.uniform(0.9, 2.0)
        tuft(m, rng, (x, rng.choice([-1, 1]) * rng.uniform(0.5, 0.7), 0), rng.uniform(0.35, 0.6), 1)
    return m


# ================================================================ dead wood on the ground

def lying(m, rng, pts, r0, r1, bark="bark_oak", tint=OAK, moss=0.8, sides=11, ends=("flat", "broken"), hollow=(False, False), lobes=4):
    """A trunk on the ground, moss along its back. hollow = which end one can look into."""
    c, g = C(tint), C(MOSS, 1.1)
    sd = V((rng.uniform(0, 99), 0, 0))
    fl = flute(rng, lobes, 0.08, 0.0)
    n = len(pts) - 1

    def col(f, th, co):
        ax, _ = point_on(pts, min(0.999, f))
        up = (co.z - ax.z) / (r0 + (r1 - r0) * f)
        return mixc(mulc(c, 0.55 + 0.45 * smooth01(0.55 + 0.6 * up)), g, moss * smooth01(up * 1.5 - 0.1 + 1.1 * noise.noise(co * 1.3 + sd)))
    rings = tube(m, pts, taper(n + 1, r0, r1), bark, sides=sides, colfn=col, rfn=fl, cap0=None if hollow[0] else ends[0], cap1=None if hollow[1] else ends[1], rng=rng)
    for k, e in ((0, 0), (1, n)):
        if not hollow[k]:
            continue
        d = (pts[1] - pts[0]).normalized() if k == 0 else (pts[-2] - pts[-1]).normalized()
        r = r0 if k == 0 else r1
        o = [m.verts[x[0]] for x in rings[e][:sides]]
        a = [pts[e] + (p - pts[e]) * rng.uniform(0.66, 0.78) + d * rng.uniform(-0.05, 0.06) for p in o]
        b = [pts[e] + (p - pts[e]) * 0.55 + d * r * 2.6 for p in o]
        for x, y, c0, c1, mat in ((o, a, C("#6c655a"), C("#4c443a"), "bark_dead"), (a, b, C("#302822"), C("#080706"), "bark_dead")):
            for j in range(sides):
                q = [x[j], x[(j + 1) % sides], y[(j + 1) % sides], y[j]]
                cc = [c0, c0, c1, c1]
                if k == 1:
                    q, cc = q[::-1], cc[::-1]
                q, cc = q[::-1], cc[::-1]
                m.face([m.v(p) for p in q], [(j / 4, 0), (j / 4 + 0.25, 0), (j / 4 + 0.25, 0.3), (j / 4, 0.3)], cc, mat)
        q = [m.v(p) for p in b]
        m.face(q if k == 1 else q[::-1], [(0, 0)] * sides, [C("#080706")] * sides, "bark_dead")
    return col


def stub(m, rng, pts, f, a, ln, r, bark="bark_dead", tint=DEAD, tips=None):
    """A broken branch on a lying trunk; a = angle round it, 0 = up."""
    p, d = point_on(pts, f)
    s = d.cross(UP).normalized()
    o = (UP * math.cos(a) + s * math.sin(a) + d * 0.4).normalized()
    bp = path(p, o, ln, 4, rng, wobble=0.14)
    c = C(tint)
    tube(m, bp, taper(5, r, r * 0.45), bark, sides=6, colfn=lambda f_, th, co: mulc(c, 0.8 + 0.2 * f_), cap1="broken", rng=rng)
    if tips is not None:
        tips.append((bp[-1], (bp[-1] - bp[-2]).normalized()))
    return bp


def ferns(m, rng, at, s=0.5, n=6, tone="deep"):
    for k in range(n):
        o = flat(k * 2.4 + rng.uniform(-0.3, 0.3))
        ss = s * rng.uniform(0.75, 1.15)
        card(m, V(at) + o * 0.04, (o + UP * rng.uniform(0.6, 1.2)).normalized(), flat(k * 2.4 + 1.57), ss, ss * 0.6, "fern", mulc(leafc(tone, rng), 0.95), normal=UP * 0.8 + o * 0.3, segs=2, sag=-UP * 0.35)


def gen_fallentrunk(rng, v):
    """1 an old oak under its blanket of moss, seedlings on its back; 2 a hollow one, broken in two; 3 a long spruce caught on a stone; 4 a rotten one that has sunk into the ground."""
    m = M()
    if v == 0:
        pts = [V((-2.6 + 5.2 * t, 0.22 * math.sin(t * 3), 0.36 - 0.06 * t + 0.05 * math.sin(t * 7))) for t in [i / 8 for i in range(9)]]
        lying(m, rng, pts, 0.52, 0.36, moss=0.95, sides=13, hollow=(True, False))
        for f, a, ln, r in ((0.35, 0.7, 0.8, 0.13), (0.6, -0.8, 1.3, 0.15), (0.85, 0.3, 0.5, 0.1)):
            stub(m, rng, pts, f, a, ln, r)
        for k in range(5):
            p, _ = point_on(pts, 0.2 + 0.15 * k)
            ferns(m, rng, p + UP * 0.4, 0.4, 5) if k % 2 else leafmass(m, rng, [(p + UP * 0.85, 0.2, 0.22)], "broadleaf_round", tones(rng, "deep"), (0.3, 0.42), 1.2)
            if k % 2 == 0:
                limb(m, rng, [p + UP * 0.35, p + UP * 0.8], 0.012, 0.006, "bark_thorn", THORN, 3)
        for k in range(6):
            p, _ = point_on(pts, 0.15 + 0.12 * k)
            bracket(m, rng, p + V((0, -0.42, rng.uniform(-0.05, 0.12))), -Y, rng.uniform(0.09, 0.16), rng.choice(["#5e5242", "#6c6350"]))
    elif v == 1:
        a = [V((-2.7 + 2.9 * t, -0.1 + 0.15 * t, 0.42 + 0.03 * math.sin(t * 6))) for t in [i / 5 for i in range(6)]]
        lying(m, rng, a, 0.56, 0.48, "bark_oak", ASH, 0.75, 13, hollow=(True, True))
        b = [V((0.75 + 2.4 * t, 0.35 + 0.75 * t, 0.34 - 0.02 * t)) for t in [i / 5 for i in range(6)]]
        lying(m, rng, b, 0.46, 0.36, "bark_oak", ASH, 0.75, 12, hollow=(True, False))
        stub(m, rng, a, 0.4, 0.5, 0.7, 0.12)
        stub(m, rng, b, 0.6, -0.4, 1.0, 0.13)
        for k in range(12):  # what broke out between them
            q = V((rng.uniform(0.0, 0.9), rng.uniform(-0.5, 0.6), 0.03))
            log_between(m, rng, q, q + flat(rng.uniform(0, 6)) * rng.uniform(0.2, 0.55) + UP * 0.03, 0.035, segs=1, sides=4)
    elif v == 2:
        pts = [V((-3.4 + 7.2 * t, 0.3 * math.sin(t * 2.4), 0.22 + 0.62 * math.sin(min(1, t * 1.25) * 2.2) * t + 0.0)) for t in [i / 10 for i in range(11)]]
        lying(m, rng, pts, 0.27, 0.08, "bark_pine", "#786c66", 0.6, 9, ("flat", "broken"), lobes=3)
        boulder(m, rng, (0.7, 0.55, 0.5), (1.35, 0.25, -0.05), 0.8, 2, tint=STONE)
        tips = []
        for k in range(20):
            stub(m, rng, pts, 0.25 + 0.7 * k / 20, rng.uniform(-1.9, 1.9), rng.uniform(0.35, 1.2), 0.035, tips=tips)
        twigged(m, rng, tips, (0.5, 0.8), 0.6)
        for k in range(5):
            p, _ = point_on(pts, 0.35 + 0.12 * k)
            lichen(m, rng, p - UP * 0.05, flat(rng.uniform(0, 6)), 0.45)
    else:
        pts = [V((-2.1 + 4.2 * t, 0.18 * math.sin(t * 4), 0.13 - 0.1 * abs(t - 0.45))) for t in [i / 8 for i in range(9)]]
        lying(m, rng, pts, 0.42, 0.3, "bark_dead", "#7c6c5c", 1.0, 11, ("broken", "broken"))
        for k in range(9):
            p, _ = point_on(pts, 0.1 + 0.09 * k)
            q = p + V((0, rng.choice([-1, 1]) * 0.25, 0.22))
            FF.mushroom(m, rng, q, rng.uniform(0.07, 0.13), rng.uniform(0.04, 0.07), "#6c6050", 0.2, "#7c705c", "#8c8470") if k % 2 else ferns(m, rng, q, 0.42, 5)
        for k in range(8):
            q = V((rng.uniform(-2.2, 2.2), rng.choice([-1, 1]) * rng.uniform(0.45, 0.75), 0.02))
            log_between(m, rng, q, q + V((rng.uniform(-0.5, 0.5), rng.uniform(-0.1, 0.1), 0.02)), 0.04, segs=1, sides=5, col=lambda f, th, co: C("#6c5c4c"))
    for k in range(9):
        p, _ = point_on(pts if v != 1 else a + b, rng.uniform(0.05, 0.95))
        tuft(m, rng, V((p.x, p.y + rng.choice([-1, 1]) * 0.5, 0)), rng.uniform(0.3, 0.5), 1, tone=rng.choice(["grass", "deep"]))
    return m


def plate(m, rng, c, n_, r, thick=0.35, roots=13, col="#94866f"):
    """The torn-up disc of roots and earth of a fallen tree; n_ = which way its underside looks."""
    n_ = V(n_).normalized()
    s = n_.cross(UP).normalized()
    u = s.cross(n_).normalized()
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
    sd = V((rng.uniform(0, 99), 0, 0))
    for w in bm.verts:
        q = w.co * (1 + 0.35 * noise.noise(w.co * 2.1 + sd) + 0.12 * noise.noise(w.co * 6 + sd))
        w.co = V(c) + (s * q.x + u * q.y) * r * 0.86 + n_ * q.z * thick
    bm.normal_update()
    if (s.cross(u)).dot(n_) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    so = C(col)
    m.add_bm(bm, "soil", box_uv(1.1), lambda co, nn: mixc(mulc(so, 0.75 + 0.4 * noise.noise(co * 3 + sd)), C(MOSS), 0.65 * smooth01(nn.z * 1.6 - 0.5)))
    bm.free()
    for k in range(roots):
        a = k * math.tau / roots + rng.uniform(-0.2, 0.2)
        o = s * math.cos(a) + u * math.sin(a)
        ln = r * rng.uniform(0.75, 1.35)
        q = [V(c) + n_ * thick * 0.5 + o * r * 0.1, V(c) + n_ * thick * 1.05 + o * r * 0.5, V(c) + n_ * thick * 0.7 + o * r * 0.85, V(c) + n_ * rng.uniform(-0.1, 0.5) + o * (r * 0.8 + ln * 0.35) + rand_unit(rng) * 0.12, V(c) + n_ * rng.uniform(-0.3, 0.7) + o * (r * 0.75 + ln * 0.65) + rand_unit(rng) * 0.2]
        for p in q:
            p.z = max(p.z, 0.02)
        rr = r * rng.uniform(0.045, 0.085)
        limb(m, rng, q, rr, rr * 0.15, "bark_oak", "#8c7c6a", 6)
        if k % 2:
            p, d = point_on(q, 0.6)
            limb(m, rng, path(p, rotate_towards(d, None, 0.8, rng), ln * 0.45, 3, rng, 0.25), rr * 0.4, 0.004, "bark_oak", "#8c7c6a", 4)
    for k in range(5):  # stones it took along
        a = rng.uniform(0, 6.28)
        p = V(c) + (s * math.cos(a) + u * math.sin(a)) * r * rng.uniform(0.3, 0.75) + n_ * thick * 0.8
        boulder(m, rng, (0.17, 0.14, 0.13), p - UP * 0.08, 0.1, 1, cuts=4, tint=STONE)


def gen_rootplate(rng, v):
    """A tree the storm turned over: the plate of its roots stands taller than a man, the pit before it. 1 with its broken trunk, 2 sawn off, sprung half back, a hollow under it."""
    m = M()
    r = [1.55, 1.35][v]
    n_ = [V((-1, -0.25, 0.12)), V((-0.7, -0.6, 0.75))][v]
    c = V((0, 0, [1.25, 1.0][v]))
    plate(m, rng, c, n_, r, 0.38, [14, 12][v])
    d = -n_.normalized()
    a = c + d * 0.15
    if v == 0:
        pts = [a, a + d * 0.9 - UP * 0.12, a + d * 2.0 - UP * 0.45, a + d * 3.2 - UP * 0.72, a + d * 4.3 - UP * 0.88]
        lying(m, rng, pts, 0.47, 0.3, "bark_oak", OAK, 0.8, 12)
        tips = []
        for f, an in ((0.6, 0.6), (0.75, -0.9), (0.9, 0.2)):
            stub(m, rng, pts, f, an, rng.uniform(0.7, 1.4), 0.11, "bark_oak", OAK, tips)
        twigged(m, rng, tips, (0.6, 0.9), 0.7)
        ivied(m, rng, pts, 0.42, 14, 0.1, 0.8)
    else:
        tube(m, [a, a + d * 0.55, a + d * 0.95], [0.52, 0.42, 0.4], "bark_oak", sides=12, colfn=bark_col(rng, OAK, 0.8, MOSS, height=5), rfn=flute(rng, 4, 0.12, 0.2, 2), cap1="flat")
    o = V((n_.x, n_.y, 0)).normalized()
    earth(m, o * (0.95 if v == 0 else 0.75), 1.15, "#54483c", 3.0 + v)
    for k in range(11):
        q = o * rng.uniform(0.5, 1.9) + flat(rng.uniform(0, 6)) * rng.uniform(0.5, 1.1)
        ball(m, V((q.x, q.y, 0.0)), rng.uniform(0.07, 0.17), C("#8c7c66"), "soil", 0.6, 1)
    for k in range(6):
        ferns(m, rng, V((0.3 * d.x, 0.3 * d.y, 0)) + flat(rng.uniform(-1.4, 1.4) + math.atan2(d.y, d.x)) * rng.uniform(0.7, 1.1), 0.5, 4)
    return m


def gen_cutstump(rng, v):
    """1 a great oak felled with care, the notch still to be seen; 2 it sprouts again; 3 a rusted wedge left in it; 4 rotten, hollow, a garden of moss."""
    m = M()
    r, h = [(0.62, 0.55), (0.4, 0.5), (0.45, 0.75), (0.55, 0.42)][v]
    pts = [V((0.02 * z, 0, z)) for z in ((-0.25, 0, h * 0.3, h * 0.65, h) if v != 3 else (-0.25, 0, h * 0.5))]
    bark, tint = [("bark_oak", OAK), ("bark_oak", ASH), ("bark_pine", "#786c66"), ("bark_dead", "#7c6c5c")][v]
    if v == 3:
        fl = flute(rng, 5, 0.12, 0.6, 2)
        shell(m, rng, pts, lambda i, th, z: r * fl(i, th), 16, bark, bark_col(rng, tint, 1.0, MOSS, height=3), None, 0.35)
        disc(m, (0, 0, 0.12), r * 0.75, C("#3a3026"), seed=4.0)
        for k in range(4):
            FF.mushroom(m, rng, flat(k * 1.7) * r * rng.uniform(0.2, 1.3) + UP * (0.1 if k % 2 else 0), 0.12, 0.06, "#6c6050", 0.2, "#7c705c", "#8c8470")
        ferns(m, rng, V((0.1, 0.1, 0.12)), 0.5, 7)
        ferns(m, rng, V((-0.6, -0.35, 0)), 0.45, 5)
    else:
        tube(m, pts, taper(5, r * 1.12, r), bark, sides=14, colfn=bark_col(rng, tint, 0.85, MOSS, height=4), rfn=flute(rng, 5, 0.1, 0.5, 3), cap1="flat", rng=rng)
    rooted(m, rng, r, 6, 2.0, bark, tint, rise=0.5)
    if v == 0:  # the hinge: a torn ridge across the cut
        for k in range(9):
            x = -r * 0.75 + r * 1.5 * k / 8
            q = V((x + 0.01, 0.12 + 0.03 * math.sin(k * 2), h))
            tube(m, [q - UP * 0.03, q + UP * rng.uniform(0.06, 0.2)], [0.055, 0.01], "bark_dead", sides=4, colfn=plain("#8c8272"))
        for k in range(3):
            bracket(m, rng, flat(-1.9 + 0.45 * k) * r * 1.02 + UP * (0.2 + 0.08 * k), flat(-1.9 + 0.45 * k), 0.13)
    elif v == 1:
        lobes = []
        for k in range(9):
            o = flat(k * 2.4)
            b = o * r * 0.9 + UP * h * rng.uniform(0.4, 0.95)
            e = b + o * rng.uniform(0.15, 0.45) + UP * rng.uniform(0.7, 1.4)
            limb(m, rng, curve(rng, b, e, 0.4, 4, 0.04, start=o + UP), 0.022, 0.008, "bark_oak", ASH, 4)
            lobes.append((e - UP * 0.15, 0.26, 0.36))
        leafmass(m, rng, lobes, "cedar", tones(rng, "bush", "hedge"), (0.4, 0.6), 1.7, fringe=0.6)
    elif v == 2:
        place(m, _bm_wedge(), "metal_rust", V((0.08, -0.05, h + 0.05)), (0, 0.12, 0.5), C("#6c4a3a"))
        for k in range(8):  # chips long gone grey
            q = flat(rng.uniform(0, 6.28)) * rng.uniform(0.65, 1.2)
            log_between(m, rng, q + UP * 0.02, q + flat(rng.uniform(0, 6)) * 0.16 + UP * 0.03, 0.022, segs=1, sides=4, col=lambda f, th, co: C("#8c8474"))
        tube(m, [V((-0.15, 0.2, h)), V((-0.2, 0.24, h + 0.35))], [0.07, 0.015], "bark_dead", sides=5, colfn=plain("#8c8272"))
    footgrass(m, rng, r * 1.7, 7)
    return m


def _bm_wedge():
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for w in bm.verts:
        k = 1.0 if w.co.z > 0 else 0.25
        w.co = V((w.co.x * 0.05 * k, w.co.y * 0.07, w.co.z * 0.17))
    return bm


def gen_brushpile(rng, v):
    """1 a heap of cut branches never burnt; 2 hedge trimmings, still green on one side, a long wall; 3 faggots tied for the oven and left."""
    m = M()
    if v < 2:
        for k in range([44, 40][v]):
            a = rng.uniform(0, 6.28)
            lv = k / 44
            if v == 0:
                c = flat(rng.uniform(0, 6)) * rng.uniform(0, 0.75) * (1 - lv * 0.8) + UP * (0.08 + 0.95 * lv)
                d = flat(a, rng.uniform(-0.12, 0.12))
                ln = rng.uniform(0.6, 1.25) * (1 - 0.35 * lv)
            else:
                c = V((rng.uniform(-1.5, 1.5), rng.uniform(-0.45, 0.45) * (1 - lv * 0.8), 0.07 + 0.72 * lv))
                d = V((rng.uniform(-0.45, 0.45), rng.choice([-1, 1]), rng.uniform(-0.3, 0.2)))
                ln = rng.uniform(0.6, 1.0)
            d = d.normalized()
            p, q = c - d * ln, c + d * ln
            p.z, q.z = max(p.z, 0.03), max(q.z, 0.03)
            r = rng.uniform(0.018, 0.055)
            limb(m, rng, [p, c + rand_unit(rng) * 0.08, q], r, r * 0.4, rng.choice(["bark_thorn", "bark_dead"]), rng.choice([THORN, DEAD, "#6c6258"]), 5)
        for k in range(46):
            q = rand_unit(rng)
            q.z = abs(q.z)
            p = V((q.x * 1.05, q.y * 1.05, q.z * 0.95)) if v == 0 else V((rng.uniform(-1.7, 1.7), q.y * 0.75, q.z * 0.78))
            s = rng.uniform(0.6, 1.0)
            green = v == 1 and p.x > 0.1 and k % 4
            card(m, p * 0.8, (V((q.x, q.y, 0.1)) + rand_unit(rng) * 0.7).normalized(), rand_unit(rng), s, s, "hawthorn" if green else "deadtwig", mulc(leafc("thorn" if green else rng.choice(["dead", "dead_dark"]), rng), 0.55 + 0.45 * q.z), normal=q + UP * 0.4, segs=1, face=facing(q, rng))
    else:
        spots = [(-0.55, 0, 0.17, 0.0), (0.0, 0.05, 0.17, 0.06), (0.52, -0.03, 0.17, -0.05), (-0.28, 0, 0.45, 0.03), (0.27, 0.06, 0.45, -0.04), (0.02, 0, 0.72, 0.1), (1.15, -0.5, 0.17, 0.9)]
        for x, y, z, yaw in spots:
            d = V((math.sin(yaw), math.cos(yaw), 0))
            s = V((d.y, -d.x, 0))
            for k in range(11):
                a = k * 2.4
                o = (s * math.cos(a) + UP * math.sin(a)) * 0.145 * math.sqrt((k + 0.5) / 11)
                c = V((x, y, z)) + o
                ln = rng.uniform(0.5, 0.68)
                limb(m, rng, [c - d * ln * rng.uniform(0.85, 1), c, c + d * ln + rand_unit(rng) * 0.05], 0.028, 0.017, "bark_thorn" if k % 2 else "bark_dead", rng.choice([THORN, DEAD]), 5)
            for t in (-0.25, 0.25):
                c = V((x, y, z)) + d * t
                tube(m, [c + (s * math.cos(b * 0.7854) + UP * math.sin(b * 0.7854)) * 0.168 for b in range(9)], [0.012] * 9, "detail", sides=3, colfn=plain("#6c6048"))
            for j in range(3):
                card(m, V((x, y, z)) + d * 0.45, (d + rand_unit(rng) * 0.4).normalized(), rand_unit(rng), 0.6, 0.45, "deadtwig", leafc("dead", rng), normal=UP, segs=1)
    for k in range(9):
        a = rng.uniform(0, 6.28)
        q = flat(a) * 1.15 if v != 1 else V((rng.uniform(-1.8, 1.8), rng.choice([-0.8, 0.8]), 0))
        tuft(m, rng, q, rng.uniform(0.3, 0.6), 1, tone=rng.choice(["grass", "deep", "nettle"]))
    return m


def gen_windfall(rng, v):
    """What the last storm threw down, still green. 1 a great oak bough, 2 the top of a spruce, 3 a whole young ash broken over its stump."""
    m = M()
    if v == 0:
        pts = [V((-2.6, -0.2, 0.55)), V((-1.7, -0.05, 0.4)), V((-0.6, 0.1, 0.55)), V((0.6, 0.0, 0.8)), V((1.8, -0.2, 0.7)), V((2.9, -0.1, 0.55))]
        lying(m, rng, pts, 0.27, 0.07, moss=0.4, sides=9, ends=("broken", "broken"))
        lobes = []
        for f, a, ln in ((0.45, 1.3, 1.5), (0.55, -1.2, 1.7), (0.7, 0.3, 1.0), (0.75, 1.4, 1.2), (0.85, -1.1, 1.2), (0.98, 0.2, 0.7)):
            p, d = point_on(pts, f)
            e = p + (UP * math.cos(a) * 0.8 + d.cross(UP).normalized() * math.sin(a) + d * 0.7).normalized() * ln
            e.z = max(0.35, e.z)
            limb(m, rng, crook(rng, p, e, 5, 0.08, start=e - p), 0.09, 0.02, "bark_oak", OAK, 6)
            lobes.append((e, 0.78, 0.5))
        leafmass(m, rng, lobes, "broadleaf", tones(rng, "deep", "gloom", "olive"), (0.65, 0.95), 1.6, fringe=0.5)
    elif v == 1:
        pts = [V((-2.3 + 5.0 * t, 0.15 * math.sin(t * 4), 0.5 - 0.28 * t)) for t in [i / 7 for i in range(8)]]
        lying(m, rng, pts, 0.15, 0.02, "bark_pine", "#786c66", 0.2, 8, ("broken", None), lobes=3)
        t = tones(rng, "spruce_dark", "spruce", "yew")
        for k in range(64):
            f = 0.12 + 0.86 * k / 64
            p, d = point_on(pts, f)
            a = k * 2.4
            s = d.cross(UP).normalized()
            o = s * math.cos(a) + UP * max(-0.15, math.sin(a) * 0.85)
            ln = (1.35 * (1 - f) + 0.3) * rng.uniform(0.75, 1.1)
            e = p + (o + d * 0.65).normalized() * ln
            e.z = max(0.08, e.z)
            if ln > 0.8:
                limb(m, rng, [p, e], 0.022, 0.006, "bark_pine", "#6c6058", 3)
            dd = (e - p).normalized()
            card(m, p + dd * ln * 0.12, dd, dd.cross(UP) + UP * rng.uniform(-0.4, 0.4), ln, ln * 0.85, "spruce", mulc(t(), 0.6 + 0.4 * max(0, math.sin(a))), normal=o + UP * 0.6, segs=2, sag=V((0, 0, -0.08)))
        for k in range(4):
            p, d = point_on(pts, 0.2 + 0.18 * k)
            lichen(m, rng, p + UP * 0.3, flat(k * 2), 0.5)
    else:
        st = [V((-2.0, 0, -0.25)), V((-1.98, 0, 0.3)), V((-1.93, 0, 0.75)), V((-1.85, 0.02, 1.15))]
        trunk(m, rng, st, 0.19, 0.16, "bark_oak", ASH, 9, 3, 0.08, 0.6, 5, 2.4, 0.6, cap="broken")
        pts = [V((-1.9, 0.0, 1.22)), V((-1.0, 0.08, 1.05)), V((0.2, 0.1, 0.75)), V((1.6, 0.0, 0.45)), V((3.0, -0.15, 0.4))]
        lying(m, rng, pts, 0.16, 0.05, "bark_oak", ASH, 0.3, 9, ("broken", None), lobes=3)
        lobes = []
        for k in range(8):
            p, d = point_on(pts, 0.4 + 0.075 * k)
            a = k * 2.4
            e = p + (d.cross(UP).normalized() * math.cos(a) + UP * max(0.05, math.sin(a)) * 0.9 + d * 0.8).normalized() * rng.uniform(0.7, 1.15)
            limb(m, rng, curve(rng, p, e, 0.3, 4, 0.05, start=d), 0.045, 0.012, "bark_oak", ASH, 5)
            e.z = max(0.3, e.z)
            lobes.append((e, 0.6, 0.42))
        leafmass(m, rng, lobes, "cedar", tones(rng, "bush", "deep"), (0.6, 0.9), 1.9, fringe=0.6)
    for k in range(8):
        q = V((rng.uniform(-2.0, 2.4), rng.uniform(-1.4, 1.4), 0.03))
        card(m, q, flat(rng.uniform(0, 6)), Y, 0.5, 0.5, "deadtwig", leafc("dead", rng), normal=UP, segs=1, face=UP)
    footgrass(m, rng, 1.2, 7)
    return m


def gen_bogoak(rng, v):
    """Black oaks older than the kirk, risen out of the peat, hard as iron. 1 a trunk with its forked arms reaching up, 2 a row of ribs like a wreck."""
    m = M()
    ink, wet = "#4a423a", C("#1c1c18")
    earth(m, (0, 0, 0.005), [1.9, 2.1][v], "#4c433a", v * 3.0)
    n0 = len(m.faces)
    disc(m, (0.25, -0.3, 0.03), [1.1, 1.2][v], wet, seed=5.0 + v, wob=0.25)
    m.faces[n0:] = [(*f[:3], "gloss_wet", *f[4:]) for f in m.faces[n0:]]
    if v == 0:
        pts = [V((-2.3, 0.3, -0.3)), V((-1.5, 0.2, 0.12)), V((-0.5, 0.05, 0.42)), V((0.4, 0, 0.75)), V((1.1, 0.05, 1.25))]
        tube(m, pts, [0.42, 0.4, 0.36, 0.31, 0.25], "bark_dead", sides=11, colfn=bark_col(rng, ink, 0.35, MOSS, height=3), rfn=flute(rng, 5, 0.22, 0.0))
        for a, z, ln, r in ((0.3, 1.3, 1.9, 0.19), (-0.7, 0.55, 1.6, 0.16), (1.9, 0.8, 1.2, 0.13)):
            bp = path(pts[-1] - V((0.1, 0, 0.1)), flat(a, z), ln, 6, rng, wobble=0.2)
            tube(m, bp, taper(7, r, r * 0.35), "bark_dead", sides=8, colfn=plain(ink), rfn=flute(rng, 3, 0.2, 0), cap1="point", rng=rng)
            for f in (0.5, 0.75):
                p, d = point_on(bp, f)
                q = path(p, rotate_towards(d, None, 0.8, rng), ln * 0.35, 3, rng, wobble=0.2)
                tube(m, q, taper(4, r * 0.4, 0.012), "bark_dead", sides=5, colfn=plain(ink))
    else:
        for k in range(6):
            x = -1.7 + 0.68 * k
            h = [0.8, 1.35, 1.7, 1.5, 1.15, 0.55][k]
            for s in (-1, 1):
                if (k, s) in ((1, -1), (4, 1)):
                    continue
                hh = h * rng.uniform(0.75, 1.05)
                q = [V((x + 0.1 * t, s * (0.95 - 0.12 * t - 0.5 * t * t) + 0.05 * math.sin(k * 3 + t * 5), -0.25 + (hh + 0.25) * t)) for t in (0, 0.3, 0.6, 1.0)]
                tube(m, q, [0.13, 0.115, 0.09, 0.045], "bark_dead", sides=7, colfn=bark_col(rng, ink, 0.3, MOSS, height=3), rfn=flute(rng, 3, 0.25, 0), cap1="point", rng=rng)
        tube(m, [V((-2.3, -0.1, -0.08)), V((-0.8, 0.05, 0.08)), V((0.8, 0.0, 0.1)), V((2.3, 0.1, 0.02))], [0.2, 0.24, 0.23, 0.15], "bark_dead", sides=9, colfn=bark_col(rng, ink, 0.4, MOSS, height=2), rfn=flute(rng, 4, 0.2, 0), cap0="broken", cap1="broken", rng=rng)
    for k in range(13):
        a = k * math.tau / 13
        tuft(m, rng, flat(a) * rng.uniform(1.5, 2.1), rng.uniform(0.35, 0.75), 1, tone=rng.choice(["reed", "deep", "sage"]))
    return m


# ================================================================ rocks

def spots(rng):
    """Grey lichen in rings on the sunny faces of a stone."""
    sd = V((rng.uniform(0, 99), 0, 0))
    li = C("#a4a698")
    return lambda co, n: (li, 0.6 * smooth01((noise.noise(co * 3.3 + sd) - 0.22) * 6) * (0.4 + 0.6 * max(0, n.z)))


def gen_fieldrock(rng, v):
    """Stones the plough went round: 1 round, 2 a flat table, 3 split by frost, 4 two together, 5 a leaning tooth, 6 a wedge grown over by grass."""
    m = M()
    st = spots(rng)
    kw = dict(tint=STONE, stain=st, sub=4)
    if v == 0:
        boulder(m, rng, (0.75, 0.62, 0.62), moss=0.6, **kw)
    elif v == 1:
        boulder(m, rng, (1.15, 0.8, 0.42), moss=0.5, turn=False, cuts=7, **kw)
    elif v == 2:
        for s in (-1, 1):
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1)
            sd = V((7.3, 1.1, 3.0 + rng.uniform(0, 0.01)))
            for w in bm.verts:
                q = w.co.copy()
                for nn, d in ((V((0, 0.2, 1)).normalized(), 0.72), (V((1, 0.3, 0.2)).normalized(), 0.8), (V((-1, 0.1, 0.3)).normalized(), 0.78), (V((0.1, -1, 0.35)).normalized(), 0.7), (V((0, 1, 0.1)).normalized(), 0.8)):
                    q -= nn * max(0, q.dot(nn) - d) * 0.92
                q *= 1 + 0.14 * noise.noise(q * 1.6 + sd)
                crack = 0.05 * math.sin(q.z * 6 + q.y * 3)
                q.x = max(q.x, crack) if s > 0 else min(q.x, crack)
                q = Matrix.Rotation(s * 0.17, 3, "Y") @ q
                w.co = V((q.x * 0.85 + s * 0.12, q.y * 0.7, q.z * 0.68 + 0.42))
            bm.normal_update()
            base = C(STONE)
            m.add_bm(bm, "granite", box_uv(2.4), lambda co, n: mixc(mixc(mulc(base, 0.6 + 0.4 * min(1, max(0, co.z / 0.6))), C(MOSS, 1.25), 0.65 * smooth01((n.z - 0.5) * 2.6 + noise.noise(co * 1.4) * 1.1)), *(lambda t: (t[0], t[1] * 0.8))(st(co, n))), sharp=math.radians(30))
            bm.free()
        ferns(m, rng, V((0.02, -0.25, 0.25)), 0.42, 6)
    elif v == 3:
        boulder(m, rng, (0.7, 0.55, 0.6), (-0.4, 0.1, 0), 0.6, **kw)
        boulder(m, rng, (0.5, 0.45, 0.36), (0.55, -0.2, 0), 0.5, tint=STONE, stain=st, sub=3)
        boulder(m, rng, (0.2, 0.17, 0.15), (0.1, -0.65, 0), 0.4, 2, tint=STONE)
    elif v == 4:
        n0 = len(m.verts)
        boulder(m, rng, (0.52, 0.4, 1.0), moss=0.55, cuts=5, sink=0.22, **kw)
        R_ = Matrix.Rotation(0.24, 3, "Y")
        for i in range(n0, len(m.verts)):
            m.verts[i] = R_ @ m.verts[i]
        m.faces = [(*f[:4], None if f[4] is None else tuple(R_ @ n for n in f[4])) for f in m.faces]
        boulder(m, rng, (0.32, 0.26, 0.2), (0.6, -0.25, 0), 0.6, 2, tint=STONE)
    else:
        boulder(m, rng, (1.05, 0.6, 0.55), moss=0.85, cuts=4, **kw)
        for k in range(5):
            tuft(m, rng, V((rng.uniform(-0.5, 0.5), rng.uniform(-0.2, 0.2), 0.55)), 0.3, 1, "grass_short", "deep")
    r = [0.8, 1.1, 0.9, 1.0, 0.6, 1.0][v]
    for k in range(7):
        tuft(m, rng, flat(k * 2.4) * r * rng.uniform(0.85, 1.05), rng.uniform(0.25, 0.5), 1, tone=rng.choice(["grass", "deep"]))
    return m


def gen_fieldrock_large(rng, v):
    """Great erratics that no team of oxen could shift: 1 a whale's back, 2 one resting on three small ones, 3 a thorn tree in its crack, 4 a blunt tooth with a shelf where children sat."""
    m = M()
    st = spots(rng)
    kw = dict(tint=STONE, stain=st, sub=4, rough=0.1)
    if v == 0:
        boulder(m, rng, (2.3, 1.25, 1.15), moss=0.65, turn=False, cuts=8, sink=0.3, **kw)
        boulder(m, rng, (0.6, 0.5, 0.42), (-2.0, -0.8, 0), 0.6, 3, tint=STONE)
    elif v == 1:
        for a in (0.4, 2.5, 4.4):
            boulder(m, rng, (0.45, 0.4, 0.42), flat(a) * 0.75, 0.4, 3, tint=STONE)
        boulder(m, rng, (1.6, 1.25, 0.95), (0, 0, 0.62), 0.6, cuts=7, **kw)
    elif v == 2:
        boulder(m, rng, (1.15, 1.2, 1.35), (-0.95, 0, 0), 0.6, cuts=6, **kw)
        boulder(m, rng, (0.95, 1.05, 1.05), (0.9, 0.1, 0), 0.7, cuts=6, **kw)
        pts = crook(rng, V((0.0, 0.05, 0.1)), V((0.45, 0, 2.5)), 6, 0.06)
        trunk(m, rng, pts, 0.13, 0.08, "bark_thorn", THORN, 8, 3, 0.12, 0.3, 0)
        lobes = [(V((0.5, 0.1, 3.0)), 0.75, 0.5), (V((1.2, -0.2, 2.75)), 0.65, 0.42), (V((0.0, 0.3, 2.65)), 0.5, 0.36)]
        lobed(m, rng, pts, 0.13, lobes, "bark_thorn", THORN, 0.1, 0.6, 3)
        leafmass(m, rng, lobes, "hawthorn", tones(rng, "hedge", "deep"), (0.48, 0.7), 1.8)
        for k in range(4):
            limb(m, rng, [V((0, 0, 0.35)), V((0.1, -0.5 - 0.1 * k, 0.3)), V((-0.2 + 0.2 * k, -1.25, -0.05))], 0.06, 0.015, "bark_thorn", THORN, 5)
    else:
        boulder(m, rng, (1.15, 0.95, 1.9), (0, 0.2, 0), 0.5, cuts=6, sink=0.2, **kw)
        boulder(m, rng, (1.05, 0.7, 0.55), (0.35, -0.95, 0), 0.6, 3, cuts=6, tint=STONE)
        curtain(m, rng, V((-0.3, -0.72, 2.2)), -Y, 1.1, "ivy", mulc(leafc("ivy", rng), 0.9), 0.6)
        curtain(m, rng, V((0.15, -0.72, 2.35)), -Y, 1.4, "ivy", mulc(leafc("ivy", rng), 0.8), 0.6)
        curtain(m, rng, V((-0.85, -0.3, 2.1)), -X, 1.0, "ivy", mulc(leafc("ivy", rng), 0.8), 0.6)
    r = [1.9, 1.3, 1.9, 1.3][v]
    for k in range(12):
        tuft(m, rng, flat(k * 2.4) * r * rng.uniform(0.85, 1.05) * V((1, 0.75 if v == 0 else 1, 1)).y, rng.uniform(0.3, 0.6), 1, tone=rng.choice(["grass", "deep"]))
    for k in range(3):
        ferns(m, rng, flat(k * 2.1 + 0.5) * r * 0.85, 0.5, 5)
    return m


def gen_rockheap(rng, v):
    """Stones that generations carried off their fields: 1 a round heap, 2 a long one, 3 one with a pole for a boundary mark, 4 slumped, nettles all over it."""
    m = M()
    n = [46, 48, 42, 40][v]
    for k in range(n):
        lv = (k / n) ** 1.3
        s = rng.uniform(0.17, 0.33) * (1.25 - 0.5 * lv)
        a = k * 2.4
        if v == 1:
            p = V((rng.uniform(-1.75, 1.75) * (1 - 0.45 * lv), math.sin(a) * 0.72 * (1 - lv), 0.0 + 0.62 * lv))
        else:
            R_ = [1.25, 0, 1.05, 1.6][v] * (1 - lv) ** 0.6
            p = flat(a) * R_ * rng.uniform(0.85, 1.05) + UP * ([0.95, 0, 0.9, 0.5][v] * lv)
        boulder(m, rng, (s * 1.35, s * 1.05, s * 0.9), p, 0.55, 2, cuts=4, tint=rng.choice([STONE, "#7c7a74", "#98948a"]), sharp=24)
    if v == 1:
        core = (1.5, 0.5, 0.42)
    else:
        core = [(0.95, 0.95, 0.62), 0, (0.8, 0.8, 0.6), (1.25, 1.15, 0.34)][v]
    boulder(m, rng, core, (0, 0, -0.05), 0.9, 2, tint="#5c5a50", sink=0.35, turn=v != 1)
    if v == 2:
        log_between(m, rng, V((0.05, 0, 0)), V((0.22, 0.05, 2.3)), 0.055, "bark_dead", segs=3, sides=7, caps=("flat", "broken"))
        ribbon(m, rng, V((0.21, 0, 2.05)), 0.6, 0.1, "#6e3a34", 0.8)
    for k in range([9, 11, 8, 20][v]):
        a = rng.uniform(0, 6.28)
        q = V((rng.uniform(-1.9, 1.9), rng.choice([-1, 1]) * rng.uniform(0.7, 0.95), 0)) if v == 1 else flat(a) * [1.35, 0, 1.15, rng.uniform(0.3, 1.7)][v]
        z = 0.3 if v == 3 and q.length < 1 else 0
        if v == 3 and k % 3:
            tuft(m, rng, q + UP * z, rng.uniform(0.6, 0.9), 2, "nettle", "nettle", 1.0, 0.1)
        else:
            tuft(m, rng, q + UP * z, rng.uniform(0.3, 0.6), 1, tone=rng.choice(["grass", "deep"]))
    return m


def gen_fieldpebbles(rng, v):
    """Handfuls of small stones the frost lifts every spring: 1 scattered, 2 in a drift, 3 a few bigger ones, 4 half sunk in moss."""
    m = M()
    for k in range([13, 17, 8, 12][v]):
        s = rng.uniform(0.05, 0.12) * [1, 0.9, 1.7, 1.15][v]
        p = V((rng.gauss(0, 0.32), rng.gauss(0, 0.32), 0)) if v != 1 else V((rng.gauss(0, 0.6), 0, 0)) + Y * rng.gauss(0, 0.13)
        boulder(m, rng, (s * 1.3, s, s * 0.75), p, [0.2, 0.25, 0.4, 0.9][v], 2 if s > 0.095 else 1, cuts=4, tint=rng.choice([STONE, "#7c7a74", "#a09c90"]), sink=0.3)
    for k in range(3):
        tuft(m, rng, flat(k * 2.2) * rng.uniform(0.2, 0.5), 0.24, 1, "grass_short", "deep")
    return m


def gen_mossrock(rng, v):
    """Stones of the dark wood under a thick coat of moss, ferns in their laps: 1 a cushion, 2 a pair, 3 long and low, 4 one that wears a root."""
    m = M()
    kw = dict(tint="#7c7c70", sub=4, rough=0.11, moss_col="#4c6834")
    if v == 0:
        boulder(m, rng, (0.85, 0.75, 0.72), moss=1.0, **kw)
    elif v == 1:
        boulder(m, rng, (0.7, 0.62, 0.8), (-0.4, 0.15, 0), 1.0, **kw)
        boulder(m, rng, (0.55, 0.5, 0.42), (0.6, -0.15, 0), 1.0, 3, tint="#7c7c70", moss_col="#4c6834")
    elif v == 2:
        boulder(m, rng, (1.5, 0.65, 0.48), moss=1.0, turn=False, cuts=8, **kw)
        boulder(m, rng, (0.35, 0.3, 0.25), (1.2, -0.6, 0), 0.9, 2, tint="#7c7c70", moss_col="#4c6834")
    else:
        f = boulder(m, rng, (0.9, 0.8, 0.9), moss=0.95, **kw)
        for k in range(5):  # roots that held on to it after the tree was gone
            a, mid = k * 1.25 + 0.3, V((0, 0, 0.6))
            q = []
            for e in (1.2, 0.9, 0.6, 0.3, 0.0, -0.3):
                a += rng.uniform(-0.12, 0.12)
                d = flat(a) * math.cos(e) + UP * math.sin(e)
                c, nn, _ = max(f, key=lambda t: (t[0] - mid).normalized().dot(d))
                q.append(c + nn * 0.02)
            q.append(flat(a) * 1.3 - UP * 0.12)
            limb(m, rng, [V((0.05, 0, 1.36))] + q, 0.075, 0.02, "bark_thorn", "#74685c", 6)
        tube(m, [V((0.05, 0, 1.2)), V((0.07, 0, 1.5)), V((0.1, 0.02, 1.7))], [0.2, 0.15, 0.13], "bark_dead", sides=9, colfn=bark_col(rng, "#74685c", 0.6, MOSS, height=3), cap1="broken", rng=rng)
    for k in range(5):
        ferns(m, rng, flat(k * 2.4 + v) * [0.8, 1.0, 1.05, 0.95][v] * (0.75 if v == 2 and k % 2 else 1), rng.uniform(0.4, 0.6), 5)
    for k in range(5):
        tuft(m, rng, flat(k * 2.4 + 1) * 0.9, 0.35, 1, tone="deep")
    return m


def gen_outcrop(rng, v):
    """Where the bones of the land come through: beds of grey stone, all tilted the same way. 1 a low step, 2 a ledge with a dry space beneath, 3 a broken crown with a bent thorn."""
    m = M()
    tilt = [0.12, 0.08, 0.3][v]
    st = spots(rng)
    beds = {0: [(-1.3, 0.3, 0, 1.7, 1.2, 0.5), (0.9, 0.5, 0, 1.9, 1.3, 0.55), (0.1, 0.9, 0.5, 2.0, 1.0, 0.45), (-0.9, 1.1, 0.95, 1.2, 0.8, 0.38), (2.4, -0.4, 0, 0.8, 0.7, 0.35)],
            1: [(-1.7, 0.7, 0, 1.1, 1.3, 0.75), (1.6, 0.9, 0, 1.2, 1.2, 0.8), (0, 1.5, 0, 1.9, 0.9, 0.85), (-0.1, 0.5, 1.12, 2.6, 1.6, 0.42), (0.5, 1.0, 1.72, 1.8, 1.1, 0.38), (-1.9, -0.9, 0, 0.6, 0.5, 0.35)],
            2: [(-1.0, 0.2, 0, 1.2, 1.3, 1.05), (0.8, 0.5, 0, 1.1, 1.2, 1.5), (0.1, -0.9, 0, 1.3, 0.8, 0.5), (1.9, -0.2, 0, 0.8, 0.9, 0.75), (-0.2, 1.3, 0, 1.3, 0.8, 1.15)]}[v]
    for x, y, z, sx, sy, sz in beds:
        n0, f0 = len(m.verts), len(m.faces)
        boulder(m, rng, (sx, sy, sz), (0, 0, 0), 0.65, 4 if sx > 1.5 else 3, cuts=7, tint=STONE, stain=st, turn=False, sharp=26, rough=0.12, sink=0.15 if z == 0 else 0.0)
        R_ = Matrix.Rotation(rng.uniform(-0.15, 0.15), 3, "Z") @ Matrix.Rotation(tilt, 3, "Y")
        for i in range(n0, len(m.verts)):
            m.verts[i] = R_ @ m.verts[i] + V((x, y, z))
        m.faces[f0:] = [(*f[:4], None if f[4] is None else tuple(R_ @ n for n in f[4])) for f in m.faces[f0:]]
    for k in range(6):
        s = rng.uniform(0.14, 0.3)
        boulder(m, rng, (s * 1.3, s, s * 0.8), (rng.uniform(-2.2, 2.4), rng.uniform(-1.6, -0.8), 0), 0.6, 1, cuts=4, tint=STONE)
    if v == 2:
        pts = crook(rng, V((0.0, 0.3, 0.8)), V((0.9, 0.2, 3.0)), 6, 0.08, start=X * 0.6 + UP)
        trunk(m, rng, pts, 0.13, 0.08, "bark_thorn", THORN, 8, 3, 0.12, 0.3, 0)
        lobes = [(V((1.4, 0.2, 3.45)), 0.8, 0.5), (V((2.1, -0.1, 3.2)), 0.65, 0.42), (V((0.75, 0.6, 3.1)), 0.55, 0.38)]
        lobed(m, rng, pts, 0.13, lobes, "bark_thorn", THORN, 0.1, 0.6, 3)
        leafmass(m, rng, lobes, "hawthorn", tones(rng, "hedge", "deep"), (0.5, 0.72), 1.8)
    for k in range(16):
        tuft(m, rng, (rng.uniform(-2.6, 2.8), rng.uniform(-1.4, -0.7) if k % 3 else rng.uniform(1.4, 2.1), 0), rng.uniform(0.3, 0.6), 1, tone=rng.choice(["grass", "deep"]))
    top = {0: [(0.2, 0.7, 0.95), (-1.0, 0.0, 0.45)], 1: [(-0.4, 0.0, 1.55), (1.2, 0.8, 1.95)], 2: [(-0.1, -0.4, 0.45), (-0.2, 0.9, 1.1)]}[v]
    for p in top:
        ferns(m, rng, p, 0.5, 6)
        tuft(m, rng, V(p) + V((0.3, 0.1, 0)), 0.4, 2, tone="deep")
    return m


SETS = [("crabtree", gen_crabtree, 5, "tree"), ("haw", gen_haw, 4, "tree"), ("gloamoak", gen_gloamoak, 4, "tree"), ("ashtree", gen_ashtree, 4, "tree"), ("pollard", gen_pollard, 5, "tree"), ("alder", gen_alder, 3, "tree"),
        ("yew", gen_yew, 3, "tree"), ("blackpine", gen_blackpine, 4, "tree"), ("gloamspruce", gen_gloamspruce, 5, "tree"), ("deadtree", gen_deadtree, 6, "tree"), ("hangingtree", gen_hangingtree, 1, "tree"),
        ("hollowtree", gen_hollowtree, 2, "tree"), ("facetree", gen_facetree, 2, "tree"), ("youngtree", gen_youngtree, 5, "tree"), ("treeline", gen_treeline, 3, "tree"),
        ("thornbush", gen_thornbush, 5, "bush"), ("elderbush", gen_elderbush, 3, "bush"), ("holly", gen_holly, 2, "bush"), ("dogrose", gen_dogrose, 3, "bush"), ("hedgerow", gen_hedgerow, 6, "bush"),
        ("hedgebank", gen_hedgebank, 3, "bush"), ("hedgegap", gen_hedgegap, 2, "bush"),
        ("fallentrunk", gen_fallentrunk, 4, "wood"), ("rootplate", gen_rootplate, 2, "wood"), ("cutstump", gen_cutstump, 4, "wood"), ("brushpile", gen_brushpile, 3, "wood"), ("windfall", gen_windfall, 3, "wood"), ("bogoak", gen_bogoak, 2, "wood"),
        ("fieldrock", gen_fieldrock, 6, "rock"), ("fieldrock_large", gen_fieldrock_large, 4, "rock"), ("rockheap", gen_rockheap, 4, "rock"), ("fieldpebbles", gen_fieldpebbles, 4, "rock"), ("mossrock", gen_mossrock, 4, "rock"), ("outcrop", gen_outcrop, 3, "rock")]
if __name__ == "__main__":
    P.run([(n, old_cuts(g), *rest) for n, g, *rest in SETS])

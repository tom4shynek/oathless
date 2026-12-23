"""Cloaks, wings and what is carried on the back, for cosmetics.py."""
import math

import numpy as np

import arms3d as A
import armor3d as D
import druid_sets as DS
import gear_magic as M
import sculpt as S
from arms3d import BONE, LEAF, LEAF_D, Loc, crystal, feather, frame, leaf, runes
from cosmetics import (AMBER, GOLD, GREEN, LIME, MOONB, ROSE, SPIRIT, TEAL, TOXIC, VIOLET, bark, cape_dots, cape_lines, flame, ghost, glow, leaves, lines, on, orbs, piece, sheet, spirit)
from cosmetics_head import INK, luna
from cosmetics_shoulders import eyespot
from creatures import mat, mix
from gear_magic import ANCIENT, ANCIENT_L, petals
from sculpt import Sdf, V, fbm, lerp, nrm, rgb, rot, smoothstep as ss

AT = [(0, 0.55, 1.25), (0, 0.45, 0.75)]
UP = [(0, 0.5, 1.5), (0, 0.4, 0.95)]
PINE, PINE_D = DS.PINE, DS.PINE_D


def cl(*obs):
    return [("cape", o) for o in obs]


def bk(*obs):
    return [("back", o) for o in obs]


def mirrored(paths):
    return list(paths) + [[(-p[0],) + tuple(p[1:]) for p in q] for q in paths]


def harness(col=A.LE):
    """What holds a rigid thing between the shoulder blades: a knot of root and two straps over the shoulders."""
    s = Sdf()
    t = DS.skirted(0.02, col, 0.6, 0.24, inner=False)
    for sx in (-1, 1):
        pts = [S.hit(t, (sx * x, 0.0, z), nrm(V(sx * 0.12, y, 0.02))) for x, y, z in ((0.05, 1, 1.3), (0.09, 1, 1.4), (0.105, 1, 1.46))]
        pts += [V(sx * 0.115, 0.0, 1.535)] + [S.hit(t, (sx * x, 0.0, z), (0, -1, 0)) for x, z in ((0.115, 1.45), (0.12, 1.36), (0.135, 1.25))]
        s.chain([tuple(p) for p in pts], [0.0125] * len(pts), k=0.004, col=col, squash=((0, 1, 0), 0.6))
    k = S.hit(t, (0, 0, 1.33), (0, 1, 0))
    return [("trunk", S.body("straps", s, mat("leather"), 0.0046, 5000, DS.soil, uv=6))], k


def wing_sheet(name, sx, root, L, W, up, bend, col, kind="cloth", nt=90, ns=44, scallop=0.06, tail=0.0, keep=None, lift=0.0, fade=None, sweep=0.35, power=0.62):
    """A wing leaving `root`: out by angle `up`, swept back; W = half width. tail > 0 draws the lower edge out."""
    root = V(*root)
    d, u = V(sx * math.cos(up), sweep, math.sin(up)), V(-sx * math.sin(up), 0.05, math.cos(up))
    d = nrm(d)

    def pos(T, Q):
        w = W * np.sin(np.pi * np.clip(T, 0, 1) ** power) ** 0.75 * (1 + scallop * np.sin(T * 30)) + 0.0015
        low = np.where(Q < 0, 1 + tail * np.exp(-((T - 0.72) / 0.09) ** 2), 1)
        return root + d * (T * L)[..., None] + u * (Q * w * low)[..., None] + V(0, 1, 0) * (bend * np.sin(T * 2.2) - 0.05 * W / 0.3 * np.cos(Q * 1.4) + 0.012 * np.sin(np.arctan2(Q, T + 0.2) * 14) * T)[..., None]
    return sheet(name, pos, col, nt, ns, kind, 0.0017, keep, lift, fade), pos


# ------------------------------------------------------------------ the themes

@piece("stag_cloak", "back", "Ghost Stag", "Cloak of the White Stag", 8000, 2048, light=TEAL, at=AT)
def stag_cloak():
    c = D.cape(PINE * 0.95, PINE_D, D.MOSS * 0.9, 0.2)
    z0 = 0.8
    half = [[(0.0, z0 - 0.17), (0.022, z0 - 0.155), (0.034, z0 - 0.1), (0.055, z0 - 0.03), (0.058, z0 + 0.02), (0.035, z0 + 0.05), (0.0, z0 + 0.058)],
            [(0.055, z0 + 0.015), (0.09, z0 + 0.03), (0.125, z0 + 0.02), (0.09, z0 - 0.005), (0.058, z0 - 0.005)],
            [(0.03, z0 + 0.05), (0.055, z0 + 0.11), (0.115, z0 + 0.17), (0.155, z0 + 0.26), (0.14, z0 + 0.36), (0.09, z0 + 0.43)],
            [(0.06, z0 + 0.115), (0.05, z0 + 0.17), (0.06, z0 + 0.22)], [(0.115, z0 + 0.17), (0.17, z0 + 0.19), (0.205, z0 + 0.24)], [(0.15, z0 + 0.25), (0.11, z0 + 0.28), (0.1, z0 + 0.33)], [(0.155, z0 + 0.28), (0.195, z0 + 0.32), (0.205, z0 + 0.38)],
            [(0.026, z0 - 0.035), (0.036, z0 - 0.022), (0.044, z0 - 0.03)], [(0.012, z0 - 0.145), (0.016, z0 - 0.13)]]
    em = cape_lines(c, mirrored(half), 0.0062, TEAL, tris=12000)
    dots = cape_dots(c, [(x, z, 0.0055) for x, z in ((0.09, z0 + 0.43), (-0.09, z0 + 0.43), (0.205, z0 + 0.38), (-0.205, z0 + 0.38), (0.205, z0 + 0.24), (-0.205, z0 + 0.24))], SPIRIT)
    g, sm = np.random.default_rng(4), []
    P = S.verts(c)
    low = P[(P[:, 2] < 0.36) & (P[:, 1] > 0.05)]
    for k in range(34):  # its hem turns to mist
        p = low[g.integers(len(low))]
        q, r = flame(p + V(0, 0, 0.03), (p[0] * 1.2, 0.55, -0.55), g.uniform(0.16, 0.32), 0.021, k, 0.18)
        sm.append((q, r, TEAL, SPIRIT))
    return cl(c, em, dots, ghost(S.spikes("mist", sm, mat("bone"), 6, 3), lambda P: 0.2 + 0.5 * ss(0.0, 0.3, P[:, 2])))


@piece("glowcap_cloak", "back", "Glowcap", "Cloak of the Mushroom Dell", 11000, 2048, light=TEAL, at=AT, power=1.1)
def glowcap_cloak():
    c = D.cape(rgb("#3c4a26"), rgb("#1f2a18"), rgb("#6d7f38"), 0.26, wide=1.03)
    P = S.verts(c)
    g, caps, gl, stems = np.random.default_rng(7), Sdf(), Sdf(), Sdf()
    spots = []
    for k in range(27):
        x, z = g.uniform(-0.21, 0.21), 0.42 + 0.92 * ((k + g.random()) / 27)
        r = g.uniform(0.022, 0.05) * lerp(1.25, 0.75, (z - 0.4) / 0.95)
        near = P[np.argsort((P[:, 0] - x) ** 2 + (P[:, 2] - z) ** 2)[:14]]
        p = V(x, float(near[:, 1].max()), z)
        u = nrm(V(x * 1.4, 0.75, 0.9))
        q = p + u * r * 1.1
        F_ = frame(u)
        stems.cone(p - u * 0.004, q, r * 0.22, r * 0.17, k=0.003, col=rgb("#b9c4b0"))
        caps.ell(q, (r, r, r * 0.55), F_, k=0.001, col=rgb("#2d5a55"))
        caps.ell(q - u * r * 0.3, (r * 0.94, r * 0.94, r * 0.42), F_, k=0.001, mode="-")
        gl.ell(q + u * r * 0.04, (r * 0.88, r * 0.88, r * 0.2), F_, k=0.001, col=TEAL * 0.8)
        for _ in range(4):
            a, w = g.uniform(0, 6.28), g.uniform(0.2, 0.75)
            spots.append((q + F_ @ V(math.cos(a) * w * r, math.sin(a) * w * r, r * 0.55 * math.sqrt(1 - w * w)), r * 0.11, SPIRIT * 0.85))
    my = [[(g.uniform(-0.2, 0.2), z), (g.uniform(-0.22, 0.22), z - 0.14), (g.uniform(-0.24, 0.24), z - 0.28)] for z in np.linspace(1.3, 0.6, 9)]
    cap = S.body("caps", caps, mat("skin"), 0.003, 20000, lambda P, N, q: mix(q, rgb("#16302e"), ss(0.45, 0.7, fbm(P, 20, 4)) * 0.6), uv=6, width=0.003)
    return cl(c, cap, glow("gills", gl, 0.0034, 6000), S.body("stems", stems, mat("skin"), 0.0034, 4000, None, uv=6), on(cap, orbs("spots", spots, 6)), cape_lines(c, my, 0.0028, TEAL * 0.8, "threads", 7000, 0.6, 4))


@piece("moth_wings", "back", "Luna Moth", "Luna Moth Wings", 9000, 2048, light=LIME, at=[(-0.45, 0.4, 1.5), (0.45, 0.4, 1.5), (0, 0.4, 0.9)])
def moth_wings():
    out, k = harness(rgb("#5a5a44"))
    out = list(out)
    b = Sdf().chain([tuple(k + V(0, 0.02, 0.1)), tuple(k + V(0, 0.045, 0.0)), tuple(k + V(0, 0.035, -0.12)), tuple(k + V(0, 0.02, -0.22))], [0.03, 0.036, 0.028, 0.008], k=0.02, col=rgb("#c9ccae"))
    b.disp(lambda P: np.abs(np.sin(P[..., 2] * 110)) * -0.004)
    out += bk(S.body("abdomen", b, mat("fur"), 0.0044, 4000, None, uv=6))
    for sx in (-1, 1):
        for L, W, up, tail, spot, z in ((0.8, 0.235, 0.5, 0.0, 0.055, 0.03), (0.62, 0.2, -0.62, 1.7, 0.04, -0.05)):
            w, pos = wing_sheet("wing", sx, k + V(sx * 0.015, 0.03, z), L, W, up, 0.05, luna, tail=tail, scallop=0.025)
            sp = sheet("spot", pos, lambda T, Q: LIME, 220, 110, "glow", 0.0017, eyespot(0.6, 0.05, spot, L, W), 0.002)
            rim = sheet("rim", pos, lambda T, Q: LIME * 0.8, 200, 110, "glow", 0.0017, lambda T, Q: (np.abs(np.abs(Q) - 0.84) < 0.02) & (T > 0.1) & (T < 0.96), 0.0018)
            vn = sheet("vein", pos, lambda T, Q: LIME * 0.45, 200, 160, "glow", 0.0017, lambda T, Q: (np.abs(np.mod(Q * 3.2 / (0.55 + T), 1) - 0.5) < 0.028) & (T > 0.05) & (np.abs(Q) < 0.8) & (T < 0.9), 0.0016)
            out += bk(w, on(w, sp), on(w, rim), on(w, vn))
    return out


@piece("raven_cloak", "back", "Raven Omen", "Cloak of a Thousand Ravens", 14000, 2048, light=VIOLET, at=AT)
def raven_cloak():
    c = D.cape(INK * 1.4, INK, rgb("#2c2440"), 0.3)
    P = S.verts(c)
    g, fe, qu = np.random.default_rng(8), [], []
    rows = np.linspace(0.36, 1.38, 9)
    for j, z in enumerate(rows):
        near = P[np.abs(P[:, 2] - z) < 0.02]
        n = 12 if j < 6 else 10
        for a in np.linspace(-1.45, 1.45, n) + (0.06 if j % 2 else 0):
            d = V(math.sin(a), math.cos(a), 0)
            m = near[np.argmax(near @ d - 3 * np.abs(near @ V(d[1], -d[0], 0)))]
            if m[1] < 0.0:
                continue
            L = g.uniform(0.19, 0.25) * (1.25 if j == 0 else 1)
            lit = g.random()
            f = feather(m + d * 0.006, V(d[0] * 0.25, d[1] * 0.25, -1), d + V(0, 0, 0.25), L, 0.027, INK, lerp(rgb("#1f1c2a"), rgb("#4b3a72"), lit), d * 0.02, int(g.integers(99)))
            fe.append(f)
            if lit > 0.62 or j == 0:
                qu.append([f[0][3] + d * 0.003, f[0][7] + d * 0.003, f[0][12] + d * 0.002])
    return cl(c, leaves("feathers", fe, "skin"), lines("quills", qu, 0.0032, VIOLET, 0.0022, 6000))


@piece("heart_cloak", "back", "Forest Heart", "Mantle of the World Tree", 8000, 2048, light=GOLD, at=AT, power=1.2)
def heart_cloak():
    c = D.cape(rgb("#2c3a22"), rgb("#151d12"), rgb("#5a5024"), 0.18, wide=1.02)
    t = []
    for ln in D.TREE:
        for sx in ((1, -1) if any(x for x, _ in ln) else (1,)):
            t.append([(sx * x * 0.42, 0.86 + y * 0.5) for x, y in ln])
    twigs, dots, g = [], [], np.random.default_rng(9)
    for ln in t:
        x, z = ln[-1]
        for _ in range(3):
            a = g.uniform(-0.9, 0.9) + (0 if z > 0.86 else math.pi)
            e = (x + math.sin(a) * 0.075, z + math.cos(a) * 0.075)
            if abs(e[0]) < 0.235:
                twigs.append([(x, z), ((x + e[0]) / 2 + 0.008, (z + e[1]) / 2), e])
                dots.append((e[0], e[1], g.uniform(0.005, 0.0095)))
    for _ in range(26):
        dots.append((g.uniform(-0.2, 0.2), g.uniform(0.3, 1.32), g.uniform(0.0025, 0.005)))
    ring = [(math.sin(a) * 0.235, 0.86 + math.cos(a) * 0.45) for a in np.linspace(0, 2 * math.pi, 41)]
    return cl(c, cape_lines(c, t, 0.0105, GOLD, "tree", 12000), cape_lines(c, twigs, 0.0042, GOLD, "twigs", 6000), cape_dots(c, dots, rgb("#ffdc80")), cape_lines(c, [ring], 0.0036, AMBER, "ring", 5000, 0.0, 2))


@piece("blight_back", "back", "Blight Thorn", "Bramble Throne", 10000, light=TOXIC, at=[(0, 0.35, 1.7), (-0.4, 0.3, 1.4), (0.4, 0.3, 1.4)])
def blight_back():
    out, k = harness(rgb("#2e2a20"))
    s, th, tips, g = Sdf(), [], [], np.random.default_rng(6)
    s.ell(k + V(0, 0.025, 0), (0.08, 0.04, 0.12), k=0.03, col=rgb("#2f3a26"))
    sap, pods = [], []
    for i in range(11):
        a = lerp(-2.05, 2.05, i / 10)
        L = 0.72 - 0.2 * abs(a) / 2.05 + (0.1 if i % 2 == 0 else -0.05)
        o = V(math.sin(a), 0.28, math.cos(a))
        side = V(math.cos(a), 0, -math.sin(a))
        ph = g.uniform(0, 6)
        pts = [k + V(0, 0.03, 0) + o * L * t + side * 0.06 * math.sin(t * 6 + ph) * t + V(0, 0.07 * math.sin(t * 3), 0) for t in np.linspace(0, 1, 9)]
        r = [0.021 * (1.05 - 0.98 * t) + 0.0008 for t in np.linspace(0, 1, 9)]
        s.chain([tuple(p) for p in pts], r, n=3, k=0.008, col=rgb("#36422a") * g.uniform(0.8, 1.2))
        tips.append((pts[6:], [r[6] * 1.08, r[7] * 1.15, 0.0012], TOXIC * 0.5, TOXIC))
        sap.append([p + V(0, -rr * 0.85, 0) for p, rr in zip(pts[1:7], r[1:7])])
        for j in range(1, 8):
            for q in (-1, 1):
                p = lerp(pts[j], pts[j + 1], g.random())
                n = nrm(side * q + o * 0.5 + V(0, g.normal(0, 0.5), 0))
                l = g.uniform(0.035, 0.07) * (1.15 - 0.08 * j)
                th.append(([p, p + n * l * 0.5, p + n * l + o * l * 0.25], [0.0095 * (1.1 - 0.09 * j), 0.0055, 0.0006], rgb("#2a3320"), rgb("#9aa84a")))
        if i % 2:
            pods.append((pts[5], 0.0165, TOXIC))
    return out + bk(S.body("vines", s, mat("bark"), 0.0048, 26000, D.dyed(rgb("#4d5a26"), 20, 0.5), uv=7), S.spikes("thorns", th, mat("horn"), 5, 2), S.spikes("tips", tips, mat("glow"), 6, 3), lines("sap", sap, 0.0062, TOXIC, 0.003, 5000), orbs("pods", pods, 10))


@piece("wolf_cloak", "back", "Moon Wolf", "Night of the Howling Moon", 7000, 2048, light=MOONB, at=AT)
def wolf_cloak():
    c = D.cape(rgb("#18243c"), rgb("#0a1020"), rgb("#26406a"), 0.2)
    P = S.verts(c)
    g = np.random.default_rng(3)

    def at(x, z):
        near = P[np.argsort((P[:, 0] - x) ** 2 + (P[:, 2] - z) ** 2)[:10]]
        return V(x, float(near[:, 1].max()), z)
    # a great moon with the wolf cut out of it, howling on the hill
    form = np.array([(0.072, 0.0), (0.05, 0.0), (0.047, 0.06), (0.062, 0.085), (0.054, 0.1), (0.07, 0.122), (0.06, 0.136), (0.072, 0.155), (0.088, 0.19), (0.108, 0.226), (0.102, 0.232), (0.112, 0.25), (0.1, 0.257), (0.062, 0.222), (0.038, 0.208),
                     (0.012, 0.212), (-0.022, 0.199), (0.0, 0.186), (-0.008, 0.166), (-0.026, 0.158), (-0.024, 0.138), (-0.042, 0.125), (-0.04, 0.105), (-0.062, 0.075), (-0.074, 0.035), (-0.105, 0.024), (-0.14, 0.036), (-0.162, 0.028), (-0.13, 0.002), (-0.07, -0.014), (0.072, -0.014)]) * 0.88 + (0.01, 0.868)
    cx, cz, R = 0.0, 0.985, 0.165
    gx, gz = np.linspace(-R, R, 56), np.linspace(cz - R, cz + R, 56)
    gy = np.array([[at(x, z)[1] for z in gz] for x in gx])

    def pos(T, Q):
        u, v = T * 55, (Q + 1) * 27.5
        i, j = np.minimum(u.astype(int), 54), np.minimum(v.astype(int), 54)
        a, b = u - i, v - j
        y = (gy[i, j] * (1 - a) + gy[i + 1, j] * a) * (1 - b) + (gy[i, j + 1] * (1 - a) + gy[i + 1, j + 1] * a) * b
        return np.stack([(T * 2 - 1) * R, y, cz + Q * R], -1)

    def lit(T, Q):
        x, z, inside = (T * 2 - 1) * R, cz + Q * R, np.zeros(T.shape, bool)
        for (x0, z0), (x1, z1) in zip(form, np.roll(form, -1, 0)):
            if z0 != z1:
                inside ^= ((z0 > z) != (z1 > z)) & (x < (x1 - x0) * (z - z0) / (z1 - z0) + x0)
        return (x * x + (z - cz) ** 2 < (R - 0.002) ** 2) & ~inside & (z > 0.866 + 0.008 * np.sin(x * 22))

    def seas(T, Q):
        n = S.noise(np.stack([T.ravel() * 0.33, T.ravel() * 0, Q.ravel() * 0.165], 1).astype(np.float32), 17, 4).reshape(T.shape)
        return lerp(SPIRIT * 0.42, MOONB * 0.22, ss(0.5, 0.66, n)[..., None])
    m = on(c, sheet("moon", pos, seas, 190, 190, "glow", 0.002, lit, 0.0035))
    pines = []
    for i, (x, zt) in enumerate(((-0.225, 0.62), (-0.165, 0.72), (-0.1, 0.6), (0.1, 0.62), (0.16, 0.74), (0.22, 0.6))):
        zb = 0.33
        pines.append([(x, zt), (x, zb)])
        for j in range(5):
            z = zt - 0.02 - (zt - zb) * 0.16 * j
            w = 0.012 + 0.0085 * j
            pines += [[(x, z), (x + q * w, z - 0.03)] for q in (-1, 1)]
    hill = [[(x, 0.41 + 0.018 * math.sin(x * 22)) for x in np.linspace(-0.25, 0.25, 11)]]
    stars = [(g.uniform(-0.23, 0.23), g.uniform(0.78, 1.38), g.uniform(0.0022, 0.0055)) for _ in range(60)]
    stars = [q for q in stars if q[0] ** 2 + (q[1] - cz) ** 2 > 0.032]
    return cl(c, m, cape_lines(c, pines, 0.0034, MOONB * 0.7, "emblem_pines", 9000, 0.3), cape_lines(c, hill, 0.0036, MOONB, "hill", 2500, 0.0), cape_dots(c, stars, rgb("#dcecff")))


@piece("fox_tails", "back", "Foxfire", "Nine Tails of Foxfire", 4500, light=AMBER, at=[(0, 0.6, 1.1), (-0.5, 0.45, 1.2), (0.5, 0.45, 1.2)], power=1.4)
def fox_tails():
    k = V(0, 0.15, 0.98)
    s = Sdf()
    t = DS.skirted(0.02, A.LE, 0.6, 0.24, inner=False)
    for a in (0.0,):
        s.chain([tuple(S.hit(t, (0, 0.012, 1.02), (math.sin(b), -math.cos(b), 0))) for b in np.linspace(-math.pi, math.pi, 33)], [0.0125] * 33, n=2, k=0.004, col=rgb("#6a2414"), squash=((0, 0, 1), 1.0))
    s.ell(k + V(0, 0.01, 0.03), (0.04, 0.02, 0.035), k=0.01, col=A.BRASS)
    belt = S.body("belt", s, mat("leather"), 0.0042, 6000, DS.soil, uv=6)
    tails, tips = [], []
    for i in range(9):
        a = lerp(-1.62, 1.62, i / 8)
        L = 0.98 - 0.13 * abs(a)
        o = V(math.sin(a), 0, math.cos(a))
        side = V(math.cos(a), 0, -math.sin(a))
        sg = 1 if i % 2 else -1
        pts = [k + V(0, 0.02 + 0.42 * math.sin(q * 2.0) * (0.75 + 0.12 * (i % 3)), 0) + o * L * (q ** 1.25) + side * 0.085 * math.sin(q * 5.6) * (1 if a > 0 else -1) * q for q in np.linspace(0, 1, 9)]
        r = [0.012 + 0.052 * math.sin(math.pi * q ** 1.5) ** 1.2 for q in np.linspace(0, 1, 9)]
        r[-1] = 0.002
        tails.append(([tuple(p) for p in pts], r, AMBER * 0.9, GOLD))
        for j in range(3):
            q0 = lerp(pts[5 + j // 2], pts[6 + j // 2], 0.5 * (j % 2))
            q, w = flame(q0 + side * 0.03 * (1 if j % 2 else -1), nrm(pts[-1] - pts[5]) + side * (0.7 if j % 2 else -0.7), 0.13, 0.017, i * 7 + j, 0.05)
            tips.append((q, w, AMBER, GOLD))
    core = [[V(*p) for p in tl[0][:7]] for tl in tails]
    return [("trunk", belt)] + [("tail", o) for o in (ghost(S.spikes("tails", tails, mat("bone"), 9, 3), lambda P: 1.15), ghost(S.spikes("licks", tips, mat("bone"), 5, 2), lambda P: 0.8), lines("cores", core, 0.0065, GOLD, 0.004, 4000, 0.8))]


@piece("verdant_cloak", "back", "Verdant King", "Cloak of Living Leaves", 14000, 2048, light=GREEN, at=AT)
def verdant_cloak():
    c = D.cape(LEAF_D * 0.8, rgb("#1a2412"), D.MOSS_L, 0.32)
    P = S.verts(c)
    g, ls, ve = np.random.default_rng(5), [], []
    for j, z in enumerate(np.linspace(0.36, 1.4, 11)):
        near = P[np.abs(P[:, 2] - z) < 0.02]
        for a in np.linspace(-1.5, 1.5, 11) + (0.14 if j % 2 else 0):
            d = V(math.sin(a), math.cos(a), 0)
            m = near[np.argmax(near @ d - 3 * np.abs(near @ V(d[1], -d[0], 0)))]
            if m[1] < 0.0:
                continue
            L = g.uniform(0.15, 0.2) * (1.3 if j == 0 else 1)
            it = leaf(m + d * 0.008, V(d[0] * 0.35 + g.normal(0, 0.16), d[1] * 0.4, -1), d + V(0, 0, 0.35), L, g.uniform(0.038, 0.048), LEAF_D * g.uniform(0.7, 1.1), lerp(LEAF, lerp(rgb("#a8b83c"), LEAF_D, g.random()), g.random() * 0.8), d * 0.03)
            ls.append(it)
            if (j + int(a * 10)) % 2 == 0:
                n = nrm(d + V(0, 0, 0.3))
                q = [V(*x) + n * 0.003 for x in it[0]]
                sd = nrm(np.cross(q[3] - q[0], d))
                ve.append([q[0], q[3], q[5]])
                ve += [[q[i], q[i] + sd * w * 0.026 + (q[i + 1] - q[i]) * 0.8] for i in (1, 2, 3) for w in (-1, 1)]
    return cl(c, leaves("mantle", ls), lines("veins", ve, 0.0026, GREEN, 0.002, 12000))


@piece("wyrd_halo", "back", "Wyrdstone", "Circle of Standing Stones", 9500, light=TEAL, at=[(0, 0.2, 1.95), (-0.5, 0.2, 1.5), (0.5, 0.2, 1.5)], power=1.2)
def wyrd_halo():
    out, k = harness()
    c, s, ru, cr = V(0, 0.26, 1.5), Sdf(), Sdf(), []
    st = rgb("#676d6b")
    s.ell(k + V(0, 0.02, 0), (0.06, 0.025, 0.075), k=0.01, col=st)
    g = np.random.default_rng(8)
    for i in range(9):
        a = lerp(-2.25, 2.25, i / 8)
        o = V(math.sin(a), 0, math.cos(a))
        R = np.stack([V(math.cos(a), 0, -math.sin(a)), V(0, 1, 0), o], 1)
        L = 0.27 - 0.075 * abs(a) / 2.25 + (0.05 if i == 4 else 0)
        w = 0.05 - 0.008 * abs(a) / 2.25
        m = c + o * (0.42 + L * 0.5)
        b = Sdf().box(m, (w, 0.024, L * 0.5), R, round=0.012)
        s.ops += b.ops
        s.box(m + o * L * 0.46, (w * 0.72, 0.022, L * 0.12), R @ rot(y=g.uniform(-14, 14)), round=0.012, k=0.02, col=st)
        s.ops[-2] = s.ops[-2][:5] + (np.array(st * g.uniform(0.85, 1.15), np.float32),)
        for y in (-1, 1):
            for j in (-1, 0, 1):
                e = m + o * j * L * 0.26 + V(0, y * 0.0235, 0)
                runes(ru, [e], 0.0165, seed=i * 3 + j + 4, rad=0.0026, col=TEAL, spread=(1, 0, 0))
        cr.append((m - o * (L * 0.5 + 0.012), tuple(-o), 0.07, 0.0125, TEAL * 0.3, SPIRIT * 0.9))
    s.disp(lambda P: (fbm(P, 24, 4, 3) - 0.5) * 0.009)
    ob = S.body("stones", s, mat("stone"), 0.0048, 24000, DS.mossed(0.6, 16), uv=5)
    ring = lambda T, Q: c + np.stack([np.sin(lerp(-2.4, 2.4, T)) * (0.33 + 0.012 * Q), 0.0 * T, np.cos(lerp(-2.4, 2.4, T)) * (0.33 + 0.012 * Q)], -1)  # noqa: E731
    return out + bk(ob, on(ob, glow("runes", ru, 0.0024, 9000)), crystal("sparks", cr), sheet("ring", ring, lambda T, Q: SPIRIT, 90, 5, "ghost", 0.002, fade=lambda T, Q: np.sin(T * np.pi) ** 0.4))


@piece("bloom_wings", "back", "Nightbloom", "Petal Wings", 9000, 2048, light=ROSE, at=[(-0.45, 0.4, 1.5), (0.45, 0.4, 1.5), (0, 0.35, 1.0)])
def bloom_wings():
    out, k = harness(rgb("#3a2440"))
    out = list(out)
    dark, pale = rgb("#2a1440"), rgb("#9a62b8")
    col = lambda T, Q: mix(lerp(dark, pale, ss(0.0, 1.0, T)[..., None]), rgb("#e0a8d0"), ss(0.75, 1.0, np.abs(Q)) * 0.5)  # noqa: E731
    vein = lambda T, Q: ((np.abs(np.mod(Q * 2.6 / (0.45 + T) + 0.5, 1) - 0.5) < 0.036) & (T > 0.04) & (np.abs(Q) < 0.9) & (T < 0.93))  # noqa: E731
    for sx in (-1, 1):
        for L, W, up, z in ((0.78, 0.17, 1.02, 0.05), (0.8, 0.165, 0.42, 0.02), (0.64, 0.14, -0.2, -0.02), (0.5, 0.115, -0.8, -0.06)):
            w, pos = wing_sheet("petal", sx, k + V(sx * 0.012, 0.03, z), L, W, up, 0.05, col, "skin", scallop=0.02, power=0.95)
            out += bk(w, on(w, sheet("veins", pos, lambda T, Q: ROSE * lerp(1.0, 0.45, T)[..., None], 200, 170, "glow", 0.0017, vein, 0.0018)), on(w, sheet("edge", pos, lambda T, Q: ROSE, 200, 120, "glow", 0.0017, lambda T, Q: (np.abs(np.abs(Q) - 0.95) < 0.022) & (T > 0.15), 0.0018)))
    n = V(0, 1, 0.1)
    fl = petals(k + V(0, 0.03, 0), n, 0.11, 9, dark, pale, 0.45, 0.36) + petals(k + V(0, 0.036, 0), n, 0.085, 7, dark, pale, 0.8, 0.36, 0.3)
    return out + bk(leaves("flower", fl), leaves("light_flower", petals(k + V(0, 0.04, 0), n, 0.055, 6, ROSE * 0.5, ROSE, 1.1, 0.36), "glow"), orbs("heart", [(k + V(0, 0.065, 0), 0.013, rgb("#ffd0a0"))]))


# ------------------------------------------------------------------ and the odd ones

@piece("aurora_cape", "back", "Curiosities", "Aurora Veil", 5000, light=GREEN, at=AT, power=1.3)
def aurora_cape():
    def veil(k, spread, col0, col1, hem, seed):
        def pos(T, Q):
            a = Q * spread
            r = 0.17 + 0.05 * k + 0.17 * T ** 0.8 + 0.028 * np.sin(Q * 11 + seed + T * 3) * T ** 0.5
            return np.stack([np.sin(a) * r * 1.22, 0.02 + np.cos(a) * r * (0.62 + 0.6 * T), lerp(1.47 - 0.03 * k - 0.05 * np.abs(Q), hem + 0.06 * np.sin(Q * 9 + seed), T)], -1)
        return sheet("veil", pos, lambda T, Q: lerp(col0, col1, ss(0.1, 0.95, T)[..., None]), 24, 42, "ghost", 0.0012, fade=lambda T, Q: (0.35 + 0.6 * (0.5 + 0.5 * np.sin(Q * 16 + seed * 2 + T * 2.5)) ** 2) * ss(1.0, 0.55, T) * ss(0.0, 0.06, T) + 0.06)
    s = Sdf()
    f = Sdf().ell((0, 0.03, 1.41), (0.272, 0.14, 0.108), k=0.06)
    for q in (0, 1, 2):
        s.chain([tuple(S.hit(f, (0, 0.03, 1.455 + 0.006 * math.sin(a * 6 + q * 2.1)), (math.sin(a), math.cos(a), 0.0)) + V(0, 0.004 * math.cos(a * 6 + q * 2.1), 0)) for a in np.linspace(-2.0, 2.0, 25)], [0.0075] * 25, n=2, k=0.003, col=(ANCIENT, ANCIENT_L, D.ROOT)[q])
    st = [(V(math.sin(a) * 0.27, 0.03 + math.cos(a) * 0.14, 1.462), 0.008, SPIRIT) for a in np.linspace(-1.9, 1.9, 9)]
    return cl(bark("collar", s, 0.0036, 9000), orbs("stars", st, 8), veil(0, 1.5, GREEN, TEAL, 0.25, 0.0), veil(1, 1.35, TEAL, VIOLET, 0.42, 2.0), veil(2, 1.15, SPIRIT, ROSE * 0.8, 0.62, 4.1))


@piece("owl_spirit_wings", "back", "Curiosities", "Wings of the Great Owl Spirit", 9000, light=SPIRIT, at=[(-0.5, 0.4, 1.7), (0.5, 0.4, 1.7), (0, 0.4, 1.2)], power=1.2)
def owl_spirit_wings():
    out, k = harness()
    fe, bones = [], []
    g = np.random.default_rng(2)
    for sx in (-1, 1):
        arm = [k + V(sx * 0.03, 0.03, 0.02), k + V(sx * 0.2, 0.15, 0.2), k + V(sx * 0.42, 0.2, 0.42), k + V(sx * 0.66, 0.16, 0.52)]
        q = S.spline([tuple(p) for p in arm], 8)
        bones.append((arm, [0.022, 0.018, 0.013, 0.003], SPIRIT, SPIRIT))
        for row, (n, L0, L1, w, dy) in enumerate(((17, 0.4, 0.74, 0.036, 0.0), (15, 0.24, 0.4, 0.032, -0.016), (12, 0.13, 0.2, 0.027, -0.03))):
            for i in range(n):
                t = (i + 0.5) / n
                p = q[min(int(t * (len(q) - 1)), len(q) - 1)]
                a = lerp(-1.65, 0.05, t ** 1.35)
                d = V(sx * math.cos(a), 0.16, math.sin(a))
                fe.append(feather(p + V(0, dy, 0), d, (0, -1, 0.1), lerp(L0, L1, math.sin(t * 2.2)) * g.uniform(0.94, 1.06), w, lerp(TEAL, SPIRIT, 0.6), lerp(TEAL, MOONB, 0.4), V(0, 0.05, -0.04), i))
    s = Sdf().ell(k + V(0, 0.02, 0.0), (0.05, 0.025, 0.06), k=0.02, col=ANCIENT_L)
    return out + bk(bark("knot", s), ghost(leaves("feathers", fe, "bone"), lambda P: np.clip(1.0 - 0.45 * np.hypot(np.abs(P[:, 0]) - 0.2, P[:, 2] - 1.6), 0.25, 1)), ghost(S.spikes("arms", bones, mat("bone"), 8, 5)), orbs("gem", [(k + V(0, 0.05, 0.0), 0.02, SPIRIT)]))


@piece("lantern_pack", "back", "Curiosities", "Lantern Keeper's Bough", 11000, light=GOLD, at=[(-0.35, 0.3, 1.75), (0.35, 0.3, 1.75), (0, 0.3, 1.3)], power=1.3)
def lantern_pack():
    out, k = harness()
    s, fr, core, fl, ls, g = Sdf(), Sdf(), [], [], [], np.random.default_rng(4)
    trunk = [k + V(0, 0.05, -0.3), k + V(0.02, 0.07, -0.05), k + V(-0.02, 0.09, 0.22), k + V(0.01, 0.1, 0.48)]
    s.chain([tuple(p) for p in trunk], [0.03, 0.04, 0.034, 0.024], n=5, k=0.02, col=ANCIENT_L)
    for a in (-0.8, 0.0, 0.8):
        s.chain([tuple(trunk[0]), tuple(trunk[0] + V(math.sin(a) * 0.05, 0.01, -0.08)), tuple(trunk[0] + V(math.sin(a) * 0.09, 0.03, -0.16))], [0.02, 0.012, 0.002], k=0.012, col=D.ROOT)
    ends = []
    for sx, z, L, up in ((-1, 0.2, 0.42, 0.55), (1, 0.28, 0.46, 0.5), (-1, 0.42, 0.33, 0.9), (1, 0.46, 0.3, 1.1), (-1, 0.02, 0.3, 0.25), (1, 0.06, 0.28, 0.3)):
        p = k + V(0, 0.085, z)
        q = [p, p + V(sx * L * 0.45, 0.02, L * up * 0.55), p + V(sx * L * 0.85, 0.0, L * up * 0.72), p + V(sx * L * 1.05, -0.02, L * up * 0.6)]
        s.chain([tuple(v) for v in q], [0.022, 0.0155, 0.0105, 0.004], n=4, k=0.012, col=ANCIENT_L)
        ends += [(q[3], 0.042), (lerp(q[1], q[2], 0.4), 0.029)]
        for _ in range(9):
            v = lerp(q[1], q[3], g.random())
            ls.append(leaf(v, g.normal(0, 1, 3) + V(0, 0, 0.6), g.normal(0, 1, 3) + V(0, 0, 1), g.uniform(0.05, 0.075), 0.0175, LEAF_D, lerp(LEAF, rgb("#c2a640"), g.random() * 0.6), (0, 0, -0.015)))
    for i, (e, r) in enumerate(ends):
        c = e - V(0, 0, g.uniform(0.04, 0.1) + r * 1.45)
        fr.cone(e, c + V(0, 0, r * 1.45), 0.0025, k=0.001, col=A.BRASS)
        for z, w in ((1.3, 0.6), (-1.25, 0.62)):
            fr.ell(c + V(0, 0, r * z), (r * w, r * w, r * 0.2), k=0.003, col=A.BRASS * 0.8)
        for j in range(5):
            o = V(math.cos(j * 1.257), math.sin(j * 1.257), 0)
            fr.chain([tuple(c + o * r * 0.55 + V(0, 0, r * 1.25)), tuple(c + o * r), tuple(c + o * r * 0.58 - V(0, 0, r * 1.2))], [0.0034, 0.003, 0.0034], n=3, k=0.002, col=A.BRASS)
        core.append((c, r * 0.62, (GOLD, LIME, TEAL)[i % 3]))
    return out + bk(bark("bough", s, 0.0044, 18000, 0.9), S.body("frames", fr, mat("metal"), 0.003, 16000, A.wear(0.4, 28), uv=7), orbs("lights", core, 10), leaves("green", ls))


@piece("dragonfly_wings", "back", "Curiosities", "Dragonfly Glass", 6000, light=TEAL, at=[(-0.45, 0.35, 1.5), (0.45, 0.35, 1.5)])
def dragonfly_wings():
    out, k = harness(rgb("#24403a"))
    out = list(out)
    b = Sdf().chain([tuple(k + V(0, 0.02, 0.08)), tuple(k + V(0, 0.05, 0.0)), tuple(k + V(0, 0.06, -0.2)), tuple(k + V(0, 0.09, -0.5))], [0.022, 0.032, 0.0165, 0.011], k=0.015, col=rgb("#1f5a50"))
    b.disp(lambda P: np.abs(np.sin(P[..., 2] * 62)) * -0.0035)
    out += bk(S.body("abdomen", b, mat("chitin"), 0.004, 6000, D.dyed(rgb("#123028"), 14, 0.5), uv=6), orbs("rings", [(k + V(0, 0.082 - 0.0 * j, -0.12 - 0.075 * j), 0.0085, TEAL) for j in range(5)], 8))
    for sx in (-1, 1):
        for L, W, up, z in ((0.86, 0.085, 0.42, 0.04), (0.78, 0.1, 0.02, -0.02)):
            root = k + V(sx * 0.015, 0.04, z)
            gl, pos = wing_sheet("glass", sx, root, L, W, up, 0.03, lambda T, Q: mix(lerp(TEAL, MOONB, T[..., None]), VIOLET, ss(0.6, 1.0, T) * 0.6), "ghost", 50, 14, 0.0, fade=lambda T, Q: 0.5 + 0.4 * np.abs(Q), power=1.35)
            net = sheet("net", pos, lambda T, Q: lerp(TEAL, SPIRIT, 0.4), 260, 60, "glow", 0.0017, lambda T, Q: (np.abs(np.abs(Q) - 0.96) < 0.05) | (np.abs(Q - 0.25 * (1 - T)) < 0.035) | ((np.abs(np.mod(T * 17 + np.floor(Q * 3) * 0.5, 1) - 0.5) < 0.055) & (T > 0.05)) | (np.abs(np.mod(Q * 3, 1) - 0.5) < 0.05), 0.0006)
            out += bk(gl, net)
    return out

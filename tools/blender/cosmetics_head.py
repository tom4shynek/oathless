"""Masks, crowns, hoods and hats of cosmetics.py."""
import math

import numpy as np

import arms3d as A
import armor3d as D
import druid_sets as DS
import gear_magic as M
import sculpt as S
from arms3d import BONE, BONE_D, LEAF, LEAF_D, Loc, crystal, feather, frame, leaf, runes
from cosmetics import (AMBER, GOLD, GREEN, H, LIME, MOONB, ROSE, SPIRIT, TEAL, TOXIC, VIOLET, antler, bark, bone, brow, deer_skull, flame, ghost, glow, h, hollow, leaves, lines, on, orbs, piece, sheet, spirit, strap)
from creatures import mat, mix
from gear_magic import ANCIENT, ANCIENT_L, SILK, petals
from sculpt import Sdf, V, fbm, lerp, nrm, rgb, rot, smoothstep as ss

FACE = [(0, -0.22, 0.08)]
INK = rgb("#15131a")


def heads(*obs):
    return [("head", o) for o in obs]


def eye_pair(x, y, z, r, col, seg=10):
    return orbs("eyes", [(H(sx * x, y, z), r, col) for sx in (-1, 1)], seg)


def carved(name, s, col2, kind="wood", vox=0.0034, tris=16000, amount=0.5):
    return S.body(name, DS.rough(s, 55, 0.003), mat(kind), vox, tris, D.dyed(col2, 12, amount), uv=6)


# ------------------------------------------------------------------ the themes

@piece("stag_mask", "head", "Ghost Stag", "Mask of the White Stag", 7000, light=TEAL, at=FACE + [(0, 0, 2.1)])
def stag_mask():
    s = Sdf()
    L = Loc(s, H(0, -0.03, 0.02), rot(x=-4), 1.2)
    deer_skull(L)
    hollow(s, 0.013, 0.03)
    sk = bone("skull", s)
    it, tips = [], []
    ped = Sdf()
    for sx in (-1, 1):
        root = H(sx * 0.058, 0.0, 0.118)
        items, beam, _ = antler(root, sx, 1.0)
        it += items
        tips += [(V(*i[0][-1]), 0.006, SPIRIT) for i in items]
        ped.cone(root - V(sx * 0.01, 0, 0.03), root + V(sx * 0.03, 0.004, 0.02), 0.026, 0.024, k=0.01, col=BONE_D)
    an = ghost(S.spikes("antlers", it, mat("bone"), seg=8, steps=4), lambda P: 0.55 + 0.45 * ss(1.8, 2.2, P[:, 2]))
    S.set_colour(an.data, np.broadcast_to(SPIRIT, (len(an.data.vertices), 3)))
    cr = [S.creep(s, H(x, -0.12, z), d, 0.13, np.random.default_rng(k), 10, 0.45) for k, (x, z, d) in enumerate(((0.02, 0.1, (0.3, 0, 1)), (-0.03, 0.09, (-0.6, 0, 1)), (0.0, 0.05, (0, -1, -0.5)), (0.07, -0.03, (0, -1, -0.4)), (-0.07, -0.03, (0, -1, -0.4))))]
    return heads(sk, bone("pedicles", ped), lines("cracks", cr, 0.0034, TEAL, host=sk), orbs("eyes", [(L.p((sx * 0.058, -0.088, 0.025)), 0.0165, SPIRIT) for sx in (-1, 1)]), orbs("tips", tips, 6), an, strap())


@piece("glowcap_hat", "head", "Glowcap", "Glowcap Hat", 8000, light=TEAL, at=[(0, -0.2, 1.7), (0, 0.15, 1.75)], power=1.3)
def glowcap_hat():
    c = H(0, 0.012, 0.115)
    s = Sdf().ell(c, (0.245, 0.245, 0.17), k=0.02, col=rgb("#2d5a55"))
    s.ell(c + V(0.01, 0.01, 0.15), (0.09, 0.09, 0.07), k=0.08, col=rgb("#214640"))
    s.ell(c - V(0, 0, 0.045), (0.232, 0.232, 0.085), k=0.012, mode="-")
    s.clip(lambda P: c[2] - 0.02 + 0.012 * np.sin(np.arctan2(P[..., 0], P[..., 1]) * 5) - P[..., 2], k=0.01)
    i = D.skull(0.02, None)
    s.fn(i.eval, h - 0.2, h + 0.2, mode="-", k=0.003)

    def skin(P, N, q):
        r = np.hypot(P[:, 0], P[:, 1] - c[1])
        q = mix(q, rgb("#79a89a"), ss(0.15, 0.24, r) * 0.7)
        q = mix(q, rgb("#16302e"), ss(0.45, 0.7, fbm(P, 14, 4)) * 0.6)
        return mix(q, rgb("#c4d6c4"), ss(0.0, -0.4, N[:, 2]) * 0.7)
    cap = S.body("cap", s, mat("skin"), 0.0042, 18000, skin, uv=5)

    def gill(T, Q):
        a, r = Q * math.pi, lerp(0.1, 0.225, T)
        z = c[2] + 0.012 + 0.018 * np.sin(T * math.pi) + 0.007 * np.sin(a * 44)
        return np.stack([c[0] + np.sin(a) * r, c[1] - np.cos(a) * r, z], -1)
    gl = sheet("gills", gill, lambda T, Q: TEAL * (0.35 + 0.65 * (0.5 + 0.5 * np.sin(Q * math.pi * 44)))[..., None] * lerp(1.0, 0.55, T)[..., None], 10, 353, "glow", 0.001)
    g, spots = np.random.default_rng(3), Sdf()
    for k in range(26):
        a, u = g.uniform(0, 6.28), g.uniform(0.25, 0.95)
        d = nrm(V(math.sin(a) * u, math.cos(a) * u, 0.75))
        p = S.hit(s, c + V(0, 0, 0.02), d)
        r = g.uniform(0.008, 0.021)
        spots.ell(p, (r, r, r * 0.45), frame(s.normal(p[None])[0]), k=0.004, col=SPIRIT * 0.8)
    veil = []
    for k in range(22):  # threads with drops of light hang round the rim
        a = k / 22 * 2 * math.pi
        if abs(math.sin(a)) < 0.55 and math.cos(a) > 0:
            continue
        p = c + V(math.sin(a) * 0.222, -math.cos(a) * 0.222, 0.0)
        veil.append((p, 0.05 + 0.075 * g.random()))
    th = lines("threads", [[p, p - V(0, 0, L)] for p, L in veil], 0.0016, TEAL, 0.0016, 2500, 0.3)
    small = Sdf()
    for x, y, r, L in ((0.13, -0.09, 0.03, 0.06), (0.17, -0.03, 0.02, 0.045), (0.1, -0.13, 0.016, 0.035)):
        p = S.hit(s, c, nrm(V(x, y, 0.12)))
        M.mooncap(small, p - V(0, 0, 0.004), V(x * 2, y * 2, 1), L, r)
    return heads(cap, gl, glow("spots", spots, 0.0026, 2600), th, orbs("drops", [(p - V(0, 0, L), 0.0072, SPIRIT) for p, L in veil], 6), S.body("small_caps", small, mat("skin"), 0.0024, 4000, None, uv=6, width=0.003))


def moth_wing(root, sx, L, W, tilt, up, back=0.0, curl=0.25):
    """pos(t, s) of a rounded wing leaving root sideways and up."""
    root = V(*root)
    d, u = nrm(V(sx * math.cos(up), back, math.sin(up))), nrm(V(-sx * math.sin(up), tilt, math.cos(up)))

    def pos(T, Q):
        w = W * np.sin(np.pi * np.clip(T, 0.0, 1) ** 0.62) ** 0.7 * (1 + 0.05 * np.sin(T * 26)) + 0.001
        x = T * L
        return root + d * x[..., None] + u * (Q * w + 0.15 * L * T * T)[..., None] + V(0, 1, 0) * (curl * L * T * T - 0.02 * np.cos(Q * 1.5))[..., None]
    return pos


def luna(T, Q):
    """Pale green wing with a dark plum leading edge and veins."""
    c = lerp(rgb("#5f8f63"), rgb("#b8d69a"), ss(0.05, 0.9, T)[..., None])
    vein = np.abs(np.sin((np.arctan2(Q * 0.6, T + 0.15)) * 9))
    c = mix(c, rgb("#e3ecc0"), ss(0.16, 0.02, vein) * 0.8)
    c = mix(c, rgb("#4a2038"), ss(0.86, 0.95, Q) + ss(0.93, 0.985, T) * 0.6)
    return c


def eyespot(t0, q0, r, L, W):
    d = lambda T, Q: np.hypot((T - t0) * L, (Q - q0) * W)  # noqa: E731
    return lambda T, Q: (d(T, Q) < r) & ((d(T, Q) > r * 0.6) | (d(T, Q) < r * 0.32))


@piece("moth_mask", "head", "Luna Moth", "Luna Moth Mask", 8000, light=LIME, at=FACE)
def moth_mask():
    s = Sdf().ell(H(0, -0.03, 0.03), (0.098, 0.112, 0.082), k=0.03, col=rgb("#8d977a"))
    s.cone(H(0, -0.13, 0.03), H(0, -0.145, -0.05), 0.02, 0.006, k=0.03, col=rgb("#5a4a48"))
    s.ell(H(0.044, -0.118, 0.014), (0.03, 0.03, 0.022), rot(y=18), k=0.008, mode="-", sym=True)
    hollow(s, 0.013, 0.0)
    fuzz = S.body("face", s, mat("fur"), 0.0036, 9000, D.dyed(rgb("#4d3f45"), 16, 0.6), uv=6)
    out = [fuzz, orbs("eyes", [(H(sx * 0.047, -0.106, 0.014), 0.021, LIME) for sx in (-1, 1)], 12)]
    for sx in (-1, 1):
        for root, L, W, up, bk in ((H(sx * 0.05, -0.1, 0.05), 0.23, 0.075, 0.62, 0.32), (H(sx * 0.06, -0.09, 0.0), 0.15, 0.055, -0.25, 0.35)):
            pos = moth_wing(root, sx, L, W, 0.1, up, bk)
            out.append(sheet("wing", pos, luna, 70, 36, "cloth", 0.0014))
            out.append(on(out[-1], sheet("spot", pos, lambda T, Q: LIME, 90, 60, "glow", 0.0014, eyespot(0.6, 0.0, 0.02 if L > 0.2 else 0.012, L, W), 0.0016)))
        a = [H(sx * 0.02, -0.12, 0.085), H(sx * 0.05, -0.17, 0.17), H(sx * 0.11, -0.18, 0.25), H(sx * 0.19, -0.15, 0.3)]
        q = S.spline(a, 8)
        comb = []
        for i in range(3, len(q) - 1):  # feathered feelers
            t = nrm(q[i + 1] - q[i])
            for k in (-1, 1):
                e = nrm(np.cross(t, V(0, -1, 0)) * k + t * 0.7)
                comb.append([q[i], q[i] + e * 0.034 * math.sin(math.pi * (i + 2) / (len(q) + 3))])
        out += [lines("feelers", [a], 0.0042, LIME * 0.7, 0.002, 700), lines("combs", comb, 0.0016, LIME, 0.0014, 3000)]
    return heads(*out, strap())


@piece("raven_mask", "head", "Raven Omen", "Raven Omen Mask", 8000, light=VIOLET, at=FACE)
def raven_mask():
    s = Sdf().ell(H(0, -0.02, 0.045), (0.1, 0.112, 0.092), k=0.03, col=INK * 1.6)
    s.chain([tuple(H(0, -0.09, 0.03)), tuple(H(0, -0.18, 0.02)), tuple(H(0, -0.27, -0.02)), tuple(H(0, -0.315, -0.075))], [0.052, 0.04, 0.024, 0.004], k=0.035, col=INK * 2.2, squash=((1, 0, 0), 0.72))
    s.cone(H(0, -0.11, -0.02), H(0, -0.25, -0.05), 0.03, 0.007, k=0.012, col=INK * 1.6)
    s.ell(H(0.044, -0.108, 0.035), (0.026, 0.026, 0.018), rot(y=-16), k=0.008, sym=True, mode="-")
    hollow(s, 0.013, 0.02)
    face = S.body("beak", DS.rough(s, 60, 0.0025), mat("horn"), 0.0034, 14000, D.dyed(rgb("#2c2436"), 14, 0.5), uv=6)
    ru = Sdf()
    for sx in (-1, 1):
        for i, (y, z) in enumerate(((-0.165, 0.022), (-0.2, 0.012), (-0.232, -0.003))):
            runes(ru, [S.hit(s, H(0, y, z), (sx, 0, 0.15))], 0.0095 - 0.0012 * i, seed=i + 5, rad=0.0016, col=VIOLET, spread=(0, 1, 0))
    g, fe = np.random.default_rng(4), []
    base = D.skull(0.022, None)
    for row, (z, L, w) in enumerate(((0.05, 0.13, 0.019), (0.085, 0.16, 0.021), (0.12, 0.19, 0.021))):
        for a in np.linspace(-150, 150, 17 - row * 3) + g.uniform(-4, 4):
            r = math.radians(a)
            o = V(math.sin(r), -math.cos(r), 0)
            p = S.hit(base, H(0, 0.01, z), o + V(0, 0, 0.25 * row))
            if p[1] < h[1] - 0.075 and row < 2:
                continue
            fe.append(feather(p, o * 0.55 + V(0, 0.75, 0.5 + 0.35 * row), o + V(0, 0, 0.6), L * g.uniform(0.8, 1.15), w, INK, lerp(rgb("#2f2a3d"), rgb("#4b3a72"), g.random()), V(0, 0.05, -0.05), int(g.integers(99))))
    quills = [[f[0][1], f[0][6], f[0][11]] for f in fe[::3]]
    return heads(face, on(face, glow("runes", ru, 0.0013, 1500)), eye_pair(0.044, -0.098, 0.035, 0.0145, VIOLET), leaves("feathers", fe, "skin"), lines("quills", quills, 0.0024, VIOLET, 0.0018, 2600), strap())


@piece("heart_mask", "head", "Forest Heart", "Hollow Bark Visage", 8500, light=GOLD, at=FACE, power=1.2)
def heart_mask():
    s = Sdf().ell(H(0, -0.025, 0.015), (0.108, 0.118, 0.135), k=0.03, col=ANCIENT_L)
    s.ell(H(0, -0.045, -0.07), (0.098, 0.104, 0.108), k=0.03, col=ANCIENT_L)  # the jaw
    s.cone(H(0, -0.13, 0.05), H(0, -0.158, -0.02), 0.014, 0.02, k=0.02, col=ANCIENT_L)
    s.cone(H(0.015, -0.13, 0.05), H(0.085, -0.095, 0.075), 0.02, 0.015, k=0.02, col=ANCIENT, sym=True)

    def holes(P):  # slanted eyes and a splintered grin
        q = P - h
        x = np.abs(q[..., 0])
        e = np.hypot((x - 0.045) / 0.031, (q[..., 2] - 0.012 - (x - 0.045) * 0.5) / 0.0155) - 1
        m = np.abs(q[..., 2] + 0.062 - x * x * 7) - (0.0165 * np.clip(1 - x / 0.068, 0, 1) ** 0.5 - 0.0085 * np.abs((np.mod(q[..., 0] / 0.019, 1) - 0.5) * 2))
        return np.where(q[..., 1] < -0.03, np.minimum(e * 0.014, np.maximum(m, x - 0.068)), 0.05)
    s.fn(holes, H(-0.1, -0.2, -0.12), H(0.1, -0.03, 0.06), mode="-", k=0.004)
    s.disp(lambda P: -0.009 * (np.abs(np.sin((P[..., 0] + S.noise(P, 10, 2) * 0.06) * 75)) ** 0.5 - 0.5))
    hollow(s, 0.02, 0.02)
    wood = bark("bark", s, 0.0034, 20000)
    i = D.skull(0.0135, GOLD).ell(H(0, -0.045, -0.055), (0.077, 0.077, 0.095), k=0.04, col=GOLD)
    i.clip(lambda P: P[..., 1] - h[1] + 0.03, k=0.004)
    fire = S.body("inner_light", i, mat("glow"), 0.0055, 1800, lambda P, N, c: mix(c * 0.6, AMBER * 0.4, ss(0.35, 0.6, fbm(P, 22, 3))), uv=4, ao=0)
    it, ls, g = [], [], np.random.default_rng(3)
    for sx in (-1, 1):
        for x, y, z, d, L in ((0.045, -0.04, 0.125, (0.35, -0.1, 1), 0.24), (0.085, -0.02, 0.085, (0.9, 0.0, 0.8), 0.2), (0.018, -0.06, 0.135, (0.08, -0.25, 1), 0.15)):
            it += D.branch(H(sx * x, y, z) - V(0, 0, 0.012), (sx * d[0], d[1], d[2]), L, 0.0135, 3, int(z * 1000) + sx, ANCIENT, ANCIENT_L, spread=0.6)
    for b in it:
        e = V(*b[0][-1])
        for _ in range(2):
            ls.append(leaf(e - V(0, 0, 0.012), g.normal(0, 0.6, 3) + V(0, 0, 0.6), g.normal(0, 1, 3), g.uniform(0.03, 0.05), 0.0115, rgb("#7a5a14"), rgb("#e0b23c"), (0, 0, -0.01)))
    cr = [S.creep(s, H(x, -0.1, z), (x * 4, 0, 1), 0.1, np.random.default_rng(k), 9, 0.4) for k, (x, z) in enumerate(((0.03, 0.06), (-0.03, 0.06), (0.07, -0.02), (-0.07, -0.02), (0, 0.08)))]
    return heads(wood, fire, S.spikes("branches", it, mat("bark"), 7, 4), leaves("gold", ls), lines("cracks", cr, 0.0036, GOLD, host=wood), orbs("sparks", [(V(*b[0][-1]), 0.0055, GOLD) for b in it[::2]], 6))


def vines(base, n, L, r, seed, col, z=(-0.09, 0.14), front=0.02, out=0.004):
    g, s, paths = np.random.default_rng(seed), Sdf(), []
    for i in range(n):
        a = g.uniform(-2.6, 2.6)
        p = S.hit(base, H(0, 0.0, g.uniform(*z)), (math.sin(a), -math.cos(a), 0))
        q = S.creep(base, p, (math.cos(a) * g.choice([-1, 1]), math.sin(a), g.uniform(-0.6, 0.6)), L * g.uniform(0.7, 1.2), g, 14, 0.28, out)
        s.chain([tuple(x) for x in q], [r * (1.1 - 0.6 * k / 13) for k in range(len(q))], n=2, k=0.004, col=col * g.uniform(0.8, 1.3))
        paths.append(q)
    return s, paths


@piece("blight_helm", "head", "Blight Thorn", "Bramble Helm", 9000, light=TOXIC, at=FACE)
def blight_helm():
    b = D.skull(0.022, None).ell(H(0, -0.045, -0.045), (0.084, 0.085, 0.09), k=0.04)
    hole = Sdf().ell(H(0.036, -0.12, 0.008), (0.03, 0.05, 0.016), rot(y=-14), k=0.004, sym=True)
    s, paths = vines(b, 34, 0.36, 0.0098, 5, rgb("#2f3a26"))
    s.fn(hole.eval, H(-0.09, -0.19, -0.04), H(0.09, -0.05, 0.05), mode="-", k=0.005)
    g, th, tips = np.random.default_rng(8), [], []
    for q in paths:
        for i in range(2, len(q) - 1, 3):
            n = b.normal(q[i][None])[0]
            if hole.eval(q[i][None])[0] < 0.012:
                continue
            L = g.uniform(0.018, 0.04)
            d = nrm(n + g.normal(0, 0.3, 3))
            th.append(([q[i], q[i] + d * L * 0.5, q[i] + d * L + V(0, 0, 0.005)], [0.0062, 0.0042, 0.0005], rgb("#2a3320"), rgb("#9aa84a")))
    for k, a in enumerate(np.linspace(-165, 165, 13)):  # a crown of great thorns
        r = math.radians(a)
        o = V(math.sin(r), -math.cos(r), 0)
        p = S.hit(b, H(0, 0.015, 0.09), o)
        L = 0.17 if k % 2 == 0 else 0.1
        e = p + o * L * 0.35 + V(0, 0, L)
        th.append(([p - o * 0.012, p + o * L * 0.38 + V(0, 0, L * 0.4), e], [0.0155, 0.011, 0.0008], rgb("#262f1d"), rgb("#6f7a34")))
        tips.append(([p + o * L * 0.385 + V(0, 0, L * 0.5), lerp(p + o * L * 0.38 + V(0, 0, L * 0.42), e, 0.6), e + V(0, 0, 0.004)], [0.0085, 0.0062, 0.0008], TOXIC * 0.6, TOXIC))
    inner = D.skull(0.0145, INK * 0.6).ell(H(0, -0.045, -0.05), (0.079, 0.081, 0.09), k=0.04, col=INK * 0.6).ell(H(0, -0.115, -0.015), (0.021, 0.036, 0.034), k=0.02, col=INK * 0.6)
    inner.clip(lambda P: h[2] - 0.13 - P[..., 2])
    return heads(S.body("vines", s, mat("bark"), 0.0034, 30000, D.dyed(rgb("#4d5a26"), 20, 0.5), uv=7), S.body("dark", inner, mat("cloth"), 0.006, 3000, None, uv=5), S.spikes("thorns", th, mat("horn"), 5, 2),
                 S.spikes("thorn_tips", tips, mat("glow"), 6, 3), lines("sap", [q[2:9] for q in paths[::3]], 0.0044, TOXIC, 0.0022, 3500, host=None), eye_pair(0.036, -0.108, 0.008, 0.0155, TOXIC))


@piece("wolf_mask", "head", "Moon Wolf", "Moonhowl Mask", 8000, light=MOONB, at=FACE + [(0, 0.15, 1.95)])
def wolf_mask():
    s, col = Sdf(), rgb("#77808c")
    L = Loc(s, H(0, -0.045, 0.04), rot(x=6), 1.06)
    A.wolf_head(L, col, rgb("#2d323b"), rgb("#aab0b6"))
    hollow(s, 0.013, 0.025)
    ob = carved("wolf", s, rgb("#3c424d"), "wood", 0.0033, 20000, 0.55)
    paths = []
    for sx in (-1, 1):
        for pts in (((0.03, 0.09), (0.05, 0.12), (0.06, 0.16)), ((0.075, 0.02), (0.09, 0.05), (0.095, 0.09)), ((0.082, -0.02), (0.1, 0.0), (0.105, 0.03))):
            paths.append([S.hit(s, H(0, 0.0, 0.03), nrm(V(sx * x, -0.075, z - 0.03))) for x, z in pts])
        paths.append([S.hit(s, H(0, y, 0.0), (sx * 0.8, 0, 0.6)) for y in (-0.15, -0.19, -0.23, -0.27)])
    a = np.linspace(0.6, 5.7, 14)
    moon = [S.hit(s, H(0, 0.0, 0.05), nrm(V(math.sin(t) * 0.022, -0.1, 0.055 - math.cos(t) * 0.022))) for t in a]
    man = []
    g = np.random.default_rng(2)
    for k in range(26):  # a mane of moonlight
        an = lerp(-1.9, 1.9, k / 25)
        p = H(math.sin(an) * 0.1, 0.055 + 0.02 * g.random(), 0.045 + math.cos(an) * 0.1)
        q, r = flame(p, (math.sin(an) * 0.9, 1.0, math.cos(an) * 0.6 + 0.1), g.uniform(0.15, 0.27), 0.0165, k, 0.12)
        man.append((q, r, MOONB, SPIRIT))
    return heads(ob, S.spikes("teeth", A.teeth(L), mat("bone"), 5, 2), lines("marks", paths, 0.0036, MOONB, host=ob), lines("moon", [moon], 0.005, MOONB, host=ob, taper=0.1), orbs("eyes", [(L.p((sx * 0.049, -0.088, 0.021)), 0.0145, SPIRIT) for sx in (-1, 1)]),
                 ghost(S.spikes("mane", man, mat("bone"), 6, 3), lambda P: 0.9 - 0.75 * ss(0.05, 0.3, P[:, 1])), strap())


@piece("fox_mask", "head", "Foxfire", "Foxfire Mask", 7500, light=AMBER, at=FACE + [(0, 0.1, 1.95)])
def fox_mask():
    s, pale = Sdf(), rgb("#d9cdb4")
    L = Loc(s, H(0, -0.03, 0.03))
    L.ell((0, 0, 0), (0.104, 0.108, 0.09), k=0.04, col=pale)
    L.ell((0.07, -0.02, -0.04), (0.042, 0.06, 0.05), k=0.04, col=pale, sym=True)
    L.cone((0, -0.08, -0.01), (0, -0.21, -0.052), 0.05, 0.012, k=0.045, col=pale)
    L.ell((0, -0.222, -0.05), (0.013, 0.011, 0.01), k=0.004, col=INK)
    L.cone((0.062, 0.0, 0.055), (0.1, 0.012, 0.21), 0.044, 0.006, k=0.025, col=pale, sym=True, squash=((0, 1, 0), 0.45))
    L.cone((0.066, -0.025, 0.075), (0.097, -0.008, 0.185), 0.026, 0.003, k=0.006, sym=True, mode="-")
    s.fn(lambda P: np.where(P[..., 1] < h[1] - 0.06, (np.hypot((np.abs(P[..., 0] - h[0]) - 0.046) / 0.031, (P[..., 2] - h[2] - 0.02 - (np.abs(P[..., 0]) - 0.046) * 0.75) / 0.0105) - 1) * 0.0105, 0.05), H(-0.1, -0.2, -0.03), H(0.1, -0.05, 0.07), mode="-", k=0.002)
    hollow(s, 0.013, 0.01)

    def lacquer(P, N, c):
        q = P - h
        x = np.abs(q[:, 0])
        c = mix(c, rgb("#8f3513"), ss(0.0, 0.012, q[:, 2] - 0.055 - x * 0.35 + 0.012 * np.sin(x * 90)) * 0.92)
        c = mix(c, rgb("#8f3513"), ss(0.004, 0.0, np.abs(np.abs(q[:, 2] + 0.035 - (x - 0.06) * 0.7) - 0.013) - 0.0035) * (x > 0.045) * 0.9)
        return mix(c * (0.75 + 0.45 * fbm(P, 30, 3))[:, None], rgb("#4a3a28"), ss(0.55, 0.75, fbm(P, 13, 4, 2)) * 0.6)
    ob = S.body("fox", s, mat("wood"), 0.0032, 16000, lacquer, uv=6, ao=0.75)
    marks = [[S.hit(s, H(0, -0.02, 0.03), nrm(V(sx * x, -0.1, z - 0.03))) for x, z in ((0.0, 0.062), (0.016, 0.09), (0.0, 0.12))] for sx in (-1, 1)]
    fl = []
    for sx in (-1, 1):
        for k, (x, y, z, d, l) in enumerate(((0.095, 0.0, 0.2, (0.4, 0.3, 1), 0.13), (0.108, 0.02, 0.05, (0.8, 0.9, 0.5), 0.16), (0.11, 0.0, 0.0, (0.9, 0.9, 0.1), 0.14), (0.07, 0.03, 0.12, (0.2, 1, 0.8), 0.18), (0.09, 0.03, -0.04, (0.8, 1.0, -0.2), 0.12))):
            for j in range(2):
                q, r = flame(H(sx * x, y, z - 0.01), (sx * d[0], d[1] + j * 0.4, d[2]), l * (1 - 0.25 * j), 0.0175, k * 7 + j, 0.35)
                fl.append((q, r, GOLD, AMBER))
    fire = ghost(S.spikes("foxfire", fl, mat("bone"), 7, 3), lambda P: 0.85)
    return heads(ob, orbs("eyes", [(H(sx * 0.046, -0.094, 0.02), 0.02, GOLD) for sx in (-1, 1)]), lines("marks", marks, 0.0042, AMBER, host=ob, taper=0.3), fire, strap(0.0, rgb("#7a2a14")))


@piece("verdant_mask", "head", "Verdant King", "Face of the Green Man", 9500, light=GREEN, at=FACE)
def verdant_mask():
    s = Sdf().ell(H(0, -0.03, 0.01), (0.098, 0.108, 0.13), k=0.03, col=LEAF_D * 0.9)
    s.cone(H(0, -0.12, 0.04), H(0, -0.152, -0.022), 0.012, 0.019, k=0.02, col=LEAF_D)
    s.cone(H(0.016, -0.128, 0.05), H(0.075, -0.1, 0.06), 0.015, 0.011, k=0.015, col=LEAF_D, sym=True)
    s.ell(H(0.04, -0.13, 0.014), (0.026, 0.03, 0.013), rot(y=-10), k=0.008, sym=True, mode="-")
    s.cone(H(-0.03, -0.14, -0.068), H(0.03, -0.14, -0.068), 0.0065, k=0.006, mode="-")
    hollow(s, 0.013, 0.0)
    ob = S.body("green_face", s, mat("skin"), 0.0036, 10000, D.dyed(LEAF * 0.8, 14, 0.6), uv=6)
    g, ls, ve = np.random.default_rng(9), [], []
    for ring, (n, r0, L, w, tilt) in enumerate(((13, 0.055, 0.085, 0.024, 0.55), (17, 0.085, 0.115, 0.03, 0.2), (17, 0.1, 0.155, 0.036, -0.15))):
        for i in range(n):
            a = (i + 0.5 * (ring % 2)) / n * 2 * math.pi
            d = V(math.sin(a), 0, math.cos(a) * 1.15)
            p = S.hit(s, H(0, -0.02, 0.005), nrm(d * r0 / 0.09 + V(0, -0.75 + 0.3 * ring, 0)))
            q = p - h
            if ring == 0 and (abs(q[0]) > 0.012 and abs(q[2] - 0.012) < 0.03 or (abs(q[0]) < 0.045 and -0.1 < q[2] < -0.03)):
                continue
            l = L * g.uniform(0.85, 1.2) * (1.2 if ring == 2 and math.cos(a) > 0.4 else 1.0)
            dd = nrm(d + V(0, -tilt, 0))
            col = lerp(LEAF, rgb("#a8b83c"), g.random() * 0.7)
            it = leaf(p - dd * 0.012, dd, (d[0] * 0.3, -1, d[2] * 0.3), l, w, LEAF_D, col, V(0, 0.05 * l / 0.1, 0) + g.normal(0, 0.006, 3))
            ls.append(it)
            ve.append([np.array(x) + V(0, -0.0022, 0) for x in (it[0][0], it[0][3], it[0][5])])
    return heads(ob, eye_pair(0.04, -0.108, 0.014, 0.0165, GREEN), leaves("mane", ls), lines("veins", ve, 0.0024, GREEN, 0.0018, 5000), strap())


@piece("wyrd_helm", "head", "Wyrdstone", "Wyrdstone Visage", 8000, light=TEAL, at=FACE + [(0, 0, 2.0)])
def wyrd_helm():
    st = rgb("#6d7370")
    s = Sdf().box(H(0, -0.03, 0.015), (0.098, 0.105, 0.135), round=0.055, k=0.02, col=st)
    s.box(H(0, -0.135, 0.02), (0.014, 0.018, 0.07), rot(x=-8), round=0.006, k=0.01, col=st)
    s.box(H(0, -0.13, 0.066), (0.082, 0.018, 0.013), round=0.006, k=0.012, col=st)
    s.box(H(0.046, -0.13, 0.026), (0.028, 0.05, 0.012), rot(y=-6), round=0.004, k=0.004, sym=True, mode="-")
    for x in (-0.036, -0.018, 0.0, 0.018, 0.036):
        s.box(H(x, -0.13, -0.075), (0.0042, 0.05, 0.026), round=0.002, k=0.002, mode="-")
    s.disp(lambda P: (fbm(P, 22, 4, 3) - 0.5) * 0.012 + np.maximum(S.noise(P, 38, 6) - 0.7, 0) * 0.02)
    hollow(s, 0.0135, 0.03)
    ob = S.body("stone", s, mat("stone"), 0.0034, 18000, DS.mossed(0.6, 16), uv=5)
    ru = Sdf()
    for i, (x, z) in enumerate(((0.0, 0.112), (-0.045, 0.1), (0.045, 0.1), (-0.07, -0.03), (0.07, -0.03), (-0.066, -0.075), (0.066, -0.075))):
        runes(ru, [S.hit(s, H(x, 0, z), (0, -1, 0))], 0.014, seed=i + 2, rad=0.0024, col=TEAL, spread=(1, 0, 0))
    g, cr = np.random.default_rng(6), []
    for i in range(15):
        a = lerp(-1.25, 1.25, i / 14)
        k = 1 - abs(a) / 2.2
        p = S.hit(s, H(0, 0.0, 0.05), (math.sin(a), g.uniform(-0.25, 0.25), math.cos(a)))
        cr.append((p - V(0, 0, 0.008), (math.sin(a) * 0.9, g.uniform(-0.2, 0.3), math.cos(a) + 0.35), g.uniform(0.1, 0.2) * k + 0.03, g.uniform(0.013, 0.021) * (0.5 + k * 0.6), TEAL * 0.25, SPIRIT * 0.9))
    return heads(ob, on(ob, glow("runes", ru, 0.0018, 3000)), crystal("crystals", cr), orbs("eyes", [(H(sx * 0.046, -0.1, 0.026), 0.017, TEAL) for sx in (-1, 1)]), strap())


@piece("bloom_crown", "head", "Nightbloom", "Nightbloom Crown", 9500, light=ROSE, at=[(0, -0.22, 1.85), (0, 0.2, 1.8)])
def bloom_crown():
    ring = brow(0.02, 0.075, 25)
    s = Sdf()
    for k in range(3):
        s.chain([tuple(p + nrm((p - h) * V(1, 1, 0)) * 0.006 * math.cos(j * 1.3 + k * 2.1) + V(0, 0, 0.011 * math.sin(j * 1.3 + k * 2.1))) for j, p in enumerate(ring)], [0.0062] * 25, k=0.003, col=(ANCIENT, ANCIENT_L, LEAF_D)[k])
    g, fl, inner, hearts, ls, vi, buds = np.random.default_rng(4), [], [], [], [], [], []
    for j in range(24):
        p = ring[j]
        n = nrm((p - h) * V(1, 1, 0) + V(0, 0, 0.055))
        front = max(0.0, -n[1])
        if j % 2 == 0:
            r = 0.036 + 0.026 * front
            fl += petals(p + n * 0.01 + V(0, 0, 0.012 * front), n, r, 7, rgb("#2c1740"), rgb("#8a5ab0"), 0.55, 0.42, j)
            inner += petals(p + n * 0.012 + V(0, 0, 0.012 * front), n, r * 0.62, 5, ROSE * 0.5, ROSE, 0.9, 0.38, j + 0.4)
            hearts.append((p + n * (0.016 + r * 0.25) + V(0, 0, 0.012 * front), r * 0.17, rgb("#ffd0a0")))
        else:
            ls.append(leaf(p, n * 0.7 + V(0, 0, 0.9 * (1 if j % 4 == 1 else -0.6)), n, g.uniform(0.05, 0.075), 0.015, LEAF_D, LEAF * 0.7, n * 0.01))
        if n[1] > -0.35 and j % 2:  # strands of buds fall down the back
            L = g.uniform(0.18, 0.34)
            e = p + n * 0.02
            vi.append([p, e - V(0, 0, L * 0.3), e + n * 0.012 - V(0, 0, L * 0.7), e - V(0, 0, L)])
            buds += [(lerp(vi[-1][1], vi[-1][3], q) + V(0, 0, 0), 0.0075 - 0.002 * q, ROSE) for q in (0.15, 0.55, 1.0)]
    vs = Sdf()
    for v in vi:
        vs.chain([tuple(x) for x in v], [0.0026] * 4, k=0.002, col=LEAF_D)
    return heads(bark("wreath", s, 0.0032, 9000), leaves("petals", fl), leaves("light_petals", inner, "glow"), orbs("hearts", hearts, 8), leaves("green", ls), S.body("strands", vs, mat("wood"), 0.0022, 3000, None, uv=6), orbs("buds", buds, 6))


# ------------------------------------------------------------------ and the odd ones

@piece("owl_mask", "head", "Curiosities", "Watcher of the Old Wood", 9000, light=GOLD, at=FACE)
def owl_mask():
    s = Sdf().ell(H(0, -0.02, 0.03), (0.105, 0.11, 0.11), k=0.03, col=rgb("#6b5640"))
    s.chain([tuple(H(0, -0.11, 0.03)), tuple(H(0, -0.155, 0.01)), tuple(H(0, -0.16, -0.035))], [0.018, 0.015, 0.003], k=0.012, col=rgb("#2a2420"))
    s.ell(H(0.047, -0.115, 0.03), (0.032, 0.026, 0.032), k=0.008, sym=True, mode="-")
    hollow(s, 0.013, 0.01)
    ob = S.body("owl", s, mat("fur"), 0.0038, 8000, D.dyed(rgb("#3a2d20"), 14, 0.6), uv=6)
    g, fe = np.random.default_rng(5), []
    for sx in (-1, 1):
        e = H(sx * 0.047, -0.112, 0.03)
        for ring, (n, r, L) in enumerate(((20, 0.031, 0.055), (22, 0.05, 0.08))):
            for i in range(n):
                a = i / n * 2 * math.pi
                d = V(math.sin(a), 0, math.cos(a))
                if d[0] * sx < -0.6 and ring:
                    continue
                fe.append(feather(e + d * r + V(0, 0.012 + 0.02 * ring + 0.03 * max(d[0] * sx, 0), 0), d + V(0, 0.25 + 0.35 * ring, 0), (d[0] * 0.4, -1, d[2] * 0.4), L * g.uniform(0.85, 1.15), 0.0105 + 0.003 * ring, rgb("#d8c7a0") if ring == 0 else rgb("#54402a"), rgb("#7c6242") if ring == 0 else rgb("#b59a70"), V(0, 0.012, 0), i))
        for i in range(6):  # ear tufts
            fe.append(feather(H(sx * (0.055 + 0.007 * i), -0.07 + 0.012 * i, 0.12), V(sx * (0.35 + 0.09 * i), 0.15, 1), (0, -1, 0.2), 0.15 - 0.012 * i, 0.0145, rgb("#33271b"), rgb("#8c7048"), V(sx * 0.02, 0.01, 0), i))
    pupils = Sdf()
    for sx in (-1, 1):
        pupils.ell(H(sx * 0.047, -0.125, 0.03), (0.0105, 0.006, 0.0125), k=0.001, col=INK)
    return heads(ob, orbs("eyes", [(H(sx * 0.047, -0.098, 0.03), 0.0285, GOLD) for sx in (-1, 1)], 14), S.body("pupils", pupils, mat("wet"), 0.002, 500, None, uv=5, ao=0), leaves("feathers", fe, "skin"), strap())


@piece("widow_mask", "head", "Curiosities", "Widow's Eight Eyes", 7500, light=VIOLET, at=FACE)
def widow_mask():
    s = Sdf().ell(H(0, -0.025, 0.02), (0.1, 0.112, 0.125), k=0.03, col=rgb("#231d2a"))
    s.cone(H(0.022, -0.12, -0.06), H(0.03, -0.16, -0.11), 0.021, 0.013, k=0.015, col=rgb("#3a2c44"), sym=True)
    eyes = [(0.026, -0.135, 0.035, 0.019), (0.064, -0.11, 0.045, 0.0145), (0.032, -0.125, 0.078, 0.011), (0.068, -0.095, 0.085, 0.0085)]
    for x, y, z, r in eyes:
        s.ell(H(x, y + 0.005, z), (r * 1.35, r * 1.3, r * 1.35), k=0.008, col=rgb("#3a2c44"), sym=True)
        s.ell(H(x, y - r * 0.9, z), (r * 1.02, r * 1.2, r * 1.02), k=0.003, sym=True, mode="-")
    hollow(s, 0.013, 0.02)
    ob = S.body("chitin", s, mat("chitin"), 0.0033, 14000, D.dyed(rgb("#4a3860"), 18, 0.5), uv=6)
    legs, fang = [], []
    for sx in (-1, 1):
        fang.append(([H(sx * 0.03, -0.162, -0.11), H(sx * 0.026, -0.172, -0.145), H(sx * 0.012, -0.158, -0.175)], [0.0105, 0.0075, 0.0008], rgb("#1a1520"), VIOLET))
        for k, (a, L) in enumerate(((0.35, 0.23), (0.8, 0.26), (1.25, 0.25), (1.75, 0.2))):
            p = H(sx * math.sin(a) * 0.088, 0.0, 0.02 + math.cos(a) * 0.1)
            o = V(sx * math.sin(a), 0.1, math.cos(a))
            legs.append(([p, p + o * L * 0.5 + V(0, -0.02, 0.04), p + o * L * 0.85 + V(0, -0.09, 0.02), p + o * L * 0.95 + V(0, -0.17, -0.05)], [0.0125, 0.0095, 0.0065, 0.0008], rgb("#1c1722"), rgb("#6a4c94")))
    g = Sdf()
    for z, w in ((0.13, 0.02), (0.105, 0.012)):
        g.chain([tuple(S.hit(s, H(x, 0, z), (0, -1, 0.1))) for x in (-w, 0, w)], [0.003, 0.0045, 0.003], k=0.002, col=VIOLET)
    return heads(ob, orbs("eyes", [(H(sx * x, y - 0.001, z), r * 0.98, lerp(VIOLET, ROSE, 0.2)) for x, y, z, r in eyes for sx in (-1, 1)]), S.spikes("legs", legs, mat("chitin"), 7, 4), S.spikes("fangs", fang, mat("glow"), 6, 3), on(ob, glow("mark", g, 0.002, 500)), strap())


@piece("lantern_head", "head", "Curiosities", "Will-o'-Wisp Lantern", 8000, light=GOLD, at=[(0, -0.05, 1.69), (0, -0.3, 1.7)], power=2.0, hides=["Head"])
def lantern_head():
    c = H(0, 0.01, 0.03)
    s = Sdf()
    for k in range(11):  # a cage of roots where a head should be
        a, tw = k / 11 * 2 * math.pi, 0.55 * (1 if k % 2 else -1)
        pts = [(math.sin(a) * 0.05, -math.cos(a) * 0.05, -0.185)]
        for q in np.linspace(0.08, 1, 8):
            th = math.pi * (1 - q)
            b = a + tw * q
            r = 0.137 * math.sin(th) ** 0.8 + 0.012
            pts.append((math.sin(b) * r, -math.cos(b) * r, math.cos(th) * 0.155))
        s.chain([tuple(c + V(*p)) for p in pts], [0.0125, 0.011, 0.0095, 0.009, 0.0085, 0.008, 0.008, 0.009, 0.01], n=3, k=0.008, col=ANCIENT_L if k % 2 else D.ROOT)
    s.ell(c + V(0, 0, 0.16), (0.042, 0.042, 0.026), k=0.02, col=ANCIENT)
    s.ell(c + V(0, 0, -0.19), (0.066, 0.068, 0.04), k=0.02, col=ANCIENT)
    s.chain([tuple(c + V(0, 0, 0.165)), tuple(c + V(0.012, 0, 0.21)), tuple(c + V(-0.015, 0, 0.25)), tuple(c + V(-0.055, 0, 0.255)), tuple(c + V(-0.065, 0, 0.225))], [0.02, 0.014, 0.011, 0.008, 0.003], k=0.008, col=ANCIENT_L)
    fire = Sdf()
    for k in range(7):
        q, r = flame(c + V(0.025 * math.sin(k * 0.9), 0.025 * math.cos(k * 0.9), -0.06), (0.2 * math.sin(k * 2.4), 0.2 * math.cos(k * 2.4), 1), 0.17 - 0.012 * k, 0.034, k, 0.1)
        fire.chain(q, r, n=2, k=0.02, col=GOLD)
    core = Sdf().ell(c - V(0, 0, 0.03), (0.042, 0.042, 0.05), k=0.02, col=GOLD).cone(c - V(0, 0, 0.02), c + V(0, 0, 0.055), 0.03, 0.004, k=0.02, col=GOLD)
    face = [orbs("eyes", [(c + V(sx * 0.032, -0.05, 0.005), 0.0125, rgb("#fff0c0")) for sx in (-1, 1)])]
    ls = [leaf(c + V(-0.01, 0, 0.215), (sx, -0.3, 0.6), (0, -1, 0.4), 0.07, 0.02, LEAF_D, LEAF, (0, 0, -0.03)) for sx in (-1, 1)]
    return heads(bark("cage", s, 0.0034, 22000), glow("core", core, 0.004, 1200), spirit("wisp", fire, GOLD, 0.005, 2200, lambda P: 0.8 - 0.4 * ss(1.72, 1.85, P[:, 2])), leaves("stalk", ls), *face)


@piece("void_hood", "head", "Curiosities", "Hood of the Hollow One", 9000, light=TEAL, at=[(0, -0.2, 1.68)], hides=["Head"])
def void_hood():
    out, o, ring = DS.hood(rgb("#1d2a24"), rgb("#0d1512"), rgb("#33463a"), rgb("#16201a"), 1.5, 0.0075, 0.03)
    dark = D.skull(0.012, INK * 0.12)
    dark.ell(H(0, -0.02, -0.08), (0.08, 0.075, 0.1), k=0.04, col=INK * 0.12)
    dark.chain([tuple(H(0, 0.02, -0.1)), (0, 0.016, 1.5), (0, 0.018, 1.44)], [0.085, 0.11, 0.14], k=0.04, col=INK * 0.12)
    dark.ell(H(0, -0.135, 0.0), (0.075, 0.07, 0.12), k=0.03, mode="-")
    eyes = Sdf()
    for sx in (-1, 1):
        eyes.chain([tuple(H(sx * 0.014, -0.07, -0.002)), tuple(H(sx * 0.034, -0.072, 0.006)), tuple(H(sx * 0.054, -0.066, 0.02))], [0.0035, 0.0085, 0.0015], k=0.004, col=SPIRIT)
    sm = []
    for k in range(10):
        a = lerp(-1.0, 1.0, k / 9)
        q, r = flame(H(math.sin(a) * 0.06, -0.075, -0.11 + 0.02 * math.cos(k)), (math.sin(a) * 0.5, -0.5, -0.5), 0.12, 0.013, k, 0.55)
        sm.append((q, r, TEAL, SPIRIT))
    hem = [[S.hit(o, (0, 0.02, z), (math.sin(r), -math.cos(r), 0)) for z in (1.49, 1.53, 1.57)] for r in np.linspace(-2.6, 2.6, 13)]
    main = out[0][1]
    return out + [("head", S.body("dark", dark, mat("cloth"), 0.006, 3000, None, uv=4, ao=0)), ("head", glow("eyes", eyes, 0.0016, 1200)), ("head", ghost(S.spikes("breath", sm, mat("bone"), 6, 3), lambda P: 0.55)),
                  ("hood", lines("hem_light", hem, 0.004, TEAL, 0.0028, 2600, host=main))]


@piece("firefly_halo", "head", "Curiosities", "Firefly Halo", 6500, light=LIME, at=[(0, 0.05, 1.95), (0, -0.2, 1.8)], power=1.2)
def firefly_halo():
    s, c = Sdf(), H(0, 0.1, 0.085)
    R = 0.205
    for k in range(3):
        s.chain([tuple(c + V(math.sin(a) * (R + 0.009 * math.cos(a * 7 + k * 2.1)), 0.009 * math.sin(a * 7 + k * 2.1), math.cos(a) * (R + 0.009 * math.cos(a * 7 + k * 2.1)))) for a in np.linspace(0, 2 * math.pi, 40)], [0.0062] * 40, n=2, k=0.004, col=(ANCIENT, ANCIENT_L, D.ROOT)[k])
    for sx in (-1, 1):
        s.chain([tuple(H(sx * 0.08, 0.0, 0.07)), tuple(H(sx * 0.11, 0.05, 0.05)), tuple(H(sx * 0.17, 0.095, 0.0))], [0.007, 0.0075, 0.007], k=0.006, col=ANCIENT_L)
    s.chain([tuple(p) for p in brow(0.016, 0.07, 17, -110, 110)], [0.0075] * 17, k=0.004, col=ANCIENT_L)
    it, ls, fl, g = [], [], [], np.random.default_rng(8)
    for k in range(15):
        a = lerp(-2.2, 2.2, k / 14)
        o = V(math.sin(a), 0, math.cos(a))
        L = 0.075 + 0.05 * (k % 2) + 0.06 * max(math.cos(a), 0)
        p = c + o * R
        it.append(([p, p + o * L * 0.55 + V(0, 0.01, 0), p + o * L + V(0, 0, 0.012)], [0.0075, 0.005, 0.0007], ANCIENT, ANCIENT_L * 1.3))
        ls.append(leaf(p, o + V(o[2], 0, -o[0]) * 0.9, (0, -1, 0.2), 0.05, 0.013, LEAF_D, LEAF * 0.9, (0, 0.008, 0)))
        fl.append((p + o * (L + 0.018), 0.0092 if k % 2 else 0.007, LIME))
    for _ in range(12):
        a, r = g.uniform(0, 6.28), R * g.uniform(0.3, 0.88)
        fl.append((c + V(math.sin(a) * r, g.uniform(-0.03, 0.05), math.cos(a) * r), g.uniform(0.0035, 0.0065), LIME))
    disc = sheet("shine", lambda T, Q: c + np.stack([np.sin(Q * math.pi) * R * T, 0.004 * np.ones_like(T), np.cos(Q * math.pi) * R * T], -1), lambda T, Q: LIME, 8, 41, "ghost", 0.0, fade=lambda T, Q: 0.16 * ss(0.72, 1.0, T))
    return heads(bark("ring", s, 0.0034, 14000), S.spikes("twigs", it, mat("bark"), 6, 3), leaves("halo", ls), orbs("fireflies", fl, 8), disc)


@piece("sapling_crown", "head", "Curiosities", "The Walking Grove", 10000, light=GREEN, at=[(0, -0.15, 2.1), (0, 0.1, 2.2)], power=1.4)
def sapling_crown():
    b = D.skull(0.02, None)
    s, it, ls, glows = Sdf(), [], [], []
    g = np.random.default_rng(12)
    for k in range(9):  # roots hold the head
        a = k / 9 * 2 * math.pi + 0.2
        p = S.hit(b, H(0, 0.02, 0.09), (math.sin(a) * 0.5, -math.cos(a) * 0.5, 0.9))
        q = S.creep(b, p, (math.sin(a), -math.cos(a), -0.7), 0.11 if abs(a - 0.2) < 0.8 or a > 5.6 else 0.17, g, 10, 0.3, 0.003)
        s.chain([tuple(H(0, 0.03, 0.155))] + [tuple(x) for x in q], [0.019] + [0.0115 * (1.1 - 0.85 * i / 10) for i in range(len(q))], n=2, k=0.012, col=D.ROOT)
    trunk = [H(0, 0.03, 0.14), H(0.012, 0.03, 0.22), H(-0.012, 0.035, 0.3), H(0.01, 0.03, 0.37)]
    s.chain([tuple(x) for x in trunk], [0.03, 0.021, 0.0175, 0.012], n=5, k=0.015, col=ANCIENT_L)
    s.ell(H(0, 0.02, 0.135), (0.07, 0.075, 0.03), k=0.02, col=rgb("#4c5a2c"))
    for k in range(12):
        z = lerp(0.22, 0.38, k / 11)
        a = k * 2.4
        o = V(math.sin(a), -math.cos(a) * 0.9, 0.55 + 0.05 * k)
        p = H(0, 0.032, z)
        L = 0.2 - 0.008 * k
        e = p + nrm(o) * L + V(0, 0, 0.03)
        it.append(([p, p + nrm(o) * L * 0.5, e], [0.0095, 0.0062, 0.0015], ANCIENT_L, ANCIENT_L))
        for j in range(15):
            q = lerp(p, e, g.uniform(0.45, 1.05)) + g.normal(0, 0.018, 3)
            ls.append(leaf(q, g.normal(0, 1, 3) + V(0, 0, 0.3), g.normal(0, 0.7, 3) + V(0, 0, 1), g.uniform(0.032, 0.05), 0.0125, LEAF_D, lerp(LEAF, LIME, g.random() * 0.5) * 0.9, (0, 0, -0.012)))
        for j in range(3):
            glows.append((lerp(p, e, g.uniform(0.5, 1.0)) - V(0, 0, g.uniform(0.012, 0.035)), g.uniform(0.0075, 0.0125), GREEN if j else LIME))
    return heads(bark("roots", s, 0.0036, 14000, 0.8), S.spikes("boughs", it, mat("bark"), 6, 3), leaves("crown", ls), orbs("fruit", glows, 8))


@piece("ghost_flame_crown", "head", "Curiosities", "Crown of Ghostfire", 6500, light=TEAL, at=[(0, -0.1, 1.95)], power=1.5)
def ghost_flame_crown():
    ring = brow(0.018, 0.078, 33)
    s = Sdf().chain([tuple(p) for p in ring], [0.0095] * 33, k=0.004, col=ANCIENT)
    it, fl = [], []
    for j in range(32):
        p, o = ring[j], nrm((ring[j] - h) * V(1, 1, 0))
        k = 0.6 + 0.6 * max(0, -o[1]) if j % 4 == 0 else 0.45
        if j % 2 == 0:
            it.append(([p, p + o * 0.012 + V(0, 0, 0.05 * k), p + o * 0.002 + V(0, 0, 0.105 * k)], [0.0095, 0.0075, 0.0008], ANCIENT, BONE))
        q, r = flame(p + o * 0.002, o * 0.12 + V(0, 0, 1), 0.13 + 0.09 * k + 0.03 * math.sin(j * 2.3), 0.0185, j, 0.05)
        fl.append((q, r, TEAL, SPIRIT))
    gem = crystal("gem", [(ring[16] + V(0, -0.012, -0.022), (0, -0.2, 1), 0.06, 0.0125, TEAL * 0.3, SPIRIT)])
    return heads(bark("ring", s, 0.003, 7000), S.spikes("points", it, mat("bone"), 6, 3), ghost(S.spikes("ghostfire", fl, mat("bone"), 6, 3), lambda P: 0.95 - 0.75 * ss(1.8, 1.98, P[:, 2])), gem)

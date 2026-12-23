"""Glowing weapons, bows and shields of cosmetics.py. Grip at the origin, up +Z, edge -Y (shields and bows face -Y)."""
import math

import numpy as np

import arms3d as A
import armor3d as D
import gear_arms as GA
import gear_magic as M
import sculpt as S
from arms3d import BONE, BONE_D, IRON, LE, LEAF, LEAF_D, STEEL, WOOD, Loc, blade, crystal, feather, frame, helix, lash, leaf, pointed, runes, wear
from cosmetics import (AMBER, GOLD, GREEN, LIME, MOONB, ROSE, SPIRIT, TEAL, TOXIC, VIOLET, antler, bark, deer_skull, flame, ghost, glow, leaves, lines, on, orbs, piece, sheet, spirit)
from cosmetics_head import INK, eyespot, luna
from creatures import mat, mix
from gear_magic import ANCIENT, ANCIENT_L, SILK, petals
from sculpt import Sdf, V, fbm, lerp, nrm, rgb, rot, smoothstep as ss

SHADOW = rgb("#241b33")


def pole(z0, z1, r0=0.0135, r1=0.017, col=ANCIENT_L, twist=True, turns=2.2):
    """A shaft with a root wound round it."""
    c = lambda z: (0.004 * math.sin(z * 4.6), 0.006 * math.sin(z * 3.7 + 1.2))  # noqa: E731
    s = M.stick(c, z0, z1, r0, r1, 14, col, wobble=0.0008)
    if twist:
        n = 26
        s.chain(helix(z0 + 0.05, z1, lambda t: lerp(r0, r1, t) * 0.95, turns, 0.4, n, 1.0, c), [0.0055 + 0.0025 * math.sin(i * 1.3) for i in range(n)], n=2, k=0.004, col=col * 0.7)
    return s


def wood(name, s, moss=0.5, vox=0.0027, tris=22000):
    return S.body(name, GA.gnarl(s, 0.004), mat("bark"), vox, tris, M.mossy(moss, -0.2), uv=7)


def grip(*spans, r=0.0225, col=LE, flat=1.0):
    w = Sdf()
    for a, b in spans:
        lash(w, (0, 0, a), (0, 0, b), r, col, 0.0125, 0.0026, flat=flat)
    return S.body("grip", w, mat("leather"), 0.002, 6000, wear(0.5, 28), uv=8)


def tinted(ob, col):
    S.set_colour(ob.data, np.broadcast_to(np.asarray(col, np.float32), (len(ob.data.vertices), 3)))
    return ob


def hilt(col0, col1, z0=-0.13, z1=0.07, r=0.0165, arms=None):
    """A sword's grip of three twisted roots; arms = (points, radii) of its guard."""
    s = Sdf().chain([(0, 0, z0), (0, 0, z1)], [r * 0.8, r * 0.9], k=0.004, col=col0)
    for i in range(3):
        s.chain(helix(z0, z1, lambda t: r * (0.62 + 0.3 * abs(2 * t - 1) ** 2), 0.9, i * 2.094, 12), [r * 0.5] * 12, n=2, k=0.003, col=lerp(col0, col1, i / 2))
    for pts, rr in arms or ():
        s.chain(pts, rr, n=4, k=0.007, col=col1)
    s.ell((0, 0, z1), (0.02, 0.03, 0.017), k=0.01, col=col1)
    return s


# ------------------------------------------------------------------ Ghost Stag

@piece("stag_staff", "weapon", "Ghost Stag", "Staff of the White Stag", 7500, light=TEAL, at=[(0, -0.1, 0.8), (0, 0, 1.1)], power=1.3)
def stag_staff():
    s = pole(-0.95, 0.66)
    s.chain([(0, 0, 0.62), (0, 0.02, 0.7), (0, 0.03, 0.78)], [0.018, 0.02, 0.012], k=0.01, col=ANCIENT)
    sk = Sdf()
    L = Loc(sk, (0, 0.0, 0.76), rot(x=14), 0.82)
    deer_skull(L)
    skull = S.body("skull", sk, mat("bone"), 0.003, 16000, A.bony(0.6), uv=6)
    it, tips = [], []
    for sx in (-1, 1):
        items, _, _ = antler(L.p((sx * 0.045, 0.02, 0.085)), sx, 0.72)
        it += items
        tips += [(V(*i[0][-1]), 0.005, SPIRIT) for i in items]
    an = tinted(ghost(S.spikes("antlers", it, mat("bone"), 8, 4), lambda P: 0.95 - 0.35 * ss(0.85, 1.15, P[:, 2])), SPIRIT)
    cr = [S.creep(sk, L.p((x, -0.09, z)), d, 0.1, np.random.default_rng(k), 9, 0.4) for k, (x, z, d) in enumerate(((0.02, 0.09, (0.3, 0, 1)), (-0.03, 0.08, (-0.5, 0, 1)), (0, 0.04, (0, -1, -0.5))))]
    ru = Sdf()
    for sx in (-1, 1):
        runes(ru, [(sx * 0.0175, 0.0, z) for z in np.linspace(-0.55, -0.2, 5)], 0.017, seed=4 + sx, rad=0.002, col=TEAL, spread=(0, 0.5, 0))
    g = np.random.default_rng(3)
    fe = [feather((0.012 * k, 0.02, 0.66), (0.35 * k, 0.4, -1), (1, 0, 0.1), 0.15 + 0.03 * g.random(), 0.014, rgb("#6d6a60"), rgb("#d8d4c4"), (0, 0.01, -0.01), k + 5) for k in (-1, 0, 1)]
    return [wood("shaft", s), skull, on(skull, lines("cracks", cr, 0.003, TEAL)), glow("runes", ru, 0.0015, 2600), orbs("eyes", [(L.p((sx * 0.06, -0.09, 0.025)), 0.014, SPIRIT) for sx in (-1, 1)]), orbs("tips", tips, 6), an,
            grip((-0.1, 0.1), (0.6, 0.67)), leaves("feathers", fe)]


@piece("stag_bow", "bow", "Ghost Stag", "Spirit Antler Bow", 6500, light=TEAL, at=[(0, -0.05, 0.45), (0, -0.05, -0.45)], power=0.9)
def stag_bow():
    s = Sdf().ell((0, -0.004, 0), (0.017, 0.022, 0.085), k=0.012, col=BONE)
    gh, tips = [], []
    for sz in (1, -1):
        up = V(1, 1, sz)
        s.chain([tuple(V(*p) * up) for p in ((0, 0, 0.05), (0, -0.02, 0.13), (0, -0.026, 0.2))], [0.018, 0.0185, 0.0205], k=0.008, col=BONE)
        gh.append(([V(*p) * up for p in ((0, -0.02, 0.15), (0, -0.034, 0.27), (0, 0.02, 0.46), (0, 0.1, 0.6), (0, 0.145, 0.7), (0, 0.12, 0.8), (0, 0.06, 0.86))], [0.0175, 0.017, 0.015, 0.0125, 0.01, 0.007, 0.0008], SPIRIT, SPIRIT))
        for p, d, l in (((0, -0.03, 0.26), (0.1, -1, 0.9), 0.13), ((0, 0.0, 0.41), (-0.1, -1, 0.9), 0.16), ((0, 0.065, 0.54), (0.1, -0.8, 1), 0.12), ((0, 0.14, 0.69), (0, 1, 0.8), 0.08)):
            p, d = V(*p), nrm(V(*d))
            q = [p, p + d * l * 0.55, p + d * l + V(0, 0, 0.3 * l)]
            gh.append(([x * up for x in q], [0.0105, 0.007, 0.0008], SPIRIT, SPIRIT))
            tips.append((q[-1] * up, 0.005, SPIRIT))
    stave = S.body("stave", s, mat("bone"), 0.0025, 12000, A.bony(0.6), uv=7)
    st = S.spikes("string", [([(0, 0.15, 0.71), (0, 0.15, 0), (0, 0.15, -0.71)], [0.0018] * 3, SPIRIT, SPIRIT)], mat("glow"), 5, 2)
    vn = [[(sx * 0.0165, -0.015, sz * 0.08), (sx * 0.018, -0.024, sz * 0.14), (sx * 0.016, -0.03, sz * 0.19)] for sx in (-1, 1) for sz in (-1, 1)]
    return [stave, ghost(S.spikes("antlers", gh, mat("bone"), 8, 5)), orbs("tips", tips, 6), st, lines("veins", vn, 0.0034, TEAL, taper=0.4), grip((-0.055, 0.055), r=0.0245, flat=0.85)]


# ------------------------------------------------------------------ Glowcap

def cap_paint(c0, c1, r0):
    return lambda P, N, q: mix(mix(q, c0, ss(0.45, 0.7, fbm(P, 16, 4)) * 0.6), c1, ss(r0 * 0.6, r0, np.hypot(P[:, 0], P[:, 1])) * 0.3)


@piece("glowcap_mace", "weapon", "Glowcap", "Glowcap Cudgel", 6500, light=TEAL, at=[(0, -0.12, 0.5), (0, 0.12, 0.6)], power=1.2)
def glowcap_mace():
    s = Sdf().chain([(0, 0, -0.17), (0, 0.004, 0.0), (0.003, -0.004, 0.25), (0, 0, 0.5)], [0.02, 0.0155, 0.018, 0.03], k=0.008, col=rgb("#b7b49c"))
    s.ell((0, 0, -0.175), (0.027, 0.027, 0.022), k=0.012, col=rgb("#7d7a62"))
    s.fn(lambda P: np.maximum(np.abs(np.hypot(P[..., 0], P[..., 1]) - 0.035 - 0.004 * np.sin(np.arctan2(P[..., 0], P[..., 1]) * 7) - (0.36 - P[..., 2]) * 0.4) - 0.003, np.abs(P[..., 2] - 0.345) - 0.02), (-0.07, -0.07, 0.3), (0.07, 0.07, 0.38), k=0.01, col=rgb("#cfcbb2"))
    c = V(0, 0, 0.5)
    k = Sdf().ell(c, (0.135, 0.135, 0.125), k=0.02, col=rgb("#2a615a"))
    k.ell(c - V(0, 0, 0.05), (0.125, 0.125, 0.06), k=0.01, mode="-")
    k.clip(lambda P: c[2] - 0.02 + 0.007 * np.sin(np.arctan2(P[..., 0], P[..., 1]) * 5) - P[..., 2], k=0.008)
    cap = S.body("cap", k, mat("skin"), 0.0034, 14000, cap_paint(rgb("#14332f"), rgb("#84b3a2"), 0.135), uv=6)

    def gill(T, Q):
        a, r = Q * math.pi, lerp(0.028, 0.122, T)
        return np.stack([np.sin(a) * r, -np.cos(a) * r, 0.497 + 0.016 * np.sin(T * math.pi) + 0.004 * np.sin(a * 30)], -1)
    gl = sheet("gills", gill, lambda T, Q: TEAL * (0.3 + 0.6 * (0.5 + 0.5 * np.sin(Q * math.pi * 30)))[..., None], 8, 181, "glow", 0.001)
    g, sp = np.random.default_rng(4), Sdf()
    for _ in range(20):
        a, u = g.uniform(0, 6.28), g.uniform(0.2, 1.0)
        p = S.hit(k, c + V(0, 0, 0.01), nrm(V(math.sin(a) * u, math.cos(a) * u, 0.7)))
        r = g.uniform(0.006, 0.014)
        sp.ell(p, (r, r, r * 0.5), frame(k.normal(p[None])[0]), k=0.003, col=SPIRIT * 0.8)
    dr = [(V(math.sin(a) * 0.121, math.cos(a) * 0.121, 0.488), 0.03 + 0.05 * g.random()) for a in np.linspace(0, 6.28, 15)[:-1]]
    vn = [[(math.cos(a + z * 6) * 0.0185, math.sin(a + z * 6) * 0.0185, z) for z in np.linspace(0.09, 0.32, 8)] for a in (0, 2.1, 4.2)]
    small = Sdf()
    for p, d, l, r in (((0.016, 0, 0.2), (1, 0.2, 0.9), 0.045, 0.018), ((-0.016, -0.005, 0.26), (-1, -0.4, 0.9), 0.04, 0.015), ((0.0, 0.017, 0.15), (0.1, 1, 0.8), 0.035, 0.013)):
        M.mooncap(small, p, d, l, r)
    return [S.body("stem", GA.gnarl(s, 0.004), mat("skin"), 0.0026, 10000, wear(0.5, 18), uv=7), cap, gl, glow("spots", sp, 0.0022, 2400), lines("threads", [[p, p - V(0, 0, l)] for p, l in dr], 0.0014, TEAL, 0.0014, 1400, 0.3),
            orbs("drops", [(p - V(0, 0, l), 0.0058, SPIRIT) for p, l in dr], 6), lines("veins", vn, 0.0028, TEAL, taper=0.6), S.body("small_caps", small, mat("skin"), 0.002, 3000, None, uv=6, width=0.003), grip((-0.09, 0.08), r=0.0225)]


@piece("glowcap_shield", "shield", "Glowcap", "Elder Cap Shield", 8000, light=TEAL, at=[(0, -0.35, 0.0)], power=1.3)
def glowcap_shield():
    c, R = V(0, -0.04, 0), 0.37

    def dome(P):
        x, z = P[..., 0], P[..., 2]
        a = np.arctan2(x, z)
        r = np.hypot(x, z)
        y = P[..., 1] - c[1] + 0.13 * np.sqrt(np.clip(1 - (r / (R * 1.04)) ** 2, 0, 1)) + 0.012 * np.sin(a * 6) * ss(0.15, R, r)
        return np.maximum((np.abs(y) - 0.0125) * 0.6, (r - R - 0.013 * np.sin(a * 5 + 1)) * 0.8)
    s = Sdf().fn(dome, (-0.42, -0.2, -0.42), (0.42, 0.04, 0.42), k=0.004, col=rgb("#2a625a"))
    s.ell((0, -0.165, 0), (0.09, 0.03, 0.09), k=0.05, col=rgb("#1d4640"))

    def skin(P, N, q):
        r = np.hypot(P[:, 0], P[:, 2])
        q = mix(q, rgb("#13302d"), ss(0.45, 0.68, fbm(P, 11, 4)) * 0.65)
        q = mix(q, rgb("#8fbba6"), ss(0.24, 0.37, r) * 0.75)
        return mix(q, rgb("#c9cdb4"), ss(0.0, 0.5, N[:, 1]))
    cap = S.body("cap", s, mat("skin"), 0.0046, 20000, skin, uv=5)
    front = lambda x, z: S.hit(s, (x, 0.0, z), (0, -1, 0), 0.25)  # noqa: E731
    g, sp = np.random.default_rng(6), Sdf()
    for k in range(34):
        a, r0 = k * 2.4, 0.055 * math.sqrt(k + 0.6)
        r = g.uniform(0.009, 0.024) * (1.1 - r0)
        p = front(math.sin(a) * r0, math.cos(a) * r0)
        sp.ell(p, (r, 0.007, r * g.uniform(0.75, 1.1)), k=0.003, col=SPIRIT * 0.75)
    rim = [front(math.sin(a) * 0.352, math.cos(a) * 0.352) for a in np.linspace(0, 2 * math.pi, 60)]
    small = Sdf()
    for x, z, r, l in ((0.2, 0.27, 0.034, 0.07), (0.26, 0.21, 0.024, 0.05), (0.14, 0.31, 0.02, 0.045), (-0.29, -0.16, 0.026, 0.055), (-0.25, -0.22, 0.018, 0.04)):
        M.mooncap(small, front(x, z), (x * 1.5, -0.7, 0.5), l, r)
    return [cap, glow("spots", sp, 0.003, 4000), lines("rim", [rim], 0.004, TEAL, 0.0026, 2600, 0.0, n=1), S.body("small_caps", small, mat("skin"), 0.0026, 4000, None, uv=6, width=0.003), A.handle(-0.05)]


@piece("glowcap_dagger", "weapon", "Glowcap", "Sporefang", 4500, light=TEAL, at=[(0, -0.08, 0.2)], power=0.7)
def glowcap_dagger():
    wd = pointed(0.05, 0.36, 0.025, 0.021, 0.45, (0.4, 0.006, 0.2))
    b = blade("blade", 0.05, 0.36, wd, lambda t: 0.006 - 0.002 * t, centre=lambda z: -0.6 * np.clip(z - 0.1, 0, 1) ** 2, col=BONE * 0.8, m="bone", vox=0.0015, tris=9000, paint=lambda P, c, t, y, u: mix(c, rgb("#2c5b54"), ss(0.55, 0.0, t) * 0.85))
    vn = [[(0, -0.6 * max(z - 0.1, 0) ** 2 + 0.005 * math.sin(z * 60), z) for z in np.linspace(0.06, 0.31, 9)]]
    vn += [[(0, 0, z), (0, sy * 0.011, z + 0.02), (0, sy * 0.017 - 0.004, z + 0.045)] for z, sy in ((0.1, 1), (0.13, -1), (0.17, 1), (0.2, -1))]
    s = hilt(rgb("#6b6753"), rgb("#b7b49c"), -0.1, 0.045, 0.0145)
    caps = Sdf()
    for p, d, l, r in (((0, -0.02, 0.05), (0.2, -1, 0.5), 0.05, 0.024), ((0, 0.02, 0.05), (-0.2, 1, 0.4), 0.046, 0.022), ((0.012, 0.012, 0.055), (1, 0.6, 0.8), 0.03, 0.013), ((-0.012, -0.012, 0.055), (-1, -0.6, 0.8), 0.03, 0.013), ((0, 0, -0.1), (0, 0.1, -1), 0.03, 0.02)):
        M.mooncap(caps, p, d, l, r)
    dots = [((sx * 0.012, sy * (0.056 + 0.012 * k), 0.075 + 0.006 * k), 0.0042, SPIRIT) for sx in (-1, 1) for sy in (-1, 1) for k in (0, 1)]
    return [b, lines("veins", vn, 0.0062, TEAL, 0.0014, 2200, 0.5), S.body("hilt", s, mat("bark"), 0.0018, 9000, M.mossy(0.3), uv=8), S.body("caps", caps, mat("skin"), 0.0016, 5000, lambda P, N, c: mix(c, rgb("#3f8c7e"), 0.35 * ss(0.3, 0.7, fbm(P, 30, 3))), uv=6, width=0.003), orbs("dots", dots, 6)]


# ------------------------------------------------------------------ Luna Moth

@piece("moth_glaive", "weapon", "Luna Moth", "Luna Moth Glaive", 7500, light=LIME, at=[(0, -0.2, 0.75), (0, 0.2, 0.75)], power=1.0)
def moth_glaive():
    s = pole(-0.92, 0.62, col=rgb("#5a4d42"))
    body = Sdf().chain([(0, 0, 0.55), (0, 0, 0.64), (0, 0, 0.74), (0, 0, 0.83)], [0.016, 0.028, 0.033, 0.024], k=0.01, col=rgb("#a9b08a"))
    body.ell((0, 0, 0.875), (0.025, 0.028, 0.025), k=0.01, col=rgb("#8d977a"))
    body.disp(lambda P: 0.003 * np.sin(P[..., 2] * 260) * ss(0.7, 0.6, P[..., 2]))
    out = [wood("shaft", s, 0.3), S.body("moth", body, mat("fur"), 0.0026, 9000, D.dyed(rgb("#4d3f45"), 16, 0.6), uv=6), orbs("eyes", [((sx * 0.012, sy * 0.022, 0.885), 0.0105, LIME) for sx in (-1, 1) for sy in (-1, 1)], 10)]
    for sy in (-1, 1):
        def wing(L, W, up, z, tail=0.0):
            d, u = V(0, sy * math.cos(up), math.sin(up)), V(0, -sy * math.sin(up), math.cos(up))

            def pos(T, Q):
                w = W * np.sin(np.pi * np.clip(T, 0, 1) ** 0.65) ** 0.7 + 0.002
                p = V(0, sy * 0.02, z) + d * (T * L)[..., None] + u * (Q * w + 0.35 * L * T * T)[..., None]
                return p + V(1, 0, 0) * (0.012 * np.sin(T * 3) * sy)[..., None] + V(0, 0, -1) * (tail * np.clip(T - 0.55, 0, 1) ** 2)[..., None]
            return pos
        for L, W, up, z, r, tail in ((0.33, 0.085, 0.45, 0.76, 0.021, 0.0), (0.2, 0.06, -0.7, 0.68, 0.013, 0.7)):
            pos = wing(L, W, up, z, tail)
            w = sheet("wing", pos, luna, 60, 30, "cloth", 0.0022)
            out += [w, on(w, sheet("spot", pos, lambda T, Q: LIME, 80, 50, "glow", 0.0022, eyespot(0.6, 0.0, r, L, W), 0.0018)), on(w, sheet("edge", pos, lambda T, Q: LIME * 0.9, 90, 60, "glow", 0.0022, lambda T, Q: (Q > 0.93) & (T > 0.1), 0.0018))]
        a = [(0, sy * 0.01, 0.895), (0, sy * 0.035, 0.97), (0, sy * 0.08, 1.03), (0, sy * 0.14, 1.05)]
        q = S.spline(a, 6)
        comb = [[q[i], q[i] + nrm(V(0, -(q[i + 1] - q[i])[2], (q[i + 1] - q[i])[1]) * k + (q[i + 1] - q[i]) * 0.6) * 0.022 * math.sin(math.pi * (i + 2) / (len(q) + 3))] for i in range(3, len(q) - 1) for k in (-1, 1)]
        out += [lines("feelers", [a], 0.0036, LIME * 0.7, 0.0018, 600), lines("combs", comb, 0.0015, LIME, 0.0013, 2000)]
    tip = [([(0, 0, 0.89), (0, 0, 1.0), (0, 0, 1.12)], [0.009, 0.0075, 0.0006], LIME * 0.5, LIME)]
    return out + [S.spikes("point", tip, mat("glow"), 6, 4), grip((-0.1, 0.1), (0.5, 0.57))]


# ------------------------------------------------------------------ Raven Omen

@piece("raven_scythe", "weapon", "Raven Omen", "Reaper of Omens", 8500, light=VIOLET, at=[(0, -0.25, 0.8), (0, 0.0, 0.85)], power=1.4)
def raven_scythe():
    s = pole(-0.95, 0.78, col=rgb("#3a3040"))
    s.chain([(0, 0, 0.74), (0, -0.02, 0.83), (0, -0.045, 0.87)], [0.018, 0.022, 0.016], k=0.01, col=rgb("#2c2432"))

    def pos(T, Q):  # the blade: a wing of shadow
        a = lerp(1.35, -0.42, T)
        w = 0.075 * (1 - T) ** 0.75 * (1 + 0.1 * np.sin(T * 40) * (Q < 0)) + 0.001
        r = 0.52 + Q * w
        return np.stack([0 * T, -0.0 - 0.46 * (np.cos(a) - math.cos(1.35)) * r / 0.52 * 1.15, 0.33 + r * np.sin(a) + 0.02], -1)
    edge = sheet("edge", pos, lambda T, Q: lerp(VIOLET, rgb("#d9c2ff"), T[..., None]), 90, 50, "glow", 0.0035, lambda T, Q: Q < -0.82, 0.0004)
    core = sheet("core", pos, lambda T, Q: lerp(VIOLET * 0.9, rgb("#c7a4ff"), T[..., None]), 60, 20, "ghost", 0.003, fade=lambda T, Q: 0.95 - 0.25 * Q)
    spine = lines("spine", [[pos(np.array(t), np.array(1.0)) for t in np.linspace(0, 0.9, 12)]], 0.0085, SHADOW)
    spine.data.materials.clear()
    spine.data.materials.append(mat("horn"))
    L = Loc(sk := Sdf(), (0, -0.005, 0.87), rot(x=8), 0.62)
    L.ell((0, 0, 0), (0.062, 0.08, 0.062), k=0.03, col=BONE)  # a raven's skull at the bend
    L.chain([(0, 0.05, 0), (0, 0.15, -0.005), (0, 0.24, -0.05)], [0.045, 0.028, 0.003], k=0.03, col=BONE_D * 1.4)
    L.ell((0.045, 0.035, 0.012), (0.024, 0.026, 0.024), k=0.006, sym=True, mode="-")
    skull = S.body("skull", sk, mat("bone"), 0.0022, 8000, A.bony(0.7), uv=6)
    g, fe = np.random.default_rng(5), []
    for k in range(16):
        a = k * 2.4
        fe.append(feather((0.014 * math.cos(a), 0.014 * math.sin(a), 0.78 - 0.012 * k), (math.cos(a) * 0.6, math.sin(a) * 0.6 + 0.2, -0.7), (math.cos(a), math.sin(a), 0.6), g.uniform(0.11, 0.17), 0.017, INK, rgb("#4b3a72"), (0, 0, -0.02), k))
    ru = Sdf()
    for sx in (-1, 1):
        runes(ru, [(sx * 0.0175, 0, z) for z in np.linspace(-0.6, -0.2, 6)], 0.016, seed=9 + sx, rad=0.002, col=VIOLET, spread=(0, 0.5, 0))
    return [wood("shaft", s, 0.1), core, edge, spine, skull, orbs("eyes", [(L.p((sx * 0.042, 0.035, 0.012)), 0.01, VIOLET) for sx in (-1, 1)]), leaves("feathers", fe), glow("runes", ru, 0.0015, 2600), grip((-0.1, 0.1), (0.25, 0.4))]


# ------------------------------------------------------------------ Forest Heart

@piece("heart_greatsword", "weapon", "Forest Heart", "Heartwood Greatsword", 8000, light=GOLD, at=[(0, -0.1, 0.4), (0, -0.1, 0.9)], power=1.2)
def heart_greatsword():
    base = pointed(0.1, 1.22, 0.058, 0.066, 0.2, (0.72, 0.012, 0.2))
    jag = lambda z: base(z) + 0.007 * np.sin(z * 38) * np.sin(z * 17 + 1)  # noqa: E731
    crack = lambda P, y: np.abs(y + 0.016 * np.sin(P[..., 2] * 21) + 0.01 * np.sin(P[..., 2] * 47))  # noqa: E731
    b = blade("blade", 0.1, 1.22, jag, lambda t: 0.014 - 0.005 * t, m="bark", col=ANCIENT_L * 1.1, vox=0.003, tris=26000, flat=0.45, nick=0.004,
              carve=lambda P, u: 0.004 * np.abs(np.sin((P[..., 1] + 0.03 * fbm(P, 9, 2)) * 170)) ** 0.5 + 0.007 * ss(0.007, 0.002, crack(P, P[..., 1])), paint=lambda P, c, t, y, u: mix(mix(c * 0.85, LEAF_D, ss(0.55, 0.7, fbm(P, 12, 3, 4)) * ss(0.6, 0.1, t) * 0.7), rgb("#a88a58"), ss(0.75, 0.95, u) * 0.6))
    zs = np.linspace(0.12, 1.12, 40)
    path = [(0, -0.016 * math.sin(z * 21) - 0.01 * math.sin(z * 47), z) for z in zs]
    g = np.random.default_rng(3)
    twig = []
    for i in range(3, 36, 4):
        p, sy = V(*path[i]), 1 if i % 8 == 3 else -1
        twig.append([p, p + V(0, sy * 0.016, 0.03), p + V(0, sy * 0.032, 0.045), p + V(0, sy * g.uniform(0.04, 0.05), 0.085)])
    cr = Sdf()
    cr.chain(path, [0.0092 * (1 - 0.45 * i / 39) for i in range(40)], n=1, k=0.002, col=GOLD)
    for t in twig:
        cr.chain([tuple(p) for p in t], [0.0082, 0.0078, 0.0075, 0.003], n=3, k=0.002, col=GOLD * 0.85)
    arms = [([(0, sy * 0.01, 0.08), (0, sy * 0.07, 0.07), (0, sy * 0.125, 0.1), (0, sy * 0.145, 0.16), (0, sy * 0.12, 0.2)], [0.022, 0.019, 0.015, 0.01, 0.002]) for sy in (-1, 1)]
    s = hilt(ANCIENT, ANCIENT_L, -0.24, 0.09, 0.0175, arms)
    core = M.heart((0, 0, 0.1), 0.033, s, seed=2)
    pom = M.heart((0, 0, -0.262), 0.02, s, seed=5)
    ls = GA.leaves_on([(0, sy * y, z) for sy in (-1, 1) for y, z in ((0.06, 0.075), (0.11, 0.095), (0.143, 0.15))], g, (0.03, 0.05), 3)
    gold = [(i[0], i[1], i[2], rgb("#7a5a14"), rgb("#e0b23c")) for i in ls]
    return [b, glow("sap", cr, 0.0018, 6000), S.body("hilt", GA.cracked(s, 0.0035, 70), mat("bark"), 0.0023, 18000, M.mossy(0.5), uv=8), core, pom, leaves("gold", gold), grip((-0.2, -0.12), r=0.0225)]


@piece("heart_lantern", "weapon", "Forest Heart", "Wisp Shepherd's Crook", 8000, light=GOLD, at=[(0, -0.12, 0.62)], power=2.2)
def heart_lantern():
    s = pole(-0.95, 0.6)
    s.chain([(0, 0, 0.58), (0, 0.035, 0.74), (0, 0.045, 0.88), (0, 0.0, 1.0), (0, -0.09, 1.02), (0, -0.155, 0.95), (0, -0.145, 0.87), (0, -0.11, 0.86)], [0.0175, 0.02, 0.018, 0.0155, 0.0135, 0.011, 0.0085, 0.003], k=0.008, col=ANCIENT_L)
    for p, d in (((0, 0.05, 0.82), (0.2, 1, 0.7)), ((0, 0.02, 0.98), (-0.2, 0.7, 1)), ((0, -0.06, 1.025), (0.1, -0.2, 1))):
        p, d = V(*p), nrm(V(*d))
        s.chain([tuple(p), tuple(p + d * 0.05), tuple(p + d * 0.09 + V(0, 0, 0.02))], [0.01, 0.0065, 0.001], k=0.007, col=ANCIENT_L)
    c = V(0, -0.115, 0.67)
    s.chain([(0, -0.125, 0.865), (0.003, -0.118, 0.82), tuple(c + V(0, 0, 0.098))], [0.0045] * 3, k=0.003, col=ANCIENT)
    for k in range(7):  # the cage
        a, tw = k / 7 * 2 * math.pi, 0.5 * (1 if k % 2 else -1)
        s.chain([tuple(c + V(math.sin(a + tw * q) * r, -math.cos(a + tw * q) * r, z)) for q, r, z in ((0, 0.012, -0.095), (0.2, 0.045, -0.075), (0.45, 0.066, -0.025), (0.7, 0.06, 0.035), (0.9, 0.034, 0.08), (1, 0.008, 0.1))], [0.0065, 0.006, 0.0055, 0.005, 0.005, 0.006], n=3, k=0.004, col=ANCIENT_L)
    s.ell(c + V(0, 0, 0.098), (0.02, 0.02, 0.014), k=0.01, col=ANCIENT)
    s.chain([tuple(c - V(0, 0, 0.09)), tuple(c - V(0.004, 0, 0.13)), tuple(c - V(0, 0, 0.17))], [0.01, 0.006, 0.001], k=0.008, col=ANCIENT)
    f = Sdf()
    for k in range(5):
        q, r = flame(c + V(0.012 * math.sin(k * 1.3), 0.012 * math.cos(k * 1.3), -0.055), (0.15 * math.sin(k * 2.4), 0.15 * math.cos(k * 2.4), 1), 0.125 - 0.012 * k, 0.021, k, 0.05)
        f.chain(q, r, n=2, k=0.012, col=GOLD)
    core = Sdf().ell(c - V(0, 0, 0.022), (0.024, 0.024, 0.03), k=0.01, col=GOLD).cone(c, c + V(0, 0, 0.045), 0.018, 0.002, k=0.012, col=GOLD)
    ls = GA.leaves_on([(0, 0.04, 0.8), (0, 0.03, 0.95), (0, -0.05, 1.02), (0, -0.14, 0.97), (0, 0.02, 0.68), tuple(c + V(0, 0, 0.105))], np.random.default_rng(8), (0.035, 0.055), 3)
    fl = [(c + V(*np.random.default_rng(k).normal(0, 0.085, 3)), 0.0035, GOLD) for k in range(9)]
    return [wood("crook", s, 0.7), glow("core", core, 0.0028, 1000), spirit("wisp", f, GOLD, 0.0035, 1400), leaves("ivy", ls), orbs("sparks", fl, 6), grip((-0.1, 0.1))]


# ------------------------------------------------------------------ Blight Thorn

@piece("blight_sword", "weapon", "Blight Thorn", "Briarfang", 8000, light=TOXIC, at=[(0, -0.1, 0.35), (0, -0.1, 0.75)], power=0.9)
def blight_sword():
    s, th, tips, ves = Sdf(), [], [], []
    cen = lambda z: -0.09 * math.sin((z - 0.05) * 3.0)  # noqa: E731
    for k in range(4):  # vines wrung into a blade
        z = np.linspace(0.02, 0.98 - 0.05 * k, 20)
        t = (z - 0.02) / 0.96
        a = k * math.pi / 2 + t * 9
        q = 0.024 * (1 - t) ** 0.6 + 0.002
        p = [(float(math.cos(x) * y * 0.55), float(cen(w) + math.sin(x) * y * 1.25), float(w)) for x, y, w in zip(a, q, z)]
        s.chain(p, [0.0125 * (1 - 0.86 * u) for u in t], n=2, k=0.004, col=rgb("#39442a") * (0.8 + 0.15 * k))
        ves.append(p)
    g = np.random.default_rng(4)
    for i, z in enumerate(np.linspace(0.13, 0.86, 13)):  # great hooked thorns along the edge
        for sy in ((-1,) if i % 2 else (-1, 1)):
            L = (0.075 if sy < 0 else 0.05) * (1.15 - 0.55 * z)
            p = V(0, cen(z) + sy * 0.02 * (1 - z) ** 0.5, z)
            q = [p, p + V(0, sy * L * 0.6, L * 0.25), p + V(0, sy * L * 0.85, L * 0.95)]
            th.append((q, [0.0115, 0.0075, 0.0006], rgb("#2a3320"), rgb("#8a9a40")))
            tips.append(([lerp(q[0], q[1], 0.85), lerp(q[1], q[2], 0.55), q[2] + V(0, 0, 0.003)], [0.0084, 0.0052, 0.0006], TOXIC * 0.6, TOXIC))
        for _ in range(2):
            d = nrm(g.normal(0, 1, 3) * V(1, 0.6, 0.6))
            e = V(0, cen(z), z) + d * 0.014
            th.append(([e, e + d * 0.022], [0.0045, 0.0005], rgb("#2a3320"), rgb("#8a9a40")))
    arms = [([(0, sy * 0.01, 0.04), (0.006, sy * 0.06, 0.03), (-0.004, sy * 0.1, 0.06), (0, sy * 0.095, 0.12)], [0.015, 0.0125, 0.009, 0.001]) for sy in (-1, 1)]
    hl = hilt(rgb("#262d1d"), rgb("#46502f"), -0.13, 0.04, 0.0165, arms)
    core = [[(0, cen(z), z) for z in np.linspace(0.05, 0.9, 14)]]
    sap = [p[2:15] for p in ves[::2]]
    return [S.body("vines", s, mat("bark"), 0.0024, 20000, D.dyed(rgb("#5a6630"), 20, 0.5), uv=8), S.body("hilt", hl, mat("bark"), 0.002, 9000, D.dyed(rgb("#4d5a26"), 20, 0.4), uv=8), S.spikes("thorns", th, mat("horn"), 6, 3), S.spikes("thorn_tips", tips, mat("glow"), 6, 3),
            lines("core", core, 0.0125, TOXIC, 0.0026, 1500, 0.75), lines("sap", [[V(*q) * V(1.35, 1, 1) for q in p] for p in sap], 0.0042, TOXIC, 0.002, 2500), orbs("eye", [((0, 0, -0.145), 0.017, TOXIC)], 12), grip((-0.09, 0.0), r=0.02)]


@piece("blight_shield", "shield", "Blight Thorn", "Heart of Thorns", 9000, light=TOXIC, at=[(0, -0.3, 0.0)], power=1.2)
def blight_shield():
    s, th, tips, g = Sdf(), [], [], np.random.default_rng(12)
    f = lambda r: -0.055 - 0.07 * (1 - (r / 0.36) ** 2)  # noqa: E731
    for k in range(3):
        n = 60
        s.chain([(math.sin(a) * (0.32 + 0.014 * math.cos(a * 9 + k * 2.1)), f(0.32) + 0.014 * math.sin(a * 9 + k * 2.1), math.cos(a) * (0.32 + 0.014 * math.cos(a * 9 + k * 2.1)) * 1.08) for a in np.linspace(0, 2 * math.pi, n)], [0.0145] * n, n=1, k=0.005, col=rgb("#39442a") * (0.85 + 0.2 * k))
    glows = []
    for k in range(22):  # briars spun round the heart
        a, tw = k / 22 * 2 * math.pi, (1.5 if k % 2 else -1.2)
        p = []
        for t in np.linspace(0, 1, 8):
            r = lerp(0.075, 0.325, t)
            b = a + tw * t
            p.append(V(math.sin(b) * r, f(r) - 0.008 * math.sin(t * 9 + k), math.cos(b) * r * 1.08))
        s.chain([tuple(q) for q in p], [0.0125, 0.0125, 0.012, 0.0115, 0.011, 0.0105, 0.01, 0.01], n=2, k=0.005, col=rgb("#343e27") * g.uniform(0.8, 1.35))
        if k % 3 == 0:
            glows.append([q + V(0, -0.0085, 0) for q in p[:6]])
        for q in p[2:7:2]:
            d = nrm(V(q[0] * 0.8 + g.normal(0, 0.12), -0.45, q[2] * 0.8 + g.normal(0, 0.12)))
            th.append(([q, q + d * 0.025, q + d * 0.05 + V(0, 0, 0.006)], [0.0085, 0.005, 0.0005], rgb("#2a3320"), rgb("#8a9a40")))
    for k in range(14):
        a = k / 14 * 2 * math.pi
        o = V(math.sin(a), -0.12, math.cos(a) * 1.08)
        L = 0.15 if k % 2 == 0 else 0.095
        p = V(o[0] * 0.32, f(0.32), o[2] * 0.32)
        sd = V(o[2], 0, -o[0]) * 0.3
        q = [p, p + (o + sd * 0.3) * L * 0.55, p + (o + sd) * L]
        th.append((q, [0.0175, 0.011, 0.0006], rgb("#262f1d"), rgb("#8a9a40")))
        tips.append(([lerp(q[0], q[1], 0.8), lerp(q[1], q[2], 0.5), lerp(q[1], q[2], 1.04)], [0.0135, 0.0078, 0.0006], TOXIC * 0.6, TOXIC))
    back = Sdf().fn(lambda P: np.maximum((np.abs(P[..., 1] - f(np.hypot(P[..., 0], P[..., 2] / 1.08)) - 0.014) - 0.005) * 0.7, np.hypot(P[..., 0], P[..., 2] / 1.08) - 0.32), (-0.34, -0.14, -0.36), (0.34, 0.0, 0.36), k=0.003, col=rgb("#1c2016"))
    ht = Sdf().ell((0, f(0) - 0.002, 0), (0.07, 0.034, 0.075), k=0.01, col=TOXIC)
    hb = S.body("core", ht, mat("glow"), 0.004, 1500, lambda P, N, c: mix(c, TOXIC * 0.25, ss(0.42, 0.62, fbm(P, 24, 3))), uv=5, ao=0)
    return [S.body("briars", s, mat("bark"), 0.0036, 34000, D.dyed(rgb("#5a6630"), 18, 0.5), uv=6), S.body("back", back, mat("bark"), 0.005, 4000, None, uv=5), S.spikes("thorns", th, mat("horn"), 6, 3), S.spikes("tips", tips, mat("glow"), 6, 3), lines("sap", glows, 0.0056, TOXIC, 0.0026, 3500), hb, A.handle(-0.05)]


# ------------------------------------------------------------------ Moon Wolf

@piece("wolf_axe", "weapon", "Moon Wolf", "Moonfall Axe", 8000, light=MOONB, at=[(0, -0.2, 0.62)], power=1.3)
def wolf_axe():
    s = Sdf().chain([(0, 0, -0.3), (0, 0.006, 0.0), (0, -0.004, 0.4), (0, 0, 0.72)], [0.017, 0.0165, 0.0165, 0.0185], k=0.008, col=rgb("#4b4a4c"))
    s.ell((0, 0, -0.31), (0.024, 0.024, 0.02), k=0.01, col=rgb("#6b6a68"))
    col = rgb("#77808c")
    ws = Sdf()
    L = Loc(ws, (0, 0.02, 0.62), rot(x=0), 0.62)
    A.wolf_head(L, col, rgb("#2d323b"), rgb("#aab0b6"))
    wolf = S.body("wolf", ws, mat("fur"), 0.0024, 15000, D.dyed(rgb("#3c424d"), 14, 0.55), uv=8)
    c, R = V(0, -0.13, 0.615), 0.2

    def moon(P):  # a crescent held in its jaws
        y, z = P[..., 1] - c[1], P[..., 2] - c[2]
        d = np.maximum(np.hypot(y, z) - R, 0.165 - np.hypot(y - 0.075, z))
        return np.maximum(d * 0.7, (np.abs(P[..., 0]) - 0.0012 - 0.011 * np.clip(-d / 0.05, 0, 1)) * 0.9)
    m = Sdf().fn(moon, (-0.02, -0.42, 0.4), (0.02, 0.02, 0.84), k=0.002, col=MOONB)

    def silver(P, N, q):
        r = np.hypot(P[:, 1] - c[1], P[:, 2] - c[2])
        crater = ss(0.6, 0.72, S.noise(P, 26, 3))
        return mix(mix(rgb("#9fb2c8") * np.ones_like(q), rgb("#5c6c86"), crater * 0.7), rgb("#dbe8f6"), ss(R - 0.02, R, r) * 0.8) * (0.75 + 0.4 * fbm(P, 30, 3))[:, None]
    mo = S.body("moon", m, mat("steel"), 0.0026, 15000, silver, uv=5)
    ed = [[c + V(0, -math.cos(a) * (R - 0.011), math.sin(a) * (R - 0.011)) for a in np.linspace(-1.3, 1.3, 26)]]
    phases = []
    for a, r in ((-0.75, 0.008), (-0.38, 0.012), (0.0, 0.0165), (0.38, 0.012), (0.75, 0.008)):
        p = c + V(0, -math.cos(a) * 0.165, math.sin(a) * 0.165)
        for sx in (-1, 1):
            phases.append((p + V(sx * 0.009, 0, 0), r * 0.55, SPIRIT))
    man = []
    g = np.random.default_rng(2)
    for k in range(16):
        q, r = flame((0.03 * math.sin(k * 2.4), 0.045 + 0.02 * g.random(), 0.6 + 0.045 * math.cos(k * 1.7)), (0.5 * math.sin(k * 2.4), 1.0, 0.7 * math.cos(k * 1.7) + 0.15), g.uniform(0.11, 0.2), 0.0125, k, 0.12)
        man.append((q, r, MOONB, SPIRIT))
    ru = Sdf()
    for sx in (-1, 1):
        runes(ru, [(sx * 0.0165, 0, z) for z in np.linspace(0.15, 0.42, 5)], 0.014, seed=2 + sx, rad=0.0018, col=MOONB, spread=(0, 0.5, 0))
    return [wood("haft", s, 0.1), wolf, S.spikes("teeth", A.teeth(L), mat("bone"), 5, 2), mo, lines("edge", ed, 0.0055, MOONB, taper=0.2, n=1), orbs("phases", phases, 8), orbs("eyes", [(L.p((sx * 0.049, -0.088, 0.021)), 0.0092, SPIRIT) for sx in (-1, 1)]),
            ghost(S.spikes("mane", man, mat("bone"), 6, 3), lambda P: 0.95 - 0.6 * ss(0.06, 0.22, P[:, 1])), glow("runes", ru, 0.0014, 2000), grip((-0.26, -0.04), (0.0, 0.1), r=0.022, col=rgb("#3a3c44"))]


# ------------------------------------------------------------------ Foxfire

@piece("fox_blade", "weapon", "Foxfire", "Foxfire Blade", 6500, light=AMBER, at=[(0, -0.12, 0.35), (0, -0.12, 0.7)], power=1.5)
def fox_blade():
    fl = []
    path = lambda t: V(0, -0.13 * t * t + 0.018 * math.sin(t * 7), 0.09 + 0.83 * t)  # noqa: E731
    fl.append(([path(t) for t in np.linspace(0, 1, 12)], [0.034 * (0.65 + 0.9 * t) * (1 - t) ** 0.55 + 0.0006 for t in np.linspace(0, 1, 12)], GOLD, AMBER))
    for k, t in enumerate(np.linspace(0.05, 0.75, 9)):  # tongues licking off its back and edge
        sy = 1 if k % 2 else -1
        q, r = flame(path(t) + V(0, sy * 0.01, 0), (0.1 * math.sin(k * 2), sy * 0.55, 1), 0.2 - 0.08 * t, 0.0185, k, 0.2)
        fl.append((q, r, GOLD, AMBER))
    fire = S.spikes("fire", fl, mat("bone"), 8, 4)
    P = S.verts(fire)
    fire.data.vertices.foreach_set("co", (P * V(0.5, 1, 1)).astype(np.float32).ravel())  # flat as a blade
    ghost(fire)
    core = Sdf().chain([tuple(path(t)) for t in np.linspace(0, 0.86, 10)], [0.0085 * (1 - 0.88 * t) for t in np.linspace(0, 1, 10)], n=3, k=0.002, col=GOLD)
    pale = rgb("#d9cdb4")
    fs = Sdf()  # the guard: two fox masks back to back
    for sx in (-1, 1):
        L = Loc(fs, (sx * 0.012, 0, 0.075), np.stack([V(0, 1, 0), V(-sx, 0, 0), V(0, 0, 1)], 1) if sx > 0 else np.stack([V(0, -1, 0), V(-sx, 0, 0), V(0, 0, 1)], 1), 0.42)
        L.ell((0, 0, 0), (0.09, 0.05, 0.075), k=0.03, col=pale)
        L.cone((0, -0.03, -0.015), (0, -0.09, -0.07), 0.042, 0.012, k=0.03, col=pale)
        L.cone((0.055, 0, 0.05), (0.1, 0.01, 0.18), 0.036, 0.005, k=0.02, col=rgb("#a8481c"), sym=True, squash=((0, 1, 0), 0.5))
    red = lambda P, N, c: mix(c * (0.75 + 0.45 * fbm(P, 40, 3))[:, None], rgb("#8f3513"), ss(0.0, 0.006, P[:, 2] - 0.093 - np.abs(P[:, 1]) * 0.35) * 0.92)  # noqa: E731
    ey = [((sx * 0.033, sy * 0.017, 0.079), 0.0058, GOLD) for sx in (-1, 1) for sy in (-1, 1)]
    arms = [([(0, sy * 0.01, 0.06), (0, sy * 0.06, 0.045), (0, sy * 0.1, 0.062), (0, sy * 0.105, 0.1)], [0.014, 0.011, 0.008, 0.001]) for sy in (-1, 1)]
    s = hilt(rgb("#3a1f16"), rgb("#6a3a24"), -0.14, 0.06, 0.0165, arms)
    tl = []
    for k in range(3):
        q, r = flame((0, 0, -0.15), (0.5 * math.sin(k * 2.1), 0.5 * math.cos(k * 2.1), -1), 0.12, 0.012, k + 20, 0.1)
        tl.append((q, r, GOLD, AMBER))
    return [fire, glow("core", core, 0.0022, 1500), S.body("fox", fs, mat("wood"), 0.0018, 9000, red, uv=8), orbs("eyes", ey, 8), S.body("hilt", s, mat("bark"), 0.0019, 9000, M.mossy(0.1), uv=8), ghost(S.spikes("tail", tl, mat("bone"), 6, 3)), grip((-0.11, 0.02), r=0.02, col=rgb("#7a2a14"))]


# ------------------------------------------------------------------ Verdant King

@piece("verdant_glaive", "weapon", "Verdant King", "Thornleaf Glaive", 7500, light=GREEN, at=[(0, -0.12, 0.75), (0, -0.12, 1.0)], power=1.1)
def verdant_glaive():
    s = pole(-0.92, 0.6, col=ANCIENT_L)
    for sy in (-1, 1):
        s.chain([(0, 0, 0.52), (0, sy * 0.04, 0.58), (0, sy * 0.075, 0.66), (0, sy * 0.05, 0.75)], [0.012, 0.0105, 0.0075, 0.001], k=0.007, col=ANCIENT_L)
    cen = lambda z: -0.55 * np.clip(z - 0.62, 0, 1) ** 2  # noqa: E731
    wd = lambda z: 0.088 * np.sin(np.pi * np.clip((z - 0.55) / 0.68, 0, 1) ** 0.72) ** 0.85 * (1 + 0.07 * (np.mod(z * 28, 1) - 0.5)) + 0.0015  # noqa: E731

    def green(P, c, t, y, u):
        v = np.abs(np.sin((P[:, 2] - np.abs(y) * 1.1) * 62))
        q = lerp(LEAF_D, LEAF * 1.05, (0.35 + 0.65 * fbm(P, 14, 3))[:, None])
        return mix(mix(q, rgb("#b8cc5a"), ss(0.12, 0.02, v) * 0.6), rgb("#c9b45a"), ss(0.82, 1.0, u) * 0.6)
    b = blade("leaf_blade", 0.56, 1.22, wd, lambda t: 0.008 - 0.004 * t, m="skin", col=LEAF, centre=cen, paint=green, rib=(0.012, 0.004, 0.0, 0.9), vox=0.0026, tris=18000, flat=0.2)
    zs = np.linspace(0.58, 1.16, 14)
    ve = [[(0, float(cen(z)), z) for z in zs]]
    ve2 = []
    for i, z in enumerate(np.linspace(0.63, 1.05, 8)):
        for sy in (-1, 1):
            w = min(float(wd(np.array(z + 0.02))), float(wd(np.array(z + 0.062))) * 1.05)
            ve2.append([(0, float(cen(z)), z), (0, float(cen(z + 0.025)) + sy * w * 0.4, z + 0.025), (0, float(cen(z + 0.062)) + sy * w * 0.8, z + 0.062)])
    g = np.random.default_rng(6)
    ls = GA.leaves_on([(0, sy * 0.05, 0.62) for sy in (-1, 1)] + [(0, 0, z) for z in (0.55, 0.5, 0.36, -0.35, -0.5)], g, (0.04, 0.075), 3)
    big = [leaf((0, sy * 0.012, 0.55), (0.2 * sy, sy, 0.45), (1, 0, 0.1), 0.15, 0.028, LEAF_D, LEAF, (0, sy * 0.01, -0.05)) for sy in (-1, 1)]
    buds = [((0.012 * math.cos(k * 2.2), 0.012 * math.sin(k * 2.2), 0.35 + 0.035 * k), 0.0058, GREEN) for k in range(5)]
    return [wood("shaft", s, 0.9), b, lines("midrib", ve, 0.0145, GREEN, 0.0024, 2200, 0.6), lines("veins", ve2, 0.0078, GREEN, 0.0018, 4200, 0.35), leaves("ivy", ls + big), orbs("buds", buds, 8), grip((-0.1, 0.1))]


@piece("verdant_shield", "shield", "Verdant King", "Shield of a Hundred Leaves", 9500, light=GREEN, at=[(0, -0.3, 0.0)], power=1.1)
def verdant_shield():
    base = Sdf().fn(lambda P: np.maximum((np.abs(P[..., 1] + 0.055 - 0.7 * P[..., 0] ** 2 - 0.25 * P[..., 2] ** 2) - 0.0085) * 0.7, np.hypot(P[..., 0] / 0.25, (P[..., 2] - 0.02) / 0.36) * 0.25 - 0.25), (-0.3, -0.1, -0.4), (0.3, 0.05, 0.42), k=0.004, col=ANCIENT_L)
    g, ls, ve = np.random.default_rng(7), [], []
    y0 = lambda x, z: -0.064 + 0.7 * x * x + 0.25 * z * z  # noqa: E731
    for row, (R, n, L, w) in enumerate(((0.93, 17, 0.17, 0.042), (0.68, 14, 0.17, 0.045), (0.42, 10, 0.16, 0.044), (0.18, 6, 0.13, 0.036))):
        for k in range(n):
            a = (k + 0.5 * (row % 2)) / n * 2 * math.pi
            x, z = math.sin(a) * 0.25 * R, 0.02 + math.cos(a) * 0.36 * R
            d = nrm(V(math.sin(a) * 1.0, -0.08 - 0.05 * row, math.cos(a) * 1.15))
            p = V(x, y0(x, z) - 0.008 - 0.012 * row, z) - d * L * 0.45
            c = lerp(LEAF, rgb("#a8b83c"), g.random() * 0.8) * (0.8 + 0.1 * row)
            it = leaf(p, d, (d[0] * 0.2 + g.normal(0, 0.08), -1, d[2] * 0.2), L * g.uniform(0.9, 1.15), w, LEAF_D, c, V(0, 0.018, 0))
            ls.append(it)
            if (k + row) % 2 == 0:
                ve.append([np.array(q) + V(0, -0.003, 0) for q in (it[0][1], it[0][3], it[0][5])])
    hs = Sdf().ell((0, -0.115, 0.02), (0.042, 0.028, 0.05), k=0.01, col=GREEN)
    hb = S.body("heart", hs, mat("glow"), 0.0032, 1100, lambda P, N, c: mix(c, GREEN * 0.3, ss(0.45, 0.65, fbm(P, 30, 3))), uv=5, ao=0)
    cg = Sdf()
    for k in range(6):
        a = k / 6 * 2 * math.pi
        cg.chain([(math.sin(a) * 0.075, -0.088, 0.02 + math.cos(a) * 0.08), (math.sin(a + 0.3) * 0.05, -0.128, 0.02 + math.cos(a + 0.3) * 0.055), (math.sin(a + 0.7) * 0.018, -0.147, 0.02 + math.cos(a + 0.7) * 0.02)], [0.0095, 0.0078, 0.004], k=0.006, col=ANCIENT_L)
    return [bark("board", base, 0.0042, 8000, 0.7), leaves("shell", ls), lines("veins", ve, 0.0036, GREEN, 0.0022, 6000, 0.5), hb, bark("claws", cg, 0.0028, 5000, 0.4), A.handle(-0.04)]


# ------------------------------------------------------------------ Wyrdstone

@piece("wyrd_hammer", "weapon", "Wyrdstone", "Runestone Maul", 7500, light=TEAL, at=[(0, -0.16, 0.72), (0, 0.16, 0.72)], power=1.3)
def wyrd_hammer():
    s = pole(-0.42, 0.56, 0.0155, 0.0185, rgb("#4b4038"), turns=1.6)
    for k in range(4):  # roots reach round the stone but do not touch its light
        a = k * math.pi / 2 + math.pi / 4
        s.chain([(math.cos(a) * 0.012, math.sin(a) * 0.012, 0.52), (math.cos(a) * 0.055, math.sin(a) * 0.035, 0.59), (math.cos(a) * 0.082, math.sin(a) * 0.03, 0.67), (math.cos(a) * 0.076, math.sin(a) * 0.026, 0.77), (math.cos(a) * 0.045, math.sin(a) * 0.02, 0.84)], [0.0125, 0.0115, 0.0095, 0.0075, 0.002], k=0.007, col=ANCIENT_L)
    st, core = rgb("#6d7370"), Sdf()
    hd = Sdf()
    for sy in (-1, 1):  # two halves of a standing stone, held apart by what is in it
        hd.box((0, sy * 0.105, 0.7), (0.06, 0.065, 0.084), rot(x=sy * 4), round=0.018, k=0.006, col=st)
        hd.box((0, sy * 0.165, 0.7), (0.052, 0.018, 0.074), rot(x=sy * 4), round=0.012, k=0.01, col=st * 1.1)
    hd.disp(lambda P: (fbm(P, 24, 4, 3) - 0.5) * 0.012 + np.maximum(S.noise(P, 40, 6) - 0.7, 0) * 0.02)
    stone = S.body("stone", hd, mat("stone"), 0.0032, 20000, lambda P, N, c: mix(wear(0.5, 16)(P, N, c), rgb("#5c6e30"), ss(0.56, 0.7, fbm(P, 14, 3, 9)) * ss(-0.2, 0.6, N[:, 2]) * 0.8), uv=5)
    core.box((0, 0, 0.7), (0.036, 0.05, 0.056), round=0.012, k=0.01, col=SPIRIT * 0.85)
    ru = Sdf()
    for sx in (-1, 1):
        for y in (-0.115, 0.115):
            runes(ru, [S.hit(hd, (0, y, 0.7), (sx, 0, 0))], 0.036, seed=int(20 + y * 50 + sx), rad=0.0044, col=TEAL, spread=(0, 0.8, 0))
    for sy in (-1, 1):
        runes(ru, [S.hit(hd, (0, sy * 0.1, 0.7), (0, sy, 0))], 0.036, seed=31 + sy, rad=0.0046, col=TEAL, spread=(0.8, 0, 0))
    cr = [((0, 0, 0.75), (0, 0.1, 1), 0.15, 0.02, TEAL * 0.3, SPIRIT * 0.9), ((0.01, 0.02, 0.75), (0.4, 0.5, 1), 0.1, 0.014, TEAL * 0.3, SPIRIT * 0.9), ((-0.01, -0.02, 0.75), (-0.4, -0.5, 1), 0.105, 0.014, TEAL * 0.3, SPIRIT * 0.9), ((0, 0, -0.42), (0, 0, -1), 0.07, 0.015, TEAL * 0.3, SPIRIT * 0.9)]
    chips = [(V(math.sin(k * 2.4) * 0.09, math.cos(k * 2.4) * 0.17, 0.85 + 0.018 * k), (math.sin(k), 1, math.cos(k)), 0.026, 0.0085, st * 0.8, st * 1.2) for k in range(6)]
    return [wood("haft", s, 0.5), stone, glow("core", core, 0.005, 700), on(stone, glow("runes", ru, 0.0022, 3000)), crystal("crystals", cr), crystal("chips", chips, "stone"), grip((-0.34, -0.14), (-0.05, 0.12), r=0.0245)]


@piece("wyrd_sword", "weapon", "Wyrdstone", "Shardsong", 6000, light=TEAL, at=[(0, -0.1, 0.4), (0, -0.1, 0.8)], power=1.3)
def wyrd_sword():
    g = np.random.default_rng(4)
    cr = [((0, 0, 0.13), (0, 0, 1), 0.86, 0.031, TEAL * 0.22, SPIRIT * 0.8)]
    for k in range(9):
        z, sy = 0.12 + 0.05 * k, 1 if k % 2 else -1
        cr.append(((0, sy * 0.012, z), (g.normal(0, 0.12), sy * 0.33, 1), g.uniform(0.15, 0.27) * (1.1 - 0.06 * k), g.uniform(0.013, 0.02), TEAL * 0.18, TEAL * 0.85))
    b = crystal("shards", cr)
    P = S.verts(b)
    b.data.vertices.foreach_set("co", (P * V(0.5, 1.15, 1)).astype(np.float32).ravel())
    s = Sdf().chain([(0, 0, -0.14), (0, 0, 0.09)], [0.0145, 0.017], k=0.005, col=rgb("#5f6562"))
    st = rgb("#6d7370")
    s.box((0, 0, 0.095), (0.026, 0.05, 0.026), round=0.008, k=0.008, col=st)
    for sy in (-1, 1):
        s.box((0, sy * 0.078, 0.105), (0.02, 0.036, 0.018), rot(x=sy * 18), round=0.006, k=0.008, col=st)
        s.box((0, sy * 0.115, 0.135), (0.015, 0.014, 0.03), rot(x=sy * -14), round=0.005, k=0.008, col=st)
    s.box((0, 0, -0.155), (0.021, 0.024, 0.02), round=0.007, k=0.006, col=st)
    s.disp(lambda P: (fbm(P, 45, 4, 3) - 0.5) * 0.006)
    stone = S.body("stone", s, mat("stone"), 0.002, 12000, wear(0.5, 22), uv=8)
    ru = Sdf()
    for sx in (-1, 1):
        runes(ru, [S.hit(s, (0, y, z), (sx, 0, 0), 0.1) for y, z in ((0, 0.095), (0.075, 0.105), (-0.075, 0.105))], 0.0135, seed=7 + sx, rad=0.0019, col=TEAL, spread=(0, 0.8, 0))
    return [b, stone, glow("runes", ru, 0.0013, 2200), grip((-0.125, 0.055), r=0.0195, col=rgb("#3a4a48")), crystal("pommel", [((0, 0, -0.165), (0, 0, -1), 0.045, 0.012, TEAL * 0.3, SPIRIT * 0.9)])]


# ------------------------------------------------------------------ Nightbloom

PINK_D, PINK = rgb("#5a2a7a"), rgb("#e58ac8")


@piece("bloom_staff", "weapon", "Nightbloom", "Staff of the Night Bloom", 9000, light=ROSE, at=[(0, -0.15, 0.95), (0, 0.15, 0.9)], power=1.5)
def bloom_staff():
    s = pole(-0.95, 0.72, col=rgb("#4a3f3a"))
    for k in range(4):
        a = k * math.pi / 2
        s.chain([(math.cos(a) * 0.012, math.sin(a) * 0.012, 0.66), (math.cos(a) * 0.05, math.sin(a) * 0.05, 0.72), (math.cos(a) * 0.085, math.sin(a) * 0.085, 0.71), (math.cos(a) * 0.1, math.sin(a) * 0.1, 0.665)], [0.01, 0.0078, 0.005, 0.001], k=0.006, col=rgb("#3d5230"))
    c, n = V(0, 0, 0.77), V(0, -0.35, 1)
    s.chain([(0, 0, 0.7), tuple(c)], [0.018, 0.028], k=0.01, col=rgb("#3d5230"))
    big = petals(c, n, 0.215, 8, PINK_D, PINK, 0.75, 0.33, 0.0, 14) + petals(c, n, 0.17, 7, PINK_D * 1.2, PINK * 1.05, 1.15, 0.36, 0.4, 14)
    inner = leaves("bloom_glow", petals(c, n, 0.115, 6, ROSE * 0.35, ROSE * 0.95, 1.5, 0.36, 0.2, 12), "glow")
    n1 = nrm(n)
    core = orbs("core", [(c + n1 * 0.055, 0.023, rgb("#ffd0e6"))], 14)
    fr = frame(n1)
    sta = [[c + n1 * 0.03, c + n1 * 0.1 + fr @ V(math.cos(a), math.sin(a), 0) * 0.022, c + n1 * 0.165 + fr @ V(math.cos(a), math.sin(a), 0) * 0.05] for a in np.linspace(0, 6.28, 8)[:-1]]
    g, vines_, bells, bl = np.random.default_rng(9), [], [], []
    for k in range(4):  # hanging bells
        a = k * math.pi / 2
        p = V(math.cos(a) * 0.1, math.sin(a) * 0.1, 0.668)
        l = 0.06 + 0.05 * g.random()
        vines_.append([p, p - V(0, 0, l)])
        bl += petals(p - V(0, 0, l), (0, 0, -1), 0.042, 5, PINK_D, PINK, 1.3, 0.42, a, 7)
        bells.append((p - V(0, 0, l + 0.016), 0.0085, ROSE))
    small = []
    for z, a in ((0.6, 0.5), (0.45, 2.8), (0.3, 5.0), (-0.3, 1.2), (-0.5, 4.1)):
        d = V(math.cos(a), math.sin(a), 0.35)
        small += petals(V(0, 0, z) + d * 0.016, d, 0.034, 5, PINK_D, PINK, 0.6, 0.42, z * 9)
        bells.append((V(0, 0, z) + d * 0.022, 0.0058, ROSE))
    ls = GA.leaves_on([(0, 0, z) for z in (0.68, 0.6, 0.45, 0.3, -0.3, -0.5)], g, (0.04, 0.065), 2)
    return [wood("shaft", s, 0.7), leaves("bloom", big + bl + small), inner, core, lines("stamens", sta, 0.0022, ROSE, 0.0016, 1200, 0.2), orbs("anthers", [(q[-1], 0.0056, rgb("#ffd0e6")) for q in sta] + bells, 8), lines("stalks", vines_, 0.0016, ROSE * 0.5, 0.0015, 500, 0.1), leaves("leaves", ls), grip((-0.1, 0.1))]


@piece("bloom_bow", "bow", "Nightbloom", "Moonvine Bow", 8000, light=ROSE, at=[(0, -0.08, 0.35), (0, -0.08, -0.35)], power=1.0)
def bloom_bow():
    s = Sdf()
    prof = S.spline(np.array([(0, 0.0, 0.0), (0, -0.022, 0.12), (0, -0.03, 0.27), (0, 0.03, 0.46), (0, 0.11, 0.6), (0, 0.146, 0.69)]), 6)
    n, fl, hs, vn, ls = len(prof), [], [], [], []
    g = np.random.default_rng(3)
    for sz in (1, -1):
        up = V(1, 1, sz)
        for k in range(3):
            s.chain([tuple((p + V(math.cos(a), math.sin(a) * 0.8, 0) * 0.0105 * (1 - 0.6 * i / n)) * up) for i, p in enumerate(prof) for a in (k * 2.094 + i * 0.34,)], [0.0098 * (1 - 0.45 * i / n) for i in range(n)], n=1, k=0.003, col=lerp(rgb("#33452a"), rgb("#5b4a3c"), k / 2))
        s.chain([tuple(V(*p) * up) for p in ((0, 0.142, 0.68), (0, 0.15, 0.75), (0, 0.105, 0.8), (0, 0.075, 0.76), (0, 0.1, 0.735))], [0.0085, 0.0075, 0.0055, 0.0035, 0.001], k=0.004, col=rgb("#4f6338"))
        vn.append([p * up + V(0.0125 * math.cos(i * 0.5), 0.011 * math.sin(i * 0.5), 0) for i, p in enumerate(prof[3:-2])])
        for i, r, sx in ((9, 0.05, 1), (13, 0.04, -1), (17, 0.045, 1), (22, 0.034, -1), (26, 0.026, 1)):
            p, d = prof[i] * up, nrm(V(sx * 0.75, -1, 0.2 * sz))
            fl += petals(p + d * 0.01, d, r, 6, PINK_D, PINK, 0.7, 0.4, i, 8)
            hs.append((p + d * (0.01 + r * 0.25), r * 0.17, ROSE))
        ls += GA.leaves_on([p * up for p in prof[7:-3:3]], g, (0.035, 0.055), 2, (0, -0.4, 0))
        for i in (15, 24):  # drops of light on threads
            p = prof[i] * up
            l = 0.05 + 0.04 * g.random()
            vn.append([p, p + V(0, -0.012, -l)])
            hs.append((p + V(0, -0.012, -l), 0.006, ROSE))
    s.ell((0, -0.004, 0), (0.017, 0.021, 0.07), k=0.012, col=rgb("#4a3f3a"))
    st = S.spikes("string", [([(0, 0.15, 0.7), (0, 0.15, 0), (0, 0.15, -0.7)], [0.0018] * 3, ROSE, ROSE)], mat("glow"), 5, 2)
    return [wood("vines", s, 0.5, 0.0024), leaves("bloom", fl), leaves("leaves", ls), orbs("hearts", hs, 8), lines("light", vn, 0.0038, ROSE, 0.0019, 3000, 0.4, n=2), st, grip((-0.058, 0.058), r=0.0245, flat=0.86)]


# ------------------------------------------------------------------ Curiosities

@piece("tree_staff", "weapon", "Curiosities", "Seedling of the World Tree", 12500, light=GREEN, at=[(0, -0.15, 0.95), (0, 0.15, 0.9), (0, 0, -0.85)], power=1.2)
def tree_staff():
    s, g = pole(-0.75, 0.62, 0.014, 0.022, ANCIENT_L), np.random.default_rng(11)
    for k in range(8):  # its roots still hold a little earth
        a = k / 8 * 2 * math.pi
        r = g.uniform(0.05, 0.085)
        s.chain([(math.cos(a) * 0.006, math.sin(a) * 0.006, -0.72), (math.cos(a) * r * 0.6, math.sin(a) * r * 0.6, -0.8), (math.cos(a + 0.4) * r, math.sin(a + 0.4) * r, -0.88), (math.cos(a + 0.8) * r * 0.5, math.sin(a + 0.8) * r * 0.5, -0.96)], [0.0105, 0.0085, 0.006, 0.001], k=0.007, col=ANCIENT_L)
    ends, vn = [], []
    for k in range(9):
        a = k * 2.4
        u = 0.35 + 0.65 * (k / 8)
        d = V(math.cos(a) * u, math.sin(a) * u, 0)
        z = 0.6 + 0.02 * (8 - k)
        p = [V(0, 0, z), V(0, 0, z + 0.06) + d * 0.07, V(0, 0, z + 0.13 + 0.06 * (1 - u)) + d * 0.14, V(0, 0, z + 0.2 + 0.14 * (1 - u)) + d * 0.2]
        s.chain([tuple(q) for q in p], [0.0135, 0.0095, 0.0065, 0.002], n=4, k=0.007, col=ANCIENT_L)
        ends += [p[2], p[3], lerp(p[2], p[3], 0.5)]
        vn.append([q + V(*(d * 0.004)) + V(0, 0, 0.005) for q in p[:3]])
    ls, fr = [], []
    for e in ends:
        for _ in range(4):
            q = e + g.normal(0, 0.032, 3)
            ls.append(leaf(q, nrm(q - V(0, 0, 0.8) + g.normal(0, 0.08, 3)), g.normal(0, 1, 3) + V(0, 0, 1.5), g.uniform(0.05, 0.075), g.uniform(0.017, 0.023), LEAF_D, lerp(LEAF, rgb("#b8cc5a"), g.random()), (0, 0, -0.012)))
    for e in ends[::2]:
        fr.append((e + g.normal(0, 0.02, 3) - V(0, 0, 0.02), g.uniform(0.008, 0.0125), GREEN))
    trunk = [[(math.cos(a + z * 7) * 0.0225, math.sin(a + z * 7) * 0.0225, z) for z in np.linspace(0.1, 0.62, 14)] for a in (0, 2.1, 4.2)]
    clod = Sdf().ell((0, 0, -0.83), (0.052, 0.052, 0.058), k=0.01, col=rgb("#3a2a1c")).disp(lambda P: (fbm(P, 30, 4) - 0.5) * 0.03)
    dots = [(V(math.cos(k * 2.4) * 0.05, math.sin(k * 2.4) * 0.05, -0.87 + 0.009 * k), 0.0045, GREEN) for k in range(9)]
    return [wood("tree", s, 0.9), leaves("crown", ls), orbs("fruit", fr, 8), lines("sap", trunk + vn, 0.0042, GREEN, 0.0022, 5000, 0.5), S.body("earth", clod, mat("bark"), 0.004, 3000, None, uv=8), orbs("seeds", dots, 6), grip((-0.1, 0.08), r=0.0225)]


@piece("firefly_jar", "weapon", "Curiosities", "Jar of a Thousand Fireflies", 6500, light=LIME, at=[(0, -0.12, 0.62), (0, 0.12, 0.6)], power=1.7)
def firefly_jar():
    s = Sdf().chain([(0, 0, -0.18), (0.002, 0.005, 0.1), (0, 0, 0.44)], [0.0175, 0.0165, 0.02], k=0.008, col=ANCIENT_L)
    c = V(0, 0, 0.58)
    for k in range(5):
        a = k / 5 * 2 * math.pi
        s.chain([(math.cos(a) * 0.012, math.sin(a) * 0.012, 0.42), (math.cos(a) * 0.055, math.sin(a) * 0.055, 0.475), (math.cos(a + 0.25) * 0.086, math.sin(a + 0.25) * 0.086, 0.54), (math.cos(a + 0.6) * 0.087, math.sin(a + 0.6) * 0.087, 0.62), (math.cos(a + 0.9) * 0.062, math.sin(a + 0.9) * 0.062, 0.69)], [0.0115, 0.0105, 0.0085, 0.007, 0.002], k=0.006, col=ANCIENT_L)
    prof = np.array([(0.0, 0.485), (0.05, 0.487), (0.075, 0.51), (0.079, 0.56), (0.077, 0.62), (0.062, 0.665), (0.045, 0.685), (0.045, 0.715)])

    def pos(T, Q):
        r, z = np.interp(T, np.linspace(0, 1, 8), prof[:, 0]), np.interp(T, np.linspace(0, 1, 8), prof[:, 1])
        return np.stack([np.sin(Q * math.pi) * r, np.cos(Q * math.pi) * r, z], -1)
    jar = sheet("jar", pos, lambda T, Q: rgb("#bfe8a0"), 24, 33, "ghost", 0.0008, fade=lambda T, Q: 0.42 + 0 * T)
    lid = Sdf().ell((0, 0, 0.722), (0.052, 0.052, 0.018), k=0.01, col=rgb("#7a5f40"))
    lash(lid, (0, 0, 0.695), (0, 0, 0.71), 0.05, A.FIBRE, 0.006, 0.0025)
    g, fl = np.random.default_rng(14), []
    for k in range(38):
        a, r = g.uniform(0, 6.28), 0.066 * math.sqrt(g.random())
        fl.append((V(math.cos(a) * r, math.sin(a) * r, g.uniform(0.51, 0.665)), g.uniform(0.003, 0.0085), lerp(LIME, GOLD, g.random() * 0.4)))
    for k in range(9):  # some have got out
        d = nrm(g.normal(0, 1, 3))
        fl.append((c + d * g.uniform(0.12, 0.2), g.uniform(0.003, 0.0048), LIME))
    gr = [leaf((0.03 * math.cos(k * 2.4), 0.03 * math.sin(k * 2.4), 0.49), (0.4 * math.cos(k), 0.4 * math.sin(k), 1), (math.cos(k), 1, 0), 0.06 + 0.02 * math.sin(k * 3), 0.006, LEAF_D, LEAF) for k in range(8)]
    ls = GA.leaves_on([(0.02, 0, 0.44), (-0.02, 0, 0.42), (0, 0.02, 0.4)], g, (0.035, 0.055), 3)
    return [wood("stick", s, 0.8), jar, S.body("lid", lid, mat("wood"), 0.0026, 4000, wear(0.5, 25), uv=8), orbs("fireflies", fl, 6), leaves("grass", gr + ls), grip((-0.13, 0.08), r=0.023)]


@piece("widow_fang", "weapon", "Curiosities", "Widow's Kiss", 5000, light=VIOLET, at=[(0, -0.08, 0.2)], power=0.8)
def widow_fang():
    cen = lambda z: -1.0 * np.clip(z - 0.08, 0, 1) ** 2  # noqa: E731
    b = blade("fang", 0.04, 0.4, pointed(0.04, 0.4, 0.022, 0.014, 0.6), lambda t: 0.0085 - 0.004 * t, centre=cen, m="horn", col=SHADOW * 1.5, vox=0.0015, tris=9000, flat=0.1, paint=lambda P, c, t, y, u: mix(c, VIOLET * 0.6, ss(0.5, 1.0, t) * 0.8))
    vn = [[(0, float(cen(z)), z) for z in np.linspace(0.06, 0.375, 10)]]
    s = hilt(INK, SHADOW * 1.4, -0.105, 0.035, 0.0145)
    ab = Sdf().ell((0, 0, 0.055), (0.026, 0.036, 0.03), k=0.012, col=SHADOW)
    ab.ell((0, 0, -0.125), (0.021, 0.021, 0.026), k=0.01, col=SHADOW)
    legs = []
    for sx in (-1, 1):
        for k, (y, u) in enumerate(((-0.06, 0.5), (-0.03, 1.0), (0.03, 1.0), (0.06, 0.5))):
            legs.append(([V(sx * 0.015, y * 0.4, 0.05), V(sx * 0.03 * u + sx * 0.012, y * 1.15, 0.082), V(sx * 0.035 * u, y * 1.5, 0.045), V(sx * 0.024 * u, y * 1.6, 0.0)], [0.0055, 0.0045, 0.0032, 0.0005], SHADOW, rgb("#6b4fa0")))
    ey = [(V(sx * 0.0235, y, z), r, VIOLET) for sx in (-1, 1) for y, z, r in ((-0.012, 0.064, 0.0058), (0.012, 0.064, 0.0058), (-0.006, 0.05, 0.004), (0.006, 0.05, 0.004))]
    hour = Sdf()
    for sx in (-1, 1):
        hour.cone((sx * 0.02, 0, -0.112), (sx * 0.02, 0, -0.125), 0.008, 0.002, k=0.001, col=VIOLET).cone((sx * 0.02, 0, -0.125), (sx * 0.02, 0, -0.138), 0.002, 0.008, k=0.001, col=VIOLET)
    drip = [((0, float(cen(0.4)) - 0.003, 0.412), 0.0055, VIOLET)]
    return [b, lines("venom", vn, 0.0098, VIOLET, 0.0016, 1500, 0.6), S.body("hilt", s, mat("horn"), 0.0018, 7000, None, uv=8), S.body("spider", ab, mat("horn"), 0.0018, 5000, None, uv=8), S.spikes("legs", legs, mat("horn"), 6, 4), orbs("eyes", ey, 8), glow("mark", hour, 0.0015, 900), orbs("drop", drip, 8)]

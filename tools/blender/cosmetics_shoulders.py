"""Shoulders of cosmetics.py."""
import math

import numpy as np

import arms3d as A
import armor3d as D
import druid_sets as DS
import gear_magic as M
import sculpt as S
from arms3d import BONE, LEAF, LEAF_D, Loc, crystal, feather, frame, leaf, runes
from cosmetics import (AMBER, GOLD, GREEN, LIME, MOONB, ROSE, SPIRIT, TEAL, TOXIC, VIOLET, antler, bark, bone, deer_skull, flame, ghost, glow, joints, leaves, lines, on, orbs, pads, piece, sheet, shoulder, spirit)
from cosmetics_head import INK, eyespot, luna, moth_wing
from creatures import mat, mix
from gear_magic import ANCIENT, ANCIENT_L, petals
from sculpt import Sdf, V, fbm, lerp, nrm, rgb, rot, smoothstep as ss

AT = [(-0.36, -0.1, 1.6), (0.36, -0.1, 1.6)]
P_ = "pauldron"


def both(*obs):
    return [(P_, o) for o in obs]


def top(es, sx, y=0.0, x=0.45, z=1.0):
    """A point on the uppermost plate and the way it looks."""
    e, c = es[sx][1][0]
    d = nrm(V(sx * x, y, z))
    return S.hit(es[sx][0], c, d, 0.3), d


@piece("stag_shoulders", "shoulders", "Ghost Stag", "Shoulders of the Fallen Herd", 9000, light=TEAL, at=AT)
def stag_shoulders():
    out, es = pads(D.BARK, 3)
    s, it, eyes, cr = Sdf(), [], [], []
    for sx in (-1, 1):
        a, d = shoulder(sx)
        L = Loc(s, a + V(sx * 0.055, -0.015, 0.085), rot(z=sx * 58) @ rot(x=8), 0.72)
        deer_skull(L)
        eyes += [(L.p((k * 0.058, -0.086, 0.026)), 0.0125, SPIRIT) for k in (-1, 1)]
        for k in (-1, 1):
            items, _, _ = antler(L.p((k * 0.045, 0.02, 0.1)), k * (1 if sx > 0 else 1), 0.5)
            it += [i for i in items]
        cr.append([L.p((0.0, -0.07, 0.1)), L.p((0.012, -0.03, 0.118)), L.p((-0.01, 0.02, 0.118)), L.p((0.02, 0.06, 0.105))])
    sk = bone("skulls", s, 0.003, 18000)
    an = ghost(S.spikes("antlers", it, mat("bone"), 7, 3), lambda P: 2.2)
    S.set_colour(an.data, np.broadcast_to(SPIRIT, (len(an.data.vertices), 3)))
    g, lv = np.random.default_rng(2), []
    for sx in (-1, 1):
        lv += DS.fringe(*es[sx][1][2], es[sx][2], sx, g, (0.07, 0.1), (0.017, 0.022))
    return out + both(sk, orbs("eyes", eyes), an, lines("cracks", cr, 0.0036, TEAL, host=sk), leaves("fringe", lv))


@piece("glowcap_shoulders", "shoulders", "Glowcap", "Glowcap Terraces", 9500, light=TEAL, at=AT, power=1.2)
def glowcap_shoulders():
    out, es = pads(D.BARK, 3, moss=0.9)
    g, caps, under, stems, small, spots = np.random.default_rng(5), Sdf(), Sdf(), Sdf(), Sdf(), Sdf()
    for sx in (-1, 1):
        for y, x, z, r, L in ((0.0, 0.5, 1.0, 0.082, 0.075), (-0.75, 0.55, 0.65, 0.056, 0.05), (0.8, 0.5, 0.7, 0.06, 0.055), (-0.35, 0.95, 0.5, 0.045, 0.055), (0.35, 1.0, 0.45, 0.05, 0.045), (-0.4, 0.1, 1.0, 0.035, 0.05)):
            p, d = top(es, sx, y, x, z)
            u = nrm(d * 0.55 + V(0, 0, 0.8))
            q = p + u * L
            F_ = frame(u)
            stems.cone(p - d * 0.006, q, r * 0.2, r * 0.16, k=0.004, col=rgb("#b9c4b0"))
            caps.ell(q, (r, r, r * 0.52), F_, k=0.002, col=rgb("#2d5a55"))
            caps.ell(q - u * r * 0.3, (r * 0.95, r * 0.95, r * 0.42), F_, k=0.002, mode="-", col=TEAL)
            under.ell(q + u * r * 0.05, (r * 0.9, r * 0.9, r * 0.2), F_, k=0.001, col=TEAL * 0.8)
            for k in range(7):
                a, w = g.uniform(0, 6.28), g.uniform(0.2, 0.8)
                dd = F_ @ V(math.cos(a) * w, math.sin(a) * w, 1.0)
                spots.ell(q + nrm(dd * V(1, 1, 1)) * 0 + F_ @ V(math.cos(a) * w * r, math.sin(a) * w * r, r * 0.52 * math.sqrt(1 - w * w)), r * g.uniform(0.07, 0.15), k=0.001, col=SPIRIT * 0.8)
        for _ in range(5):
            p, d = top(es, sx, g.uniform(-1, 1), g.uniform(0.0, 1.0), 0.8)
            M.mooncap(small, p, d * 0.5 + V(0, 0, 0.8), g.uniform(0.02, 0.035), g.uniform(0.007, 0.012))
    skin = lambda P, N, q: mix(mix(q, rgb("#16302e"), ss(0.45, 0.7, fbm(P, 20, 4)) * 0.6), rgb("#8fb8a8"), ss(0.45, 0.1, N[:, 2]) * 0.5)  # noqa: E731
    cap = S.body("caps", caps, mat("skin"), 0.0032, 16000, skin, uv=6, width=0.004)
    return out + both(cap, glow("gills", under, 0.0036, 3000), S.body("stems", stems, mat("skin"), 0.0034, 3000, None, uv=6), on(cap, glow("spots", spots, 0.0022, 6000)), S.body("small", small, mat("skin"), 0.0024, 5000, None, uv=6, width=0.003))


@piece("moth_shoulders", "shoulders", "Luna Moth", "Luna Wing Mantle", 9000, light=LIME, at=AT)
def moth_shoulders():
    s = Sdf()
    tone = [rgb("#cfd3b4"), rgb("#a9b08d"), rgb("#7d7f68"), rgb("#e3e4cc")]
    for sx in (-1, 1):
        a, _ = shoulder(sx)
        s.ell(a + V(sx * 0.0, 0, 0.0), (0.112, 0.112, 0.088), k=0.04, col=tone[1])
    s.clip(lambda P: 0.115 - np.abs(P[..., 0]), k=0.01)
    ob = S.body("fluff", s, mat("fur"), 0.01, 3000, None, uv=4)
    fur = S.fur("fluff_fur", ob, s, mat("fur"), lambda P, N: np.stack([P[:, 0] * 3, P[:, 1] * 2, P[:, 2] * 0 - 0.8], 1), lambda P, N: (0.06, 0.02), np.random.default_rng(3), tries=9000, split=2, stations=5, lift=0.25, spacing=0.42, tip=1.5, root=0.55, pal=tone)
    out = both(ob, fur)
    for sx in (-1, 1):
        a, _ = shoulder(sx)
        for L, W, up, bk, y in ((0.36, 0.105, 0.72, 0.35, 0.02), (0.3, 0.085, 0.12, 0.45, 0.04), (0.23, 0.065, -0.45, 0.35, 0.02)):
            pos = moth_wing(a + V(sx * 0.03, y, 0.045), sx, L, W, 0.15, up, bk, 0.2)
            w = sheet("wing", pos, luna, 70, 36, "cloth", 0.0015)
            out += both(w, on(w, sheet("spot", pos, lambda T, Q: LIME, 100, 64, "glow", 0.0015, eyespot(0.62, 0.0, 0.028 * L / 0.36, L, W), 0.0018)),
                        on(w, sheet("rim", pos, lambda T, Q: LIME * 0.8, 100, 64, "glow", 0.0015, lambda T, Q: (np.abs(np.abs(Q) - 0.8) < 0.035) & (T > 0.15) & (T < 0.93), 0.0016)))
    return out


@piece("raven_shoulders", "shoulders", "Raven Omen", "Raven Court Mantle", 10000, light=VIOLET, at=AT)
def raven_shoulders():
    out, es = pads(INK * 2.2, 3, kind="leather")
    g, fe, qu, s, eyes = np.random.default_rng(6), [], [], Sdf(), []
    for sx in (-1, 1):
        for j in (0, 1, 2):
            e, cc = es[sx][1][j]
            for y in np.linspace(-1.25, 1.25, 9 - j):
                d = nrm(V(sx * 0.8, y, 0.75 - 0.4 * j))
                p = S.hit(e, cc, d)
                f = feather(p, d * 0.65 + V(sx * 0.35, y * 0.25, 0.1 - 0.35 * j), d + V(0, 0, 0.3), (0.2 - 0.02 * j) * g.uniform(0.85, 1.2), 0.0215, INK, lerp(rgb("#2f2a3d"), rgb("#4b3a72"), g.random()), V(sx * 0.01, 0, -0.07), int(g.integers(99)))
                fe.append(f)
                if len(fe) % 2 == 0:
                    qu.append([f[0][1] + d * 0.002, f[0][6] + d * 0.002, f[0][11] + d * 0.002])
        a, _ = shoulder(sx)  # a raven's skull in front of each
        L = Loc(s, a + V(sx * 0.02, -0.105, 0.035), rot(z=sx * 14) @ rot(x=12), 0.6)
        L.ell((0, 0, 0), (0.055, 0.07, 0.052), k=0.02, col=BONE)
        L.chain([(0, -0.05, -0.005), (0, -0.13, -0.012), (0, -0.2, -0.05)], [0.034, 0.022, 0.003], k=0.02, col=BONE)
        L.ell((0.042, -0.03, 0.008), (0.022, 0.024, 0.022), k=0.005, sym=True, mode="-")
        eyes += [(L.p((k * 0.034, -0.028, 0.008)), 0.0105, VIOLET) for k in (-1, 1)]
    return out + both(leaves("feathers", fe, "skin"), lines("quills", qu, 0.0024, VIOLET, 0.0019, 4000), bone("skulls", s, 0.0026, 7000), orbs("eyes", eyes, 8))


@piece("heart_shoulders", "shoulders", "Forest Heart", "Embers of the Heartwood", 10500, light=GOLD, at=AT, power=1.3)
def heart_shoulders():
    out, es = pads(ANCIENT * 1.25, 4, 0.102, moss=0.35, tris=14000)
    s, gl, it, hearts, sp = Sdf(), [], [], [], []
    for sx in (-1, 1):
        p, d = top(es, sx, 0.0, 0.5, 1.0)
        c = p + d * 0.045
        hearts.append(M.heart(c, 0.046, s, ANCIENT_L, 0 if sx > 0 else 2))
        for k in range(8):  # rays of bark open round it like a flower
            a = k / 8 * 2 * math.pi
            o = frame(d) @ V(math.cos(a), math.sin(a), 0)
            L = 0.15 if k % 2 == 0 else 0.1
            it.append(([p + o * 0.03, p + o * 0.075 + d * L * 0.45, p + o * 0.08 + d * L], [0.0155, 0.0115, 0.001], ANCIENT, ANCIENT_L * 1.5))
            sp.append((p + o * 0.08 + d * L, 0.0048, GOLD))
        g = np.random.default_rng(4 + sx)
        for k in range(9):
            q, dd = top(es, sx, lerp(-1.1, 1.1, k / 8), 0.6, 0.7)
            gl.append(S.creep(es[sx][0], q, (sx * 0.4, g.uniform(-0.5, 0.5), -1), 0.17, g, 13, 0.42))
    host = out[1][1], out[0][1]
    cr = [lines("cracks", gl[:9], 0.0048, GOLD, 0.0024, 9000, host=host[1]), lines("cracks", gl[9:], 0.0048, GOLD, 0.0024, 9000, host=host[0])]
    return out + both(*hearts, bark("cages", s, 0.0032, 12000, 0.3), S.spikes("rays", it, mat("bark"), 7, 3), orbs("sparks", sp, 6), *cr)


@piece("blight_shoulders", "shoulders", "Blight Thorn", "Thornlord Spines", 9000, light=TOXIC, at=AT, power=1.1)
def blight_shoulders():
    out, es = pads(rgb("#2c3324"), 3, moss=0.3)
    g, th, tips, s, pus = np.random.default_rng(3), [], [], Sdf(), []
    for sx in (-1, 1):
        for y, x, z, L, r in ((0.0, 0.7, 0.9, 0.34, 0.03), (-0.65, 0.7, 0.7, 0.24, 0.024), (0.65, 0.7, 0.75, 0.27, 0.025), (-0.3, 1.0, 0.3, 0.17, 0.019), (0.35, 1.0, 0.3, 0.18, 0.019), (-1.0, 0.4, 0.4, 0.15, 0.016)):
            p, d = top(es, sx, y, x, z)
            pts = [p - d * 0.012, p + d * L * 0.4 + V(0, 0, -0.01), p + d * L * 0.72 + V(-sx * 0.0, 0, L * 0.16), p + d * L * 0.85 + V(-sx * 0.03, 0, L * 0.5)]
            th.append((pts, [r, r * 0.75, r * 0.45, 0.0008], rgb("#20271a"), rgb("#4d5a26")))
            tips.append(([lerp(pts[1], pts[2], 0.7), pts[2], lerp(pts[2], pts[3], 0.55), pts[3] + V(0, 0, 0.004)], [r * 0.535, r * 0.485, r * 0.27, 0.001], TOXIC * 0.35, TOXIC))
        for k in range(5):
            p, d = top(es, sx, g.uniform(-1, 1), 0.5, 0.8)
            q = S.creep(es[sx][0], p, (sx, g.uniform(-1, 1), -0.5), 0.26, g, 14, 0.35, 0.006)
            s.chain([tuple(v) for v in q], [0.0092 * (1.1 - 0.6 * i / 13) for i in range(len(q))], n=2, k=0.004, col=rgb("#36422a"))
            for i in range(2, len(q), 3):
                n = nrm(es[sx][0].normal(q[i][None])[0] + g.normal(0, 0.3, 3))
                th.append(([q[i], q[i] + n * 0.014, q[i] + n * 0.03], [0.0055, 0.0035, 0.0005], rgb("#2a3320"), rgb("#9aa84a")))
        for _ in range(6):
            p, d = top(es, sx, g.uniform(-1.1, 1.1), g.uniform(0.4, 1), g.uniform(0.2, 0.8))
            pus.append((p, g.uniform(0.007, 0.014), TOXIC))
    return out + both(S.spikes("spines", th, mat("horn"), 7, 3), S.spikes("spine_tips", tips, mat("glow"), 7, 3), S.body("vines", s, mat("bark"), 0.0034, 12000, None, uv=7), orbs("blisters", pus, 8))


@piece("wolf_shoulders", "shoulders", "Moon Wolf", "Twin Moonwolves", 6500, light=MOONB, at=AT, power=1.3)
def wolf_shoulders():
    out, es = pads(rgb("#4a505a"), 3, kind="leather")
    s, eyes, man, g = Sdf(), [], [], np.random.default_rng(5)
    ln = []
    for sx in (-1, 1):
        a, _ = shoulder(sx)
        L = Loc(s, a + V(sx * 0.055, -0.045, 0.1), rot(z=sx * 32) @ rot(x=4), 0.88)
        A.wolf_head(L, lerp(MOONB, SPIRIT, 0.45), MOONB, SPIRIT)
        eyes += [(L.p((k * 0.05, -0.1, 0.024)), 0.0115, rgb("#f0fbff")) for k in (-1, 1)]
        for k in range(13):
            an = k / 13 * 2 * math.pi
            p = L.p((math.sin(an) * 0.075, 0.05, math.cos(an) * 0.07))
            q, r = flame(p, L.R @ V(math.sin(an) * 0.6, 1.0, math.cos(an) * 0.6), g.uniform(0.12, 0.21), 0.0175, k, 0.05)
            man.append((q, r, MOONB, SPIRIT))
        for j in (1, 2):
            e, cc = es[sx][1][j]
            ln.append([S.hit(e, cc, nrm(V(sx * 0.9, y, -0.05))) + V(sx * 0.006, 0, 0) for y in np.linspace(-1, 1, 7)])
    wolf = spirit("wolves", s, lerp(MOONB, SPIRIT, 0.4), 0.0042, 5000, lambda P: 2.0)
    return out + both(wolf, orbs("eyes", eyes), ghost(S.spikes("manes", man, mat("bone"), 6, 2), lambda P: 0.75), lines("seams", ln, 0.0034, MOONB, 0.0024, 2500))


@piece("fox_shoulders", "shoulders", "Foxfire", "Foxfire Lanterns", 10000, light=AMBER, at=[(-0.45, -0.05, 1.55), (0.45, -0.05, 1.55)], power=1.5)
def fox_shoulders():
    out, es = pads(rgb("#5a2414"), 3, kind="leather")
    s, fr, core, fl, ls = Sdf(), Sdf(), [], [], []
    for sx in (-1, 1):
        p, d = top(es, sx, 0.15, 0.5, 1.0)
        arm = [p - d * 0.01, p + V(sx * 0.03, 0.0, 0.1), p + V(sx * 0.09, -0.01, 0.17), p + V(sx * 0.17, -0.02, 0.165), p + V(sx * 0.2, -0.025, 0.115)]
        s.chain([tuple(q) for q in arm], [0.0175, 0.0145, 0.0115, 0.0085, 0.0045], n=5, k=0.01, col=ANCIENT_L)
        s.chain([tuple(arm[2]), tuple(arm[2] + V(sx * 0.03, 0.02, 0.06)), tuple(arm[2] + V(sx * 0.02, 0.03, 0.11))], [0.009, 0.0065, 0.0012], k=0.008, col=ANCIENT_L)
        for q0, L, r in ((arm[4], 0.05, 0.043), (lerp(arm[2], arm[3], 0.1), 0.03, 0.028)):
            c = q0 - V(0, 0, L + r * 1.45)
            fr.cone(q0, c + V(0, 0, r * 1.45), 0.0022, k=0.001, col=A.BRASS)
            for z, k in ((1.3, 0.6), (-1.25, 0.62)):
                fr.ell(c + V(0, 0, r * z), (r * k, r * k, r * 0.2), k=0.003, col=A.BRASS * 0.8)
            for k in range(6):
                a = k * math.pi / 3
                o = V(math.cos(a), math.sin(a), 0)
                fr.chain([tuple(c + o * r * 0.55 + V(0, 0, r * 1.25)), tuple(c + o * r), tuple(c + o * r * 0.58 - V(0, 0, r * 1.2))], [0.0033, 0.0028, 0.0033], k=0.002, col=A.BRASS)
            core.append((c - V(0, 0, r * 0.25), r * 0.5, GOLD))
            for k in range(4):
                q, w = flame(c - V(0, 0, r * 0.5), (0.25 * math.sin(k * 1.6), 0.25 * math.cos(k * 1.6), 1), r * 1.9, r * 0.4, k + int(r * 1000), 0.05)
                fl.append((q, w, GOLD, AMBER))
        g = np.random.default_rng(7)
        for k in range(7):
            q = lerp(arm[1], arm[3], k / 6)
            ls.append(leaf(q, g.normal(0, 1, 3) + V(0, 0, 0.5), g.normal(0, 1, 3), 0.05, 0.0145, rgb("#6a2410"), lerp(rgb("#c25a1c"), rgb("#e0a03c"), g.random()), (0, 0, -0.012)))
        for y in np.linspace(-0.09, 0.09, 6):  # autumn leaves for a fringe
            e, cc = es[sx][1][2]
            q = S.hit(e, cc, nrm(es[sx][2] * 0.35 + V(sx * 0.75, y * 9, 0)))
            ls.append(leaf(q, es[sx][2] + V(sx * 0.1, y * 2.5, 0), nrm(q - cc), 0.085, 0.022, rgb("#6a2410"), rgb("#c25a1c"), nrm(q - cc) * 0.012))
    return out + both(bark("arms", s, 0.0034, 8000), S.body("frames", fr, mat("metal"), 0.0024, 12000, A.wear(0.4, 28), uv=7), orbs("cores", core, 10), ghost(S.spikes("flames", fl, mat("bone"), 7, 3), lambda P: 0.95), leaves("autumn", ls))


@piece("verdant_shoulders", "shoulders", "Verdant King", "Great Leaf Pauldrons", 9500, light=GREEN, at=AT)
def verdant_shoulders():
    out, es = pads(D.BARK, 2, moss=1.0)
    big = []
    for sx in (-1, 1):
        a, _ = shoulder(sx)
        for k, (yaw, L, W, up) in enumerate(((0.0, 0.33, 0.105, 0.42), (-0.85, 0.27, 0.08, 0.36), (0.85, 0.28, 0.085, 0.4), (-0.42, 0.24, 0.075, 0.05), (0.45, 0.24, 0.075, 0.05))):
            root = a + V(-sx * 0.02, math.sin(yaw) * 0.04, 0.088 - 0.012 * k)
            d = nrm(V(sx * math.cos(yaw), math.sin(yaw), up))
            sd = nrm(np.cross(d, V(0, 0, 1)))
            nn = np.cross(sd, d)

            def pos(T, Q, root=root, d=d, sd=sd, nn=nn, L=L, W=W):
                w = W * np.sin(np.pi * np.clip(T, 0, 1) ** 0.7) ** 0.85 * (1 + 0.07 * np.abs(np.sin(T * 24))) + 0.0015
                return root + d * (T * L)[..., None] + sd * (Q * w)[..., None] + nn * (0.25 * w * np.abs(Q) - 0.03 * np.sin(Q * 0) + 0.02 * np.sin(T * 14 + np.abs(Q) * 5) * np.abs(Q) * W / 0.1)[..., None] - V(0, 0, 1) * (T ** 2 * L * 0.75)[..., None]
            tone = 0.75 + 0.25 * (k % 2)
            lf = sheet("leaf", pos, lambda T, Q, tone=tone: lerp(LEAF_D * 1.1, LEAF * tone, ss(0.0, 0.9, T)[..., None]) * (0.8 + 0.3 * np.abs(np.sin(T * 24)))[..., None], 64, 30, "leaf", 0.0018)
            vein = lambda T, Q: (np.abs(Q) < 0.045 * (1.25 - T)) | ((np.abs(np.mod(T * 7.5 - np.abs(Q) * 1.9, 1) - 0.5) < 0.055) & (np.abs(Q) < 0.82) & (T > 0.08) & (T < 0.93))  # noqa: E731
            big += [lf, on(lf, sheet("veins", pos, lambda T, Q: GREEN * lerp(1.0, 0.7, np.abs(Q))[..., None], 150, 90, "glow", 0.0018, vein, 0.0016))]
    dew = []
    g = np.random.default_rng(3)
    for sx in (-1, 1):
        for _ in range(5):
            p, d = top(es, sx, g.uniform(-1, 1), 0.2, 1)
            dew.append((p + V(0, 0, 0.02), g.uniform(0.005, 0.009), LIME))
    return out + both(*big, orbs("dew", dew, 8))


@piece("wyrd_shoulders", "shoulders", "Wyrdstone", "Floating Menhirs", 9500, light=TEAL, at=AT, power=1.2)
def wyrd_shoulders():
    st = rgb("#676d6b")
    s, ru, cr, li, g = Sdf(), Sdf(), [], [], np.random.default_rng(11)
    for sx in (-1, 1):
        a, _ = shoulder(sx)
        s.ell(a + V(sx * 0.012, 0, -0.012), (0.118, 0.12, 0.1), k=0.02, col=st)
        s.ell(a + V(sx * 0.012, 0, -0.04), (0.102, 0.104, 0.1), k=0.004, mode="-", col=st)
        for k, (y, x, L, w) in enumerate(((0.0, 0.1, 0.2, 0.034), (-0.115, 0.055, 0.14, 0.027), (0.115, 0.06, 0.15, 0.028), (-0.06, 0.17, 0.105, 0.022), (0.065, 0.17, 0.11, 0.022))):
            R = rot(y=sx * (12 + 130 * x), x=y * 130)
            c = a + V(sx * x, y, 0.135 + L * 0.42 - x * 0.45)
            s.box(c, (w, w * 0.62, L * 0.5), R @ rot(z=k * 23), round=0.008, k=0.002, col=st * g.uniform(0.85, 1.15))
            for m in (-1, 0, 1):
                q = S.hit(Sdf().box(c, (w, w * 0.62, L * 0.5), R @ rot(z=k * 23), round=0.008), c + R @ V(0, 0, m * L * 0.27), R @ V(sx * 0.2, -1, 0), 0.1)
                runes(ru, [q], 0.0125 if k == 0 else 0.0095, seed=k * 5 + m + 9, rad=0.0021, col=TEAL, spread=(1, 0, 0))
            cr.append((c - R @ V(0, 0, L * 0.5 + 0.006), tuple(-(R @ V(0, 0, 1))), 0.05, 0.011, TEAL * 0.3, SPIRIT * 0.9))
        for k in range(7):
            an = lerp(-1.3, 1.3, k / 6)
            p = a + V(sx * 0.115 * math.cos(an), 0.118 * math.sin(an), -0.02)
            li.append([p + V(0, 0, 0.045), p + V(sx * 0.004, 0, 0.0)])
    s.clip(lambda P: 0.112 - np.abs(P[..., 0]), k=0.004)
    s.clip(lambda P: np.where(P[..., 2] < 1.5, joints(1)[3][2] - 0.045 - P[..., 2], -1), k=0.004)
    s.disp(lambda P: (fbm(P, 26, 4, 3) - 0.5) * 0.009)
    ob = S.body("stones", s, mat("stone"), 0.0036, 26000, DS.mossed(0.6, 16), uv=5)
    return both(ob, on(ob, glow("runes", ru, 0.0018, 6000)), on(ob, lines("grooves", li, 0.0042, TEAL, taper=0.2)), crystal("sparks", cr))


@piece("bloom_shoulders", "shoulders", "Nightbloom", "Nightbloom Boughs", 11000, light=ROSE, at=AT)
def bloom_shoulders():
    out, es = pads(D.BARK, 3, moss=0.9)
    g, fl, inner, hearts, it, ls, vs, buds = np.random.default_rng(9), [], [], [], [], [], Sdf(), []
    for sx in (-1, 1):
        for y, x, z, r in ((0.0, 0.55, 1.0, 0.09), (-0.8, 0.6, 0.65, 0.062), (0.8, 0.6, 0.7, 0.066), (-0.3, 1.0, 0.25, 0.05), (0.4, 1.0, 0.25, 0.05)):
            p, d = top(es, sx, y, x, z)
            fl += petals(p + d * 0.008, d, r, 9, rgb("#2c1740"), rgb("#8a5ab0"), 0.5, 0.36, y)
            fl += petals(p + d * 0.012, d, r * 0.8, 7, rgb("#3c1d50"), rgb("#a878c8"), 0.85, 0.38, y + 0.3)
            inner += petals(p + d * 0.014, d, r * 0.55, 6, ROSE * 0.5, ROSE, 1.1, 0.36, y)
            hearts.append((p + d * (0.014 + r * 0.22), r * 0.15, rgb("#ffd0a0")))
        for k in range(6):
            p, d = top(es, sx, lerp(-1.2, 1.2, k / 5), 1.0, -0.05)
            L = g.uniform(0.14, 0.27)
            q = [p, p + V(sx * 0.025, 0, -L * 0.3), p + V(sx * 0.03, 0, -L * 0.7), p + V(sx * 0.026, 0, -L)]
            vs.chain([tuple(v) for v in q], [0.0028] * 4, k=0.002, col=LEAF_D)
            buds += [(lerp(q[1], q[3], t), 0.0085 - 0.003 * t, ROSE) for t in (0.0, 0.5, 1.0)]
            ls.append(leaf(q[1], (sx * 0.5, g.normal(), -0.3), (sx, 0, 0.5), 0.045, 0.013, LEAF_D, LEAF * 0.7))
        for k in range(9):
            p, d = top(es, sx, g.uniform(-1.1, 1.1), g.uniform(0.2, 1), g.uniform(0.3, 1))
            t = np.cross(d, g.normal(0, 1, 3))
            ls.append(leaf(p, nrm(t) + d * 0.35, d, g.uniform(0.07, 0.11), 0.024, LEAF_D, LEAF * 0.75, d * -0.015))
    return out + both(leaves("petals", fl), leaves("light_petals", inner, "glow"), orbs("hearts", hearts, 10), S.body("strands", vs, mat("wood"), 0.0022, 3000, None, uv=6), orbs("buds", buds, 6), leaves("green", ls))

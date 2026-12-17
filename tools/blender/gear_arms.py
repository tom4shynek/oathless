"""Clubs, swords, daggers, bows and shields in four tiers (Content Bible v2, chapter 6; the daggers are ours)
(Blender, headless).

Common: plain copper, wood and bone. Uncommon: better bound and forged. Rare: iron and hardwood with a green stone.
Epic: ancient bark opened by the warm light of the forest, antlers and forest bloom - like the staves of gear_magic.py.

Run:
  Blender -b --factory-startup --python tools/blender/gear_arms.py -- [only=guardian_maul] [look=/dir]
    -> assets/source_models/weapons/<item id>.gltf + textures/;  look = check pictures only, nothing exported
"""
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arms3d as A  # noqa: E402
import gear_magic as M  # noqa: E402
import sculpt as S  # noqa: E402
from arms3d import BARK, BONE, BONE_D, BRASS, COPPER, FIBRE, IRON, LE, LE_D, LE_L, LEAF, LEAF_D, MOSS, RUNE, RUNE_L, RUST, STEEL, WOOD, WOOD_D, WOOD_L, Loc, blade, bony, crystal, helix, lash, leaf, lenses, limb, pointed, runes, string, verdigris, wear  # noqa: E402
from creatures import mat, mix  # noqa: E402
from gear_magic import ANCIENT, ANCIENT_L, PRIMAL_L, SILK, glowing, heart, mossy, petals  # noqa: E402
from sculpt import Sdf, V, fbm, lerp, noise, nrm, rgb, rot, smoothstep as ss  # noqa: E402

HARD = rgb("#4a3022")  # hardwood
GOLDEN = rgb("#c2a640")


def without(parts, *names):
    """The parts of a finished weapon less some of them."""
    out = []
    for p in parts:
        if p.name.split(".")[0] in names:
            bpy.data.objects.remove(p)
        else:
            out.append(p)
    return out


def gnarl(s, a=0.004, f=55):
    return s.disp(lambda P: (fbm(P * V(1, 1, 0.3), f, 3) - 0.5) * a)


def cracked(s, a=0.006, f=48):
    return s.disp(lambda P: (np.abs(fbm(P * V(1, 1, 0.35), f, 3) - 0.5) * 2 - 0.3) * a)


def blossom(items):
    """Flowers (point, direction, size) -> petals and their lit hearts."""
    fl, hs = [], []
    for p, n, r in items:
        fl += petals(p, n, r, 5, turn=r * 60)
        hs.append((V(*p) + nrm(V(*n)) * r * 0.16, r * 0.17, RUNE_L))
    return fl, S.eyes("bloom_hearts", hs, mat("glow"), 8)


def leaves_on(pts, g, L=(0.03, 0.048), n=1, out=(0, 0, 0)):
    ls = []
    for p in pts:
        for _ in range(n):
            d = nrm(V(g.normal(0, 0.7), g.normal(0, 0.7), g.uniform(-0.6, 0.8)) + V(*out))
            ls.append(leaf(V(*p) + d * 0.006, d, (g.normal(), g.normal() * 0.4, 1), g.uniform(*L), g.uniform(0.008, 0.0125), LEAF_D * 0.9, lerp(LEAF, GOLDEN, g.random() * 0.7), (0, 0, -0.01)))
    return ls


def horned(s, pts, r, tines, col, k=0.006):
    """An antler drawn into a field: beam through pts, tines = (index, direction, length)."""
    n = len(pts) - 1
    s.chain([tuple(p) for p in pts], [r * (1 - 0.62 * i / n) for i in range(n)] + [0.0012], n=4, k=k, col=col)
    for i, d, L in tines:
        b, d = V(*pts[i]), nrm(V(*d))
        s.chain([tuple(b), tuple(b + d * L * 0.55), tuple(b + d * L + V(0, 0, L * 0.18))], [r * 0.66, r * 0.45, 0.001], k=k, col=col)


def stone_claws(s, c, r, col, n=4, down=-1):
    for i in range(n):
        a = i * 2 * math.pi / n + 0.5
        x, y = math.cos(a), math.sin(a)
        s.chain([(x * r * 0.55, y * r * 0.55, c - down * r), (x * r * 1.35, y * r * 1.35, c), (x * r * 1.25, y * r * 1.25, c + down * r * 1.5), (x * r * 0.5, y * r * 0.5, c + down * r * 2.4)], [r * 0.45, r * 0.4, r * 0.3, 0.001], k=0.004, col=col)


# ------------------------------------------------------------------ clubs

def haft(z0, z1, r0, r1, col, sway=0.006):
    c = lambda z: (sway * 0.6 * math.sin(z * 7), sway * math.sin(z * 5.5 + 0.8))  # noqa: E731
    return M.stick(c, z0, z1, r0, r1, 13, col), c


def wooden_club():
    """Common: a root torn from the ground, its burr left on. 0.75 m."""
    s, c = haft(-0.17, 0.36, 0.0165, 0.027, WOOD_L * 0.8)
    s.chain([(*c(0.32), 0.32), (0.0, 0.004, 0.44), (0.004, -0.002, 0.52), (0.0, 0.0, 0.565)], [0.028, 0.044, 0.05, 0.034], k=0.02, col=WOOD * 1.05)
    for a, z, r in ((0.4, 0.5, 0.024), (2.2, 0.46, 0.021), (3.9, 0.53, 0.025), (5.2, 0.42, 0.019), (1.3, 0.55, 0.018), (3.1, 0.43, 0.022), (0.0, 0.42, 0.02)):
        s.ell((math.cos(a) * 0.04, math.sin(a) * 0.047, z), r * 1.1, k=0.01, col=BARK * 1.4)
    for a, z, L in ((2.9, 0.33, 0.045), (5.6, 0.25, 0.03)):
        s.cone((*c(z), z), (math.cos(a) * L, math.sin(a) * L, z + L * 0.8), 0.011, 0.0085, k=0.01, col=BARK * 1.3)
    s.ell((*c(-0.17), -0.175), (0.023, 0.023, 0.018), k=0.01, col=BARK * 1.3)
    gnarl(s, 0.0075, 40)
    peeled = lambda P, N, q: wear(0.5, 16)(P, N, mix(q, BARK * 1.2, ss(0.47, 0.54, fbm(P * V(1, 1, 0.3), 22, 3, 4)) * 0.85))  # noqa: E731
    w = lash(Sdf(), (*c(-0.03), -0.09), (*c(0.03), 0.08), 0.0275, FIBRE * 0.9, 0.0095, 0.0036)
    w.chain([(0.02, 0.0, -0.085), (0.028, 0.004, -0.12), (0.024, 0.004, -0.16)], [0.0024, 0.002, 0.0032], k=0.002, col=FIBRE)
    return [S.body("root", s, mat("bark"), 0.0026, 16000, peeled, uv=7), S.body("wrap", w, mat("cloth"), 0.002, 6000, wear(0.5, 28), uv=8)]


def reinforced_club():
    """Uncommon: the same club dressed smooth, bound with leather and set with bone spikes. 0.8 m."""
    s, c = haft(-0.19, 0.36, 0.0165, 0.026, WOOD * 1.05, 0.003)
    s.chain([(*c(0.32), 0.32), (0, 0, 0.43), (0, 0, 0.53), (0, 0, 0.59)], [0.028, 0.046, 0.054, 0.038], k=0.018, col=WOOD * 0.95)
    gnarl(s, 0.005)
    it = []
    for j, (z, n) in enumerate(((0.43, 5), (0.5, 6), (0.565, 5))):
        for i in range(n):
            a = i * 2 * math.pi / n + j * 0.55
            d = V(math.cos(a), math.sin(a), 0.25 * j)
            b = V(0, 0, z) + d * V(0.038, 0.038, 0)
            it.append(([tuple(b), tuple(b + d * 0.026), tuple(b + d * 0.056 + V(0, 0, 0.012))], [0.0125, 0.0095, 0.0008], BONE_D * 1.3, BONE))
    w = lash(Sdf(), (*c(-0.05), -0.1), (*c(0.05), 0.09), 0.0268, LE, 0.013, 0.003)
    for z0, z1, r0, r1 in ((0.345, 0.405, 0.0455, 0.0555), (0.455, 0.475, 0.0605, 0.062), (0.525, 0.545, 0.0625, 0.062)):
        lash(w, (0, 0, z0), (0, 0, z1), r0, LE_L * 0.9, 0.01, 0.0032, rb=r1, cross=True)
    b = Sdf()  # a knuckle of bone for a pommel
    for sy in (-1, 1):
        b.ell((0, sy * 0.0165, -0.2), (0.0185, 0.0205, 0.02), k=0.01, col=BONE)
    b.cone((0, 0, -0.195), (0, 0, -0.165), 0.018, 0.019, k=0.01, col=BONE)
    return [S.body("wood", s, mat("wood"), 0.0026, 15000, wear(0.6, 20), uv=7), S.spikes("bone_spikes", it, mat("bone"), seg=8, steps=4), S.body("wrap", w, mat("leather"), 0.002, 12000, wear(0.5, 28), uv=8), S.body("knuckle", b, mat("bone"), 0.002, 4000, bony(), uv=7)]


def bonecrusher():
    """Rare: a hardwood haft driven through the thigh bone of a giant, iron round its neck, green runes cut in. 0.9 m."""
    s, c = haft(-0.22, 0.4, 0.0165, 0.022, HARD * 1.15, 0.002)
    for k in (0, 1):
        s.chain(helix(0.12, 0.4, lambda t: 0.017, 1.2, k * math.pi, 14), [0.0105] * 14, n=3, k=0.003, col=BARK * 1.4 if k else HARD * 1.2)
    stone_claws(s, -0.235, 0.0165, BARK * 1.4)
    gnarl(s, 0.0035)
    b = Sdf()
    b.chain([(0, -0.07, 0.53), (0, 0, 0.515), (0, 0.07, 0.53)], [0.05, 0.043, 0.05], k=0.02, col=BONE)
    for sy in (-1, 1):  # the two joints strike
        b.ell((0.026, sy * 0.108, 0.545), (0.044, 0.04, 0.05), k=0.018, col=BONE)
        b.ell((-0.026, sy * 0.108, 0.535), (0.042, 0.038, 0.048), k=0.018, col=BONE)
        b.ell((0, sy * 0.152, 0.548), (0.012, 0.02, 0.05), k=0.012, mode="-")
    b.disp(lambda P: 0.004 * ss(0.02, 0.006, np.abs(fbm(P, 12, 3, 5) - 0.5)) + (fbm(P, 30, 3) - 0.5) * 0.003)
    it = []
    for sy in (-1, 1):
        for x, z in ((0.0, 0.0), (0.022, 0.0), (-0.022, 0.0)):
            q = V(x, sy * 0.05, 0.568 - abs(x) * 0.4)
            d = nrm(V(x * 9, sy * 0.55, 1))
            it.append(([tuple(q), tuple(q + d * 0.032), tuple(q + d * 0.062 + V(0, sy * 0.012, 0))], [0.0125, 0.0092, 0.0008], BONE_D * 1.2, BONE))
    m = Sdf()
    for z, r in ((0.425, 0.033), (0.462, 0.039)):
        m.ell((0, 0, z), (r, r, 0.0085), k=0.002, col=IRON * 1.2)
    m.chain([(0, 0, 0.42), (0, 0, 0.47)], [0.028, 0.036], k=0.003, col=IRON)
    for sx in (-1, 1):  # iron straps over the bone, riveted
        m.chain([(sx * 0.036, 0, 0.44), (sx * 0.05, 0, 0.5), (sx * 0.042, 0, 0.56), (0, 0, 0.578)], [0.018, 0.0185, 0.016, 0.015], k=0.004, col=IRON, squash=((1, 0, 0), 0.4))
        m.ell((sx * 0.056, 0, 0.532), (0.005, 0.007, 0.007), k=0.001, col=BRASS)
    r = Sdf()
    for sx in (-1, 1):
        runes(r, [(sx * 0.0455, y, 0.527) for y in (-0.062, 0.062)], 0.018, seed=6 + sx, rad=0.0036)
        for y in (-0.1, 0.1):
            runes(r, [(sx * 0.069, y, 0.54)], 0.019, seed=int(9 + sx + y * 20), rad=0.0036)
    w = lash(Sdf(), (0, 0, -0.12), (0, 0, 0.1), 0.0222, LE, 0.013, 0.0028)
    for z in (0.1, -0.135, 0.385):
        lash(w, (0, 0, z), (0, 0, z + 0.026), 0.0245 if z < 0.3 else 0.0305, rgb("#6a2a1c"), 0.0085, 0.0028)
    for k, (x, L) in enumerate(((0.026, 0.1), (-0.026, 0.085))):
        w.chain([(x, 0.01, 0.39), (x * 1.2, 0.014, 0.39 - L * 0.5), (x * 1.1, 0.012, 0.39 - L)], [0.003, 0.0026, 0.0035], k=0.002, col=LE_L)
    teeth = [([(x * 1.1, 0.012, 0.39 - L), (x * 1.2, 0.012, 0.37 - L), (x, 0.008, 0.335 - L)], [0.0062, 0.005, 0.0006], BONE_D, BONE) for x, L in ((0.026, 0.1), (-0.026, 0.085))]
    return [S.body("wood", s, mat("wood"), 0.0026, 15000, mossy(0.3), uv=7), S.body("bone", b, mat("bone"), 0.003, 20000, bony(0.7), uv=6), S.spikes("bone_spikes", it + teeth, mat("bone"), seg=8, steps=4),
            S.body("iron", m, mat("metal"), 0.0022, 9000, wear(0.5, 26, 0.45), uv=7, ao=0.8), glowing("runes", r, 0.002, 3000), S.body("wrap", w, mat("leather"), 0.002, 11000, wear(0.5, 28), uv=8),
            crystal("stone", [((0, 0, -0.225), (0.1, 0.1, -1), 0.04, 0.017, RUNE * 0.5, RUNE_L)])]


def guardian_maul():
    """Epic: two blocks of iron in the grip of an ancient root, and between them the light of the forest. 1.1 m."""
    s, g = Sdf(), Sdf()
    cz = 0.62
    for k in range(3):
        s.chain(helix(-0.3, 0.55, lambda t: 0.0125 + 0.004 * t, 1.7, k * 2.094, 20), [0.0095 + 0.004 * t + 0.001 * math.sin(i * 1.9 + k) for i, t in enumerate(np.linspace(0, 1, 20))], n=3, k=0.0035, col=ANCIENT * (1.1 + 0.2 * k))
    g.chain([(0.003 * math.sin(z * 30), 0.003 * math.cos(z * 30), z) for z in np.linspace(-0.26, 0.56, 16)], [0.0135 + 0.005 * t for t in np.linspace(0, 1, 16)], k=0.004, col=PRIMAL_L * 0.9)
    s.ell((0, 0, 0.545), (0.036, 0.045, 0.03), k=0.02, col=ANCIENT_L)
    core = heart((0, 0, cz), 0.047, s)
    for sy in (-1, 1):
        for sx in (-1, 1):  # roots run round the iron like fingers
            for dz, e in ((-0.052, -0.06), (0.052, 0.062)):
                s.chain([(sx * 0.02, sy * 0.02, 0.56 if dz < 0 else 0.685), (sx * 0.046, sy * 0.055, cz + dz * 0.85), (sx * 0.067, sy * 0.1, cz + e * 0.8), (sx * 0.065, sy * 0.15, cz + e * 0.45), (sx * 0.06, sy * 0.178, cz + e * 0.2)],
                        [0.016, 0.0165, 0.0135, 0.0095, 0.0015], n=4, k=0.007, col=ANCIENT_L)
                veins_at = [(sx * (0.046 + 0.0125), sy * 0.062, cz + dz * 0.87), (sx * (0.067 + 0.0115), sy * 0.1, cz + e * 0.8), (sx * (0.065 + 0.008), sy * 0.142, cz + e * 0.5)]
                g.chain(veins_at, [0.0036, 0.0046, 0.001], n=4, k=0.002, col=PRIMAL_L * 0.92)
        horned(s, [(0, sy * 0.03, 0.68), (0.004, sy * 0.06, 0.725), (0, sy * 0.115, 0.765), (0, sy * 0.145, 0.825), (0, sy * 0.125, 0.89)], 0.0165, ((1, (0.2, sy * 0.1, 1), 0.07), (2, (-0.2, sy * 1, 0.35), 0.07), (3, (0.2, sy * 0.9, 0.8), 0.06)), ANCIENT_L)
    s.chain([(0, 0, -0.29), (0.004, 0.01, -0.33), (0, 0, -0.375)], [0.018, 0.012, 0.001], k=0.008, col=ANCIENT_L)
    cracked(s)

    def paint(P, N, c):
        c = mix(wear(0.6, 18)(P, N, c), BONE * 0.85, ss(0.74, 0.86, P[:, 2]) * 0.85)
        return mix(c, MOSS * 0.9, ss(0.54, 0.66, fbm(P, 15, 3, 9)) * ss(0.3, 0.6, P[:, 2]) * ss(0.78, 0.7, P[:, 2]) * 0.8)
    m = Sdf()
    for sy in (-1, 1):  # faceted blocks
        def block(P, sy=sy):
            y = P[..., 1] * sy
            x, z = np.abs(P[..., 0]), np.abs(P[..., 2] - cz)
            r = 0.062 + 0.012 * ss(0.12, 0.17, y)
            return np.maximum(np.maximum(np.maximum(x, z) - r, (x + z) * 0.7071 - r * 1.14), np.maximum(0.052 - y, y - 0.185 + 0.35 * np.maximum(np.maximum(x, z) - r + 0.014, 0))) * 0.9
        m.fn(block, (-0.085, min(sy * 0.04, sy * 0.19), cz - 0.085), (0.085, max(sy * 0.04, sy * 0.19), cz + 0.085), k=0.002, col=IRON * 1.35)
        for y, r in ((0.17, 0.0775), (0.066, 0.065)):
            m.fn(lambda P, sy=sy, y=y, r=r: np.maximum(np.maximum(np.maximum(np.abs(P[..., 0]), np.abs(P[..., 2] - cz)) - r, (np.abs(P[..., 0]) + np.abs(P[..., 2] - cz)) * 0.7071 - r * 1.14), np.abs(P[..., 1] * sy - y) - 0.0055) * 0.9, (-0.085, min(sy * 0.05, sy * 0.19), cz - 0.085), (0.085, max(sy * 0.05, sy * 0.19), cz + 0.085), k=0.001, col=BRASS * 1.1)
    m.disp(lambda P: (noise(P, 40, 4) - 0.5) * 0.0018)
    r = Sdf()
    for sy in (-1, 1):
        for sx in (-1, 1):
            runes(r, [(sx * 0.0655, sy * 0.125, cz)], 0.03, seed=3 + sx + sy * 4 + 8, rad=0.0042)
    w = lash(Sdf(), (0, 0, -0.14), (0, 0, 0.13), 0.0278, LE * 0.8, 0.0145, 0.003)
    for a in (0.13, -0.17):
        lash(w, (0, 0, a), (0, 0, a + 0.03), 0.0305, SILK * 0.85, 0.0085, 0.0028)
    fl, hs = blossom((((0.034, 0.02, 0.535), (1, 0.5, 0.1), 0.032), ((-0.034, -0.02, 0.535), (-1, -0.5, 0.1), 0.032), ((0.016, 0.06, 0.73), (1, 0.4, 0.5), 0.026), ((-0.016, -0.06, 0.73), (-1, -0.4, 0.5), 0.026)))
    ls = leaves_on([(0, sy * y, z) for sy in (-1, 1) for y, z in ((0.07, 0.735), (0.1, 0.75), (0.125, 0.78), (0.04, 0.7))], np.random.default_rng(4), (0.036, 0.055), 2)
    return [S.body("wood", s, mat("bark"), 0.003, 30000, paint, uv=7), S.body("blocks", m, mat("metal"), 0.003, 20000, wear(0.5, 20, 0.45), uv=6, ao=0.7, width=0.003), core, glowing("sap", g, 0.0024, 9000), glowing("runes", r, 0.002, 3000),
            S.body("wrap", w, mat("leather"), 0.0022, 10000, wear(0.5, 28), uv=8), lenses("leaves", ls + fl), hs]


# ------------------------------------------------------------------ swords and daggers

def plain_copper(z1, w0, w1, guard, dagger=False):
    """Common: a hammered copper blade, a straight bar and a leather grip."""
    dents = lambda P, u: 0.0011 * noise(P, 48, 3)  # noqa: E731
    out = [blade("blade", 0.06, z1, pointed(0.06, z1, w0, w1, 0.2), lambda t: 0.0058 - 0.002 * t, rib=None, carve=dents, col=COPPER * 1.2, rust=0, paint=verdigris(0.5, 18), nick=0.0008, vox=0.0014 if dagger else 0.0019)]
    s = Sdf()
    s.chain([(0, 0, -0.085), (0, 0, 0.06)], [0.0115, 0.0125], k=0.004, col=COPPER * 0.9)
    s.chain([(0, -guard, 0.062), (0, 0, 0.058), (0, guard, 0.062)], [0.0085, 0.0118, 0.0085], k=0.005, col=COPPER * 0.9)
    s.ell((0, 0, -0.094), (0.0195, 0.0205, 0.0165), k=0.004, col=COPPER * 0.9)
    s.disp(lambda P: (noise(P, 60, 4) - 0.5) * 0.0016)
    out.append(S.body("hilt", s, mat("metal"), 0.0016, 10000, lambda P, N, c: verdigris(0.7, 24)(P, c * (0.75 + 0.4 * noise(P, 40))[:, None]), uv=7, ao=0.75))
    out.append(S.body("grip", lash(Sdf(), (0, 0, -0.075), (0, 0, 0.045), 0.0172, LE, 0.0105, 0.0024), mat("leather"), 0.0016, 6000, wear(0.5, 30), uv=8))
    return out


def copper_sword():
    return plain_copper(0.74, 0.029, 0.023, 0.075)


def copper_dagger():
    return plain_copper(0.34, 0.0185, 0.0165, 0.038, True)


def forged_copper_sword():
    """Uncommon: the ribbed leaf blade with the spirals, polished, a twist of dark iron in its grip."""
    return A.copper_sword()


def forged_copper_dagger():
    return A.copper_dagger()


def root_grip(z0, z1, r, g0=0.03, gem=0.0145, climb=0.0):
    """A hardwood grip of twisted roots that hold a green stone below and climb the blade above."""
    s = Sdf()
    s.chain([(0, 0, z0), (0, 0, z1)], [r * 0.8, r * 0.85], k=0.004, col=HARD)
    for i in range(3):
        s.chain(helix(z0, z1, lambda t: r * (0.62 + 0.3 * abs(2 * t - 1) ** 2), 0.9, i * 2.094, 12), [r * 0.52] * 12, n=2, k=0.003, col=HARD * (1.15 + 0.3 * i))
    stone_claws(s, z0 - gem * 0.7, gem, BARK * 1.4)
    if climb:
        for x, ph in ((1, 0.4), (-1, math.pi + 0.4)):
            p = [(math.cos(ph + t * 4.2) * lerp(0.02, 0.0085, t), math.sin(ph + t * 4.2) * lerp(0.03, 0.033, t), z1 + climb * t) for t in np.linspace(0, 1, 12)]
            s.chain(p, [0.0072 * (1 - 0.8 * i / 11) for i in range(12)], n=2, k=0.004, col=BARK * 1.5)
    gnarl(s, 0.0026, 75)
    return [S.body("roots", s, mat("bark"), 0.0018, 17000, mossy(0.5, -0.2), uv=8), crystal("stone", [((0, 0, z0 - gem * 0.35), (0.1, 0.1, -1), gem * 2.2, gem, RUNE * 0.5, RUNE_L)])]


def ironbark_sword():
    """Rare: the forester's iron blade in the wolf's jaws, its grip grown of hardwood, its runes awake."""
    r = Sdf()
    for x in (-1, 1):
        runes(r, [(x * 0.0036, 0, 0.27 + i * 0.062) for i in range(6)], 0.0105, seed=4, rad=0.0015)
    return without(A.iron_sword(), "grip") + root_grip(-0.115, 0.05, 0.0178, climb=0.17) + [glowing("runes", r, 0.001, 3600)]


def ironbark_dagger():
    r = Sdf()
    for x in (-1, 1):
        runes(r, [(x * 0.0046, -0.004, 0.12 + i * 0.036) for i in range(4)], 0.0078, seed=7, rad=0.0012)
    return without(A.iron_dagger(), "grip", "thong", "hilt") + dagger_guard() + root_grip(-0.075, 0.045, 0.0162, gem=0.0125, climb=0.085) + [glowing("runes", r, 0.0009, 2400)]


def dagger_guard():
    s = Sdf()
    s.chain([(0, -0.04, 0.042), (0, -0.018, 0.054), (0, 0.022, 0.054), (0, 0.04, 0.066)], [0.005, 0.0105, 0.0105, 0.005], k=0.004, col=IRON * 1.3)
    s.ell((0, 0, 0.052), (0.0165, 0.021, 0.0105), k=0.004, col=IRON)
    for sy in (-1, 1):
        s.ell((0, sy * 0.021, 0.054), (0.0125, 0.003, 0.0125), k=0.001, col=BRASS)
    return [S.body("hilt", s, mat("metal"), 0.0014, 9000, wear(0.5, 30, 0.45), uv=7, ao=0.8)]


def guardian(z1, w, q, dagger=False):
    """Epic: pale steel split by light from guard to point, antlers for a guard, the forest's heart between them."""
    z0 = 0.075
    base = pointed(z0, z1, w, w * 1.02, 0.26, (0.68, w * 0.36, 0.17))
    steps = ((0.36, 0.1), (0.6, 0.1)) if not dagger else ((0.3, 0.14),)

    def wd(z):
        v, t = base(z), (z - z0) / (z1 - z0)
        for a, d in steps:
            u = (t - a) / d
            v = v + np.where((u > 0) & (u < 1), w * 0.42 * (1 - u) ** 1.6, 0)
        return v
    bend = (lambda z: -0.35 * np.clip(z - 0.12, 0, 1) ** 2 * (1 if dagger else 0))
    green = lambda P, c, t, y, u: mix(mix(c, rgb("#3c5440"), ss(0.5, 0.7, fbm(P, 13, 4, 4)) * ss(0.6, 0.1, t) * 0.6), PRIMAL_L * 0.75, ss(0.4, 0.2, u) * ss(0.95, 0.7, t) * 0.45)  # noqa: E731
    out = [blade("blade", z0, z1, wd, lambda t: 0.0068 - 0.0024 * t, centre=bend, fuller=(w * 0.32, 0.0026, 0.0, 0.8), paint=green, col=STEEL * V(0.95, 1.0, 0.96), rust=0.08, vox=0.0016 if dagger else 0.0021)]
    g = Sdf()  # the crack of light, with twigs
    zs = np.linspace(z0 + 0.05 * q, lerp(z0, z1, 0.84), 13)
    line = [(0, float(bend(np.array(z))) + w * 0.1 * math.sin(i * 2.1), z) for i, z in enumerate(zs)]
    g.chain(line, [0.0062 * (1 - 0.55 * i / 12) for i in range(13)], n=2, k=0.001, col=PRIMAL_L * 0.92)
    for i in (2, 4, 6, 8):
        sg = 1 if i % 4 else -1
        p = V(*line[i])
        g.chain([tuple(p), tuple(p + V(0, sg * w * 0.33, 0.026 * q)), tuple(p + V(0, sg * w * 0.5, 0.06 * q))], [0.0058, 0.0052, 0.002], k=0.001, col=PRIMAL_L * 0.92)
    out.append(glowing("light", g, 0.0013, 6000))
    s = Sdf()
    s.chain([(0, 0, -0.11 * q - 0.01), (0, 0, 0.06)], [0.013, 0.0145], k=0.005, col=ANCIENT)
    for i in range(3):
        s.chain(helix(-0.1 * q - 0.01, 0.07, lambda t: 0.01 + 0.006 * abs(2 * t - 1) ** 2, 0.9, i * 2.094, 12), [0.0078] * 12, n=2, k=0.004, col=ANCIENT * (1.2 + 0.3 * i))
    hc = 0.082
    s.ell((0, 0, hc), (0.0175, 0.032 * q, 0.022), k=0.01, col=ANCIENT_L)
    core = heart((0, 0, hc), 0.027 * q, s, seed=1)
    for sy in (-1, 1):
        horned(s, [(0, sy * 0.016, 0.07), (0.004, sy * 0.06 * q, 0.068), (-0.004, sy * 0.105 * q, 0.088), (0, sy * 0.132 * q, 0.088 + 0.05 * q), (0, sy * 0.12 * q, 0.088 + 0.115 * q)], 0.0145 * (0.5 + 0.5 * q),
               ((1, (0.2, sy * 0.35, -1), 0.04 * q), (2, (-0.2, sy * 1, -0.1), 0.05 * q), (2, (0.2, -sy * 0.1, 1), 0.05 * q), (3, (0.2, sy * 1, 0.6), 0.045 * q)), ANCIENT_L, 0.005)
    for x, ph in ((1, 0.2), (-1, math.pi + 0.2)):
        p = [(math.cos(ph + t * 4.6) * lerp(0.022, 0.0085, t), math.sin(ph + t * 4.6) * lerp(0.032, w * 1.15, t), 0.085 + 0.27 * q * t) for t in np.linspace(0, 1, 12)]
        s.chain(p, [0.0085 * (1 - 0.8 * i / 11) for i in range(12)], n=2, k=0.005, col=ANCIENT_L)
    zp = -0.11 * q - 0.022
    stone_claws(s, zp, 0.0175 * (0.4 + 0.6 * q), ANCIENT_L, 5)
    cracked(s, 0.0035, 75)

    def paint(P, N, c):
        c = mix(wear(0.5, 25)(P, N, c), BONE * 0.85, ss(0.1 * q, 0.135 * q, np.abs(P[:, 1])) * 0.85)
        return mix(c, MOSS, ss(0.56, 0.7, fbm(P, 24, 3, 9)) * ss(0.02, 0.08, P[:, 2]) * ss(0.11, 0.08, np.abs(P[:, 1])) * 0.8)
    out += [S.body("wood", s, mat("bark"), 0.0019, 30000, paint, uv=8), core, crystal("stone", [((0, 0, zp + 0.006), (0.1, 0.1, -1), 0.04 * q, 0.0165 * (0.4 + 0.6 * q), RUNE * 0.5, RUNE_L)])]
    fl, hs = blossom((((0.016, 0.045 * q, 0.08), (1, 0.4, 0.4), 0.022 * q + 0.003), ((-0.016, -0.045 * q, 0.08), (-1, -0.4, 0.4), 0.022 * q + 0.003)))
    ls = leaves_on([(0, sy * y * q, z) for sy in (-1, 1) for y, z in ((0.07, 0.07), (0.1, 0.085), (0.128, 0.088 + 0.04 * q))], np.random.default_rng(3), (0.024 + 0.008 * q, 0.034 + 0.012 * q), 2)
    return out + [lenses("leaves", ls + fl), hs]


def guardian_blade():
    return guardian(1.06, 0.036, 1.0)


def guardian_fang():
    return guardian(0.46, 0.0245, 0.6, True)


# ------------------------------------------------------------------ bows

def hunting_bow():
    """Common: the crooked hazel stave."""
    return A.wooden_bow()


def reinforced_bow():
    """Uncommon: a straight hardwood recurve, its limbs wound with spider silk, nocks of bone. 1.4 m."""
    s = Sdf()
    prof = [(0, 0.0, 0.0), (0, -0.008, 0.12), (0, -0.004, 0.28), (0, 0.048, 0.46), (0, 0.118, 0.6), (0, 0.132, 0.68)]
    limb(prof, [0.0205, 0.0195, 0.018, 0.0155, 0.0115, 0.009], s, HARD * 1.4, 0.68)
    s.ell((0, -0.003, 0), (0.0165, 0.02, 0.055), k=0.012, col=HARD * 1.4)
    gnarl(s, 0.003)
    grain = lambda P, N, c: mix(c, WOOD_L * 0.9, ss(0.1, 0.6, N[:, 1]) * 0.7) * (0.65 + 0.7 * fbm(P * V(1, 1, 0.15), 60, 3, 4))[:, None]  # noqa: E731
    w = lash(Sdf(), (0, -0.002, -0.055), (0, -0.002, 0.055), 0.0262, LE, 0.0125, 0.0026, flat=0.85)
    k = Sdf()
    path = S.spline(np.array(prof), 8)
    for sz in (1, -1):
        for a, r in ((0.075, 0.0215), (0.17, 0.0205), (0.27, 0.0195), (0.38, 0.0185), (0.5, 0.0165), (0.61, 0.013)):
            i = int(np.argmin(np.abs(path[:, 2] - a)))
            p, q = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
            d = nrm(q - p) * 0.013
            c = path[i]
            lash(k, (c - d) * V(1, 1, sz), (c + d) * V(1, 1, sz), r, SILK, 0.0065, 0.0022, flat=0.95)
        k.chain([(0.012, 0.0, sz * 0.085), (0.02, 0.004, sz * 0.085 - 0.04), (0.017, 0.004, sz * 0.085 - 0.085)], [0.0022, 0.0018, 0.003], k=0.002, col=SILK)
    b = []
    for sz in (1, -1):
        b.append(([(0, 0.124, sz * 0.64), (0, 0.133, sz * 0.69), (0, 0.115, sz * 0.73), (0, 0.085, sz * 0.75)], [0.0125, 0.0115, 0.0085, 0.001], BONE_D * 1.2, BONE))
    return [S.body("stave", s, mat("wood"), 0.0025, 17000, grain, uv=6), S.body("leather", w, mat("leather"), 0.002, 6000, wear(0.5, 28), uv=8), S.body("silk", k, mat("cloth"), 0.002, 12000, wear(0.35, 28, 0.6), uv=8),
            S.spikes("nocks", b, mat("bone"), seg=9, steps=5), string((0, 0.138, 0.69), (0, 0.138, -0.69))]


def stalker_bow():
    """Rare: the hunter's recurve with iron over its shoulders and a green stone above the hand."""
    m, r = Sdf(), Sdf()
    for sz in (1, -1):
        m.chain([(0, -0.013, sz * 0.085), (0, -0.019, sz * 0.16), (0, -0.0155, sz * 0.25)], [0.0255, 0.0225, 0.016], k=0.003, col=IRON * 1.5, squash=((0, 1, 0), 0.72))
        for z in (0.1, 0.235):
            m.ell((0, -0.0165, sz * z), (0.0265, 0.0215, 0.006), k=0.002, col=BRASS)
        for x in (-1, 1):
            runes(r, [(x * 0.0235, -0.018, sz * z) for z in (0.135, 0.175)], 0.014, seed=3, rad=0.0026, spread=(0, 0.45, 0))
    m.ell((0, -0.034, 0.088), (0.012, 0.0085, 0.0165), k=0.003, col=BRASS)
    return without(A.hunter_bow(), "plates") + [S.body("iron", m, mat("metal"), 0.002, 14000, wear(0.5, 26, 0.45), uv=7, ao=0.8), glowing("runes", r, 0.0016, 2500), crystal("stone", [((0, -0.034, 0.073), (0, -0.25, 1), 0.034, 0.0095, RUNE * 0.5, RUNE_L)])]


def forestheart_bow():
    """Epic: two living antlers of ancient bark, light running in them and for a string. 1.6 m."""
    s, g = Sdf(), Sdf()
    prof = np.array([(0, 0.0, 0.0), (0, -0.022, 0.11), (0, -0.034, 0.25), (0, 0.03, 0.46), (0, 0.112, 0.6), (0, 0.142, 0.69)])
    path = S.spline(prof, 6)
    n = len(path)
    buds, at = [], []
    for sz in (1, -1):
        up = V(1, 1, sz)
        for k in (0, 1):  # two roots twisted into a limb
            pts = []
            for i, p in enumerate(path):
                t = i / (n - 1)
                a = k * math.pi + t * 9
                q = 0.0115 * (1 - 0.65 * t)
                pts.append(tuple((p + V(math.cos(a) * q, math.sin(a) * q * 0.8, 0)) * up))
            s.chain(pts, [0.0135 * (1 - 0.42 * i / (n - 1)) for i in range(n)], n=2, k=0.003, col=ANCIENT * (1.2 + 0.4 * k))
        g.chain([tuple(p * up) for p in path[3:-3]], [0.0135 * (1 - 0.42 * (i + 3) / (n - 1)) for i in range(n - 6)], n=2, k=0.002, col=PRIMAL_L * 0.92)
        tip = [V(0, 0.138, 0.67), V(0, 0.142, 0.735), V(0, 0.105, 0.795), V(0, 0.045, 0.825)]
        s.chain([tuple(p * up) for p in tip], [0.0095, 0.0088, 0.0068, 0.001], n=4, k=0.005, col=ANCIENT_L)
        for p, d, L in ((V(0, 0.142, 0.71), V(0.1, 1, 0.5), 0.075), (V(0, 0.13, 0.765), V(-0.1, 0.7, 1), 0.06), (V(0, 0.07, 0.545), V(0.1, -0.9, 0.75), 0.085), (V(0, 0.0, 0.39), V(-0.1, -1, 0.8), 0.1), (V(0, -0.033, 0.27), V(0.1, -1, 0.9), 0.075)):
            d = nrm(d)
            e = p + d * L + V(0, 0.0, L * 0.22)
            s.chain([tuple(p * up), tuple((p + d * L * 0.55) * up), tuple(e * up)], [0.0088, 0.0062, 0.001], k=0.006, col=ANCIENT_L)
            buds.append((tuple((e - V(0, 0, 0.003)) * up), 0.0046, PRIMAL_L))
        at += [p * up for p in path[8:-2:2]]
    s.ell((0, -0.004, 0), (0.0185, 0.022, 0.07), k=0.012, col=ANCIENT)
    cores = [heart((0, -0.026, sz * 0.115), 0.0215, s, seed=i) for i, sz in enumerate((1, -1))]
    cracked(s, 0.0042, 60)

    def paint(P, N, c):
        z = np.abs(P[:, 2])
        c = mix(wear(0.6, 18)(P, N, c), BONE * 0.85, np.maximum(ss(0.69, 0.78, z), ss(0.035, 0.1, path_off(P))) * 0.85)
        return mix(c, MOSS * 0.9, ss(0.54, 0.66, fbm(P, 15, 3, 9)) * ss(0.6, 0.4, z) * 0.75)

    def path_off(P):
        z = np.abs(P[:, 2])
        return np.abs(P[:, 1] - np.interp(z, path[:, 2], path[:, 1]))
    w = lash(Sdf(), (0, -0.003, -0.058), (0, -0.003, 0.058), 0.0262, LE * 0.8, 0.0125, 0.0028, flat=0.86)
    for sz in (1, -1):
        lash(w, (0, -0.005, sz * 0.06), (0, -0.008, sz * 0.078), 0.0285, SILK * 0.9, 0.0065, 0.0024, flat=0.9)
    fl, hs = blossom([((x, -0.04, sz * z), (x * 60, -0.8, sz * 0.4), r) for sz in (1, -1) for x, z, r in ((0.014, 0.16, 0.025), (-0.014, 0.2, 0.021))] + [((0.006, 0.02, sz * 0.46), (1, -0.6, 0), 0.02) for sz in (1, -1)])
    ls = leaves_on(at, np.random.default_rng(5), (0.034, 0.052), 3, (0, -0.4, 0))
    glow = S.spikes("string", [([(0, 0.148, 0.7), (0, 0.148, 0), (0, 0.148, -0.7)], [0.0019] * 3, PRIMAL_L, PRIMAL_L)], mat("glow"), seg=5, steps=2)
    return [S.body("wood", s, mat("bark"), 0.0026, 32000, paint, uv=7), *cores, glowing("sap", g, 0.0022, 8000), S.body("wrap", w, mat("leather"), 0.002, 7000, wear(0.5, 28), uv=8), lenses("leaves", ls + fl), hs, S.eyes("buds", buds, mat("glow"), 8), glow]


# ------------------------------------------------------------------ shields: one outline for the whole line

Y0, Z1 = -0.085, 0.33
LO, HI = (-0.29, -0.14, -0.47), (0.29, 0.07, 0.48)


def face(P):
    return Y0 + 0.95 * P[..., 0] ** 2 + 0.16 * np.abs(P[..., 0]) + 0.1 * np.clip(P[..., 2], -1, 0) ** 2


def outline(P, flat=False):
    x, z = np.abs(P[..., 0]), P[..., 2]
    top = Z1 + (0.02 * np.cos(x * 12) if flat else 0.66 * x ** 1.5 - 0.03 * np.cos(np.clip(x / 0.11, 0, 1) * math.pi))
    return np.maximum((x - A.heater(z)) * 0.75, (z - top) * 0.85)


def at(x, z, off=0.0125):
    return (x, float(face(V(x, 0, z))) - off, z)


def boards(col, dark, flat, seed=0, w=0.082, thick=0.0085, tris=26000):
    s = Sdf()

    def fn(P):
        u = P[..., 0] / w + 100.5
        i = np.floor(u)
        gap = (0.5 - np.abs(u - i - 0.5)) * w
        off = (noise(np.stack([i, i * 0 + seed, i * 0], -1), 1.37, 2) - 0.5) * 0.006
        d = np.abs(P[..., 1] - face(P) - off) - thick - (noise(P * V(1, 1, 0.1), 70, 2) - 0.5) * 0.003
        return np.maximum(np.maximum(d, outline(P, flat)) * 0.8, 0.002 - gap)
    s.fn(fn, LO, HI, k=0.002, col=col)

    def paint(P, N, c):
        i = np.floor(P[:, 0] / w + 100.5)
        c = c * (0.65 + 0.55 * noise(np.stack([i, i * 0, i * 0], 1), 1.37, 8))[:, None]
        return mix(c, dark, ss(0.5, 0.72, fbm(P, 7, 4, 1)) * 0.5) * (0.6 + 0.7 * fbm(P * V(1, 1, 0.12), 60, 3))[:, None]
    return S.body("boards", s, mat("wood"), 0.0034, tris, paint, uv=5)


def rim(col, flat, w=0.011, t=0.0115, stitch=0.0):
    s = Sdf()
    s.fn(lambda P: np.maximum((np.abs(P[..., 1] - face(P)) - t - stitch * np.abs(np.sin(P[..., 2] * 130 + P[..., 0] * 130))) * 0.8, np.maximum(np.abs(outline(P, flat) + w - 0.003) - w, -0.436 - P[..., 2])), LO, HI, k=0.003, col=col)
    return s


def lined(paint, col, flat, w):
    """A line along the inner edge of a rim: painted, for a bead of its own would not survive in a light model."""
    return lambda P, N, c: mix(paint(P, N, c), col * (0.75 + 0.5 * noise(P, 50, 2))[:, None], ss(0.0042, 0.003, np.abs(outline(P, flat) + 2 * w - 0.0085)) * ss(0.0, -0.3, N[:, 1]))


def long_bone(s, a, b, r, col=BONE):
    """A thigh bone from a to b, lying on the boards."""
    a, b = V(*a), V(*b)
    d = nrm(b - a)
    side = nrm(np.cross(d, V(0, 1, 0)))
    s.chain([tuple(a), tuple(lerp(a, b, 0.5) + V(0, -0.006, 0)), tuple(b)], [r * 1.15, r * 0.82, r * 1.1], k=0.008, col=col)
    for p in (a - d * r * 0.5, b + d * r * 0.5):
        for sg in (-1, 1):
            s.ell(p + side * sg * r * 0.95, (r * 1.15,) * 3, k=0.008, col=col)


def tie(w, p, d, r, col=FIBRE, L=0.018):
    p, d = V(*p), nrm(V(*d))
    return lash(w, p - d * L, p + d * L, r, col, 0.0085, 0.0034, cross=True)


def bone_shield():
    """Common: rough boards in a hide rim, braced with three long bones."""
    b, w = Sdf(), Sdf()
    long_bone(b, at(0, -0.2, 0.02), at(0, 0.24, 0.02), 0.0185)
    for z, x in ((0.15, 0.16), (-0.03, 0.135)):
        for sx in (-1, 1):
            long_bone(b, at(sx * 0.045, z - 0.01, 0.019), at(sx * x, z + 0.035, 0.018), 0.0135)
            tie(w, at(sx * 0.1, z + 0.012, 0.018), (sx * 1, 0.25 * 0, 0.4), 0.0165)
    for z in (0.2, 0.06, -0.12):
        tie(w, at(0, z, 0.024), (0, 0, 1), 0.0215)
    b.disp(lambda P: (fbm(P, 30, 3) - 0.5) * 0.003)
    r = rim(LE_L * 0.9, True, 0.013, 0.0125, 0.003)
    return [boards(WOOD_L * 0.95, BARK, True), S.body("rim", r, mat("leather"), 0.0034, 12000, wear(0.5, 14), uv=6), S.body("bones", b, mat("bone"), 0.0028, 16000, bony(0.6), uv=6),
            S.body("ties", w, mat("cloth"), 0.0024, 12000, wear(0.5, 25), uv=7), A.handle(Y0 + 0.012)]


def skull_boss(L, s):
    """A deer's skull, muzzle down, in a local frame looking along -Y."""
    L.ell((0, 0, 0.05), (0.052, 0.036, 0.05), k=0.02, col=BONE)
    L.chain([(0, -0.012, 0.03), (0, -0.02, -0.05), (0, -0.016, -0.12)], [0.042, 0.031, 0.02], k=0.02, col=BONE)
    L.ell((0.044, -0.012, 0.028), (0.02, 0.022, 0.02), k=0.012, col=BONE, sym=True)
    L.ell((0.041, -0.032, 0.026), (0.0145, 0.02, 0.0145), k=0.005, mode="-", sym=True)
    L.ell((0.0095, -0.042, -0.095), (0.0068, 0.018, 0.026), k=0.004, mode="-", sym=True)
    return s


def reinforced_bone_shield():
    """Uncommon: the same shield behind a cage of ribs, a deer's skull for its boss."""
    b, w = Sdf(), Sdf()
    for i, (z, x, r) in enumerate(((0.235, 0.205, 0.0125), (0.135, 0.212, 0.0135), (0.03, 0.2, 0.013), (-0.075, 0.172, 0.0118), (-0.175, 0.13, 0.0105))):
        for sx in (-1, 1):
            b.chain([at(sx * 0.012, z - 0.03, 0.02), at(sx * x * 0.4, z + 0.016, 0.029), at(sx * x * 0.75, z + 0.02, 0.026), at(sx * x, z - 0.018, 0.014)], [r * 1.15, r, r * 0.9, r * 0.6], n=5, k=0.006, col=BONE, squash=((0, 1, 0), 0.75))
            tie(w, at(sx * x * 0.93, z - 0.002, 0.018), (sx, 0, -0.5), 0.0135, LE_L, 0.013)
    for z in np.linspace(-0.27, 0.25, 12):  # backbone
        b.ell(at(0, z, 0.02), (0.021, 0.019, 0.0185), k=0.005, col=BONE * 0.95)
    skull_boss(Loc(b, at(0, 0.11, 0.036), rot(x=-6), 1.25), b)
    b.disp(lambda P: (fbm(P, 30, 3) - 0.5) * 0.003)
    it = []
    for sx in (-1, 1):
        o = V(*at(sx * 0.035, 0.2, 0.03))
        it += [([tuple(o), tuple(o + V(sx * 0.05, -0.014, 0.05)), tuple(o + V(sx * 0.085, -0.016, 0.12)), tuple(o + V(sx * 0.075, -0.016, 0.2))], [0.0125, 0.0105, 0.0078, 0.0008], BONE_D * 1.2, BONE), ([tuple(o + V(sx * 0.062, -0.014, 0.072)), tuple(o + V(sx * 0.105, -0.02, 0.1)), tuple(o + V(sx * 0.125, -0.02, 0.14))], [0.0082, 0.006, 0.0008], BONE_D * 1.2, BONE)]
    r = rim(LE, True, 0.0165, 0.0155, 0.002)
    return [boards(WOOD * 0.95, BARK, True), S.body("rim", r, mat("leather"), 0.0034, 16000, lined(wear(0.5, 14), LE_L * 1.2, True, 0.0165), uv=6), S.body("bones", b, mat("bone"), 0.0028, 34000, bony(0.6), uv=6),
            S.body("ties", w, mat("leather"), 0.0024, 12000, wear(0.5, 25), uv=7), S.spikes("skull_horns", it, mat("bone"), seg=9, steps=5), A.handle(Y0 + 0.012)]


def iron_paint(P, N, c):
    n = fbm(P, 9, 4, 3)
    return mix(c, RUST, ss(0.55, 0.75, n) * 0.4) * (0.6 + 0.65 * fbm(P, 34, 3, 2))[:, None]


def ironwood_shield():
    """Rare: the Guardian's shield - hardwood in an iron rim, the rooted tree in brass round a green stone."""
    r = rim(IRON * 1.3, False, 0.0165, 0.0165)
    for z in (0.22, 0.1, -0.02, -0.14, -0.25):
        for sx in (-1, 1):
            r.ell(at(sx * (float(A.heater(np.array(z))) - 0.0105), z, 0.0175), (0.0078, 0.006, 0.0078), k=0.001, col=BRASS * 1.1)
    return without(A.iron_shield(), "plate") + [boards(HARD * 1.35, HARD * 0.5, False, 3, 0.062), S.body("rim", r, mat("metal"), 0.003, 26000, lined(iron_paint, BRASS * 1.2, False, 0.0165), uv=5, ao=0.6, width=0.004)]


def guardian_shield():
    """Epic: slabs of ancient bark in forged iron, the tree on them burning with the light of the forest, antlers above."""
    s = Sdf()

    def slabs(P):
        a = np.abs(P[..., 0])
        v = (P[..., 2] * 0.9 - a * 0.75 + noise(P * V(1, 0, 1), 9, 4) * 0.035) / 0.105
        e = np.mod(v, 1)
        lift = 0.012 * (1 - e) ** 1.3
        ridges = 0.0045 * (np.abs(np.sin((P[..., 0] + noise(P, 12, 2) * 0.05) * 90)) ** 0.5 - 0.5)
        return np.maximum((np.abs(P[..., 1] - face(P) + lift * 0.5) - 0.0085 - lift * 0.5 - ridges) * 0.7, outline(P))
    s.fn(slabs, LO, HI, k=0.002, col=ANCIENT * 1.35)
    mossed = lambda P, N, c: mix(wear(0.6, 14)(P, N, c), MOSS * 0.9, ss(0.53, 0.66, fbm(P, 11, 4, 4)) * 0.7)  # noqa: E731
    r = rim(IRON * 1.25, False, 0.017, 0.0225)
    t, g = Sdf(), Sdf()
    br = [([(0, -0.27), (0.004, -0.13), (0, 0.02), (0, 0.16), (0, 0.235)], 0.0185)]
    for sx in (-1, 1):
        br += [([(0, 0.0), (sx * 0.055, 0.045), (sx * 0.1, 0.11), (sx * 0.105, 0.18), (sx * 0.08, 0.25)], 0.0135), ([(sx * 0.07, 0.065), (sx * 0.125, 0.08), (sx * 0.17, 0.13), (sx * 0.18, 0.21)], 0.0105), ([(0, 0.08), (sx * 0.032, 0.135), (sx * 0.045, 0.2), (sx * 0.03, 0.27)], 0.0105),
               ([(0, -0.1), (sx * 0.04, -0.155), (sx * 0.095, -0.15), (sx * 0.135, -0.09), (sx * 0.12, -0.05)], 0.0135), ([(0, -0.17), (sx * 0.028, -0.235), (sx * 0.06, -0.25), (sx * 0.085, -0.21)], 0.0105)]
    for p, q in br:
        n = len(p) - 1
        t.chain([at(x, z, 0.017) for x, z in p], [q * (1.05 - 0.75 * i / n) for i in range(n + 1)], n=6, k=0.006, col=ANCIENT_L)
        g.chain([at(x, z, 0.017 + q * (1.0 - 0.72 * i / n)) for i, (x, z) in enumerate(p)], [q * 0.46 * (1.05 - 0.75 * i / n) for i in range(n + 1)], n=6, k=0.003, col=PRIMAL_L * 0.92)
    core = heart(at(0, 0.03, 0.028), 0.043, t)
    its, buds = [], []
    for sx in (-1, 1):
        o = V(sx * 0.2, float(face(V(0.2, 0, 0))) - 0.004, 0.36)
        pts = [o, o + V(sx * 0.05, -0.008, 0.045), o + V(sx * 0.07, -0.012, 0.115), o + V(sx * 0.045, -0.014, 0.185), o + V(-sx * 0.01, -0.014, 0.235)]
        horned(t, pts, 0.0175, ((1, (sx, -0.1, 0.3), 0.07), (2, (sx, -0.1, 0.7), 0.065), (2, (-sx * 0.6, -0.1, 1), 0.06), (3, (sx * 0.5, -0.1, 1), 0.06)), ANCIENT_L)
        its += pts[1:4]
        g.chain([tuple(p + V(0, -0.0145 + 0.0025 * i, 0)) for i, p in enumerate(pts[:4])], [0.0052, 0.0052, 0.0044, 0.001], n=4, k=0.002, col=PRIMAL_L * 0.92)
    cracked(t, 0.005)
    bark = lambda P, N, c: mix(mossy(0.5, -0.3)(P, N, c), BONE * 0.85, ss(0.42, 0.53, P[:, 2]) * 0.85)  # noqa: E731
    fl, hs = blossom([(at(sx * x, z, 0.032), (sx * 0.3, -1, 0.2), q) for sx in (-1, 1) for x, z, q in ((0.105, 0.185, 0.026), (0.17, 0.14, 0.022), (0.06, -0.15, 0.024))] + [(tuple(V(sx * 0.2, -0.075, 0.37)), (sx * 0.3, -1, 0.3), 0.034) for sx in (-1, 1)])
    g_ = np.random.default_rng(6)
    ls = leaves_on(its, g_, (0.036, 0.056), 3, (0, -0.4, 0)) + leaves_on([at(sx * x, z, 0.03) for sx in (-1, 1) for x, z in ((0.09, 0.09), (0.14, 0.1), (0.04, 0.17), (0.11, -0.13), (0.175, 0.19))], g_, (0.034, 0.05), 2, (0, -0.8, 0))
    return [S.body("slabs", s, mat("bark"), 0.0036, 30000, mossed, uv=5), S.body("rim", r, mat("metal"), 0.0032, 26000, lined(iron_paint, BRASS * 1.2, False, 0.017), uv=5, ao=0.6, width=0.004), S.body("tree", t, mat("bark"), 0.003, 26000, bark, uv=6), core,
            glowing("tree_light", g, 0.0024, 10000), lenses("leaves", ls + fl), hs, A.handle(Y0 + 0.014)]


ARMS = {
    "wooden_club": (wooden_club, 2600, 1024, 0.005), "reinforced_club": (reinforced_club, 3800, 1024, 0.005), "bonecrusher": (bonecrusher, 5600, 1024, 0.005), "guardian_maul": (guardian_maul, 9000, 1024, 0.005),
    "copper_sword": (copper_sword, 2600, 1024, 0.004), "forged_copper_sword": (forged_copper_sword, 4200, 1024, 0.004), "ironbark_sword": (ironbark_sword, 6000, 1024, 0.004), "guardian_blade": (guardian_blade, 9000, 1024, 0.004),
    "copper_dagger": (copper_dagger, 2000, 1024, 0.003), "forged_copper_dagger": (forged_copper_dagger, 3200, 1024, 0.003), "ironbark_dagger": (ironbark_dagger, 4200, 1024, 0.003), "guardian_fang": (guardian_fang, 6400, 1024, 0.003),
    "hunting_bow": (hunting_bow, 3600, 1024, 0.005), "reinforced_bow": (reinforced_bow, 4200, 1024, 0.005), "stalker_bow": (stalker_bow, 5800, 1024, 0.005), "forestheart_bow": (forestheart_bow, 9500, 1024, 0.005),
    "bone_shield": (bone_shield, 5000, 1024, 0.008), "reinforced_bone_shield": (reinforced_bone_shield, 7000, 1024, 0.007), "ironwood_shield": (ironwood_shield, 7500, 1024, 0.007), "guardian_shield": (guardian_shield, 11000, 1024, 0.007),
}

if __name__ == "__main__":
    M.keep_leaves()
    A.ARMS = ARMS
    A.main()

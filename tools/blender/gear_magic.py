"""Staves and wands in four tiers (Content Bible v2, chapter 7): one line, one motif, growing richer
(Blender, headless).

Common: a cut branch with a crook. Uncommon: withies closed into a ring, silk and runes.
Rare: antlers and floating shards. Epic: ancient bark opened by a flower with the light of the forest in it.

Run:
  Blender -b --factory-startup --python tools/blender/gear_magic.py -- [only=runed_staff] [look=/dir]
    -> assets/source_models/weapons/<item id>.gltf + textures/;  look = check pictures only, nothing exported
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arms3d as A  # noqa: E402
import creatures as C  # noqa: E402
import creatures_game as G  # noqa: E402
import sculpt as S  # noqa: E402
from arms3d import BARK, BONE, BONE_D, FIBRE, LE, LEAF, LEAF_D, MOSS, RUNE, RUNE_L, WOOD, WOOD_D, WOOD_L, crystal, frame, helix, lash, leaf, lenses, runes, wear  # noqa: E402
from creatures import mat, mix  # noqa: E402
from sculpt import Sdf, V, fbm, lerp, nrm, rgb, smoothstep as ss  # noqa: E402

SILK = rgb("#c4bda8")
ANCIENT, ANCIENT_L = rgb("#3a2e27"), rgb("#6b5646")  # bark of the oldest trees
PRIMAL, PRIMAL_L = rgb("#9a7a12"), rgb("#f4dc7a")  # the warm light of the forest's heart
MOON, MOON_D = rgb("#b9c3c4"), rgb("#6f7f86")  # mooncaps
PETAL, PETAL_D = rgb("#e6dcc4"), rgb("#a8788a")  # forest bloom


def keep_leaves():
    """Leaves and petals are light already: the budget leaves them whole, bent ones look like splinters."""
    budget = G.budget

    def kept(parts, total):
        whole = np.array([any(w in p.name for w in ("leaves", "bloom")) for p in parts])
        own = np.array([G.tris(p) for p in parts], float)
        out = own.copy()
        out[~whole] = budget([p for p, w in zip(parts, whole) if not w], total - own[whole].sum())
        return out
    G.budget = kept


# ------------------------------------------------------------------ parts shared with the druid sets

def mooncap(s, p, d, L, r):
    """A slim pale mushroom with a bell-shaped cap."""
    p, d = V(*p), nrm(V(*d))
    q = p + d * L
    s.cone(p, q, r * 0.2, r * 0.15, k=0.002, col=SILK)
    M = frame(d)
    s.ell(q, (r * 1.25, r * 1.25, r * 0.62), M, k=0.0015, col=MOON)
    s.ell(q + d * r * 0.4, (r * 0.5, r * 0.5, r * 0.42), M, k=r * 0.35, col=MOON)
    s.ell(q - d * r * 0.52, (r * 1.15, r * 1.15, r * 0.6), M, k=0.0015, mode="-", col=MOON_D)
    s.cone(p, q, r * 0.2, r * 0.15, k=0.001, col=SILK)
    return s


def petals(c, n, r, count=5, c0=PETAL_D, c1=PETAL, cup=0.5, wide=0.42, turn=0.0, seg=6):
    """Petals of one flower as items for lenses; cup = how far they stand up along n."""
    c, n = V(*c), nrm(V(*n))
    M, out = frame(n), []
    for i in range(count):
        a = turn + i * 2 * math.pi / count
        d = M @ V(math.cos(a), math.sin(a), 0)
        t = np.linspace(0, 1, seg)
        pts = [c + d * r * (0.95 * math.sin(u * 1.75)) + n * r * cup * (0.35 * u + 0.75 * u ** 2.2) for u in t]
        out.append((pts, r * wide * np.sin(math.pi * np.clip(t, 0, 1) ** 0.62) ** 0.8 + 0.0005, n - d * 0.2, c0, c1, 0.0009))
    return out


def stick(c, z0, z1, r0, r1, n=12, col=WOOD, s=None, wobble=0.0012):
    s = s or Sdf()
    zs = np.linspace(z0, z1, n)
    return s.chain([(*c(z), z) for z in zs], [lerp(r0, r1, i / (n - 1)) + wobble * math.sin(i * 2.7) for i in range(n)], k=0.008, col=col)


def mossy(amount=0.6, z0=-0.4, seed=9):
    def paint(P, N, q):
        return mix(wear(0.5, 18)(P, N, q), MOSS, ss(0.56, 0.7, fbm(P, 15, 3, seed)) * ss(z0, z0 + 0.7, P[:, 2]) * amount)
    return paint


def glowing(name, s, vox=0.002, tris=3000):
    return S.body(name, s, mat("glow"), vox, tris, None, uv=5, ao=0)


# ------------------------------------------------------------------ staves

def wooden_staff():
    """Common: a branch cut in the forest, its end bent into a crook. 1.7 m, no light in it."""
    c = lambda z: (0.010 * math.sin(z * 4.6), 0.013 * math.sin(z * 3.7 + 1.2))  # noqa: E731
    s = stick(c, -0.86, 0.6, 0.0125, 0.0165, 13, WOOD_L * 0.8)
    x, y = c(0.6)
    s.chain([(x, y, 0.6), (x, y + 0.03, 0.68), (x, y + 0.05, 0.76), (x + 0.004, y + 0.022, 0.835), (x + 0.004, y - 0.045, 0.85), (x, y - 0.085, 0.8), (x - 0.004, y - 0.075, 0.745), (x - 0.004, y - 0.045, 0.73)],
            [0.0165, 0.017, 0.0155, 0.0135, 0.0115, 0.0095, 0.0075, 0.004], n=4, k=0.006, col=BARK * 1.5)
    for z, a, L, r in ((0.36, 0.6, 0.032, 0.0085), (-0.3, 3.6, 0.022, 0.008), (0.71, 1.5, 0.045, 0.0075)):  # stubs of cut twigs
        o = V(*c(z), z) if z < 0.6 else V(x, y + 0.045, z)
        s.cone(o, o + V(math.cos(a), math.sin(a), 0.7) * L, r, r * 0.7, k=0.008, col=BARK * 1.3)
    s.disp(lambda P: (fbm(P * V(1, 1, 0.25), 55, 3) - 0.5) * 0.0055)

    def peeled(P, N, q):  # bark left in strips
        return wear(0.5, 16)(P, N, mix(q, BARK * 1.25, ss(0.47, 0.53, fbm(P * V(1, 1, 0.22), 26, 3, 4)) * 0.9))
    out = [S.body("branch", s, mat("bark"), 0.0028, 18000, peeled, uv=7)]
    w = lash(Sdf(), (*c(0), -0.1), (*c(0), 0.1), 0.0185, LE * 0.9, 0.013, 0.0024)
    lash(w, (x, y + 0.002, 0.585), (x, y + 0.022, 0.65), 0.0228, FIBRE, 0.0085, 0.003)
    for dx, dy, L in ((0.02, 0.0, 0.085), (0.018, 0.012, 0.06)):
        w.chain([(x + dx, y + dy, 0.6), (x + dx * 1.2, y + dy, 0.6 - L * 0.5), (x + dx * 1.05, y + dy + 0.005, 0.6 - L)], [0.002, 0.0018, 0.0026], k=0.002, col=FIBRE)
    out.append(S.body("wrap", w, mat("leather"), 0.002, 8000, wear(0.5, 28), uv=8))
    m = Sdf()
    for p, d, L, r in (((x + 0.016, y + 0.012, 0.64), (0.8, -0.2, 1), 0.034, 0.0145), ((x + 0.014, y + 0.028, 0.65), (0.9, 0.7, 1), 0.024, 0.0105), ((x - 0.016, y + 0.016, 0.64), (-0.8, 0.1, 1), 0.028, 0.0125)):
        mooncap(m, p, d, L, r)
    out.append(S.body("mooncaps", m, mat("skin"), 0.0016, 4000, wear(0.3, 60, 0.7), uv=6, width=0.003))
    return out


def ringed(s, cz, R_, r0, col0, col1, z0, knot=1.12):
    """Two withies parting at z0 and meeting again above: the ring of the staff line."""
    for k, col in enumerate((col0, col1)):
        sy = -1 if k else 1
        ring = [(0, sy * 0.009, z0), (0, sy * R_ * 0.42, cz - R_ * 1.08)]
        for a in np.linspace(-0.95, 1.1, 9):
            ring.append((0.005 * math.sin(a * 5 + k), sy * math.cos(a) * R_, cz + math.sin(a) * R_))
        ring += [(0.004, sy * 0.012, cz + R_ * 1.0), (-0.004, -sy * 0.02, cz + R_ * knot)]
        s.chain(ring, [r0, r0] + [r0 * (1 - 0.05 * i) for i in range(9)] + [r0 * 0.45, r0 * 0.12], n=4, k=0.005, col=col)
    return s


def runed_staff():
    """Uncommon: a carved shaft with lit runes, the crook closed into a ring that holds a shard in spider silk. 1.8 m."""
    c = lambda z: (0.005 * math.sin(z * 4.6), 0.007 * math.sin(z * 3.7 + 1.2))  # noqa: E731
    cz, R_ = 0.76, 0.1
    s = stick(c, -0.9, 0.42, 0.0135, 0.0175, 13, WOOD * 1.05, wobble=0.0006)
    for k in (0, 1):
        s.chain(helix(0.16, 0.6, lambda t: 0.019 - 0.008 * t, 1.6, k * math.pi, 16), [0.0035 + 0.0075 * min(t * 1.6, 1) for t in np.linspace(0, 1, 16)], n=3, k=0.004, col=BARK * 1.5 if k else WOOD_L * 0.85)
    ringed(s, cz, R_, 0.0118, WOOD_L * 0.85, BARK * 1.5, 0.59)
    for sy in (-1, 1):  # the first buds of antlers
        for a, L in ((0.35, 0.05), (0.95, 0.038)):
            b = V(0, sy * math.cos(a) * R_, cz + math.sin(a) * R_)
            s.chain([tuple(b), tuple(b + V(0, sy * 0.6, 0.75) * L * 0.6), tuple(b + V(0, sy * 0.6, 1.15) * L)], [0.0085, 0.006, 0.0015], k=0.006, col=BARK * 1.5)
    s.disp(lambda P: (fbm(P * V(1, 1, 0.3), 60, 3) - 0.5) * 0.0032)
    out = [S.body("wood", s, mat("wood"), 0.0026, 26000, mossy(0.35, 0.1), uv=7)]
    g = Sdf()
    for sx in (-1, 1):
        runes(g, [(c(z)[0] + sx * 0.0172, c(z)[1], z) for z in np.linspace(-0.62, -0.2, 5)], 0.019, seed=5 + sx, rad=0.0021, spread=(0, 0.55, 0))
    out.append(glowing("runes", g, 0.0016, 3000))
    th = Sdf()  # spider silk, spun across the ring
    hub = [V(0, math.cos(a) * 0.024, cz + math.sin(a) * 0.03) for a in np.linspace(0, 2 * math.pi, 9)[:-1]]
    rim = [V(0, math.cos(a) * R_ * 0.97, cz + math.sin(a) * R_ * 0.97) for a in np.linspace(0.12, 2 * math.pi + 0.12, 9)[:-1]]
    for i in range(8):
        th.cone(hub[i], rim[i], 0.0015, 0.0022, k=0.001, col=SILK)
        for q in (0.35, 0.68):
            th.cone(lerp(hub[i], rim[i], q), lerp(hub[(i + 1) % 8], rim[(i + 1) % 8], q * 0.97), 0.0011, k=0.001, col=SILK)
        th.cone(hub[i], hub[(i + 1) % 8], 0.0032, k=0.002, col=SILK)
    out.append(S.body("web", th, mat("cloth"), 0.0016, 9000, None, uv=8, ao=0.2))
    out.append(crystal("shard", [((0, 0, cz - 0.034), (0, 0, 1), 0.075, 0.0165, RUNE * 0.45, RUNE_L)]))
    w = lash(Sdf(), (*c(0), -0.095), (*c(0), 0.095), 0.0215, LE, 0.0125, 0.0026)
    out.append(S.body("grip", w, mat("leather"), 0.002, 6000, wear(0.5, 28), uv=8))
    b = lash(Sdf(), (*c(0.1), 0.105), (*c(0.14), 0.145), 0.0225, SILK, 0.007, 0.0022)
    lash(b, (*c(-0.12), -0.14), (*c(-0.1), -0.105), 0.0215, SILK, 0.007, 0.0022)
    lash(b, (0, 0, 0.585), (0, 0, 0.64), 0.0245, SILK, 0.0075, 0.0026, rb=0.031)
    lash(b, (*c(-0.88), -0.9), (*c(-0.8), -0.82), 0.0185, SILK * 0.8, 0.009, 0.002)
    for sy, L in ((1, 0.12), (-1, 0.09)):
        b.chain([(0.02, sy * 0.016, 0.6), (0.027, sy * 0.022, 0.6 - L * 0.5), (0.022, sy * 0.02, 0.6 - L)], [0.0032, 0.0026, 0.0035], k=0.002, col=SILK)
    out.append(S.body("silk", b, mat("cloth"), 0.002, 8000, wear(0.35, 28, 0.6), uv=8))
    m = Sdf()
    for p, d, L, r in (((0.02, 0.012, 0.61), (0.9, 0.5, 1), 0.036, 0.0145), ((-0.02, -0.01, 0.61), (-0.9, -0.5, 1), 0.034, 0.0135), ((0.018, -0.014, 0.6), (0.8, -0.8, 0.8), 0.024, 0.0105)):
        mooncap(m, p, d, L, r)
    out.append(S.body("mooncaps", m, mat("skin"), 0.0016, 4000, wear(0.3, 60, 0.7), uv=6, width=0.003))
    return out


def ancient_staff():
    """Rare: the forest staff as it is, with forest bloom where the trunks part."""
    out = A.forest_staff()
    fl, hearts = [], []
    for p, n, r in (((0.026, 0.012, 0.6), (1, 0.3, 0.45), 0.034), ((-0.026, -0.012, 0.6), (-1, -0.3, 0.45), 0.034), ((0.016, -0.105, 0.72), (1, -0.6, 0.2), 0.024), ((-0.016, 0.105, 0.72), (-1, 0.6, 0.2), 0.024)):
        fl += petals(p, n, r, 5, turn=r * 50)
        hearts.append((V(*p) + nrm(V(*n)) * r * 0.16, r * 0.17, RUNE_L))
    out += [lenses("bloom", fl), S.eyes("bloom_hearts", hearts, mat("glow"), 8)]
    return out


def veins(s, pts, r, col):
    return s.chain([tuple(p) for p in pts], [r * (1.1 - 0.75 * i / (len(pts) - 1)) for i in range(len(pts))], n=3, k=0.002, col=col)


def wings(s, cz, R_, sy, r0, col, tip, tines, flip=1, z0=None):
    """A great antler sweeping out and up; returns the points of its beam and the tips of its tines."""
    beam = [(0, sy * 0.014, z0 if z0 is not None else cz - R_ * 1.5), (0, sy * R_ * 0.42, cz - R_ * 1.12)]
    for a in np.linspace(-0.85, 0.95, 8):
        k = 1 + 0.2 * ss(0.0, 0.95, a)
        lyre = 1.12 - 0.3 * ss(0.35, 0.95, a)
        beam.append((0.01 * flip * math.sin(a * 3), sy * math.cos(a * 0.82) * R_ * k * lyre, cz + math.sin(a) * R_ * 1.25 * k))
    beam.append((0, sy * R_ * 0.3, cz + R_ * 1.55))
    s.chain(beam, [r0 * 1.15] + [r0 * (1.05 - 0.075 * i) for i in range(9)] + [0.0014], n=4, k=0.007, col=col)
    ends = [V(*beam[-1])]
    for a, L, up, x in tines:
        b = V(0.01 * flip * math.sin(a * 3), sy * math.cos(a * 0.82) * R_ * (1.12 - 0.3 * ss(0.35, 0.95, a)) * (1 + 0.2 * ss(0.0, 0.95, a)), cz + math.sin(a) * R_ * 1.25 * (1 + 0.2 * ss(0.0, 0.95, a)))
        d = nrm(V(x * flip, sy, up))
        e = b + d * L + V(0, -sy * 0.016, 0.034) * (L / 0.1)
        s.chain([tuple(b), tuple(b + d * L * 0.55 + V(0, 0, 0.006)), tuple(e)], [r0 * 0.72, r0 * 0.48, 0.0012], k=0.006, col=lerp(col, tip, 0.35))
        ends.append(e)
    return [V(*p) for p in beam], ends


def heart(c, r, wood, col=ANCIENT_L, seed=0):
    """The light of the forest, held in a cage of root; the cage is drawn into `wood`."""
    c = V(*c)
    s = Sdf()
    s.ell(c, (r, r, r * 1.15), k=0.01, col=PRIMAL_L * 0.8)
    s.disp(lambda P: 0.1 * r * (fbm((P - c) / r, 1.6, 3, seed) - 0.5))
    for i in range(5):
        pts = []
        for q in np.linspace(0, 1, 9):
            a = i * 2 * math.pi / 5 + q * 1.5 + seed
            th = math.pi * lerp(0.97, 0.0, q)
            k = r * (1.08 + 0.05 * math.sin(q * 9 + i)) * (1 + 0.5 * ss(0.8, 1.0, q) * math.cos(th))
            pts.append((c[0] + math.cos(a) * math.sin(th) * k, c[1] + math.sin(a) * math.sin(th) * k, c[2] + math.cos(th) * k * 1.16))
        wood.chain(pts, [r * x for x in (0.26, 0.23, 0.19, 0.16, 0.15, 0.14, 0.13, 0.11, 0.03)], n=3, k=r * 0.12, col=col)
    return S.body("heart", s, mat("glow"), 0.05 * r, 2400, lambda P, N, q: mix(PRIMAL_L * 1.02, PRIMAL * 1.1, ss(0.4, 0.7, fbm((P - c) / r, 1.4, 3, 2)) * 0.7), uv=5, ao=0)


def forestheart_staff():
    """Epic: three trunks of ancient bark, split by light, opening great antlers round a burning flower. 2 m."""
    s, g = Sdf(), Sdf()
    cz, R_ = 0.79, 0.15
    for k in range(3):
        ph = k * 2 * math.pi / 3
        pts = helix(-0.98, 0.54, lambda t: 0.0125 + 0.0015 * math.sin(t * 11 + k), 2.3, ph, 24)
        s.chain(pts, [0.0085 + 0.0045 * t + 0.0011 * math.sin(i * 1.9 + k) for i, t in enumerate(np.linspace(0, 1, 24))], n=3, k=0.0035, col=ANCIENT * (1.0 + 0.2 * k))
    g.chain([(0.003 * math.sin(z * 30), 0.003 * math.cos(z * 30), z) for z in np.linspace(-0.78, 0.55, 20)], [0.0122 + 0.004 * t for t in np.linspace(0, 1, 20)], k=0.004, col=PRIMAL_L * 0.9)
    tines = [((-0.1, 0.1, 0.35, 0.2), (0.35, 0.135, 0.75, -0.2), (0.75, 0.11, 1.2, 0.25)), ((-0.1, 0.1, 0.35, 0.2), (0.35, 0.135, 0.75, -0.2), (0.75, 0.11, 1.2, 0.25))]
    buds, ls = [], []
    rg = np.random.default_rng(5)
    for k, sy in enumerate((1, -1)):
        beam, ends = wings(s, cz, R_, sy, 0.0165, ANCIENT_L * 0.8, BONE, tines[k], sy, 0.53)
        buds += [(e - V(0, 0, 0.007), 0.0062, PRIMAL_L) for e in ends]
        n = len(beam)
        for side in (-1, 1):  # light in the cracks of the bark
            veins(g, [p + V(side * 0.0165 * (1 - 0.072 * i), 0.0035 * math.sin(i * 2.3), 0.003 * math.cos(i * 3.1)) for i, p in enumerate(beam[1:n - 2])], 0.0048, PRIMAL_L * 0.9)
        for i in range(15):
            j = rg.integers(2, n - 2)
            p = lerp(beam[j], beam[j + 1], rg.random())
            d = nrm(V(rg.normal(0, 0.7), sy * 0.6, rg.uniform(-0.9, 0.6)))
            ls.append(leaf(p + d * 0.008, d, (rg.normal(), rg.normal() * 0.4, 1), rg.uniform(0.04, 0.062), rg.uniform(0.011, 0.016), LEAF_D * 0.9, lerp(LEAF, rgb("#c2a640"), rg.random() * 0.7), (0, 0, -0.018)))
        for j, L in ((3, 0.11), (5, 0.08)):  # beards of root hanging from the antlers
            p = beam[j]
            s.chain([tuple(p), tuple(p + V(0.008, sy * 0.008, -L * 0.5)), tuple(p + V(-0.002, sy * 0.003, -L))], [0.005, 0.0032, 0.0008], k=0.004, col=ANCIENT_L)
    for i in range(6):  # sepals of bark under the flower
        a = i * math.pi / 3 + 0.3
        q, w = math.cos(a), math.sin(a)
        s.chain([(q * 0.012, w * 0.012, 0.6), (q * 0.034, w * 0.034, 0.655), (q * 0.052, w * 0.052, 0.715), (q * 0.066, w * 0.066, 0.75)], [0.0115, 0.0085, 0.005, 0.0008], k=0.006, col=ANCIENT_L)
    s.ell((0, 0, 0.61), (0.027, 0.027, 0.034), k=0.014, col=ANCIENT)
    s.cone((0, 0, 0.62), (0, 0, 0.735), 0.019, 0.015, k=0.01, col=ANCIENT_L)
    core = heart((0, 0, 0.785), 0.043, s)
    for i in range(5):  # roots for a foot
        a = i * 1.257
        s.chain([(math.cos(a) * 0.01, math.sin(a) * 0.01, -0.95), (math.cos(a) * 0.021, math.sin(a) * 0.021, -0.985), (math.cos(a + 0.5) * 0.012, math.sin(a + 0.5) * 0.012, -1.03)], [0.0088, 0.006, 0.001], k=0.005, col=ANCIENT_L)
    s.disp(lambda P: (np.abs(fbm(P * V(1, 1, 0.35), 48, 3) - 0.5) * 2 - 0.3) * 0.006)

    def paint(P, N, c):
        c = wear(0.6, 18)(P, N, c)
        c = mix(c, BONE * 0.85, ss(R_ + 0.07, R_ + 0.16, np.hypot(P[:, 1], P[:, 2] - cz)) * (P[:, 2] > 0.65) * 0.85)
        return mix(c, MOSS * 0.9, ss(0.54, 0.66, fbm(P, 15, 3, 9)) * ss(0.1, 0.6, P[:, 2]) * ss(R_ + 0.1, R_, np.hypot(P[:, 1], P[:, 2] - cz)) * 0.8)
    out = [S.body("wood", s, mat("bark"), 0.0028, 34000, paint, uv=7), glowing("sap", g, 0.0022, 9000)]
    out.append(lenses("bloom_glow", petals((0, 0, 0.69), (0, 0, 1), 0.098, 5, RUNE * 0.6, RUNE_L, 1.15, 0.36, 0.5), "glow"))
    out += [lenses("bloom", petals((0, 0, 0.672), (0, 0, 1), 0.135, 7, rgb("#7a4c62"), PETAL, 0.8, 0.36, 0.1, 14)), core]
    sh = []
    for x, y, z in ((0.03, -0.098, 0.885), (-0.03, -0.055, 0.925), (0.03, 0.055, 0.925), (-0.03, 0.098, 0.885)):  # a crown of shards over the heart
        sh.append(((x, y, z), (x, y * 1.4, 1), 0.056, 0.0088, RUNE * 0.45, RUNE_L))
    sh.append(((0, 0, 0.9), (0, 0, 1), 0.115, 0.0155, RUNE * 0.45, RUNE_L))
    out.append(crystal("shards", sh))
    out.append(S.eyes("buds", buds, mat("glow"), 8))
    w = lash(Sdf(), (0, 0, -0.1), (0, 0, 0.1), 0.0265, LE * 0.8, 0.0135, 0.0028)
    for a, b in ((0.1, 0.13), (-0.13, -0.1), (0.52, 0.565)):
        lash(w, (0, 0, a), (0, 0, b), 0.0285, SILK * 0.9, 0.0075, 0.0026)
    out.append(S.body("wrap", w, mat("leather"), 0.002, 11000, wear(0.5, 28), uv=8))
    small = []
    for p, n, r in (((0.03, 0.02, 0.585), (1, 0.6, 0.2), 0.03), ((-0.03, -0.02, 0.585), (-1, -0.6, 0.2), 0.03), ((0.028, -0.03, 0.56), (1, -0.8, -0.1), 0.022), ((-0.028, 0.03, 0.56), (-1, 0.8, -0.1), 0.022)):
        small += petals(p, n, r, 5, turn=r * 60)
    out.append(lenses("leaves", ls + small))
    return out


# ------------------------------------------------------------------ wands

def wooden_wand():
    """Common: a whittled twig with a hooked tip. 0.5 m."""
    c = lambda z: (0.004 * math.sin(z * 15), 0.008 * math.sin(z * 9 + 0.6))  # noqa: E731
    s = stick(c, -0.16, 0.24, 0.0105, 0.0085, 9, WOOD_L * 0.85, wobble=0.0008)
    x, y = c(0.24)
    s.ell((*c(-0.16), -0.165), (0.0135, 0.0135, 0.0125), k=0.008, col=BARK * 1.4)
    s.chain([(x, y, 0.24), (x, y + 0.014, 0.275), (x, y + 0.016, 0.31), (x, y - 0.006, 0.332), (x, y - 0.028, 0.318), (x, y - 0.026, 0.298)], [0.0088, 0.0082, 0.0072, 0.006, 0.0045, 0.002], n=4, k=0.004, col=BARK * 1.5)
    s.cone((*c(0.17), 0.17), (c(0.17)[0] + 0.004, c(0.17)[1] + 0.024, 0.192), 0.0055, 0.004, k=0.005, col=BARK * 1.3)
    s.disp(lambda P: 0.0016 * ss(0.3, 0.9, np.sin(np.arctan2(P[..., 1], P[..., 0]) + P[..., 2] * 150)) * ss(0.07, 0.09, P[..., 2]) * ss(0.23, 0.2, P[..., 2]) * -1 + (fbm(P, 70, 3) - 0.5) * 0.002)
    out = [S.body("twig", s, mat("wood"), 0.0016, 11000, wear(0.5, 26), uv=7)]
    w = lash(Sdf(), (*c(-0.06), -0.075), (*c(0.06), 0.065), 0.0135, LE * 0.9, 0.0095, 0.0018)
    lash(w, (*c(0.225), 0.215), (*c(0.24), 0.25), 0.0118, FIBRE, 0.006, 0.0022)
    w.chain([(0.012, y, 0.225), (0.017, y, 0.2), (0.014, y + 0.002, 0.175)], [0.0014, 0.0012, 0.0019], k=0.001, col=FIBRE)
    out.append(S.body("wrap", w, mat("leather"), 0.0014, 6000, wear(0.5, 30), uv=8))
    m = Sdf()
    mooncap(m, (x + 0.009, y + 0.002, 0.235), (0.7, -0.5, 1), 0.026, 0.0105)
    mooncap(m, (x - 0.009, y + 0.004, 0.235), (-0.8, 0.3, 1), 0.019, 0.008)
    out.append(S.body("mooncaps", m, mat("skin"), 0.0012, 2600, wear(0.3, 60, 0.7), uv=6, width=0.003))
    return out


def reinforced_wand():
    """Uncommon: two withies wound together and bound with silk, the tip closed round a shard. 0.55 m."""
    s = Sdf()
    s.chain([(0, 0, -0.18), (0, 0, -0.06), (0, 0, 0.09)], [0.0105, 0.0115, 0.0095], k=0.006, col=WOOD * 1.05)
    s.ell((0, 0, -0.185), (0.0155, 0.0155, 0.014), k=0.007, col=WOOD_D)
    for k in (0, 1):
        s.chain(helix(0.06, 0.24, lambda t: 0.0072, 1.5, k * math.pi, 14), [0.0066] * 14, n=3, k=0.002, col=BARK * 1.6 if k else WOOD_L * 0.9)
    cz, R_ = 0.315, 0.042
    ringed(s, cz, R_, 0.0066, WOOD_L * 0.9, BARK * 1.6, 0.235, 1.35)
    for sy in (-1, 1):
        b = V(0, sy * math.cos(0.4) * R_, cz + math.sin(0.4) * R_)
        s.chain([tuple(b), tuple(b + V(0, sy * 0.014, 0.014)), tuple(b + V(0, sy * 0.018, 0.034))], [0.0052, 0.0038, 0.0008], k=0.004, col=BARK * 1.6)
    s.disp(lambda P: (fbm(P * V(1, 1, 0.3), 80, 3) - 0.5) * 0.0018)
    out = [S.body("withies", s, mat("wood"), 0.0016, 15000, mossy(0.4, -0.2), uv=7)]
    out.append(crystal("shard", [((0, 0, cz - 0.03), (0, 0, 1), 0.066, 0.0125, RUNE * 0.45, RUNE_L)]))
    w = lash(Sdf(), (0, 0, -0.085), (0, 0, 0.07), 0.0145, LE, 0.0095, 0.002)
    out.append(S.body("grip", w, mat("leather"), 0.0014, 5000, wear(0.5, 30), uv=8))
    b = Sdf()
    for z0, z1, r, r1 in ((0.07, 0.092, 0.0155, 0.0135), (-0.105, -0.085, 0.0155, 0.0155), (0.226, 0.262, 0.0145, 0.0185), (0.148, 0.16, 0.0152, 0.0152)):
        lash(b, (0, 0, z0), (0, 0, z1), r, SILK, 0.0055, 0.0018, rb=r1)
    for sy in (-1, 1):  # threads that hold the shard
        for dz in (-0.014, 0.016):
            b.cone((0, sy * R_ * 0.97, cz + dz * 1.6), (0, sy * 0.008, cz + dz * 0.5), 0.0012, k=0.001, col=SILK)
    for x, L in ((0.014, 0.07), (-0.013, 0.05)):
        b.chain([(x, 0.004, 0.235), (x * 1.5, 0.006, 0.235 - L * 0.5), (x * 1.25, 0.004, 0.235 - L)], [0.0018, 0.0015, 0.0023], k=0.001, col=SILK)
    out.append(S.body("silk", b, mat("cloth"), 0.0013, 8000, wear(0.35, 30, 0.6), uv=8))
    m = Sdf()
    mooncap(m, (0.012, 0.006, 0.25), (0.9, 0.5, 0.9), 0.02, 0.009)
    mooncap(m, (-0.012, -0.006, 0.25), (-0.9, -0.4, 0.9), 0.022, 0.0095)
    out.append(S.body("mooncaps", m, mat("skin"), 0.0012, 2600, wear(0.3, 60, 0.7), uv=6, width=0.003))
    return out


def wildwood_wand():
    """Rare: hardwood split by green sap, antlers round a floating shard, forest bloom at their root. 0.62 m."""
    s, g = Sdf(), Sdf()
    s.chain([(0, 0, -0.2), (0, 0, -0.08), (0, 0, 0.07)], [0.0095, 0.0125, 0.0115], k=0.006, col=WOOD * 0.9)
    s.chain([(0, 0, -0.195), (0.004, 0.008, -0.222), (0, -0.002, -0.245)], [0.0115, 0.0085, 0.0012], k=0.007, col=BARK * 1.3)
    for k in (0, 1):
        s.chain(helix(0.04, 0.25, lambda t: 0.0088, 1.4, k * math.pi, 14), [0.0078 + 0.0008 * math.sin(i * 1.7) for i in range(14)], n=3, k=0.002, col=BARK * 1.4 if k else WOOD * 1.1)
    g.chain([(0.002 * math.sin(z * 60), 0.002 * math.cos(z * 60), z) for z in np.linspace(0.07, 0.25, 10)], [0.0062] * 10, k=0.002, col=RUNE_L * 0.85)
    cz, R_ = 0.335, 0.05
    ls = []
    rg = np.random.default_rng(8)
    for sy in (1, -1):
        beam, _ = wings(s, cz, R_, sy, 0.0082, BARK * 1.5, BONE, ((-0.05, 0.034, 0.4, 0.2), (0.45, 0.046, 0.9, -0.2)), sy, 0.245)
        for i in range(5):
            p = beam[rg.integers(1, 6)]
            d = nrm(V(rg.normal(0, 0.8), sy * 0.8, rg.uniform(-0.8, 0.4)))
            ls.append(leaf(p + d * 0.004, d, (rg.normal(), 0, 1), rg.uniform(0.022, 0.032), rg.uniform(0.0065, 0.009), LEAF_D, lerp(LEAF, rgb("#a39a3c"), rg.random() * 0.6), (0, 0, -0.008)))
    s.disp(lambda P: (fbm(P * V(1, 1, 0.4), 75, 3) - 0.5) * 0.0026)

    def paint(P, N, c):
        return mix(mossy(0.6, -0.2)(P, N, c), BONE * 0.9, ss(R_ + 0.022, R_ + 0.05, np.hypot(P[:, 1], P[:, 2] - cz)) * (P[:, 2] > 0.3) * 0.85)
    out = [S.body("wood", s, mat("bark"), 0.0017, 18000, paint, uv=7), glowing("sap", g, 0.0014, 2000)]
    out.append(crystal("shards", [((0, 0, cz - 0.03), (0, 0, 1), 0.088, 0.0135, RUNE * 0.45, RUNE_L), ((0, 0.026, cz - 0.012), (0, 0.2, 1), 0.034, 0.0055, RUNE * 0.45, RUNE_L), ((0, -0.026, cz - 0.004), (0, -0.2, 1), 0.034, 0.0055, RUNE * 0.45, RUNE_L)]))
    w = lash(Sdf(), (0, 0, -0.085), (0, 0, 0.068), 0.0178, LE, 0.0095, 0.0021)
    for a, b in ((0.066, 0.084), (-0.102, -0.084), (0.238, 0.264)):
        lash(w, (0, 0, a), (0, 0, b), 0.0185, SILK, 0.0055, 0.0018)
    out.append(S.body("wrap", w, mat("leather"), 0.0015, 9000, wear(0.5, 30), uv=8))
    fl, hs = [], []
    for p, n, r in (((0.018, 0.004, 0.262), (1, 0.2, 0.5), 0.021), ((-0.018, -0.004, 0.262), (-1, -0.2, 0.5), 0.021)):
        fl += petals(p, n, r, 5, turn=r * 50)
        hs.append((V(*p) + nrm(V(*n)) * r * 0.16, r * 0.18, RUNE_L))
    out += [lenses("leaves", ls + fl), S.eyes("bloom_hearts", hs, mat("glow"), 8)]
    return out


def forestheart_wand():
    """Epic: ancient bark split by warm light, a burning flower between two antlers. 0.72 m."""
    s, g = Sdf(), Sdf()
    s.chain([(0, 0, -0.2), (0, 0, -0.08), (0, 0, 0.07)], [0.0105, 0.013, 0.012], k=0.006, col=ANCIENT)
    s.cone((0, 0, 0.25), (0, 0, 0.325), 0.01, 0.0065, k=0.006, col=ANCIENT_L)
    core = heart((0, 0, 0.35), 0.0205, s, seed=2)
    for i in range(3):  # roots round the pommel
        a = i * 2.094
        s.chain([(math.cos(a) * 0.011, math.sin(a) * 0.011, -0.13), (math.cos(a + 0.6) * 0.0175, math.sin(a + 0.6) * 0.0175, -0.185), (math.cos(a + 1.1) * 0.0165, math.sin(a + 1.1) * 0.0165, -0.22), (0, 0, -0.262)], [0.0038, 0.0062, 0.005, 0.001], k=0.004, col=ANCIENT_L)
        s.chain(helix(0.03, 0.25, lambda t: 0.0105, 1.25, a, 14), [0.0074 + 0.0008 * math.sin(j * 1.7 + i) for j in range(14)], n=3, k=0.0018, col=ANCIENT * (1 + 0.2 * i))
    g.ell((0, 0, -0.205), (0.0105, 0.0105, 0.019), k=0.002, col=PRIMAL_L * 0.95)
    g.chain([(0.002 * math.sin(z * 60), 0.002 * math.cos(z * 60), z) for z in np.linspace(0.07, 0.255, 10)], [0.0108] * 10, k=0.002, col=PRIMAL_L * 0.9)
    cz, R_ = 0.355, 0.068
    ls, buds = [], []
    rg = np.random.default_rng(9)
    for sy in (1, -1):
        beam, ends = wings(s, cz, R_, sy, 0.0098, ANCIENT_L * 0.85, BONE, ((-0.1, 0.045, 0.35, 0.2), (0.35, 0.06, 0.75, -0.2), (0.75, 0.05, 1.2, 0.25)), sy, 0.245)
        buds += [(e - V(0, 0, 0.004), 0.0034, PRIMAL_L) for e in ends]
        for side in (-1, 1):
            veins(g, [p + V(side * 0.0098 * (1 - 0.072 * i), 0.002 * math.sin(i * 2.3), 0) for i, p in enumerate(beam[1:-2])], 0.003, PRIMAL_L * 0.9)
        for i in range(8):
            p = beam[rg.integers(1, 8)]
            d = nrm(V(rg.normal(0, 0.8), sy * 0.8, rg.uniform(-0.9, 0.4)))
            ls.append(leaf(p + d * 0.005, d, (rg.normal(), 0, 1), rg.uniform(0.025, 0.037), rg.uniform(0.0075, 0.0105), LEAF_D * 0.9, lerp(LEAF, rgb("#c2a640"), rg.random() * 0.7), (0, 0, -0.01)))
    for i in range(5):
        a = i * 1.257 + 0.3
        s.chain([(math.cos(a) * 0.008, math.sin(a) * 0.008, 0.262), (math.cos(a) * 0.02, math.sin(a) * 0.02, 0.292), (math.cos(a) * 0.031, math.sin(a) * 0.031, 0.322)], [0.0066, 0.0046, 0.0006], k=0.004, col=ANCIENT_L)
    s.disp(lambda P: (np.abs(fbm(P * V(1, 1, 0.4), 70, 3) - 0.5) * 2 - 0.3) * 0.0034)

    def paint(P, N, c):
        return mix(mossy(0.6, -0.2)(P, N, c), BONE * 0.85, ss(R_ + 0.032, R_ + 0.075, np.hypot(P[:, 1], P[:, 2] - cz)) * (P[:, 2] > 0.3) * 0.85)
    out = [S.body("wood", s, mat("bark"), 0.0017, 24000, paint, uv=7), glowing("sap", g, 0.0014, 5000)]
    out += [lenses("bloom_glow", petals((0, 0, 0.302), (0, 0, 1), 0.046, 5, RUNE * 0.6, RUNE_L, 1.15, 0.36, 0.5), "glow"), core]
    sh = [((math.cos(a) * 0.024, math.sin(a) * 0.047, 0.4 + 0.012 * math.sin(a * 2)), (0, math.sin(a) * 0.3, 1), 0.026, 0.0045, RUNE * 0.45, RUNE_L) for a in (0.6, 2.5, 3.8, 5.6)] + [((0, 0, 0.404), (0, 0, 1), 0.055, 0.0072, RUNE * 0.45, RUNE_L)]
    out += [crystal("shards", sh), S.eyes("buds", buds, mat("glow"), 8)]
    w = lash(Sdf(), (0, 0, -0.088), (0, 0, 0.068), 0.0202, LE * 0.8, 0.0095, 0.0022)
    for a, b in ((0.066, 0.084), (-0.105, -0.087), (0.244, 0.268)):
        lash(w, (0, 0, a), (0, 0, b), 0.022, SILK * 0.9, 0.0055, 0.0018)
    out.append(S.body("wrap", w, mat("leather"), 0.0015, 9000, wear(0.5, 30), uv=8))
    out.append(lenses("leaves", ls + petals((0, 0, 0.294), (0, 0, 1), 0.063, 7, rgb("#7a4c62"), PETAL, 0.8, 0.36, seg=12)))
    return out


ARMS = {
    "wooden_staff": (wooden_staff, 3600, 1024, 0.005), "runed_staff": (runed_staff, 5600, 1024, 0.005), "ancient_staff": (ancient_staff, 8400, 1024, 0.005), "forestheart_staff": (forestheart_staff, 11000, 1024, 0.005),
    "wooden_wand": (wooden_wand, 2200, 1024, 0.004), "reinforced_wand": (reinforced_wand, 3600, 1024, 0.004), "wildwood_wand": (wildwood_wand, 5200, 1024, 0.004), "forestheart_wand": (forestheart_wand, 7800, 1024, 0.004),
}

if __name__ == "__main__":
    keep_leaves()
    A.ARMS = ARMS
    A.main()

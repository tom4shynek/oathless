"""The Wonders: seventeen glowing things for the house, one for each finished collection (Blender, headless).

Sculpted, baked and light like the looks of cosmetics.py, whose parts ("ghost", "glow") they are made of. Fronts face -Y,
all stand on z 0; the one for a wall hangs with its back on y 0. Names, words and what gives them: WONDERS in tools/build/build_pieces.py.

Run:
  Blender -b --factory-startup --python tools/blender/wonders.py -- [only=wonder_owl,...] [preview=/dir]
    -> assets/source_models/wonders/<id>.gltf + textures/ (then re-import and tools/render/build_icons.gd -- --only=<id>)
  preview=/dir   only a quick picture of the unbaked parts of each
"""
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cosmetics as K  # noqa: E402
import arms3d as A  # noqa: E402
import creatures as C  # noqa: E402
import gear_arms as GA  # noqa: E402
import gear_magic as M  # noqa: E402
import sculpt as S  # noqa: E402
from arms3d import BONE, BRASS, LEAF, LEAF_D, Loc, crystal, feather, frame, leaf, runes, wear  # noqa: E402
from cosmetics import AMBER, GOLD, GREEN, LIME, MOONB, ROSE, SPIRIT, TEAL, TOXIC, VIOLET, deer_skull, flame, ghost, glow, leaves, lines, on, orbs, sheet, spirit  # noqa: E402
from creatures import mat, mix  # noqa: E402
from gear_magic import ANCIENT, ANCIENT_L, petals  # noqa: E402
from sculpt import Sdf, V, fbm, lerp, nrm, rgb, rot, smoothstep as ss  # noqa: E402

OUT = os.path.join(C.ROOT, "assets", "source_models", "wonders")
STONE, STONE_D, MOSS = rgb("#7b807c"), rgb("#3d423f"), rgb("#5c6e30")
PALE = rgb("#ffe7b0")
WILLOW = rgb("#7a6a3e")
C.MATS["glow_soft"] = ("none", 0.5, 0.0, 1.0, False)  # petals and feathers of light, a third as bright as "glow"
TAU = 2 * math.pi
WONDERS = {}


def wonder(id_, tris=9000, size=1024):
    def put(f):
        WONDERS[id_] = dict(id="wonder_" + id_, fn=f, slot="home", tris=tris, size=size, reach=0.014)
        return f
    return put


# ------------------------------------------------------------------ parts

def ring(r, n, z=0.0, a0=0.0, c=(0, 0)):
    return [V(c[0] + math.cos(a0 + TAU * k / n) * r, c[1] + math.sin(a0 + TAU * k / n) * r, z) for k in range(n)]


def tup(pts):
    return [tuple(float(x) for x in p) for p in pts]


def mossed(amount=0.8, f=9.0, low=-0.1, seed=9):
    """Weathering, and moss where the rain stays."""
    return lambda P, N, c: mix(wear(0.5, 10)(P, N, c), MOSS, ss(0.48, 0.64, fbm(P, f, 3, seed)) * ss(low, 0.7, N[:, 2]) * amount)


def wood(name, s, moss=0.6, vox=0.006, tris=26000, rough=0.012):
    s.disp(lambda P: (fbm(P * V(1, 1, 0.3), 24, 3) - 0.5) * rough).clip(lambda P: -P[..., 2] - 0.002, k=0.004)  # flat on the floor
    return S.body(name, s, mat("bark"), vox, tris, mossed(moss), uv=3)


def stone(name, s, moss=0.8, vox=0.006, tris=24000, rough=0.016, f=11):
    s.disp(lambda P: (fbm(P, f, 4, 3) - 0.5) * rough * 1.6 + np.maximum(S.noise(P, 21, 6) - 0.72, 0) * rough * 2).clip(lambda P: -P[..., 2] - 0.002, k=0.004)
    return S.body(name, s, mat("stone"), vox, tris, mossed(moss), uv=3)


def roots(s, n, r0, z0, r1, thick=0.045, col=ANCIENT_L, seed=1, k=0.03, turn=0.35):
    """Roots running out over the ground from a foot."""
    g = np.random.default_rng(seed)
    for i in range(n):
        a = TAU * (i + g.uniform(-0.2, 0.2)) / n
        R, t = r1 * g.uniform(0.8, 1.12), turn * g.uniform(-1, 1)
        p = [(math.cos(a + t * q) * lerp(r0, R, q), math.sin(a + t * q) * lerp(r0, R, q), z) for q, z in ((0, z0), (0.3, z0 * 0.42), (0.65, thick * 0.6), (1, 0.004))]
        s.chain(p, [thick, thick * 0.9, thick * 0.6, thick * 0.12], k=k, col=col)
    return s


def flames(items, col, name="flame", vox=0.005, tris=1500, tongues=3, wide=0.35, lean=0.16):
    """Small still fires of spirit light: items of (foot, height, radius)."""
    f = Sdf()
    for i, (p, L, r) in enumerate(items):
        for k in range(tongues):
            a = k * 2.4 + i
            q, rr = flame(V(*p) + V(math.cos(a), math.sin(a), 0) * r * wide * (k > 0), (lean * math.cos(a), lean * math.sin(a), 1), L * (1 - 0.24 * k), r, i * 7 + k, 0.06)
            f.chain(q, rr, n=2, k=r * 0.6, col=col)
    feet, tall = np.array([p for p, _, _ in items], float), np.array([L for _, L, _ in items])

    def fade(P):  # dense at the foot, gone at the tip
        i = np.argmin(np.linalg.norm(P[:, None] - feet[None], axis=2), axis=1)
        return 1.0 - 0.85 * np.clip((P[:, 2] - feet[i, 2]) / tall[i], 0, 1) ** 0.8
    return spirit(name, f, col, vox, tris, fade)


def lathe(name, prof, col, kind="ghost", nt=26, ns=33, thick=0.0012, fade=None, at=(0, 0, 0), M_=None):
    """A thin turned shell of (radius, height)."""
    pr = S.spline([list(p) for p in prof], 6)
    far = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pr, axis=0).T))])
    far /= far[-1]

    def pos(T, Q):
        r, z = np.interp(T, far, pr[:, 0]), np.interp(T, far, pr[:, 1])
        p = np.stack([np.sin(Q * math.pi) * r, np.cos(Q * math.pi) * r, z], -1)
        return (p if M_ is None else p @ np.asarray(M_).T) + V(*at)
    return sheet(name, pos, col if callable(col) else (lambda T, Q: col), nt, ns, kind, thick, fade=fade)


def small_leaf(p, d, face, L, w, c0, c1):
    """A leaf of four points: hundreds of them stay light."""
    p, d = V(*p), nrm(V(*d))
    return ([p, p + d * L * 0.38, p + d * L * 0.75 - V(0, 0, L * 0.05), p + d * L - V(0, 0, L * 0.12)], np.array([0.001, w, w * 0.72, 0.0008]), face, c0, c1)


def grass(g, at, n, spread, L=(0.05, 0.11), c0=LEAF_D, c1=LEAF):
    out = []
    for _ in range(n):
        a, r = g.uniform(0, TAU), spread * math.sqrt(g.random())
        d = V(math.cos(a) * 0.5 * r / spread, math.sin(a) * 0.5 * r / spread, 1)
        out.append(small_leaf(V(*at) + V(math.cos(a) * r, math.sin(a) * r, 0), d, (math.sin(a), -math.cos(a), 0.2), g.uniform(*L), 0.006, c0, c1))
    return out


def turned(ob, R, at=(0, 0, 0)):
    P = S.verts(ob) @ np.asarray(R, np.float32).T + V(*at)
    ob.data.vertices.foreach_set("co", P.astype(np.float32).ravel())
    ob.data.update()
    return ob


# ------------------------------------------------------------------ beasts

@wonder("antler_lights")
def antler_lights():
    """Great antlers grown out of a stump, a small spirit flame on every point."""
    s = Sdf().cone((0, 0, 0.02), (0, 0, 0.24), 0.17, 0.135, k=0.03, col=ANCIENT_L)
    roots(s, 7, 0.12, 0.16, 0.33, 0.05)
    s.ell((0, 0, 0.3), (0.115, 0.115, 0.05), k=0.015, mode="-")
    sk = Sdf()
    L = Loc(sk, (0, -0.075, 0.36), rot(x=16), 1.45)
    deer_skull(L)
    items, tips, veins = [], [], []
    for sx in (-1, 1):
        root = V(*L.p((sx * 0.045, 0.02, 0.09)))
        beam = [root + V(sx * x, y, z) for x, y, z in ((0, 0, 0), (0.12, 0.05, 0.1), (0.3, 0.09, 0.26), (0.41, 0.08, 0.5), (0.38, 0.02, 0.74), (0.24, -0.04, 0.95))]
        rr = [0.036, 0.031, 0.027, 0.022, 0.016, 0.006]
        items.append((tup(beam), rr, ANCIENT * 1.5, BONE))
        tips.append(beam[-1])
        for i, d, l in ((1, (0.1, -0.8, 0.75), 0.26), (2, (-0.45, -0.35, 1.0), 0.3), (2, (0.9, -0.3, 0.35), 0.17), (3, (0.8, -0.2, 0.9), 0.27), (3, (-0.7, -0.3, 0.8), 0.2), (4, (0.75, -0.3, 0.8), 0.2)):
            d = nrm(V(sx * d[0], d[1], d[2]))
            q = [beam[i], beam[i] + d * l * 0.5 - V(0, 0, 0.012), beam[i] + d * l + V(0, 0, 0.05)]
            items.append((tup(q), [rr[i] * 0.75, rr[i] * 0.55, 0.006], lerp(ANCIENT * 1.5, BONE, 0.2 + 0.15 * i), BONE))
            tips.append(q[-1])
        veins.append([p + V(0, -r * 0.93, 0.0) for p, r in zip(S.spline(tup(beam[:5]), 4), np.interp(np.linspace(0, 4, 17), range(5), rr[:5]))])
    skull = S.body("skull", sk, mat("bone"), 0.0042, 14000, A.bony(0.7), uv=5)
    an = S.spikes("antlers", items, mat("bone"), 9, 5)
    cups = Sdf()
    for p in tips:
        cups.ell(p + V(0, 0, 0.006), (0.022, 0.022, 0.012), k=0.004, col=ANCIENT_L)
    g = np.random.default_rng(3)
    lf = [leaf(V(math.cos(a) * 0.13, math.sin(a) * 0.13, 0.24), (math.cos(a), math.sin(a), g.uniform(0.2, 0.9)), (0, 0, 1), g.uniform(0.08, 0.13), 0.026, LEAF_D, LEAF, (0, 0, -0.03)) for a in np.linspace(0, TAU, 15)[:-1]]
    return [wood("stump", s, 1.0), skull, orbs("eyes", [(L.p((sx * 0.06, -0.09, 0.025)), 0.02, SPIRIT) for sx in (-1, 1)]), an, S.body("cups", cups, mat("bark"), 0.004, 2500, None, uv=6),
            on(an, lines("veins", veins, 0.006, TEAL, 0.0035, 4000, 0.4)), flames([(p + V(0, 0, 0.018), 0.15, 0.019) for p in tips], lerp(SPIRIT, rgb("#ffffff"), 0.35), tris=5200), orbs("cores", [(p + V(0, 0, 0.034), 0.0115, lerp(SPIRIT, rgb("#ffffff"), 0.3)) for p in tips], 8), leaves("ferns", lf + grass(g, (0, 0, 0.24), 20, 0.1))]


@wonder("warband_skull")
def warband_skull():
    """A goblin chief's skull on tied stakes, green fire in it."""
    s = Sdf()
    c = V(0, 0, 0.88)
    for k in range(3):
        a = TAU * k / 3 + math.pi / 6
        s.chain([(math.cos(a) * 0.34, math.sin(a) * 0.34, 0.0), (math.cos(a) * 0.12, math.sin(a) * 0.12, 0.42), (-math.cos(a) * 0.07, -math.sin(a) * 0.07, 0.72), (-math.cos(a) * 0.17, -math.sin(a) * 0.17, 0.93)], [0.034, 0.029, 0.026, 0.008], k=0.006, col=ANCIENT_L)
    w = Sdf()
    A.lash(w, (0, 0, 0.49), (0, 0, 0.62), 0.1, A.FIBRE, 0.022, 0.012, k=0.01)
    sk = Sdf()
    L = Loc(sk, c, rot(x=-6), 1.0)
    L.ell((0, 0.03, 0.05), (0.19, 0.2, 0.15), k=0.05, col=BONE)
    L.ell((0, -0.1, -0.05), (0.13, 0.11, 0.09), k=0.06, col=BONE)
    L.chain([(0.03, -0.18, 0.065), (0.1, -0.185, 0.075), (0.175, -0.12, 0.07)], [0.028, 0.034, 0.026], k=0.03, sym=True, col=BONE)
    L.chain([(0.17, -0.09, 0.0), (0.24, 0.03, 0.03), (0.33, 0.1, 0.11), (0.42, 0.13, 0.13)], [0.035, 0.03, 0.02, 0.003], k=0.04, sym=True, col=BONE)  # where the great ears sat
    L.chain([(0.12, -0.05, -0.1), (0.12, -0.13, -0.17), (0.05, -0.215, -0.185), (0, -0.225, -0.185)], [0.03, 0.03, 0.03, 0.03], k=0.02, sym=True, col=BONE)
    L.ell((0.078, -0.195, 0.015), (0.052, 0.07, 0.045), rot(y=-18), k=0.012, sym=True, mode="-", col=A.BONE_D)
    L.ell((0.016, -0.22, -0.05), (0.015, 0.05, 0.03), rot(y=12), k=0.006, sym=True, mode="-", col=A.BONE_D)
    L.ell((0, -0.16, -0.125), (0.1, 0.09, 0.022), k=0.01, mode="-", col=A.BONE_D)
    L.ell((0.03, 0.06, 0.2), (0.12, 0.13, 0.085), k=0.012, mode="-", col=A.BONE_D)  # broken open
    L.ell((0, 0.04, 0.03), (0.14, 0.145, 0.1), k=0.01, mode="-", col=A.BONE_D)
    skull = S.body("skull", sk, mat("bone"), 0.005, 22000, A.bony(0.8), uv=4)
    th = []
    for sx in (-1, 1):
        for x, dz, l in ((0.022, 1, 0.045), (0.055, 1, 0.05), (0.088, 1, 0.1)):
            th.append((tup([L.p((sx * x, -0.215 + x * 0.35, -0.165)), L.p((sx * x * 1.1, -0.235 + x * 0.35, -0.165 + l * 0.6)), L.p((sx * x * 1.22, -0.225 + x * 0.35, -0.165 + l))]), [0.013, 0.01, 0.001], A.BONE_D, BONE))
            th.append((tup([L.p((sx * x, -0.2 + x * 0.35, -0.085)), L.p((sx * x, -0.21 + x * 0.35, -0.13))]), [0.012, 0.001], A.BONE_D, BONE))
    inner = Sdf().ell(L.p((0, 0.03, 0.02)), (0.125, 0.13, 0.085), k=0.01, col=TOXIC * 0.55)
    fire = flames([(L.p((0.0, 0.05, 0.05)), 0.44, 0.052), (L.p((0.085, 0.0, 0.06)), 0.27, 0.036), (L.p((-0.08, 0.05, 0.06)), 0.31, 0.036), (L.p((0.01, 0.12, 0.06)), 0.25, 0.035)], lerp(LIME, PALE, 0.35), tris=3400, vox=0.006, wide=1.3, lean=0.34)
    heart = glow("fire_heart", Sdf().chain(*flame(L.p((0, 0.05, 0.05)), (0.05, 0, 1), 0.22, 0.034, 3, 0.04), n=2, k=0.02, col=lerp(LIME, PALE, 0.3) * 0.7), 0.005, 900)
    eyes = flames([(L.p((sx * 0.078, -0.17, 0.0)), 0.12, 0.028) for sx in (-1, 1)], LIME, "eyes", 0.005, 900)
    tr, coins = [], Sdf()
    for k, (a, z, l) in enumerate(((0.4, 0.5, 0.18), (1.6, 0.51, 0.13), (2.9, 0.5, 0.2), (4.2, 0.51, 0.15), (5.3, 0.5, 0.17))):  # stolen things on strings
        p = V(math.cos(a) * 0.115, math.sin(a) * 0.115, z)
        tr.append([p, p - V(0, 0, l)])
        coins.ell(p - V(0, 0, l + 0.028), (0.028, 0.028, 0.006), frame((math.cos(a), math.sin(a), 0)), k=0.003, col=GOLD * 0.5 if k % 2 else TOXIC * 0.9)
    strings = S.spikes("strings", [(tup(t), [0.0035, 0.003], A.FIBRE, A.FIBRE) for t in tr], mat("leather"), 5, 2)
    ru = Sdf()
    runes(ru, [S.hit(sk, L.p((x, 0, 0.11)), (0, -1, 0)) for x in (-0.05, 0.05)], 0.026, seed=5, rad=0.005, col=TOXIC, spread=(0.8, 0, 0))
    return [wood("stakes", s, 0.3, 0.0055, 16000), S.body("lashing", w, mat("leather"), 0.005, 6000, wear(0.5, 20), uv=5), skull, S.spikes("teeth", th, mat("bone"), 7, 3), glow("embers", inner, 0.008, 900), fire, heart, eyes, strings, glow("coins", coins, 0.004, 1500), on(skull, glow("runes", ru, 0.004, 1500))]


@wonder("dream_web")
def dream_web():
    """A web in a ring of willow for a wall: it catches the dreams, dew of light on every thread."""
    c, R, g = V(0, -0.075, 1.6), 0.46, np.random.default_rng(6)
    s = Sdf()
    for k in range(3):
        a = np.linspace(0, TAU, 40)
        s.chain([(math.cos(q) * (R + 0.014 * math.sin(q * 5 + k * 2.1)), c[1] + 0.017 * math.cos(q * 5 + k * 2.1), c[2] + math.sin(q) * (R + 0.014 * math.sin(q * 5 + k * 2.1))) for q in a], [0.0155] * 40, n=1, k=0.004, col=lerp(ANCIENT_L, WILLOW, k / 2))
    for k in range(11):
        a = g.uniform(0, TAU)
        d = V(math.cos(a), g.uniform(-0.5, 0.1), math.sin(a))
        p = c + V(d[0], 0, d[2]) * R
        s.chain(tup([p, p + d * 0.05 + V(d[2], 0, -d[0]) * 0.05, p + d * 0.07 + V(d[2], 0, -d[0]) * 0.13]), [0.009, 0.007, 0.001], k=0.008, col=ANCIENT_L)
    s.cone((0, 0, c[2] + R), (0, c[1], c[2] + R + 0.005), 0.017, k=0.008, col=ANCIENT_L)
    hub = c + V(0.03, 0.0, 0.035)
    n, spokes = 13, []
    for k in range(n):
        a = TAU * k / n + g.uniform(-0.08, 0.08)
        spokes.append((hub, c + V(math.cos(a) * (R - 0.004), 0, math.sin(a) * (R - 0.004))))
    web = [[a, b] for a, b in spokes]
    dew = []
    for j, t in enumerate(np.linspace(0.13, 0.9, 9)):
        for k in range(n):
            if j > 5 and (k * 5 + j * 3) % 11 == 0:
                continue  # torn here and there
            t2 = t if k < n - 1 else t + 0.08
            p, q = lerp(*spokes[k], t), lerp(*spokes[(k + 1) % n], t2 if k == n - 1 else t)
            m = (p + q) / 2 + (hub - (p + q) / 2) * 0.1
            web.append([p, m, q])
            if g.random() < 0.34:
                dew.append((lerp(p, q, 0.5) * 0.4 + m * 0.6 - V(0, 0.004, 0), g.uniform(0.006, 0.0125), lerp(VIOLET, rgb("#e3d0ff"), g.random())))
    threads = S.spikes("threads", [(tup(p), [0.0026] * len(p), lerp(VIOLET, rgb("#c7a4ff"), 0.5), lerp(VIOLET, rgb("#c7a4ff"), 0.7)) for p in web], mat("glow"), 4, 3)
    spi = Sdf()  # its maker, asleep in the middle
    spi.ell(hub + V(0, -0.02, 0.028), (0.034, 0.028, 0.04), k=0.01, col=rgb("#cdb2ff"))
    spi.ell(hub + V(0, -0.02, -0.018), (0.021, 0.019, 0.02), k=0.01, col=rgb("#cdb2ff"))
    for sx in (-1, 1):
        for z0, x, z in ((0.0, 0.085, 0.085), (-0.008, 0.1, 0.03), (-0.014, 0.095, -0.04), (-0.02, 0.06, -0.1)):
            spi.chain(tup([hub + V(sx * 0.015, -0.02, z0), hub + V(sx * x * 0.6, -0.055, z0 + (z - z0) * 0.6 + 0.02), hub + V(sx * x, -0.008, z)]), [0.006, 0.005, 0.002], k=0.005, col=rgb("#cdb2ff"))
    fe, cr, st = [], [], []
    for k, (x, l) in enumerate(((-0.3, 0.1), (-0.15, 0.2), (0.0, 0.28), (0.15, 0.2), (0.3, 0.1))):
        p = c + V(x, 0, -math.sqrt(R * R - x * x))
        st.append((tup([p, p - V(0, 0, l)]), [0.004, 0.003], A.FIBRE, A.FIBRE))
        q = p - V(0, 0, l)
        cr.append((q + V(0, 0, 0.012), (0, 0, -1), 0.075, 0.017, VIOLET * 0.4, rgb("#d9c2ff")))
        for j in (-1, 1):
            fe.append(feather(q - V(0, 0, 0.0), (0.28 * j, -0.1, -1), (0, -1, 0), 0.19, 0.021, rgb("#2a2438"), rgb("#7f6aa8"), (0.015 * j, 0, 0), k * 2 + j + 3))
    return [wood("ring", s, 0.5, 0.0045, 24000, 0.006), threads, orbs("dew", dew, 8), spirit("spider", spi, rgb("#cdb2ff"), 0.004, 1500), S.spikes("strings", st, mat("leather"), 5, 2), crystal("drops", cr), leaves("feathers", fe),
            leaves("willow", [leaf(c + V(math.cos(a) * R, -0.015, math.sin(a) * R), (-math.sin(a) + 0.4 * math.cos(a), -0.3, math.cos(a) + 0.4 * math.sin(a)), (0, -1, 0.2), g.uniform(0.07, 0.11), 0.013, LEAF_D, LEAF) for a in g.uniform(0.3, 2.9, 16)])]


@wonder("quiet_ember")
def quiet_ember():
    """What burned in the treants, held in a fist of dead roots; it does no harm any more."""
    g, s = np.random.default_rng(5), Sdf()
    c = V(0, 0, 0.72)
    cracks = []
    for k in range(7):
        a, tw = TAU * k / 7, 1.0
        p = [V(math.cos(a + tw * q) * r, math.sin(a + tw * q) * r, z) for q, r, z in ((-0.5, 0.36, 0.0), (-0.3, 0.22, 0.05), (0, 0.095, 0.18), (0.35, 0.085, 0.36), (0.7, 0.2, 0.52), (1.0, 0.265, 0.72), (1.3, 0.2, 0.93), (1.5 + 0.2 * (k % 2), 0.09, 1.04 + 0.05 * (k % 3)))]
        rr = [0.012, 0.045, 0.052, 0.047, 0.04, 0.034, 0.024, 0.003]
        s.chain(tup(p), rr, k=0.03, col=rgb("#2c2421"))
        q = S.spline(tup(p[1:7]), 4)
        r2 = np.interp(np.linspace(1, 6, len(q)), range(8), rr)
        side = [u + nrm(u * V(1, 1, 0)) * r * 1.0 for u, r in zip(q, r2)]  # outwards, where they are seen
        cracks += [side[2:9], side[9:19]]
        if k % 2:
            t = p[5] + nrm(p[5] * V(1, 1, 0)) * 0.02
            d = nrm(p[5] * V(1, 1, 0) + V(0, 0, 0.1))
            s.chain(tup([t, t + d * 0.06, t + d * 0.12 + V(0, 0, 0.05)]), [0.018, 0.012, 0.001], k=0.02, col=rgb("#2c2421"))
    bark = wood("roots", s, 0.12, 0.006, 34000, 0.018)
    e = Sdf().ell(c, (0.115, 0.115, 0.135), k=0.02, col=lerp(AMBER, GOLD, 0.3) * 0.75)
    e.disp(lambda P: (fbm(P, 13, 3, 2) - 0.5) * 0.09)
    core = S.body("ember", e, mat("glow"), 0.006, 3000, lambda P, N, q: lerp(rgb("#8c1500"), lerp(AMBER, GOLD, 0.45), ss(0.36, 0.62, fbm(P, 15, 3, 7))[:, None]), uv=5, ao=0)
    sp = [(c + nrm(g.normal(0, 1, 3)) * V(0.24, 0.24, 0.2) + V(0, 0, 0.35 * g.random()), g.uniform(0.004, 0.009), lerp(AMBER, GOLD, g.random())) for _ in range(20)]
    return [bark, core, on(bark, lines("cracks", cracks, 0.0115, AMBER, 0.0045, 9000, 0.3)), flames([(c - V(0, 0, 0.03), 0.36, 0.085)], AMBER, tris=1500, vox=0.008), orbs("sparks", sp, 6)]


@wonder("howling_moon")
def howling_moon():
    """The moon of the tales, risen behind a rock, and the first wolf on it."""
    r = Sdf()
    for p, q in (((0, 0, 0.09), (0.42, 0.24, 0.13)), ((0.13, -0.04, 0.2), (0.24, 0.17, 0.14)), ((-0.24, 0.02, 0.12), (0.2, 0.17, 0.12)), ((0.16, -0.05, 0.3), (0.15, 0.12, 0.07))):
        r.ell(p, q, rot(z=17, x=6), k=0.05, col=STONE_D * 1.35)
    r.clip(lambda P: -P[..., 2], k=0.01)
    rk = stone("rock", r, 1.0, 0.0065, 20000, 0.03, 8)
    c, R = V(-0.03, 0.09, 0.8), 0.44
    m = Sdf().ell(c, (R, 0.1, R), k=0.01, col=MOONB)
    g = np.random.default_rng(12)
    holes = [(g.uniform(-0.33, 0.33), g.uniform(-0.33, 0.33), g.uniform(0.03, 0.085)) for _ in range(26)]
    MOON_L, MOON_D = rgb("#cfe2ff") * 0.42, rgb("#4f74c4") * 0.3

    def face(P, N, q):
        x, z = P[:, 0] - c[0], P[:, 2] - c[2]
        d = mix(np.broadcast_to(MOON_L, q.shape).copy(), MOON_D, ss(0.42, 0.62, fbm(P * V(1, 0, 1), 5, 4, 3)) * 0.9)
        for hx, hz, hr in holes:
            u = np.hypot(x - hx, z - hz) / hr
            d = mix(d, MOON_D * 1.3, ss(1.0, 0.7, u) * 0.45)
            d = mix(d, MOON_L * 1.5, np.exp(-((u - 1.05) / 0.13) ** 2) * 0.55)
        return d * (1 - 0.35 * ss(0.3, 0.44, np.hypot(x, z)))[:, None]
    m.disp(lambda P: 0.006 * (fbm(P * V(1, 0, 1), 9, 3, 5) - 0.5))
    moon = S.body("moon", m, mat("glow"), 0.007, 14000, face, uv=3, ao=0)
    halo = sheet("halo", lambda T, Q: np.stack([c[0] + np.sin(Q * math.pi) * lerp(0.43, 0.6, T), c[1] + 0.02 + 0 * T, c[2] + np.cos(Q * math.pi) * lerp(0.43, 0.6, T)], -1), lambda T, Q: MOONB, 8, 49, "ghost", 0.0008, fade=lambda T, Q: 0.6 * (1 - T) ** 1.8)
    w = Sdf()  # the wolf, sitting, its head thrown back
    W = Loc(w, (0.17, -0.1, 0.36), rot(z=90), 0.62)
    dark = rgb("#20242c")
    W.ell((0, 0.1, 0.13), (0.1, 0.13, 0.13), k=0.06, col=dark)
    W.cone((0, 0.07, 0.17), (0, -0.09, 0.37), 0.1, 0.085, k=0.07, col=dark)
    W.cone((0, -0.09, 0.37), (0, -0.13, 0.54), 0.08, 0.052, k=0.05, col=dark)
    W.ell((0, -0.145, 0.58), (0.05, 0.058, 0.055), k=0.03, col=dark)
    W.cone((0, -0.165, 0.605), (0, -0.215, 0.735), 0.032, 0.018, k=0.02, col=dark)
    W.cone((0, -0.18, 0.585), (0, -0.25, 0.68), 0.02, 0.011, k=0.012, col=dark)
    W.cone((0.032, -0.105, 0.605), (0.045, -0.045, 0.665), 0.02, 0.003, k=0.012, sym=True, col=dark, squash=((0, 0, 1), 0.6))
    W.chain([(0.05, -0.1, 0.33), (0.055, -0.13, 0.17), (0.055, -0.125, 0.03), (0.055, -0.17, 0.012)], [0.042, 0.029, 0.023, 0.02], k=0.03, sym=True, col=dark)
    W.chain([(0.085, 0.09, 0.12), (0.105, -0.01, 0.1), (0.1, 0.02, 0.025), (0.1, -0.07, 0.015)], [0.075, 0.05, 0.026, 0.02], k=0.03, sym=True, col=dark)
    W.chain([(0, 0.2, 0.06), (0.04, 0.3, 0.03), (0.12, 0.35, 0.03), (0.19, 0.31, 0.03)], [0.035, 0.045, 0.04, 0.006], k=0.03, col=dark)
    w.disp(lambda P: 0.007 * (np.abs(np.sin(fbm(P * V(1, 1, 0.45), 26, 2) * 22)) - 0.5))
    wolf = S.body("wolf", w, mat("skin"), 0.0045, 16000, lambda P, N, q: mix(q, rgb("#7fa6e8"), ss(0.2, 0.95, N[:, 1]) * 0.8), uv=5)
    st = [(c + V(math.cos(a) * q, -0.03, math.sin(a) * q), g.uniform(0.006, 0.013), rgb("#dce9ff")) for a, q in zip(g.uniform(-0.4, 3.5, 11), g.uniform(0.5, 0.62, 11))]
    ru = Sdf()
    runes(ru, [S.hit(r, (x, 0, 0.12), (0, -1, 0)) for x in (-0.24, -0.1, 0.05)], 0.034, seed=8, rad=0.0055, col=MOONB, spread=(0.8, 0, 0))
    return [rk, moon, halo, wolf, orbs("stars", st, 6), on(rk, glow("runes", ru, 0.0045, 2400)), leaves("grass", grass(g, (-0.25, -0.13, 0.17), 22, 0.12) + grass(g, (0.33, -0.05, 0.1), 16, 0.08))]


# ------------------------------------------------------------------ herbs

@wonder("healing_spring")
def healing_spring():
    """A mossy basin that never runs dry, lilies of light on it."""
    s = Sdf()
    foot = lambda z: np.interp(z, [0, 0.05, 0.07, 0.12, 0.2, 0.34, 0.44, 0.5, 0.56], [0.27, 0.27, 0.21, 0.19, 0.115, 0.095, 0.13, 0.15, 0.22])  # noqa: E731
    s.fn(lambda P: np.maximum((np.hypot(P[..., 0], P[..., 1]) - foot(P[..., 2]) + 0.006 * np.cos(np.arctan2(P[..., 0], P[..., 1]) * 10) * (P[..., 2] > 0.08)) * 0.75, P[..., 2] - 0.56), (-0.28, -0.28, 0), (0.28, 0.28, 0.56), k=0.03, col=STONE)
    bowl = lambda P: np.sqrt((np.hypot(P[..., 0], P[..., 1]) / 0.42) ** 2 + ((P[..., 2] - 0.72) / 0.25) ** 2)  # noqa: E731
    s.fn(lambda P: np.maximum((bowl(P) - 1) * 0.22, P[..., 2] - 0.72 - 0.012 * np.sin(np.arctan2(P[..., 0], P[..., 1]) * 8)), (-0.43, -0.43, 0.46), (0.43, 0.43, 0.75), k=0.04, col=STONE)
    s.ell((0, 0, 0.75), (0.36, 0.36, 0.17), k=0.02, mode="-", col=STONE_D)
    spouts = [-math.pi / 2, math.pi / 6, 5 * math.pi / 6]
    for a in spouts:
        d = V(math.cos(a), math.sin(a), 0)
        s.cone(tuple(d * 0.36 + V(0, 0, 0.695)), tuple(d * 0.48 + V(0, 0, 0.685)), 0.05, 0.036, k=0.03, col=STONE)
        s.cone(tuple(d * 0.28 + V(0, 0, 0.73)), tuple(d * 0.54 + V(0, 0, 0.705)), 0.033, 0.024, k=0.012, mode="-", col=STONE_D)
    st = stone("basin", s, 1.0, 0.0065, 26000, 0.014)
    AQ = rgb("#27e0a4")

    def top(T, Q):
        r, a = T * 0.355, Q * math.pi
        return np.stack([np.sin(a) * r, np.cos(a) * r, 0.7 + 0.004 * np.sin(r * 70 + 0.8 * np.sin(a * 3))], -1)
    water = sheet("water", top, lambda T, Q: (lerp(rgb("#8ffff0") * 0.55, AQ * 0.22, ss(0.0, 0.9, T)[..., None]) * (0.75 + 0.5 * ss(0.3, 1.0, np.sin(T * 25 + 0.8 * np.sin(Q * math.pi * 3))))[..., None]), 40, 65, "glow", 0.001)
    fall = Sdf()
    for a in spouts:
        d = V(math.cos(a), math.sin(a), 0)
        fall.chain(tup([d * 0.44 + V(0, 0, 0.708), d * 0.53 + V(0, 0, 0.69), d * 0.565 + V(0, 0, 0.6), d * 0.575 + V(0, 0, 0.32), d * 0.58 + V(0, 0, 0.02)]), [0.02, 0.022, 0.018, 0.021, 0.034], k=0.01, col=rgb("#7dffd8"))
        fall.ell(d * 0.58 + V(0, 0, 0.012), (0.1, 0.1, 0.014), k=0.03, col=rgb("#7dffd8"))
    g, pt, eye, pad = np.random.default_rng(2), [], [], Sdf()
    for x, y, r in ((0.1, -0.13, 0.1), (-0.15, -0.05, 0.085), (0.06, 0.14, 0.09), (-0.05, -0.22, 0.05)):
        p = V(x, y, 0.712)
        pt += petals(p, (0, 0, 1), r, 8, rgb("#7ce8c0"), rgb("#f3fff4"), 0.75, 0.3) + petals(p, (0, 0, 1), r * 0.7, 6, rgb("#a9f5d2"), rgb("#ffffff"), 1.2, 0.3, 0.4)
        eye.append((p + V(0, 0, r * 0.3), r * 0.22, GOLD))
    for x, y, r in ((0.2, 0.02, 0.07), (-0.2, 0.12, 0.08), (-0.02, -0.02, 0.055), (0.18, -0.21, 0.05), (-0.23, -0.16, 0.055)):
        pad.ell((x, y, 0.71), (r, r, 0.006), k=0.003, col=LEAF)
        pad.box((x + r * 0.7, y, 0.71), (r * 0.6, 0.007, 0.03), rot(z=0), k=0.002, mode="-")
    herbs = []
    for k in range(26):
        a = k * 2.4
        herbs.append(leaf((math.cos(a) * 0.25, math.sin(a) * 0.25, 0.05), (math.cos(a), math.sin(a), g.uniform(0.5, 1.6)), (0, 0, 1), g.uniform(0.09, 0.17), 0.021, LEAF_D, LEAF, (0, 0, -0.03)))
    return [st, water, spirit("falls", fall, rgb("#7dffd8"), 0.0065, 2600, lambda P: 0.8 + 0 * P[:, 2]), S.body("pads", pad, mat("skin"), 0.003, 3500, wear(0.3, 14), uv=5), leaves("bloom", pt, "glow_soft"), orbs("hearts", eye, 10), leaves("herbs", herbs)]


@wonder("night_garden", 10000)
def night_garden():
    """The garden that opens after dusk, kept under a bell of glass."""
    g = np.random.default_rng(4)
    s = Sdf()
    for k in range(3):
        a = TAU * k / 3 + math.pi / 2
        s.chain([(math.cos(a) * 0.36, math.sin(a) * 0.36, 0.01), (math.cos(a) * 0.29, math.sin(a) * 0.29, 0.12), (math.cos(a) * 0.17, math.sin(a) * 0.17, 0.3), (math.cos(a) * 0.23, math.sin(a) * 0.23, 0.42)], [0.024, 0.026, 0.031, 0.04], k=0.02, col=A.WOOD)
    s.cone((0, 0, 0.27), (0, 0, 0.33), 0.09, k=0.05, col=A.WOOD)
    s.fn(lambda P: np.maximum(np.hypot(P[..., 0], P[..., 1]) - 0.37, np.abs(P[..., 2] - 0.44) - 0.032), (-0.38, -0.38, 0.4), (0.38, 0.38, 0.48), k=0.02, col=A.WOOD_L)
    table = S.body("table", GA.gnarl(s, 0.006, 24), mat("wood"), 0.006, 14000, wear(0.5, 12), uv=4)
    b = Sdf().chain(tup(ring(0.335, 33, 0.478)), [0.013] * 33, n=1, k=0.002, col=BRASS)
    b.ell((0, 0, 1.13), (0.03, 0.03, 0.034), k=0.01, col=BRASS).ell((0, 0, 1.095), (0.05, 0.05, 0.014), k=0.012, col=BRASS)
    earth = Sdf().ell((0, 0, 0.47), (0.31, 0.31, 0.085), k=0.02, col=rgb("#2e3320")).ell((-0.1, 0.08, 0.52), (0.14, 0.12, 0.08), k=0.05, col=rgb("#2e3320"))
    earth.disp(lambda P: (fbm(P, 17, 3) - 0.5) * 0.03)
    soil = S.body("earth", earth, mat("bark"), 0.006, 8000, lambda P, N, c: mix(c, MOSS, ss(0.35, 0.6, fbm(P, 10, 3)) * 0.9), uv=4)
    BL, CY = rgb("#3f8cff"), rgb("#7fe4ff")
    stem, cap, gill, dots = Sdf(), Sdf(), [], []
    for x, y, h, r in ((-0.09, 0.07, 0.34, 0.115), (0.1, 0.0, 0.2, 0.085), (-0.02, -0.12, 0.13, 0.06), (0.17, 0.12, 0.12, 0.05), (-0.2, -0.05, 0.11, 0.05), (0.06, -0.19, 0.07, 0.034), (0.2, -0.08, 0.075, 0.034)):
        f = S.hit(earth, (x, y, 0.4), (0, 0, 1), 0.3)
        t = f + V(g.uniform(-0.03, 0.03), g.uniform(-0.03, 0.03), h)
        stem.chain(tup([f - V(0, 0, 0.02), (f + t) / 2 + V(0.012, 0, 0), t]), [r * 0.2, r * 0.14, r * 0.13], k=0.006, col=rgb("#a9c4d6"))
        one = Sdf().ell(t, (r, r, r * 0.72), k=0.01, col=BL).ell(t - V(0, 0, r * 0.42), (r * 1.05, r * 1.05, r * 0.5), k=0.008, mode="-")
        cap.ops += [("+", one.eval, np.array(t - r * 1.02, np.float32), np.array(t + r * 1.02, np.float32), 0.003, BL)]
        gill.append(sheet("gill", lambda T, Q, t=t, r=r: np.stack([t[0] + np.sin(Q * math.pi) * lerp(r * 0.14, r * 0.93, T), t[1] + np.cos(Q * math.pi) * lerp(r * 0.14, r * 0.93, T), t[2] + r * 0.1 * np.sin(T * math.pi) + r * 0.02], -1), lambda T, Q: CY * (0.35 + 0.65 * ss(0, 0.6, np.sin(Q * math.pi * 24)))[..., None], 5, 97, "glow", 0.0008))
        for k in range(int(r * 130)):
            a, u = g.uniform(0, TAU), g.uniform(0.15, 0.85)
            q = S.hit(one, t + V(math.cos(a) * u * r, math.sin(a) * u * r, 0), (0, 0, 1), r)
            dots.append((q, g.uniform(0.004, 0.009) * (0.5 + r * 6), CY))
    caps = S.body("caps", cap, mat("glow"), 0.0035, 9000, lambda P, N, c: lerp(BL * 0.16, CY * 0.4, ss(0.25, 0.75, fbm(P, 16, 3))[:, None]), uv=5, ao=0)
    st, pt, eye = [], [], []
    for x, y, h, r, tilt in ((-0.2, 0.12, 0.33, 0.085, (-0.35, -0.5, 1)), (0.06, 0.18, 0.4, 0.09, (0.3, -0.6, 1)), (0.23, 0.02, 0.24, 0.07, (0.5, -0.5, 1)), (-0.12, -0.16, 0.2, 0.06, (-0.3, -0.7, 1))):  # moonflowers
        f, d = V(x * 0.8, y * 0.8, 0.5), nrm(V(*tilt))
        q = V(x, y, 0.52 + h)
        st.append((tup([f, (f + q) / 2 + V(0.02, 0, 0), q]), [0.006, 0.005, 0.004], LEAF_D, LEAF))
        pt += petals(q, d, r, 7, rgb("#5f7dff"), rgb("#eef4ff"), 0.6, 0.36)
        eye.append((q + d * r * 0.18, r * 0.17, PALE))
    fly = [(V(math.cos(a) * r, math.sin(a) * r, z), g.uniform(0.004, 0.007), lerp(CY, PALE, g.random())) for a, r, z in zip(g.uniform(0, TAU, 16), g.uniform(0.05, 0.25, 16), g.uniform(0.6, 1.0, 16))]
    glass = lathe("bell", [(0.325, 0.485), (0.328, 0.62), (0.32, 0.78), (0.28, 0.94), (0.19, 1.05), (0.08, 1.092), (0.0, 1.097)], rgb("#a8dcff"), nt=30, ns=41, fade=lambda T, Q: 0.2 + 0 * T)
    return [table, S.body("brass", b, mat("plate"), 0.0042, 6000, wear(0.5, 20), uv=5), soil, S.body("stems", stem, mat("skin"), 0.004, 4000, wear(0.3, 20), uv=5), caps, *gill, orbs("spots", dots, 6), S.spikes("stalks", st, mat("skin"), 6, 4), leaves("bloom", pt, "glow_soft"), orbs("hearts", eye, 8), orbs("flies", fly, 6), leaves("grass", grass(g, (0, 0, 0.53), 60, 0.24, (0.05, 0.13))), glass]


@wonder("whisper_bells", 11000)
def whisper_bells():
    """Bell flowers that hum when nobody listens."""
    g = np.random.default_rng(8)
    pot = Sdf().cone((0, 0, 0.05), (0, 0, 0.24), 0.14, 0.2, k=0.03, col=rgb("#6f4a3a"))
    pot.fn(lambda P: np.maximum(np.abs(np.hypot(P[..., 0], P[..., 1]) - 0.205) - 0.022, np.abs(P[..., 2] - 0.3) - 0.028), (-0.24, -0.24, 0.26), (0.24, 0.24, 0.34), k=0.02, col=rgb("#7f5745"))
    pot.ell((0, 0, 0.36), (0.18, 0.18, 0.06), k=0.01, mode="-", col=rgb("#33231c"))
    pot.clip(lambda P: -P[..., 2] + 0.002)
    pt = S.body("pot", GA.gnarl(pot, 0.006, 20), mat("stone"), 0.0055, 12000, mossed(0.6), uv=4)
    band = Sdf()
    zig = [V(math.cos(a) * 0.187, math.sin(a) * 0.187, 0.17 + 0.026 * (1 if k % 2 else -1)) for k, a in enumerate(np.linspace(0, TAU, 27))]
    band.chain([tuple(S.hit(pot, (0, 0, p[2]), (p[0], p[1], 0), 0.3)) for p in zig], [0.0055] * 27, n=1, k=0.002, col=ROSE)
    earth = Sdf().ell((0, 0, 0.3), (0.185, 0.185, 0.03), k=0.01, col=rgb("#2e3320")).disp(lambda P: (fbm(P, 30, 3) - 0.5) * 0.02)
    stems, bells, hearts, lf, buds = [], [], [], [], []
    PINK = rgb("#ffc4e0")
    for a, H_, R_, n in ((0.2, 1.42, 0.36, 5), (2.5, 1.22, 0.4, 5), (4.4, 1.05, 0.34, 4)):
        d = V(math.cos(a), math.sin(a) * 0.75, 0)
        cv = S.spline(tup([d * 0.03 + V(0, 0, 0.29), d * 0.02 + V(0, 0, H_ * 0.6), d * R_ * 0.35 + V(0, 0, H_ * 0.95), d * R_ * 0.8 + V(0, 0, H_ * 0.98), d * R_ * 1.12 + V(0, 0, H_ * 0.85)]), 8)
        stems.append((tup(cv[::2]), list(np.linspace(0.017, 0.005, len(cv[::2]))), LEAF_D * 1.2, lerp(LEAF, ROSE, 0.4)))
        for k in range(n):
            i = int(lerp(17, len(cv) - 1, k / (n - 1)))
            r = lerp(0.082, 0.046, k / (n - 1))
            sd = nrm(np.cross(d, V(0, 0, 1))) * (0.05 if k % 2 else -0.05) * (k < n - 1)
            p, q = cv[i], cv[i] + sd - V(0, 0, 0.045)
            stems.append((tup([p, p + sd * 0.7 + V(0, 0, 0.012), q]), [0.005, 0.004, 0.004], LEAF, ROSE * 0.6))
            tilt = frame(nrm(sd * 3 + V(0, 0, 1)))
            prof = [(0.0, 0.0), (r * 0.42, -r * 0.12), (r * 0.62, -r * 0.6), (r * 0.66, -r * 1.2), (r * 0.8, -r * 1.7), (r * 1.12, -r * 2.05)]
            bells.append(lathe("bell", prof, lambda T, Q: lerp(ROSE * 0.24, PINK * 0.5, (T ** 1.3)[..., None]) * (0.8 + 0.3 * np.cos(Q * math.pi * 6))[..., None], "glow", 8, 19, 0.0015, at=q, M_=tilt))
            hearts.append((q - V(0, 0, r * 1.45), r * 0.2, PALE))
            hearts.append((q - V(0, 0, r * 2.1), r * 0.13, PALE))
        buds.append((cv[-1] - V(0, 0, 0.01), 0.013, ROSE))
    for k in range(15):
        a = k * 2.4
        L = g.uniform(0.3, 0.5)
        lf.append(leaf((math.cos(a) * 0.06, math.sin(a) * 0.06, 0.31), (math.cos(a) * 0.75, math.sin(a) * 0.75, 1.1), (math.cos(a), math.sin(a), 0.4), L, 0.042, LEAF_D, lerp(LEAF, rgb("#7fae6a"), g.random()), (math.cos(a) * 0.14, math.sin(a) * 0.14, -0.13)))
    return [pt, on(pt, glow("band", band, 0.0045, 3000)), S.body("earth", earth, mat("bark"), 0.005, 2500, mossed(0.9), uv=5), S.spikes("stems", stems, mat("skin"), 7, 3), *bells, orbs("hearts", hearts, 7), orbs("buds", buds, 8), leaves("leaves", lf)]


# ------------------------------------------------------------------ treasures

@wonder("promise_orrery")
def promise_orrery():
    """Five promises, each its own light, going round the one they were made to."""
    s, c = Sdf(), V(0, 0, 0.98)
    s.fn(lambda P: np.maximum(np.hypot(P[..., 0], P[..., 1]) - 0.21 + 0.05 * ss(0.03, 0.09, P[..., 2]), np.abs(P[..., 2] - 0.045) - 0.045), (-0.22, -0.22, 0), (0.22, 0.22, 0.1), k=0.015, col=BRASS)
    s.chain([(0, 0, 0.08), (0, 0, 0.16), (0, 0, 0.3), (0, 0, 0.46), (0, 0, 0.56)], [0.07, 0.034, 0.02, 0.022, 0.03], k=0.02, col=BRASS)
    for z, r in ((0.2, 0.045), (0.36, 0.036), (0.5, 0.042)):
        s.ell((0, 0, z), (r, r, 0.015), k=0.012, col=BRASS)
    for sx in (-1, 1):  # two arms hold the outer ring
        s.chain([(0, 0, 0.52), (sx * 0.2, 0, 0.56), (sx * 0.37, 0, 0.74), (sx * 0.415, 0, 0.98)], [0.02, 0.018, 0.015, 0.02], k=0.015, col=BRASS)
        s.chain([(sx * 0.2, 0, 0.56), (sx * 0.27, 0, 0.5), (sx * 0.24, 0, 0.45), (sx * 0.2, 0, 0.475)], [0.012, 0.01, 0.008, 0.007], k=0.01, col=BRASS)
    G_ = [rgb("#ff5a4a"), GREEN, MOONB, GOLD, VIOLET]
    lit, gems, halos, claw = [], [], [], Sdf()
    for j, (R, R_) in enumerate(((0.395, rot(x=20)), (0.31, rot(x=-38, y=24)), (0.225, rot(x=64, y=-22)))):
        pts = [c + R_ @ V(math.cos(a) * R, math.sin(a) * R, 0) for a in np.linspace(0, TAU, 49)]
        s.chain(tup(pts), [0.0105 - 0.0015 * j] * 49, n=1, k=0.002, col=BRASS)
        lit.append([p + (p - c) / R * 0.0095 for p in pts])
        for k, a in (((0, 0.9), (1, 4.0)), ((2, 2.2), (3, 5.2)), ((4, 4.9),))[j]:
            p = c + R_ @ V(math.cos(a) * R, math.sin(a) * R, 0)
            gems.append((p, 0.036, G_[k] * 0.75))
            halos.append((p, G_[k]))
            claw.chain(tup([p + R_ @ V(math.cos(q), math.sin(q), 0) * 0.041 for q in np.linspace(0, TAU, 13)]), [0.0055] * 13, n=1, k=0.002, col=BRASS)
    br = S.body("brass", s, mat("plate"), 0.0052, 30000, lambda P, N, q: mix(wear(0.5, 14)(P, N, q), A.VERDI, ss(0.58, 0.72, fbm(P, 12, 3)) * 0.5), uv=4)
    sun = S.body("sun", Sdf().ell(c, 0.07, k=0.01, col=GOLD).disp(lambda P: (fbm(P, 24, 3) - 0.5) * 0.02), mat("glow"), 0.005, 1500, lambda P, N, q: lerp(AMBER * 0.6, PALE * 0.8, ss(0.35, 0.65, fbm(P, 24, 3))[:, None]), uv=5, ao=0)
    ray = Sdf()
    for k in range(9):
        d = nrm(V(math.cos(k * 2.4), math.sin(k * 2.4) * 0.8, 1 - 2 * (k + 0.5) / 9))
        q, r = flame(c + d * 0.045, d, 0.11, 0.022, k, 0.02)
        ray.chain(q, r, n=2, k=0.012, col=GOLD)
    h = Sdf()
    for p, col in halos:
        h.ell(p, 0.058, k=0.003, col=col)
    ru = Sdf()
    runes(ru, [(math.cos(a) * 0.167, math.sin(a) * 0.167, 0.082) for a in np.linspace(0, TAU, 11)[:-1]], 0.001, seed=2, rad=0.007, col=GOLD)
    return [br, S.body("claws", claw, mat("plate"), 0.004, 4000, wear(0.4, 18), uv=5), on(br, lines("lit", lit, 0.0035, GOLD, 0.0026, 9000, 0.0, n=1)), orbs("gems", gems, 12), sun, spirit("rays", ray, GOLD, 0.005, 1500), ghost(S.body("halos", h, mat("glow"), 0.006, 1800, None, uv=3, ao=0, width=0.004), lambda P: 0.45), glow("dots", ru, 0.004, 1200)]


@wonder("dreaming_geode")
def dreaming_geode():
    """A stone that looks like nothing, until it is opened."""
    c, g = V(0, 0.02, 0.52), np.random.default_rng(9)
    cut = nrm(V(0.12, -1, 0.42))
    s = Sdf().ell(c, (0.39, 0.33, 0.43), rot(y=14), k=0.02, col=rgb("#6a5f58"))
    s.disp(lambda P: (fbm(P, 6, 4, 2) - 0.5) * 0.12)
    s.clip(lambda P: (P - c) @ cut - 0.12, k=0.012)
    s.ell(c + cut * 0.13, (0.27, 0.25, 0.3), rot(y=14), k=0.014, mode="-", col=rgb("#3b2b55"))
    CY = rgb("#53e2ff")

    def skin(P, N, q):
        d = (P - c) @ cut
        e = np.linalg.norm((P - c - cut * 0.13) / V(0.27, 0.25, 0.3), axis=1)
        rim = ss(0.1, 0.118, d) * ss(1.45, 1.0, e)
        q = mossed(0.7)(P, N, q)
        q = mix(q, rgb("#d9d0e6"), rim * (0.5 + 0.5 * np.sin(e * 60)) * 0.9)
        return mix(q, rgb("#2a1746"), ss(1.03, 0.97, e) * ss(0.13, 0.1, d))
    rock = S.body("rock", s, mat("stone"), 0.0065, 26000, skin, uv=3)
    cr = []
    for k in range(80):
        u = nrm(V(*g.normal(0, 1, 3)))
        if u @ cut > 0.25:
            u = nrm(u - cut * (u @ cut) * 1.8)
        p = c + cut * 0.13 + u * V(0.27, 0.25, 0.3) * 0.99
        if (p - c) @ cut > 0.1:
            continue
        d = nrm(-u * 1.0 + cut * 0.55 + g.normal(0, 0.16, 3))
        f = 0.5 + 0.5 * math.sin(p[0] * 7 + p[2] * 5)
        L = g.uniform(0.07, 0.17) * (1.25 if k % 9 == 0 else 1)
        cr.append((p, d, L, L * g.uniform(0.15, 0.22), lerp(VIOLET, rgb("#1b6dff"), f) * 0.16, lerp(rgb("#c79bff"), CY, f) * 0.62))
    out = [(c + V(x, -0.24, 0) + V(0, 0, z), (x * 3, -1, 0.9), l, l * 0.2, VIOLET * 0.2, lerp(rgb("#c79bff"), CY, 0.5 + x)) for x, z, l in ((-0.22, -0.3, 0.1), (0.24, -0.31, 0.12), (0.31, 0.0, 0.07))]
    dust = [(c + cut * g.uniform(0.02, 0.3) + V(*g.normal(0, 0.1, 3)), g.uniform(0.003, 0.007), lerp(CY, rgb("#e2ccff"), g.random())) for _ in range(18)]
    cradle = Sdf()
    for sy in (-1, 1):
        for sx in (-1, 1):
            cradle.chain([(sx * 0.33, sy * 0.21, 0.0), (sx * 0.27, sy * 0.19, 0.12), (sx * 0.3, sy * 0.2, 0.33)], [0.034, 0.03, 0.021], k=0.01, col=A.WOOD)
        cradle.cone((-0.36, sy * 0.2, 0.1), (0.36, sy * 0.2, 0.1), 0.027, k=0.01, col=A.WOOD_L)
    for sx in (-1, 1):
        cradle.cone((sx * 0.25, -0.26, 0.14), (sx * 0.25, 0.26, 0.14), 0.025, k=0.01, col=A.WOOD_L)
    return [rock, crystal("crystals", cr), crystal("shards", out), orbs("dust", dust, 6), S.body("cradle", GA.gnarl(cradle, 0.006, 26), mat("wood"), 0.0055, 9000, wear(0.5, 14), uv=4)]


@wonder("owl_of_the_hunt", 10000)
def owl_of_the_hunt():
    """An owl of light on a hunter's perch. It has seen where everything went."""
    g = np.random.default_rng(3)
    s = Sdf().cone((0, 0, 0.02), (0, 0, 0.1), 0.11, 0.07, k=0.04, col=ANCIENT_L)
    roots(s, 5, 0.07, 0.1, 0.28, 0.036, seed=4)
    s.chain([(0, 0, 0.08), (0.02, 0.01, 0.35), (-0.015, 0, 0.62), (0, 0, 0.88)], [0.045, 0.036, 0.033, 0.04], k=0.02, col=ANCIENT_L)
    s.chain([(-0.36, 0.01, 0.98), (-0.2, 0, 0.93), (0, 0, 0.9), (0.2, 0, 0.92), (0.34, -0.01, 0.99)], [0.01, 0.026, 0.034, 0.027, 0.008], k=0.02, col=ANCIENT_L)
    s.chain([(0.2, 0, 0.92), (0.28, -0.05, 0.89), (0.33, -0.09, 0.91)], [0.016, 0.01, 0.002], k=0.012, col=ANCIENT_L)
    A.lash(s, (0, 0, 0.8), (0, 0, 0.86), 0.044, A.FIBRE, 0.012, 0.005)
    W1, W0 = rgb("#ffd890"), rgb("#ff9a2e")
    b = Sdf()
    b.ell((0, 0.01, 1.12), (0.115, 0.105, 0.165), rot(x=8), k=0.05, col=W0)
    b.ell((0, -0.015, 1.32), (0.105, 0.095, 0.092), k=0.05, col=W0)
    b.ell((0, 0.075, 0.97), (0.055, 0.03, 0.09), rot(x=-18), k=0.03, col=W0)
    b.cone((0.05, -0.015, 1.385), (0.09, -0.02, 1.47), 0.026, 0.003, k=0.02, sym=True, col=W0)
    body = spirit("owl", b, W0, 0.0065, 2600, lambda P: 0.75 + 0 * P[:, 0])
    fe = []
    fd = lambda a, d, f, L, w, c0, c1, bend=(0, 0, 0): fe.append(([V(*a), V(*a) + nrm(V(*d)) * L * 0.5 + V(*bend) * 0.4, V(*a) + nrm(V(*d)) * L * 0.85 + V(*bend) * 0.8, V(*a) + nrm(V(*d)) * L + V(*bend)], np.array([w * 0.5, w, w * 0.8, 0.001]), f, c0, c1, 0.001))  # noqa: E731
    for sx in (-1, 1):  # folded wings
        for r, (n, y0, z0, L) in enumerate(((7, 0.03, 1.2, 0.3), (6, 0.0, 1.22, 0.21), (5, -0.03, 1.23, 0.13))):
            for k in range(n):
                f = k / (n - 1)
                fd((sx * (0.098 + 0.006 * r), y0 - 0.05 + 0.085 * f, z0 + 0.02 * math.sin(f * 3)), (sx * 0.06, 0.12 + 0.28 * f, -1), (sx, -0.25 + 0.6 * f, 0.2), L * (1 - 0.18 * f), 0.021, W0 * 0.55, W1, (0, 0.012, 0))
    for r in range(6):  # breast, scale over scale
        z = 1.225 - 0.042 * r
        for k in range(7):
            a = (k - 3 + 0.5 * (r % 2)) * 0.34
            p = S.hit(b, (0, 0.01, z), (math.sin(a), -math.cos(a), 0), 0.3)
            fd(p + V(0, 0, 0.012), (math.sin(a) * 0.35, -0.35 * math.cos(a), -1), (math.sin(a), -math.cos(a), 0.2), 0.06, 0.0165, W0 * 0.8, W1)
    for k in range(-3, 4):
        fd((0.012 * k, 0.1, 0.98), (0.13 * k, 0.32, -1), (0, 1, 0.3), 0.24 - 0.012 * abs(k), 0.021, W0 * 0.55, W1)
    for sx in (-1, 1):  # the face: two dishes of small feathers
        for k in range(15):
            a = TAU * k / 15
            o = V(sx * 0.046, -0.104, 1.327)
            fd(o + V(math.cos(a) * 0.022, 0, math.sin(a) * 0.022), (math.cos(a), 0.22, math.sin(a)), (0, -1, 0), 0.037, 0.0085, W1 * 0.8, W0)
        for k in range(3):
            fd((sx * (0.052 + 0.01 * k), -0.03, 1.39), (sx * (0.45 + 0.1 * k), 0.05, 1), (0, -1, 0.2), 0.105 - 0.02 * k, 0.012, W0 * 0.6, W1)
    ob = leaves("bloom_feathers", fe, "glow_soft")
    eye = [((sx * 0.046, -0.112, 1.327), 0.02, rgb("#ff7a1e")) for sx in (-1, 1)]
    pup = S.eyes("pupils", [((sx * 0.046, -0.1255, 1.327), 0.0092, rgb("#050302")) for sx in (-1, 1)], mat("horn"), 8)
    bk = S.spikes("beak", [(tup([(0, -0.1, 1.312), (0, -0.135, 1.297), (0, -0.13, 1.262)]), [0.015, 0.012, 0.001], rgb("#3a2a1a"), rgb("#14100c"))] + [(tup([(sx * 0.05 + 0.017 * k, -0.02, 0.96), (sx * 0.05 + 0.02 * k, -0.045, 0.952), (sx * 0.05 + 0.02 * k, -0.05, 0.915)]), [0.011, 0.0105, 0.001], rgb("#ffb45a"), rgb("#14100c")) for sx in (-1, 1) for k in (-1, 0, 1)], mat("horn"), 7, 4)
    q = Sdf().cone((-0.17, -0.055, 0.52), (-0.14, -0.05, 0.83), 0.04, 0.052, k=0.01, col=A.LE_L)  # a quiver hangs on the perch
    q.ell((-0.14, -0.05, 0.87), (0.045, 0.045, 0.045), k=0.006, mode="-", col=A.LE_D)
    A.lash(q, (-0.166, -0.054, 0.56), (-0.163, -0.054, 0.6), 0.0435, A.FIBRE, 0.012, 0.004)
    A.lash(q, (-0.148, -0.051, 0.75), (-0.145, -0.051, 0.79), 0.0515, A.FIBRE, 0.012, 0.004)
    ar = [(tup([(-0.16 + 0.016 * math.cos(k * 2.4), -0.05 + 0.016 * math.sin(k * 2.4), 0.7), (-0.135 + 0.032 * math.cos(k * 2.4), -0.048 + 0.03 * math.sin(k * 2.4), 0.93 + 0.012 * k)]), [0.0045, 0.0045], A.WOOD_L, A.WOOD_L) for k in range(5)]
    fl = [small_leaf(V(*a[0][1]) - V(0, 0, 0.055), (math.cos(j * 2.1) * 0.28, math.sin(j * 2.1) * 0.28, 1), (math.sin(j * 2.1), -math.cos(j * 2.1), 0), 0.06, 0.012, W0 * 0.8, W1) for a in ar for j in range(3)]
    strap = S.spikes("strap", [(tup([(-0.19, -0.05, 0.8), (-0.21, -0.02, 0.9), (-0.2, 0.0, 0.965), (-0.17, -0.02, 0.9), (-0.1, -0.06, 0.8)]), [0.007] * 5, A.LE, A.LE)], mat("leather"), 6, 4)
    return [wood("perch", s, 0.7, 0.0055, 20000), body, ob, orbs("eyes", eye, 12), pup, bk, S.body("quiver", q, mat("leather"), 0.0042, 7000, wear(0.5, 20), uv=6), S.spikes("arrows", ar, mat("wood"), 5, 2), leaves("bloom_fletching", fl, "glow_soft"), strap]


@wonder("heart_tree", 13000)
def heart_tree():
    """A little tree with the wood's own heart in it. Put it by the bed and sleep well."""
    g, s = np.random.default_rng(21), Sdf()
    s.ell((0, 0, 0.03), (0.33, 0.3, 0.1), k=0.05, col=rgb("#3a3524"))
    s.clip(lambda P: -P[..., 2], k=0.01)
    t = Sdf()
    trunk = [(0, 0, 0.08), (0.05, 0.02, 0.24), (0.01, 0.03, 0.42), (-0.06, 0.01, 0.58), (-0.03, 0.0, 0.72)]
    for k in range(5):
        a = TAU * k / 5
        t.chain([(p[0] + math.cos(a + p[2] * 4) * r, p[1] + math.sin(a + p[2] * 4) * r, p[2]) for p, r in zip(trunk, (0.075, 0.055, 0.052, 0.038, 0.02))], [0.05, 0.043, 0.04, 0.035, 0.028], k=0.02, col=ANCIENT_L)
    roots(t, 8, 0.07, 0.15, 0.31, 0.034, seed=6)
    ends, tops = [], []
    for k, (a, R, z, z0) in enumerate(((0.3, 0.36, 0.9, 0.5), (1.5, 0.26, 1.02, 0.62), (2.7, 0.38, 0.95, 0.55), (3.7, 0.4, 0.84, 0.48), (4.8, 0.33, 1.0, 0.6), (5.6, 0.36, 1.06, 0.66), (2.1, 0.12, 1.2, 0.68), (5.0, 0.1, 1.24, 0.7))):
        i = np.interp(z0, [p[2] for p in trunk], range(5))
        f = lerp(V(*trunk[int(i)]), V(*trunk[min(int(i) + 1, 4)]), i % 1)
        e = V(math.cos(a) * R, math.sin(a) * R * 0.85, z)
        m = [f, f * 0.55 + e * 0.45 + V(0, 0, -0.03), f * 0.2 + e * 0.8 + V(0, 0, 0.0), e]
        t.chain(tup(m), [0.03, 0.021, 0.014, 0.003], k=0.018, col=ANCIENT_L)
        tops.append(m)
        ends += [e, lerp(m[2], e, 0.3), lerp(m[1], m[2], 0.7) + V(0, 0, 0.04)]
        for j in (-1, 1):
            b = m[2] + V(-math.sin(a) * j * 0.13, math.cos(a) * j * 0.12, 0.07)
            t.chain(tup([m[1], lerp(m[1], b, 0.6) - V(0, 0, 0.01), b]), [0.014, 0.01, 0.002], k=0.012, col=ANCIENT_L)
            ends.append(b)
    ho = V(0.005, -0.06, 0.36)
    t.ell(ho, (0.043, 0.07, 0.075), rot(y=-8), k=0.02, mode="-", col=ANCIENT)
    tr = wood("tree", t, 0.8, 0.0055, 34000, 0.012)
    heart = Sdf().ell(ho + V(0.013, 0.02, 0.012), (0.026, 0.026, 0.03), rot(y=24), k=0.01, col=GOLD).ell(ho + V(-0.013, 0.02, 0.012), (0.026, 0.026, 0.03), rot(y=-24), k=0.01, col=GOLD).cone(ho + V(0, 0.02, 0.0), ho + V(0, 0.02, -0.045), 0.027, 0.004, k=0.015, col=AMBER)
    vn = []
    for m in tops:
        p = S.spline(tup(m[:3]), 4)
        vn.append([q + V(0, 0, 1) * r * 0.6 + nrm(V(q[0], q[1], 0.01)) * r * -0.3 + V(0, -r * 0.7, 0) for q, r in zip(p, np.linspace(0.029, 0.013, len(p)))])
    for k in range(5):
        a = TAU * k / 5 + 0.6
        vn.append([S.hit(t, (p[0], p[1], p[2]), (math.cos(a + p[2] * 4), math.sin(a + p[2] * 4), 0), 0.15) for p in S.spline(trunk, 5)[2:19]])
    lf, lit = [], []
    LG, YG = rgb("#e9ff7a"), rgb("#9be84a")
    for e in ends:
        for _ in range(11):
            q = e + g.normal(0, 1, 3) * V(0.062, 0.058, 0.04)
            d = nrm(q - V(0, 0, 0.75) + g.normal(0, 0.15, 3))
            it = small_leaf(q, d + V(0, 0, -0.15), g.normal(0, 1, 3) * 0.5 + V(0, -0.3, 1.2), g.uniform(0.06, 0.095), g.uniform(0.018, 0.027), LEAF_D, LEAF)
            if g.random() < 0.55:
                lit.append(it[:3] + (YG * 0.45, lerp(LG, GOLD, g.random() * 0.8)))
            else:
                lf.append(it[:3] + (LEAF_D, lerp(LEAF, rgb("#b8cc5a"), g.random())))
    fall = [(V(math.cos(a) * r, math.sin(a) * r * 0.9, z), g.uniform(0.006, 0.01), GOLD) for a, r, z in zip(g.uniform(0, TAU, 14), g.uniform(0.15, 0.38, 14), g.uniform(0.2, 0.75, 14))]
    mound = S.body("mound", s.disp(lambda P: (fbm(P, 14, 3) - 0.5) * 0.03), mat("bark"), 0.007, 7000, lambda P, N, c: mix(c, MOSS, ss(0.3, 0.5, fbm(P, 9, 3)) * 0.95), uv=3)
    return [mound, tr, glow("heart", heart, 0.004, 1200), on(tr, lines("sap", vn, 0.007, GOLD, 0.0038, 12000, 0.45)), leaves("leaves", lf), leaves("bloom", lit, "glow_soft"), orbs("seeds", fall, 6), leaves("grass", grass(g, (0, 0, 0.1), 40, 0.27, (0.04, 0.09)))]


# ------------------------------------------------------------------ places

@wonder("hollow_house", 11000)
def hollow_house():
    """Somebody is at home in there."""
    g, s = np.random.default_rng(13), Sdf()
    s.chain([(0, 0, 0.0), (0, 0, 0.12), (0.01, 0, 0.35), (-0.015, 0, 0.58)], [0.3, 0.245, 0.205, 0.215], k=0.04, col=ANCIENT_L * 1.15)
    roots(s, 8, 0.2, 0.2, 0.43, 0.06, ANCIENT_L * 1.1, 3, 0.05)
    s.clip(lambda P: P[..., 2] - 0.62, k=0.02)
    s.chain([(0.17, 0.05, 0.3), (0.28, 0.06, 0.38), (0.33, 0.05, 0.5), (0.32, 0.05, 0.62)], [0.06, 0.05, 0.042, 0.045], k=0.04, col=ANCIENT_L)
    s.disp(lambda P: 0.012 * np.abs(np.sin((np.arctan2(P[..., 0], P[..., 1]) + 0.3 * fbm(P, 7, 2)) * 15)) ** 0.5)
    WIN = rgb("#ffb43c")
    lit, frames, bars = [], Sdf(), []

    def window(p, d, r, name):
        """A round lit window with its frame and cross, on the bark from p along d."""
        q = S.hit(s, p, d, 0.4)
        n = nrm(V(*d))
        M_ = frame(n)
        pos = lambda T, Q: q + n * 0.004 + ((np.sin(Q * math.pi) * T * r)[..., None] * M_[:, 0] + (np.cos(Q * math.pi) * T * r)[..., None] * M_[:, 1])  # noqa: E731
        lit.append(sheet(name, pos, lambda T, Q: lerp(PALE * 0.8, WIN * 0.45, T[..., None]), 6, 25, "glow", 0.003))
        frames.chain(tup([q + n * 0.006 + (M_[:, 0] * math.cos(a) + M_[:, 1] * math.sin(a)) * r * 1.05 for a in np.linspace(0, TAU, 19)]), [r * 0.16] * 19, n=1, k=0.003, col=A.WOOD_L)
        for e in (M_[:, 0], M_[:, 1]):
            frames.cone(tuple(q + n * 0.009 - e * r), tuple(q + n * 0.009 + e * r), r * 0.07, k=0.002, col=A.WOOD_L)
        return q, n
    window((0.0, 0, 0.45), (-0.55, -1, 0.05), 0.05, "win_a")
    window((0.0, 0, 0.42), (0.75, -0.9, 0.0), 0.043, "win_b")
    window((0.3, 0.05, 0.52), (0.35, -1, 0.0), 0.026, "win_c")
    window((0.0, 0, 0.36), (-1, 0.25, 0), 0.045, "win_d")
    window((0.0, 0, 0.4), (0.1, 1, 0), 0.05, "win_e")
    front = lambda x, z: S.hit(s, (x, 0, z), (0, -1, 0), 0.6)  # noqa: E731
    dc = front(0.03, 0.18)
    y = dc[1]
    dr = Sdf()  # the door: a round-topped plank door, a little open, light through the gap
    dr.fn(lambda P: np.maximum(np.maximum(np.where(P[..., 2] > 0.2, np.hypot(P[..., 0] - 0.03, P[..., 2] - 0.2), np.abs(P[..., 0] - 0.03)) - 0.072, 0.075 - P[..., 2]), np.abs(P[..., 1] - y + 0.008) - 0.014 + 0.004 * (np.abs(np.sin((P[..., 0] - 0.03) * 105)) < 0.16)), (-0.06, y - 0.05, 0.06), (0.12, y + 0.04, 0.29), k=0.002, col=rgb("#3f6a4c"))
    dr.ell((0.075, y - 0.026, 0.175), 0.0085, k=0.002, col=BRASS)
    arch = [(0.03 + sx * 0.081, 0.07) for sx in (-1,)] + [(0.03 - 0.081 * math.cos(a), 0.2 + 0.081 * math.sin(a)) for a in np.linspace(0, math.pi, 11)] + [(0.111, 0.07)]
    frames.chain([(x, y - 0.012, z) for x, z in arch], [0.013] * len(arch), n=1, k=0.004, col=A.WOOD_L)
    seam = lines("seam", [[(x, y - 0.012, z) for x, z in [(0.03 + (x - 0.03) * 0.925, 0.2 + (z - 0.2) * 0.925 if z > 0.1 else 0.078) for x, z in arch]]], 0.0042, WIN, 0.003, 1200, 0.0, n=1)
    for k in range(3):
        frames.box((0.03, y - 0.05 - 0.045 * k, 0.058 - 0.021 * k), (0.085 + 0.012 * k, 0.03, 0.013), round=0.006, k=0.003, col=STONE * 0.9)
    cap, dots = Sdf(), []
    RED, CREAM = rgb("#7e2a1e"), rgb("#d9c9a8")
    for c, r, h, tilt in ((V(-0.01, 0, 0.6), 0.37, 0.24, 4), (V(0.33, 0.05, 0.62), 0.12, 0.09, -10)):
        one = Sdf().ell(c, (r, r, h), rot(y=tilt), k=0.01, col=RED).ell(c - V(0, 0, h * 0.42), (r * 0.95, r * 0.95, h * 0.45), rot(y=tilt), k=0.02, mode="-", col=CREAM)
        one.clip(lambda P, c=c, h=h: c[2] - h * 0.18 + 0.008 * np.sin(np.arctan2(P[..., 0] - c[0], P[..., 1]) * 7) - P[..., 2], k=0.015)
        cap.ops += [("+", one.eval, np.array(c - V(r, r, h) * 1.03, np.float32), np.array(c + V(r, r, h) * 1.03, np.float32), 0.004, RED)]
        for k in range(17 if r > 0.2 else 7):
            a, u = k * 2.4, math.sqrt((k + 0.4) / (17.5 if r > 0.2 else 7.5)) * 0.93
            q = S.hit(one, c + V(math.cos(a) * u * r, math.sin(a) * u * r, 0), (0, 0, 1), 0.5)
            dots.append((q, r * g.uniform(0.05, 0.1), one.normal(q[None])[0]))
    roof = S.body("roof", cap, mat("skin"), 0.0055, 18000, lambda P, N, q: mix(mix(np.broadcast_to(RED, q.shape).copy(), rgb("#c2542e"), ss(0.4, 0.7, fbm(P, 9, 3)) * 0.6), CREAM, ss(-0.15, -0.5, N[:, 2])), uv=4)
    sp = Sdf()
    for q, r, n in dots:
        sp.ell(q, (r, r, r * 0.4), frame(n), k=0.002, col=PALE * 0.42)
    ch = Sdf().cone((-0.13, 0.12, 0.72), (-0.135, 0.125, 0.9), 0.035, 0.03, k=0.01, col=STONE).ell((-0.135, 0.125, 0.925), (0.02, 0.02, 0.03), k=0.004, mode="-", col=STONE_D)
    smoke = Sdf()
    q, r = flame((-0.135, 0.125, 0.92), (0.15, 0, 1), 0.34, 0.034, 4, 0.0, 9)
    smoke.chain([(p[0] + 0.03 * math.sin(i * 1.1), p[1], p[2]) for i, p in enumerate(q)], r, n=3, k=0.02, col=PALE)
    lan = V(-0.075, y - 0.1, 0.27)  # a lantern by the door
    frames.chain(tup([front(-0.09, 0.3) + V(0, 0.01, 0), lan + V(-0.005, 0.03, 0.055), lan + V(0, 0, 0.045)]), [0.009, 0.007, 0.004], k=0.004, col=ANCIENT_L)
    frames.ell(lan + V(0, 0, 0.026), (0.02, 0.02, 0.008), k=0.004, col=A.IRON).ell(lan - V(0, 0, 0.026), (0.018, 0.018, 0.006), k=0.004, col=A.IRON)
    lf = grass(g, (-0.27, -0.2, 0.0), 24, 0.1) + grass(g, (0.26, -0.22, 0.0), 24, 0.1) + [leaf((math.cos(a) * 0.32, math.sin(a) * 0.32, 0.02), (math.cos(a), math.sin(a), 1), (0, 0, 1), 0.12, 0.02, LEAF_D, LEAF, (0, 0, -0.03)) for a in g.uniform(0.2, 2.9, 9)]
    tiny = Sdf()
    for p, l, r in (((-0.3, -0.15, 0.0), 0.09, 0.034), ((-0.25, -0.24, 0.0), 0.06, 0.024), ((0.3, -0.2, 0.0), 0.075, 0.03)):
        tiny.cone(p, (p[0], p[1], l), r * 0.2, k=0.003, col=CREAM * 0.3).ell((p[0], p[1], l), (r, r, r * 0.7), k=0.003, col=WIN * 0.6)
    return [wood("stump", s, 0.75, 0.0062, 26000), S.body("frames", frames, mat("wood"), 0.0036, 14000, wear(0.4, 20), uv=6), S.body("door", dr, mat("wood"), 0.003, 6000, wear(0.5, 20), uv=6), seam, *lit, roof, on(roof, glow("spots", sp, 0.005, 5000)), S.body("chimney", ch, mat("stone"), 0.005, 2500, wear(0.4, 20), uv=5),
            spirit("smoke", smoke, rgb("#ffe2b8"), 0.007, 700, lambda P: 0.55 * ss(1.28, 0.95, P[:, 2])), orbs("lantern", [(lan, 0.02, GOLD)], 8), leaves("leaves", lf), glow("tiny_caps", tiny, 0.004, 1500)]


@wonder("star_stones")
def star_stones():
    """Six stones no higher than a knee, and the same star above them."""
    g, s = np.random.default_rng(17), Sdf()
    s.fn(lambda P: np.maximum(np.hypot(P[..., 0], P[..., 1]) - 0.44 - 0.02 * np.sin(np.arctan2(P[..., 0], P[..., 1]) * 6), np.abs(P[..., 2] - 0.055) - 0.055), (-0.47, -0.47, 0), (0.47, 0.47, 0.12), k=0.02, col=STONE * 0.8)
    s.fn(lambda P: np.maximum(np.hypot(P[..., 0], P[..., 1]) - 0.2, np.abs(P[..., 2] - 0.125) - 0.025), (-0.21, -0.21, 0.09), (0.21, 0.21, 0.16), k=0.012, col=STONE * 0.9)
    ru, foot = Sdf(), Sdf()
    st = []
    for k in range(6):
        a = TAU * k / 6 + math.pi / 6
        h, w = 0.4 + 0.1 * g.random() + (0.09 if k in (0, 1, 2) else -0.05), 0.075 + 0.015 * g.random()
        o = Sdf().box((0, 0, h / 2), (w, 0.045, h / 2), rot(y=g.uniform(-5, 5)), round=0.025, k=0.01, col=STONE)
        R_, at = rot(z=math.degrees(a) + 90), V(math.cos(a) * 0.345, math.sin(a) * 0.345, 0.09)
        f = lambda P, o=o, R_=R_, at=at: o.eval((P - at) @ R_)  # noqa: E731
        s.fn(f, at - V(0.13, 0.13, 0), at + V(0.13, 0.13, h + 0.05), k=0.012, col=lerp(STONE, rgb("#8d8f86"), g.random()))
        st.append((a, at, R_, h))
    body = stone("stones", s, 1.0, 0.006, 32000, 0.022, 13)
    for k, (a, at, R_, h) in enumerate(st):
        for z in (0.5, 0.78):
            for sy in (-1, 1):  # signs on both faces
                n = R_ @ V(0, sy, 0)
                p = S.hit(s, at + V(0, 0, h * z), n, 0.2)
                runes(ru, [p], 0.034, seed=k * 4 + int(z * 10) + sy, rad=0.0055, col=MOONB, spread=tuple(R_ @ V(0.8, 0, 0)))
    rg = [[V(math.cos(t) * r, math.sin(t) * r, z) for t in np.linspace(0, TAU, 49)] for r, z in ((0.17, 0.151), (0.115, 0.151))]
    star = [V(math.cos(t) * 0.113, math.sin(t) * 0.113, 0.151) for t in np.arange(6) * TAU * 2.0 / 6 + 0.3]
    rg += [[star[0], star[1], star[2], star[0]], [-star[0] * V(1, 1, -1), -star[1] * V(1, 1, -1), -star[2] * V(1, 1, -1), -star[0] * V(1, 1, -1)]]
    c = V(0, 0, 0.86)
    BL = rgb("#9cc6ff")
    cr = [(c, d, L, 0.038, MOONB * 0.35, BL) for d, L in (((0, 0, 1), 0.19), ((0, 0, -1), 0.15))] + [(c, (math.cos(a), math.sin(a), 0.12), 0.11, 0.021, MOONB * 0.35, BL) for a in np.arange(6) * TAU / 6 + math.pi / 6]
    band = [c + V(math.cos(t) * 0.3, math.sin(t) * 0.3, 0.03 * math.sin(2 * t)) for t in np.linspace(0, TAU, 61)]
    beam = lathe("beam", [(0.15, 0.155), (0.1, 0.35), (0.055, 0.6), (0.02, 0.76)], MOONB, nt=20, ns=25, fade=lambda T, Q: 0.7 * (1 - T) + 0.12)
    chips = [(c + V(math.cos(t) * 0.3, math.sin(t) * 0.3, 0.03 * math.sin(2 * t)), (g.normal(), g.normal(), 1), 0.05, 0.017, STONE * 0.6, STONE * 1.1) for t in np.arange(9) * TAU / 9]
    return [body, on(body, glow("runes", ru, 0.0045, 9000)), on(body, lines("floor", rg, 0.0062, MOONB, 0.004, 6000, 0.0, n=1)), crystal("star", cr), S.spikes("orbit", [(tup(band), [0.003] * 61, BL, BL)], mat("glow"), 4, 1), crystal("chips", chips, "stone"), beam]


@wonder("unnamed_sword", 10000)
def unnamed_sword():
    """A soldier's sword, nobody's now; the poppies found it."""
    g, s = np.random.default_rng(30), Sdf()
    s.ell((0, 0.02, 0.06), (0.4, 0.31, 0.11), k=0.05, col=rgb("#33301f"))
    s.ell((0.0, 0.0, 0.13), (0.2, 0.15, 0.13), rot(z=20), k=0.03, col=STONE)
    s.ell((-0.2, 0.07, 0.1), (0.12, 0.1, 0.08), k=0.03, col=STONE * 0.9)
    s.clip(lambda P: -P[..., 2], k=0.01)
    R_ = rot(y=7) @ rot(z=90)
    at = V(-0.02, -0.01, 0.0)
    rk = S.body("mound", s.disp(lambda P: (fbm(P, 11, 4, 3) - 0.5) * 0.035), mat("stone"), 0.0065, 18000, lambda P, N, c: mix(mossed(0.9)(P, N, c), MOSS * 0.8, ss(0.17, 0.09, P[:, 2]) * 0.8), uv=3)
    w = lambda z: np.interp(z, [0.0, 0.2, 0.9, 1.0], [0.036, 0.04, 0.05, 0.05]) + 0.0012 * np.sin(z * 90)  # noqa: E731
    bl = turned(A.blade("blade", 0.2, 0.98, w, lambda t: 0.0095, col=A.STEEL * 0.9, vox=0.0036, tris=14000, fuller=(0.013, 0.004, 0.05, 0.95), rust=0.7, nick=0.004), R_, at)
    h = Sdf()
    h.chain([(0, -0.14, 0.965), (0, -0.07, 0.985), (0, 0, 0.99), (0, 0.07, 0.985), (0, 0.14, 0.965)], [0.018, 0.0165, 0.021, 0.0165, 0.018], k=0.01, col=A.IRON * 1.2)
    h.ell((0, 0, 1.205), (0.024, 0.034, 0.032), k=0.008, col=A.IRON * 1.2)
    hilt = turned(S.body("guard", h, mat("metal"), 0.0036, 6000, wear(0.6, 20), uv=6), R_, at)
    gr = Sdf()
    A.lash(gr, (0, 0, 1.005), (0, 0, 1.18), 0.019, A.LE, 0.014, 0.004)
    grip = turned(S.body("grip", gr, mat("leather"), 0.003, 5000, wear(0.5, 25), uv=7), R_, at)
    RED = rgb("#ff2a1c")
    ru = Sdf()
    for sx in (-1, 1):
        runes(ru, [(sx * 0.0068, 0, z) for z in np.linspace(0.36, 0.86, 6)], 0.024, seed=3 + sx, rad=0.0036, col=lerp(RED, AMBER, 0.35), spread=(0, 0.36, 0))
    signs = turned(glow("signs", ru, 0.003, 4500), R_, at)
    hc = R_ @ V(0, 0.115, 1.0) + at  # his helmet, hung on the guard
    hm = Sdf()
    H_ = Loc(hm, hc + V(0.02, -0.02, -0.13), rot(y=-24, x=10), 1.0)
    H_.ell((0, 0, 0), (0.1, 0.12, 0.115), k=0.01, col=A.IRON)
    H_.ell((0, 0, -0.02), (0.09, 0.11, 0.105), k=0.006, mode="-", col=A.WOOD_D)
    H_.box((0, 0, -0.11), (0.2, 0.2, 0.055), k=0.004, mode="-", col=A.WOOD_D)
    H_.chain([(0, -0.12, -0.04), (0, -0.13, 0.02), (0, -0.07, 0.1), (0, 0.04, 0.115), (0, 0.115, 0.03)], [0.011] * 5, k=0.006, col=A.BRASS)
    helm = S.body("helmet", hm, mat("metal"), 0.0042, 9000, lambda P, N, c: mix(wear(0.6, 16)(P, N, c), A.RUST, ss(0.52, 0.7, fbm(P, 14, 3)) * 0.8), uv=5)
    st, pt, eye, bud = [], [], [], []
    for k in range(15):
        a = k * 2.4 + 0.5
        r = 0.16 + 0.17 * math.sqrt((k + 1) / 15)
        x, y = math.cos(a) * r, math.sin(a) * r * 0.75
        f = S.hit(s, (x, y, 0.0), (0, 0, 1), 0.4)
        H1 = g.uniform(0.14, 0.34)
        q = f + V(x * 0.25, y * 0.25 - 0.02, H1)
        d = nrm(V(x * 1.2, y * 1.2 - 0.5, 0.75))
        st.append((tup([f - V(0, 0, 0.01), (f + q) / 2 + V(g.normal(0, 0.015), 0, 0), q]), [0.0045, 0.004, 0.0035], LEAF_D, LEAF))
        if k % 5 == 4:
            bud.append((q, 0.014, RED * 0.5))
            continue
        R1 = g.uniform(0.05, 0.075)
        pt += petals(q, d, R1, 4, rgb("#ff7a3c"), RED * 0.8, 0.55, 0.62) + petals(q, d, R1 * 0.85, 4, rgb("#ff9a4c"), RED, 0.9, 0.55, math.pi / 4)
        eye.append((q + d * R1 * 0.14, R1 * 0.17, rgb("#1a0f12")))
    dust = [(V(math.cos(a) * r, math.sin(a) * r * 0.7, z), g.uniform(0.004, 0.007), lerp(RED, GOLD, g.random())) for a, r, z in zip(g.uniform(0, TAU, 13), g.uniform(0.1, 0.35, 13), g.uniform(0.35, 1.0, 13))]
    return [rk, bl, hilt, grip, on(bl, signs), helm, S.spikes("stalks", st, mat("skin"), 5, 3), leaves("bloom", pt, "glow_soft"), S.eyes("hearts", eye, mat("skin"), 8), orbs("buds", bud, 8), orbs("dust", dust, 6), leaves("grass", grass(g, (0, 0, 0.12), 60, 0.34, (0.07, 0.17)))]


@wonder("bottled_wisps", 10000)
def bottled_wisps():
    """Lights from over the bog. They wanted to show you something; now they show you the room."""
    g, s = np.random.default_rng(10), Sdf()
    roots(s, 6, 0.07, 0.14, 0.3, 0.042, seed=8)
    s.chain([(0, 0, 0.05), (0.05, 0.01, 0.4), (-0.03, 0.02, 0.8), (0.02, 0.01, 1.2), (-0.02, 0, 1.52), (0.09, -0.02, 1.7), (0.23, -0.04, 1.68), (0.29, -0.05, 1.58)], [0.066, 0.05, 0.042, 0.037, 0.031, 0.025, 0.018, 0.004], k=0.02, col=ANCIENT_L)
    arms = [([(-0.02, 0.02, 0.88), (-0.16, -0.03, 1.02), (-0.34, -0.06, 1.05), (-0.42, -0.07, 1.0)], 0.024), ([(0.02, 0.01, 1.16), (0.17, -0.06, 1.27), (0.35, -0.08, 1.26), (0.43, -0.08, 1.19)], 0.022), ([(-0.015, 0, 1.42), (-0.14, 0.02, 1.54), (-0.27, 0.0, 1.55), (-0.34, -0.01, 1.48)], 0.02), ([(0.03, 0.01, 0.62), (0.13, -0.1, 0.74), (0.2, -0.17, 0.76), (0.25, -0.2, 0.72)], 0.018)]
    for p, r in arms:
        s.chain(p, [r, r * 0.8, r * 0.6, r * 0.2], k=0.02, col=ANCIENT_L)
    for p, d in (((0.05, 0.01, 0.45), (-1, -0.3, 0.5)), ((0.0, 0.02, 1.0), (0.7, 0.6, 0.8)), ((-0.02, 0, 1.5), (-0.3, 0.2, 1))):
        p, d = V(*p), nrm(V(*d))
        s.chain(tup([p, p + d * 0.08, p + d * 0.15 + V(0, 0, 0.03)]), [0.017, 0.011, 0.001], k=0.015, col=ANCIENT_L)
    cols = [LIME, VIOLET, rgb("#46d8ff"), AMBER, ROSE]
    hang = [(V(-0.39, -0.07, 1.02), 0.2, 1.0), (V(0.4, -0.08, 1.22), 0.16, 1.1), (V(-0.31, -0.005, 1.51), 0.13, 0.85), (V(0.25, -0.2, 0.735), 0.1, 0.9), (V(0.27, -0.045, 1.64), 0.09, 0.8)]
    glass, corks, ropes, cores, wisps, sparks = [], Sdf(), [], [], Sdf(), []
    for (p, l, k), col in zip(hang, cols):
        c = p - V(0, 0, l + 0.13 * k)
        pr = [(0.0, -0.1), (0.05, -0.098), (0.074, -0.07), (0.078, -0.01), (0.06, 0.05), (0.028, 0.078), (0.026, 0.115)]
        glass.append(lathe("glass", [(r * k, z * k) for r, z in pr], lerp(col, rgb("#ffffff"), 0.35), nt=13, ns=19, at=c, fade=lambda T, Q: 0.33 + 0 * T))
        corks.cone(c + V(0, 0, 0.1 * k), c + V(0, 0, 0.135 * k), 0.025 * k, 0.029 * k, k=0.003, col=A.WOOD_L)
        A.lash(corks, tuple(c + V(0, 0, 0.082 * k)), tuple(c + V(0, 0, 0.1 * k)), 0.031 * k, A.FIBRE, 0.007, 0.004)
        ropes.append((tup([p + V(0, 0, 0.012), (p + c) / 2 + V(0.006, 0, 0.05), c + V(0, 0, 0.12 * k)]), [0.0045] * 3, A.FIBRE, A.FIBRE))
        ropes.append((tup([p + V(math.cos(a) * 0.017, 0, math.sin(a) * 0.017) for a in np.linspace(0, TAU, 9)]), [0.0055] * 9, A.FIBRE, A.FIBRE))
        cores.append((c - V(0, 0, 0.035 * k), 0.023 * k, lerp(col, rgb("#ffffff"), 0.25)))
        for j in range(3):
            q, r = flame(c - V(0, 0, 0.04 * k), (0.4 * math.cos(j * 2.1), 0.4 * math.sin(j * 2.1), 1), 0.115 * k, 0.019 * k, j + int(k * 50), 0.05)
            wisps.chain(q, r, n=2, k=0.012, col=col)
        sparks += [(c + V(*g.normal(0, 0.028, 3)) * k, g.uniform(0.003, 0.0055), col) for _ in range(5)]
    moss = [small_leaf(V(*p[i]) - V(0, 0, 0.01), (g.normal(0, 0.15), g.normal(0, 0.15), -1), (g.normal(), 1, 0), g.uniform(0.06, 0.15), 0.009, LEAF_D, rgb("#8a9a5c")) for p, _ in arms for i in (1, 2) for _ in range(6)]
    return [wood("branch", s, 0.9, 0.006, 26000), S.body("corks", corks, mat("wood"), 0.0032, 5000, wear(0.4, 20), uv=6), S.spikes("ropes", ropes, mat("leather"), 5, 3), orbs("cores", cores, 10), ghost(S.body("wisps", wisps, mat("glow"), 0.0045, 3000, None, uv=3, ao=0, width=0.004)), orbs("sparks", sparks, 6), leaves("beards", moss), leaves("grass", grass(g, (0, 0, 0.04), 30, 0.2)), *glass]


@wonder("other_wood", 12000, 2048)
def other_wood():
    """A gate of thorns, and behind it the same wood, as it was before."""
    g, s = np.random.default_rng(40), Sdf()
    IN, OUT_ = 0.46, 0.6
    arch = lambda r, z0: [V(-r, 0, z0), V(-r * 1.02, 0, 0.5), V(-r * 1.0, 0, 1.0)] + [V(-r * math.cos(a), 0, 1.12 + r * 1.25 * math.sin(a)) for a in np.linspace(0.12, math.pi - 0.12, 8)] + [V(r * 1.0, 0, 1.0), V(r * 1.02, 0, 0.5), V(r, 0, z0)]  # noqa: E731
    lit = []
    for k in range(4):
        base = S.spline(tup(arch(0.53, 0.0)), 5)
        n = len(base)
        pts = []
        for i, p in enumerate(base):
            u = i / (n - 1)
            a = u * 13 + k * TAU / 4
            out = nrm(V(p[0], 0, max(p[2] - 0.95, 0.0) * 0.8 + 1e-3))
            pts.append(p + out * math.cos(a) * 0.045 + V(0, 1, 0) * math.sin(a) * 0.05)
        rr = [lerp(0.058, 0.036, math.sin(math.pi * i / (n - 1))) for i in range(n)]
        s.chain(tup(pts), rr, n=1, k=0.018, col=lerp(rgb("#2b2522"), ANCIENT, k / 3))
        if k % 2 == 0:
            lit.append([p + V(0, -r * 0.92, 0) for p, r in zip(pts, rr)][2:-2])
        for i in range(3, n - 3, 4):
            p = pts[i]
            d = nrm(V(p[0], 0, max(p[2] - 0.95, 0) * 0.9 + 0.12) + V(g.normal(0, 0.25), g.normal(0, 0.45), g.normal(0, 0.25)))
            L = g.uniform(0.08, 0.17)
            s.chain(tup([p, p + d * L * 0.55, p + d * L + V(0, 0, 0.03)]), [0.022, 0.013, 0.001], k=0.018, col=rgb("#2b2522"))
    for sx in (-1, 1):
        for a in (-0.9, 0.1, 1.0, 2.3):
            s.chain([(sx * 0.53, 0, 0.13), (sx * (0.53 + 0.12 * math.cos(a)), 0.12 * math.sin(a), 0.045), (sx * (0.53 + 0.21 * math.cos(a)), 0.22 * math.sin(a), 0.004)], [0.05, 0.034, 0.005], k=0.03, col=rgb("#2b2522"))
    thorns = wood("thorns", s, 0.45, 0.0085, 36000, 0.018)
    TOPZ, W = 1.12 + 0.53 * 1.25, 0.53
    GR, VI, HZ = rgb("#1d7a55"), rgb("#2a1466"), rgb("#c8ffb0")
    trees = [(g.uniform(-0.5, 0.5), g.uniform(0.012, 0.03), g.uniform(-0.05, 0.05), 0) for _ in range(9)] + [(-0.36, 0.045, 0.06, 1), (0.31, 0.055, -0.05, 1), (0.05, 0.026, 0.03, 1)]

    def view(T, Q):
        """The other wood, painted: a light between far trees, a path to it, near trunks dark before it."""
        x, z = Q * W, T * TOPZ
        P = np.stack([x, 0 * x, z], -1)
        gl = np.exp(-((x - 0.05) / 0.2) ** 2 - ((z - 0.62) / 0.28) ** 2)
        c = lerp(GR * 0.3, VI * 0.55, ss(0.5, 1.5, z)[..., None])
        c = c + (HZ * 0.62)[None, None] * gl[..., None] + (rgb("#6fffc0") * 0.12)[None, None] * (fbm(P, 4.5, 4, 2) * ss(1.5, 0.5, z))[..., None]
        for tx, tw, lean, near in trees:
            cx = tx + lean * z + 0.012 * np.sin(z * 9 + tx * 20)
            w = tw * (1 + 0.8 * np.exp(-(z - 0.36 + 0.2 * near) / 0.09)) * (1 - 0.25 * z)
            m = ss(w, w * 0.72, np.abs(x - cx)) * (z > (0.42 if not near else 0.16) - 0.4 * tw)
            for bz, bs in ((0.95 + tx, 1), (1.2 - tx * 0.5, -1), (1.38, 1)):
                u = (x - cx) * bs
                m = np.maximum(m, ss(tw * 0.42, tw * 0.2, np.abs(z - bz - u * 0.8 - 0.1 * np.sin(u * 14))) * (u > 0) * (u < 0.24))
            c = lerp(c, (VI * 0.05 + GR * 0.06) * (1 if near else 2.6), (m * (0.97 if near else 0.75))[..., None])
        path = ss(0.05 + (0.42 - z) * 0.45, 0.02 + (0.42 - z) * 0.3, np.abs(x - 0.05 - 0.05 * np.sin(z * 12))) * (z < 0.42)
        ground = ss(0.45, 0.4, z + 0.03 * fbm(P, 14, 3))
        c = lerp(c, GR * 0.13 + HZ * 0.03, (ground * 0.8)[..., None])
        c = lerp(c, HZ * 0.36, (path * (0.35 + 0.65 * z / 0.42))[..., None])
        for sx, sz in stars:
            c = c + rgb("#e8ffd0") * np.exp(-((x - sx) ** 2 + (z - sz) ** 2) / 0.00006)[..., None]
        return np.clip(c, 0, 1)
    stars = [(g.uniform(-0.42, 0.42), g.uniform(0.35, 1.6)) for _ in range(46)]

    def inside(T, Q):
        x, z = Q * W, T * TOPZ
        top = np.where(z > 1.12, np.sqrt(np.clip(1 - ((z - 1.12) / (0.53 * 1.25)) ** 2, 0, 1)), 1.0)
        return np.abs(x) < 0.53 * top
    pane = sheet("pane", lambda T, Q: np.stack([Q * W, 0.03 + 0 * T, T * TOPZ], -1), view, 230, 136, "glow", 0.004, inside)
    veil = sheet("veil", lambda T, Q: np.stack([Q * W * 0.99, -0.02 + 0.02 * np.sin(T * 9 + Q * 5), 0.02 + T * TOPZ * 0.98], -1), lambda T, Q: lerp(rgb("#8dffce"), rgb("#a67cff"), T[..., None]), 24, 16, "ghost", 0.0006, inside, fade=lambda T, Q: 0.16 + 0.16 * ss(0.4, 0.0, T))
    ru = [(V(math.cos(a) * r, -0.12 - 0.12 * g.random(), z), g.uniform(0.004, 0.009), lerp(TOXIC, rgb("#c7a4ff"), g.random())) for a, r, z in zip(g.uniform(0, TAU, 18), g.uniform(0.1, 0.5, 18), g.uniform(0.1, 1.6, 18))]
    fl = []
    for sx, z, r in ((-1, 1.32, 0.075), (-1, 0.62, 0.06), (1, 1.48, 0.07), (1, 0.4, 0.065), (1, 0.95, 0.05), (-1, 0.18, 0.055)):  # what blooms on thorns
        q = S.hit(s, (sx * 0.53 * (1 if z < 1.15 else math.sqrt(1 - ((z - 1.12) / 0.7) ** 2)), 0, z), (sx * 0.25, -1, 0.1), 0.2)
        fl += petals(q, (sx * 0.4, -1, 0.35), r, 6, rgb("#b46cff"), rgb("#f0dcff"), 0.6, 0.36)
    return [thorns, pane, on(thorns, lines("veins", lit, 0.0085, lerp(TOXIC, GREEN, 0.4), 0.0052, 9000, 0.0, n=1)), veil, orbs("motes", ru, 6), leaves("bloom", fl, "glow_soft"), leaves("grass", grass(g, (-0.5, -0.1, 0.0), 24, 0.16) + grass(g, (0.5, -0.1, 0.0), 24, 0.16))]


# ------------------------------------------------------------------ making


def preview(p, out):
    """The unbaked parts, from in front and a little aside."""
    from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts = [x for x in p["fn"]()]
    g = bpy.data.materials.get("ghost")
    if g:
        g.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.35
    sc = bpy.context.scene
    sc.render.engine, sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", "CPU", 20, True
    sc.render.resolution_x, sc.render.resolution_y = 520, 620
    sc.view_settings.view_transform = "AgX"
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.06, 0.07, 1)
    P = np.concatenate([S.verts(o) for o in parts])
    lo, hi = P.min(0), P.max(0)
    print("SIZE", p["id"], np.round(hi - lo, 2), "low", round(float(lo[2]), 3), {o.name: K.G.tris(o) for o in parts})
    c, r = Vector((lo + hi) / 2), float(np.linalg.norm(hi - lo))
    for d, e in (((2, -3, 3), 90), ((-3, 1, 2), 60)):
        l = bpy.data.lights.new("l", "AREA")
        l.energy, l.size = e, 2
        o = bpy.data.objects.new("l", l)
        sc.collection.objects.link(o)
        o.location = c + Vector(d)
        o.rotation_euler = (-Vector(d)).to_track_quat("-Z", "Y").to_euler()
    cam = bpy.data.cameras.new("c")
    cam.lens = 60
    co = bpy.data.objects.new("c", cam)
    sc.collection.objects.link(co)
    sc.camera = co
    d = Vector((0.35, -1, 0.28)).normalized()
    co.location, co.rotation_euler = c + d * r * 1.75, d.to_track_quat("Z", "Y").to_euler()
    sc.render.filepath = os.path.join(out, p["id"] + ".png")
    bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    get = lambda k, d=None: next((a[len(k) + 1:] for a in argv if a.startswith(k + "=")), d)  # noqa: E731
    only = get("only").split(",") if get("only") else None
    M.keep_leaves()
    os.makedirs(os.path.join(OUT, "textures"), exist_ok=True)
    failed = []
    for id_, p in WONDERS.items():
        if only and id_ not in only and p["id"] not in only:
            continue
        try:
            preview(p, get("preview")) if get("preview") else K.make(p, OUT)
        except Exception:  # one bad piece must not stop the rest
            import traceback
            traceback.print_exc()
            failed.append(id_)
    print("WONDERS done, failed:", failed, flush=True)


if __name__ == "__main__":
    main()

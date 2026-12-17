"""The druid's clothes in four tiers of five pieces (Content Bible v2, chapter 6), on the hero's bones
(Blender, headless). One line: hood, open robe, sash, shoulders, roots - undyed wool first, living bark at the end.

Run:
  Blender -b --factory-startup --python tools/blender/druid_sets.py -- [only=druid_armor] [look=/dir]
    -> assets/source_models/armor/<set>.gltf + textures/ (about 10 min a set);  look = check pictures only
"""
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arms3d as A  # noqa: E402
import armor3d as D  # noqa: E402
import gear_magic as M  # noqa: E402
import hero_sculpt as HS  # noqa: E402
import sculpt as S  # noqa: E402
from armor3d import BARK, BARK_L, FIBRE, LE, LE_D, LE_L, ROOT, SILK, dyed, floor_cut, forearm, joints, muddy, neck_hole, on_front, shell, shin, shoe, skirted, skull, sleeves, soil, trousers  # noqa: E402
from arms3d import BONE, LEAF, LEAF_D, RUNE, RUNE_L, crystal, frame, lash, leaf, lenses  # noqa: E402
from creatures import angle, band, folds, hand, mat, mix, rag  # noqa: E402
from gear_magic import ANCIENT, ANCIENT_L, PETAL, PRIMAL_L, glowing, mooncap, petals  # noqa: E402
from sculpt import Sdf, V, fbm, lerp, noise, nrm, rgb, smoothstep as ss  # noqa: E402

h = HS.h
WOOL, WOOL_D = rgb("#665a45"), rgb("#403627")
FERN, FERN_D = rgb("#4c4e35"), rgb("#2d2f20")
PINE, PINE_D = rgb("#23352a"), rgb("#111b15")
GOLDEN = rgb("#c2a640")


# ------------------------------------------------------------------ shared parts

def on(host, light):
    """Bakes `light` into the surface of `host` instead of giving it triangles of its own."""
    light["on"] = host.name
    return light


def rough(s, f=60, a=0.004):
    return s.disp(lambda P: (fbm(P, f, 3) - 0.5) * a)


def mossed(amount=0.5, f=24):
    return dyed(D.MOSS_L, f, amount)


def hood(col, dark, trim, trim_dark, peak=1.0, trim_w=0.0085, hem_wave=0.016, trim_mat="cloth"):
    """Cloth hood with a border; returns its parts, the field it lies on and a ring of points round the brow."""
    o = skull(0.031, col)
    o.ell(h + V(0, -0.03, 0.02), (0.108, 0.118, 0.118), k=0.05, col=col)
    o.cone(h + V(0, 0.09, 0.09), h + V(0, 0.09 + 0.095 * peak, 0.09 - 0.055 * peak), 0.066, 0.016, k=0.06, col=col)
    o.chain([tuple(h + V(0, 0.03, -0.07)), (0, 0.03, 1.52), (0, 0.022, 1.44)], [0.114, 0.146, 0.192], k=0.05, col=col)
    s = Sdf()
    s.ops += list(o.ops)
    i = skull(0.015, col)
    i.ell(h + V(0, -0.05, 0.016), (0.094, 0.13, 0.072), k=0.03)
    i.chain([tuple(h + V(0, 0.02, -0.07)), (0, 0.016, 1.52), (0, 0.018, 1.4)], [0.092, 0.12, 0.16], k=0.04)
    s.fn(i.eval, (-0.22, -0.25, 1.35), (0.22, 0.25, 1.9), mode="-", k=0.003)

    def face(P):
        q = P - h
        x, z = np.abs(q[..., 0]), q[..., 2]
        wide = 0.079 * np.sqrt(np.clip(1 - np.clip(z / 0.078, 0, 1) ** 2.4, 0, 1)) - 0.03 * ss(-0.05, -0.2, z) - 0.05 * ss(0.077, 0.095, z)
        return np.maximum(x - wide, q[..., 1])
    s.fn(face, h + V(-0.1, -0.25, -0.3), h + V(0.1, 0.0, 0.11), mode="-", k=0.004)
    s.disp(lambda P: np.sin((P[..., 1] - P[..., 2] * 0.6) * 85 + noise(P, 8, 2) * 7) * 0.003)
    hem = lambda P: 1.455 + 0.025 * np.cos(angle(P) * 2) + hem_wave * np.abs(np.sin(angle(P) * 5))  # noqa: E731
    s.clip(lambda P: hem(P) - P[..., 2], k=0.004)
    out = [("hood", S.body("hood", s, mat("cloth"), 0.0058, 18000, dyed(dark, 6, 0.75), uv=5))]
    tr = Sdf()
    w = trim_w
    shell(tr, o, 0.0062, lambda P: np.maximum(np.maximum(np.abs(face(P) - w) - w, P[..., 1] - h[1] - 0.02), np.maximum(hem(P) - P[..., 2], P[..., 2] - h[2] - 0.112)), h + V(-0.14, -0.2, -0.25), h + V(0.14, 0.02, 0.2), trim)
    tr.disp(lambda P: -0.0012 * np.abs(np.sin((P[..., 2] + P[..., 0] * 0.6) * 210)))
    out.append(("hood", S.body("hood_trim", tr, mat(trim_mat), 0.0042, 6000, dyed(trim_dark, 12, 0.45), uv=7)))
    ring = []
    for a in np.linspace(-115, 115, 17):
        r = math.radians(a)
        ring.append(S.hit(o, h + V(0, 0, 0.085 - 0.00012 * abs(a)), (math.sin(r), -math.cos(r), 0)))
    return out, o, ring


def circlet(ring, r0, r1, c0, c1, m="bark"):
    ci = Sdf()
    ci.chain([tuple(p + V(0, 0, 0.004 * math.sin(j * 1.9))) for j, p in enumerate(ring)], [r0] * 17, k=0.004, col=c0)
    if r1:
        ci.chain([tuple(p + nrm(p - h) * 0.004 + V(0, 0, 0.011 * math.cos(j * 1.55))) for j, p in enumerate(ring)], [r1] * 17, k=0.004, col=c1)
    return rough(ci)


def brow_leaves(ring, which, g, L=(0.042, 0.06), gold=0.0):
    lv = []
    for j in which:
        p = ring[j]
        n = nrm((p - h) * V(1, 1, 0))
        sd = V(-n[1], n[0], 0) * np.sign(j - 8)
        c0, c1 = (LEAF_D, LEAF * 0.8) if j % 3 else (rgb("#5a3a1a"), rgb("#9a6a2c"))
        lv.append(leaf(p + n * 0.006, n * 0.45 + sd * 0.7 + V(0, 0, g.uniform(0.2, 0.9)), n + V(0, 0, 0.2), g.uniform(*L), g.uniform(0.011, 0.015), c0, lerp(c1, GOLDEN, gold * g.random()), n * 0.012))
    return lv


def opened(a, b, c, z0):
    """Where a robe is open in front: a = half gap at the waist, b = wider at the neck, c = spread of the skirt."""
    def front(P):
        z = P[..., 2]
        half = a + b * ss(1.1, 1.42, z) + np.clip(z0 - z, 0, 0.8) * c
        return np.where(P[..., 1] < 0.02, half - np.abs(P[..., 0]), -0.5)
    return front


def robe(col, dark, z1, r1, front, trim, trim_dark, inner, vine=None, inner_z=0.42, fold=0.016, ragged=0.04, trim_w=0.011, waist=1.02, gap=0.2):
    """Inner robe, the open outer one and its border; the last item is the field of the outer robe."""
    slit = lambda z0, a, b: (lambda P: a + np.clip(z0 - P[..., 2], 0, 0.7) * b - np.abs(P[..., 0]) - np.clip(P[..., 2] - z0, 0, 1) * 4)  # noqa: E731
    i = skirted(0.002, inner, inner_z - 0.02, 0.235 - 0.12 * max(0, inner_z - 0.42))
    i.disp(folds(11, 0.012, 0.98, 0.6, 5))
    i.disp(lambda P: np.sin(P[..., 2] * 60 + noise(P, 7, 3) * 9) * 0.0016)
    i.clip(rag(inner_z, 0.03, 7, 4))
    i.clip(slit(0.82, 0.008, 0.12))
    neck_hole(i)
    out = [("robe", S.body("inner_robe", i, mat("cloth"), 0.0082, 16000, dyed(inner * 0.55, 6, 0.7), uv=5))]
    o, plain = skirted(0.012, col, z1, r1), skirted(0.012, col, z1, r1, inner=False)
    fo = folds(9, fold, 0.98, z1 + 0.25, 2)
    o.disp(fo)
    o.clip(rag(z1 + 0.015, ragged, 6, 9))
    o.clip(front, k=0.003)
    o.clip(lambda P: np.where(P[..., 1] > 0, 0.006 + np.clip(0.75 - P[..., 2], 0, 0.7) * 0.12 - np.abs(P[..., 0]) - np.clip(P[..., 2] - 0.75, 0, 1) * 4, -0.5), k=0.003)
    neck_hole(o)

    def cloth(P, N, c):
        c = dyed(dark, 6, 0.75)(P, N, c)
        return mix(c, rgb("#2a2118"), ss(z1 + 0.3, z1, P[:, 2] + (fbm(P, 8, 3) - 0.5) * 0.25) * 0.8)
    out.append(("robe", S.body("robe", o, mat("cloth"), 0.0078, 28000, cloth, uv=4.5)))
    lies = Sdf().fn(lambda P: plain.eval(P) + fo(P), (-1, -1, 0), (1, 1, 2))
    if trim is not None:
        tr = Sdf()
        shell(tr, lies, 0.0066, lambda P: np.maximum(np.maximum(np.abs(front(P) + trim_w) - trim_w, z1 + 0.05 - P[..., 2]), np.maximum(P[..., 1], P[..., 2] - 1.45)), (-0.34, -0.34, z1), (0.34, 0.05, 1.5), trim)

        def stitched(P, N, c):
            if vine is not None:
                v = ss(0.0032, 0.0012, np.abs(-front(P) - trim_w - 0.005 * np.sin(P[:, 2] * 150)))
                c = mix(c, vine, v * 0.85)
            return dyed(trim_dark, 12, 0.45)(P, N, c)
        out.append(("robe", S.body("robe_trim", tr, mat("cloth"), 0.0048, 12000, stitched, uv=7)))
    return out, lies


def wraps(col, r0=0.048, r1=0.038, q0=0.3, pitch=0.017):
    w = Sdf()
    for sx in (-1, 1):
        b, c = joints(sx)[4:]
        lash(w, lerp(b, c, q0), lerp(b, c, 1.02), r0, col, pitch, 0.003, rb=r1)
    return ("bracer", S.body("wraps", w, mat("cloth"), 0.0048, 8000, soil, uv=5))


def cuffs(col, q=0.79, r=0.0895, w=0.011, name="cuffs", m="cloth", dark=FIBRE):
    cu = Sdf()
    for sx in (-1, 1):
        b, c = joints(sx)[4:]
        p, R = lerp(b, c, q), frame(c - b)

        def f(P, p=p, R=R):
            v = (P - p) @ R
            return np.maximum(np.abs(np.sqrt(v[..., 0] ** 2 + v[..., 1] ** 2) - r) - 0.0052, np.abs(v[..., 2] + 0.006) - w) * 0.8
        cu.fn(f, p - 0.12, p + 0.12, k=0.002, col=col)
    return ("bracer", S.body(name, cu, mat(m), 0.0046, 5000, dyed(dark, 12, 0.45), uv=7))


def lames(sx, n, r0, step, flare=0.0, col=BARK, t=0.0075, thin=0.012, drop=0.004, wave=0.03, under=0.0):
    """Overlapping shoulder plates; returns the field, the ellipsoids they lie on and their middles."""
    ba, es = Sdf(), []
    ba.edges = []
    a = joints(sx)[3]
    d = nrm(V(sx * 0.5, 0, -1))
    for j in range(n):
        cc = a + V(sx * 0.008, 0.002, drop) + d * step * j
        r = r0 - thin * j
        e = Sdf().ell(cc, (r, r * 1.06, r * 0.9))
        edge = lambda P, cc=cc, j=j: (P - cc) @ d - 0.018 - wave * noise(P * V(0.2, 1, 0.2), 34, j) - 0.012 * np.cos(np.clip((P[..., 1] - cc[1]) * 12, -1.5, 1.5))  # noqa: E731
        win = lambda P, edge=edge: np.maximum(edge(P), 0.108 - P[..., 0] * sx)  # noqa: E731
        ba.edges.append(edge)
        shell(ba, e, t, win, cc - 0.16, cc + 0.16, col if j % 2 else col * 1.25, k=0.004, off=flare * (n - 1 - j) - under)
        es.append((e, cc))
    return ba, es, d


def fringe(e, cc, d, sx, g, L, w, ys=(-0.085, -0.05, -0.015, 0.02, 0.055, 0.088), c0=None, c1=None, drop=0.01):
    lv = []
    for y in ys:
        p = S.hit(e, cc, nrm(d * 0.35 + V(sx * 0.75, y * 9, 0)))
        lv.append(leaf(p - d * drop, d + V(sx * 0.1, y * 2.5, 0), nrm(p - cc), g.uniform(*L), g.uniform(*w), (LEAF_D if c0 is None else c0) * g.uniform(0.7, 1.1), (LEAF if c1 is None else c1) * g.uniform(0.35, 0.6), nrm(p - cc) * 0.012))
    return lv


def hands(col, grow, name="glove", m="leather"):
    """A closed hand `grow` larger than the hero's own."""
    s = Sdf()
    for sx in (-1, 1):
        c = joints(sx)[5]
        g = V(sx * HS.GRIP[0], HS.GRIP[1], HS.GRIP[2])
        hand(s, g, (0, -1, 0.05), (sx * 0.95, 0, 0.32), 0.0165, 0.0112 + grow, col, side=-sx, arc=(40, 225))
        s.ell(g + V(sx * 0.03, 0.004, 0.014), (0.0155 + grow, 0.04 + grow, 0.042 + grow), S.rot(y=sx * 8), k=0.018, col=col)
        s.chain([c + V(0, 0, 0.03), c + V(sx * 0.003, 0, -0.01), g + V(sx * 0.026, 0.006, 0.04)], [0.031 + grow, 0.028 + grow, 0.026 + grow], k=0.02, col=col, squash=((1, 0, 0), 0.82))
    return s


def fingerless(s):
    """Leaves the palm, the wrist and the thumb's root of a glove."""
    f = nrm(V(0.95, 0, 0.32))

    def open_(P):
        q = np.abs(P[..., 0]) - HS.GRIP[0]
        side = q * f[0] + (P[..., 2] - HS.GRIP[2]) * f[2]
        return np.where(P[..., 2] < HS.GRIP[2] + 0.045, 0.0135 - side, -0.2)
    return s.clip(open_, k=0.003)


def wrist(s, q0, q1, r0, r1, col, rim=None):
    return forearm(q0, q1, r0, r1, col, rim, s)


def tails(s, base, items, col, z0=1.03, t=0.0062):
    """Ends of a sash hanging over the skirt: (middle at the waist, at the end, half width, length)."""
    for x0, x1, w, L in items:
        def win(P, x0=x0, x1=x1, w=w, L=L):
            q = (z0 - P[..., 2]) / L
            x = np.abs(P[..., 0] - lerp(x0, x1, np.clip(q, 0, 1)) - 0.005 * np.sin(P[..., 2] * 22))
            return np.maximum(np.maximum(x - w * (0.8 + 0.35 * np.clip(q, 0, 1)), P[..., 2] - z0), np.maximum((q - 1) * L + x * 0.9, P[..., 1]))
        shell(s, base, t, win, (-0.25, -0.36, z0 - L - 0.05), (0.25, 0, z0 + 0.02), col, k=0.004, off=0.008)
    return s


# ------------------------------------------------------------------ I  Druid Armor: wool, leather, fibre

def hood_1():
    out, o, ring = hood(WOOL, WOOL_D, LE_L * 0.8, LE_D, 0.6, 0.0065, 0.006, "leather")
    ci = circlet(ring, 0.0062, 0.0, FIBRE, FIBRE)
    ci.disp(lambda P: np.sin((P[..., 0] + P[..., 1] + P[..., 2]) * 420) * 0.001)
    for dx, L in ((-0.004, 0.07), (0.008, 0.05)):
        p = ring[13]
        n = nrm((p - h) * V(1, 1, 0))
        ci.chain([tuple(p + n * 0.004 + V(dx, 0, 0)), tuple(p + n * 0.01 + V(dx, 0, -L * 0.5)), tuple(p + n * 0.008 + V(dx, 0, -L))], [0.0036, 0.003, 0.0042], k=0.003, col=FIBRE)
    out.append(("head", S.body("cord", ci, mat("cloth"), 0.0032, 4000, dyed(LE, 20, 0.4), uv=7)))
    m = Sdf()
    for j, L, r in ((12.6, 0.03, 0.0135), (13.2, 0.022, 0.0105)):
        p = lerp(ring[int(j)], ring[int(j) + 1], j % 1)
        mooncap(m, p, nrm((p - h) * V(1, 1, 0)) * 0.6 + V(0, 0, 0.9), L, r)
    out.append(("head", S.body("hood_mooncaps", m, mat("skin"), 0.0024, 2600, None, uv=6, width=0.003)))
    return out


def robe_1():
    out, lies = robe(WOOL, WOOL_D, 0.5, 0.236, opened(0.016, 0.075, 0.12, 0.98), None, None, rgb("#4a3b2a"), inner_z=0.56, fold=0.011, ragged=0.028)
    sl = sleeves(WOOL, grow=0.003, bell=0.012)
    out.append(("sleeve", S.body("sleeves", sl, mat("cloth"), 0.0062, 15000, dyed(WOOL_D, 6, 0.75), uv=5)))
    out.append(wraps(FIBRE * 0.7))
    # A leather border sewn on with big stitches.
    front = opened(0.016, 0.075, 0.12, 0.98)
    tr = Sdf()
    shell(tr, lies, 0.0058, lambda P: np.maximum(np.maximum(np.abs(front(P) + 0.0085) - 0.0085, 0.56 - P[..., 2]), np.maximum(P[..., 1], P[..., 2] - 1.45)), (-0.3, -0.32, 0.5), (0.3, 0.05, 1.5), LE * 0.95)
    for z in np.arange(0.6, 1.42, 0.036):
        for sx in (-1, 1):
            half = 0.016 + 0.075 * float(ss(1.1, 1.42, np.array(z))) + max(0.98 - z, 0) * 0.12
            p, q = on_front(lies, sx * (half + 0.013), z, 0.007), on_front(lies, sx * (half + 0.022), z + 0.006, 0.003)
            tr.cone(p, q, 0.0024, k=0.001, col=FIBRE)
    out.append(("robe", S.body("robe_border", tr, mat("leather"), 0.0042, 9000, soil, uv=6)))
    # Rope belt, pouch, a bundle of mooncaps.
    t = skirted(0.018, LE, 0.5, 0.24, inner=False)
    be, me = Sdf(), Sdf()
    for dz, n in ((0.0, (0.05, 0, 1)), (0.017, (-0.03, 0, 1))):
        band(be, t, n, 1.02 + dz, 0.0095, 0.011, (-0.3, -0.3, 0.95), (0.3, 0.3, 1.11), FIBRE * 0.9)
    be.disp(lambda P: np.sin(angle(P) * 60 + P[..., 2] * 300) * 0.002)
    k = on_front(t, 0.045, 1.03, 0.012)
    be.ell(k, (0.019, 0.013, 0.019), k=0.008, col=FIBRE)
    for dx, L in ((-0.008, 0.2), (0.01, 0.15)):
        be.chain([tuple(k + V(dx, 0, 0)), tuple(k + V(dx * 2, -0.014, -L * 0.5)), tuple(k + V(dx * 2.4, -0.02, -L))], [0.0065, 0.006, 0.0085], k=0.004, col=FIBRE * 0.9)
    out.append(("trunk", S.body("rope", be, mat("cloth"), 0.0042, 9000, dyed(LE, 14, 0.35), uv=7)))
    po = Sdf()
    D.pouch(po, me, (0.16, -0.085, 0.955), (0.044, 0.03, 0.052), 62, LE)
    D.pouch(po, me, (-0.168, -0.07, 0.965), (0.032, 0.024, 0.038), -66, LE * 0.8)
    out.append(("trunk", S.body("pouches", po, mat("leather"), 0.005, 5000, soil, uv=5)))
    out.append(("trunk", S.body("pouch_pins", me, mat("bone"), 0.0032, 300, None, uv=6)))
    # Soft leather on the shoulders.
    for sx in (-1, 1):
        pl, es, d = lames(sx, 2, 0.094, 0.04, 0.0, LE, 0.0055, 0.008, 0.002, 0.006)
        rough(pl, 40, 0.003)
        out.append(("pauldron", S.body("leather_shoulder", pl, mat("leather"), 0.0048, 8000, dyed(LE_D, 12, 0.6), uv=5)))
    return out


def pants_1():
    s = trousers(rgb("#463a2b"), 0.0)
    s.disp(lambda P: np.sin(P[..., 2] * 92 + noise(P, 9, 1) * 10) * 0.004 * ss(0.5, 0.65, P[..., 2]))
    w = Sdf()
    for sx in (-1, 1):
        a, b, _ = joints(sx)[:3]
        lash(w, lerp(a, b, 0.82), b + V(0, -0.004, -0.03), 0.07, FIBRE * 0.6, 0.02, 0.003, rb=0.065)
    return [("legs", S.body("trousers", s, mat("cloth"), 0.0085, 9000, soil, uv=5)), ("legs", S.body("knee_wraps", w, mat("cloth"), 0.0058, 5000, soil, uv=5))]


def boots_1():
    s, w = Sdf(), Sdf()
    for sx in (-1, 1):
        s.chain([shin(sx, 0.42), shin(sx, 0.65), shin(sx, 0.97)], [0.063, 0.056, 0.05], k=0.015, col=LE_L * 0.75)
        shoe(s, sx, LE_L * 0.75, LE_D)
        s.ell(shin(sx, 0.42), (0.068, 0.068, 0.014), k=0.006, col=LE)
        lash(w, shin(sx, 0.5), shin(sx, 0.86), 0.0695, FIBRE * 0.75, 0.021, 0.0042, rb=0.0605)
    rough(s, 45, 0.003)
    floor_cut(s)
    return [("boots", S.body("boots", s, mat("leather"), 0.0062, 11000, muddy, uv=4)), ("boots", S.body("boot_cords", w, mat("cloth"), 0.005, 6000, muddy, uv=6))]


def gloves_1():
    s = fingerless(hands(LE, 0.0035))
    w = Sdf()
    wrist(w, 0.8, 0.99, 0.0475, 0.0415, FIBRE * 0.85)
    w.disp(lambda P: np.abs(np.sin(P[..., 2] * 230 + P[..., 1] * 60)) * 0.002)
    return [("glove", o) for o in HS.hands()] + [("glove", S.body("glove", s, mat("leather"), 0.0036, 6000, soil, uv=6)), ("glove", S.body("glove_wrap", w, mat("cloth"), 0.004, 4000, soil, uv=6))]


# ------------------------------------------------------------------ II  Wildwood Druid: green cloth, silk, the first buds

def hood_2():
    out, o, ring = hood(FERN, FERN_D, SILK, FIBRE, 0.85)
    out.append(("head", S.body("circlet", circlet(ring, 0.0085, 0.0, ROOT, ROOT), mat("bark"), 0.003, 6000, mossed(), uv=6)))
    it = []
    for sx in (-1, 1):
        root = S.hit(o, h + V(0, 0.0, 0.09), (sx, -0.25, 0.3))
        it += D.branch(root - V(sx * 0.008, 0, 0), (sx * 0.85, 0.05, 0.8), 0.125, 0.0125, 2, 5, BARK * 0.9, BONE * 0.9, spread=0.5)
    out.append(("head", S.spikes("antlers", it, mat("bone"), seg=8, steps=4)))
    out.append(("head", lenses("hood_leaves", brow_leaves(ring, (2, 3, 5, 11, 13, 14), np.random.default_rng(6)))))
    m = Sdf()
    for j, L, r in ((3.6, 0.028, 0.0125), (12.4, 0.028, 0.0125), (12.9, 0.02, 0.0095)):
        p = lerp(ring[int(j)], ring[int(j) + 1], j % 1)
        mooncap(m, p, nrm((p - h) * V(1, 1, 0)) * 0.6 + V(0, 0, 0.9), L, r)
    out.append(("head", S.body("hood_mooncaps", m, mat("skin"), 0.0024, 3000, None, uv=6, width=0.003)))
    return out


def robe_2():
    fr = opened(0.022, 0.09, 0.16, 1.0)
    out, lies = robe(FERN, FERN_D, 0.4, 0.252, fr, SILK, FIBRE, rgb("#453628"), None, 0.48, 0.0135, 0.035, 0.0095)
    out.append(("sleeve", S.body("sleeves", sleeves(FERN, grow=0.0035, bell=0.022), mat("cloth"), 0.0062, 16000, dyed(FERN_D, 6, 0.75), uv=5)))
    out += [wraps(FIBRE * 0.75), cuffs(SILK, 0.79, 0.0815, 0.009)]
    t = skirted(0.018, SILK, 0.4, 0.256, inner=False)
    sa = Sdf()
    band(sa, t, (0.05, 0, 1), 1.03, 0.034, 0.0115, (-0.3, -0.3, 0.95), (0.3, 0.3, 1.11), SILK * 0.8)
    sa.disp(lambda P: np.sin((P[..., 2] + np.sin(angle(P) * 2) * 0.01) * 240) * 0.0026 * (P[..., 2] > 0.96))
    tails(sa, t, ((0.05, 0.075, 0.026, 0.3),), SILK * 0.78)
    sa.ell((0.052, -0.18, 1.02), (0.024, 0.015, 0.028), k=0.01, col=SILK * 0.8)
    out.append(("trunk", S.body("sash", sa, mat("cloth"), 0.0052, 12000, dyed(FIBRE, 9, 0.55), uv=6)))
    st, pm = Sdf(), Sdf()
    band(st, t, (0.02, 0, 1), 1.015, 0.009, 0.0175, (-0.3, -0.3, 0.95), (0.3, 0.3, 1.1), LE)
    D.pouch(st, pm, (0.165, -0.09, 0.95), (0.04, 0.028, 0.048), 62, LE)
    r = math.radians(-46)
    p = S.hit(t, (0, 0.01, 0.955), (math.sin(r), -math.cos(r), 0)) + V(math.sin(r), -math.cos(r), 0) * 0.018
    st.cone(p + V(0, 0, 0.055), p + V(0, 0, 0.03), 0.0055, k=0.002, col=LE_D)
    out += [("trunk", S.body("sash_cord", st, mat("leather"), 0.005, 8000, soil, uv=5)), ("trunk", S.body("pouch_pin", pm, mat("bone"), 0.0032, 300, None, uv=6)),
            ("trunk", S.eyes("vials", [(p - V(0, 0, 0.014), 0.0155, RUNE_L * 0.75), (p + V(0, 0, 0.004), 0.012, RUNE_L * 0.9)], mat("glow"), 8)),
            ("trunk", S.body("cork", Sdf().cone(p + V(0, 0, 0.012), p + V(0, 0, 0.03), 0.0085, 0.0075, k=0.002, col=BARK_L), mat("wood"), 0.003, 400, None, uv=6))]
    # A brooch of plaited root.
    ro, bl = Sdf(), []
    for a0 in range(3):
        ro.chain([tuple(on_front(t, math.sin(a) * 0.03, 1.262 + math.cos(a) * 0.034, 0.008 + 0.004 * math.sin(a * 4 + a0 * 2.1)) + V(math.sin(a), 0, math.cos(a)) * 0.005 * math.cos(a * 4 + a0 * 2.1)) for a in np.linspace(0, 2 * math.pi, 17)], [0.0052] * 17, n=3, k=0.002, col=BARK_L if a0 else ROOT)
    for x, z, L in ((0.75, 0.75, 0.062), (-0.75, 0.75, 0.062), (0.0, -1.0, 0.07), (0.35, -0.9, 0.05), (-0.35, -0.9, 0.05)):
        n = V(x * 0.25, -1, 0.1)
        bl.append(leaf(on_front(t, x * 0.03, 1.262 + z * 0.032, 0.012), V(x, -0.1, z), n, L, 0.014, LEAF_D, LEAF * 0.7, V(0, 0.006, 0)))
    out.append(("trunk", lenses("brooch_leaves", bl)))
    out.append(("trunk", S.body("brooch", rough(ro), mat("bark"), 0.0036, 8000, mossed(), uv=6)))
    lv, g = [], np.random.default_rng(12)
    for sx in (-1, 1):  # leather, the first bark over it, leaves below
        pl, es, d = lames(sx, 3, 0.1, 0.04, 0.0, LE, 0.006, 0.01, 0.003, 0.012)
        rough(pl, 40, 0.003)
        out.append(("pauldron", S.body("leather_shoulder", pl, mat("leather"), 0.0048, 11000, dyed(LE_D, 12, 0.6), uv=5)))
        lv += fringe(*es[2], d, sx, g, (0.06, 0.08), (0.016, 0.02))
        a = joints(sx)[3]
        ba, eb, _ = lames(sx, 1, 0.1085, 0.04, 0.0, BARK, 0.0065, 0.01, 0.003, 0.04)
        ba.clip(lambda P, sx=sx: 0.15 - P[..., 0] * sx, k=0.004)
        ba.disp(lambda P: -0.0055 * (np.abs(np.sin((P[..., 1] + noise(P, 12, 2) * 0.05) * 85)) ** 0.5 - 0.5))
        out.append(("pauldron", S.body("bark_shoulder", ba, mat("bark"), 0.0048, 8000, mossed(0.6, 17), uv=5)))
        mu = Sdf()
        for dx, dy, r in ((0.3, 0.35, 0.0165), (0.15, 0.7, 0.0125)):
            dr = nrm(V(sx * dx, dy, 1.0))
            mooncap(mu, S.hit(eb[0][0], a, dr), dr * 0.5 + V(0, 0, 0.8), r * 1.9, r)
        out.append(("pauldron", S.body("mooncaps", mu, mat("skin"), 0.0028, 3000, None, uv=6, width=0.003)))
    out.append(("pauldron", lenses("shoulder_leaves", lv)))
    return out


def pants_2():
    s = trousers(rgb("#3e3527"), 0.0)
    s.disp(lambda P: np.sin(P[..., 2] * 92 + noise(P, 9, 1) * 10) * 0.004 * ss(0.5, 0.65, P[..., 2]))
    w, l = Sdf(), Sdf()
    for sx in (-1, 1):
        a, b, _ = joints(sx)[:3]
        lash(w, lerp(a, b, 0.68), b + V(0, -0.004, -0.025), 0.0745, SILK * 0.6, 0.023, 0.0035, rb=0.066)
        l.ell(b + V(0, -0.045, 0.015), (0.044, 0.03, 0.058), k=0.01, col=LE)
        l.ell(b + V(0, -0.02, 0.015), (0.052, 0.045, 0.07), k=0.004, mode="-")
    rough(l, 40, 0.003)
    return [("legs", S.body("trousers", s, mat("cloth"), 0.0085, 9000, soil, uv=5)), ("legs", S.body("leg_wraps", w, mat("cloth"), 0.0058, 8000, soil, uv=5)), ("legs", S.body("knees", l, mat("leather"), 0.005, 3000, soil, uv=5))]


def rooted_boots(q_top, col, sole, roots, turns=11, root_col=ROOT, leaves=(), seed=2, r=1.0, toe=0.0, gold=0.0):
    """Leather boots with roots climbing from the sole; returns the two fields, the leaves and the root paths."""
    s, rt, lv, paths = Sdf(), Sdf(), [], []
    g0 = np.random.default_rng(seed)
    for sx in (-1, 1):
        s.chain([shin(sx, q_top), shin(sx, 0.36), shin(sx, 0.65), shin(sx, 0.97)], [0.067, 0.068, 0.056, 0.05], k=0.015, col=col)
        g = shoe(s, sx, col, sole)
        if toe:
            s.chain([tuple(g + V(sx * 0.01, -0.15, 0.035)), tuple(g + V(sx * 0.012, -0.15 - 0.04 * toe, 0.035 + 0.01 * toe)), tuple(g + V(sx * 0.012, -0.15 - 0.055 * toe, 0.035 + 0.033 * toe))], [0.03, 0.017, 0.006], k=0.02, col=col)
        for i in range(roots):
            pts = []
            for j in range(turns):
                q, a = 0.97 - 0.082 * j, i * 2 * math.pi / roots + j * 0.62 * sx
                rr = lerp(0.054, 0.074, j / 10) + 0.002
                pts.append(tuple(shin(sx, q) + V(math.cos(a) * rr, math.sin(a) * rr, 0)))
            e = V(pts[0][0] - g[0], pts[0][1] - g[1], 0)
            pts = [tuple(g + V(0, -0.012, 0) + e * 1.02 + V(0, 0, 0.012))] + pts
            rt.chain(pts, [0.0105 * r] + [(0.0088 - 0.0005 * j) * r for j in range(turns)], k=0.006, col=root_col)
            paths.append((sx, pts))
            for j in leaves:
                if j < len(pts):
                    p = V(*pts[j])
                    n = nrm((p - shin(sx, 0.5)) * V(1, 1, 0))
                    lv.append(leaf(p, n * 0.5 + V(-n[1], n[0], 0.7) * sx, n, g0.uniform(0.034, 0.05), g0.uniform(0.009, 0.013), LEAF_D * 0.9, lerp(LEAF * 0.75, GOLDEN, gold * g0.random()), n * 0.008))
    for x in (s, rt):
        rough(x, 45, 0.003)
        floor_cut(x)
    return s, rt, lv, paths


def boots_2():
    s, rt, lv, _ = rooted_boots(0.24, LE * 0.95, LE_D, 2, 7, leaves=(4, 7), toe=0.4)
    w = Sdf()
    for sx in (-1, 1):
        lash(w, shin(sx, 0.2), shin(sx, 0.33), 0.0755, SILK * 0.65, 0.016, 0.0035, rb=0.0745)
    return [("boots", S.body("boots", s, mat("leather"), 0.0062, 12000, muddy, uv=4)), ("boots", S.body("boot_roots", rt, mat("bark"), 0.0046, 8000, muddy, uv=5)),
            ("boots", S.body("boot_silk", w, mat("cloth"), 0.005, 4000, muddy, uv=6)), ("boots", lenses("boot_leaves", lv))]


def gloves_2():
    s = fingerless(hands(LE, 0.004))
    w = Sdf()
    wrist(s, 0.76, 1.04, 0.0465, 0.039, LE)
    lash(w, *[lerp(*joints(1)[4:], q) for q in (0.78, 0.93)], 0.0515, SILK * 0.8, 0.012, 0.0028, rb=0.0475)
    lash(w, *[lerp(*joints(-1)[4:], q) for q in (0.78, 0.93)], 0.0515, SILK * 0.8, 0.012, 0.0028, rb=0.0475)
    lv = []
    for sx in (-1, 1):
        b, c = joints(sx)[4:]
        n = V(sx, -0.25, 0.1)
        p = S.hit(s, lerp(b, c, 0.98), n)
        for k in (-0.5, 0.0, 0.5):
            lv.append(leaf(p + V(0, k * 0.02, 0.004), V(sx * 0.1, k * 0.7, -1), n, 0.04, 0.0105, LEAF_D, LEAF * 0.7, n * 0.006))
    return [("glove", o) for o in HS.hands()] + [("glove", S.body("glove", s, mat("leather"), 0.0036, 8000, soil, uv=6)), ("glove", S.body("glove_silk", w, mat("cloth"), 0.004, 5000, soil, uv=6)), ("glove", lenses("glove_leaves", lv))]


# ------------------------------------------------------------------ III  Ancient Druid: the forest druid as he is, and his gloves

def boots_3():
    s, rt, lv, _ = rooted_boots(0.1, LE * 0.9, BARK, 3, 11, ROOT, (4, 7, 10, 11), toe=1.0)
    return [("boots", S.body("boots", s, mat("leather"), 0.0062, 14000, muddy, uv=4)), ("boots", S.body("boot_roots", rt, mat("bark"), 0.0046, 14000, lambda P, N, c: muddy(P, N, mossed()(P, N, c)), uv=5)), ("boots", lenses("boot_leaves", lv))]


def back_of_hand(s, sx, y=0.0, up=0.0):
    g = V(sx * HS.GRIP[0], HS.GRIP[1] + y, HS.GRIP[2] + up)
    n = nrm(V(sx * 0.95, 0, 0.32))
    return S.hit(s, g, n, 0.15), n


def breast(t, light):
    """Wreath of root on the breast with two boughs; a gem in it (rare) or the light of the forest (epic)."""
    ro, gl, bl = Sdf(), Sdf(), []
    cz = 1.275
    c = on_front(t, 0, cz, 0.01)
    c0, c1 = (ROOT, ANCIENT_L) if light else (ROOT, BARK_L * 0.9)
    core = M.heart(c, 0.033, ro, ANCIENT_L, 0) if light else crystal("heart_gem", [(c + V(0, 0.006, 0), (0, -1, 0.1), 0.028, 0.027, RUNE, RUNE_L)])
    for a0 in range(3):  # a wreath round it
        ro.chain([tuple(on_front(t, math.sin(a) * 0.056, cz + math.cos(a) * 0.064, 0.008 + 0.006 * math.sin(a * 4 + a0 * 2.1)) + V(math.sin(a), 0, math.cos(a)) * 0.007 * math.cos(a * 4 + a0 * 2.1)) for a in np.linspace(0, 2 * math.pi, 21)], [0.0072] * 21, n=3, k=0.003, col=c1 if a0 else c0)
    for sx in (-1, 1):  # two boughs rise beside the neck, their twigs turned outwards
        bough = [(0.03, 0.05), (0.075, 0.072), (0.108, 0.115), (0.122, 0.17)]
        for pts, r, l in ((bough, 0.0115, 0.0055), ([(0.075, 0.072), (0.12, 0.078), (0.155, 0.105)], 0.0078, 0.0036), ([(0.1, 0.1), (0.135, 0.128), (0.158, 0.165)], 0.0066, 0.0)):
            w = [on_front(t, sx * x, cz + z, 0.006) for x, z in pts]
            m = len(w) - 1
            ro.chain([tuple(p) for p in w], [r * (1.05 - 0.75 * i / m) for i in range(m + 1)], k=0.005, col=c1)
            if l and light:
                gl.chain([tuple(p + V(0, -r * (0.95 - 0.72 * i / m), 0)) for i, p in enumerate(w)], [l * (1 - 0.8 * i / m) for i in range(m + 1)], k=0.002, col=PRIMAL_L * 0.92)
        for (x, z), d, L in (((0.06, 0.066), (0.2, 1), 0.05), ((0.1, 0.1), (-0.5, 1), 0.045), ((0.13, 0.085), (0.8, -0.6), 0.05), ((0.05, -0.035), (0.9, -0.5), 0.06), ((0.035, -0.055), (0.5, -1), 0.055)):
            bl.append(leaf(on_front(t, sx * x, cz + z, 0.012), V(sx * d[0], -0.1, d[1]), V(sx * 0.3, -1, 0.1), L, 0.0135, LEAF_D, lerp(LEAF * 0.7, GOLDEN, 0.35), V(0, 0.006, 0)))
    if not light:
        return [("trunk", S.body("wreath", rough(ro), mat("bark"), 0.0036, 12000, mossed(), uv=6)), ("trunk", core), ("trunk", lenses("heart_leaves", bl))]
    tap = [on_front(t, 0.006 * math.sin(i * 1.9), cz - 0.06 - 0.033 * i, 0.007) for i in range(6)]  # one root goes down to the girdle
    ro.chain([tuple(p) for p in tap], [0.0105 - 0.0007 * i for i in range(6)], k=0.005, col=ROOT)
    gl.chain([tuple(p + V(0, -0.0092 + 0.0007 * i, 0)) for i, p in enumerate(tap)], [0.0046] * 5 + [0.002], k=0.002, col=PRIMAL_L * 0.92)
    return [("trunk", S.body("wreath", rough(ro), mat("bark"), 0.0036, 18000, mossed(), uv=6)), ("trunk", core), ("trunk", lenses("heart_leaves", bl)), ("trunk", glowing("root_light", gl, 0.0024, 3000))]


def robe_3():
    """The forest druid's robe with the wreath of this line on its breast."""
    out = []
    for kind, ob in D.druid_robe():
        if ob.name.startswith(("roots", "heart_gem")):
            bpy.data.objects.remove(ob)
        else:
            out.append((kind, ob))
    return out + breast(skirted(0.018, SILK, 0.3, 0.27, inner=False), False)


def gloves_3():
    s = hands(LE * 0.95, 0.0025)
    wrist(s, 0.74, 1.04, 0.0475, 0.039, LE * 0.95)
    s.disp(lambda P: (fbm(P, 50, 3) - 0.5) * 0.002)
    b_, ru, cu = Sdf(), Sdf(), Sdf()
    for sx in (-1, 1):
        p, n = back_of_hand(s, sx, 0.004, 0.016)
        R = frame(n, (0, 1, 0))
        b_.ell(p, (0.025, 0.034, 0.009), R, k=0.003, col=BARK * 1.2)
        for i in (-1, 0, 1):  # roots over the knuckles
            b_.chain([tuple(p + V(0, i * 0.014, -0.012)), tuple(p + V(sx * 0.004, i * 0.02, -0.03)), tuple(p + V(-sx * 0.004, i * 0.0225, -0.046))], [0.0062, 0.0052, 0.0022], k=0.004, col=ROOT)
        u = nrm(np.cross(n, V(0, 1, 0)))
        for (x0, y0), (x1, y1) in (((0, -1), (0, 1)), ((0, 0.4), (0.7, 0.9)), ((0, -0.3), (-0.7, 0.2))):
            ru.cone(p + n * 0.0098 + (V(0, 1, 0) * x0 + u * y0) * 0.0145, p + n * 0.0098 + (V(0, 1, 0) * x1 + u * y1) * 0.0145, 0.0026, k=0.001, col=RUNE_L)
        b, c = joints(sx)[4:]
        lash(cu, lerp(b, c, 0.74), lerp(b, c, 0.8), 0.0505, SILK, 0.0105, 0.0028, rb=0.0495)
        lash(cu, lerp(b, c, 0.96), lerp(b, c, 1.02), 0.0435, SILK, 0.0105, 0.0028, rb=0.0425)
    b_.disp(lambda P: (fbm(P, 60, 3) - 0.5) * 0.004)
    return [("glove", S.body("glove", s, mat("leather"), 0.0036, 14000, soil, uv=6)), ("glove", S.body("glove_bark", b_, mat("bark"), 0.003, 6000, mossed(), uv=6)),
            ("glove", S.body("glove_runes", ru, mat("glow"), 0.0018, 1200, None, uv=6, ao=0)), ("glove", S.body("glove_silk", cu, mat("cloth"), 0.0038, 5000, soil, uv=7))]


# ------------------------------------------------------------------ IV  Forestheart Druid: ancient bark with light in it

def lit(s, base, start, d, L, r, seed, wander=0.4, n=9):
    """A crack of light creeping over `base`."""
    pts = S.creep(base, start, d, L, np.random.default_rng(seed), n, wander, -0.0025)
    return s.chain([tuple(p) for p in pts], [r * (1.1 - 0.75 * i / (len(pts) - 1)) for i in range(len(pts))], n=3, k=0.002, col=PRIMAL_L * 0.92)


def crown(root, sx):
    """The great antler of the epic hood: out, up and in again. Items for S.spikes and the points of its beam."""
    at = [root + V(sx * x, y, z) for x, y, z in ((0, 0, 0), (0.085, 0.015, 0.05), (0.165, 0.035, 0.135), (0.205, 0.04, 0.25), (0.19, 0.02, 0.36), (0.125, -0.015, 0.45))]
    rr = [0.021, 0.0185, 0.016, 0.0125, 0.0085, 0.0012]
    dark, pale = ANCIENT * 1.35, BONE
    items = [([tuple(p) for p in at], rr, dark, pale)]
    for i, d, L in ((1, (0.1, -0.85, 0.6), 0.12), (2, (-0.25, -0.45, 1.0), 0.13), (2, (1.0, -0.2, 0.45), 0.085), (3, (1.0, -0.15, 0.85), 0.125), (4, (0.75, -0.3, 1.0), 0.1)):
        d = nrm(V(sx * d[0], d[1], d[2]))
        w = rr[i] * 0.74
        items.append(([tuple(at[i]), tuple(at[i] + d * L * 0.5 + V(0, 0, -0.006)), tuple(at[i] + d * L + V(-sx * 0.006, 0, 0.026))], [w, w * 0.72, 0.001], lerp(dark, pale, 0.12 + 0.16 * i), pale))
    return items, at, rr


def hood_4():
    out, o, ring = hood(PINE, PINE_D, SILK * 0.95, GOLDEN * 0.7, 1.35, 0.0095, 0.022)
    ci = circlet(ring, 0.0115, 0.0075, ANCIENT, ANCIENT_L)
    q = ring[8]
    for sx in (-1, 0, 1):  # a brow plate like a budding thorn
        ci.chain([tuple(q + V(sx * 0.012, -0.004, -0.008)), tuple(q + V(sx * 0.024, -0.008, 0.025)), tuple(q + V(sx * 0.034, 0.004, 0.056 + 0.026 * (sx == 0)))], [0.0105, 0.0085, 0.0012], k=0.007, col=ANCIENT_L)
    out.append(("head", S.body("circlet", ci, mat("bark"), 0.003, 11000, mossed(), uv=6)))
    it, buds, fl, hs, gl = [], [], [], [], Sdf()
    for sx in (-1, 1):
        root = S.hit(o, h + V(0, 0.0, 0.09), (sx, -0.25, 0.3)) - V(sx * 0.008, 0, 0)
        items, beam, rr = crown(root, sx)
        it += items
        for side, k0 in ((-1, 0), (1, 1)):  # light runs up the beam, front and back
            path = S.spline([[*p, x] for p, x in zip(beam, rr)], 4)[2 + 2 * k0:15 - k0]
            gl.chain([(x, y + side * (w * 0.93) + 0.0016 * math.sin(i * 1.7), z) for i, (x, y, z, w) in enumerate(path)], [0.0052 * (1 - 0.8 * i / len(path)) for i in range(len(path))], n=2, k=0.002, col=PRIMAL_L * 0.92)
        for i, u in enumerate((0.2, 1.15, 2.1)):  # blossom on the beams
            p = lerp(beam[int(u)], beam[int(u) + 1], u % 1) + V(0, -0.014, 0.004)
            n = V(sx * 0.2, -1, 0.35)
            fl += petals(p, n, 0.03 - 0.004 * i, 5, cup=0.35, turn=i + sx)
            hs.append((p + nrm(n) * 0.005, 0.0052, RUNE_L))
    out.append(("head", S.spikes("antlers", it, mat("bone"), seg=8, steps=4)))
    out.append(("head", glowing("antler_light", gl, 0.0022, 3000)))
    g = np.random.default_rng(6)
    for j in (3, 13):
        n = nrm((ring[j] - h) * V(1, 1, 0.3))
        fl += petals(ring[j] + n * 0.01, n, 0.03, 6, cup=0.35, turn=j)
        hs.append((ring[j] + n * 0.016, 0.0055, RUNE_L))
    out.append(("head", lenses("hood_leaves", brow_leaves(ring, (1, 2, 4, 5, 6, 10, 11, 12, 14, 15), g, (0.048, 0.07), 0.8) + fl)))
    out.append(("head", S.eyes("buds", buds + hs, mat("glow"), 8)))
    out.append(("head", crystal("brow_gem", [(q + V(0, -0.012, -0.02), (0, -0.3, 1), 0.056, 0.0115, RUNE, RUNE_L)])))
    return out


def robe_4():
    fr = opened(0.03, 0.1, 0.22, 1.02)
    out, lies = robe(PINE, PINE_D, 0.22, 0.292, fr, SILK * 0.95, GOLDEN * 0.7, rgb("#3a2b1c"), GOLDEN * 0.8, 0.34, 0.018, 0.045, 0.0125)
    out.append(("sleeve", S.body("sleeves", sleeves(PINE, grow=0.005, bell=0.042), mat("cloth"), 0.0062, 16000, dyed(PINE_D, 6, 0.75), uv=5)))
    out += [wraps(LE * 0.9), cuffs(SILK * 0.95, 0.79, 0.1005, 0.0135, dark=GOLDEN * 0.7)]
    t = skirted(0.018, SILK, 0.22, 0.294, inner=False)
    sa, st = Sdf(), Sdf()
    band(sa, t, (0.05, 0, 1), 1.03, 0.046, 0.0125, (-0.3, -0.3, 0.95), (0.3, 0.3, 1.11), SILK * 0.8)
    sa.disp(lambda P: np.sin((P[..., 2] + np.sin(angle(P) * 2) * 0.01) * 240) * 0.0026 * (P[..., 2] > 0.96))
    tails(sa, t, ((-0.045, -0.075, 0.027, 0.44), (0.045, 0.075, 0.027, 0.44)), SILK * 0.72)
    out.append(("trunk", S.body("sash", sa, mat("cloth"), 0.0052, 14000, dyed(GOLDEN * 0.6, 9, 0.5), uv=6)))
    gi = Sdf()  # girdle of roots, its knot lit from inside
    for i in range(4):
        pts = []
        for a in np.linspace(-math.pi, math.pi, 25):
            p = S.hit(t, (0, 0.012, 1.022 + 0.016 * math.sin(a * 5 + i * 1.57)), (math.sin(a), -math.cos(a), 0))
            pts.append(tuple(p + nrm(V(math.sin(a), -math.cos(a), 0)) * (0.016 + 0.004 * math.cos(a * 5 + i * 1.57))))
        gi.chain(pts, [0.0072] * 25, n=3, k=0.003, col=ANCIENT_L if i % 2 else ROOT)
    knot = on_front(t, 0, 1.022, 0.02)
    gk = M.heart(knot, 0.019, gi, ANCIENT_L, 1)
    out += [("trunk", S.body("girdle", rough(gi), mat("bark"), 0.0042, 16000, mossed(), uv=6)), ("trunk", gk)]
    pm = Sdf()
    D.pouch(st, pm, (0.17, -0.085, 0.94), (0.04, 0.028, 0.048), 62, LE)
    vials, caps = [], Sdf()
    for an, col in ((-46, RUNE_L), (-60, PRIMAL_L), (-74, RUNE_L)):
        r = math.radians(an)
        u = V(math.sin(r), -math.cos(r), 0)
        p = S.hit(t, (0, 0.01, 0.945), u) + u * 0.02
        st.cone(p + V(0, 0, 0.055), p + V(0, 0, 0.03), 0.0055, k=0.002, col=LE_D)
        vials += [(p - V(0, 0, 0.014), 0.0155, col * 0.75), (p + V(0, 0, 0.004), 0.012, col * 0.9)]
        caps.cone(p + V(0, 0, 0.012), p + V(0, 0, 0.03), 0.0085, 0.0075, k=0.002, col=BARK_L)
    out += [("trunk", S.eyes("vials", vials, mat("glow"), 8)), ("trunk", S.body("corks", caps, mat("wood"), 0.003, 1200, None, uv=6)), ("trunk", S.body("pouch", st, mat("leather"), 0.005, 4000, soil, uv=5)), ("trunk", S.body("pouch_pin", pm, mat("plate"), 0.0032, 300, None, uv=6))]
    # The heart of the forest on the breast: light in a cage of root, its veins running to the shoulders.
    out += breast(t, True)
    # Great shoulders of ancient bark, cracked by light, with young branches and blossom.
    lv, fl, dots, it = [], [], [], []
    g = np.random.default_rng(12)
    for sx in (-1, 1):
        ba, es, d = lames(sx, 4, 0.122, 0.04, 0.004, ANCIENT * 1.15, 0.0095, 0.0115, 0.01, 0.04)
        ba.disp(lambda P: -0.011 * (np.abs(np.sin((P[..., 1] + noise(P, 12, 2) * 0.05) * 70)) ** 0.5 - 0.5) * 0.8)
        bark = S.body("ancient_shoulder", ba, mat("bark"), 0.0044, 24000, lambda P, N, c: mix(dyed(ANCIENT * 0.5, 12, 0.6)(P, N, c), D.MOSS_L, ss(0.52, 0.66, fbm(P, 17, 4, 4)) * ss(0.2, 0.8, N[:, 2]) * 0.85), uv=5)
        solid, _, _ = lames(sx, 4, 0.122, 0.04, 0.004, ANCIENT, 0.02, 0.0115, 0.01, 0.04, under=0.0105)
        bark["plain"] = S.body("bark_plain", solid, mat("bark"), 0.0062, 14000, None, uv=5, ao=0).name
        out.append(("pauldron", bark))
        e0, c0 = es[0]
        a = joints(sx)[3]
        li = Sdf()
        for j in (0, 1, 2):  # and shines out from under each plate
            e, cc = es[j + 1]
            shell(li, e, 0.0032, lambda P, f=ba.edges[j]: np.maximum(np.abs(f(P) - 0.003 + 0.004 * noise(P, 40, 3)) - 0.0046, 0.112 - P[..., 0] * sx), cc - 0.16, cc + 0.16, PRIMAL_L * 0.92, k=0.002, off=0.004 * (2 - j) + 0.0122)
        for k, (y, z) in enumerate(((-0.8, 0.35), (-0.42, 0.8), (0.0, 0.85), (0.45, 0.75), (0.85, 0.3))):  # cracks run down over all the plates
            p = S.hit(ba, c0, nrm(V(sx * 0.6, y, z)))
            lit(li, ba, p, nrm(V(sx * 0.6, y * 0.5, -1.0)), 0.17 if k % 2 == 0 else 0.12, 0.0062, 30 + k, 0.4, 15)
            lit(li, ba, S.hit(ba, c0, nrm(V(sx * 0.8, y, z * 0.35))), nrm(V(sx * 0.2, 1.0 if k < 3 else -1.0, -0.5)), 0.05, 0.0042, 50 + k, 0.4, 7)
        out.append(("pauldron", on(bark, glowing("shoulder_light", li, 0.0024, 16000))))
        for y, L, w in ((-0.55, 0.13, 0.013), (-0.1, 0.21, 0.0165), (0.4, 0.16, 0.0145)):  # thorns of young antler from the top plate
            p = S.hit(e0, c0, nrm(V(sx * 0.55, y, 0.75)))
            d0 = nrm(V(sx, y * 0.7, 0.35))
            it.append(([tuple(p), tuple(p + d0 * L * 0.45 + V(0, 0, L * 0.1)), tuple(p + d0 * L * 0.68 + V(0, 0, L * 0.5)), tuple(p + d0 * L * 0.6 + V(0, 0.01, L))], [w, w * 0.85, w * 0.55, 0.001], ANCIENT * 1.35, BONE))
        for y, z in ((-0.62, 0.62), (0.3, 1.0), (-0.15, 1.0)):
            n = nrm(V(sx * 0.35, y, z))
            p = S.hit(ba, c0, n)
            fl += petals(p, n, 0.031, 5, cup=0.4, turn=y * 5)
            dots.append((p + n * 0.006, 0.005, RUNE_L))
        lv += fringe(*es[3], d, sx, g, (0.09, 0.125), (0.02, 0.026), c1=LEAF * 1.1) + fringe(*es[3], d, sx, g, (0.06, 0.085), (0.016, 0.021), (-0.068, -0.03, 0.0, 0.04, 0.07), c1=GOLDEN * 0.9, drop=0.018)
    out += [("pauldron", lenses("shoulder_leaves", lv + fl)), ("pauldron", S.eyes("shoulder_buds", dots, mat("glow"), 8)), ("pauldron", S.spikes("shoulder_branches", it, mat("bone"), seg=7, steps=3))]
    # A long cloak with the tree of the forest on its back.
    ob = D.cape(PINE * 0.92, PINE_D, D.MOSS * 0.9, 0.2)
    out.append(("cape", ob))
    out.append(("cape", back_tree(ob)))
    return out


def back_tree(ob):
    """The rooted tree sewn in silk, laid on the cloak that was just made."""
    P = S.verts(ob)
    s = Sdf()

    def at(x, z):
        near = P[np.argsort((P[:, 0] - x) ** 2 + (P[:, 2] - z) ** 2)[:24]]
        return V(x, float(near[:, 1].max()) + 0.0015, z)
    for ln in D.TREE:
        for sx in ((1, -1) if any(x for x, _ in ln) else (1,)):
            q = S.spline([[sx * x * 0.3, 0.97 + y * 0.31] for x, y in ln], 4)
            s.chain([tuple(at(x, z)) for x, z in q], [0.0066 * (1.15 - 0.6 * i / (len(q) - 1)) for i in range(len(q))], n=2, k=0.004, col=SILK * 0.9)
    return S.body("cloak_tree", s, mat("cloth"), 0.0042, 8000, dyed(GOLDEN * 0.7, 12, 0.5), uv=7)


def pants_4():
    s = trousers(rgb("#2c2a20"), 0.0)
    s.disp(lambda P: np.sin(P[..., 2] * 92 + noise(P, 9, 1) * 10) * 0.004 * ss(0.5, 0.65, P[..., 2]))
    w, kn, pl, li = Sdf(), Sdf(), Sdf(), Sdf()
    for sx in (-1, 1):
        a, b, c = joints(sx)[:3]
        lash(w, lerp(a, b, 0.6), b + V(0, -0.004, -0.02), 0.076, LE * 0.85, 0.026, 0.004, rb=0.0665)
        for i in (0, 1, 2):
            pts = [lerp(a, b, 0.36 + 0.08 * j) + V(math.cos(j * 0.9 + i * 2.1 + sx) * 0.083, math.sin(j * 0.9 + i * 2.1 + sx) * 0.083, 0) for j in range(9)]
            kn.chain([tuple(p) for p in pts], [0.0078 - 0.0005 * j for j in range(9)], k=0.004, col=ANCIENT_L)
            if i == 1:
                li.chain([tuple(p + nrm((p - lerp(a, b, 0.6)) * V(1, 1, 0)) * 0.0068) for p in pts[1:8]], [0.0036] * 6 + [0.001], k=0.002, col=PRIMAL_L * 0.92)
        e = Sdf().ell(b + V(0, -0.012, 0.01), (0.064, 0.07, 0.085))
        shell(pl, e, 0.008, lambda P, b=b: np.maximum(P[..., 1] - b[1] + 0.035 + np.abs(P[..., 0] - b[0]) * 0.25, np.abs(P[..., 2] - b[2] - 0.012) - 0.062 - 0.016 * np.cos(np.clip((P[..., 0] - b[0]) * 40, -1.5, 1.5))), b - 0.14, b + 0.14, ANCIENT * 1.2)
    pl.disp(lambda P: -0.007 * (np.abs(np.sin((P[..., 0] + noise(P, 12, 2) * 0.05) * 95)) ** 0.5 - 0.5))
    vines = S.body("vines", rough(kn), mat("bark"), 0.0042, 10000, mossed(0.6), uv=6)
    return [("legs", S.body("trousers", s, mat("cloth"), 0.0085, 9000, soil, uv=5)), ("legs", S.body("leg_wraps", w, mat("leather"), 0.0058, 11000, soil, uv=5)), ("legs", vines),
            ("legs", on(vines, glowing("vine_light", li, 0.0024, 2000))), ("boots", S.body("knee_bark", pl, mat("bark"), 0.0045, 6000, mossed(0.5, 17), uv=5))]


def boots_4():
    s, rt, lv, paths = rooted_boots(0.1, LE * 0.7, LE_D, 4, 11, ANCIENT_L, (3, 6, 9, 11), 2, 1.15, 1.2, 0.7)
    pl, li = Sdf(), Sdf()
    for sx in (-1, 1):
        for i, (q, r) in enumerate(((0.3, 0.083), (0.5, 0.076), (0.7, 0.067))):  # bark over the shin, plate over plate
            c = shin(sx, q)
            e = Sdf().ell(c, (r, r * 1.05, 0.12))
            shell(pl, e, 0.0065, lambda P, c=c: np.maximum(P[..., 1] - c[1] + 0.03 + np.abs(P[..., 0] - c[0]) * 0.35, np.maximum(c[2] - 0.055 - 0.022 * np.cos(np.clip((P[..., 0] - c[0]) * 34, -1.5, 1.5)) - P[..., 2], P[..., 2] - c[2] - 0.05)), c - 0.14, c + 0.14, ANCIENT * (1.35 if i == 1 else 1.1), k=0.003)
            for x in (-0.025, 0.025):
                p = S.hit(pl, c, (x * 14 * sx, -1, 0.25))
                lit(li, pl, p, (0, 0, -1), 0.085, 0.005, 9 + i * 3 + int(x * 100), 0.5, 7)
    pl.disp(lambda P: -0.007 * (np.abs(np.sin((P[..., 0] + noise(P, 12, 2) * 0.05) * 95)) ** 0.5 - 0.5))
    floor_cut(li)
    shins = S.body("shin_bark", pl, mat("bark"), 0.0045, 12000, mossed(0.5, 17), uv=5)
    return [("boots", S.body("boots", s, mat("leather"), 0.0062, 14000, muddy, uv=4)), ("boots", S.body("boot_roots", rt, mat("bark"), 0.0046, 16000, lambda P, N, c: muddy(P, N, mossed()(P, N, c)), uv=5)),
            ("boots", shins), ("boots", on(shins, glowing("boot_light", li, 0.0024, 8000))), ("boots", lenses("boot_leaves", lv))]


def gloves_4():
    s = hands(LE_D * 1.35, 0.003)
    wrist(s, 0.7, 1.04, 0.049, 0.04, LE_D * 1.35)
    s.disp(lambda P: (fbm(P, 50, 3) - 0.5) * 0.002)
    b_, li, hs = Sdf(), Sdf(), []
    for sx in (-1, 1):
        p, n = back_of_hand(s, sx, 0.004, 0.018)
        b_.ell(p, (0.028, 0.037, 0.0115), frame(n, (0, 1, 0)), k=0.003, col=ANCIENT * 1.3)
        hs.append((p + n * 0.0075, 0.0105, RUNE_L))
        for k in range(8):  # root set round the stone
            a = k * math.pi / 4
            u = nrm(np.cross(n, V(0, 1, 0)))
            q = p + n * 0.009 + (V(0, 1, 0) * math.cos(a) + u * math.sin(a)) * 0.0115
            b_.ell(q, 0.0052, k=0.003, col=ANCIENT_L)
        for i in (-1.5, -0.5, 0.5, 1.5):
            f = [p + V(0, i * 0.013, -0.012), p + V(sx * 0.004, i * 0.0165, -0.032), p + V(-sx * 0.006, i * 0.0185, -0.05)]
            b_.chain([tuple(x) for x in f], [0.0072, 0.0062, 0.0026], k=0.004, col=ANCIENT_L)
            li.chain([tuple(x + n * r) for x, r in zip(f, (0.0066, 0.0058, 0.002))], [0.0026, 0.0024, 0.0008], k=0.001, col=PRIMAL_L * 0.92)
        b, c = joints(sx)[4:]
        R = frame(c - b)
        for i in range(7):  # gauntlet of pointed bark
            a = i * 2 * math.pi / 7
            u = R @ V(math.cos(a), math.sin(a), 0)
            side = R @ V(-math.sin(a), math.cos(a), 0)
            pts = [lerp(b, c, 1.0) + u * 0.0425, lerp(b, c, 0.86) + u * 0.051, lerp(b, c, 0.7) + u * 0.06, lerp(b, c, 0.56) + u * 0.071]
            for k in (-0.5, 0.5):
                b_.chain([tuple(x + side * k * w) for x, w in zip(pts, (0.012, 0.02, 0.018, 0.0))], [0.008, 0.0105, 0.009, 0.0014], k=0.008, col=ANCIENT * (1.3 if i % 2 else 1.05))
    b_.disp(lambda P: (fbm(P, 60, 3) - 0.5) * 0.004)
    bark = S.body("glove_bark", b_, mat("bark"), 0.003, 16000, mossed(0.45), uv=6)
    return [("glove", S.body("glove", s, mat("leather"), 0.0036, 14000, soil, uv=6)), ("glove", bark),
            ("glove", on(bark, glowing("glove_light", li, 0.0018, 4000))), ("glove", S.eyes("glove_stones", hs, mat("glow"), 10))]


# ------------------------------------------------------------------

def pieces(name, *f):
    return {"%s_%s" % (name, p): g for p, g in zip(("hood", "robe", "pants", "boots", "gloves"), f)}


SETS = {"druid_armor": pieces("druid_armor", hood_1, robe_1, pants_1, boots_1, gloves_1),
        "wildwood_druid": pieces("wildwood_druid", hood_2, robe_2, pants_2, boots_2, gloves_2),
        "ancient_druid": pieces("ancient_druid", D.druid_hood, robe_3, D.druid_pants, boots_3, gloves_3),
        "forestheart_druid": pieces("forestheart_druid", hood_4, robe_4, pants_4, boots_4, gloves_4)}

if __name__ == "__main__":
    M.keep_leaves()
    D.SETS = SETS
    D.TOTAL.update(druid_armor=19000, wildwood_druid=24000, ancient_druid=28000, forestheart_druid=33500)
    D.SHARE.update(boot_cords=1.7, glove_wrap=2.0, glove_silk=1.6, boot_silk=2.0, wraps=1.3, ancient_shoulder=3.6)
    old = D.weights
    D.weights = lambda kind, P: HS.weights("Hands", "", P) if kind == "glove" else old(kind, P)
    D.main()

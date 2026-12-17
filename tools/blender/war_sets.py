"""The iron line and the scout line in four tiers of five pieces (Content Bible v2, chapter 7), on the hero's bones
(Blender, headless). Rare = the Iron Guardian and the Forest Hunter of armor3d.py with gloves; below them plainer
kin, above them the same armour woken by the light of the forest.

Run:
  Blender -b --factory-startup --python tools/blender/war_sets.py -- [only=iron_armor] [look=/dir]
    -> assets/source_models/armor/<set>.gltf + textures/ (about 10 min a set);  look = check pictures only
"""
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import armor3d as D  # noqa: E402
import druid_sets as X  # noqa: E402
import gear_magic as M  # noqa: E402
import hero_sculpt as HS  # noqa: E402
import sculpt as S  # noqa: E402
from armor3d import FIBRE, IRON, IRON_L, LE, LE_D, LE_L, MOSS, MOSS_D, MOSS_L, SILK, dyed, floor_cut, forearm, joints, muddy, neck_hole, on_front, shell, shin, shoe, skirted, skull, sleeves, soil, steel, trousers, trunk  # noqa: E402
from arms3d import BONE, BONE_D, COPPER, LEAF, LEAF_D, RUNE, RUNE_L, WOOD, Loc, crystal, feather, frame, lash, leaf, lenses, teeth  # noqa: E402
from creatures import angle, band, folds, mat, mix, rag  # noqa: E402
from druid_sets import GOLDEN, PINE, PINE_D, back_of_hand, fingerless, hands, lames, lit, mossed, on, rough, wrist  # noqa: E402
from gear_magic import ANCIENT, ANCIENT_L, PRIMAL_L, glowing, petals  # noqa: E402
from sculpt import Sdf, V, fbm, lerp, noise, nrm, rgb, rot, smoothstep as ss  # noqa: E402

h = HS.h
CU = COPPER * 0.9
HARD = rgb("#5a3b28")
LINEN, LINEN_D = rgb("#6e624c"), rgb("#443a2a")
LIGHT = PRIMAL_L * 0.92
DEEP = dict(IRON=rgb("#4c584f"), IRON_L=rgb("#8b9a8d"), IRON_D=rgb("#2c342e"), BRASS=rgb("#b48d40"), MOSS=PINE * 1.15, MOSS_D=PINE_D, MOSS_L=rgb("#46553a"))  # the steel of the forest
NIGHT = dict(LE=rgb("#33271d"), LE_D=rgb("#1b1410"), LE_L=rgb("#5d4a33"), MOSS=rgb("#2c4232"), MOSS_D=rgb("#16231b"), MOSS_L=rgb("#4a5c3c"), GREY=rgb("#34383a"),
             WOLF=[rgb("#34383a"), rgb("#1f2224"), rgb("#565d5c"), rgb("#2a2d27"), rgb("#7a8078")])


def toned(f, pal, drop=(), only=None):
    """Runs a maker of armor3d.py in other colours, without some of its parts."""
    old = {k: getattr(D, k) for k in pal}
    for k, v in pal.items():
        setattr(D, k, v)
    out = []
    try:
        for kind, ob in f():
            n = ob.name.split(".")[0]
            if n in drop or (only is not None and n not in only):
                bpy.data.objects.remove(ob)
            else:
                out.append((kind, ob))
    finally:
        for k, v in old.items():
            setattr(D, k, v)
    return out


def cowl(col, dark, m="cloth", hem=0.01, name="cowl"):
    """A close cowl round the face (the hunter's cut)."""
    hd = skull(0.02, col)
    hd.ell(h + V(0, -0.004, -0.04), (0.098, 0.108, 0.104), k=0.05, col=col)
    hd.chain([tuple(h + V(0, 0.03, -0.1)), (0, 0.02, 1.5), (0, 0.02, 1.43)], [0.104, 0.14, 0.178], k=0.04, col=col)
    inner = skull(0.011, col)
    inner.ell(h + V(0, -0.004, -0.04), (0.085, 0.112, 0.1), k=0.05)
    inner.chain([tuple(h + V(0, 0.02, -0.1)), (0, 0.016, 1.5), (0, 0.018, 1.4)], [0.086, 0.117, 0.15], k=0.04)
    s = Sdf()
    s.ops += list(hd.ops)
    s.fn(inner.eval, (-0.2, -0.2, 1.35), (0.2, 0.2, 1.85), mode="-", k=0.003)
    s.ell(h + V(0, -0.13, -0.03), (0.07, 0.105, 0.1), k=0.015, mode="-")
    s.disp(lambda P: np.sin((P[..., 2] + np.abs(P[..., 0]) * 0.5) * 100 + noise(P, 9, 2) * 7) * 0.0028 * ss(h[2] - 0.04, h[2] - 0.12, P[..., 2]))
    s.clip(lambda P: 1.452 + 0.02 * np.cos(angle(P) * 2) + hem * np.abs(np.sin(angle(P) * 7)) - P[..., 2], k=0.004)
    return ("hood", S.body(name, s, mat(m), 0.0056, 15000, dyed(dark, 7, 0.6), uv=5)), hd


def padded(col=rgb("#3a3023"), name="padding"):
    s = trousers(col, 0.002)
    s.disp(lambda P: np.sin(P[..., 2] * 92 + noise(P, 9, 1) * 10) * 0.004)
    return ("legs", S.body(name, s, mat("cloth"), 0.0085, 9000, soil, uv=5))


def gauntlet(col, cuff=(0.78, 1.04, 0.0485, 0.04), rim=None):
    s = hands(col, 0.003)
    wrist(s, *cuff, col, rim)
    s.disp(lambda P: (fbm(P, 50, 3) - 0.5) * 0.002)
    return ("glove", S.body("glove", s, mat("leather"), 0.0036, 14000, soil, uv=6)), s


def knuckles(pl, s, sx, col, rim, w=0.027):
    """A plate over the back of the hand and lames over the fingers; returns its middle and its normal."""
    p, n = back_of_hand(s, sx, 0.004, 0.018)
    R = frame(n, (0, 1, 0))
    pl.ell(p, (w, 0.037, 0.0105), R, k=0.003, col=col)
    pl.ell(p - n * 0.002, (w + 0.003, 0.04, 0.0068), R, k=0.001, col=rim)
    for i in (-1.5, -0.5, 0.5, 1.5):
        for j, (z, dx, r) in enumerate(((-0.022, 0.003, 0.0098), (-0.036, 0.001, 0.0092), (-0.049, -0.006, 0.0082))):
            pl.ell(p + V(sx * dx, i * (0.0165 + 0.0012 * j), z), (r * 0.8, r, r * 1.05), k=0.0015, col=col * (1.0 if j % 2 else 1.12))
    return p, n


def belt_on(t, z=1.02, col=LE, m=IRON_L, w=0.024):
    s, me = Sdf(), Sdf()
    band(s, t, (0, 0, 1), z, w, 0.012, (-0.3, -0.3, z - 0.06), (0.3, 0.3, z + 0.06), col)
    for o in (w - 0.004, 0.004 - w):
        band(s, t, (0, 0, 1), z + o, 0.0028, 0.015, (-0.3, -0.3, z - 0.06), (0.3, 0.3, z + 0.06), LE_L, k=0.002)
    D.buckle(me, on_front(t, 0, z, 0.013), w + 0.008, m)
    return s, me


def strapped(s, me, m="plate"):
    return [("trunk", S.body("belt", s, mat("leather"), 0.0056, 12000, soil, uv=5, width=0.0016)), ("trunk", S.body("belt_buckle", me, mat(m), 0.0035, 2500, steel(0.3), uv=6))]


def coat(col, dark, z=0.68, grow=0.002, quilted=True):
    co = skirted(grow, col, z - 0.01, 0.204)
    if quilted:
        co.disp(HS.quilt)
    co.disp(folds(7, 0.008, 0.95, 0.7, 5))
    co.clip(rag(z, 0.016, 6, 4))
    co.clip(lambda P: 0.012 + np.clip(0.9 - P[..., 2], 0, 0.3) * 0.1 - np.abs(P[..., 0]) - np.clip(P[..., 2] - 0.9, 0, 1) * 4)
    neck_hole(co)
    return ("trunk", S.body("coat", co, mat("cloth"), 0.0075, 15000, dyed(dark, 5, 0.7), uv=5))


# ------------------------------------------------------------------ heavy

LO, HI = h + V(-0.16, -0.2, -0.2), h + V(0.16, 0.2, 0.24)


def cap(tier):
    """The helmets below the Guardian's: an iron cap on a leather coif, then one with cheeks and a comb."""
    out = []
    o = skull(0.032, IRON)
    i = skull(0.0195, IRON)
    if tier == 2:
        o.ell(h + V(0, -0.02, -0.035), (0.106, 0.112, 0.1), k=0.05, col=IRON)
        i.ell(h + V(0, -0.02, -0.035), (0.0955, 0.101, 0.112), k=0.05)
    y = lambda P: P[..., 1] - h[1]  # noqa: E731
    if tier == 1:
        low = lambda P: h[2] + 0.052 - 0.05 * ss(-0.06, 0.06, y(P))  # noqa: E731
        hole = lambda P: 0 * P[..., 0] + 1  # noqa: E731
    else:
        low = lambda P: h[2] - 0.085 + 0.035 * ss(0.0, 0.09, y(P)) + 0.02 * ss(-0.1, -0.04, y(P))  # noqa: E731
        hole = lambda P: np.maximum(np.maximum(np.abs(P[..., 0]) - lerp(0.058, 0.046, ss(0.0, -0.09, P[..., 2] - h[2])), P[..., 2] - h[2] - 0.034 + 0.2 * np.abs(P[..., 0])), y(P))  # noqa: E731
    s = Sdf()
    s.ops += list(o.ops)
    s.fn(i.eval, LO, HI, mode="-", k=0.002)
    s.clip(lambda P: low(P) - P[..., 2], k=0.002)
    s.fn(hole, LO, HI, mode="-", k=0.002)
    s.disp(lambda P: (noise(P, 34, 4) - 0.5) * 0.0022)
    out.append(("head", S.body("helm", s, mat("plate"), 0.0036, 24000, steel(0.6), uv=6, width=0.0016)))
    b = Sdf()
    shell(b, o, 0.0048, lambda P: np.maximum(np.abs(P[..., 2] - low(P) - 0.0065) - 0.0065, -hole(P)), LO, HI, CU)
    shell(b, o, 0.005, lambda P: np.maximum(np.abs(P[..., 0]) - (0.009 if tier == 1 else 0.0075), np.maximum(h[2] + 0.052 - P[..., 2], low(P) - P[..., 2])), LO, HI, CU)
    if tier == 1:
        shell(b, o, 0.0046, lambda P: np.maximum(np.abs(y(P) - 0.02) - 0.008, low(P) - P[..., 2]), LO, HI, CU * 0.9)
        p = [on_front(o, 0, h[2] + 0.066, 0.002), on_front(o, 0, h[2] + 0.045, 0.004), h + V(0, -0.133, 0.004), h + V(0, -0.137, -0.02)]
        b.chain([tuple(q) for q in p], [0.0085, 0.009, 0.0078, 0.0088], k=0.004, col=CU)
    else:
        shell(b, o, 0.0046, lambda P: np.maximum(np.abs(hole(P) - 0.0045) - 0.0045, np.maximum(y(P), low(P) - P[..., 2])), LO, HI, CU)
        p = [on_front(o, 0, h[2] + 0.07, 0.003), on_front(o, 0, h[2] + 0.04, 0.004), h + V(0, -0.137, 0.01), h + V(0, -0.139, -0.024)]
        b.chain([tuple(q) for q in p], [0.008, 0.0115, 0.0085, 0.0078], k=0.005, col=CU)
        for q in np.linspace(-0.085, 0.125, 9):  # a low comb
            pp = S.hit(o, h + V(0, 0, 0.04), (0, q * 9, 1.0 - abs(q) * 4))
            b.ell(pp, (0.0065, 0.016, 0.0135), k=0.006, col=CU)
    for sx in (-1, 1):
        for a in (30, 62, 94, 126, 158):
            r = math.radians(a)
            z = 0.012 + (0.04 - 0.05 * float(ss(-0.06, 0.06, np.array(-math.cos(r) * 0.11))) if tier == 1 else 0.034)
            b.ell(S.hit(o, h + V(0, 0, z + 0.006), (sx * math.sin(r), -math.cos(r), 0)), 0.0056, k=0.002, col=IRON_L)
    out.append(("head", S.body("helm_brass", b, mat("plate"), 0.0032, 14000, steel(0.4), uv=7, width=0.004)))
    if tier == 1:
        out.append(cowl(LE * 0.95, LE_D, "leather", 0.0, "coif")[0])
    else:  # two short prongs of hardwood: the crown to come
        it = []
        for sx in (-1, 1):
            root = S.hit(o, h + V(0, 0, 0.07), (sx, -0.12, 0.45))
            it += D.branch(root - V(sx * 0.006, 0, 0), (sx, -0.05, 0.7), 0.085, 0.0135, 1, 4, HARD * 0.8, HARD * 1.7, spread=0.5)
        out.append(("head", S.spikes("prongs", it, mat("wood"), seg=8, steps=4)))
        out += toned(D.iron_helmet, {}, only=("aventail",))
    return out


def breastplate(low, cut, rim, tone=0.6, tr=0.0, waist=0):
    """A plain breast plate with its border (and a small tree, and lames at the waist)."""
    base = trunk(0.021, IRON)
    base.ell((0, -0.06, 1.3), (0.12, 0.105, 0.13), k=0.08, col=IRON)
    pl, br = Sdf(), Sdf()
    lo, hi = V(-0.3, -0.3, 0.9), V(0.3, 0.3, 1.6)
    top = lambda P: 1.42 - 0.05 * ss(0.11, 0.03, np.abs(P[..., 0])) * (P[..., 1] < 0.02)  # noqa: E731
    bot = lambda P: low - 0.03 * ss(0.12, 0.0, np.abs(P[..., 0]))  # noqa: E731
    arm = lambda P: cut - np.sqrt(((np.abs(P[..., 0]) - 0.235) * 0.95) ** 2 + ((P[..., 2] - 1.4) * 0.72) ** 2)  # noqa: E731
    plate = lambda P: np.maximum(np.maximum(P[..., 2] - top(P), bot(P) - P[..., 2]), arm(P))  # noqa: E731
    shell(pl, base, 0.0055, plate, lo, hi, IRON)
    shell(br, base, 0.0076, lambda P: np.maximum(np.abs(plate(P) + 0.0055) - 0.0055, plate(P)), lo, hi, rim)
    for i in range(waist):
        z0 = low - 0.018 - i * 0.042
        b2 = trunk(0.017 - i * 0.001, IRON)
        shell(pl, b2, 0.0045, lambda P, z0=z0: np.abs(P[..., 2] - z0 + 0.03 * ss(0.12, 0.0, np.abs(P[..., 0]))) - 0.0255, lo, hi, IRON * (0.92 if i % 2 else 1.04), off=0.0022 * (i % 2))
        for sx in (-1, 1):
            br.ell(S.hit(b2, (0, 0.01, z0 - 0.005), (sx, -0.75, 0)), 0.0062, k=0.002, col=rim)
    for sx in (-1, 1):
        for x, z in ((0.095, 1.395), (0.122, low + 0.012), (0.05, low - 0.006)):
            br.ell(on_front(base, sx * x, z, 0.006), 0.0066, k=0.002, col=IRON_L)
    if tr:
        D.tree(br, base, (0, 1.29), tr, 0.0068, rim, 0.005)
    pl.disp(lambda P: (noise(P, 26, 4) - 0.5) * 0.003 - 0.004 * ss(0.012, 0.0, np.abs(P[..., 0])) * (P[..., 1] < 0))
    return [("trunk", S.body("plates", pl, mat("plate"), 0.0048, 24000, steel(tone), uv=5, width=0.0016)), ("trunk", S.body("plate_brass", br, mat("plate"), 0.0037, 20000, steel(0.4), uv=7, width=0.0016))]


def spaulders(n, r0, col, rim, m="plate", k=None):
    out = []
    for sx in (-1, 1):
        pa = Sdf()
        for i in range(n):
            D.pauldron_lame(pa, sx, i, r0, 0.036, rim, col * (1.06 if i % 2 else 0.96))
            a = joints(sx)[3] + nrm(V(sx * 0.42, 0, -1)) * 0.036 * i
            e = Sdf().ell(a + V(sx * 0.008, 0.002, -0.004), (r0 - 0.009 * i,) * 3)
            for yy in (-0.8, 0.8):
                pa.ell(S.hit(e, a, (sx, yy, 0.2)), 0.006, k=0.002, col=k if k is not None else rim)
        pa.disp(lambda P: (noise(P, 28, 4) - 0.5) * 0.002)
        out.append(("pauldron", S.body("pauldron", pa, mat(m), 0.0046, 16000, steel(0.55) if m == "plate" else dyed(LE_D, 12, 0.6), uv=5, width=0.0016)))
    return out


def chest_i1():
    out = [coat(LINEN * 0.95, LINEN_D, 0.69), ("sleeve", S.body("sleeves", sleeves(LINEN * 0.95), mat("cloth"), 0.0066, 12000, dyed(LINEN_D, 6, 0.75), uv=5))]
    je = skirted(0.0105, LE, 0.79, 0.207)  # a leather jerkin cut into flaps
    je.clip(lambda P: 0.8 - P[..., 2], k=0.002)
    je.clip(lambda P: 0.006 + np.clip(0.97 - P[..., 2], 0, 0.3) * 0.035 - np.abs(np.mod(angle(P, (0, 0.01)) + 0.35, 0.7) - 0.35) * 0.19 - np.clip(P[..., 2] - 0.97, 0, 1) * 4, k=0.002)
    neck_hole(je, (0.085, 0.118, 0.1))
    rough(je, 40, 0.003)
    out.append(("trunk", S.body("jerkin", je, mat("leather"), 0.0052, 22000, dyed(LE_D, 8, 0.7), uv=5)))
    out += breastplate(1.2, 0.108, CU, 0.75)
    t = skirted(0.0175, LE, 0.79, 0.21, inner=False)
    s, me = belt_on(t, 1.03, LE_D * 1.6, CU)
    D.pouch(s, me, (0.16, -0.09, 0.95), (0.04, 0.028, 0.048), 58, LE)
    out += strapped(s, me)
    out += spaulders(2, 0.099, LE * 1.05, CU, "leather")
    br = forearm(0.34, 0.95, 0.056, 0.043, LE, LE_L)
    for sx in (-1, 1):
        b, c = joints(sx)[4:]
        for q in (0.48, 0.64, 0.8):
            r = lerp(0.058, 0.046, q)
            br.ell(lerp(b, c, q), (r, r, 0.0055), frame(c - b), k=0.002, col=LE_D * 1.6)
    out.append(("bracer", S.body("bracers", br, mat("leather"), 0.005, 9000, soil, uv=5)))
    return out


def knee(pl, br, b, sx, col, rim):
    k = b + V(0, -0.014, 0.0)
    pl.ell(k, (0.07, 0.073, 0.06), k=0.006, col=col)
    pl.cone(k + V(0, -0.064, 0.03), k + V(0, -0.069, -0.03), 0.011, 0.01, k=0.02, col=col * 1.15)
    pl.ell(k + V(0, 0.045, 0), (0.1, 0.05, 0.09), k=0.004, mode="-")
    for z in (0.036, -0.036):
        br.ell(k + V(0, 0, z), (0.061, 0.063, 0.0062), k=0.003, col=rim)
    br.ell(k + V(0, 0.047, 0), (0.1, 0.05, 0.09), k=0.003, mode="-")


def legs_i1():
    pl, br, st = Sdf(), Sdf(), Sdf()
    for sx in (-1, 1):
        a, b, _ = joints(sx)[:3]
        knee(pl, br, b, sx, IRON, CU)
        st.ell(b + V(0, 0.012, 0.0), (0.067, 0.069, 0.013), k=0.003, col=LE)
        lash(st, lerp(a, b, 0.5), lerp(a, b, 0.62), 0.081, LE * 0.9, 0.018, 0.0036, rb=0.077)
    return [padded(), ("legs", S.body("knee_cops", pl, mat("plate"), 0.0046, 7000, steel(0.65), uv=5)), ("legs", S.body("knee_rims", br, mat("plate"), 0.0038, 4000, steel(0.4), uv=6)), ("legs", S.body("leg_straps", st, mat("leather"), 0.0055, 7000, soil, uv=5))]


def greave(pl, br, sx, col, rim, top=0.45, wide=1.5):
    c = Sdf().chain([shin(sx, 0.02), shin(sx, 0.36), shin(sx, 0.65), shin(sx, 0.95)], [0.072, 0.074, 0.06, 0.052], k=0.015)
    cx = shin(sx, 0.4)
    an = lambda P: np.abs(angle(P, (cx[0], cx[1] + 0.006)))  # noqa: E731
    w = lambda P: np.maximum((an(P) - wide) * 0.06, np.maximum(P[..., 2] - top + 0.03 * np.clip(an(P), 0, 1.6), 0.13 - P[..., 2]))  # noqa: E731
    lo, hi = V(cx[0] - 0.12, -0.15, 0.08), V(cx[0] + 0.12, 0.15, 0.52)
    shell(pl, c, 0.0048, w, lo, hi, col, off=0.005)
    shell(br, c, 0.0066, lambda P: np.maximum(np.abs(w(P) + 0.005) - 0.005, w(P)), lo, hi, rim, off=0.005)
    return c, an, w, lo, hi


def boots_i(tier):
    s, pl, br = Sdf(), Sdf(), Sdf()
    col = LE * 0.95 if tier == 1 else LE_D * 1.5
    for sx in (-1, 1):
        s.chain([shin(sx, 0.2), shin(sx, 0.36), shin(sx, 0.65), shin(sx, 0.97)], [0.07, 0.069, 0.055, 0.048], k=0.015, col=col)
        g = shoe(s, sx, col, LE_D)
        c, an, w, lo, hi = greave(pl, br, sx, IRON if tier == 1 else HARD * 1.25, CU if tier == 1 else IRON * 1.2, 0.43, 1.15 if tier == 1 else 1.75)
        for q in (0.34, 0.56, 0.78) if tier == 1 else (0.28, 0.5, 0.72):
            s.ell(shin(sx, q) + V(0, 0.004, 0), (0.0815 - 0.02 * q, 0.0825 - 0.02 * q, 0.0095), k=0.003, col=LE_L * (0.8 if tier == 1 else 0.6))
        if tier == 2:
            for q in (0.25, 0.5, 0.77):  # iron bands over the splints
                z = shin(sx, q)[2]
                shell(br, c, 0.0072, lambda P, z=z: np.maximum(np.abs(P[..., 2] - z) - 0.008, w(P)), lo, hi, IRON * 1.1, off=0.005)
            f = Sdf()
            shoe(f, sx, IRON, IRON)
            shell(br, f, 0.0045, lambda P: np.maximum(P[..., 1] - g[1] + 0.105 + 0.5 * np.abs(P[..., 0] - g[0]), 0.02 - P[..., 2]), g + V(-0.1, -0.24, 0), g + V(0.1, 0.1, 0.15), IRON * 1.1, off=0.004)
    if tier == 2:
        pl.disp(lambda P: 0.0042 * ss(0.12, 0.03, np.abs(np.mod(np.arctan2(np.abs(P[..., 0]) - 0.105, -P[..., 1]) / 0.42, 1) - 0.5)) + (noise(P * V(1, 1, 0.1), 90, 2) - 0.5) * 0.002)
    else:
        pl.disp(lambda P: (noise(P, 26, 4) - 0.5) * 0.003)
    floor_cut(s)
    return [("boots", S.body("boots", s, mat("leather"), 0.0062, 13000, muddy, uv=4)), ("boots", S.body("greaves", pl, mat("plate" if tier == 1 else "wood"), 0.0044, 12000, (lambda P, N, c: muddy(P, N, steel(0.65)(P, N, c))) if tier == 1 else muddy, uv=5)),
            ("boots", S.body("greave_rims", br, mat("plate"), 0.0038, 10000, steel(0.45), uv=6, width=0.004))]


def gloves_i1():
    return [gauntlet(LE, (0.76, 1.04, 0.0505, 0.04), CU)[0]]


def chest_i2():
    out = toned(D.iron_chestplate, dict(MOSS=rgb("#54402c"), MOSS_D=rgb("#2c2016"), BRASS=CU), only=("coat", "mail", "mail_sleeves"))
    out += breastplate(1.2, 0.098, CU, 0.6, 0.105, 4)
    t = skirted(0.0175, LE, 0.75, 0.212, inner=False)
    s, me = belt_on(t, 1.02, LE, CU)
    out += strapped(s, me)
    wo, st = Sdf(), Sdf()  # hardwood splints hang from the belt
    for i in range(14):
        a = (i + 0.5) * 2 * math.pi / 14 - math.pi
        if abs(a) < 0.3:
            continue
        zb = 0.775 + 0.012 * (i % 2)
        w = lambda P, a=a, zb=zb: np.maximum((np.abs(np.mod(angle(P, (0, 0.012)) - a + math.pi, 2 * math.pi) - math.pi) - 0.19) * 0.19, np.maximum(P[..., 2] - 0.99, zb - P[..., 2]))  # noqa: E731
        shell(wo, t, 0.0055, w, (-0.3, -0.3, 0.7), (0.3, 0.3, 1.03), HARD * (1.35 if i % 2 else 1.1), k=0.002, off=0.004)
        u = V(math.sin(a), -math.cos(a), 0)
        for z in (0.93, 0.83):
            st.ell(S.hit(t, (0, 0.012, z), u) + u * 0.0095, 0.0062, k=0.002, col=CU)
    for z in (0.93, 0.83):
        shell(st, t, 0.0035, lambda P, z=z: np.maximum(np.abs(P[..., 2] - z) - 0.0105, 0.045 - np.abs(P[..., 0]) - (P[..., 1] > 0)), (-0.3, -0.3, 0.7), (0.3, 0.3, 1.03), LE_D * 1.5, off=0.0095)
    wo.disp(lambda P: (noise(P * V(1, 1, 0.1), 90, 2) - 0.5) * 0.002)
    out += [("trunk", S.body("splints", wo, mat("wood"), 0.0046, 18000, soil, uv=5)), ("trunk", S.body("splint_straps", st, mat("leather"), 0.0042, 10000, soil, uv=6))]
    out += spaulders(3, 0.102, IRON, CU, k=IRON_L)
    va = forearm(0.3, 0.97, 0.059, 0.045, HARD * 1.25, IRON * 1.2)
    va.disp(lambda P: 0.003 * ss(0.2, 0.05, np.abs(np.mod(np.arctan2(np.abs(P[..., 0]) - 0.28, P[..., 1]) / 0.6, 1) - 0.5)))
    for sx in (-1, 1):
        b, c = joints(sx)[4:]
        for q, r in ((0.5, 0.057), (0.75, 0.0515)):
            va.ell(lerp(b, c, q), (r, r, 0.0075), frame(c - b), k=0.002, col=LE_L)
        va.ell(b + V(sx * 0.004, 0.008, 0), (0.057, 0.059, 0.044), k=0.004, col=IRON)
    return out + [("bracer", S.body("vambraces", va, mat("wood"), 0.0046, 14000, soil, uv=5))]


def legs_i2():
    pl, br, st, wo = Sdf(), Sdf(), Sdf(), Sdf()
    for sx in (-1, 1):
        a, b, _ = joints(sx)[:3]
        knee(pl, br, b, sx, IRON, CU)
        th = Sdf().chain([a + V(0, 0.01, 0.0), lerp(a, b, 0.3) + V(sx * 0.008, 0.006, 0), lerp(a, b, 0.7), b + V(0, -0.006, 0)], [0.088, 0.089, 0.077, 0.069], k=0.03)
        cx = a[0] + sx * 0.005
        lo, hi = V(min(0, sx * 0.24), -0.15, 0.4), V(max(0, sx * 0.24), 0.15, 0.85)
        for j in range(5):  # splints round the thigh
            w = lambda P, j=j, cx=cx, sx=sx: np.maximum((np.abs(angle(P, (cx, 0.0)) - sx * (0.35 + (j - 2) * 0.5)) - 0.21) * 0.085, np.abs(P[..., 2] - 0.685 - 0.012 * (j % 2)) - 0.085)  # noqa: E731
            shell(wo, th, 0.005, w, lo, hi, HARD * (1.35 if j % 2 else 1.1), k=0.002, off=0.005)
        for q in (0.35, 0.68):
            st.ell(lerp(a, b, q) + V(sx * 0.005, 0.007, 0), (0.1 - 0.012 * q, 0.1 - 0.012 * q, 0.0095), k=0.003, col=LE)
        st.ell(b + V(0, 0.012, 0.0), (0.067, 0.069, 0.013), k=0.003, col=LE)
    wo.disp(lambda P: (noise(P * V(1, 1, 0.1), 90, 2) - 0.5) * 0.002)
    return [padded(rgb("#2f2a22")), ("legs", S.body("thigh_splints", wo, mat("wood"), 0.0046, 12000, soil, uv=5)), ("legs", S.body("knee_cops", pl, mat("plate"), 0.0046, 7000, steel(0.55), uv=5)), ("legs", S.body("knee_rims", br, mat("plate"), 0.0038, 4000, steel(0.4), uv=6)),
            ("legs", S.body("leg_straps", st, mat("leather"), 0.0055, 6000, soil, uv=5))]


def gloves_iron(tier):
    gl, s = gauntlet(LE_D * 1.5, (0.8, 1.04, 0.0465, 0.04))
    iron, rim = {2: (IRON, CU), 3: (IRON, D.BRASS), 4: (DEEP["IRON"], DEEP["BRASS"])}[tier]
    pl, li, parts, hs = Sdf(), Sdf(), [], []
    for sx in (-1, 1):
        p, n = knuckles(pl, s, sx, iron, rim)
        b, c = joints(sx)[4:]
        R = frame(c - b)
        if tier > 2:  # a flared cuff
            for (q0, r0), (q1, r1) in (((0.62, 0.068), (0.84, 0.0545)), ((0.84, 0.0545), (1.0, 0.0475))):
                pl.cone(lerp(b, c, q0), lerp(b, c, q1), r0, r1, k=0.002, col=iron)
            pl.cone(lerp(b, c, 0.5), lerp(b, c, 0.66), 0.07, 0.058, k=0.002, mode="-")
            for q, r in ((0.655, 0.067), (0.85, 0.057), (0.99, 0.05)):
                pl.ell(lerp(b, c, q), (r, r, 0.006), R, k=0.002, col=rim)
            pl.cone(lerp(b, c, 0.45), lerp(b, c, 0.75), 0.064, 0.05, k=0.002, mode="-")
        else:
            wrist(pl, 0.84, 1.0, 0.051, 0.0455, iron, rim)
        if tier == 3:
            parts.append((p + n * 0.004, n, 0.0175, 0.0115, RUNE, RUNE_L))
            pl.ell(p + n * 0.008, (0.0155, 0.0155, 0.005), frame(n), k=0.002, col=rim)
        if tier == 4:
            pl.ell(p + n * 0.008, (0.016, 0.016, 0.006), frame(n), k=0.002, col=rim)
            hs.append((p + n * 0.0095, 0.0105, PRIMAL_L))
            for i in range(6):  # thorns of bark round the cuff, light between them
                a = i * math.pi / 3 + 0.3
                u = R @ V(math.cos(a), math.sin(a), 0)
                parts.append(([tuple(lerp(b, c, 0.95) + u * 0.047), tuple(lerp(b, c, 0.74) + u * 0.06), tuple(lerp(b, c, 0.52) + u * 0.078)], [0.009, 0.0095, 0.001], ANCIENT * 1.2, BONE * 0.9))
                a += math.pi / 6
                u = R @ V(math.cos(a), math.sin(a), 0)
                li.chain([tuple(lerp(b, c, 0.95) + u * 0.0495), tuple(lerp(b, c, 0.82) + u * 0.0565), tuple(lerp(b, c, 0.69) + u * 0.0655)], [0.0018, 0.0038, 0.0012], k=0.001, col=LIGHT)
            for i in (-1.5, -0.5, 0.5, 1.5):
                li.chain([tuple(p + n * 0.008 + V(0, i * 0.009, -0.01)), tuple(p + n * 0.0075 + V(sx * 0.003, i * 0.0165, -0.022)), tuple(p + n * 0.0065 + V(sx * 0.001, i * 0.0178, -0.037))], [0.002, 0.0028, 0.001], k=0.001, col=LIGHT)
    pl.disp(lambda P: (noise(P, 40, 4) - 0.5) * 0.0014)
    plate = S.body("glove_plates", pl, mat("plate"), 0.0032, 20000, steel(0.5), uv=6, width=0.0016)
    out = [gl, ("glove", plate)]
    if tier == 3:
        out.append(("glove", crystal("glove_gems", parts)))
    if tier == 4:
        out += [("glove", S.spikes("glove_thorns", parts, mat("bark"), seg=7, steps=3)), ("glove", on(plate, glowing("glove_light", li, 0.0018, 4000))), ("glove", S.eyes("glove_stones", hs, mat("glow"), 10))]
    return out


def helm_i4():
    """The Guardian's helmet under the great antlers, its eyes ringed with light."""
    out = toned(D.iron_helmet, DEEP, ("crown",))
    o = skull(0.027, IRON)
    o.ell(h + V(0, -0.024, -0.035), (0.096, 0.107, 0.108), k=0.05)
    it, gl, hs, fl, lv = [], Sdf(), [], [], []
    g = np.random.default_rng(5)
    ro = Sdf()
    for sx in (-1, 1):
        root = S.hit(o, h + V(0, 0.0, 0.085), (sx, -0.2, 0.3)) - V(sx * 0.008, 0, 0)
        items, beam, rr = X.crown(root, sx)
        it += items
        for side, k0 in ((-1, 0), (1, 1)):
            path = S.spline([[*p, x] for p, x in zip(beam, rr)], 4)[2 + 2 * k0:15 - k0]
            gl.chain([(x, y + side * (w * 0.93) + 0.0016 * math.sin(i * 1.7), z) for i, (x, y, z, w) in enumerate(path)], [0.0052 * (1 - 0.8 * i / len(path)) for i in range(len(path))], n=2, k=0.002, col=LIGHT)
        for k in range(5):  # roots grip the helmet
            a = -1.9 + k * 0.95
            pts = [S.hit(o, h + V(0, 0, 0.06), nrm(V(sx * 0.9, math.sin(a) * q - 0.12, 0.42 + math.cos(a) * q))) for q in (0.0, 0.35, 0.7, 1.0)]
            ro.chain([tuple(p) for p in pts], [0.014, 0.0105, 0.0075, 0.002], k=0.006, col=ANCIENT_L)
        for p, n, r in ((root + V(sx * 0.01, -0.02, 0.0), V(sx * 0.5, -1, 0.2), 0.027), (beam[1] + V(0, -0.015, 0), V(sx * 0.2, -1, 0.4), 0.024)):
            fl += petals(p, n, r, 5, cup=0.35, turn=r * 90)
            hs.append((p + nrm(n) * 0.005, 0.0052, RUNE_L))
        for _ in range(4):
            d = nrm(V(sx * g.uniform(0.2, 1), g.uniform(-1, 0.6), g.uniform(-0.5, 0.6)))
            lv.append(leaf(root + d * 0.008, d, (0, 0, 1), g.uniform(0.045, 0.062), 0.013, LEAF_D, lerp(LEAF, GOLDEN, g.random() * 0.7), (0, 0, -0.01)))
    q = on_front(o, 0, h[2] + 0.082, 0.004)
    ro.ell(q, (0.019, 0.01, 0.023), k=0.006, col=ANCIENT_L)
    out += [("head", S.spikes("antlers", it, mat("bone"), seg=8, steps=4)), ("head", glowing("antler_light", gl, 0.0022, 3000)), ("head", S.body("helm_roots", rough(ro), mat("bark"), 0.003, 10000, mossed(), uv=6)),
            ("head", lenses("hood_leaves", lv + fl)), ("head", S.eyes("buds", hs + [(q + V(0, -0.007, 0), 0.0135, PRIMAL_L)], mat("glow"), 10))]
    return out


def chest_i4():
    out = toned(D.iron_chestplate, DEEP, ("pauldron", "bear", "bear_teeth", "bear_eyes", "thorns", "heart", "cape"))
    base = trunk(0.021, IRON)
    base.ell((0, -0.06, 1.3), (0.12, 0.105, 0.13), k=0.08, col=IRON)
    li, ro = Sdf(), Sdf()
    cz, size = 1.288, 0.128
    for ln in D.TREE:  # the brass tree has light for sap
        for sx in ((1, -1) if any(x for x, _ in ln) else (1,)):
            pts = [tuple(on_front(base, sx * x * size, cz + y * size, 0.0122)) for x, y in ln]
            n = len(pts) - 1
            li.chain(pts, [0.0044 * (1.1 - 0.75 * i / n) for i in range(n + 1)], n=4, k=0.002, col=LIGHT)
    core = M.heart(on_front(base, 0, cz, 0.01), 0.03, ro, ANCIENT_L, 0)
    brass = next(ob for k, ob in out if ob.name.startswith("plate_brass"))
    out += [("trunk", on(brass, glowing("tree_light", li, 0.0022, 8000))), ("trunk", core), ("trunk", S.body("heart_cage", rough(ro), mat("bark"), 0.003, 5000, mossed(), uv=6))]
    it, eyes, tt, lv, fl = [], [], [], [], []
    g = np.random.default_rng(12)
    R0, STEP = 0.124, 0.041
    for sx in (-1, 1):
        pa, es = Sdf(), []
        d = nrm(V(sx * 0.42, 0, -1))
        for i in range(4):
            es.append(D.pauldron_lame(pa, sx, i, R0, STEP, DEEP["BRASS"], DEEP["IRON"] * (1.08 if i % 2 else 0.96), 0.002))
        host = S.body("great_pauldron", pa, mat("plate"), 0.0046, 24000, steel(0.4), uv=5, width=0.0016)
        out.append(("pauldron", host))
        sl = Sdf()
        for j in range(3):  # light falls from under every plate
            c, e = es[j][0], es[j + 1][1]
            q = lambda P, c=c: (P - c) @ d - 0.028 - 0.012 * np.cos(np.clip((P[..., 1] - c[1]) * 12, -1.5, 1.5))  # noqa: E731
            shell(sl, e, 0.0035, lambda P, q=q: np.maximum(np.abs(q(P) - 0.005 + 0.004 * noise(P, 34, 3)) - 0.0012 - 0.005 * noise(P, 22, 8), 0.114 - P[..., 0] * sx), c - 0.16, c + 0.16, LIGHT, k=0.002, off=0.0035)
        out.append(("pauldron", on(host, glowing("shoulder_light", sl, 0.0024, 14000))))
        be = Sdf()  # a bear keeps watch on each shoulder
        L = Loc(be, (sx * 0.232, -0.014, 1.53), rot(z=38 * sx) @ rot(x=12), 0.74)
        D.bear_head(L, DEEP["IRON"] * 0.98, DEEP["IRON_D"])
        L.cone((0, 0.03, -0.075), (0, -0.15, -0.112), 0.074, 0.043, k=0.02, col=DEEP["IRON"] * 0.98)  # a jaw that holds
        L.box((0, -0.16, -0.071), (0.075, 0.075, 0.0085), rot(x=9), k=0.006, mode="-")
        be.disp(lambda P: np.sin((P[..., 1] * 1.2 + P[..., 2] * 0.5) * 380 + noise(P, 30, 3) * 12) * 0.001)
        out.append(("pauldron", S.body("bear", be, mat("plate"), 0.0036, 18000, steel(0.4), uv=7, width=0.0016)))
        tt += teeth(Loc(be, L.p((0, 0.035, -0.008)), L.R, 0.74), BONE_D, BONE)
        eyes += [(L.p((s_ * 0.05, -0.108, 0.028)), 0.0115, PRIMAL_L) for s_ in (-1, 1)] + [(L.p((0, -0.1, -0.088)), 0.026, PRIMAL_L), (L.p((0, -0.05, -0.085)), 0.03, PRIMAL_L)]
        e0, c0 = es[0][1], es[0][0]
        for y, L_, w in ((-0.45, 0.13, 0.0145), (0.1, 0.23, 0.018), (0.6, 0.16, 0.015)):  # young antlers behind it
            p = S.hit(e0, c0, nrm(V(sx * 0.5, y + 0.25, 0.75)))
            d0 = nrm(V(sx, y * 0.7, 0.35))
            it.append(([tuple(p), tuple(p + d0 * L_ * 0.45 + V(0, 0, L_ * 0.1)), tuple(p + d0 * L_ * 0.68 + V(0, 0, L_ * 0.5)), tuple(p + d0 * L_ * 0.6 + V(0, 0.01, L_))], [w, w * 0.85, w * 0.55, 0.001], ANCIENT * 1.35, BONE))
            fl += petals(p + V(sx * 0.008, -0.01, 0.01), V(sx * 0.6, -0.4, 0.7), 0.027, 5, cup=0.4, turn=y * 5)
            eyes.append((p + V(sx * 0.012, -0.013, 0.016), 0.005, RUNE_L))
        lv += X.fringe(es[3][1], es[3][0], d, sx, g, (0.075, 0.105), (0.018, 0.023), c1=LEAF * 1.1, drop=-0.004)
    out += [("pauldron", S.spikes("bear_teeth", tt, mat("bone"), seg=5, steps=2)), ("pauldron", S.eyes("bear_eyes", eyes, mat("glow"), 10)), ("pauldron", S.spikes("shoulder_branches", it, mat("bone"), seg=7, steps=3)),
            ("pauldron", lenses("shoulder_leaves", lv + fl))]
    ob = D.cape(PINE, PINE_D, MOSS * 0.9, 0.24)
    return out + [("cape", ob), ("cape", X.back_tree(ob))]


def legs_i4():
    out = toned(D.iron_leggings, DEEP)
    li = Sdf()
    for sx in (-1, 1):
        a, b, _ = joints(sx)[:3]
        k = b + V(0, -0.014, 0)
        li.ell(k + V(0, -0.082, 0.0), (0.0062, 0.005, 0.022), k=0.001, col=LIGHT)
        for s_ in (-1, 1):
            li.chain([tuple(k + V(s_ * 0.003, -0.082, 0.006)), tuple(k + V(s_ * 0.02, -0.076, 0.022)), tuple(k + V(s_ * 0.034, -0.067, 0.032))], [0.0028, 0.0026, 0.001], k=0.002, col=LIGHT)
    return out + [("legs", glowing("knee_light", li, 0.002, 2500))]


def boots_i4():
    out = toned(D.iron_boots, DEEP)
    li, rt, lv = Sdf(), Sdf(), []
    g0 = np.random.default_rng(4)
    for sx in (-1, 1):
        c = Sdf().chain([shin(sx, 0.02), shin(sx, 0.36), shin(sx, 0.65), shin(sx, 0.95)], [0.072, 0.074, 0.06, 0.052], k=0.015)
        cx = shin(sx, 0.4)
        f = lambda x, z, o=0.0145: S.hit(c, (cx[0] + x, 0, z), (0, -1, 0)) + V(0, -o, 0)  # noqa: E731,B023
        li.chain([tuple(f(0.0012 * math.sin(i * 2), z)) for i, z in enumerate(np.linspace(0.43, 0.15, 9))], [0.0036 * (1.15 - 0.6 * i / 8) for i in range(9)], k=0.002, col=LIGHT)
        for s_ in (-1, 1):
            for z in (0.37, 0.3, 0.23):
                li.chain([tuple(f(0, z - 0.02, 0.0135)), tuple(f(s_ * 0.016, z, 0.0115)), tuple(f(s_ * 0.028, z + 0.02, 0.0108))], [0.0034, 0.003, 0.0008], k=0.002, col=LIGHT)
        g = V(*joints(sx)[2]) * V(1, 1, 0)
        for i in range(3):  # roots climb from the sole
            pts = []
            for j in range(9):
                q, a = 0.97 - 0.085 * j, i * 2.094 + 0.6 + j * 0.6 * sx
                r = lerp(0.056, 0.084, j / 8) + 0.003
                pts.append(tuple(shin(sx, q) + V(math.cos(a) * r, math.sin(a) * r, 0)))
            rt.chain([tuple(g + V((pts[0][0] - g[0]) * 1.1, (pts[0][1] - g[1]) * 1.1, 0.012))] + pts, [0.0115] + [0.0092 - 0.0008 * j for j in range(9)], k=0.006, col=ANCIENT_L)
            for j in (3, 6, 8):
                p = V(*pts[j])
                n = nrm((p - shin(sx, 0.5)) * V(1, 1, 0))
                lv.append(leaf(p, n * 0.5 + V(-n[1], n[0], 0.7) * sx, n, g0.uniform(0.036, 0.052), 0.012, LEAF_D, lerp(LEAF, GOLDEN, g0.random() * 0.7), n * 0.008))
    floor_cut(rough(rt, 45, 0.003))
    return out + [("boots", glowing("greave_light", li, 0.002, 4000)), ("boots", S.body("boot_roots", rt, mat("bark"), 0.0046, 11000, lambda P, N, c: muddy(P, N, mossed()(P, N, c)), uv=5)), ("boots", lenses("boot_leaves", lv))]


# ------------------------------------------------------------------ light

def hood_s1():
    c, hd = cowl(LE_L * 0.72, LE_D * 1.4, "leather", 0.0)
    e = Sdf()  # a stitched border and a cord
    for a in np.linspace(0.35, 2 * math.pi - 0.35, 30):
        p = h + V(math.sin(a) * 0.078, -0.11, -0.03 + math.cos(a) * 0.11)
        q = S.hit(hd, p * V(1, 0, 1) + V(0, h[1] + 0.02, 0), (0, -1, 0))
        u = V(math.sin(a), 0, math.cos(a))
        e.cone(q - u * 0.004, q + u * 0.007, 0.0021, k=0.001, col=FIBRE)
    t = trunk(0.02, LE)
    for sx in (-1, 1):
        e.chain([tuple(on_front(t, sx * 0.03, 1.455, 0.012)), tuple(on_front(t, sx * 0.035, 1.4, 0.016)), tuple(on_front(t, sx * 0.03, 1.345 - 0.02 * (sx > 0), 0.012))], [0.0034, 0.003, 0.0046], k=0.002, col=FIBRE)
    return [c, ("hood", S.body("hood_cord", e, mat("cloth"), 0.0028, 4000, None, uv=7))]


def vest(col, grow, z1, paint=None, window=None, tris=20000, split=True):
    le = skirted(grow, col, z1 - 0.01, 0.209)
    pa = dyed(LE_D, 8, 0.7)
    if window:
        pa = D.scaled(le, 0.052, 0.046, 0.009, 0.175, window=window)
    le.clip(lambda P: z1 + 0.006 * np.sin(angle(P) * 11) - P[..., 2], k=0.002)
    if split:
        le.clip(lambda P: 0.014 + np.clip(0.95 - P[..., 2], 0, 0.3) * 0.22 - np.abs(P[..., 0]) - np.clip(P[..., 2] - 0.95, 0, 1) * 4 - (P[..., 1] > 0) * 1)
    neck_hole(le, (0.09, 0.123, 0.11))
    rough(le, 40, 0.0025)
    return ("trunk", S.body("vest", le, mat("leather"), 0.0052, tris, pa, uv=5))


def shirt(col, dark, z=0.7):
    return [coat(col, dark, z, 0.0, False), ("sleeve", S.body("sleeves", sleeves(col), mat("cloth"), 0.0068, 12000, dyed(dark, 6, 0.75), uv=5))]


def tunic_s1():
    out = shirt(LINEN, LINEN_D) + [vest(LE, 0.0085, 0.82)]
    t = skirted(0.0145, LE, 0.8, 0.213, inner=False)
    s, me = belt_on(t, 1.03, LE_D * 1.6, rgb("#8d8066"), 0.02)
    band(s, t, (-0.72, 0, 0.7), 0.878, 0.016, 0.011, (-0.3, -0.3, 0.85), (0.3, 0.3, 1.6), LE_D * 1.5)
    D.pouch(s, me, (0.155, -0.1, 0.945), (0.042, 0.028, 0.05), 54, LE_L)
    s.chain([(-0.21, -0.05, 1.0), (-0.226, -0.045, 0.91), (-0.232, -0.038, 0.82)], [0.023, 0.021, 0.01], k=0.006, col=LE_D * 1.7, squash=((1, 0, 0), 0.42))
    s.chain([(-0.206, -0.052, 1.02), (-0.2, -0.056, 1.09)], [0.012, 0.013], k=0.004, col=BONE * 0.7)
    out += strapped(s, me, "bone")
    st = Sdf()  # laced down the middle
    v = skirted(0.0085, LE, 0.8, 0.209, inner=False)
    for z in np.arange(1.12, 1.4, 0.034):
        for sx in (-1, 1):
            st.cone(on_front(v, sx * 0.018, z, 0.003), on_front(v, -sx * 0.018, z + 0.026, 0.003), 0.0032, k=0.001, col=FIBRE)
    out.append(("trunk", S.body("lacing", st, mat("cloth"), 0.0032, 6000, None, uv=7)))
    out += [("pauldron", ob) for k, ob in spaulders(2, 0.094, LE * 0.95, LE_L * 0.85, "leather", FIBRE)]
    br = forearm(0.4, 0.95, 0.054, 0.043, LE, LE_L * 0.8)
    for sx in (-1, 1):
        b, c = joints(sx)[4:]
        lash(br, lerp(b, c, 0.5), lerp(b, c, 0.85), 0.0535, FIBRE * 0.85, 0.021, 0.0028, rb=0.0475)
    return out + [("bracer", S.body("bracers", br, mat("leather"), 0.0048, 10000, soil, uv=5))]


def legs_s(tier):
    s = trousers(rgb("#4a3d2c") if tier == 1 else LE * 0.85, 0.0)
    s.disp(lambda P: np.sin(P[..., 2] * 92 + noise(P, 9, 1) * 10) * 0.004 * ss(0.5, 0.65, P[..., 2]))
    out = [("legs", S.body("trousers", s, mat("cloth" if tier == 1 else "leather"), 0.008, 10000, soil, uv=5))]
    w, kn = Sdf(), Sdf()
    for sx in (-1, 1):
        a, b, _ = joints(sx)[:3]
        if tier == 1:
            lash(w, lerp(a, b, 0.82), b + V(0, -0.004, -0.03), 0.0745, FIBRE * 0.6, 0.02, 0.0036, rb=0.07)
        else:
            lash(w, lerp(a, b, 0.55), lerp(a, b, 0.72), 0.0845, SILK * 0.62, 0.018, 0.0036, rb=0.0785)
            for i, (z, r) in enumerate(((0.035, 0.066), (0.0, 0.069), (-0.037, 0.064))):
                e = Sdf().ell(b + V(0, -0.006, z), (r, r * 1.03, 0.042))
                shell(kn, e, 0.006, lambda P, b=b, z=z: np.maximum(P[..., 1] - b[1] + 0.012 + 0.2 * np.abs(P[..., 0] - b[0]), np.abs(P[..., 2] - b[2] - z) - 0.025), b - 0.12, b + 0.12, LE * (1.3 if i % 2 else 1.0), k=0.002)
    out.append(("legs", S.body("knee_wraps", w, mat("cloth"), 0.0056, 6000, soil, uv=5)))
    if tier == 2:
        out.append(("legs", S.body("knees", rough(kn, 40, 0.002), mat("leather"), 0.0046, 7000, soil, uv=5)))
    return out


def boots_s(tier):
    s, w, f = Sdf(), Sdf(), Sdf()
    col = LE_L * 0.72 if tier == 1 else LE
    q0 = 0.5 if tier == 1 else 0.26
    for sx in (-1, 1):
        s.chain([shin(sx, q0), shin(sx, 0.65), shin(sx, 0.97)], [0.064 if tier == 1 else 0.07, 0.056, 0.049], k=0.015, col=col)
        g = shoe(s, sx, col, LE_D)
        s.ell(shin(sx, q0), (0.069, 0.069, 0.016) if tier == 1 else (0.0765, 0.0775, 0.02), k=0.006, col=LE * 0.9)
        s.chain([tuple(g + V(0, -0.168, 0.02)), tuple(g + V(sx * 0.01, -0.15, 0.06)), tuple(g + V(sx * 0.008, -0.1, 0.092))], [0.011, 0.011, 0.008], k=0.006, col=LE_L * 0.8)
        for i, q in enumerate((0.62, 0.75, 0.88) if tier == 1 else (0.4, 0.51, 0.62, 0.73, 0.84, 0.93)):
            r = lerp(0.0775, 0.0575, (q - 0.3) / 0.65)
            w.ell(shin(sx, q), (r, r, 0.0088), rot(x=14 * (1 if i % 2 else -1), y=9 * (1 if i % 2 else -1)), k=0.002, col=FIBRE * 0.8 if tier == 1 else SILK * 0.66)
    rough(s, 45, 0.003)
    floor_cut(s)
    return [("boots", S.body("boots", s, mat("leather"), 0.0062, 13000, muddy, uv=4)), ("boots", S.body("boot_cords", w, mat("cloth"), 0.0046, 7000, muddy, uv=6))]


def gloves_s(tier):
    if tier == 1:
        s = fingerless(hands(LE, 0.0035))
        w = Sdf()
        wrist(w, 0.82, 0.99, 0.0475, 0.0415, LE_L * 0.8)
        return [("glove", o) for o in HS.hands()] + [("glove", S.body("glove", s, mat("leather"), 0.0036, 7000, soil, uv=6)), ("glove", S.body("glove_wrap", w, mat("leather"), 0.004, 4000, soil, uv=6))]
    gl, s = gauntlet(LE * (0.95 if tier == 2 else 0.85), (0.76, 1.04, 0.0475, 0.039))
    pl, w = Sdf(), Sdf()
    for sx in (-1, 1):
        p, n = back_of_hand(s, sx, 0.004, 0.018)
        R = frame(n, (0, 1, 0))
        b, c = joints(sx)[4:]
        lash(w, lerp(b, c, 0.78), lerp(b, c, 0.94), 0.0515, (SILK if tier == 2 else FIBRE) * 0.8, 0.012, 0.0028, rb=0.0465)
        pl.ell(p, (0.024, 0.033, 0.0085), R, k=0.003, col=LE_L * 0.9 if tier == 2 else LE * 1.2)
        if tier == 3:  # three scales over the knuckles, as on the tunic
            for k, z in enumerate((-0.006, -0.02, -0.034)):
                pl.ell(p + V(sx * 0.003, 0, z) + n * 0.001, (0.0145, 0.034 - 0.003 * k, 0.0085), R, k=0.0015, col=[MOSS * 0.9, LE_L * 0.85, LE][k])
        for i in (-1, 0, 1):
            pl.chain([tuple(p + V(0, i * 0.014, -0.02)), tuple(p + V(sx * 0.003, i * 0.02, -0.036)), tuple(p + V(-sx * 0.004, i * 0.0225, -0.048))], [0.0068, 0.0058, 0.003], k=0.004, col=LE)
    return [gl, ("glove", S.body("glove_leather", rough(pl, 50, 0.002), mat("leather"), 0.003, 8000, soil, uv=6)), ("glove", S.body("glove_silk", w, mat("cloth"), 0.0038, 5000, soil, uv=7))]


def hood_s2():
    c, hd = cowl(MOSS * 0.95, MOSS_D, hem=0.012)
    out = [c]
    b = Sdf()  # a leather brow band, owl feathers behind the ear
    z0 = lambda P: h[2] + 0.075 - 0.02 * ss(-0.05, 0.09, P[..., 1] - h[1])  # noqa: E731
    shell(b, hd, 0.0052, lambda P: np.abs(P[..., 2] - z0(P)) - 0.0105, LO, HI, LE)
    b.ell(on_front(hd, 0, h[2] + 0.076, 0.004), (0.0165, 0.008, 0.0165), k=0.002, col=BONE)
    out.append(("hood", S.body("brow_band", b, mat("leather"), 0.0034, 8000, soil, uv=6)))
    fe = []
    for i, (a, L) in enumerate(((0.35, 0.15), (0.75, 0.125), (1.1, 0.1))):
        p = S.hit(hd, h + V(0, 0, 0.065), (1, 0.25 + 0.16 * i, 0))
        fe.append(feather(p, nrm(V(0.45 + 0.1 * i, 0.5, 1.0 - 0.3 * i)), (0.6, -0.8, 0.1), L, 0.019, rgb("#4a3c2c") * (1 + 0.3 * i), rgb("#a3906c")))
    out.append(("hood", lenses("hood_leaves", fe)))
    tr = Sdf()
    face = lambda P: np.sqrt((P[..., 0] / 0.07) ** 2 + ((P[..., 2] - h[2] + 0.03) / 0.1) ** 2) * 0.08 - 0.08  # noqa: E731
    shell(tr, hd, 0.0055, lambda P: np.maximum(np.abs(face(P) - 0.0065) - 0.006, P[..., 1] - h[1] + 0.02), LO, HI, SILK * 0.8)
    out.append(("hood", S.body("hood_trim", tr, mat("cloth"), 0.004, 5000, dyed(FIBRE, 12, 0.45), uv=7)))
    return out


def tunic_s2():
    out = shirt(MOSS * 0.95, MOSS_D, 0.69)
    win = lambda P: ss(1.12, 1.15, P[..., 2]) * ss(1.42, 1.39, P[..., 2])  # noqa: E731
    out.append(vest(LE, 0.0085, 0.79, window=win, tris=30000))
    t = skirted(0.0155, LE, 0.77, 0.215, inner=False)
    s, me = belt_on(t, 1.03, LE_D * 1.6, rgb("#8d8066"), 0.024)
    band(s, t, (-0.72, 0, 0.7), 0.878, 0.02, 0.0125, (-0.3, -0.3, 0.85), (0.3, 0.3, 1.6), LE_D * 1.5)
    for o in (0.0155, -0.0155):
        band(s, t, (-0.72, 0, 0.7), 0.878 + o, 0.0026, 0.0145, (-0.3, -0.3, 0.85), (0.3, 0.3, 1.6), SILK * 0.8, k=0.002)
    D.pouch(s, me, (0.155, -0.1, 0.945), (0.042, 0.028, 0.05), 54, LE_L)
    D.pouch(s, me, (-0.13, -0.13, 0.955), (0.03, 0.022, 0.036), -44, LE)
    s.chain([(-0.21, -0.05, 1.0), (-0.228, -0.045, 0.9), (-0.236, -0.035, 0.78)], [0.026, 0.025, 0.011], k=0.006, col=LE_D * 1.7, squash=((1, 0, 0), 0.42))
    s.chain([(-0.206, -0.052, 1.02), (-0.2, -0.056, 1.1)], [0.0125, 0.0135], k=0.004, col=BONE * 0.8)
    out += strapped(s, me, "bone")
    si = Sdf()  # silk wound about the waist above the belt
    band(si, t, (0.06, 0, 1), 1.075, 0.026, 0.0085, (-0.3, -0.3, 1.0), (0.3, 0.3, 1.16), SILK * 0.72)
    si.disp(lambda P: np.sin((P[..., 2] + np.sin(angle(P) * 2) * 0.008) * 260) * 0.0024)
    out.append(("trunk", S.body("silk_sash", si, mat("cloth"), 0.0048, 8000, dyed(FIBRE, 9, 0.5), uv=6)))
    out += spaulders(3, 0.098, LE, SILK * 0.75, "leather", FIBRE)
    br = forearm(0.3, 0.97, 0.057, 0.043, LE, LE_L)
    for sx in (-1, 1):
        b, c = joints(sx)[4:]
        for q in (0.4, 0.56, 0.72):
            lash(br, lerp(b, c, q), lerp(b, c, q + 0.07), lerp(0.059, 0.0465, q), SILK * 0.75, 0.009, 0.0026)
    return out + [("bracer", S.body("bracers", br, mat("leather"), 0.0046, 13000, soil, uv=5, width=0.0016))]


def hood_s4():
    """The wolf that died with the forest in it: bark over its brow, its eyes alight."""
    out = toned(D.hunter_hood, NIGHT, ("wolf_eyes",))
    p, hs, fl, lv, it = Sdf(), [], [], [], []
    L = Loc(p, h + V(0, -0.022, 0.126), rot(x=20), 0.92)
    wo = Sdf()
    W = Loc(wo, h + V(0, -0.022, 0.126), rot(x=20), 0.92)
    W.ell((0, 0.02, -0.01), (0.112, 0.125, 0.072), k=0.04)
    W.cone((0, -0.06, 0.0), (0, -0.215, -0.014), 0.058, 0.031, k=0.03)
    top = lambda x, y, o=0.004: S.hit(wo, L.p((x, y, 0.0)), L.R @ V(x * 2.2, 0, 1)) + (L.R @ V(0, 0, 1)) * o  # noqa: E731
    li = Sdf()
    for sx in (-1, 0, 1):  # a mask of root running back from the muzzle
        pts = [top(sx * x, y) for x, y in ((0.006, -0.2), (0.016, -0.14), (0.03, -0.07), (0.045, 0.0), (0.05, 0.07))]
        p.chain([tuple(q) for q in pts], [0.006, 0.0105, 0.0125, 0.0115, 0.004], k=0.005, col=ANCIENT_L if sx else ANCIENT * 1.5)
        li.chain([tuple(q + (L.R @ V(0, 0, 1)) * r) for q, r in zip(pts[1:], (0.0092, 0.0112, 0.0102, 0.004))], [0.0022, 0.0042, 0.0036, 0.001], k=0.001, col=LIGHT)
    for sx in (-1, 1):
        for y, x, L_ in ((-0.02, 0.05, 0.075), (0.03, 0.04, 0.1), (0.08, 0.025, 0.075)):  # thorns of the crest
            q = top(sx * x, y, 0.0)
            d = nrm(V(sx * 0.3, 0.75, 0.8))
            it.append(([tuple(q), tuple(q + d * L_ * 0.5), tuple(q + d * L_ + V(0, 0.015, 0))], [0.0105, 0.0078, 0.0008], ANCIENT * 1.3, BONE * 0.9))
        hs.append((L.p((sx * 0.05, -0.092, 0.021)), 0.0135, PRIMAL_L))
        q = L.p((sx * 0.085, 0.0, 0.035))
        fl += petals(q + V(sx * 0.02, -0.012, 0.004), V(sx * 0.8, -0.9, 0.3), 0.027, 5, cup=0.35, turn=sx)
        hs.append((q + V(sx * 0.025, -0.018, 0.006), 0.005, RUNE_L))
        g = np.random.default_rng(3 + sx)
        for _ in range(5):
            d = nrm(V(sx * g.uniform(0.4, 1), g.uniform(-0.8, 0.8), g.uniform(-0.6, 0.6)))
            lv.append(leaf(q + V(sx * 0.016, 0, 0), d, (sx, -0.5, 0.4), g.uniform(0.045, 0.065), 0.0135, LEAF_D, lerp(LEAF, GOLDEN, g.random() * 0.7), (0, 0, -0.012)))
    mask = S.body("wolf_mask", rough(p), mat("bark"), 0.003, 9000, mossed(0.4), uv=6)
    return out + [("head", mask), ("head", on(mask, glowing("mask_light", li, 0.0018, 3000))), ("head", S.spikes("crest", it, mat("bone"), seg=7, steps=3)), ("head", lenses("hood_leaves", lv + fl)), ("head", S.eyes("wolf_eyes", hs, mat("glow"), 10))]


def tunic_s4():
    out = toned(D.hunter_tunic, NIGHT, ("shoulder", "mantle", "mantle_fur", "teeth", "cord", "straps", "buckles"))
    host = next(ob for k, ob in out if ob.name.startswith("scales"))
    li = Sdf()  # light behind the scales, strongest about the heart
    base = skirted(0.0085, LE, 0.77, 0.21)
    cz = 1.275

    def seen(P):
        d = np.sqrt((P[..., 0] * 1.15) ** 2 + (P[..., 2] - cz) ** 2)
        return np.maximum(np.maximum(P[..., 2] - 1.385, 0 * d - 1), np.maximum((d - 0.17 + (fbm(P, 14, 3, 2) - 0.5) * 0.2) * 0.5, P[..., 1] + 0.02))
    shell(li, base, 0.002, seen, (-0.28, -0.32, 1.0), (0.28, 0.0, 1.5), LIGHT, k=0.002, off=0.0016)
    out.append(("trunk", on(host, glowing("scale_light", li, 0.0028, 14000))))
    t = skirted(0.0185, LE, 0.77, 0.216, inner=False)
    out += X.breast(t, True)  # the wreath and the light of all epic clothes
    s, me = belt_on(t, 1.03, NIGHT["LE_D"] * 1.7, BONE, 0.026)
    D.pouch(s, me, (0.15, -0.105, 0.94), (0.042, 0.028, 0.05), 52, NIGHT["LE_L"])
    D.pouch(s, me, (-0.13, -0.13, 0.95), (0.03, 0.022, 0.036), -44, NIGHT["LE"])
    s.chain([(-0.21, -0.05, 1.0), (-0.228, -0.045, 0.9), (-0.236, -0.035, 0.78)], [0.026, 0.025, 0.011], k=0.006, col=LE_D * 1.7, squash=((1, 0, 0), 0.42))
    s.chain([(-0.206, -0.052, 1.02), (-0.2, -0.056, 1.1)], [0.0125, 0.0135], k=0.004, col=BONE * 0.8)
    out += strapped(s, me, "bone")
    # Pointed shoulders of ancient bark, cracked by light; claws along their edge.
    it, lv, fl, hs = [], [], [], []
    g = np.random.default_rng(9)
    for sx in (-1, 1):
        a = dict(n=4, r0=0.116, step=0.039, flare=0.004, col=ANCIENT * 1.1)
        ba, es, d = lames(sx, **a, t=0.0085, thin=0.0115, drop=0.008, wave=0.02)
        ba.disp(lambda P: -0.006 * (np.abs(np.sin((P[..., 1] + noise(P, 12, 2) * 0.05) * 80)) ** 0.5 - 0.5))
        bark = S.body("ancient_shoulder", ba, mat("bark"), 0.0044, 22000, lambda P, N, c: mix(dyed(ANCIENT * 0.5, 12, 0.6)(P, N, c), NIGHT["MOSS"], ss(0.5, 0.64, fbm(P, 17, 4, 4)) * 0.7), uv=5)
        solid, _, _ = lames(sx, **a, t=0.019, thin=0.0115, drop=0.008, wave=0.02, under=0.0105)
        bark["plain"] = S.body("bark_plain", solid, mat("bark"), 0.0062, 14000, None, uv=5, ao=0).name
        li = Sdf()
        for j in range(3):
            e, cc = es[j + 1]
            shell(li, e, 0.0032, lambda P, f=ba.edges[j]: np.maximum(np.abs(f(P) - 0.003 + 0.004 * noise(P, 40, 3)) - 0.0046, 0.112 - P[..., 0] * sx), cc - 0.16, cc + 0.16, LIGHT, k=0.002, off=0.004 * (2 - j) + 0.0112)
        for k, (y, z) in enumerate(((-0.75, 0.4), (-0.3, 0.85), (0.15, 0.85), (0.65, 0.5))):
            lit(li, ba, S.hit(ba, es[0][1], nrm(V(sx * 0.6, y, z))), nrm(V(sx * 0.6, y * 0.5, -1.0)), 0.15, 0.0056, 70 + k, 0.4, 13)
        out += [("pauldron", bark), ("pauldron", on(bark, glowing("shoulder_light", li, 0.0024, 14000)))]
        e0, c0 = es[0]
        for y, L, w in ((-0.6, 0.085, 0.0105), (-0.2, 0.12, 0.0125), (0.2, 0.135, 0.013), (0.6, 0.1, 0.0115)):  # claws swept back
            p = S.hit(e0, c0, nrm(V(sx * 0.75, y, 0.5)))
            d0 = nrm(V(sx * 0.9, 0.35 + y * 0.3, 0.5))
            it.append(([tuple(p), tuple(p + d0 * L * 0.5 + V(0, 0, L * 0.12)), tuple(p + d0 * L * 0.8 + V(0, L * 0.15, L * 0.5))], [w, w * 0.8, 0.001], ANCIENT * 1.3, BONE))
        lv += X.fringe(*es[3], d, sx, g, (0.08, 0.11), (0.016, 0.021), c0=NIGHT["MOSS_D"], c1=LEAF) + X.fringe(*es[3], d, sx, g, (0.055, 0.08), (0.014, 0.018), (-0.068, -0.03, 0.0, 0.04, 0.07), c1=GOLDEN * 0.9, drop=0.016)
        n = nrm(V(sx * 0.3, -0.6, 0.75))
        p = S.hit(ba, c0, n)
        fl += petals(p, n, 0.029, 5, cup=0.4, turn=sx)
        hs.append((p + n * 0.006, 0.005, RUNE_L))
    out += [("pauldron", S.spikes("shoulder_claws", it, mat("bone"), seg=7, steps=3)), ("pauldron", lenses("shoulder_leaves", lv + fl)), ("pauldron", S.eyes("shoulder_buds", hs, mat("glow"), 8))]
    # The pelt: a collar and the whole length of the back.
    m, G = Sdf(), NIGHT["GREY"]
    m.ell((0, 0.065, 1.452), (0.15, 0.1, 0.055), k=0.05, col=G)
    for sx in (-1, 1):
        m.chain([(sx * 0.09, 0.0, 1.49), (sx * 0.095, -0.085, 1.45), (sx * 0.078, -0.135, 1.38)], [0.04, 0.036, 0.016], k=0.04, col=G)
    m.chain([(0.0, 0.135, 1.42), (0.01, 0.165, 1.25), (0.0, 0.16, 1.05), (0.0, 0.175, 0.86)], [0.15, 0.14, 0.125, 0.07], k=0.04, col=G, squash=((0, 1, 0), 0.24))
    m.ell((0, -0.05, 1.54), (0.1, 0.14, 0.13), k=0.03, mode="-")
    m.fn(trunk(0.017, G).eval, (-0.3, -0.3, 0.8), (0.3, 0.3, 1.6), mode="-", k=0.004)
    fur = D.pelt("mantle", m, lambda P, N: np.stack([P[:, 0] * 2.0, np.where(P[:, 1] > 0.02, 0.5, -0.35), P[:, 2] * 0 - 0.95], 1), lambda P, N: (np.where(P[:, 1] > 0.1, np.where(N[:, 1] > -0.2, 0.085, 0), 0.06), 0.026), np.random.default_rng(5), NIGHT["WOLF"], 0.0095, 5000, spacing=0.6, split=3, tries=26000)
    return out + [("mantle", o) for o in fur]


def legs_s4():
    return toned(D.hunter_pants, NIGHT)


def boots_s4():
    out = toned(D.hunter_boots, NIGHT)
    pl, li, it = Sdf(), Sdf(), []
    for sx in (-1, 1):
        for i, (q, r) in enumerate(((0.34, 0.086), (0.53, 0.078), (0.71, 0.069))):
            c = shin(sx, q)
            e = Sdf().ell(c, (r, r * 1.05, 0.115))
            shell(pl, e, 0.006, lambda P, c=c: np.maximum(P[..., 1] - c[1] + 0.034 + np.abs(P[..., 0] - c[0]) * 0.45, np.maximum(c[2] - 0.05 + 1.1 * np.abs(P[..., 0] - c[0]) - 0.03 - P[..., 2], P[..., 2] - c[2] - 0.045)), c - 0.14, c + 0.14, ANCIENT * (1.35 if i == 1 else 1.1), k=0.003)
            lit(li, pl, S.hit(pl, c + V(0, 0, 0.03), (0.15 * (i % 2 * 2 - 1), -1, 0)), (0, 0, -1), 0.085, 0.0036, 19 + i + sx, 0.45, 7)
        g = V(*joints(sx)[2]) * V(1, 1, 0)
        for x in (-0.026, 0.0, 0.026):  # claws at the toes
            p = g + V(sx * 0.012 + x, -0.165 + abs(x) * 0.5, 0.034)
            it.append(([tuple(p), tuple(p + V(x * 0.2, -0.02, 0.008)), tuple(p + V(x * 0.3, -0.037, -0.014))], [0.0095, 0.0072, 0.0008], ANCIENT * 1.3, BONE))
    pl.disp(lambda P: -0.005 * (np.abs(np.sin((P[..., 0] + noise(P, 12, 2) * 0.05) * 95)) ** 0.5 - 0.5))
    shins = S.body("shin_bark", pl, mat("bark"), 0.0045, 11000, mossed(0.5, 17), uv=5)
    return out + [("boots", shins), ("boots", on(shins, glowing("boot_light", li, 0.0024, 5000))), ("boots", S.spikes("toe_claws", it, mat("bone"), seg=6, steps=3))]


def gloves_s4():
    """Bark over the back of the hand, a claw above every knuckle."""
    gl, s = gauntlet(NIGHT["LE"], (0.7, 1.04, 0.049, 0.04))
    b_, li, it, hs = Sdf(), Sdf(), [], []
    for sx in (-1, 1):
        p, n = back_of_hand(s, sx, 0.004, 0.018)
        b_.ell(p, (0.026, 0.036, 0.0105), frame(n, (0, 1, 0)), k=0.003, col=ANCIENT * 1.3)
        hs.append((p + n * 0.0075, 0.0085, PRIMAL_L))
        for i in (-1.5, -0.5, 0.5, 1.5):
            f = [p + V(0, i * 0.011, -0.004), p + V(sx * 0.004, i * 0.016, -0.026)]
            b_.chain([tuple(x) for x in f], [0.007, 0.0078], k=0.004, col=ANCIENT_L)
            li.chain([tuple(f[0] + n * 0.0085), tuple(f[1] + n * 0.0068)], [0.0024, 0.0016], k=0.001, col=LIGHT)
            it.append(([tuple(f[1]), tuple(f[1] + n * 0.012 + V(0, 0, -0.016)), tuple(f[1] + n * 0.01 + V(0, i * 0.001, -0.04))], [0.0068, 0.0055, 0.0006], ANCIENT * 1.3, BONE))
        b, c = joints(sx)[4:]
        R = frame(c - b)
        for k in (0, 1, 2):  # roots wind up the wrist
            pts = [lerp(b, c, 1.0 - 0.055 * j) + R @ V(math.cos(j * 0.7 + k * 2.094), math.sin(j * 0.7 + k * 2.094), 0) * (0.043 + 0.0016 * j) for j in range(9)]
            b_.chain([tuple(x) for x in pts], [0.0078 - 0.0006 * j for j in range(9)], k=0.004, col=ANCIENT * (1.2 + 0.2 * k))
    bark = S.body("glove_bark", rough(b_), mat("bark"), 0.003, 12000, mossed(0.45), uv=6)
    return [gl, ("glove", bark), ("glove", on(bark, glowing("glove_light", li, 0.0018, 2500))), ("glove", S.spikes("glove_claws", it, mat("bone"), seg=6, steps=3)), ("glove", S.eyes("glove_stones", hs, mat("glow"), 10))]


# ------------------------------------------------------------------

def pieces(name, words, *f):
    return {"%s_%s" % (name, p): g for p, g in zip(words, f)}


IRONS, SCOUTS = ("helm", "chestplate", "pants", "boots", "gloves"), ("hood", "tunic", "pants", "boots", "gloves")
SETS = {"iron_armor": pieces("iron_armor", IRONS, lambda: cap(1), chest_i1, legs_i1, lambda: boots_i(1), gloves_i1),
        "reinforced_iron": pieces("reinforced_iron", IRONS, lambda: cap(2), chest_i2, legs_i2, lambda: boots_i(2), lambda: gloves_iron(2)),
        "guardian_iron": pieces("guardian_iron", IRONS, D.iron_helmet, D.iron_chestplate, D.iron_leggings, D.iron_boots, lambda: gloves_iron(3)),
        "forest_guardian": pieces("forest_guardian", IRONS, helm_i4, chest_i4, legs_i4, boots_i4, lambda: gloves_iron(4)),
        "scout_armor": pieces("scout_armor", SCOUTS, hood_s1, tunic_s1, lambda: legs_s(1), lambda: boots_s(1), lambda: gloves_s(1)),
        "reinforced_scout": pieces("reinforced_scout", SCOUTS, hood_s2, tunic_s2, lambda: legs_s(2), lambda: boots_s(2), lambda: gloves_s(2)),
        "shadow_scout": pieces("shadow_scout", SCOUTS, D.hunter_hood, D.hunter_tunic, D.hunter_pants, D.hunter_boots, lambda: gloves_s(3)),
        "forest_stalker": pieces("forest_stalker", SCOUTS, hood_s4, tunic_s4, legs_s4, boots_s4, gloves_s4)}

if __name__ == "__main__":
    M.keep_leaves()
    D.SETS = SETS
    D.TOTAL.update(iron_armor=20000, reinforced_iron=26000, guardian_iron=31500, forest_guardian=36000, scout_armor=19000, reinforced_scout=23000, shadow_scout=25500, forest_stalker=30000)
    D.SHARE.update(boot_cords=1.7, glove_wrap=2.0, glove_silk=1.6, ancient_shoulder=3.4, great_pauldron=2.6, plates=1.3, splints=1.4, glove_plates=1.5)
    old = D.weights
    D.weights = lambda kind, P: HS.weights("Hands", "", P) if kind == "glove" else old(kind, P)
    D.main()

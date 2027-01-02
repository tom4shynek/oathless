"""The folk of the Windy Plains (docs/plains/PLAINS_PLAN.md), sculpted like creatures.py and elites.py:

  croaker_raider   hunched frog-man of the reeds: ribbed shell on one shoulder, reed skirt, clay on the face, long bone spear
  croaker_seer     thin old frog-woman under a torn fishing net, a driftwood staff from which a lantern fish hangs
  croaker_king     enormous fat toad: mantle of lily pads, a stolen silver crown, a ship's anchor for a club
  court_knight     slim tarnished silver plate, blank mask, white briar growing through it, sword held upright, very still
  court_lady       tall, crown of thorns, blank mask, silver gown with a train, thin glaive; she glides
  drowned_warrior  bones from the lake: rusted mail, nasal helm, hair and beard of water weed, round shield, axe
  moon_warden      3 m statue-man of moonstone plates, a broken moon behind the head, ice-blue light in the joints, halberd

Detailed check pictures:  tools/blender/blend.sh tools/blender/plains_folk.py look=/dir [only=croaker_raider] [views=a,b,c]
Game versions:            tools/blender/blend.sh tools/blender/plains_folk.py [only=croaker_raider,moon_warden]
Only the bones again:     ... rig [only=...]
Sheet of the final file:  ... shots=/dir [only=...]   (stands, game camera, moments of walk, attack and death)
All of them together:     ... overview=/abs/folk.jpg poses=/abs/folk_poses.jpg
  -> assets/source_models/creatures/<id>.gltf, made light and baked by creatures_game.py, rigged by creatures_rig.py"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import creatures as C  # noqa: E402
import creatures_game as G  # noqa: E402
import creatures_rig as R  # noqa: E402
import elites as E  # noqa: E402
import sculpt as S  # noqa: E402
from arms3d import frame  # noqa: E402
from creatures import BONE0, BONE1, DARK, band, eye_mask, folds, grime, hand, mix, rag  # noqa: E402
from elites import Skin, drop, keep, part, plate, recolour, scaled, shade  # noqa: E402
from sculpt import Sdf, V, fbm, lerp, noise, nrm, rgb, rot, smoothstep as ss  # noqa: E402

C.MATS["frogskin"] = ("skin", 0.47, 0.0, 0.0, False)   # wet
C.MATS["fishskin"] = ("skin", 0.45, 0.0, 0.0, False)
C.MATS["silver"] = ("none", 0.46, 0.72, 0.0, False)
C.MATS["mask"] = ("none", 0.4, 0.3, 0.0, False)
C.MATS["mail"] = ("cloth", 0.55, 0.5, 0.0, False)
C.MATS["iron"] = ("skin", 0.62, 0.45, 0.0, False)
C.MATS["moonstone"] = ("none", 0.46, 0.0, 0.0, False)
C.MATS["shell"] = ("bone", 0.32, 0.0, 0.0, False)
C.MATS["pad"] = ("skin", 0.45, 0.0, 0.0, False)

ROPE, ROPE_D = rgb("#7f7a66"), rgb("#4a473c")
HIDE, HIDE_D = rgb("#4a443c"), rgb("#24221f")
SILVER, SILVER_D = rgb("#a9b0b4"), rgb("#4a5257")
VERD = rgb("#5f8a80")
ICE, ICE_L = rgb("#4aa4dc"), rgb("#bfe8ff")
AQUA, AQUA_L = rgb("#3fae9e"), rgb("#b4f4e4")
WEED, WEED_L = rgb("#1c3a30"), rgb("#4c7a60")
RUST = rgb("#5a4034")


# ------------------------------------------------------------------ damp skin: rough on the belly and limbs, wet on the back, lips and lids

_mat, _source = C.mat, G.source_mode


def mat(kind):
    new = kind not in bpy.data.materials
    m = _mat(kind)
    if kind == "frogskin" and new:
        nt = m.node_tree
        a = nt.nodes.new("ShaderNodeAttribute")
        a.name = a.attribute_name = "Rough"
        nt.links.new(a.outputs["Fac"], nt.nodes["Principled BSDF"].inputs["Roughness"])
    return m


def source_mode(mode):
    """As in creatures_game.py, but the frogs' roughness changes from place to place."""
    _source(mode)
    m = bpy.data.materials.get("frogskin")
    if mode == "orm" and m:
        nt = m.node_tree
        c = nt.nodes.get("orm") or nt.nodes.new("ShaderNodeCombineColor")
        c.name = "orm"
        c.inputs[0].default_value, c.inputs[2].default_value = 1.0, 0.0
        nt.links.new(nt.nodes["Rough"].outputs["Fac"], c.inputs[1])
        nt.links.new(c.outputs[0], nt.nodes["bake"].inputs[0])


_budget = G.budget


def budget(parts, total):
    """As in creatures_game.py, but a part may say how many triangles it wants (part["want"])."""
    t = np.array([G.tris(p) for p in parts], float)
    said = np.array([p.get("want", 0) for p in parts], float)
    free = [p for p, x in zip(parts, said) if not x and "keep" not in p]
    kept = sum(x for p, x in zip(parts, t) if "keep" in p)
    given = np.minimum(t, said)
    if free and (said.sum() or total < 0):
        rest = iter(_budget(free, max(total - given.sum() - kept, 60.0 * len(free))))
        got = [g if g else (x if "keep" in p else next(rest)) for p, g, x in zip(parts, given, t)]
        print("BUDGET", {p.name: "%d/%d" % (g, x) for p, g, x in zip(parts, got, t)})
        return np.array(got)
    print("BUDGET", {p.name: int(x) for p, x in zip(parts, t)})
    return _budget(parts, total)


def want(parts, **n):
    for name, x in n.items():
        ob = part(parts, name)
        ob["want"] = x
        if "keep" in ob:
            del ob["keep"]


_decimated = G.decimated


def decimated(ob, target):
    """Cloth laid out as a grid (part["grid"] = rows, columns, steps) keeps its folds: every few rows and columns stay, nothing tears."""
    if "grid" not in ob:
        lo = _decimated(ob, target)
        if G.tris(lo) > target * 1.3 + 20:
            print("BUDGET %s wanted %d, got %d" % (ob.name, target, G.tris(lo)))
        return lo
    nr, nc, a, b = [int(x) for x in ob["grid"]]
    P = S.verts(ob).reshape(nr, nc, 3)[::a, ::b]
    lo = S.to_object(ob.name + "_lo", P.reshape(-1, 3), grid_faces(*P.shape[:2]), ob.data.materials[0], np.ones((P.size // 3, 3), np.float32), P.reshape(-1, 3)[:, :2])
    lo.matrix_world = ob.matrix_world
    return lo


def grid_faces(nr, nc):
    """Rows of a tube, closed round."""
    k = np.arange(nr * nc).reshape(nr, nc)
    n = np.roll(k, -1, 1)
    return np.stack([k[:-1], k[1:], n[1:], n[:-1]], -1).reshape(-1, 4)


C.mat, G.source_mode, G.budget, G.decimated = mat, source_mode, budget, decimated


# ------------------------------------------------------------------ shared parts

def dirt(z=0.4, seed=0, lo=0.65):
    return lambda P, N, c: grime(P, c, z, seed, lo)


def locks(name, items, m="fur", stations=4, uv=6.0):
    """Single locks laid by hand (plumes, beards, crests): items of (points, width, face, root colour, tip colour). Long ones
    are split into overlapping pieces, because the game keeps only root, middle and tip of each."""
    Vt, Nt, Ct, Uv = [], [], [], []
    for pts, w, face, c0, c1 in items:
        curve = S.spline([tuple(p) for p in pts], 8) if len(pts) > 2 else np.array([lerp(V(*pts[0]), V(*pts[1]), t) for t in np.linspace(0, 1, 9)])
        seg = np.linalg.norm(np.diff(curve, axis=0), axis=1)
        at = np.concatenate([[0], np.cumsum(seg)])
        L = at[-1]
        n = max(1, int(round(L / max(w * 5.5, 0.07))))
        point = lambda s: np.array([np.interp(s * L, at, curve[:, k]) for k in range(3)], np.float32)  # noqa: E731
        for j in range(n):
            a, b = j / n - (0.25 / n if j else 0), min((j + 1.35) / n, 1.0)
            ww = w * (1 - 0.45 * (j / n) ** 2)
            for i in range(stations):
                s = i / (stations - 1)
                p, d = point(lerp(a, b, s)), nrm(point(min(lerp(a, b, s) + 0.02, 1)) - point(max(lerp(a, b, s) - 0.02, 0)))
                side = nrm(np.cross(V(*face), d))
                nn = nrm(np.cross(d, side))
                half = ww * 0.5 * (0.8 if i == 0 else 1.0 if s < 0.7 else 0.55 if s < 1 else 0.03)
                c = lerp(np.array(c0), np.array(c1), lerp(a, b, s))
                for off in (-1, 0, 1):
                    Vt.append(p + side * half * off - nn * (0 if off == 0 else ww * 0.14) + nn * 0.003 * (j % 2))
                    Nt.append(nrm(nn + side * off * 0.45))
                    Ct.append(c * (1.0 if off == 0 else 0.84))
                    Uv.append(((off * 0.5 + 0.5) * ww * uv + j * 0.37, lerp(a, b, s) * L * uv))
    m3 = stations * 3
    F = np.array([(si * 3 + j, si * 3 + j + 3, si * 3 + j + 4, si * 3 + j + 1) for si in range(stations - 1) for j in (0, 1)])
    k = len(Vt) // m3
    F = (F[None] + (np.arange(k) * m3)[:, None, None]).reshape(-1, 4)
    o = S.to_object(name, np.array(Vt, np.float32), F, mat(m), np.clip(np.array(Ct, np.float32), 0, 1), np.array(Uv, np.float32), normals=np.array(Nt, np.float32))
    o["stations"] = stations
    return o


def steel(name, back, edge, n, thick, c0, c1, m="iron", seed=0, span=8, belly=0.6, chips=0.0):
    """A blade with a thick back and a thin edge: two curves with the same number of points, n = its flat side."""
    a, b, n = S.spline([tuple(p) for p in back], span), S.spline([tuple(p) for p in edge], span), nrm(V(*n))
    g = np.random.default_rng(seed)
    Vt, Fc, Ct = [], [], []
    for i in range(len(a)):
        w = b[i] - a[i]
        e = b[i] - w * (chips * g.random() ** 4)
        th = thick * min(1.0, float(np.linalg.norm(w)) / (4 * thick) + 0.05)
        q = a[i] + w * belly
        Vt += [a[i] + n * th * 0.7, q + n * th * 0.85, e, q - n * th * 0.85, a[i] - n * th * 0.7]
        v = float(fbm(q[None], 22, 3, seed)[0])
        d = lerp(np.array(c0), np.array(c1), 0.2 + 0.7 * v)
        Ct += [d * 0.7, d, np.array(c1) * 1.25, d, d * 0.7]
        if i:
            for k in range(5):
                p, r = (i - 1) * 5 + k, (i - 1) * 5 + (k + 1) % 5
                Fc += [(p, r, r + 5), (p, r + 5, p + 5)]
    e = (len(a) - 1) * 5
    Fc += [(0, 2, 1), (0, 3, 2), (0, 4, 3), (e, e + 1, e + 2), (e, e + 2, e + 3), (e, e + 3, e + 4)]
    Vt = np.array(Vt, np.float32)
    ob = S.to_object(name, Vt, np.array(Fc), mat(m), np.clip(np.array(Ct, np.float32), 0, 1), np.stack([Vt[:, 0] + Vt[:, 1], Vt[:, 2]], 1) * 4, smooth=False)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return keep(ob)


def wrap(s, a, b, r, col, n=6, w=0.35):
    """Turns of cloth or cord round a shaft from a to b."""
    a, b = V(*a), V(*b)
    M = frame(b - a)
    st = np.linalg.norm(b - a) / n
    for i in range(n):
        s.ell(lerp(a, b, (i + 0.5) / n), (r, r, st * (0.5 + w)), M @ rot(x=14 * (-1) ** i), k=0.003, col=np.array(col) * (0.85 + 0.3 * (i % 2)))
def skirt(s, pts, radii, t, col, top, seed, hem, amp, n=10, squash=None, fold=0.012, torn=True):
    """Hollow hanging cloth with a torn hem."""
    q = S.spline([tuple(p) + (r,) for p, r in zip(pts, radii)], 4)
    q = np.vstack([(q[0] + (q[0] - q[1]) * 1.5)[None], q, (q[-1] + (q[-1] - q[-2]) * 2)[None]])
    o = Sdf()
    for a, b in zip(q[:-1], q[1:]):
        o.cone(a[:3], b[:3], float(a[3]), float(b[3]), k=0.02, squash=squash)
    wave, h = folds(n, fold, top - 0.03, hem + 0.1, seed), max(t * 0.5, 0.0072)
    r = float(q[:, 3].max()) + fold
    lo, hi = np.minimum(q[0, :3], q[-1, :3]) - r, np.maximum(q[0, :3], q[-1, :3]) + r
    s.fn(lambda P: np.abs(o.eval(P) + wave(P) + h) - h, lo, hi, k=0.004, col=col)  # one even sheet that follows the folds
    s.clip(lambda P: P[..., 2] - top)
    s.clip(rag(hem, amp, 6, seed + 3) if torn else (lambda P: hem + amp * noise(P * V(1, 1, 0), 9, seed) - P[..., 2]))


def tidy(ob):
    """Takes away shreds that hang in the air."""
    me = ob.data
    me.calc_loop_triangles()
    F_ = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", F_)
    F_ = F_.reshape(-1, 3)
    _, lab, _ = R.islands(S.verts(ob), F_)
    ids, n = np.unique(lab, return_counts=True)
    lose = np.isin(lab, ids[n < 0.2 * n.max()])
    if lose.any():
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(lose)[0]], context="VERTS")
        bm.to_mesh(me)
        bm.free()
    return ob

def cloth(z=0.4, seed=0, fade=None):
    def f(P, N, c):
        c = grime(P, c, z, seed, 0.62)
        if fade is not None:
            c = mix(c, np.array(fade), ss(0.45, 0.75, fbm(P, 6, 3, seed + 5)) * 0.5)
        return c
    return f


# ------------------------------------------------------------------ gnolls


def tarnish(P, N, c):
    """Silver: bright where it is rubbed, dark in the hollows, a breath of verdigris."""
    n = fbm(P, 11, 4, 3)
    lum = c.mean(1) / SILVER.mean()
    c = c * (0.42 + 0.72 * n)[:, None] * (0.8 + 0.5 * ss(1.05, 1.2, lum))[:, None]  # rims are rubbed bright
    c = mix(c, SILVER_D, ss(0.42, 0.62, fbm(P, 7, 5, 9)) * 0.85 * ss(1.2, 1.05, lum))
    c = mix(c, VERD * 0.8, ss(0.54, 0.68, fbm(P, 15, 4, 6)) * 0.55)
    return mix(c, rgb("#23282b"), ss(0.012, 0.0, np.abs(fbm(P, 9, 3, 4) - 0.5)) * 0.4)


def rusted(P, N, c):
    n = fbm(P, 15, 4, 2)
    c = c * (0.55 + 0.9 * n)[:, None]
    c = mix(c, RUST, ss(0.45, 0.62, fbm(P, 10, 4, 8)) * 0.7)
    return mix(c, rgb("#3f5c50"), ss(0.55, 0.7, fbm(P, 8, 3, 12)) * 0.5)


def drifted(P, N, c):
    """Wood that lay in the water."""
    n = noise(P * V(1, 1, 0.16), 55, 2)
    return c * (0.6 + 0.75 * n)[:, None]


def ropes(s, pts, r, col=ROPE, twist=70):
    """A thick cord along the points with its lay carved in."""
    q = S.spline([tuple(p) for p in pts], 6)
    acc = 0.0
    for a, b in zip(q[:-1], q[1:]):
        L = float(np.linalg.norm(b - a))
        m = max(1, int(round(L * twist / 2)))
        M = frame(b - a)
        for i in range(m):
            s.ell(lerp(a, b, (i + 0.5) / m), (r, r, L / m * 0.78), M @ rot(x=24, y=14), k=r * 0.25, col=np.array(col) * (0.85 + 0.25 * (i % 2)))
        acc += L


# ------------------------------------------------------------------ croakers, the frog-folk

def frog(h, k, trunk, arms, legs, r_arm, r_leg, cols, sac=1.0, wide=1.0, gape=0.0, seed=5, warts=0.006, foot=1.0, span=100, droop=0.05, eye="#66806f", tris=26000, vox=0.0088, belly=None, finger=0.02, more=None):
    """A croaker without clothes -> (parts, field, grips). h = middle of the skull, k = its size; trunk = [(point, radii, 'back'|'skin'|'pale')];
    arms = {side: (shoulder, elbow, wrist, axis, back, closed radius or 0)}; legs = {side: (hip, knee, ankle)}"""
    skin, back, pale, spot = (np.array(rgb(c)) for c in cols)
    h = V(*h)
    hs = V(wide, 1, 1) * k
    at = lambda x, y, z: h + V(x, y, z) * hs  # noqa: E731
    s, teeth = Sdf(), []
    for p, r, c in trunk:
        s.ell(p, r, k=0.1, col={"back": back, "skin": skin, "pale": pale}[c])
    # Head: broad and flat, one great mouth, the eyes on top.
    s.ell(at(0, 0.01, 0.0), V(0.168, 0.165, 0.092) * hs, k=0.06 * k, col=back)
    s.ell(at(0, -0.075, -0.008), V(0.148, 0.112, 0.066) * hs, k=0.05 * k, col=skin)
    s.ell(at(0, -0.03, -0.062), V(0.158, 0.145, 0.052) * hs, k=0.04 * k, col=pale)
    s.ell(at(0.125, 0.03, -0.035), V(0.05, 0.07, 0.05) * hs, k=0.04 * k, col=skin, sym=True)
    s.ell(at(0, -0.045, -0.135), V(0.118, 0.1, 0.085) * hs * sac, k=0.05 * k, col=pale)
    eye_c = at(0.1, -0.052, 0.082)
    s.ell(eye_c + V(0, 0.012, -0.008) * k, V(0.05, 0.054, 0.05) * k, k=0.03 * k, col=skin, sym=True)
    n0 = [np.array(o) for o in ()]  # noqa: F841
    # The mouth: a line all round the muzzle that falls towards the corners.
    line = []
    for a in np.linspace(-span, span, 23):
        t = math.radians(a)
        o = at(0, -0.015, -0.028 - droop * abs(a / span) ** 2.0)
        line.append(S.hit(s, o, V(math.sin(t) * wide, -math.cos(t), 0), 0.6 * k * wide))
    cen = at(0, 0.0, -0.045)
    out = [nrm((p - cen) * V(1, 1, 0)) for p in line]
    s.chain([p + d * 0.001 * k + V(0, 0, 0.017 * k) for p, d in zip(line, out)], [0.0135 * k] * 23, n=1, k=0.012 * k, col=back)
    s.chain([p + d * 0.0 * k - V(0, 0, (0.018 + gape) * k) for p, d in zip(line, out)], [0.0145 * k] * 23, n=1, k=0.014 * k, col=pale)
    g = [gape * max(0.0, 1 - abs(i - 11) / 10) for i in range(23)]
    for w in (0.0, -0.018, -0.036) if gape else (0.016, 0.006, -0.006):
        s.chain([p + d * w * k - V(0, 0, x * 0.5 * k) for p, d, x in zip(line, out, g)], [(0.0088 + x * 0.55) * k for x in g], n=1, k=0.005 * k, mode="-")
    # Heavy lids drawn down over the eyes: they do not look friendly.
    s.chain([at(0.034, -0.108, 0.06), at(0.078, -0.112, 0.094), at(0.128, -0.082, 0.112), at(0.152, -0.03, 0.102)], [0.02 * k, 0.026 * k, 0.022 * k, 0.012 * k], k=0.012 * k, col=back, sym=True)
    s.ell(at(0.026, -0.172, 0.022), V(0.008, 0.012, 0.007) * k, k=0.004, mode="-", sym=True)
    s.cone(at(0.045, 0.1, 0.05), at(0.12, 0.05, 0.03), 0.018 * k, 0.026 * k, k=0.03 * k, col=back, sym=True)
    # Limbs.
    grips = {}
    for side, sx in (("R", -1), ("L", 1)):
        sh, el, wr, ax, bk, shut = arms[side]
        sh, el, wr = V(*sh), V(*el), V(*wr)
        s.chain([sh, lerp(sh, el, 0.5) + V(sx * 0.01, 0, 0), el], [r_arm[0], r_arm[0] * 0.8, r_arm[1]], k=0.04, col=skin)
        s.chain([el, lerp(el, wr, 0.4), wr], [r_arm[1], r_arm[1] * 1.12, r_arm[2]], k=0.03, col=skin)
        f = finger
        c = wr + nrm(wr - el) * f * 3.9
        hand(s, c, ax, bk, shut if shut else f * 2.4, f, lerp(skin, back, 0.4), side=-1 if shut and sx < 0 else (1 if shut else -1), arc=(25, 215) if shut else (8, 112), n=3)
        if not shut:  # round pads on spread fingers
            a, q = nrm(V(*ax)), V(*bk)
            q = nrm(q - a * float(q @ a))
            b = np.cross(a, q) * -1
            for i in range(3):
                th = math.radians(116)
                s.ell(c + a * (i - 1) * f * 1.9 + (q * math.cos(th) + b * math.sin(th)) * f * 3.3, f * 1.02, k=f * 0.4, col=pale)
        grips[side] = c
        hp, kn, an = (V(*p) for p in legs[side])
        s.chain([hp, lerp(hp, kn, 0.55) + V(sx * 0.015, 0.0, 0.02), kn], [r_leg[0], r_leg[0] * 0.95, r_leg[1]], k=0.05, col=skin)
        s.chain([kn, lerp(kn, an, 0.38) + V(0, 0.018, 0), an], [r_leg[1], r_leg[1] * 0.98, r_leg[2]], k=0.03, col=skin)
        g0 = V(an[0], an[1], 0)
        z = 0.03 * foot
        s.cone(an, g0 + V(sx * 0.01, -0.06, 0.042) * foot, r_leg[2], 0.034 * foot, k=0.03, col=skin)
        s.cone(an, g0 + V(0, 0.03, 0.035) * foot, r_leg[2], 0.03 * foot, k=0.03, col=skin)
        tips = [g0 + V(sx * 0.02 + o * 0.115, -0.285 + abs(o + sx * 0.25) * 0.075, 0.02) * foot for o in (-1, -0.36, 0.36, 1)]
        for t in tips:
            s.cone(g0 + V(sx * 0.01, -0.06, 0.036) * foot, t, 0.027 * foot, 0.0145 * foot, k=0.012, col=lerp(skin, back, 0.5))
            s.ell(t, V(0.02, 0.024, 0.017) * foot, k=0.008, col=back)
        for p, q in zip(tips[:-1], tips[1:]):  # webs
            o = g0 + V(sx * 0.01, -0.07, 0.03) * foot
            for u in (0.35, 0.65):
                s.cone(o, lerp(p, q, u) + V(0, 0.05, -0.002) * foot, 0.022 * foot, 0.011 * foot, k=0.014, col=lerp(skin, pale, 0.35), squash=((0, 0, 1), 0.6))
        del z
    s.box((0, 0, -0.06), (2, 2, 0.06), mode="-", k=0.004, round=0.001)
    if more:
        more(s, skin, back, pale)
    up = lambda P: ss(-0.1, 0.35, s.normal(P, 0.012)[..., 2] if P.ndim < 3 else np.ones(P.shape[:-1]))  # noqa: E731,F841

    def bumps(P):
        w = ss(0.63, 0.8, noise(P, 34 / max(k, 1) ** 0.6, seed)) + 0.6 * ss(0.62, 0.78, noise(P, 62 / max(k, 1) ** 0.6, seed + 4))
        return -warts * w * ss(-0.12, 0.05, P[..., 1] + 0.5 * (P[..., 2] - h[2]) + 0.12) + (fbm(P, 26, 3, seed) - 0.5) * 0.006
    s.disp(bumps)

    def paint(P, N, col):
        n = fbm(P, 9, 4, seed)
        f = (P - h) / hs
        upw = N[:, 2] * 0.7 + N[:, 1] * 0.5
        col = mix(col, back, ss(0.0, 0.7, upw + (n - 0.5) * 0.8) * 0.75)
        # Mottled: dark blots with a paler rim, bars across the legs and arms.
        q = P + (fbm(P, 12, 2, 3)[:, None] - 0.5) * 0.07
        b = noise(q, 13 / max(k, 1) ** 0.5, seed + 2)
        front = ss(0.2, -0.4, upw)
        col = mix(col, lerp(skin, pale, 0.2), ss(0.52, 0.58, b) * ss(0.7, 0.62, b) * (1 - front) * 0.85)
        col = mix(col, spot, ss(0.57, 0.63, b) * (1 - front * 0.85) * 0.95)
        col = mix(col, spot, ss(0.66, 0.74, noise(P, 36, seed + 7)) * 0.6)
        wart = ss(0.63, 0.8, noise(P, 34 / max(k, 1) ** 0.6, seed)) * ss(-0.12, 0.05, P[:, 1] + 0.5 * (P[:, 2] - h[2]) + 0.12)
        col = mix(col, lerp(skin, pale, 0.45), wart * 0.65)  # the heads of the warts are pale
        limb = (np.abs(P[:, 0]) > np.abs(V(*arms["L"][0]))[0] * 1.15) | (P[:, 2] < V(*legs["L"][0])[2] * 0.95)
        along = P[:, 2] * 0.8 - P[:, 1] * 0.75 + 0.03 * noise(P, 16, seed + 9)
        col = mix(col, spot, limb * ss(0.18, 0.4, np.sin(along * 62 / max(k, 1) ** 0.8)) * (1 - front * 0.6) * 0.72)
        col = mix(col, pale, front * ss(0.5, 0.3, np.abs(f[:, 0]) * 2) * 0.35)
        hd = (np.abs(f[:, 0]) < 0.24) & (np.abs(f[:, 1]) < 0.26) & (np.abs(f[:, 2]) < 0.2)
        d = np.min(np.stack([np.linalg.norm(P - p + V(0, 0, x * 0.4 * k), axis=1) - x * k * 0.5 for p, x in zip(line, g)]), 0) / k
        col = mix(col, rgb("#2c1a20"), hd * ss(0.016, 0.007, d) * 0.92)
        col = mix(col, DARK, eye_mask((P - eye_c) * V(1, 1, 1) if False else np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1) - eye_c, (0, -0.03 * k, 0), 0.034 * k, 0.05 * k) * 0.75)
        thr = ss(1.35, 0.9, np.linalg.norm((f - V(0, -0.06, -0.14)) / V(0.118, 0.1, 0.085), axis=1) / sac)  # veins on the sac
        col = mix(col, rgb("#6d6f86"), thr * ss(0.03, 0.0, np.abs(fbm(P, 13 / k, 3, 21) - 0.5)) * 0.6)
        col = mix(col, rgb("#3a3a2c"), ss(0.5, 0.68, fbm(P, 5, 4, seed + 11)) * 0.5)
        col = mix(col, rgb("#2a2c22"), ss(0.42 * foot, 0.02, P[:, 2] + (n - 0.5) * 0.2) * 0.6)  # mud
        return col * (0.62 + 0.72 * n)[:, None]
    ob = S.body("frog", s, mat("frogskin"), vox, tris, paint, uv=4, ao=0.7)
    P = S.verts(ob)
    N = s.normal(P, 0.012)
    lip = np.min(np.stack([np.linalg.norm(P - p, axis=1) for p in line]), 0) / k
    lid = np.linalg.norm(np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1) - eye_c, axis=1) / k
    wet = np.maximum(ss(0.35, 0.95, N[:, 2] * 0.75 + N[:, 1] * 0.55) * ss(0.42, 0.6, fbm(P, 7, 3, seed + 31)) * 0.75, np.maximum(ss(0.03, 0.015, lip), ss(0.075, 0.045, lid) * 0.8))
    rough = np.clip(0.86 - 0.42 * wet + 0.16 * (fbm(P, 24, 3, seed + 6) - 0.5), 0.36, 0.95).astype(np.float32)
    at_ = ob.data.attributes.new("Rough", "FLOAT", "POINT")
    at_.data.foreach_set("value", rough)
    # Eyes with a dark rim, a veined iris and a flat pupil lying across.
    ey, pu, d = [], [], nrm(V(0.62, -0.78, 0.06))
    r = 0.0385 * k
    side_ = nrm(np.cross(V(0, 0, 1), d))
    for sx in (-1, 1):
        m = V(sx, 1, 1)
        c = (eye_c + d * 0.0225 * k) * m
        ey.append((c, r, rgb(eye)))
        pu.append(([c + (nrm(d + side_ * u - V(0, 0, 0.05)) * m) * r * 0.985 for u in (-0.62, -0.3, 0, 0.3, 0.62)], [0.001, 0.0065 * k, 0.0085 * k, 0.0065 * k, 0.001], DARK, DARK))
    eo = S.eyes("eyes", ey, mat("glow"), 30)
    P = S.verts(eo)
    c0 = eye_c + d * 0.0225 * k
    q = nrm(np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1) - c0)
    a = np.degrees(np.arccos(np.clip(q @ nrm(d - V(0, 0, 0.05)), -1, 1)))
    ray = noise(np.stack([np.arctan2(q @ side_, q[:, 2]) * 3.2, a * 0.02, a * 0], 1).astype(np.float32), 2.0, 3)
    e0 = rgb(eye) * 0.62
    ec = mix(np.broadcast_to(e0 * 1.25, P.shape), e0 * 0.35, ss(0.35, 0.75, ray) * 0.7)
    ec = mix(ec, e0 * 0.5, ss(14, 26, a) * 0.6)
    ec = mix(ec, e0 * 0.06, ss(28, 37, a))
    S.set_colour(eo.data, ec)
    parts = [ob, eo, keep(S.spikes("pupils", pu, mat("wet"), 6, 2))]
    if gape:
        for i in range(3, 20):
            p, dd = line[i], out[i]
            L = (0.018 + 0.012 * (i % 3 == 0)) * k
            for sg in (1, -1):
                a = p - dd * 0.012 * k + V(0, 0, (0.004 if sg > 0 else -g[i] - 0.004) * k)
                if (i + (sg > 0)) % 2:
                    teeth.append(([a, a + V(0, 0, -sg * L * 0.6), a + V(0, 0, -sg * L)], [0.006 * k, 0.0045 * k, 0.0007], BONE0, BONE1))
        parts.append(S.spikes("teeth", teeth, mat("bone"), 5, 1))
    return parts, s, grips


def reeds(name, rows, rng, cols, centre=(0, 0)):
    """A skirt of cut reeds: rows of (field, z, drop, outwards, count, width)."""
    items = []
    for base, z, L, flare, n, w in rows:
        for i in range(n):
            a = (i + rng.uniform(-0.35, 0.35)) * math.tau / n
            d = V(math.sin(a), -math.cos(a), 0)
            p = S.hit(base, (centre[0], centre[1], z + rng.uniform(-0.01, 0.01)), d, 0.7) + d * 0.012
            l = L * rng.uniform(0.7, 1.15)
            f = flare * rng.uniform(0.7, 1.3)
            c = cols[rng.integers(len(cols))] * rng.uniform(0.8, 1.2)
            side = V(-d[1], d[0], 0) * rng.normal(0, 0.12) * l
            items.append(([p, p + d * l * f * 0.75 - V(0, 0, l * 0.4) + side * 0.4, p + d * l * f - V(0, 0, l) + side], w * rng.uniform(0.7, 1.25), nrm(d + V(0, 0, 0.3)), c * 0.55, c * 1.1))
    return locks(name, items, m="leaf", uv=5)


def ribbed_shell(P, hinge, axis, up, n=11):
    """Distance to carve for the ribs of a scallop, and how far a point lies from the hinge."""
    a, u = nrm(V(*axis)), nrm(V(*up))
    b = np.cross(a, u)
    q = P - V(*hinge)
    t = np.arctan2(q @ b, q @ a)
    r = np.sqrt((q @ a) ** 2 + (q @ b) ** 2 + (q @ u) ** 2)
    return np.abs(np.sin(t * n)), r


def shell_paint(hinge, axis, up, n=11, c0="#6e7478", c1="#b9b7b0", c2="#6d6780"):
    def f(P, N, c):
        rib, r = ribbed_shell(P, hinge, axis, up, n)
        c = mix(np.broadcast_to(rgb(c0), P.shape), rgb(c1), rib * 0.8)
        c = mix(c, rgb(c2), ss(0.35, 0.8, np.sin(r * 95 + noise(P, 20, 3) * 2.5) * 0.5 + 0.5) * 0.45)
        c = mix(c, rgb("#3a4a40"), ss(0.52, 0.68, fbm(P, 14, 4, 6)) * 0.65)
        return c * (0.6 + 0.7 * fbm(P, 18, 3, 1))[:, None]
    return f


CR_ARMS = {"R": ((-0.2, -0.03, 0.92), (-0.36, 0.09, 0.7), (-0.4, -0.16, 0.7), (0.0, -0.17, 1.0), (0.1, 1, 0.1), 0.0165),
           "L": ((0.2, -0.03, 0.92), (0.41, 0.07, 0.75), (0.49, -0.19, 0.76), (0.9, 0.1, 0.35), (0.1, 0.9, 0.55), 0)}
CR_LEGS = {"R": ((-0.11, 0.09, 0.48), (-0.32, -0.12, 0.49), (-0.29, 0.17, 0.12)), "L": ((0.11, 0.09, 0.48), (0.3, -0.22, 0.5), (0.27, 0.03, 0.12))}
SPEAR = nrm(V(0.0, -0.17, 1.0))


def croaker_raider():
    rng = np.random.default_rng(101)
    trunk = [((0, 0.09, 0.5), (0.155, 0.14, 0.13), "skin"), ((0, 0.0, 0.64), (0.175, 0.16, 0.17), "pale"), ((0, 0.05, 0.76), (0.185, 0.165, 0.18), "back"), ((0, -0.02, 0.88), (0.2, 0.165, 0.14), "skin"),
             ((0, 0.06, 0.95), (0.15, 0.13, 0.1), "back")]
    parts, s, grip = frog((0, -0.2, 1.06), 1.18, trunk, CR_ARMS, CR_LEGS, (0.066, 0.043, 0.032), (0.105, 0.062, 0.034), ("#4a6459", "#2f4748", "#8b9683", "#141f20"), gape=0.02, span=92)
    body = part(parts, "frog")
    h = V(0, -0.2, 1.06)

    def clay(P, c):
        """Pale clay: a band over the eyes, strokes on the arms and the thighs."""
        f = P - h
        n = fbm(P, 26, 3, 4)
        m = (np.abs(f[:, 1] + 0.045 + 0.02 * np.sin(f[:, 0] * 30)) < 0.036) & (f[:, 2] > 0.0) & (np.abs(f[:, 0]) < 0.24)
        for x in (-0.05, 0.0, 0.05):
            m |= (np.abs(f[:, 0] - x) < 0.012) & (f[:, 1] < -0.08) & (f[:, 2] > 0.0) & (np.abs(f[:, 0]) < 0.24)
        a = np.abs(P[:, 0]) > 0.24
        m |= a & (P[:, 2] > 0.72) & (P[:, 2] < 0.86) & (np.abs(np.mod(P[:, 2], 0.045) - 0.022) < 0.009)
        return mix(c, rgb("#9da196"), m * ss(0.42, 0.52, n) * 0.8)
    recolour(body, clay)
    t = Sdf()
    for p, r, _ in trunk:
        t.ell(p, r, k=0.1)
    # Rope round the waist and over the shoulder, a net pouch, a stolen pewter cup, a knife.
    st, le = Sdf(), Sdf()
    band(st, t, (0, 0.12, 1), 0.575, 0.02, 0.022, (-0.3, -0.3, 0.45), (0.3, 0.35, 0.7), ROPE_D)
    for a in np.linspace(0, math.tau, 40, endpoint=False):
        d = V(math.sin(a), -math.cos(a), 0)
        p = S.hit(t, (0, 0.04, 0.572), d, 0.4)
        st.cone(p + d * 0.02 - V(0, 0, 0.02), p + d * 0.02 + nrm(np.cross(d, V(0, 0, 1))) * 0.022 + V(0, 0, 0.02), 0.012, k=0.004, col=ROPE)
    band(le, t, (-0.66, 0.05, 0.72), 0.555, 0.021, 0.014, (-0.3, -0.35, 0.55), (0.32, 0.3, 1.1), HIDE)
    le.ell((0.2, -0.05, 0.53), (0.06, 0.05, 0.07), k=0.01, col=rgb("#5c6458"))
    le.disp(lambda P: 0.004 * (np.abs(np.sin((P[..., 0] + P[..., 2]) * 90)) < 0.3) * (P[..., 2] < 0.6))
    parts += [S.body("rope", st, mat("cloth"), 0.0066, 7000, dirt(0.3, 2), uv=6), S.body("strap", le, mat("leather"), 0.0072, 5000, dirt(0.3, 3), uv=5)]
    cup = Sdf().cone((-0.2, -0.09, 0.47), (-0.205, -0.095, 0.545), 0.026, 0.034, k=0.004, col=SILVER)
    cup.ell((-0.2, -0.09, 0.44), (0.028, 0.028, 0.008), k=0.012, col=SILVER)
    # The shell on its shoulder: one half of a giant scallop, grown over with a little weed.
    c = V(0.23, -0.02, 0.93)
    hinge, ax, up = c + V(-0.1, 0.0, 0.1), V(0.9, -0.12, -0.35), V(0.4, 0, 0.9)
    e = Sdf().ell(c + V(0.0, 0, 0.0), (0.165, 0.19, 0.15), rot(y=22))
    sh = Sdf()

    def win(P):
        rib, r = ribbed_shell(P, hinge, ax, up)
        q = P - c
        return np.maximum(r - 0.262 - 0.016 * rib + 0.012 * noise(P, 40, 2), -0.02 - (q @ nrm(V(0.42, 0, 0.9))))
    plate(sh, e, 0.0105, win, c - 0.32, c + 0.32, SILVER, 0.012)
    sh.disp(lambda P: 0.013 * (1 - ribbed_shell(P, hinge, ax, up)[0]) * ss(0.02, 0.1, ribbed_shell(P, hinge, ax, up)[1]) - 0.004)
    sh.ell(hinge + V(0.012, 0, 0.012), (0.034, 0.05, 0.03), k=0.012, col=SILVER)
    parts += [S.body("scallop", sh, mat("shell"), 0.0066, 9000, shell_paint(hinge, ax, up), uv=4), S.body("cup", cup, mat("silver"), 0.005, 1500, tarnish, uv=5)]
    # Skirt of reeds, two rows, thin wraps on the shins and the arm.
    ra = Sdf()
    wrap(ra, lerp(V(*CR_ARMS["R"][1]), V(*CR_ARMS["R"][2]), 0.3), lerp(V(*CR_ARMS["R"][1]), V(*CR_ARMS["R"][2]), 0.9), 0.05, rgb("#6c7468"), 6)
    for L in "RL":
        _, kn, an = (V(*p) for p in CR_LEGS[L])
        wrap(ra, lerp(kn, an, 0.5), lerp(kn, an, 0.9), 0.056, rgb("#6c7468"), 5)
    g = grip["R"]
    q = lambda u, v=0.0, w=0.0: g + SPEAR * u + V(v, w, 0)  # noqa: E731
    wrap(ra, q(0.86), q(1.0), 0.021, rgb("#465f60"), 6)
    for dx, L in ((0.02, 0.2), (-0.018, 0.15)):
        ra.chain([q(0.87, dx), q(0.8, dx * 2.4, 0.03), q(0.87 - L, dx * 2, 0.02)], [0.009, 0.017, 0.006], k=0.004, squash=((0.2, 1, 0), 0.35), col=rgb("#465f60"))
    parts.append(S.body("wraps", ra, mat("cloth"), 0.0062, 6000, cloth(0.3, 4), uv=6))
    cols = [rgb(x) for x in ("#6f7a5e", "#59684f", "#8b8d70", "#47594c", "#7d8a74")]
    parts.append(reeds("reeds", [(t, 0.56, 0.27, 0.5, 58, 0.024), (t, 0.585, 0.2, 0.7, 50, 0.023)], rng, cols, (0, 0.05)))
    # The spear: a long crooked shaft and a splinter of some great fish's jaw, barbs down one side.
    wood = [([q(-0.68), q(-0.2, 0.006), q(0.35, -0.006), q(1.02)], [0.0155, 0.017, 0.016, 0.0135], rgb("#4b4a42"), rgb("#7d7a6c"))]
    parts.append(S.spikes("shaft", wood, mat("wood"), 8, 5))
    n = nrm(np.cross(SPEAR, V(1, 0, 0)))
    parts.append(keep(C.blade("spearhead", [q(0.95), q(1.04, 0.004), q(1.16, 0.01), q(1.28, 0.006), q(1.42, -0.01)], [0.016, 0.03, 0.036, 0.024, 0.002], 0.012, n, rgb("#8d8a78"), rgb("#d0ccba"), mat("bone"))))
    bo = []
    for u, l in ((1.08, 0.06), (1.16, 0.055), (1.24, 0.042)):
        bo.append(([q(u, 0.02), q(u + 0.0, 0.045 + l * 0.4), q(u - 0.045, 0.045 + l * 0.8)], [0.015, 0.0105, 0.001], BONE0, BONE1))
    sk = Skin(part(parts, "strap"))
    for i in range(5):  # fish teeth on the strap
        x = -0.09 + i * 0.045
        p, nn = sk.hit((x, -0.6, 0.77 + x * 0.92), (0, 1, 0))
        bo.append(([p + nn * 0.008, p + nn * 0.016 + V(0, 0, -0.03), p + nn * 0.01 + V(0, 0, -0.052)], [0.0105, 0.008, 0.001], BONE0, BONE1))
    parts.append(S.spikes("spines", bo, mat("bone"), 6, 2))
    return parts



CS_ARMS = {"R": ((-0.135, -0.03, 1.0), (-0.29, 0.06, 0.82), (-0.36, -0.17, 0.93), (0.0, 0.0, 1.0), (0.1, 1, 0.0), 0.0165),
           "L": ((0.135, -0.03, 1.0), (0.3, 0.02, 0.8), (0.33, -0.23, 0.82), (0.9, 0.1, 0.35), (0.1, 0.9, 0.55), 0)}
CS_LEGS = {"R": ((-0.085, 0.07, 0.57), (-0.24, -0.13, 0.46), (-0.2, 0.12, 0.12)), "L": ((0.085, 0.07, 0.57), (0.22, -0.18, 0.47), (0.19, 0.0, 0.12))}


def lantern_fish(c, L, face=1.0):
    """A deep-water fish, mouth agape, the light in its belly still burning -> parts. c = its middle, it hangs by the tail root's cord with the head to -Y."""
    s, gl, sp = Sdf(), Sdf(), []
    k = L
    c = V(*c)
    sk, dk = rgb("#36444a"), rgb("#1a2226")
    s.ell(c + V(0, -0.05, 0.0) * k, V(0.2, 0.34, 0.27) * k, k=0.1 * k, col=sk)
    s.cone(c + V(0, 0.1, 0.03) * k, c + V(0, 0.48, 0.1) * k, 0.17 * k, 0.045 * k, k=0.12 * k, col=sk)
    s.ell(c + V(0, -0.36, -0.03) * k, V(0.13, 0.17, 0.12) * k, rot(x=-18), k=0.02 * k, mode="-")
    s.cone(c + V(0, -0.14, -0.2) * k, c + V(0, -0.42, -0.2) * k, 0.11 * k, 0.06 * k, k=0.07 * k, col=dk)
    for w in (0.3, 0.62):  # gill slits
        s.box(c + V(0.0, 0.02 + w * 0.1, -0.02) * k, V(0.4, 0.012, 0.1) * k, k=0.02 * k, mode="-", round=0.001)
    s.disp(lambda P: (fbm(P, 40, 3) - 0.5) * 0.006)
    fin = lambda a, b, w: s.cone(c + V(*a) * k, c + V(*b) * k, 0.05 * k, w * k, k=0.03 * k, col=dk, squash=((1, 0, 0), 0.3))  # noqa: E731
    for a, b, w in (((0, 0.44, 0.1), (0, 0.72, 0.32), 0.03), ((0, 0.44, 0.1), (0, 0.72, -0.08), 0.03), ((0, 0.0, 0.24), (0, 0.16, 0.44), 0.02), ((0, 0.1, 0.2), (0, 0.27, 0.36), 0.02), ((0, 0.14, -0.14), (0, 0.32, -0.3), 0.02)):
        fin(a, b, w)
    for sx in (-1, 1):
        s.cone(c + V(sx * 0.17, 0.02, -0.06) * k, c + V(sx * 0.32, 0.18, -0.14) * k, 0.04 * k, 0.02 * k, k=0.03 * k, col=dk, squash=((0, 0.6, 1), 0.4))
    for i in range(9):
        a = -1.2 + i * 0.3
        for sg in (1, -1):
            p = c + V(math.sin(a) * 0.12, -0.33 - 0.09 * math.cos(a), 0.085 if sg > 0 else -0.15) * k
            sp.append(([p, p + V(0, -0.02, -sg * 0.05) * k, p + V(0, 0.0, -sg * (0.09 + 0.05 * (i % 2))) * k], [0.016 * k, 0.012 * k, 0.001], BONE0, BONE1))
    # The lure over its brow and the light behind its ribs.
    sp.append(([c + V(0, -0.2, 0.22) * k, c + V(0, -0.34, 0.42) * k, c + V(0, -0.52, 0.36) * k], [0.02 * k, 0.013 * k, 0.012 * k], dk, sk))
    for sx in (-1, 1):
        for i in range(5):
            y = -0.16 + 0.075 * i
            gl.chain([c + V(sx * 0.196, y, 0.04) * k * V(1, 1, 1), c + V(sx * 0.19, y + 0.01, -0.06) * k, c + V(sx * 0.13, y + 0.02, -0.18) * k], [0.013 * k, 0.021 * k, 0.012 * k], k=0.004, col=AQUA * 0.8)
    parts = [S.body("fish", s, mat("fishskin"), 0.0052, 7000, lambda P, N, c_: c_ * (0.6 + 0.8 * fbm(P, 24, 3))[:, None], uv=6), S.spikes("fish_teeth", sp, mat("bone"), 5, 2),
             S.body("fish_light", gl, mat("glow"), 0.004, 1800, None, uv=5, ao=0),
             S.eyes("lure", [(c + V(0, -0.54, 0.34) * k, 0.062 * k, lerp(AQUA, AQUA_L, 0.5)), (c + V(0, -0.26, -0.03) * k, 0.1 * k, AQUA * 0.5)] + [(c + V(sx * 0.15, -0.2, 0.11) * k, 0.036 * k, AQUA_L * 0.4) for sx in (-1, 1)], mat("glow"), 10)]
    return parts


def croaker_seer():
    rng = np.random.default_rng(103)
    trunk = [((0, 0.07, 0.59), (0.115, 0.105, 0.11), "skin"), ((0, 0.02, 0.71), (0.115, 0.11, 0.13), "pale"), ((0, 0.06, 0.84), (0.125, 0.115, 0.15), "back"), ((0, 0.0, 0.96), (0.14, 0.12, 0.11), "skin"),
             ((0, 0.05, 1.03), (0.105, 0.1, 0.085), "back"), ((0, -0.08, 1.08), (0.085, 0.1, 0.075), "skin")]

    def ribs(s, skin, back, pale):
        for i in range(5):  # the old skin hangs over them
            z = 0.95 - i * 0.042
            s.chain([(0.02, -0.125 + i * 0.008, z - 0.02), (0.085, -0.085, z - 0.004), (0.122, 0.0, z + 0.02)], [0.007, 0.0085, 0.006], k=0.014, col=pale, sym=True)
        for i in range(3):
            s.chain([(-0.07, -0.2 + i * 0.022, 1.045 - i * 0.03), (0, -0.225 + i * 0.03, 1.02 - i * 0.032), (0.07, -0.2 + i * 0.022, 1.045 - i * 0.03)], [0.006, 0.011, 0.006], k=0.012, col=pale)
    parts, s, grip = frog((0, -0.215, 1.175), 0.98, trunk, CS_ARMS, CS_LEGS, (0.045, 0.032, 0.025), (0.07, 0.044, 0.028), ("#5d6b62", "#3b4a4c", "#99a094", "#1c2628"), sac=0.8, seed=8, warts=0.0075, foot=0.92,
                         eye="#5f7672", more=ribs, finger=0.0165)
    t = Sdf()
    for p, r, _ in trunk:
        t.ell(p, r, k=0.1)
    # Under the net: a wrap of dark kelp cloth.
    kc = Sdf()
    skirt(kc, [(0, 0.05, 0.72), (0, 0.05, 0.62), (0, 0.05, 0.42), (0, 0.07, 0.22)], [0.14, 0.165, 0.215, 0.25], 0.013, rgb("#34403e"), 0.72, 5, 0.3, 0.08, 9, fold=0.026)
    parts.append(tidy(S.body("kelp", kc, mat("cloth"), 0.0082, 11000, cloth(0.5, 3, rgb("#4a5a4e")), uv=4)))
    kelp = [rgb(x) for x in ("#2f4a42", "#3f5a4a", "#26393a", "#4d6652", "#55604e")]
    parts.append(reeds("strips", [(t, 0.655, 0.36, 0.42, 34, 0.034), (t, 0.675, 0.24, 0.5, 30, 0.032)], rng, kelp, (0, 0.05)))
    # The net: over the back of the head and the shoulders, down to the calves behind.
    o = Sdf()
    h = V(0, -0.215, 1.175)
    o.ell(h + V(0, 0.06, 0.03), (0.2, 0.17, 0.115), k=0.05)
    o.chain([(0, -0.06, 1.12), (0, 0.02, 1.0), (0, 0.06, 0.8), (0, 0.1, 0.55), (0, 0.14, 0.25)], [0.15, 0.215, 0.26, 0.29, 0.33], k=0.05)
    wave = folds(9, 0.013, 1.0, 0.5, 4, (0, 0.06))
    pitch = 0.074

    def cords(P):
        a = C.angle(P, (0, 0.06)) * 0.27 / pitch
        z = (P[..., 2] + 0.25 * np.minimum(P[..., 1], 0) + 0.012 * noise(P, 9, 3)) / pitch
        d = lambda v: np.abs(v - np.floor(v) - 0.5)  # noqa: E731
        return np.maximum(d(a + z), d(a - z))  # 0.5 on a cord
    n_ = Sdf()
    n_.fn(lambda P: np.abs(o.eval(P) + wave(P) + 0.006) - 0.0072 - 0.004 * ss(0.4, 0.47, cords(P)), (-0.42, -0.42, 0.05), (0.42, 0.52, 1.4), k=0.004, col=rgb("#3a4848"))
    front = lambda P: -0.135 - 0.3 * np.maximum(P[..., 2] - 1.12, 0) + 0.24 * np.maximum(0.95 - P[..., 2], 0) - P[..., 1]  # noqa: E731
    n_.clip(front)
    n_.clip(rag(0.36, 0.13, 6, 7, (0, 0.06)))
    holes = lambda P: ss(0.68, 0.38, P[..., 2] + 0.22 * (noise(P, 7, 9) - 0.5))  # noqa: E731
    n_.clip(lambda P: np.where(holes(P) > 0.5, 0.3 - cords(P), -0.05) * 0.055)

    def netting(P, N, c):
        q = cords(P)
        c = c * (0.55 + 0.7 * fbm(P, 9, 3, 2))[:, None]
        c = mix(c, rgb("#8f9688") * (0.7 + 0.5 * fbm(P, 30, 2))[:, None], ss(0.36, 0.43, q))
        return grime(P, mix(c, WEED_L * 0.7, ss(0.55, 0.7, fbm(P, 6, 3, 14)) * 0.55), 0.5, 5, 0.75)
    parts.append(tidy(S.body("net", n_, mat("cloth"), 0.0074, 30000, netting, uv=5, width=0.004, ao=0.4)))
    # Floats, shells and small bones tied to the net; a string of them round the neck.
    bits, bo, ro = Sdf(), [], []
    sk = Skin(part(parts, "net"))
    for a, z, w in ((70, 0.98, 0), (105, 0.82, 1), (150, 0.92, 2), (195, 0.75, 1), (240, 0.95, 0), (285, 0.84, 2), (125, 0.66, 0), (225, 0.62, 2), (175, 1.1, 1)):
        d = V(math.sin(math.radians(a)), -math.cos(math.radians(a)), 0)
        p, n = sk.hit(V(0, 0.06, z) + d * 0.7, -d)
        if w == 0:
            bits.ell(p + n * 0.012, (0.034, 0.034, 0.026), k=0.004, col=rgb("#7c6c58"))
        elif w == 1:
            bits.cone(p + n * 0.01 + V(0, 0, 0.01), p + n * 0.02 - V(0, 0, 0.055), 0.03, 0.008, k=0.004, col=rgb("#a5a4a2"))
        else:
            for u in (-1, 0, 1):
                bo.append(([p + n * 0.01, p + n * 0.025 + V(u * 0.015, 0, -0.045), p + n * 0.012 + V(u * 0.028, 0, -0.095)], [0.007, 0.0085, 0.002], BONE0, BONE1))
    for i in range(13):
        a = math.radians(-78 + i * 13)
        p = V(math.sin(a) * 0.145, -0.03 - math.cos(a) * 0.12, 0.985 - 0.065 * math.cos(a))
        if i % 3 == 1:
            bo.append(([p, p + V(0, -0.012, -0.045), p + V(0, -0.004, -0.085)], [0.013, 0.01, 0.001], BONE0, BONE1))
        else:
            bits.ell(p, (0.0145, 0.013, 0.0145), k=0.002, col=rgb("#7a8f94") if i % 2 else rgb("#a5a4a2"))
        ro.append(p)
    # The staff: a root the lake threw out; the fish hangs from its crook.
    g = grip["R"]
    q = lambda z, x=0.0, y=0.0: V(g[0] + x, g[1] + y, z)  # noqa: E731
    st = Sdf()
    w0, w1 = rgb("#4b4c48"), rgb("#83827a")
    st.chain([q(0.01, 0.015), q(0.3, -0.012), q(0.62, 0.012), q(g[2]), q(1.2, -0.012), q(1.5, 0.015), q(1.7, -0.01)], [0.014, 0.0175, 0.018, 0.0165, 0.02, 0.024, 0.027], k=0.012, col=w0)
    st.chain([q(1.68, -0.01), q(1.83, 0.0, 0.03), q(1.95, 0.0, -0.03), q(1.97, 0.0, -0.17), q(1.88, 0.0, -0.27), q(1.8, 0.0, -0.245)], [0.027, 0.026, 0.023, 0.018, 0.013, 0.005], k=0.014, col=w1)
    st.chain([q(1.62), q(1.72, -0.07, 0.03), q(1.86, -0.085, 0.05)], [0.02, 0.013, 0.003], k=0.014, col=w1)
    st.chain([q(1.5), q(1.58, 0.06, 0.02), q(1.7, 0.075, 0.0)], [0.02, 0.011, 0.003], k=0.014, col=w1)
    st.chain([q(1.83, 0, 0.03), q(1.95, 0.02, 0.1), q(2.02, 0.01, 0.17)], [0.022, 0.012, 0.002], k=0.014, col=w1)
    st.disp(lambda P: np.sin(P[..., 2] * 40 + C.angle(P, (g[0], g[1])) * 2 + noise(P, 30, 2) * 6) * 0.0022)
    fish = V(g[0], g[1] - 0.17, 1.66)
    ro2 = Sdf()
    ropes(ro2, [q(1.965, 0, -0.17), q(1.85, 0.004, -0.172), V(*fish) + V(0, 0.02, 0.05)], 0.0075, ROPE)
    wrap(ro2, q(1.4, 0.01), q(1.48, 0.012), 0.028, rgb("#5c6f70"), 5)
    for x, y, l in ((0.03, -0.02, 0.2), (-0.03, 0.01, 0.15)):
        ro2.chain([q(1.42, x, y), q(1.42 - l * 0.5, x * 1.6, y - 0.012), q(1.42 - l, x * 1.2, y)], [0.01, 0.015, 0.005], k=0.004, squash=((0.3, 1, 0), 0.35), col=rgb("#5c6f70"))
    ropes(ro2, ro, 0.005, ROPE_D, 60)
    parts += [S.body("staff", st, mat("wood"), 0.0062, 8000, drifted, uv=4), S.body("cords", ro2, mat("cloth"), 0.0052, 6000, dirt(0, 2), uv=6), S.body("charms", bits, mat("shell"), 0.0052, 5000, dirt(0, 5), uv=6),
              S.spikes("bones", bo, mat("bone"), 6, 2)]
    parts += lantern_fish(fish, 0.31)
    want(parts, frog=6800, kelp=1400, net=6000, staff=1100, cords=800, charms=700, fish=900, fish_light=500, eyes=1800, bones=780, fish_teeth=950)
    return scaled(parts, 1.12)


CK_ARMS = {"R": ((-0.36, 0.0, 0.92), (-0.6, 0.13, 0.75), (-0.69, -0.17, 0.77), (-0.34, -0.45, 0.83), (0.1, 1, 0.4), 0.023),
           "L": ((0.36, 0.0, 0.92), (0.61, 0.1, 0.75), (0.69, -0.2, 0.76), (0.9, 0.1, 0.35), (0.1, 0.9, 0.55), 0)}
CK_LEGS = {"R": ((-0.2, 0.08, 0.42), (-0.46, -0.13, 0.44), (-0.42, 0.13, 0.13)), "L": ((0.2, 0.08, 0.42), (0.45, -0.2, 0.45), (0.41, 0.02, 0.13))}
ANCHOR = nrm(V(-0.34, -0.45, 0.83))


def croaker_king():
    rng = np.random.default_rng(107)
    trunk = [((0, 0.08, 0.5), (0.35, 0.31, 0.24), "skin"), ((0, -0.08, 0.58), (0.35, 0.33, 0.28), "pale"), ((0, 0.1, 0.76), (0.34, 0.27, 0.27), "back"), ((0, -0.02, 0.86), (0.35, 0.28, 0.2), "skin"),
             ((0, 0.1, 0.98), (0.28, 0.2, 0.15), "back")]
    h = V(0, -0.17, 1.08)

    def folds_(s, skin, back, pale):
        for i, (z, r, y) in enumerate(((0.7, 0.33, -0.075), (0.46, 0.35, -0.1))):  # rolls of the belly
            s.chain([V(math.sin(a) * r, y - math.cos(a) * (0.3 - 0.01 * i), z - 0.035 * math.cos(a)) for a in np.linspace(-0.95, 0.95, 9)], [0.002, 0.012, 0.018, 0.02, 0.02, 0.02, 0.018, 0.012, 0.002], n=1, k=0.05, mode="-")
        s.ell((0, -0.44, 0.565), 0.018, k=0.02, mode="-")
        for sx in (-1, 1):  # swollen glands behind the eyes
            s.ell(h + V(sx * 0.27, 0.12, 0.0), (0.07, 0.12, 0.06), rot(z=-sx * 20), k=0.04, col=back)
    parts, s, grip = frog(h, 1.62, trunk, CK_ARMS, CK_LEGS, (0.115, 0.078, 0.058), (0.18, 0.1, 0.058), ("#53604f", "#36443e", "#969a83", "#171f1c"), sac=1.18, wide=1.12, gape=0.012, seed=12, warts=0.014, foot=1.3, vox=0.0115,
                         eye="#55685a", more=folds_, finger=0.031, tris=30000)
    # Tusks at the corners of the mouth.
    sk = Skin(part(parts, "frog"))
    bo, hb = [], h + V(0, -0.02, -0.06)
    for a, L in ((-52, 0.1), (-26, 0.055), (30, 0.06), (50, 0.115)):
        d = V(math.sin(math.radians(a)), -math.cos(math.radians(a)), 0)
        p, n = sk.hit(hb + d * 0.6, -d)
        bo.append(([p - d * 0.02 - V(0, 0, 0.03), p + d * 0.016 + V(0, 0, L * 0.35), p + d * 0.004 + V(0, 0, L)], [0.02, 0.0165, 0.001], BONE0, BONE1))
    t = Sdf()
    for p, r, _ in trunk:
        t.ell(p, r, k=0.1)
    # Mantle of lily pads over the shoulders, a white lily for a brooch.
    pads, k_ = [], 0
    pv = Sdf()
    layout = [(180, 0.17, 1.13, 0.2, 62), (128, 0.3, 1.02, 0.19, 48), (232, 0.3, 1.03, 0.2, 48), (95, 0.42, 0.97, 0.165, 40), (265, 0.42, 0.97, 0.17, 40), (155, 0.36, 0.86, 0.2, 26), (205, 0.37, 0.85, 0.19, 24), (180, 0.38, 0.68, 0.185, 14),
              (112, 0.46, 0.8, 0.15, 24), (248, 0.46, 0.8, 0.15, 24)]
    for a, r, z, R0, lie in layout:
        a, e = math.radians(a), math.radians(lie)
        d = V(math.sin(a), -math.cos(a), 0)
        n = nrm(d * math.cos(e + 0.16) + V(0, 0, math.sin(e + 0.16)))  # lie = how flat it lies
        c = sk.hit(V(0, 0.05, z - 0.02) + n * 0.9, -n)[0] + n * (0.022 + R0 * R0 * 0.5 + 0.11 * max(0.0, z - 0.68))
        u = nrm(V(0, 0, 1) - n * n[2]) if abs(n[2]) < 0.98 else V(0, 1, 0)
        M = np.stack([np.cross(u, n), u, n], 1)
        turn = rng.uniform(-0.7, 0.7)
        pads.append((c, M, R0, turn))

        def disc(P, c=c, M=M, R0=R0, turn=turn, a=a):
            q = (P - c) @ M
            rr = np.sqrt(q[..., 0] ** 2 + q[..., 1] ** 2)
            th = np.arctan2(q[..., 0], q[..., 1])
            w = np.angle(np.exp(1j * (th - turn)))
            edge = rr - R0 * (1 + 0.025 * np.sin(th * 7 + a))
            notch = 0.012 + rr * 0.16 - np.abs(np.sin(w)) * rr - (np.abs(w) > 1.2) * 9
            cup = q[..., 2] + rr * rr * 1.0 - 0.012 * ss(R0 * 0.86, R0, rr) - 0.006 * np.sin(th * 5 + a) * rr / R0
            return np.maximum(np.maximum(edge, notch), np.abs(cup) - 0.0085 + 0.003 * ss(0.12, 0.0, np.abs(np.mod(th * 11 / math.tau, 1) - 0.5) * 0.5)) * 0.75
        g_ = rgb(("#3c5c48", "#4c6a4c", "#33524a", "#58705a")[k_ % 4])
        k_ += 1
        pv.fn(disc, c - R0 * 1.1, c + R0 * 1.1, k=0.002, col=g_)

    def leaves(P, N, c):
        best, v = np.full(len(P), 9.0), np.zeros(len(P))
        rim = np.zeros(len(P))
        for c0, M, R0, turn in pads:
            q = (P - c0) @ M
            rr = np.hypot(q[:, 0], q[:, 1])
            d = np.abs(q[:, 2] + rr * rr * 1.0) + np.maximum(rr - R0, 0) * 3
            th = np.arctan2(q[:, 0], q[:, 1])
            use = d < best
            best = np.where(use, d, best)
            v = np.where(use, ss(0.42, 0.5, np.abs(np.mod(th * 11 / math.tau, 1) - 0.5)), v)
            rim = np.where(use, ss(0.8, 1.0, rr / R0), rim)
        c = mix(c, rgb("#8ba088"), v * 0.5)
        c = mix(c, rgb("#5a4a44"), rim * 0.55)
        c = mix(c, rgb("#5c5236"), ss(0.55, 0.72, fbm(P, 9, 4, 8)) * 0.6)
        return c * (0.55 + 0.85 * fbm(P, 12, 3))[:, None]
    parts.append(S.body("pads", pv, mat("pad"), 0.0078, 26000, leaves, uv=3, width=0.003))
    fl = Sdf()
    fn_ = nrm(V(0.55, -0.7, 0.35))
    fc = sk.hit(V(0.05, -0.03, 0.73) + fn_ * 0.9, -fn_)[0] + fn_ * 0.012
    M = frame(fn_)
    for ring_, (m, lift, L) in enumerate(((8, 0.45, 0.085), (7, 0.95, 0.07), (5, 1.6, 0.05))):
        for i in range(m):
            a = i * math.tau / m + ring_ * 0.4
            d = nrm(M @ V(math.cos(a), math.sin(a), lift))
            fl.cone(fc + d * 0.012, fc + d * L, 0.02, 0.006, k=0.004, col=rgb("#b9bcc0"), squash=(tuple(nrm(np.cross(np.cross(d, fn_), d))), 0.35))
    fl.ell(fc + fn_ * 0.02, 0.018, k=0.004, col=rgb("#8f8a68"))
    parts.append(S.body("lily", fl, mat("pad"), 0.0056, 5000, lambda P, N, c: c * (0.75 + 0.4 * fbm(P, 20, 3))[:, None], uv=5, width=0.004))
    # Belt of ship's rope with stolen things, a flap of patched sail in front and behind.
    be, tr = Sdf(), Sdf()
    belt = lambda a, o=0.012: (lambda d: S.hit(t, V(0, 0.03, 0.46 - 0.075 * math.cos(a)), d, 0.7) + d * o)(V(math.sin(a), -math.cos(a), 0))  # noqa: E731
    ropes(be, [belt(a) for a in np.linspace(0, math.tau, 25)], 0.027, ROPE, 34)
    sa = Sdf()
    for sy, y0, zt in ((-1, float(belt(0)[1]), float(belt(0)[2])), (1, float(belt(math.pi)[1]), float(belt(math.pi)[2]))):
        sa.fn(lambda P, sy=sy, y0=y0, zt=zt: np.maximum(np.abs(P[..., 1] - y0 - sy * (0.012 - 0.9 * P[..., 0] ** 2 + 0.013 * np.sin(P[..., 0] * 42 + 4 * noise(P, 5, 3)) * ss(zt, zt - 0.12, P[..., 2]) - 0.1 * (zt - P[..., 2]) * (sy < 0))) - 0.0085, P[..., 2] - zt) * 0.8,
              (-0.24, y0 - 0.1, 0.05), (0.24, y0 + 0.1, zt + 0.02), k=0.004, col=rgb("#4f6568"))
    sa.clip(lambda P: np.abs(P[..., 0]) - 0.17 - 0.03 * noise(P, 6, 3))
    sa.clip(rag(0.13, 0.05, 7, 5))

    def sail(P, N, c):
        q = np.floor(np.stack([P[:, 0] / 0.13 + 0.3, P[:, 2] / 0.12, P[:, 1] * 0 + (P[:, 1] > 0)], 1)).astype(np.float32)
        c = c * (0.65 + 0.75 * noise(q * 0.73, 1.0, 4))[:, None]
        u = np.minimum(np.abs(np.mod(P[:, 0] / 0.13 + 0.3, 1) - 0.5), np.abs(np.mod(P[:, 2] / 0.12, 1) - 0.5))
        return grime(P, mix(c, rgb("#a3a498"), ss(0.47, 0.49, 0.5 - u + 0.0) * (np.mod(P[:, 0] * 60 + P[:, 2] * 60, 1) > 0.5) * 0.6), 0.35, 3, 0.6)
    parts += [S.body("belt", be, mat("cloth"), 0.0082, 9000, dirt(0.5, 2), uv=5), S.body("sail", sa, mat("cloth"), 0.0085, 6000, sail, uv=4)]
    for a, w in ((-0.75, "bell"), (-0.45, "spoon"), (0.5, "ring"), (0.85, "bell")):  # spoils
        p = belt(a, 0.035) - V(0, 0, 0.025)
        if w == "bell":
            tr.cone(p, p - V(0, 0, 0.075), 0.024, 0.043, k=0.004, col=SILVER)
            tr.ell(p - V(0, 0, 0.1), 0.013, k=0.003, col=SILVER_D)
        elif w == "spoon":
            tr.cone(p, p - V(0, 0, 0.1), 0.008, k=0.004, col=SILVER)
            tr.ell(p - V(0, 0, 0.13), (0.024, 0.009, 0.034), k=0.004, col=SILVER)
        else:
            tr.chain([p + V(math.sin(b) * 0.036, 0, -0.045 + math.cos(b) * 0.036) for b in np.linspace(0, math.tau, 13)], [0.0085] * 13, n=1, k=0.003, col=SILVER)
    # The stolen crown: made for a smaller, nobler head; it sits askew between the eyes.
    cc, cn = h + V(0.02, -0.005, 0.15), nrm(V(0.2, -0.12, 1))
    M = frame(cn)
    ringp = lambda a, r, z: cc + M @ V(math.cos(a) * r, math.sin(a) * r, z)  # noqa: E731
    for z, r, w in ((0.0, 0.108, 0.012), (0.042, 0.111, 0.0085)):
        tr.chain([ringp(a, r, z) for a in np.linspace(0, math.tau, 25)], [w] * 25, n=1, k=0.004, col=SILVER * 1.05)
    tr.fn(lambda P: np.maximum(np.abs(np.hypot((P - cc) @ M[:, 0], (P - cc) @ M[:, 1]) - 0.109) - 0.006, np.abs((P - cc) @ cn - 0.02) - 0.024) * 0.9, cc - 0.18, cc + 0.18, k=0.002, col=SILVER * 0.85)
    for i in range(9):
        a = i * math.tau / 9 + 0.3
        L = (0.13, 0.085)[i % 2] * (0.45 if i == 5 else 1)  # one point is broken off
        tr.cone(ringp(a, 0.111, 0.04), ringp(a, 0.124, 0.04 + L), 0.0165, 0.004 if i != 5 else 0.012, k=0.006, col=SILVER * 1.05)
        if i % 2 == 0 and i != 5:  # small moons on the high points
            tr.ell(ringp(a, 0.126, 0.05 + L), 0.0135, k=0.003, col=SILVER * 1.1)
    # The anchor: iron as long as a man, the ring still on it, wrapped where he holds it.
    g = grip["R"]
    fw = nrm(np.cross(np.cross(ANCHOR, V(1, 0, 0.1)), ANCHOR))
    q = lambda u, v=0.0, w=0.0: g + ANCHOR * u + fw * v + np.cross(ANCHOR, fw) * w  # noqa: E731
    an, ic = Sdf(), rgb("#5d6466")
    an.cone(q(-0.3), q(0.78), 0.024, 0.034, k=0.01, col=ic)
    an.chain([q(0.47, -0.33), q(0.62, -0.285), q(0.755, -0.16), q(0.81, 0.0), q(0.755, 0.16), q(0.62, 0.285), q(0.47, 0.33)], [0.014, 0.031, 0.038, 0.047, 0.038, 0.031, 0.014], k=0.02, col=ic)
    an.ell(q(0.83), (0.05, 0.05, 0.05), k=0.03, col=ic)
    for sx in (-1, 1):  # flukes
        an.fn(lambda P, sx=sx: (lambda x, y, z: np.maximum(np.maximum(np.abs(y) - 0.115 * np.clip((x - 0.33) / 0.2, 0, 1), np.abs(z) - 0.017), np.maximum(x - 0.57, 0.33 - x)) * 0.8)(
            (P - g) @ ANCHOR, (P - g) @ np.cross(ANCHOR, fw), ((P - g) @ fw) * sx - 0.33 + 0.3 * ((P - g) @ ANCHOR - 0.47)), q(0.46, sx * 0.31) - 0.22, q(0.46, sx * 0.31) + 0.22, k=0.012, col=ic)
    an.cone(q(-0.24, 0, -0.17), q(-0.24, 0, 0.17), 0.017, k=0.008, col=ic)
    an.chain([q(-0.35 - 0.055 + 0.055 * math.cos(b), 0.055 * math.sin(b)) for b in np.linspace(0, math.tau, 13)], [0.0115] * 13, n=1, k=0.004, col=ic)
    for i in range(16):  # barnacles
        u, a = rng.uniform(0.3, 0.8), rng.uniform(0, 6.28)
        v = rng.choice([-1, 1]) * rng.uniform(0, 0.24)
        b = q(0.8 - abs(v) ** 1.7 * 1.6, v, 0.037) if i % 2 else q(u, math.cos(a) * 0.032, math.sin(a) * 0.032)
        an.ell(b, rng.uniform(0.011, 0.02), k=0.004, col=rgb("#a0a29a"))
    an.disp(lambda P: (fbm(P, 28, 3, 6) - 0.5) * 0.009)
    gr = Sdf()
    wrap(gr, q(-0.13), q(0.14), 0.033, ROPE_D, 13)
    parts += [S.body("anchor", an, mat("iron"), 0.0075, 12000, rusted, uv=4), S.body("grip", gr, mat("cloth"), 0.0065, 4000, dirt(0, 2), uv=6), S.body("silver", tr, mat("silver"), 0.0058, 12000, tarnish, uv=5), S.spikes("tusks", bo, mat("bone"), 7, 3)]
    # Weed dripping from the anchor and the pads.
    it = []
    for i in range(20):
        v = rng.uniform(-0.24, 0.24)
        p = q(0.8 - abs(v) ** 1.7 * 1.6, v, rng.uniform(-0.03, 0.03))
        L = rng.uniform(0.08, 0.24)
        it.append(([p, p + V(0.01, 0, -L * 0.5), p + V(rng.uniform(-0.03, 0.03), 0.01, -L)], 0.013, V(rng.uniform(-1, 1), -1, 0), WEED, WEED_L))
    parts.append(locks("weed", it, m="leaf"))
    return scaled(parts, 1.72)


# ------------------------------------------------------------------ the Hollow Court

NIGHT, NIGHT_D = rgb("#454d55"), rgb("#171b20")
BRIAR, BRIAR_L = rgb("#8f948c"), rgb("#d3d6cf")
KN_ARMS = {"R": ((-0.185, 0.01, 1.465), (-0.285, 0.085, 1.215), (-0.275, -0.165, 1.2)), "L": ((0.185, 0.01, 1.465), (0.27, 0.06, 1.2), (0.285, -0.05, 0.95))}
KN_LEGS = {"R": ((-0.085, 0.02, 0.97), (-0.088, 0.0, 0.54), (-0.085, 0.07, 0.1)), "L": ((0.085, 0.02, 0.97), (0.135, -0.1, 0.55), (0.165, -0.085, 0.1))}
KN_AX = nrm(V(-0.09, -0.13, 1.0))
CH = V(0, -0.005, 1.74)  # middle of a courtier's head


def grip_of(arms, side="R", d=0.078):
    e, w = V(*arms[side][1]), V(*arms[side][2])
    return w + nrm(w - e) * d


def petal(s, a, d, n, L, w, col, curl=0.0, cup=0.25, t=0.0052, prof=((0, 0.45), (0.3, 1.0), (0.65, 0.78), (1, 0.0)), rim=None, k=0.002):
    """A leaf of silver from a along d, its face towards n; curl lifts the tip, cup rounds it across; rim = colour of its raised edge."""
    s.__dict__.setdefault("petals", []).append((V(*a), nrm(V(*d)), V(*n), L, w, col, curl, cup, t, prof, col * 1.15 if rim is None else rim))


def petals(name, s):
    """The leaves of silver collected by petal() on the field s -> one part of clean thin shells."""
    nu, nv = 13, 9
    Vt, Fc, Ct, base = [], [], [], 0
    u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(-1, 1, nv), indexing="ij")
    for a, d, n, L, w, col, curl, cup, t, prof, rim in s.petals:
        n = nrm(n - d * float(n @ d))
        b = np.cross(n, d)
        half = np.interp(u * L, [q[0] * L for q in prof], [q[1] * w for q in prof])
        half = half + 0.02 * w * np.sin(u * 23 + a[0] * 90) * (u > 0.2) * (u < 0.9)
        y = half * v
        off = curl * L * u ** 2 - cup * y * y / w + 0.0075 * np.maximum(1 - np.abs(v) * 2.2, 0) + 0.0045 * ss(0.62, 0.9, np.abs(v)) * (1 - u ** 4)
        thick = t * 1.15 * np.sqrt(np.clip(1 - v ** 4, 0, 1)) * np.minimum(1, 0.25 + u * 9) * np.sqrt(np.clip(1.02 - u ** 4, 0, 1))
        P0 = a + d * (u * L)[..., None] + b * y[..., None]
        edge = np.maximum(ss(0.6, 0.85, np.abs(v)), ss(0.25, 0.0, np.abs(v)) * 0.8)[..., None]
        for sg in (1, -1):
            Vt.append((P0 + n * (off + sg * thick)[..., None]).reshape(-1, 3))
            Ct.append((col * (0.78 if sg > 0 else 0.6) * (1 - edge) + rim * edge * (1 if sg > 0 else 0.7)).reshape(-1, 3))
            k = np.arange(nu * nv).reshape(nu, nv) + base
            f = np.stack([k[:-1, :-1], k[1:, :-1], k[1:, 1:], k[:-1, 1:]], -1).reshape(-1, 4)
            Fc.append(f if sg > 0 else f[:, ::-1])
            base += nu * nv
        k0 = base - 2 * nu * nv
        Fc.append(np.array([(k0 + j, k0 + j + 1, k0 + nu * nv + j + 1, k0 + nu * nv + j) for j in range(nv - 1)]))
    Vt, Ct = np.concatenate(Vt).astype(np.float32), np.concatenate(Ct).astype(np.float32)
    ob = S.to_object(name, Vt, np.concatenate(Fc), mat("silver"), Ct, Vt[:, :2])
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-4)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.polygons.foreach_set("use_smooth", np.ones(len(ob.data.polygons), bool))
    P = S.verts(ob)
    c = np.empty(len(P) * 4, np.float32)
    ob.data.color_attributes["Color"].data.foreach_get("color", c)
    S.set_colour(ob.data, tarnish(P, None, c.reshape(-1, 4)[:, :3]))
    S.box_uv(ob, 4)
    ob["want"] = 46 * len(s.petals)
    return ob


def cuirass(s, base, t, window, lo, hi, col, off=0.0, deep=0.035):
    """A plate that goes well under the cloth beneath it: only its outer face matters, and it never tears when simplified."""
    s.fn(lambda P: (lambda f: np.maximum(np.maximum(f - off - t, off - deep - f), window(P)) * 0.8)(base.eval(P)), lo, hi, k=0.003, col=col)


def visage(m, h, w, k=1.0):
    """A still, sorrowful face with closed lids, added to the field m."""
    at = lambda x, y, z: h + V(x, y, z) * k  # noqa: E731
    R_ = lambda *a: [x * k for x in a]  # noqa: E731
    m.ell(at(0, -0.03, 0.02), R_(0.072, 0.082, 0.1), k=0.02 * k, col=w)
    m.ell(at(0, -0.044, -0.058), R_(0.05, 0.06, 0.066), k=0.05 * k, col=w)
    m.ell(at(0, -0.093, -0.1), R_(0.017, 0.015, 0.014), k=0.026 * k, col=w)  # chin
    m.ell(at(0.031, -0.12, 0.016), R_(0.025, 0.0165, 0.0155), rot(z=20), k=0.014 * k, mode="-", sym=True)
    m.chain([at(0.007, -0.111, 0.033), at(0.03, -0.106, 0.044), at(0.056, -0.085, 0.034)], R_(0.003, 0.0032, 0.002), k=0.013 * k, col=w, sym=True)  # brow
    m.ell(at(0.031, -0.0985, 0.014), R_(0.0185, 0.012, 0.0115), rot(z=20), k=0.004 * k, col=w, sym=True)  # the closed lids
    m.chain([at(0, -0.11, 0.032), at(0, -0.12, 0.002), at(0, -0.1285, -0.02)], R_(0.005, 0.0055, 0.0078), k=0.01 * k, col=w)  # nose
    m.ell(at(0.0088, -0.1185, -0.023), R_(0.0058, 0.008, 0.0052), k=0.006 * k, col=w, sym=True)
    m.chain([at(0.021, -0.1, -0.0575), at(0.008, -0.11, -0.0505), at(0, -0.111, -0.0525)], R_(0.0014, 0.0042, 0.0036), k=0.004 * k, col=w, sym=True)  # lips
    m.chain([at(0.016, -0.102, -0.0595), at(0, -0.1095, -0.0625)], R_(0.0018, 0.0052), k=0.005 * k, col=w, sym=True)


def mask(name, h, white="#aeb5b9", tear=False):
    """The mask of the court -> part."""
    m = Sdf()
    visage(m, h, rgb(white))

    def paint(P, N, c):
        f = P - h
        x, z = np.abs(f[:, 0]), f[:, 2]
        n = fbm(P, 15, 4, 5)
        c = c * (0.84 + 0.3 * n)[:, None]
        shade_ = lambda c, t, col="#39424a": mix(c, rgb(col), t)  # noqa: E731
        c = shade_(c, ss(1.25, 0.35, np.hypot((x - 0.031) / 0.027, (z - 0.018) / 0.019)) * 0.42)
        lid = z - (0.0075 + 26 * (x - 0.031) ** 2)
        c = shade_(c, ss(0.0026, 0.0009, np.abs(lid)) * ss(0.021, 0.017, np.abs(x - 0.031)) * 0.95, "#14181c")
        lip = z + 0.0565 + 9 * x ** 2 - 0.0012 * np.cos(x * 420)
        c = shade_(c, ss(0.0095, 0.004, np.abs(z + 0.0565)) * ss(0.021, 0.014, x) * 0.32, "#5c5660")
        c = shade_(c, ss(0.0022, 0.0008, np.abs(lip)) * ss(0.02, 0.015, x) * 0.85, "#1b1f24")
        c = shade_(c, ss(0.05, 0.075, x) * 0.5)
        c = shade_(c, ss(0.52, 0.72, fbm(P, 10, 4, 13)) * (0.25 if tear else 0.5))
        crack = np.abs(f[:, 0] - (0.02 if tear else -0.03) - 0.012 * np.sin(z * 46) - 0.012 * (noise(P, 60, 3) - 0.5))
        c = shade_(c, ss(0.0022, 0.0006, crack) * ((z > 0.045) if tear else (z > 0.012)) * 0.85, "#20262b")
        if tear:  # a dark tear where the silver has run
            for sx, z1 in ((-1, -0.095), (1, -0.05)):
                wd = 0.0026 * ss(z1, 0.0, z) + 0.0008
                c = shade_(c, ss(1.5, 0.8, np.abs(f[:, 0] - sx * (0.031 + 0.0012 * np.sin(z * 90))) / wd) * (z < 0.007) * (z > z1) * 0.85, "#2a3036")
        return c
    return S.body(name, m, mat("mask"), 0.0031, 14000, paint, uv=5, ao=0.5, width=0.003)


def quilted(s):
    """Seams of a padded coat pressed into the field."""
    s.disp(lambda P: 0.0042 * np.maximum(ss(0.25, 0.0, np.abs(np.sin((P[..., 2] + P[..., 0] * 0.8 + P[..., 1] * 0.5) * 72))), ss(0.25, 0.0, np.abs(np.sin((P[..., 2] - P[..., 0] * 0.8 - P[..., 1] * 0.5) * 72)))))


def padded(P, N, c):
    a = np.minimum(np.abs(np.sin((P[:, 2] + P[:, 0] * 0.8 + P[:, 1] * 0.5) * 72)), np.abs(np.sin((P[:, 2] - P[:, 0] * 0.8 - P[:, 1] * 0.5) * 72)))
    return c * (0.5 + 0.6 * ss(0.0, 0.5, a))[:, None] * (0.6 + 0.8 * fbm(P, 12, 3))[:, None]


def courtier(arms, legs, waist=1.0, with_legs=True):
    """What knight and lady share: mail, breastplate, collar, arms in plate -> dict of fields."""
    ma, si = Sdf(), Sdf()
    body_ = Sdf()
    body_.chain([(0, 0.005, 1.46), (0, 0.0, 1.38), (0, 0.01, 1.21), (0, 0.015, 1.08), (0, 0.02, 0.98)], [0.118, 0.152, 0.099 * waist, 0.108 * waist, 0.138], k=0.05, squash=((0, 1, 0), 0.8))
    body_.ell((0.066, -0.07, 1.385), (0.07, 0.062, 0.075), k=0.045, sym=True)
    ma.ops += [(m, f, a, b, k, NIGHT) for m, f, a, b, k, _ in body_.ops]
    ma.chain([(0, 0.01, 1.5), (0, 0.0, 1.62)], [0.07, 0.058], k=0.03, col=NIGHT)
    for side, sx in (("R", -1), ("L", 1)):
        sh, el, wr = (V(*p) for p in arms[side])
        ma.chain([sh, lerp(sh, el, 0.5), el], [0.068, 0.056, 0.046], k=0.03, col=NIGHT)
        ma.chain([el, lerp(el, wr, 0.4), wr], [0.046, 0.046, 0.032], k=0.02, col=NIGHT)
        M = frame(nrm(wr - el))
        si.cone(lerp(el, wr, 0.2), lerp(el, wr, 0.92), 0.056, 0.041, k=0.004, col=SILVER)  # vambrace
        for t, r in ((0.2, 0.0595), (0.56, 0.0525), (0.93, 0.0445)):
            si.ell(lerp(el, wr, t), (r, r, 0.0075), M, k=0.002, col=SILVER * 1.15)
        out = nrm(-(nrm(sh - el) + nrm(wr - el)) + V(sx * 0.3, 0, 0))
        si.ell(el + out * 0.008, (0.056, 0.056, 0.056), k=0.006, col=SILVER)  # elbow with a thorn
        si.cone(el + out * 0.045, el + out * 0.125 + V(0, 0, 0.02), 0.024, 0.0025, k=0.02, col=SILVER * 1.1)
        si.cone(lerp(sh, el, 0.38), lerp(sh, el, 0.78), 0.066, 0.056, k=0.004, col=SILVER * 0.92)
        for t, r in ((0.38, 0.0695), (0.78, 0.0595)):
            si.ell(lerp(sh, el, t), (r, r, 0.007), frame(sh - el), k=0.002, col=SILVER * 1.15)
        if with_legs:
            hp, kn, an = (V(*p) for p in legs[side])
            ma.chain([hp, lerp(hp, kn, 0.5), kn], [0.094, 0.082, 0.056], k=0.04, col=NIGHT)
            ma.chain([kn, lerp(kn, an, 0.35) + V(0, 0.012, 0), an], [0.056, 0.054, 0.036], k=0.02, col=NIGHT)
            si.chain([lerp(hp, kn, 0.3), lerp(hp, kn, 0.6), lerp(hp, kn, 0.86)], [0.097, 0.09, 0.066], k=0.012, col=SILVER * 0.95)
            si.chain([lerp(kn, an, 0.14), lerp(kn, an, 0.34) + V(sx * 0.004, 0.019, 0), lerp(kn, an, 0.62) + V(0, 0.01, 0), lerp(kn, an, 0.96)], [0.057, 0.066, 0.05, 0.041], k=0.012, col=SILVER)
            si.cone(lerp(kn, an, 0.12) + V(0, -0.058, 0), lerp(kn, an, 0.9) + V(0, -0.04, 0), 0.0085, 0.006, k=0.012, col=SILVER * 1.15)
            for p, dd, r in ((lerp(hp, kn, 0.32), kn - hp, 0.1025), (lerp(hp, kn, 0.85), kn - hp, 0.0745), (lerp(kn, an, 0.94), an - kn, 0.049)):
                si.ell(p, (r, r, 0.0075), frame(dd), k=0.002, col=SILVER * 1.15)
            si.ell(kn + V(0, -0.012, 0), (0.062, 0.064, 0.064), k=0.006, col=SILVER)
            petal(si, kn + V(0, -0.066, -0.05), (0, -0.12, 1), (0, -1, -0.1), 0.17, 0.036, SILVER * 1.08, curl=0.2, cup=1.1, rim=SILVER * 1.2)
            g = V(an[0], an[1], 0)
            si.ell(g + V(0, 0.012, 0.052), (0.045, 0.062, 0.052), k=0.02, col=SILVER)
            si.chain([g + V(0, -0.02, 0.062), g + V(sx * 0.012, -0.1, 0.042), g + V(sx * 0.022, -0.205, 0.02)], [0.044, 0.038, 0.006], k=0.02, col=SILVER, squash=((0, 0, 1), 0.85))
            for t in (0.25, 0.45, 0.65):
                si.ell(g + V(sx * 0.01 * t, -0.02 - 0.21 * t, 0.056 - 0.032 * t), (0.048 - 0.02 * t, 0.007, 0.042 - 0.018 * t), rot(x=-18), k=0.002, col=SILVER * 1.15)
    si.box((0, 0, -0.05), (1, 1, 0.05), mode="-", k=0.002, round=0.001)
    # Breastplate, drawn in at the waist, a keel down the middle, open at the arms.
    lo, hi = V(-0.3, -0.27, 1.0), V(0.3, 0.25, 1.62)

    def breast(P):
        x, y, z = np.abs(P[..., 0]), P[..., 1], P[..., 2]
        out = np.maximum(z - 1.5 + 0.055 * ss(0.1, 0.02, x) * (y < 0), 1.095 - z - 0.05 * ss(0.11, 0.0, x))
        return np.maximum(out, 0.08 - np.sqrt((x - 0.205) ** 2 + ((z - 1.435) * 0.8) ** 2))
    b2 = Sdf().fn(lambda P: body_.eval(P) - 0.012 * ss(0.05, 0.0, np.abs(P[..., 0])) * (P[..., 1] < 0), lo, hi, k=0.001)
    cuirass(si, b2, 0.0068, breast, lo, hi, SILVER, 0.012)
    cuirass(si, b2, 0.0098, lambda P: np.abs(breast(P) + 0.0065) - 0.0065, lo, hi, SILVER * 1.18, 0.012)
    for z0 in (1.17, 1.215, 1.26):  # lames over the belly
        cuirass(si, b2, 0.0088, lambda P, z0=z0: np.maximum(np.abs(P[..., 2] - z0 - 0.45 * np.abs(P[..., 0])) - 0.0045, np.maximum(np.abs(P[..., 0]) - 0.13, P[..., 1])), lo, hi, SILVER * 1.15, 0.013)
    col_ = Sdf().chain([(0, 0.005, 1.45), (0, 0.01, 1.54), (0, 0.02, 1.64)], [0.15, 0.1, 0.092], k=0.02)
    plate(si, col_, 0.0095, lambda P: np.maximum(P[..., 2] - 1.605 - 0.35 * P[..., 1], 1.49 - P[..., 2] - 0.05 * ss(0.12, 0.0, np.abs(P[..., 0]))), lo, V(0.3, 0.3, 1.72), SILVER, 0.004)
    plate(si, col_, 0.0125, lambda P: np.abs(P[..., 2] - 1.6 - 0.35 * P[..., 1]) - 0.0065, lo, V(0.3, 0.3, 1.72), SILVER * 1.18, 0.004)
    si.disp(lambda P: (fbm(P, 24, 3, 6) - 0.5) * 0.0022 + 0.0025 * ss(0.66, 0.8, noise(P, 17, 12)))  # small dents
    quilted(ma)

    def engraved(P, N, c):
        """Tarnish and a fine tendril scratched into the breast."""
        c = tarnish(P, N, c)
        x, z = np.abs(P[:, 0]), P[:, 2]
        on = (P[:, 1] < -0.05) & (z > 1.27) & (z < 1.47) & (x < 0.14)
        d = np.minimum(np.abs(x - 0.05 - 0.028 * np.sin((z - 1.27) * 42)), np.abs(np.hypot(x - 0.062, z - 1.4) - 0.022))
        return mix(c, rgb("#23292e"), on * ss(0.004, 0.0015, d) * 0.7)
    return ma, si, engraved


def mailed(P, N, c):
    q = np.stack([C.angle(P) * 0.15 / 0.012, P[:, 2] / 0.0085], 1)
    r = np.floor(q[:, 1])
    u = np.mod(q[:, 0] + 0.5 * np.mod(r, 2), 1) - 0.5
    ring = ss(0.32, 0.1, np.abs(np.hypot(u, q[:, 1] - r - 0.5) - 0.36))
    return c * (0.55 + 0.7 * ring)[:, None] * (0.75 + 0.5 * fbm(P, 9, 3))[:, None]


def court_cloth(P, N, c):
    n = fbm(P, 7, 4, 3)
    c = c * (0.55 + 0.85 * n)[:, None]
    c = mix(c, rgb("#8f8b90"), ss(0.55, 0.75, fbm(P * V(1, 1, 0.3), 12, 3, 7)) * 0.5)
    vine = np.abs(np.sin(C.angle(P) * 9 + 1.6 * np.sin(P[:, 2] * 17)))
    c = mix(c, rgb("#a9afb6"), ss(0.09, 0.03, vine) * ss(0.35, 0.55, fbm(P, 15, 3, 8)) * 0.5)
    return mix(c, rgb("#1d221f"), ss(0.45, 0.02, P[:, 2] + (n - 0.5) * 0.35) * 0.75)


def only_solid(*fields):
    a = Sdf()
    for f in fields:
        a.ops += [o for o in f.ops if o[0] == "+"]
    return a


def briar(parts, field, paths, rng, blooms=(), leaves=0.36, thorn=0.028, name="briar", end=True):
    """White briar: paths of (start, direction, length, thickness) crawl over the field; blooms = (place, face, size) of white roses."""
    st, th, lv = [], [], []
    for p, d, L, r in paths:
        n = max(8, int(L / 0.045))
        pts = S.creep(field, p, d, L, rng, n, 0.26, r * 0.7)
        m = len(pts)
        out = lambda q: field.normal(np.array([q], np.float32), 0.01)[0]  # noqa: E731
        rad = [r * (1 - 0.65 * i / (m + 1)) for i in range(m)]
        if end:  # the tip lifts off like a feeler
            nn = out(pts[-1])
            pts, rad = pts + [pts[-1] + (pts[-1] - pts[-2]) * 0.8 + nn * 0.03, pts[-1] + (pts[-1] - pts[-2]) * 1.2 + nn * 0.085], rad + [r * 0.35, 0.0012]
        st.append((pts, rad, BRIAR, BRIAR_L))
        for i in range(1, m):
            q, t = pts[i], nrm(pts[i] - pts[i - 1])
            nn = out(q)
            sd = np.cross(t, nn) * (1 if i % 2 else -1)
            dd = nrm(nn * 0.8 + sd * 0.8 - t * 0.35)
            th.append(([q + dd * r * 0.3, q + dd * thorn * 0.55, q + dd * thorn + t * 0.008], [r * 0.6, r * 0.34, 0.0008], BRIAR_L * 0.9, BRIAR_L))
            if rng.random() < leaves:
                e = nrm(nn * 0.7 - sd + t * 0.5)
                lv.append(([q, q + e * 0.03, q + e * 0.062 + nn * 0.004], 0.026, nrm(nn + rng.normal(0, 0.3, 3)), rgb("#7d8a80"), rgb("#c3cbc0")))
    parts += [S.spikes(name, st, mat("bone"), 6, 2), S.spikes(name + "_thorns", th, mat("bone"), 4, 1)]
    if lv:
        parts.append(locks(name + "_leaves", lv, m="leaf"))
    if len(blooms):
        fl = Sdf()
        for p, n, R0 in blooms:
            M = frame(n)
            for j, (m, lift, L) in enumerate(((6, 0.35, 1.0), (5, 0.9, 0.82), (4, 1.9, 0.62))):
                for i in range(m):
                    a = i * math.tau / m + j * 0.5
                    d = nrm(M @ V(math.cos(a), math.sin(a), lift))
                    x = nrm(np.cross(d, V(*n)))
                    fl.ell(V(*p) + d * R0 * L * 0.6, V(0.42, 0.14, 0.5) * R0 * L, np.stack([x, np.cross(d, x), d], 1), k=0.003, col=rgb("#c2c4c8") * (1.05 - 0.1 * j))
            fl.ell(V(*p) + nrm(V(*n)) * R0 * 0.3, R0 * 0.2, k=0.004, col=rgb("#74808a"))
        parts.append(S.body(name + "_roses", fl, mat("pad"), 0.0052, 9000, lambda P, N, c: c * (0.7 + 0.45 * fbm(P, 22, 3))[:, None], uv=5, width=0.004))


def long_sword(g, ax, L, flat, w=0.026):
    """A slim cross-hilted sword from the grip g along ax -> parts."""
    ax = nrm(V(*ax))
    n = nrm(V(*flat) - ax * float(V(*flat) @ ax))
    e = np.cross(ax, n)
    q = lambda u, v=0.0: g + ax * u + e * v  # noqa: E731
    U = (0.1, 0.32, 0.6, 0.85, 0.97, 1.0)
    W = (1.0, 0.92, 0.8, 0.66, 0.36, 0.02)
    sp = [C.blade("blade", [q(u if i == 0 else u * L) for i, u in enumerate(U)], [w * x for x in W], 0.0062, n, rgb("#7f888e"), rgb("#c8ced2"), mat("silver"))]
    hi = Sdf()
    hi.chain([q(0.13, -0.15), q(0.098, -0.09), q(0.09, 0), q(0.098, 0.09), q(0.13, 0.15)], [0.004, 0.0105, 0.017, 0.0105, 0.004], k=0.006, col=SILVER * 1.1)
    hi.chain([q(0.1), q(0.16)], [0.02, 0.006], k=0.006, col=SILVER * 1.1, squash=(tuple(n), 0.6))
    hi.chain([q(-0.17 + 0.034 * math.cos(a), 0.034 * math.sin(a)) for a in np.linspace(0.5, math.tau - 0.5, 11)], [0.002, 0.006, 0.0085, 0.01, 0.0105, 0.011, 0.0105, 0.01, 0.0085, 0.006, 0.002], n=1, k=0.004, col=SILVER * 1.1)
    gr = Sdf()
    wrap(gr, q(-0.135), q(0.085), 0.0125, NIGHT * 0.9, 13)
    return [keep(sp[0]), S.body("hilt", hi, mat("silver"), 0.0048, 4000, tarnish, uv=5), S.body("swordgrip", gr, mat("leather"), 0.0052, 2200, dirt(0, 2), uv=6)]


def stance(P):
    """He stands on one leg, the hip out, the shoulder above it sunk; long legs."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    hip = np.exp(-((z - 1.0) / 0.3) ** 2)
    return np.stack([x - 0.034 * hip + 0.012 * ss(1.35, 1.6, z), y - 0.018 * ss(1.0, 1.35, z) + 0.022 * ss(1.4, 1.75, z), z + 0.06 * np.minimum(z, 1.0) + x * (0.085 * ss(1.2, 1.45, z) * ss(0.5, 0.25, np.abs(x)) - 0.05 * hip * (z > 0.6))], 1).astype(np.float32)


def court_knight():
    rng = np.random.default_rng(211)
    ma, si, engraved = courtier(KN_ARMS, KN_LEGS)
    # Skirt of silver leaves, two rows.
    hip = Sdf().chain([(0, 0.012, 1.1), (0, 0.015, 1.0), (0, 0.02, 0.8)], [0.122, 0.152, 0.185], k=0.02, squash=((0, 1, 0), 0.86))
    for n, z, L, w, ph, c in ((10, 1.03, 0.27, 0.062, 0.0, 0.92), (9, 1.085, 0.17, 0.056, 0.35, 1.05)):
        for i in range(n):
            a = i * math.tau / n + ph
            d = V(math.sin(a), -math.cos(a), 0)
            p = S.hit(hip, (0, 0.015, z), d, 0.4) + d * (0.012 if n == 10 else 0.022)
            petal(si, p, d * 0.27 - V(0, 0, 1), d, L * (1.12 if abs(math.sin(a)) > 0.6 else 1.0), w, SILVER * c, curl=0.1, cup=0.5, rim=SILVER * 1.18, prof=((0, 0.75), (0.45, 1.0), (0.75, 0.7), (1, 0.0)))
    # Shoulders: leaves swept out and back, the left higher.
    for sx, m in ((-1, 3), (1, 4)):
        c = V(sx * 0.2, 0.01, 1.475)
        si.ell(c, (0.09, 0.098, 0.082), rot(y=sx * 18), k=0.006, col=SILVER)
        for i in range(m):
            t = i / 3
            d = nrm(V(sx * (0.95 - 0.12 * i), 0.18 + 0.34 * t, -0.62 + 0.42 * i))
            petal(si, c + V(0, 0.012 * i, 0.045 + 0.014 * i), d, V(sx * 0.35, -0.1, 1), 0.2 + 0.035 * i, 0.088 - 0.008 * i, SILVER * (0.92 + 0.07 * i), curl=0.1 + 0.05 * i, cup=0.75, rim=SILVER * 1.2, prof=((0, 0.7), (0.35, 1.0), (0.7, 0.62), (1, 0.0)))
    # Hands.
    gr = grip_of(KN_ARMS, "R", 0.066)
    hand(si, gr, KN_AX, (0.1, 1, 0.1), 0.0125, 0.0145, SILVER * 0.85, side=-1)
    hand(si, grip_of(KN_ARMS, "L", 0.075), (0.15, 1, 0.1), (0.75, 0, 0.55), 0.04, 0.0135, SILVER * 0.85, side=-1, arc=(10, 95))
    # Helm: a closed lily, tall, leaning back; before it the mask.
    h = CH
    he = Sdf()
    he.ell(h + V(0, 0.028, 0.02), (0.088, 0.103, 0.125), k=0.02, col=SILVER * 0.8)
    he.chain([h + V(0, 0.04, -0.06), h + V(0, 0.03, -0.12)], [0.082, 0.074], k=0.03, col=SILVER * 0.8)
    for a, L, w in ((0, 0.36, 0.058), (38, 0.35, 0.06), (-38, 0.35, 0.06), (80, 0.3, 0.062), (-80, 0.3, 0.062), (130, 0.27, 0.07), (-130, 0.27, 0.07)):
        r = math.radians(a)
        d = V(math.sin(r), -math.cos(r), 0)
        p = h + V(d[0] * 0.083, 0.028 + d[1] * 0.1, 0.045 - 0.055 * (abs(a) > 60))
        petal(he, p, V(-d[0] * 0.12, 0.24 - d[1] * 0.08, 1.0), d, L, w, SILVER * (0.92 + 0.12 * (a == 0) + 0.06 * (abs(a) == 80)), curl=0.09, cup=0.9, rim=SILVER * 1.25, prof=((0, 0.8), (0.24, 1.0), (0.5, 0.6), (0.78, 0.2), (1, 0.0)))
    he.ell(h + V(0, -0.055, -0.012), (0.078, 0.07, 0.13), k=0.006, mode="-")
    parts = [S.body("mail", ma, mat("cloth"), 0.0072, 14000, padded, uv=6), S.body("silver", si, mat("silver"), 0.0062, 70000, engraved, uv=4, width=0.0022),
             S.body("helm", he, mat("silver"), 0.0058, 20000, tarnish, uv=4, width=0.0022), mask("mask", h)]
    # A narrow mantle from the left shoulder, long and torn.
    ca = Sdf()

    def back(P):
        z = P[..., 2]
        return 0.118 + 0.05 * ss(1.4, 1.1, z) + 0.2 * np.maximum(1.45 - z, 0) ** 1.3 + 0.013 * np.sin(P[..., 0] * 46 + 3 * noise(P, 4, 2)) * ss(1.45, 1.1, z) - 1.2 * np.maximum(np.abs(P[..., 0] - 0.03) - 0.13, 0) ** 1.5
    ca.fn(lambda P: (np.abs(P[..., 1] - back(P)) - 0.0082) * 0.85, (-0.26, 0.0, 0.1), (0.32, 0.55, 1.52), k=0.004, col=rgb("#4b5458"))
    ca.clip(lambda P: np.maximum(P[..., 2] - 1.5 - 0.16 * (P[..., 0] - 0.1), np.abs(P[..., 0] - 0.05 - 0.02 * (1.5 - P[..., 2])) - 0.115 - 0.075 * (1.5 - P[..., 2]) - 0.02 * noise(P, 8, 3)))
    ca.clip(lambda P: 0.3 + 0.16 * noise(P * V(1, 1, 0), 13, 6) + 0.06 * noise(P * V(1, 1, 0), 40, 2) - P[..., 2])
    for x0, zt in ((0.1, 0.72), (-0.03, 0.6)):
        ca.clip(lambda P, x0=x0, zt=zt: np.where(P[..., 2] < zt, 0.006 + 0.09 * np.clip(zt - P[..., 2], 0, 1), 0.006 - (P[..., 2] - zt)) - np.abs(P[..., 0] - x0 - 0.02 * np.sin(P[..., 2] * 17)))
    parts.append(tidy(S.body("mantle", ca, mat("cloth"), 0.0085, 12000, court_cloth, uv=4)))
    parts += long_sword(gr, KN_AX, 1.18, (0.25, -1, 0))
    parts += [petals("petals", si), petals("crest", he)]
    want(parts, silver=8600, mail=2600, helm=700, mask=1300, mantle=900, blade=110, hilt=260, swordgrip=90)
    briar(parts, only_solid(si, ma), [((0.13, -0.05, 1.12), (-1, -0.6, 0.45), 0.62, 0.0115), ((-0.05, -0.13, 1.14), (0.9, -0.2, 1), 0.55, 0.011), ((0.0, 0.12, 1.2), (1, 0, 0.8), 0.5, 0.01), ((0.2, -0.08, 1.5), (0.4, 0.6, 0.4), 0.34, 0.01),
                                      ((0.23, 0.05, 1.33), (0.5, -1, 0.3), 0.3, 0.009), ((0.12, -0.15, 0.8), (0.8, 0.5, -0.7), 0.36, 0.009)], rng,
          [(V(0.2, -0.07, 1.58), V(0.3, -0.7, 0.7), 0.046), (V(0.05, -0.17, 1.33), V(0.2, -1, 0.35), 0.038), (V(0.265, -0.07, 1.47), V(0.7, -0.7, 0.3), 0.034)])
    g1 = stance(gr[None])[0] - gr
    for p in parts:  # the sword stays straight
        held_ = p.name.split(".")[0] in ("blade", "hilt", "swordgrip")
        E.put(p, S.verts(p) + g1 if held_ else stance(S.verts(p)))
    return scaled(parts, 1.02)


CL_ARMS = {"R": ((-0.17, 0.01, 1.465), (-0.29, 0.07, 1.23), (-0.34, -0.17, 1.24)), "L": ((0.17, 0.01, 1.465), (0.275, 0.05, 1.21), (0.2, -0.2, 1.14))}


def cloth_grid(name, G_, paint, a, b, base):
    P = G_.reshape(-1, 3)
    N = np.cross(np.roll(G_, -1, 1) - np.roll(G_, 1, 1), np.gradient(G_, axis=0)).reshape(-1, 3)
    N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9
    ob = S.to_object(name, P, grid_faces(*G_.shape[:2]), mat("cloth"), paint(P, N, np.tile(base, (len(P), 1)).astype(np.float32)), P[:, :2])
    S.box_uv(ob, 3)
    ob["grid"] = [G_.shape[0], G_.shape[1], a, b]
    return ob


def court_lady():
    rng = np.random.default_rng(223)
    ma, si, engraved = courtier(CL_ARMS, KN_LEGS, 0.92, False)
    gl = grip_of(CL_ARMS, "R", 0.064)
    hand(si, gl, (0, 0, 1), (0.1, 1, 0.0), 0.012, 0.0135, SILVER * 0.85, side=-1)
    hand(si, grip_of(CL_ARMS, "L", 0.07), (0.25, 0.7, -0.35), (0.3, 0.1, -0.9), 0.045, 0.0125, SILVER * 0.85, side=1, arc=(10, 80))
    # The gown: scales at the hips that turn into heavy cloth, a train behind.
    o = Sdf()
    q = S.spline([(0, 0.015, 1.13, 0.112), (0, 0.02, 0.98, 0.172), (0, 0.035, 0.72, 0.238), (0, 0.075, 0.4, 0.33), (0, 0.14, 0.15, 0.415), (0, 0.19, -0.12, 0.5)], 4)
    for a, b in zip(q[:-1], q[1:]):
        o.cone(a[:3], b[:3], float(a[3]), float(b[3]), k=0.03)
    o.chain([(0, 0.2, 0.5), (0, 0.42, 0.18), (0, 0.68, -0.03)], [0.17, 0.24, 0.17], k=0.22)
    o.chain([(0, 0.55, 0.0), (0, 0.98, -0.07)], [0.2, 0.13], k=0.2)

    def wave(P):
        """Deep upright pleats, fine at the hips, heavy at the hem."""
        a = C.angle(P, (0, 0.06))
        z = P[..., 2]
        fine = 0.5 - np.abs(np.sin(11 * a + 1.5 * noise(P * V(1, 1, 0.25), 5, 5)))
        return 0.044 * ss(0.98, 0.35, z) * fine + 0.012 * ss(0.8, 0.3, z) * np.sin(29 * a + 2)
    row, col = 0.036, 0.04

    def scale(P):
        z = P[..., 2] / row
        r = np.floor(z)
        a = C.angle(P, (0, 0.03)) * 0.2 / col + 0.5 * np.mod(r, 2)
        u, v = np.abs(a - np.floor(a) - 0.5) * 2, z - r
        return ss(0.0, 0.16, v - 0.55 * u * u), noise(np.stack([np.floor(a), r, r * 0], -1).astype(np.float32) * 0.73, 1.0, 5)
    fade = lambda P: ss(0.6, 0.86, P[..., 2] + 0.16 * (noise(P * V(1, 1, 0.2), 14, 4) - 0.5))  # noqa: E731
    nr, nc = 73, 396
    ang = np.linspace(0, math.tau, nc, endpoint=False)
    dr = np.stack([np.sin(ang), -np.cos(ang)], 1)
    rows = []
    for k_ in range(57):
        t = k_ / 56
        cy = float(np.interp(t, [0, 0.4, 0.75, 1], [0.015, 0.05, 0.16, 0.3]))
        hem = 0.012 + 0.03 * noise(np.stack([dr[:, 0] * 0.4, cy + dr[:, 1] * 0.4, ang * 0], 1).astype(np.float32), 16, 3)
        z = 1.112 + (hem - 1.112) * t
        rad = np.linspace(0.03, 1.25, 170)
        P = np.zeros((170, nc, 3), np.float32)
        P[..., 0], P[..., 1], P[..., 2] = rad[:, None] * dr[:, 0], cy + rad[:, None] * dr[:, 1], z
        f = (o.eval(P.reshape(-1, 3)) + wave(P.reshape(-1, 3))).reshape(170, nc)
        last = np.clip(169 - np.argmax((f < 0)[::-1], 0), 0, 168)
        c_ = np.arange(nc)
        f0, f1 = f[last, c_], f[last + 1, c_]
        q_r = rad[last] + (rad[1] - rad[0]) * np.clip(f0 / (f0 - f1 + 1e-9), 0, 1)
        rows.append((q_r, z, cy))
    for k_ in range(16):  # the lining, a finger's breadth inside
        q_r, z, cy = rows[56 - int(round(k_ * 56 / 15))]
        if k_:  # without the folds: always behind the deepest of them
            q_r = np.min([np.roll(q_r, i) for i in range(-15, 16, 3)], 0)
            q_r = np.mean([np.roll(q_r, i) for i in range(-9, 10, 3)], 0) - 0.02
        rows.append((q_r - 0.012, z + (0.004 if k_ == 0 else 0), cy))
    G_ = np.array([np.stack([a_ * dr[:, 0], c_ + a_ * dr[:, 1], z_ + 0 * ang], 1) for a_, z_, c_ in rows], np.float32)

    def gown(P, N, c):
        s_, tone = scale(P)
        return mix(court_cloth(P, N, c), SILVER * (0.42 + 0.75 * tone)[:, None] * (0.4 + 0.7 * s_)[:, None], fade(P))
    parts = [S.body("mail", ma, mat("cloth"), 0.0072, 9000, padded, uv=6), cloth_grid("gown", G_, lambda P, N, c: gown(P, N, c) * (0.45 + 0.75 * ss(0.022, -0.02, wave(P)))[:, None] * np.where(np.arange(nr * nc) < 57 * nc, 1.0, 0.3)[:, None], 4, 3, rgb("#6e6870"))]
    # Long leaves of plate over the hips.
    hip = Sdf().chain([(0, 0.015, 1.13), (0, 0.02, 0.98), (0, 0.03, 0.75)], [0.115, 0.178, 0.232], k=0.02)
    for a, L, w in ((0, 0.42, 0.055), (0.62, 0.5, 0.064), (-0.62, 0.5, 0.064), (1.3, 0.42, 0.066), (-1.3, 0.42, 0.066), (2.05, 0.34, 0.066), (-2.05, 0.34, 0.066), (2.8, 0.3, 0.06), (-2.8, 0.3, 0.06)):
        d = V(math.sin(a), -math.cos(a), 0)
        petal(si, S.hit(hip, (0, 0.018, 1.1), d, 0.4) + d * 0.022, d * 0.36 - V(0, 0, 1), d, L, w, SILVER * 0.98, curl=0.03, cup=0.5, rim=SILVER * 1.2, prof=((0, 0.6), (0.4, 1.0), (0.75, 0.62), (1, 0.0)))
    band(si, hip, (0, 0.0, 1), 1.105, 0.014, 0.03, (-0.3, -0.3, 1.0), (0.3, 0.3, 1.2), SILVER * 1.15)
    for sx in (-1, 1):  # small high shoulders, leaf over leaf, the last one upright
        c = V(sx * 0.18, 0.012, 1.48)
        si.ell(c, (0.078, 0.086, 0.072), rot(y=sx * 18), k=0.006, col=SILVER)
        for i in range(3):
            d = nrm(V(sx * (0.8 - 0.22 * i), 0.1 + 0.12 * i, -0.45 + 0.62 * i))
            petal(si, c + V(0, 0.012 * i, 0.04), d, V(sx * 0.4, -0.2, 1) if i < 2 else V(sx, -0.3, 0.3), 0.16 + 0.05 * i, 0.07 - 0.012 * i, SILVER * (0.95 + 0.08 * i), curl=0.12, cup=0.8, rim=SILVER * 1.2)
    h = CH
    he = Sdf()
    he.ell(h + V(0, 0.03, 0.01), (0.084, 0.1, 0.118), k=0.02, col=SILVER * 0.7)
    he.ell(h + V(0, -0.055, -0.012), (0.078, 0.07, 0.13), k=0.006, mode="-")
    parts += [S.body("silver", si, mat("silver"), 0.0062, 56000, engraved, uv=4, width=0.0022), S.body("helm", he, mat("silver"), 0.007, 4000, tarnish, uv=4), mask("mask", h, "#d3d7d8", True)]
    # The crown: briar turned to silver, long thorns like the rays of a dark star.
    cr, th = [], []
    cc = h + V(0, 0.02, 0.075)
    for j in range(3):
        cr.append(([cc + V(math.cos(a) * (0.1 + 0.008 * math.sin(3 * a + j * 2.1)), math.sin(a) * (0.115 + 0.008 * math.cos(3 * a + j * 2.1)), 0.014 * math.sin(4 * a + j * 2.1)) for a in np.linspace(0, math.tau, 17)], [0.0095] * 17, BRIAR, BRIAR_L))
    for i in range(17):
        a = i * math.tau / 17 - math.pi / 2
        big = (0.31, 0.15, 0.22)[i % 3] * (1.0 if i else 1.15)
        d = V(math.cos(a), math.sin(a), 0)
        p = cc + d * V(0.1, 0.115, 0)
        up = 0.55 + 0.35 * (i % 2)
        side = V(-d[1], d[0], 0) * (0.05 * (-1) ** i)
        th.append(([p - d * 0.01, p + (d * 0.6 + V(0, 0, up) + side) * big * 0.5, p + (d * 0.72 + V(0, 0, up * 1.25)) * big], [0.0125, 0.0075, 0.0008], SILVER_D, BRIAR_L))
    parts += [S.spikes("crown", cr, mat("bone"), 6, 2), keep(S.spikes("rays", th, mat("silver"), 5, 2))]
    # The veil falls from the crown over the back of the head to the hips.
    ve = Sdf()
    vf = Sdf().ell(h + V(0, 0.035, 0.03), (0.105, 0.125, 0.125), k=0.05)
    vf.chain([h + V(0, 0.05, -0.02), (0, 0.09, 1.55), (0, 0.12, 1.35), (0, 0.16, 1.05), (0, 0.23, 0.72)], [0.105, 0.15, 0.2, 0.2, 0.22], k=0.05, squash=((0, 1, 0), 0.75))
    wv = folds(11, 0.012, 1.7, 1.2, 9, (0, 0.05))
    ve.fn(lambda P: np.abs(vf.eval(P) + wv(P)) - 0.0078, (-0.32, -0.2, 0.6), (0.32, 0.5, 1.93), k=0.004, col=rgb("#87828a"))
    ve.clip(lambda P: 0.045 + 0.06 * ss(1.6, 1.45, P[..., 2]) - 0.03 * ss(1.72, 1.8, P[..., 2]) - P[..., 1])
    ve.clip(rag(0.86, 0.09, 8, 4, (0, 0.1)))

    def gauze(P, N, c):
        c = c * (0.62 + 0.75 * fbm(P * V(1, 1, 0.35), 13, 4, 5))[:, None]
        return mix(c, rgb("#39404a"), ss(1.15, 0.8, P[:, 2] + 0.2 * (fbm(P, 9, 3) - 0.5)) * 0.65)
    parts.append(tidy(S.body("veil", ve, mat("cloth"), 0.0085, 12000, gauze, uv=4)))
    # The glaive: a reed-thin pole, a blade like the last sliver of the moon.
    q_ = lambda z, x=0.0, y=0.0: V(gl[0] + x, gl[1] + y, z)  # noqa: E731
    po = Sdf()
    po.cone(q_(0.03), q_(2.02), 0.0125, 0.0115, k=0.004, col=NIGHT * 1.4)
    for z, r in ((0.04, 0.018), (0.5, 0.0165), (1.0, 0.0165), (1.62, 0.0165), (1.98, 0.0195), (2.03, 0.0165)):
        po.ell(q_(z), (r, r, 0.015), k=0.004, col=SILVER * 1.1)
    po.cone(q_(0.03), q_(0.0), 0.0125, 0.003, k=0.004, col=SILVER)
    fw = nrm(V(-0.45, -0.9, 0))
    n = np.cross(V(0, 0, 1), fw)
    bq = lambda u, v: q_(2.02) + V(0, 0, u) + fw * v  # noqa: E731
    parts.append(S.body("pole", po, mat("silver"), 0.0056, 5000, tarnish, uv=5))
    parts.append(steel("glaive", [bq(0.0, -0.014), bq(0.16, -0.045), bq(0.34, -0.04), bq(0.52, 0.02), bq(0.66, 0.125)], [bq(0.02, 0.018), bq(0.15, 0.045), bq(0.31, 0.062), bq(0.47, 0.088), bq(0.655, 0.13)], n, 0.0062, rgb("#7f888e"), rgb("#ccd2d6"), m="silver", seed=9))
    parts.append(steel("hook", [bq(0.02, -0.012), bq(0.03, -0.06), bq(0.085, -0.115)], [bq(0.075, -0.02), bq(0.07, -0.062), bq(0.09, -0.116)], n, 0.0052, rgb("#7f888e"), rgb("#ccd2d6"), m="silver", seed=2))
    parts.append(petals("petals", si))
    want(parts, silver=6800, mail=1500, gown=4752, veil=1300, helm=250, mask=1300, pole=300, glaive=160, hook=50, rays=680)
    briar(parts, only_solid(si, ma), [((-0.1, -0.09, 1.13), (1, -0.4, 0.7), 0.6, 0.0105), ((0.16, -0.04, 1.42), (0.5, 0.2, 1), 0.26, 0.009), ((-0.16, -0.04, 1.42), (-0.5, 0.3, 1), 0.26, 0.009)], rng, [(V(0.075, -0.155, 1.42), V(0.25, -1, 0.4), 0.036)], thorn=0.024)
    gof = Sdf().fn(lambda P: o.eval(P) + wave(P) - 0.004, (-0.6, -0.5, 0), (0.6, 1.25, 1.14), k=0.002)
    hem = []
    for a, L in ((0.95, 0.75), (-0.5, 0.55), (-1.25, 0.8), (0.25, 0.42), (2.2, 0.5)):  # briar climbs the hem
        d = V(math.sin(a), -math.cos(a), 0)
        hem.append((S.hit(gof, (0, 0.15, 0.05), d, 0.9), V(0.3 * math.cos(a) * (-1) ** int(a * 4), 0, 1), L, 0.0125))
    briar(parts, gof, hem, rng, leaves=0.25, thorn=0.032, name="hem", end=False)
    return scaled(parts, 1.14)


# ------------------------------------------------------------------ the drowned

BH = V(0, -0.07, 1.68)  # the skull of creatures.skeleton()
WR, WL = V(-0.31, -0.15, 1.04), V(0.22, -0.21, 1.15)  # its wrists
AXE_AX = nrm(V(-0.1, -0.75, 0.35))
GRIP_R, GRIP_L = WR + V(-0.003, -0.07, -0.035), WL + V(-0.03, -0.055, 0.0)
SHIELD, SHIELD_M, SHIELD_R = GRIP_L + V(0.06, -0.05, -0.03), rot(z=12, x=-4), 0.355


def drowned_warrior():
    rng = np.random.default_rng(227)
    parts = C.skeleton()
    drop(parts, "hood", "skirt", "belt", "sw", "hilt", "guard", "sh", "ir", "roots", "moss", "mf")
    for n, w in (("bones", 0.0045), ("skull", 0.0015)):  # swollen by the water, stained by the peat
        ob = part(parts, n)
        a = np.empty(len(ob.data.vertices) * 3, np.float32)
        ob.data.vertex_normals.foreach_get("vector", a)
        E.put(ob, S.verts(ob) + a.reshape(-1, 3) * w)
        recolour(ob, lambda P, c: mix(mix(shade(c, rgb("#7b8278"), 0.75), rgb("#2c3630"), ss(0.45, 0.7, fbm(P, 9, 4, 3)) * 0.7), WEED_L * 0.8, ss(0.55, 0.7, fbm(P, 12, 3, 12)) * 0.5))
    ey = part(parts, "ey")
    P = S.verts(ey)
    c = np.where(P[:, :1] > 0, P[P[:, 0] > 0].mean(0), P[P[:, 0] < 0].mean(0))
    E.put(ey, c + (P - c) * 0.55 + V(0, 0.013, 0))  # a small light deep in the socket
    S.set_colour(ey.data, np.tile(lerp(ICE, ICE_L, 0.3) * 0.8, (len(ey.data.vertices), 1)))
    h = BH
    # Mail to the thighs, torn open over the ribs on one side.
    o = Sdf()
    o.chain([(0, 0.02, 1.47), (0, 0.005, 1.36), (0, 0.01, 1.2), (0, 0.015, 1.03), (0, 0.02, 0.6)], [0.135, 0.172, 0.158, 0.172, 0.235], k=0.05, squash=((0, 1, 0), 0.9))
    for sx, el in ((-1, V(-0.3, 0.07, 1.17)), (1, V(0.29, 0.02, 1.16))):
        o.chain([V(sx * 0.15, 0.015, 1.45), V(sx * 0.21, 0.02, 1.4), lerp(V(sx * 0.195, 0.01, 1.43), el, 0.82)], [0.08, 0.082, 0.064], k=0.04)
    wave = folds(9, 0.01, 1.05, 0.75, 3, (0, 0.01))
    ml = Sdf()
    hole = lambda P: 0.105 + (noise(P, 26, 3) - 0.5) * 0.09 - np.sqrt((P[..., 0] + 0.075) ** 2 + ((P[..., 2] - 1.27) * 0.72) ** 2) - (P[..., 1] > 0) * 1.0  # noqa: E731
    worn = lambda P: 0.024 * ss(0.68, 0.8, noise(P + 4, 15, 9)) - 0.003 - 0.02 * ss(0.68, 0.6, noise(P + 4, 15, 9))  # small holes everywhere  # noqa: E731
    ml.fn(lambda P: np.maximum(np.abs(o.eval(P) + wave(P) + 0.004) - 0.0078, np.maximum(hole(P), worn(P))), (-0.4, -0.32, 0.55), (0.4, 0.34, 1.6), k=0.003, col=rgb("#5c666a"))
    ml.clip(lambda P: P[..., 2] - 1.5 + 0.7 * np.maximum(np.abs(P[..., 0]) - 0.07, 0))
    ml.clip(lambda P: np.where(np.abs(P[..., 0]) < 0.235, 0.77 + 0.09 * noise(P * V(1, 1, 0), 15, 6) + 0.05 * np.abs(np.sin(P[..., 0] * 40)), 1.225 + 0.05 * noise(P, 22, 4)) - P[..., 2])
    parts.append(tidy(S.body("mail", ml, mat("mail"), 0.0068, 24000, lambda P, N, c: rusted(P, N, mailed(P, N, c) * 1.25), uv=6, ao=0.5)))
    # A belt of ship's chain with a broken shackle, a wet rag under the mail, one boot left.
    ch, le, ic = Sdf(), Sdf(), rgb("#5a5c58")
    base = Sdf().chain([(0, 0.01, 1.12), (0, 0.015, 1.0), (0, 0.02, 0.9)], [0.168, 0.182, 0.195], k=0.02, squash=((0, 1, 0), 0.92))
    link = lambda p, t, b: ch.chain([p + t * math.cos(u) * 0.031 + b * math.sin(u) * 0.017 for u in np.linspace(0, math.tau, 9)], [0.0072] * 9, n=1, k=0.002, col=ic)  # noqa: E731
    for i in range(26):
        a = i * math.tau / 26
        d = V(math.sin(a), -math.cos(a), 0)
        link(S.hit(base, (0, 0.015, 1.03 - 0.028 * math.cos(a)), d, 0.4) + d * 0.02, V(-d[1], d[0], 0), V(0, 0, 1) if i % 2 else d)
    p0 = V(0.115, -0.185, 0.98)
    for i in range(6):
        link(p0 + V(0.004 * i, -0.012, -0.045 * i), V(0, 0, -1), V(1, 0, 0) if i % 2 else V(0, 1, 0))
    p = p0 + V(0.025, -0.012, -0.31)
    ch.chain([p + V(math.sin(u) * 0.045, 0, math.cos(u) * 0.045) for u in np.linspace(0.0, 4.9, 11)], [0.0125] * 11, n=1, k=0.003, col=ic)
    ra = Sdf()
    skirt(ra, [(0, 0.02, 1.02), (0, 0.02, 0.85), (0, 0.03, 0.45)], [0.145, 0.175, 0.215], 0.013, rgb("#33434a"), 1.0, 4, 0.5, 0.12, 10)
    ra.clip(lambda P: 0.03 - np.abs(np.abs(P[..., 0]) - 0.13) + np.clip(0.95 - P[..., 2], -1, 0) * 2)
    a, b = V(0.13, -0.09, 0.53), V(0.14, -0.06, 0.1)
    le.chain([lerp(a, b, 0.32), lerp(a, b, 0.6) + V(0, 0.01, 0), b], [0.062, 0.056, 0.046], k=0.02, col=HIDE)
    g = V(b[0], b[1], 0)
    le.ell(g + V(0, 0.0, 0.052), (0.046, 0.066, 0.052), k=0.03, col=HIDE)
    le.ell(g + V(0.008, -0.105, 0.04), (0.058, 0.108, 0.043), k=0.04, col=HIDE)
    wrap(le, lerp(a, b, 0.36), lerp(a, b, 0.92), 0.0585, HIDE_D * 1.4, 4, 0.1)
    le.box((0, 0, -0.05), (1, 1, 0.05), mode="-", k=0.002, round=0.001)
    a, b = V(-0.3, 0.07, 1.17), WR
    wrap(le, lerp(a, b, 0.2), lerp(a, b, 0.9), 0.038, HIDE, 6)
    parts += [S.body("chain", ch, mat("iron"), 0.0055, 16000, rusted, uv=5), tidy(S.body("rag", ra, mat("cloth"), 0.0088, 6000, cloth(0.9, 3, WEED_L * 0.8), uv=4)), S.body("leather", le, mat("leather"), 0.0068, 7000, dirt(0.4, 3, 0.55), uv=5)]
    # Helm with a nose guard and a broad brow band, dented; barnacles on it.
    he, i0, i1 = Sdf(), rgb("#6b7476"), rgb("#7c8482")
    oo = Sdf().ell(h + V(0, 0.026, 0.038), (0.101, 0.119, 0.108), k=0.02)
    oo.cone(h + V(0, 0.028, 0.12), h + V(0, 0.032, 0.175), 0.05, 0.008, k=0.05)
    skin_ = lambda P: np.abs(oo.eval(P) - 0.004 + 0.016 * ss(0.055, 0.0, np.linalg.norm(P - h - V(-0.075, -0.03, 0.105), axis=-1)))  # noqa: E731
    low = lambda P: h[2] + 0.034 - 0.05 * ss(-0.02, 0.09, P[..., 1] - h[1]) - P[..., 2]  # noqa: E731
    he.fn(lambda P: np.maximum(skin_(P) - 0.0075, low(P)) * 0.85, h - 0.2, h + 0.24, k=0.002, col=i0)
    he.fn(lambda P: np.maximum(skin_(P) - 0.0115, np.abs(low(P) + 0.014) - 0.014) * 0.85, h - 0.2, h + 0.24, k=0.002, col=i1)
    he.fn(lambda P: np.maximum(np.maximum(skin_(P) - 0.0115, np.minimum(np.abs(P[..., 0]), np.abs(P[..., 1] - h[1] - 0.03)) - 0.012), low(P)) * 0.85, h - 0.2, h + 0.24, k=0.002, col=i1)
    he.chain([h + V(0, -0.112, 0.06), h + V(0, -0.121, 0.012), h + V(0, -0.127, -0.04)], [0.0115, 0.012, 0.0135], k=0.006, col=i1, squash=((0, 1, 0), 0.6))
    for i in range(12):
        a = rng.uniform(-2.6, 0.4)
        d = nrm(V(math.sin(a), -math.cos(a), rng.uniform(0.35, 1.2)))
        he.ell(S.hit(oo, h + V(0, 0.026, 0.038), d, 0.3) + d * 0.008, rng.uniform(0.008, 0.015), k=0.003, col=rgb("#a3a69c"))
    # The axe: bearded, eaten by rust.
    g, ax = GRIP_R, AXE_AX
    fw = nrm(np.cross(np.cross(ax, V(-0.75, -0.25, -1)), ax))
    n = np.cross(ax, fw)
    q = lambda u, v=0.0: g + ax * u + fw * v  # noqa: E731
    haft = Sdf().chain([q(-0.2), q(0.1, 0.006), q(0.4, -0.004), q(0.66)], [0.0165, 0.0155, 0.0155, 0.017], k=0.006, col=rgb("#4d4a42"))
    wrap(haft, q(-0.06), q(0.07), 0.018, HIDE, 6)
    ab = Sdf()

    def head_(P):
        d = P - g
        x, y, z = d @ ax, d @ fw, np.abs(d @ n)
        top = 0.578 + 0.03 * ss(0.02, 0.24, y) + 0.09 * np.maximum(y - 0.06, 0)
        bot = 0.52 - 0.95 * np.maximum(y - 0.075, 0) ** 0.9
        edge = 0.285 - 0.7 * (x - 0.5) ** 2 + 0.006 * noise(P, 45, 3)
        return np.maximum(np.maximum(np.maximum(x - top, bot - x), np.maximum(y - edge, -y)), z - 0.0125 * np.clip(1.1 - y / 0.29, 0.12, 1)) * 0.7
    c = q(0.53, 0.13)
    ab.fn(head_, c - 0.3, c + 0.3, k=0.002, col=i0)
    ab.cone(q(0.555, -0.03), q(0.555, 0.045), 0.027, 0.02, k=0.01, col=i0, squash=(tuple(n), 0.75))
    parts += [S.body("helm", he, mat("iron"), 0.0055, 15000, rusted, uv=5, width=0.002), S.body("haft", haft, mat("wood"), 0.0058, 2500, drifted, uv=5),
              S.body("axe", ab, mat("iron"), 0.0052, 5000, lambda P, N, c_: mix(rusted(P, N, c_), rgb("#a4acaa"), ss(0.235, 0.28, (P - g) @ fw) * 0.6), uv=5)]
    # The shield: whole and round, tarred boards, the pale spiral of the lake on it.
    sc, M, RS = SHIELD, SHIELD_M, SHIELD_R
    loc = lambda P: (P - sc) @ M  # noqa: E731
    dome = lambda r: 0.42 * r * r  # noqa: E731
    sh, ir = Sdf(), Sdf()

    def boards(P):
        q = loc(P)
        r = np.hypot(q[..., 0], q[..., 2])
        gap = np.abs(np.mod(q[..., 0] / 0.088 + 0.2, 1) - 0.5)
        bite = 0.075 - np.hypot(q[..., 0] - 0.26, q[..., 2] - 0.27) + (noise(P, 35, 2) - 0.5) * 0.045
        return np.maximum(np.maximum(r - RS, np.abs(q[..., 1] - dome(r)) - 0.0115 + 0.006 * ss(0.44, 0.5, gap)), bite) * 0.85

    def hoop(P):
        q = loc(P)
        r = np.hypot(q[..., 0], q[..., 2])
        return np.maximum(np.maximum(np.abs(r - RS + 0.006) - 0.0145, np.abs(q[..., 1] - dome(r)) - 0.0185), boards(P) - 0.006) * 0.85
    sh.fn(boards, sc - 0.42, sc + 0.42, k=0.002, col=rgb("#454841"))
    ir.fn(hoop, sc - 0.42, sc + 0.42, k=0.002, col=i0)
    ir.ell(sc + M @ V(0, -0.01, 0), (0.078, 0.055, 0.078), M, k=0.006, col=i0)
    ir.ell(sc, (0.1, 0.02, 0.1), M, k=0.004, col=i0)
    on = lambda r, a, d=0.0: sc + M @ V(math.cos(a) * r, dome(r) - 0.013 - d, math.sin(a) * r)  # noqa: E731
    for i in range(14):
        if abs(i * math.tau / 14 - 0.8) > 0.35:
            ir.ell(on(RS - 0.008, i * math.tau / 14, 0.004), 0.0125, k=0.003, col=i1)
    for i in range(15):
        ir.ell(on(rng.uniform(0.15, 0.31), rng.uniform(2.6, 5.2), -0.002), rng.uniform(0.008, 0.017), k=0.003, col=rgb("#a3a69c"))

    def tarred(P, N, c):
        q = loc(P)
        r, a = np.hypot(q[:, 0], q[:, 2]), np.arctan2(q[:, 2], q[:, 0])
        c = c * (0.5 + 0.8 * noise(P * V(1, 1, 0.12), 60, 4))[:, None]
        sp = np.abs(np.mod(r / 0.082 - a / math.tau, 1) - 0.5)
        c = mix(c, rgb("#87918d"), ss(0.17, 0.1, sp) * (r > 0.1) * (r < 0.315) * ss(0.33, 0.6, fbm(P, 8, 5, 2)) * 0.5 * (N @ M[:, 1] < 0.3))
        return mix(c, WEED * 1.3, ss(0.5, 0.68, fbm(P, 7, 4, 9)) * 0.6)
    parts += [S.body("shield", sh, mat("wood"), 0.0068, 8000, tarred, uv=3), S.body("shield_iron", ir, mat("iron"), 0.006, 14000, rusted, uv=5)]
    # Weed: hair and beard, shoulders, the rim of the shield, the axe.
    it = []

    def tress(p, d, L, w, face):
        p, d = V(*p), nrm(V(*d))
        k, j = rng.uniform(0.6, 1.25), rng.normal(0, 0.03, 3)
        tint = [rgb("#1b2621"), rgb("#262a1f"), rgb("#1c2a2a")][rng.integers(3)]
        tip = [rgb("#465645"), rgb("#55553f"), rgb("#3f5852")][rng.integers(3)]
        sd = nrm(np.cross(V(*face), V(0, 0, 1)) + V(1e-4, 0, 0))
        for u in (-1, 0, 1):  # three strands stuck together, coming apart at the ends
            l_ = L * rng.uniform(0.65, 1.1)
            e = sd * u * w
            it.append(([p + e * 0.3, p + e * 0.35 + d * l_ * 0.22 - V(0, 0, l_ * 0.24) + j * 0.3, p + e * 0.25 + d * l_ * 0.24 - V(0, 0, l_ * 0.64) + j * 0.7, p + e * rng.uniform(0.3, 1.4) + d * l_ * 0.2 - V(0, 0, l_) + j],
                       w * rng.uniform(0.5, 0.85), V(*face) + sd * u * 0.5, tint * k, tip * k * rng.uniform(0.75, 1.15)))
    for i in range(40):  # out from under the helm, long at the back
        a = math.radians(rng.uniform(55, 305))
        d = V(math.sin(a), -math.cos(a), 0)
        tress(h + V(0, 0.026, 0.0) + d * V(0.102, 0.118, 0) + V(0, 0, rng.uniform(-0.02, 0.012)), d + V(0, 0.25, 0), rng.uniform(0.2, 0.32) + 0.3 * max(0.0, -math.cos(a)), 0.025, d)
    for i in range(18):  # the beard
        x = rng.uniform(-0.055, 0.055)
        tress(h + V(x, -0.085 + abs(x) * 0.8, -0.112 + rng.uniform(-0.006, 0.012)), (x * 5, -0.7, 0), rng.uniform(0.17, 0.32), 0.02, (x * 8, -1, 0.1))
    for sx in (-1, 1):
        for i in range(17):
            a = rng.uniform(0, math.tau)
            tress(V(sx * (0.19 + 0.06 * math.cos(a)), 0.015 + 0.075 * math.sin(a), 1.485 - 0.02 * abs(math.cos(a))), (sx * 0.5 + 0.5 * math.cos(a), math.sin(a), 0.3), rng.uniform(0.18, 0.4), 0.03, (math.cos(a) + sx, math.sin(a), 0.2))
    for i in range(16):
        tress(on(RS - 0.01, rng.uniform(math.pi * 1.08, math.pi * 1.92), 0.012), (0, -0.2, 0), rng.uniform(0.12, 0.3), 0.026, M @ V(0, -1, 0))
    for i in range(4):
        tress(q(0.46 + 0.02 * i, 0.0), (0, -0.05, 0), rng.uniform(0.08, 0.15), 0.014, (1, 0.3 * (-1) ** i, 0))
    parts.append(locks("weed", it, m="leaf"))
    return scaled(parts, 1.05)


# ------------------------------------------------------------------ the warden of the moon gates

MS, MS_D = rgb("#8b959a"), rgb("#424c52")
SEAM = lerp(ICE, ICE_L, 0.4) * 0.8
MW_ARMS = {"R": ((-0.27, 0.02, 1.5), (-0.42, 0.09, 1.2), (-0.43, -0.16, 1.13)), "L": ((0.27, 0.02, 1.5), (0.41, 0.07, 1.18), (0.43, -0.08, 0.92))}
MW_LEGS = {"R": ((-0.13, 0.02, 0.94), (-0.17, 0.0, 0.53), (-0.19, 0.09, 0.13)), "L": ((0.13, 0.02, 0.94), (0.17, -0.09, 0.53), (0.18, -0.06, 0.13))}


def moonrock(P, N, c):
    """Polished once: pale stone with blue veins, rain streaks, lichen on top, dark in the cuts."""
    n = fbm(P, 8, 4, 3)
    c = c * (0.55 + 0.7 * n)[:, None] * (0.72 + 0.56 * fbm(P, 42, 3, 6))[:, None]
    c = mix(c, rgb("#7d8aa6"), ss(0.45, 0.7, fbm(P + 7, 3.5, 3, 4)) * 0.4)  # the bloom inside the stone
    c = mix(c, rgb("#66809a"), ss(0.022, 0.0, np.abs(fbm(P + 3, 5, 4, 9) - 0.5)) * 0.6)
    c = mix(c, MS_D, ss(0.55, 0.8, noise(P * V(1, 1, 0.2), 14, 5)) * 0.55)
    c = mix(c, rgb("#2a3238"), ss(0.0085, 0.0, np.abs(fbm(P, 6, 4, 14) - 0.5)) * 0.8)
    c = mix(c, rgb("#4f6a56"), ss(-0.1, 0.8, N[:, 2]) * ss(0.42, 0.6, fbm(P, 9, 4, 1)) * 0.75)
    return mix(c, rgb("#384038"), ss(0.5, 0.0, P[:, 2] + (n - 0.5) * 0.4) * 0.5)


def torus(s, c, d, r, w, col, squash=1.0):
    c, M = V(*c), frame(d)
    s.fn(lambda P: np.hypot(np.hypot((P - c) @ M[:, 0], (P - c) @ M[:, 1] / squash) - r, (P - c) @ M[:, 2]) - w, c - r * 1.3 - w, c + r * 1.3 + w, k=0.003, col=col)


def facets(field, c, cuts):
    """The field with flat planes cut from it: cuts of (direction, distance from c)."""
    D = [(nrm(V(*d)), x) for d, x in cuts]
    return lambda P: np.max(np.stack([field(P)] + [(P - c) @ d - x for d, x in D]), 0)


def drum(s, a, b, r0, r1, col, n=8, flute=0.0, turn=0.0):
    """A block of n flat sides from a to b with sharp ends and a carved line near each."""
    a, b = V(*a), V(*b)
    L = float(np.linalg.norm(b - a))
    M = frame(b - a)
    ax = nrm(b - a)

    def f(P):
        q = P - a
        x, y, z = q @ M[:, 0], q @ M[:, 1], q @ ax
        t = np.arctan2(y, x) + turn
        w = math.tau / n
        t = np.mod(t + w / 2, w) - w / 2
        rr = np.hypot(x, y)
        d = rr * np.cos(t) - (r0 + (r1 - r0) * np.clip(z / L, 0, 1))
        line = np.minimum(np.abs(z - 0.02), np.abs(z - L + 0.02))
        d = d + 0.007 * ss(0.0065, 0.0035, line)
        if flute:
            d = d + flute * ss(0.55, 0.3, np.abs(t) / (w / 2)) * ss(0.03, 0.036, line)
        return np.maximum(d, np.maximum(-z, z - L)) * 0.9
    m = max(r0, r1) * 1.25
    s.fn(f, np.minimum(a, b) - m, np.maximum(a, b) + m, k=0.0015, col=col)


def carved(s, base, t, window, lo, hi, col, off):
    """A slab of stone lying on the field `base`, a thin line cut along its edge."""
    s.fn(lambda P: np.maximum(np.abs(base(P) - off) - t + 0.006 * ss(0.006, 0.0035, np.abs(window(P) + 0.024)), window(P)) * 0.85, lo, hi, k=0.0015, col=col)


def moon_warden():
    rng = np.random.default_rng(229)
    co, st, gl, me = Sdf(), Sdf(), Sdf(), Sdf()
    D = rgb("#22303a")
    # The dark core that the light runs through.
    co.chain([(0, 0.02, 0.92), (0, 0.02, 1.12), (0, 0.01, 1.35), (0, 0.01, 1.62), (0, 0.0, 1.75)], [0.11, 0.092, 0.13, 0.065, 0.06], k=0.04, col=D)
    for side, sx in (("R", -1), ("L", 1)):
        sh, el, wr = (V(*p) for p in MW_ARMS[side])
        hp, kn, an = (V(*p) for p in MW_LEGS[side])
        co.cone((sx * 0.1, 0.01, 1.47), sh, 0.075, 0.068, k=0.03, col=D).cone(sh, el, 0.055, 0.052, k=0.02, col=D).cone(el, wr, 0.052, 0.04, k=0.02, col=D)
        co.cone((sx * 0.05, 0.02, 0.95), hp, 0.085, 0.08, k=0.03, col=D).cone(hp, kn, 0.072, 0.062, k=0.02, col=D).cone(kn, an, 0.062, 0.05, k=0.02, col=D)
        # Arms: a drum above, a heavy flared cuff below.
        u, f = nrm(el - sh), nrm(wr - el)
        drum(st, lerp(sh, el, 0.4), lerp(sh, el, 0.86), 0.082, 0.072, MS)
        drum(st, lerp(el, wr, 0.14), lerp(el, wr, 0.62), 0.066, 0.088, MS)
        drum(st, lerp(el, wr, 0.64), lerp(el, wr, 0.96), 0.08, 0.066, MS * 1.05)
        # The seams of light: elbow, shoulder.
        for p, d, r in ((lerp(sh, el, 0.955), u, 0.0525), (lerp(el, wr, 0.04), f, 0.0525), (lerp(sh, el, 0.27), u, 0.0545)):
            torus(gl, p, d, r, 0.0045, SEAM)
        # Shoulders: three nested crescents of stone.
        c = sh + V(0, 0, 0.012)
        for i, r in enumerate((0.165, 0.142, 0.122)):
            c1 = c + V(sx * 0.028 * i, 0, -0.052 * i)
            e = facets(Sdf().ell(c1, (r, r * 1.06, r * 0.92), rot(y=sx * 16)).eval, c1, [((sx * 0.5, 0, 1), r * 0.8), ((sx * 0.45, -1, 0.5), r * 0.86), ((sx * 0.45, 1, 0.5), r * 0.86), ((sx, -0.25, 0.12), r * 0.88), ((sx, 0.6, 0.2), r * 0.9)])
            w = lambda P, i=i, sx=sx, c=c: np.maximum(c[2] - 0.005 - 0.055 * i - P[..., 2] - sx * (P[..., 0] - c[0]) * 0.5, 0.15 - sx * P[..., 0])  # noqa: E731
            carved(st, e, 0.019, w, c - 0.3, c + 0.3, MS * (1.08 - 0.07 * i), -0.008)
        # Legs: drum, knee disc, a fluted pillar for a shin, a block for a foot.
        d, s_ = nrm(kn - hp), nrm(an - kn)
        drum(st, lerp(hp, kn, 0.16), lerp(hp, kn, 0.86), 0.112, 0.088, MS * 0.96)
        torus(gl, lerp(hp, kn, 0.95), d, 0.0655, 0.0045, SEAM)
        torus(gl, lerp(kn, an, 0.075), s_, 0.0645, 0.0045, SEAM)
        drum(st, lerp(kn, an, 0.12), lerp(kn, an, 0.24), 0.1, 0.1, MS * 1.08, 12)
        drum(st, lerp(kn, an, 0.24), lerp(kn, an, 0.93), 0.084, 0.102, MS, 12, 0.009)
        drum(st, lerp(kn, an, 0.93), lerp(kn, an, 1.12), 0.124, 0.128, MS * 1.05, 12)
        st.ell(kn + V(0, -0.072, 0.0), (0.066, 0.03, 0.074), k=0.004, col=MS * 1.1)  # knee: a small moon
        st.ell(kn + V(0.016, -0.1, 0.012), (0.045, 0.02, 0.05), k=0.004, mode="-")
        g = V(an[0], an[1], 0)
        st.box(g + V(sx * 0.008, -0.075, 0.045), (0.082, 0.155, 0.045), rot(z=sx * 6), round=0.006, k=0.002, col=MS * 0.95)
        st.box(g + V(sx * 0.008, -0.07, 0.092), (0.07, 0.1, 0.026), rot(z=sx * 6, x=8), round=0.005, k=0.002, col=MS)
        for x in (-0.028, 0.028):
            st.box(g + V(sx * 0.02 + x, -0.2, 0.06), (0.0045, 0.05, 0.05), rot(z=sx * 6), round=0.002, k=0.003, mode="-")
    # Chest: a great shield of stone over a narrow waist, a sickle of light cut into it.
    lo, hi = V(-0.36, -0.32, 1.02), V(0.36, 0.3, 1.7)
    tr = Sdf().chain([(0, 0.01, 1.56), (0, 0.0, 1.45), (0, 0.01, 1.3), (0, 0.02, 1.16)], [0.17, 0.215, 0.185, 0.125], k=0.05, squash=((0, 1, 0), 0.78))
    tr.ell((0.09, -0.07, 1.46), (0.115, 0.1, 0.1), k=0.05, sym=True)

    tr2 = facets(tr.eval, V(0, 0, 1.42), [((0.42, -1, -0.12), 0.158), ((-0.42, -1, -0.12), 0.158), ((0.3, -1, 0.55), 0.176), ((-0.3, -1, 0.55), 0.176), ((0.25, -1, -0.75), 0.17), ((-0.25, -1, -0.75), 0.17), ((0.5, 1, 0.1), 0.17), ((-0.5, 1, 0.1), 0.17), ((1, 0, 0.1), 0.2), ((-1, 0, 0.1), 0.2)])

    def chest(P):
        x, z = np.abs(P[..., 0]), P[..., 2]
        return np.maximum(np.maximum(z - 1.6 + 0.06 * ss(0.1, 0.0, x) * (P[..., 1] < 0), 1.19 - z - 0.09 * ss(0.12, 0.0, x)), 0.088 - np.hypot(x - 0.275, z - 1.47))
    carved(st, tr2, 0.021, chest, lo, hi, MS, 0.004)
    zc = 1.42
    sickle = lambda P: np.maximum(np.hypot(P[..., 0], P[..., 2] - zc) - 0.074, 0.06 - np.hypot(P[..., 0] - 0.026, P[..., 2] - zc - 0.012))  # noqa: E731
    st.fn(lambda P: np.maximum(np.maximum(sickle(P) - 0.004, P[..., 1]), -0.008 - tr2(P)) * 0.9, (-0.12, -0.35, 1.3), (0.12, 0.0, 1.54), k=0.003, mode="-")
    gl.fn(lambda P: np.maximum(np.maximum(sickle(P) - 0.002, P[..., 1]), np.abs(tr2(P) + 0.004) - 0.004), lo, hi, k=0.002, col=SEAM)
    st.fn(lambda P: np.maximum(np.maximum(np.abs(np.hypot(P[..., 0], P[..., 2] - zc) - 0.094) - 0.005, P[..., 1]), 0.017 - tr2(P)) * 0.9, lo, hi, k=0.001, mode="-")
    # Waist: two drums with light between them.
    for z, r in ((1.135, 0.112), (1.075, 0.118)):
        drum(st, (0, 0.018, z - 0.024), (0, 0.018, z + 0.024), r, r, MS * 0.95, 10)
    for z, r in ():
        st.fn(lambda P, z=z, r=r: np.maximum(np.hypot(P[..., 0], (P[..., 1] - 0.018) / 0.86) - r, np.abs(P[..., 2] - z) - 0.021) * 0.9 - 0.004, (-0.16, -0.14, z - 0.04), (0.16, 0.16, z + 0.04), k=0.003, col=MS * 0.95)
    for z in (1.165, 1.105):
        torus(gl, (0, 0.018, z), (0, 0, 1), 0.1, 0.0045, SEAM)
    # Hip slabs like the voussoirs of the gates.
    hip = Sdf().chain([(0, 0.02, 1.06), (0, 0.02, 0.95), (0, 0.025, 0.66)], [0.165, 0.2, 0.25], k=0.02, squash=((0, 1, 0), 0.92))
    turn = lambda P, a0: np.abs(np.angle(np.exp(1j * (C.angle(P, (0, 0.02)) - a0))))  # noqa: E731
    for a0, w_, z1 in ((0, 0.27, 0.6), (0.82, 0.3, 0.71), (-0.82, 0.3, 0.71), (1.62, 0.31, 0.76), (-1.62, 0.31, 0.79), (2.42, 0.3, 0.71), (-2.42, 0.3, 0.71), (math.pi, 0.26, 0.6)):
        w = lambda P, a0=a0, w_=w_, z1=z1: np.maximum((turn(P, a0) - w_) * 0.2, np.maximum(P[..., 2] - 1.045, z1 + 0.35 * turn(P, a0) ** 2 - P[..., 2]))  # noqa: E731
        carved(st, hip.eval, 0.018, w, V(-0.36, -0.36, 0.5), V(0.36, 0.38, 1.1), MS * (0.97 if z1 > 0.65 else 1.06), 0.018)
    torus(st, (0, 0.02, 1.045), (0, 0, 1), 0.185, 0.02, MS * 1.12, 0.92)
    # Head: the calm face of the statues, a circlet, light under the closed lids.
    h = V(0, -0.015, 1.8)
    visage(st, h, MS * 1.1, 1.2)
    st.ell(h + V(0, 0.025, 0.035), (0.093, 0.105, 0.125), k=0.004, col=MS * 1.02)
    torus(st, h + V(0, 0.0, 0.085), (0, -0.12, 1), 0.092, 0.0095, MS * 1.12, 1.16)
    for sg in (-1, 1):
        gl.chain([h + V(sg * (0.031 + u), -0.1 + 3.0 * (u - 0.004) ** 2 - 0.011 + abs(u) * 0.12, 0.0068 + 26 * u * u) * 1.2 for u in (-0.015, -0.007, 0, 0.007, 0.015)], [0.0012, 0.0028, 0.0032, 0.0028, 0.0012], n=2, k=0.001, col=SEAM)
    torus(gl, (0, 0.0, 1.655), (0, 0, 1), 0.063, 0.0045, SEAM)
    drum(st, (0, 0.005, 1.6), (0, 0.005, 1.645), 0.105, 0.095, MS * 1.05, 10)
    # The broken moon behind the head.
    hc, Rr = V(0, 0.16, 1.86), 0.31
    away = lambda a: np.abs(np.angle(np.exp(1j * (a - 0.85))))  # noqa: E731

    def halo(P):
        q = P - hc
        r, a = np.hypot(q[..., 0], q[..., 2]), np.arctan2(q[..., 0], q[..., 2])
        w = 0.05 + 0.02 * np.cos(a - math.pi)
        d = np.maximum(np.abs(r - Rr) - w, np.abs(q[..., 1]) - 0.024 + 0.008 * ss(0.012, 0.006, np.abs(np.abs(r - Rr) - w * 0.55)))
        gone = 0.42 + 0.1 * (noise(P, 16, 4) - 0.5) - away(a)  # a piece is missing
        joint = 0.011 - np.abs(np.mod(a * 7 / math.pi, 1) - 0.5) * 0 - np.minimum(np.mod(a * 7 / math.pi, 1), 1 - np.mod(a * 7 / math.pi, 1)) * math.pi / 7 * r
        return np.maximum(np.maximum(d, gone * 0.3), np.minimum(joint * 0.6, 0.02 - np.abs(np.abs(q[..., 1]) - 0.03))) * 0.9
    st.fn(halo, hc - V(0.42, 0.05, 0.42), hc + V(0.42, 0.05, 0.42), k=0.003, col=MS * 1.04)
    st.box((0, 0.165, 1.56), (0.055, 0.032, 0.1), round=0.003, k=0.002, col=MS)
    st.box((0, 0.12, 1.55), (0.07, 0.06, 0.035), round=0.003, k=0.002, col=MS)
    for i in range(14):
        a = i * math.pi / 7
        if away(a) > 0.6:
            d = V(math.sin(a), 0, math.cos(a))
            for sy in (-1, 1):
                gl.cone(hc + d * (Rr - 0.03) + V(0, sy * 0.0135, 0), hc + d * (Rr + 0.03) + V(0, sy * 0.0135, 0), 0.003, k=0.001, col=SEAM)
    # Hands of stone round the halberd; the left hangs half closed.
    gr = grip_of(MW_ARMS, "R", 0.1)
    hs = Sdf()
    hand(hs, gr, (0, 0, 1), (0.1, 1, 0.0), 0.02, 0.0235, MS, side=-1)
    hand(hs, grip_of(MW_ARMS, "L", 0.1), (0.15, 1, 0.1), (0.8, 0, 0.5), 0.04, 0.0235, MS, side=-1, arc=(10, 125))
    st.ops += [o[:4] + (o[4] * 0.25,) + o[5:] for o in hs.ops]
    # Broken corners, cut flat.
    for x, y, z, a in ((-0.4, -0.12, 1.5, 0.045), (0.42, 0.1, 1.52, 0.05), (-0.36, 0.12, 1.62, 0.04), (0.16, -0.24, 1.585, 0.035), (-0.2, -0.2, 1.22, 0.04), (0.08, -0.27, 0.6, 0.045), (-0.2, -0.22, 0.7, 0.04), (0.27, 0.02, 0.75, 0.05), (-0.27, 0.05, 0.8, 0.045),
                       (0.05, 0.29, 0.6, 0.045), (0.27, -0.1, 0.24, 0.035), (-0.1, -0.02, 0.2, 0.03), (-0.26, -0.18, 0.06, 0.035), (0.12, -0.27, 0.07, 0.035), (0.44, -0.11, 1.02, 0.03), (-0.45, 0.13, 1.33, 0.035), (0.34, -0.14, 1.58, 0.035)):
        st.box((x, y, z), (a, a, a), rot(*rng.uniform(15, 75, 3)), round=0.001, k=0.001, mode="-")
    st.disp(lambda P: (fbm(P, 45, 3, 2) - 0.5) * 0.0016 * (P[..., 2] < 1.66))
    st.box((0, 0, -0.05), (1, 1, 0.05), mode="-", k=0.002, round=0.001)
    # The halberd: a pole of dark silver, a sickle moon for a blade.
    q = lambda z, x=0.0, y=0.0: V(gr[0] + x, gr[1] + y, z)  # noqa: E731
    bright = rgb("#aab3b8")
    me.cone(q(0.02), q(2.3), 0.0195, 0.0175, k=0.004, col=rgb("#525d60"))
    for z, r in ((0.03, 0.03), (0.55, 0.025), (0.95, 0.025), (1.3, 0.025), (1.78, 0.027), (2.28, 0.03)):
        me.ell(q(z), (r, r, 0.022), k=0.004, col=SILVER)
    fw = nrm(V(-0.62, -0.78, 0))
    n = np.cross(V(0, 0, 1), fw)
    c0 = q(2.02)

    def moon(P):
        x, z, y = (P - c0) @ fw, P[..., 2] - c0[2], np.abs((P - c0) @ n)
        out, inn = np.hypot(x - 0.02, z) - 0.3, 0.262 - np.hypot(x + 0.085, z)
        return np.maximum(np.maximum(np.maximum(out, inn), y - 0.004 - 0.1 * np.clip(-out, 0, 0.12)), -x - 0.03) * 0.75
    me.fn(moon, c0 - 0.35, c0 + 0.35, k=0.002, col=bright)
    for z in (-0.13, 0.0, 0.13):
        me.cone(c0 + V(0, 0, z * 0.7), c0 + fw * (0.17 + 0.05 * (z == 0)) + V(0, 0, z * 1.15), 0.015, 0.012, k=0.01, col=SILVER)
    me.chain([c0 - fw * 0.01, c0 - fw * 0.1 + V(0, 0, 0.01), c0 - fw * 0.2 - V(0, 0, 0.05)], [0.026, 0.02, 0.003], k=0.01, col=bright, squash=(tuple(n), 0.6))
    me.chain([q(2.28), q(2.42), q(2.62)], [0.02, 0.032, 0.002], k=0.01, col=bright, squash=(tuple(n), 0.45))
    parts = [S.body("core", co, mat("moonstone"), 0.0105, 7000, lambda P, N, c: c * (0.5 + 0.8 * fbm(P, 12, 3))[:, None], uv=3), S.body("stone", st, mat("moonstone"), 0.0063, 110000, moonrock, uv=3, width=0.003, ao=0.75),
             S.body("light", gl, mat("glow"), 0.0034, 16000, None, uv=5, ao=0), S.body("halberd", me, mat("silver"), 0.0068, 12000, tarnish, uv=4, width=0.003)]
    # Grass and trailing green on the shoulders: it stood for a very long time.
    sk = Skin(part(parts, "stone"))
    it = []
    for cx, cy, m in ((0.33, 0.04, 26), (0.24, 0.07, 14), (-0.3, 0.07, 14)):
        for i in range(m):
            p, _ = sk.hit((cx + rng.normal(0, 0.04), cy + rng.normal(0, 0.045), 1.75), (0, 0, -1))
            L = rng.uniform(0.05, 0.1)
            d = nrm(V(rng.normal(0, 0.4), rng.normal(0, 0.4), 1))
            it.append(([p - d * 0.008, p + d * L * 0.6, p + d * L + V(d[0], d[1], -0.2) * L * 0.4], 0.013, V(rng.normal(), rng.normal(), 0.1), rgb("#2c4438"), rgb("#6d8c6c") * rng.uniform(0.7, 1.2)))
    for i in range(20):
        a = rng.uniform(-0.9, 1.4)
        p, _ = sk.hit((0.29 + 0.14 * math.cos(a), 0.03 + 0.15 * math.sin(a) * (-1) ** i, 1.75), (0, 0, -1))
        L = rng.uniform(0.14, 0.34)
        o_ = nrm(V(p[0] - 0.27, p[1] - 0.02, 0))
        it.append(([p, p + o_ * 0.035 - V(0, 0, L * 0.3), p + o_ * 0.05 - V(0, 0, L)], 0.02, o_, rgb("#2c4438"), rgb("#64866e") * rng.uniform(0.75, 1.2)))
    parts.append(locks("green", it, m="leaf"))
    return scaled(parts, 1.4)



# ------------------------------------------------------------------ bones and movements

def bio(arms, legs, hips, chest, neck, crown, r, r_arm, r_leg, foot, held, moves, bend=None, **more):
    """A dict for creatures_rig.biped(); `bend` takes every point along when the whole model was bent."""
    b = (lambda p: tuple(float(x) for x in bend(np.array(p, np.float32)[None])[0])) if bend else (lambda p: tuple(float(x) for x in p))
    d = dict(hips=b(hips), chest=b(chest), neck=[b(neck)], crown=b(crown), r=r, r_arm=r_arm, r_leg=r_leg, foot=foot, moves=moves,
             held=[(h[0], b(h[1]), b(h[2])) + tuple(h[3:]) for h in held])
    for side in "RL":
        s, e, w = (V(*p) for p in arms[side])
        d["arm" + side] = [b(p) for p in (s, e, w, w + nrm(w - e) * 0.11)]
        d["leg" + side] = [b(p) for p in legs[side]]
    d.update({k: [b(p) for p in v] for k, v in more.items()})
    return d


def spear_clips(r):
    """Undead rider: the spear is thrust from the hip, behind the shield."""
    clips = R.two_clips(r)
    m = r.c["moves"]
    H = r.c["hips"][2]

    def thrust(p, t):
        w = R.key(t, (0, (0, 0)), (0.36, (1, 0)), (0.5, (0, 1)), (0.64, (0, 0.95)), (1, (0, 0)))
        up, out = float(w[0]), float(w[1])
        level = float(R.key(t, (0, 0), (0.32, 1), (0.68, 1), (1, 0)))
        s = np.array([0.0, 0.1 * up - 0.24 * out, -0.05 * up - 0.1 * out]) * H
        p.shift("body", s)
        p.turn("body", x=-3 * up + 7 * out, z=-12 * up + 8 * out)
        p.turn("spine", x=-3 * up + 7 * out, z=-14 * up + 12 * out)
        p.turn("chest", x=-2 * up + 6 * out, z=-14 * up + 14 * out)
        p.turn("head", x=2 * up - 14 * out, z=36 * up - 30 * out)
        p.turn("armL1", x=-10 * up + 14 * out, y=-6 * out)
        a = np.array([-0.04 * level, 0.27 * up - 0.4 * out, 0.06 * up + 0.13 * out])
        p.reach("armR1", "armR2", "armR3", r.head["armR3"] + s + a, R.rot(x=76 * level, z=-4 * level))
        f = float(R.key(t, (0.3, 0), (0.48, -1), (0.7, -1), (1, 0)))
        hop = float(R.key(t, (0.28, 0), (0.39, 1), (0.5, 0)))
        R.feet(p, {"L": ((0, 0.3 * H * f, 0.12 * H * hop), -12 * hop), "R": ((0, 0, 0), 12 * out)})
    clips["attack"] = (0.8 * m.get("slow", 1.0), thrust)
    return clips


def staff_clips(r):
    """The mage lifts the staff upright, he does not lay it over his shoulder."""
    clips = R.two_clips(r)
    L, cast = clips["cast"]

    def lift(p, t):
        cast(p, t)
        up, out = R.key(t, (0, (0, 0)), (0.36, (1, 0)), (0.52, (0, 1)), (0.68, (0, 1)), (1, (0, 0)))
        p.turn("armR3", x=float(62 * up + 38 * out))
    clips["cast"] = clips["attack"] = (L, lift)
    return clips


def stiff(make, neck, weed=True, skirt=False):
    """What is held goes wholly with its hand, what sits on the head (all above `neck` metres) wholly with the head."""
    def build():
        r = make()
        own = r.own if hasattr(r, "own") else None

        def all_of_it(r, prims, W):
            if own:
                W = own(r, prims, W)
            gown = None
            if skirt:
                for (name, P, F_), w in zip(prims, W):
                    if name not in ("fur", "leaf"):
                        _, lab, _ = R.islands(P, F_)
                        _, i = np.unique(lab, return_inverse=True)
                        n = np.bincount(i)
                        z = np.bincount(i, P[:, 2]) / n
                        big = [k for k in range(len(n)) if n[k] > 900 and z[k] < 0.8]
                        if big:
                            v = i == max(big, key=lambda k: n[k])
                            gown = (P[v], w[v])
            for (name, P, F_), w in zip(prims, W):
                leaf = name in ("fur", "leaf")
                if leaf and not weed:  # nothing grows on this weapon: what hung on to it belongs to the shoulder
                    a, b = r.names.index("armR3"), r.names.index("armR1")
                    w[:, b] += w[:, a]
                    w[:, a] = 0
                    continue
                _, lab, _ = R.islands(P, F_)
                _, i = np.unique(lab, return_inverse=True)
                n = np.bincount(i)
                for bone, a, b, rad, flat in r.held:
                    if bone == "head":
                        continue
                    share = np.bincount(i, R.seg_dist(P * flat, a * flat, b * flat) < rad) / n
                    # what grows from the head stays there, however near the blade it reaches
                    root = np.argsort(P[:, 2])
                    first = root[np.unique(i[root], return_index=True)[1]]
                    foot = P[first]
                    crown = (foot[:, 2] > neck) & (np.hypot(foot[:, 0] - r.head["head"][0], foot[:, 1] - r.head["head"][1]) < 0.19 * neck / 1.55)
                    v = ((share > (0.05 if leaf else 0.22)) & ~crown)[i]
                    w[v] = 0
                    w[v, r.names.index(bone)] = 1
                if leaf:
                    if gown is not None:
                        low = np.full(len(n), 99.0)
                        np.minimum.at(low, i, P[:, 2])
                        first = np.unique(i, return_index=True)[1]
                        for k in np.nonzero(low < 1.0)[0]:
                            w[i == k] = gown[1][np.linalg.norm(gown[0] - P[first[k]], axis=1).argmin()]
                    continue
                low = np.full(len(n), 9.0)
                np.minimum.at(low, i, P[:, 2])
                x = np.bincount(i, P[:, 0]) / n
                y = np.bincount(i, P[:, 1]) / n
                hx, hy = r.head["head"][0], r.head["head"][1]
                v = ((low > neck) & (np.hypot(x - hx, y - hy) < 0.36 * neck / 1.55) & (w[:, r.names.index("armR3")][np.unique(i, return_index=True)[1]] < 0.99))[i]
                w[v] = 0
                w[v, r.names.index("head")] = 1
            return W
        r.own = all_of_it
        return r
    return build


def fallen(make, z=48, x=20):
    """Dead, the big head rolls to one side, so that the face is seen."""
    def clips_of(r):
        clips = make(r)
        L, die = clips["die"]

        def f(p, t):
            die(p, t)
            u = float(R.key(t, (0.5, 0), (0.88, 1)))
            p.turn("chest", z=12 * u)
            p.R["head"] = p.R["head"] @ R.rot(x=x * u, z=z * u)
        clips["die"] = (L, f)
        return clips
    return clips_of


def aside(make):
    """What the dead hand holds comes to lie beside the head, not across it."""
    def clips_of(r):
        clips = make(r)
        L, die = clips["die"]

        def f(p, t):
            die(p, t)
            p.R["armR3"] = R.rot(y=-45 * float(R.key(t, (0.1, 0), (0.7, 1)))) @ p.R["armR3"]
        clips["die"] = (L, f)
        return clips
    return clips_of


def clothed(d, k, belt=None):
    """A biped whose cape hangs only from the back, never from an arm; belt = (z0, z1, radius): what is all within hangs on the hips."""
    def make():
        r = R.biped(d, k)

        def own(r, prims, W):
            col = {n: i for i, n in enumerate(r.names)}
            arms = [i for n, i in col.items() if n.startswith("arm")]
            limbs = arms + [i for n, i in col.items() if n.startswith("leg")]
            for (name, P, F_), w in zip(prims, W):
                if name in ("fur", "leaf"):
                    continue
                _, lab, _ = R.islands(P, F_)
                for i in np.unique(lab):
                    v = lab == i
                    q = P[v] / k
                    if np.ptp(q[:, 2]) > 0.6 and q[:, 1].mean() > 0.12:
                        a = w[v]
                        a[:, limbs] = 0
                        lost = a.sum(1) < 1e-3
                        a[lost, col["cape1"]] = 1
                        w[v] = a / a.sum(1)[:, None]
                    elif belt and q[:, 2].min() > belt[0] and q[:, 2].max() < belt[1] and np.hypot(*q[:, :2].mean(0)) < belt[2]:
                        w[v] = 0
                        w[v, col["hips"]] = 1
            return W
        r.own = own
        return r
    return make



def frog_bio(A_, L_, hips, chest, neck, crown, r, r_arm, r_leg, foot, held, moves, **more):
    return bio({s: a[:3] for s, a in A_.items()}, L_, hips, chest, neck, crown, r, r_arm, r_leg, foot, held, moves, **more)


_g = grip_of({"R": CR_ARMS["R"][:3]}, d=0.078)
RAIDER = frog_bio(CR_ARMS, CR_LEGS, (0, 0.08, 0.5), (0, 0.0, 0.74), (0, -0.05, 0.95), (0, -0.24, 1.1), (0.14, 0.17, 0.14), (0.06, 0.043, 0.04), (0.1, 0.062, 0.04), 0.27,
                  [("armR3", _g - SPEAR * 0.75, _g + SPEAR * 1.45, 0.085), ("armR3", _g + SPEAR * 0.8, _g + SPEAR * 1.45, 0.15), ("chest", (0.24, -0.02, 0.9), (0.24, -0.02, 1.0), 0.225)],
                  {"walk": 0.4, "walk_t": 0.86, "run": 0.62, "run_t": 0.5, "lift": 0.09, "drop": -58, "attack": "strike", "carry": 0.1, "strike": ((0, 0, 0), (0, 0, 0), (0, 0, 0, 0))})


def hopping(make, k=1.0):
    """Frogs bob from their knees: the run is a string of low leaps, the throat works while they stand."""
    def clips_of(r):
        clips = make(r)
        H = r.c["hips"][2]
        for n, up in (("walk", 0.05), ("run", 0.13)):
            L, fn = clips[n]

            def f(p, t, fn=fn, up=up):
                fn(p, t)
                b = max(0.0, math.sin(math.tau * 2 * t + 0.6))
                p.T["body"] = np.asarray(p.T["body"]) + np.array([0, 0, (up * b - up * 0.4) * H * k * r.k])
                x = p.T["body"]
                R.steps(p, t, *((r.c["moves"]["walk"], 0.62, r.c["moves"]["lift"]) if n_of[fn] == "walk" else (r.c["moves"]["run"], 0.42, r.c["moves"]["lift"] * 1.8)), 0.6)
                p.T["body"] = x
            n_of[fn] = n
            clips[n] = (L, f)
        return clips
    n_of = {}
    return clips_of



_g = grip_of({"R": CS_ARMS["R"][:3]}, d=0.064)
SEER_G = _g
SEER = frog_bio(CS_ARMS, CS_LEGS, (0, 0.07, 0.6), (0, 0.03, 0.84), (0, -0.05, 1.05), (0, -0.25, 1.22), (0.11, 0.125, 0.13), (0.045, 0.032, 0.03), (0.07, 0.044, 0.032), 0.25,
                [("armR3", _g * V(1, 1, 0), _g * V(1, 1, 0) + V(0, 0, 2.05), 0.075), ("armR3", _g * V(1, 1, 0) + V(0, -0.2, 1.4), _g * V(1, 1, 0) + V(0, -0.1, 2.05), 0.24)],
                {"walk": 0.36, "walk_t": 1.05, "run": 0.6, "run_t": 0.6, "lift": 0.07, "drop": -48, "attack": "cast", "carry": 0.1}, cape=[(0, 0.16, 1.0), (0, 0.33, 0.66), (0, 0.44, 0.3)])
_g = grip_of({"R": CK_ARMS["R"][:3]}, d=0.031 * 3.9)
KING = frog_bio(CK_ARMS, CK_LEGS, (0, 0.06, 0.48), (0, 0.04, 0.78), (0, 0.02, 1.0), (0, -0.2, 1.12), (0.33, 0.33, 0.24), (0.11, 0.078, 0.07), (0.17, 0.1, 0.07), 0.36,
                [("armR3", _g - ANCHOR * 0.6, _g + ANCHOR * 0.25, 0.13), ("armR3", _g - ANCHOR * 0.24 - V(0.2, 0, 0), _g - ANCHOR * 0.24 + V(0.2, 0, 0), 0.06), ("armR3", _g + ANCHOR * 0.2, _g + ANCHOR * 0.95, 0.16),
                 ("armR3", _g + ANCHOR * 0.6 - nrm(np.cross(np.cross(ANCHOR, V(1, 0, 0.1)), ANCHOR)) * 0.4, _g + ANCHOR * 0.6 + nrm(np.cross(np.cross(ANCHOR, V(1, 0, 0.1)), ANCHOR)) * 0.4, 0.27),
                 ("head", (0.02, -0.17, 1.22), (0.05, -0.18, 1.42), 0.17)],
                {"walk": 0.38, "walk_t": 1.2, "run": 0.62, "run_t": 0.74, "lift": 0.08, "drop": -82, "heavy": 1.4, "slow": 1.4, "attack": "strike", "strike": ((-92, 22, 0), (-30, -4, 28), (-30, 20, -28, 30))})


def draped(d, k, sheets):
    """A biped in long cloth. sheets(q) -> list of (mask of the points in model units, function giving weights {bone: values})."""
    def make():
        r = R.biped(d, k)

        def own(r, prims, W):
            col = {n: i for i, n in enumerate(r.names)}
            for (name, P, F_), w in zip(prims, W):
                if name in ("fur", "leaf"):
                    continue
                _, lab, _ = R.islands(P, F_)
                ids, ix = np.unique(lab, return_inverse=True)
                q = P / k
                n = np.bincount(ix)
                info = {"tall": np.array([np.ptp(q[ix == i, 2]) if n[i] > 40 else 0 for i in range(len(ids))]), "ix": ix, "n": n}
                sheets(q, w, col, info)
                w /= np.maximum(w.sum(1), 1e-9)[:, None]
            return W
        r.own = own
        return r
    return make


def hang(q, w, col, v, z0, z1, legs=0.5, tail=0.0, y0=0.1):
    """Cloth below z0 leaves the limbs: it hangs from the hips, sways a little with both legs and trails on the cape's bones behind."""
    p = q[v]
    a = ss(z0, z1, p[:, 2])
    s = ss(-0.16, 0.16, p[:, 0])
    back = ss(y0, y0 + 0.2, p[:, 1]) * tail
    m = np.zeros((len(p), w.shape[1]))
    m[:, col["hips"]] = 1 - a * legs
    for side, x in (("L", s), ("R", 1 - s)):
        m[:, col["leg%s1" % side]] = a * legs * x
    if tail:
        c = ss(z0, z1, p[:, 2])
        m *= (1 - back)[:, None]
        m[:, col["cape1"]] += back * (1 - c)
        m[:, col["cape2"]] += back * c
    b = ss(z0 + 0.06, z0 - 0.02, p[:, 2])[:, None]
    w[v] = w[v] * (1 - b) + m * b


def seer_sheets(q, w, col, info):
    ix, tall = info["ix"], info["tall"]
    net = np.zeros(0, int)
    for i in range(len(tall)):  # the staff and all that hangs on it are one stiff thing in the right hand
        v = ix == i
        p = q[v]
        staff = tall[i] > 1.2 and p[:, 2].min() < 0.15 and p[:, 2].max() > 1.5
        if staff or (p[:, 2].min() > 1.12 and p[:, 0].mean() < -0.16 and np.hypot(*(p[:, :2].mean(0) - SEER_G[:2])) < 0.4):
            w[v] = 0
            w[v, col["armR3"]] = 1
    for i in np.nonzero((tall > 0.3) & (info["n"] > 150))[0]:
        v = ix == i
        p = q[v]
        if p[:, 2].min() > 0.3 and np.ptp(p[:, 1]) > 0.35 and p[:, 2].max() > 1.1:
            continue
        if p[:, 0].mean() < -0.25 or p[:, 2].min() < 0.1:  # staff; the body itself
            continue
        if p[:, 2].max() < 0.85:  # the kelp skirt
            hang(q, w, col, v, 0.62, 0.3, 0.7)
        else:                     # the net
            p = q[v]
            arms = [j for n, j in col.items() if n.startswith("arm") and n[-1] in "23"] + [j for n, j in col.items() if n.startswith("leg")]
            m = w[v]
            m[:, arms] = 0
            m[:, col["chest"]] += 1e-3
            m /= m.sum(1)[:, None]
            c1, c2 = ss(0.98, 0.72, p[:, 2]), ss(0.75, 0.4, p[:, 2])
            n = np.zeros_like(m)
            n[:, col["cape1"]], n[:, col["cape2"]] = 1 - c2, c2
            w[v] = m * (1 - c1)[:, None] + n * c1[:, None]
            net = np.concatenate([net, np.nonzero(v)[0]])
    if len(net):  # shells, floats and bones hang on the very cord they are tied to
        for i in np.nonzero(info["n"] < 400)[0]:
            v = np.nonzero(ix == i)[0]
            if w[v[0], col["armR3"]] > 0.99 or v[0] in net:
                continue
            d = np.linalg.norm(q[net][:, None] - q[v[:: max(1, len(v) // 12)]][None], axis=2)
            if d.min() < 0.035 and q[v, 1].mean() > -0.12:
                w[v] = w[net[d.min(1).argmin()]]


# ---- the Hollow Court, the drowned, the warden

def solemn(make, sway=0.35):
    """They hardly breathe; only the head turns, slowly, and stays there. Walking they glide."""
    def clips_of(r):
        clips = make(r)
        H = r.c["hips"][2]
        L, _ = clips["idle"]

        def idle(p, t):
            p.shift("body", (0, 0, -0.004 * H * (1 + R.wave(t))))
            p.turn("chest", x=-0.8 * sway * R.wave(t, 0.1))
            p.turn("head", z=float(R.key(t, (0, 0), (0.3, 0), (0.42, 17), (0.72, 17), (0.86, 0), (1, 0))), y=float(R.key(t, (0, 0), (0.44, 0), (0.54, 7), (0.7, 7), (0.84, 0), (1, 0))))
            if "cape" in r.c:
                p.turn("cape1", x=1.2 * R.wave(t))
                p.turn("cape2", x=1.8 * R.wave(t, -0.15))
            R.feet(p)
        clips["idle"] = (L * 1.3, idle)
        return clips
    return clips_of


def reap_clips(r):
    """The glaive is lowered level and swept through a wide half circle."""
    clips = R.two_clips(r)
    H = r.c["hips"][2]

    def reap(p, t):
        w = R.key(t, (0, (0, 0)), (0.36, (1, 0)), (0.54, (0, 1)), (0.68, (0, 0.95)), (1, (0, 0)))
        up, out = float(w[0]), float(w[1])
        level = float(R.key(t, (0, 0), (0.3, 1), (0.7, 1), (1, 0)))
        s = np.array([0.0, 0.05 * up - 0.16 * out, -0.03 * up - 0.06 * out]) * H
        p.shift("body", s)
        p.turn("body", z=-16 * up + 14 * out, x=5 * out)
        p.turn("spine", z=-15 * up + 15 * out, x=4 * out)
        p.turn("chest", z=-15 * up + 17 * out, x=4 * out)
        p.turn("head", z=38 * up - 34 * out, x=-10 * out)
        p.turn("armL1", x=-24 * up + 10 * out, y=-16 * up - 10 * out)
        a = np.array([-0.13 * up + 0.2 * out, 0.12 * up - 0.24 * out, 0.02 * up + 0.05 * out]) * r.k
        p.reach("armR1", "armR2", "armR3", r.head["armR3"] + s + a, R.rot(x=80 * level, z=-62 * up + 58 * out))
        p.turn("cape1", x=8 * out, z=-8 * up + 10 * out)
        p.turn("cape2", x=6 * out, z=-8 * up + 10 * out)
        R.feet(p)
    clips["attack"] = (0.8 * r.c["moves"].get("slow", 1.0), reap)
    return clips


_g = grip_of(KN_ARMS, "R", 0.066)
KNIGHT = bio(KN_ARMS, KN_LEGS, (0, 0.02, 0.98), (0, 0.01, 1.22), (0, 0.005, 1.56), (0, 0.0, 1.9), (0.13, 0.16, 0.13), (0.06, 0.05, 0.045), (0.09, 0.065, 0.05), 0.2,
             [("armR3", _g - KN_AX * 0.2, _g + KN_AX * 1.2, 0.075), ("armR3", _g + KN_AX * 0.1 - V(0.15, 0, 0), _g + KN_AX * 0.1 + V(0.12, 0, 0), 0.03), ("head", (0, 0.05, 1.72), (0, 0.1, 2.1), 0.17)],
             {"walk": 0.5, "walk_t": 1.25, "run": 0.92, "run_t": 0.7, "lift": 0.06, "drop": -52, "heavy": 2.0, "slow": 1.25, "carry": 0.05, "carry_l": 0.6, "attack": "strike", "strike": ((-104, 20, 0), (-34, -4, 28), (-34, 18, 62, 74))},
             cape=[(0.05, 0.13, 1.46), (0.05, 0.2, 1.02), (0.05, 0.38, 0.5)], bend=stance)
_g = grip_of(CL_ARMS, "R", 0.064)
LADY_G = _g
LADY = bio(CL_ARMS, KN_LEGS, (0, 0.02, 0.98), (0, 0.01, 1.22), (0, 0.005, 1.56), (0, 0.0, 1.9), (0.13, 0.15, 0.13), (0.055, 0.048, 0.042), (0.09, 0.065, 0.05), 0.2,
           [("armR3", _g * V(1, 1, 0), _g * V(1, 1, 0) + V(0, 0, 2.02), 0.055), ("armR3", _g * V(1, 1, 0) + V(0, 0, 2.05), _g * V(1, 1, 0) + V(0, 0, 2.7), 0.19), ("head", (0, 0.03, 1.76), (0, 0.03, 2.1), 0.2)],
           {"walk": 0.36, "walk_t": 1.25, "run": 0.62, "run_t": 0.72, "lift": 0.03, "drop": -52, "heavy": 2.4, "slow": 1.35, "carry": 0.05, "carry_l": 0.3, "attack": "strike", "strike": ((0, 0, 0), (0, 0, 0), (0, 0, 0, 0))},
           cape=[(0, 0.17, 1.2), (0, 0.3, 0.6), (0, 0.88, 0.03)])


def lady_sheets(q, w, col, info):
    ix, n = info["ix"], info["n"]
    c = np.stack([np.bincount(ix, q[:, a]) / n for a in range(3)], 1)
    arms = [j for a, j in col.items() if a.startswith("arm") or a.startswith("leg")]
    for i in range(len(n)):
        v = ix == i
        p = q[v]
        if np.hypot(*(c[i, :2] - LADY_G[:2])) < 0.05 and np.ptp(p[:, 0]) < 0.12:
            continue  # the pole
        if p[:, 2].min() > 1.9 and c[i, 0] < -0.2:
            continue  # the blade
        if p[:, 2].min() > 0.55 and p[:, 2].max() > 1.7 and c[i, 1] > 0.08 and np.ptp(p[:, 2]) > 0.6:  # the veil
            m = w[v]
            m[:, arms] = 0
            m[:, col["chest"]] += 1e-3
            m /= m.sum(1)[:, None]
            a = ss(1.3, 0.85, p[:, 2])[:, None]
            m *= 1 - a
            m[:, col["cape1"]] += a[:, 0]
            w[v] = m
        else:
            hang(q, w, col, v, 0.98, 0.45, 0.4, 0.85, 0.16)
    low = [i for i in range(len(n)) if n[i] > 900 and c[i, 2] < 0.7]
    if low:  # flowers and thorns go with the very spot of the gown they sit on
        big = np.nonzero(ix == max(low, key=lambda i: n[i]))[0]
        for i in np.nonzero((n < 60) & (c[:, 2] < 0.98) & (np.hypot(c[:, 0] - LADY_G[0], c[:, 1] - LADY_G[1]) > 0.06))[0]:
            w[ix == i] = w[big[np.linalg.norm(q[big] - c[i], axis=1).argmin()]]


_ax = AXE_AX
_fw = nrm(np.cross(np.cross(_ax, V(-0.75, -0.25, -1)), _ax))
DROWNED = dict(R.SKELETON, held=[("armR3", GRIP_R - _ax * 0.22, GRIP_R + _ax * 0.68, 0.075), ("armR3", GRIP_R + _ax * 0.53, GRIP_R + _ax * 0.53 + _fw * 0.2, 0.17)],
               moves=dict(R.SKELETON["moves"], heavy=1.2, slow=1.1, walk=0.44, walk_t=1.15, run=0.75, run_t=0.68))


def drowned_rig():
    r = R.biped(DROWNED, 1.05)

    def own(r, prims, W):
        """The shield with all that is on it goes stiffly with the left hand."""
        j = r.names.index("armL3")
        for (name, P, F_), w in zip(prims, W):
            q = (P / 1.05 - SHIELD) @ SHIELD_M
            d = np.hypot(q[:, 0], q[:, 2])
            on = (d < SHIELD_R + 0.03) & (np.abs(q[:, 1] - 0.42 * d * d) < 0.075)
            _, lab, _ = R.islands(P, F_)
            _, i = np.unique(lab, return_inverse=True)
            leaf = name in ("fur", "leaf")
            v = (np.bincount(i, on) / np.bincount(i))[i] > (0.01 if leaf else 0.85)
            w[v] = 0
            w[v, j] = 1
            if leaf:  # weed that hangs low on the left can only be the shield's; then weed on the axe
                top = np.full(i.max() + 1, -9.0)
                np.maximum.at(top, i, P[:, 2] / 1.05)
                x = np.bincount(i, P[:, 0] / 1.05) / np.bincount(i)
                y = np.bincount(i, P[:, 1] / 1.05) / np.bincount(i)
                v = ((top < 1.12) & (x > 0.12) & (y < -0.1))[i]
                w[v] = 0
                w[v, j] = 1
                p = P / 1.05 - GRIP_R
                u = np.clip(p @ AXE_AX, 0.12, 0.8)
                v = np.bincount(i, np.linalg.norm(p - u[:, None] * AXE_AX, axis=1) < 0.07)[i] > 0
                w[v] = 0
                w[v, r.names.index("armR3")] = 1
        return W
    r.own = own
    return r


_g = grip_of(MW_ARMS, "R", 0.1) * V(1, 1, 0)
WARDEN = bio(MW_ARMS, MW_LEGS, (0, 0.02, 1.0), (0, 0.01, 1.2), (0, 0.0, 1.62), (0, -0.01, 1.92), (0.17, 0.24, 0.13), (0.09, 0.08, 0.07), (0.12, 0.1, 0.09), 0.2,
             [("armR3", _g, _g + V(0, 0, 2.65), 0.05), ("armR3", _g + V(0, 0, 1.93), _g + V(0, 0, 2.3), 0.34)],
             {"walk": 0.46, "walk_t": 1.6, "run": 0.72, "run_t": 0.95, "lift": 0.07, "drop": -54, "heavy": 2.0, "slow": 1.6, "carry": 0.05, "carry_l": 0.7, "attack": "strike", "strike": ((-86, 14, 0), (-45, 0, 22), (-28, 10, 66, 86))})


def warden_rig():
    r = R.biped(WARDEN, 1.4)

    def own(r, prims, W):
        """Stone does not bend: every plate follows the one bone it lies on, the light and the core between them give way."""
        halo = []
        for (name, P, F_), w in sorted(zip(prims, W), key=lambda x: x[0][0] in ("fur", "leaf")):
            if name in ("fur", "leaf"):  # the slivers of light between the stones of the halo
                _, lab, _ = R.islands(P, F_)
                _, ix = np.unique(lab, return_inverse=True)
                H_ = np.concatenate(halo)
                near = np.array([np.linalg.norm(H_ - x, axis=1).min() for x in P / 1.4])
                v = (np.bincount(ix, near) / np.bincount(ix) < 0.05)[ix]
                w[v] = 0
                w[v, r.names.index("chest")] = 1
                continue
            _, lab, _ = R.islands(P, F_)
            _, ix = np.unique(lab, return_inverse=True)
            q = P / 1.4
            for i in range(ix.max() + 1):
                v = ix == i
                p = q[v]
                if p[:, 1].mean() > 0.1 and p[:, 2].min() > 1.4:  # the halo
                    b = r.names.index("chest")
                    halo.append(p)
                else:
                    share = w[v].mean(0)
                    b = int(share.argmax())
                    if share[b] < 0.55:
                        continue
                w[v] = 0
                w[v, b] = 1
            # the ring of the halo is one stone with the back: it goes with the chest, never with the head before it
            v = (np.abs(np.hypot(q[:, 0], q[:, 2] - 1.86) - 0.31) < 0.085) & (np.abs(q[:, 1] - 0.16) < 0.045) & (q[:, 2] > 1.58)
            w[v] = 0
            w[v, r.names.index("chest")] = 1
        return W
    r.own = own
    return r


FOLK = {"croaker_raider": croaker_raider, "croaker_seer": croaker_seer, "croaker_king": croaker_king, "court_knight": court_knight, "court_lady": court_lady, "drowned_warrior": drowned_warrior, "moon_warden": moon_warden}
C.CREATURES.update({n: (f, 1) for n, f in FOLK.items()})
G.GAME.update({"croaker_raider": ("croaker_raider", 15500, 2048, 0.009), "croaker_seer": ("croaker_seer", 21000, 2048, 0.009), "croaker_king": ("croaker_king", 23000, 2048, 0.015),
               "court_knight": ("court_knight", 20000, 2048, 0.009), "court_lady": ("court_lady", 22000, 2048, 0.01), "drowned_warrior": ("drowned_warrior", 20000, 2048, 0.009), "moon_warden": ("moon_warden", 22000, 2048, 0.014)})
C.VIEWS.update({"croaker_raider": (-32, 9), "croaker_seer": (-30, 9), "croaker_king": (-28, 9), "court_knight": (-28, 8), "court_lady": (-28, 8), "drowned_warrior": (-28, 8), "moon_warden": (-26, 8)})
R.CREATURES.update({"croaker_raider": (stiff(lambda: R.biped(RAIDER, 1.0), 9), fallen(aside(hopping(spear_clips)))), "croaker_seer": (stiff(draped(SEER, 1.12, seer_sheets), 9), fallen(aside(staff_clips))), "croaker_king": (stiff(lambda: R.biped(KING, 1.72), 2.0), fallen(aside(R.two_clips))),
                    "court_knight": (stiff(clothed(KNIGHT, 1.02), 1.6), aside(solemn(R.two_clips))), "court_lady": (stiff(draped(LADY, 1.14, lady_sheets), 1.68, skirt=True), aside(solemn(reap_clips))),
                    "drowned_warrior": (stiff(drowned_rig, 1.6), R.two_clips), "moon_warden": (stiff(warden_rig, 99, False), aside(solemn(R.two_clips)))})
R.SOFT.update({"croaker_raider": 0.02, "croaker_seer": 0.016, "croaker_king": 0.03, "court_knight": 0.014, "court_lady": 0.014, "drowned_warrior": 0.01, "moon_warden": 0.008})


# ------------------------------------------------------------------ pictures

def final(cid):
    """The finished file, as the game gets it -> (mesh object, play(clip, share of its length))."""
    sc = bpy.context.scene
    sc.render.fps = R.FPS
    bpy.ops.import_scene.gltf(filepath=os.path.join(C.OUT, cid + ".gltf"))
    ob = next(o for o in bpy.context.selected_objects if o.type == "MESH" and o.find_armature())
    arm = ob.find_armature()
    ad = arm.animation_data
    acts = {t.strips[0].action.name.split(".")[0].replace("_" + arm.name, ""): t for t in ad.nla_tracks}
    ad.action = None

    def play(clip, share):
        for n, t in acts.items():
            t.mute = n != clip
        s = acts[clip].strips[0]
        sc.frame_set(int(round(s.frame_start + (s.frame_end - s.frame_start) * share)))
        d = bpy.context.evaluated_depsgraph_get()
        e = ob.evaluated_get(d)
        me = e.to_mesh()
        P = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", P)
        M = np.array(ob.matrix_world, np.float32)
        e.to_mesh_clear()
        return P.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    return ob, arm, play, list(acts)


def pixels(sc, path):
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    os.remove(path)
    return a.reshape(h, w, 4)


def sheet(cells, cols, path):
    """Pictures row by row, the first at the top left."""
    rows = [cells[i:i + cols] for i in range(0, len(cells), cols)]
    rows[-1] += [np.zeros_like(cells[0]) + V(0, 0, 0, 1)] * (cols - len(rows[-1]))
    a = np.concatenate([np.concatenate(r, 1) for r in rows][::-1], 0)
    im = bpy.data.images.new("sheet", a.shape[1], a.shape[0])
    im.pixels.foreach_set(a.astype(np.float32).ravel())
    im.filepath_raw, im.file_format = path, "JPEG"
    im.save(quality=90)


def evening(sc):
    """Neutral light of the plains instead of the warm forest studio."""
    for o in sc.objects:
        if o.type == "LIGHT" and o.name == "key":
            o.data.color = (1, 0.95, 0.88)
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.9


STAND = [("idle", 0, 0, 5), ("idle", 0, -35, 9), ("idle", 0, 90, 5), ("idle", 0, 150, 14), ("idle", 0, -25, 50), ("face", 0, -24, 4)]
MOVES = [("walk", 0.0, 75, 6), ("walk", 0.25, 75, 6), ("run", 0.1, 75, 6), ("attack", 0.35, -50, 8), ("attack", 0.5, -50, 8), ("attack", 0.5, 75, 6), ("die", 0.35, 75, 8), ("die", 1.0, 40, 28), ("hurt", 0.25, -30, 8)]


def check(cid, ob, play, clips):
    """Over every frame: is what is held as stiff as it was made, and does nothing small drift away from what it grows on?"""
    me = ob.data
    P = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", P)
    M = np.array(ob.matrix_world, np.float32)
    P = P.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    me.calc_loop_triangles()
    F_ = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", F_)
    _, lab, _ = R.islands(P, F_.reshape(-1, 3))
    _, i = np.unique(lab, return_inverse=True)
    n = np.bincount(i)
    r = R.CREATURES[cid][0]()
    rng = np.random.default_rng(1)
    groups = {}
    for bone, a, b, rad, flat in r.held:
        v = np.nonzero(((np.bincount(i, R.seg_dist(P * flat, a * flat, b * flat) < rad) / n) > 0.22)[i])[0]
        if bone != "head":  # a thorn of the crown beside the blade is not the blade's
            low = np.argsort(P[:, 2])
            foot = P[low[np.unique(i[low], return_index=True)[1]]]
            h_ = r.head["head"]
            v = v[~((foot[i[v], 2] > h_[2]) & (np.hypot(foot[i[v], 0] - h_[0], foot[i[v], 1] - h_[1]) < 0.25))]
        else:
            v = v[(P[v, 2] > a[2]) & (n[i[v]] < 900)]
        groups[bone] = np.concatenate([groups.get(bone, np.zeros(0, int)), v])
    pick = {b: rng.choice(v, min(len(v), 60), False) for b, v in groups.items() if len(v)}
    dist = lambda Q, v: np.linalg.norm(Q[v][:, None] - Q[v][None], axis=2)  # noqa: E731
    base = {b: dist(P, v) for b, v in pick.items()}
    big = np.nonzero(n[i] > 60)[0]
    small = [np.nonzero(i == k)[0] for k in np.nonzero(n <= 12)[0]]
    root, near = [], []
    for v in small:
        if len(v) == 5:
            v = v[:2]  # a lock: only its root counts
        d = np.linalg.norm(P[v][:, None] - P[big][None], axis=2)
        a, b = np.unravel_index(d.argmin(), d.shape)
        root.append(v[a]), near.append(big[b])
    root, near = np.array(root, int), np.array(near, int)
    worst, drift = {b: 0.0 for b in pick}, np.zeros(len(root))
    for c in clips:
        for t in np.linspace(0, 1, 13):
            Q = play(c, float(t))
            for b, v in pick.items():
                worst[b] = max(worst[b], float(np.abs(dist(Q, v) - base[b]).max()))
            if len(root):
                drift = np.maximum(drift, np.linalg.norm(Q[root] - Q[near], axis=1) - np.linalg.norm(P[root] - P[near], axis=1))
    print("CHECK", cid, "held bends by (mm):", {b: round(x * 1000, 1) for b, x in worst.items()}, "| strands", len(root), "adrift > 5 cm:", int((drift > 0.05).sum()), "worst %.0f cm" % (drift.max() * 100 if len(root) else 0))


def shots(cid, folder, size=460, views=None, save=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ob, arm, play, clips = final(cid)
    P = play("idle", 0)
    print("CLIPS", cid, clips, "low %.3f" % P[:, 2].min(), "top %.2f" % P[:, 2].max(), "tris", sum(len(p.vertices) - 2 for p in ob.data.polygons))
    if save:
        check(cid, ob, play, clips)
        P = play("idle", 0)
    lo, hi = P.min(0), P.max(0)
    sc, cam = C.studio((size, size), 14, extent=float(np.linalg.norm(hi - lo)) / 2 * 1.1, centre=(lo + hi) / 2)
    evening(sc)
    out = []
    for clip, t, yaw, pitch in views or STAND + MOVES:
        P = play("idle" if clip == "face" else clip, t)
        if clip == "face":
            c = np.array(FACE[cid], np.float32)
            P = P[np.linalg.norm(P - c[:3], axis=1) < c[3]]
        C.fit(sc, cam, P, yaw, pitch, margin=1.08)
        out.append(pixels(sc, os.path.join(folder, "%s_tmp.png" % cid)))
    if save:
        sheet(out, 5, os.path.join(folder, cid + ".jpg"))
    return out


def overview(path, ids, tmp):
    """All side by side in one scale, from the front, from behind and from the game camera; below them each face."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    x, all_ = 0.0, []
    for cid in ids:
        before = set(bpy.data.objects)
        ob, arm, play, _ = final(cid)
        P = play("idle", 0)
        lo, hi = P.min(0), P.max(0)
        x -= lo[0]
        top = next(o for o in set(bpy.data.objects) - before if o.parent is None and (o is arm or arm in o.children_recursive))
        top.location.x += x
        all_.append(P + V(x, 0, 0))
        x += hi[0] + 0.45
    P = np.concatenate(all_)
    lo, hi = P.min(0), P.max(0)
    sc, cam = C.studio((2100, 620), 14, extent=float(np.linalg.norm(hi - lo)) / 2 * 1.1, centre=(lo + hi) / 2)
    evening(sc)
    out = []
    for yaw, pitch in ((-12, 7), (168, 10), (-12, 50)):
        C.fit(sc, cam, P, yaw, pitch, margin=1.03)
        out.append(pixels(sc, os.path.join(tmp, "over_tmp.png")))
    faces = [shots(cid, tmp, 2100 // len(ids), [("face", 0, -24, 4)], False)[0] for cid in ids]
    out.append(np.concatenate(faces, 1))
    a = np.concatenate(out[::-1], 0)
    im = bpy.data.images.new("over", a.shape[1], a.shape[0])
    im.pixels.foreach_set(a.astype(np.float32).ravel())
    im.filepath_raw, im.file_format = path, "JPEG"
    im.save(quality=90)


POSES = [("walk", 0.0, 75, 6), ("run", 0.1, 60, 8), ("attack", 0.35, -50, 8), ("attack", 0.52, -50, 8), ("hurt", 0.25, -30, 8), ("die", 0.4, 75, 8), ("die", 1.0, 40, 28)]


FACE = {"croaker_raider": (0, -0.22, 1.08, 0.3), "croaker_seer": (0, -0.24, 1.31, 0.3), "croaker_king": (0, -0.35, 1.9, 0.62), "court_knight": (0, -0.05, 1.85, 0.27), "court_lady": (0, -0.05, 2.02, 0.36), "drowned_warrior": (0, -0.08, 1.75, 0.28), "moon_warden": (0, 0, 2.52, 0.5)}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = lambda k, d=None: next((a[len(k) + 1:] for a in argv if a.startswith(k + "=")), d)  # noqa: E731
    ids = opt("only", ",".join(FOLK)).split(",")
    tmp = bpy.app.tempdir
    if opt("overview"):
        return overview(opt("overview"), ids, tmp)
    if opt("poses"):
        return sheet([c for n in ids for c in shots(n, tmp, 300, POSES, False)], len(POSES), opt("poses"))
    folder, pics, views = opt("look"), opt("shots"), opt("views", "a,b,c").split(",")
    for n in opt("only", ",".join(FOLK)).split(","):
        if "rig" in argv:
            R.rig(n)
        elif not folder and not pics:
            G.make(n)
        if pics:
            os.makedirs(pics, exist_ok=True)
            shots(n, pics)
        if not folder:
            continue
        os.makedirs(folder, exist_ok=True)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        ob = C.build(n)
        P = S.verts(ob)
        lo, hi = P.min(0), P.max(0)
        sc, cam = C.studio((640, 640), 14, extent=float(np.linalg.norm(hi - lo)) / 2 * 1.1, centre=(lo + hi) / 2)
        evening(sc)
        c = np.array(FACE[n], np.float32)
        face = P[np.linalg.norm(P - c[:3], axis=1) < c[3]]
        yaw, pitch = C.VIEWS.get(n, (-30, 9))
        out = []
        for v, Q, y, p in (("a", P, yaw, pitch), ("b", P, 145, 14), ("c", face, -26, 5), ("d", P, 90, 5), ("e", P, 0, 4), ("f", P, -25, 50)):
            if v in views:
                C.fit(sc, cam, Q, y, p, margin=1.08)
                out.append(pixels(sc, os.path.join(folder, n + "_tmp.png")))
        sheet(out, 3, os.path.join(folder, n + "_look.jpg"))


if __name__ == "__main__":
    main()

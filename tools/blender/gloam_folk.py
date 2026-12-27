"""The folk of the Gloamfields (docs/gloam/GLOAM_PLAN.md), sculpted like creatures.py, elites.py and plains_folk.py:

  hexed_farmer   stooped peasant who still goes to work: a sack over the head with two burnt holes, patched smock, clogs, pitchfork
  hexed_reaper   tall and thin, wet straw bursting from collar and cuffs, wide hat over a sack face, long scythe
  hexed_miller   huge, floury apron, a flour sack for a head, a millstone on a rope
  hedge_witch    small bent old woman: crooked hat, shawls, long nose, a staff with a hanging lantern-gourd
  witch_matron   tall and gaunt: hat wound with thorn twigs, long ragged dress, birch-broom staff, smoking censer
  shroud_walker  dead of the kirkyard: bones in a torn shroud knotted over the skull, earth and roots, gravedigger's spade

Detailed check pictures:  tools/blender/blend.sh tools/blender/gloam_folk.py look=/dir [only=hedge_witch] [views=a,b,c,d,e,f]
Game versions:            tools/blender/blend.sh tools/blender/gloam_folk.py [only=hedge_witch,...]
Only the bones again:     ... rig [only=...]          (bones, weights, movements: gloam_folk_rig.py)
Lowest points and sliding feet:  ... check [only=...]
Sheet of the final file:  ... shots=/dir [only=...]
All of them together:     ... overview=/abs/folk.jpg | poses=/abs/folk_poses.jpg
  -> assets/source_models/creatures/<id>.gltf, made light and baked by creatures_game.py

Every part keeps its name into the finished file (mesh extras "parts"), so the rig says part by part what moves with what."""
import json
import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import plains_folk as PF  # noqa: E402  (its cloth, locks, blades, ropes, budgets and pictures)
from plains_folk import C, G, R, S, Skin, cloth, drifted, keep, locks, part, recolour, ropes, rusted, scaled, skirt, steel, tidy, want, wrap  # noqa: E402,F401
from creatures import BONE0, BONE1, DARK, band, folds, grime, hand, mat, mix, rag  # noqa: E402,F401
from arms3d import frame  # noqa: E402
from sculpt import Sdf, V, fbm, lerp, noise, nrm, rgb, rot, smoothstep as ss  # noqa: E402

mat = PF.mat
C.MATS["sackcloth"] = ("cloth", 0.95, 0.0, 0.0, True)
C.MATS["old_skin"] = ("skin", 0.62, 0.0, 0.0, False)
C.MATS["stone"] = ("none", 0.9, 0.0, 0.0, False)
C.MATS["earth"] = ("skin", 0.96, 0.0, 0.0, False)

HOME, HOME_D, HOME_L = rgb("#7d7364"), rgb("#4b443b"), rgb("#978d7b")   # undyed homespun
SACK, SACK_D = rgb("#978969"), rgb("#574c39")
SLATE, BLOOD, MAUVE, MOSSY = rgb("#505a61"), rgb("#64403a"), rgb("#5f545b"), rgb("#4f5548")
ROPE, ROPE_D = rgb("#80765c"), rgb("#4b4435")
WOOD, WOOD_D = rgb("#7a6f60"), rgb("#3c352d")
IRON = rgb("#565656")
DEAD, DEAD_D = rgb("#8c8272"), rgb("#4c463c")  # skin that has seen no sun
STRAW = [rgb(x) for x in ("#7f7e66", "#6a6d53", "#8f8b74", "#555a45", "#66634f")]
WISP, WITCH, CANDLE = rgb("#dfe8d6"), rgb("#a3d694"), rgb("#dbb676")
at_ = lambda a, b, t: lerp(V(*a), V(*b), t)  # noqa: E731


# ------------------------------------------------------------------ the finished file remembers its parts

TAGS = {}
_unwrap, _light, _rig = G.unwrap, G.light_locks, R.rig


def unwrap(lows, size):
    """As in creatures_game.py, but a part may ask for a bigger share of the picture (part["dense"]): faces."""
    names, dens = [o.name.split(".")[0].removesuffix("_lo") for o in lows], [float(o.get("dense", 1.0)) for o in lows]
    if max(dens) == min(dens):
        out = _unwrap(lows, size)
    else:
        tmp = []
        for i, o in enumerate(lows):
            m = bpy.data.materials.new("part%d" % i)
            o.data.materials.clear()
            o.data.materials.append(m)
            tmp.append(m.name)
        ob = S.join("lows", lows)
        order = [tmp.index(m.name) for m in ob.data.materials]
        G.select([ob], ob)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=1.2, island_margin=0.0, area_weight=0.0)
        bpy.ops.uv.select_all(action="SELECT")
        bpy.ops.uv.average_islands_scale()
        bpy.ops.object.mode_set(mode="OBJECT")
        me = ob.data
        mi, tot = np.empty(len(me.polygons), np.int32), np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get("material_index", mi)
        me.polygons.foreach_get("loop_total", tot)
        uv = np.empty(len(me.loops) * 2, np.float32)
        me.uv_layers.active.data.foreach_get("uv", uv)
        k = np.array([dens[i] for i in order], np.float32)[np.repeat(mi, tot)]
        me.uv_layers.active.data.foreach_set("uv", (uv.reshape(-1, 2) * k[:, None]).ravel())
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.select_all(action="SELECT")
        bpy.ops.uv.pack_islands(rotate=True, margin_method="FRACTION", margin=3.0 / size)
        bpy.ops.mesh.separate(type="MATERIAL")
        bpy.ops.object.mode_set(mode="OBJECT")
        got = {}
        for o in bpy.data.objects:
            if o.type == "MESH" and o.data.polygons and o.data.materials:
                m = o.data.materials[o.data.polygons[0].material_index]
                if m and m.name in tmp:
                    got[m.name] = o
                    o.data.materials.clear()
                    o.data.polygons.foreach_set("material_index", np.zeros(len(o.data.polygons), np.int32))
        out = [got[n] for n in tmp]
    for n, o in zip(names, out):
        TAGS[n] = S.verts(o)
    return out


def light_locks(ob):
    lo = _light(ob)
    TAGS[ob.name.split(".")[0]] = S.verts(lo)
    return lo


def rig(cid, folder=R.OUT):
    if TAGS and cid in FOLK:  # fresh from the oven: write down which vertex is of which part
        path = os.path.join(folder, cid + ".gltf")
        _, prims = R.read(path)
        key = lambda P: [tuple(x) for x in np.round(P * 2000).astype(int)]  # noqa: E731
        book = {}
        for n, P in TAGS.items():
            for q in key(P):
                book[q] = n
        out, miss = [], 0
        for _, P, _ in prims:
            runs = []
            for q, p in zip(key(P), P):
                n = book.get(q)
                if n is None:
                    n = next((book[c] for c in ((q[0] + a, q[1] + b, q[2] + d) for a in (-1, 0, 1) for b in (-1, 0, 1) for d in (-1, 0, 1)) if c in book), None)
                    if n is None:
                        miss, n = miss + 1, runs[-1][0] if runs else next(iter(TAGS))
                if runs and runs[-1][0] == n:
                    runs[-1][1] += 1
                else:
                    runs.append([n, 1])
            out.append(runs)
        g = json.load(open(path))
        g["meshes"][0]["extras"] = {"parts": out}
        json.dump(g, open(path, "w"), separators=(",", ":"))
        print("PARTS", cid, len(TAGS), "runs", [len(x) for x in out], "missed", miss)
        TAGS.clear()
    _rig(cid, folder)


G.unwrap, G.light_locks, R.rig = unwrap, light_locks, rig


# ------------------------------------------------------------------ cloth, patches, straw, clogs

def crumple(amp=0.005, f=9.0, seed=0, flat=(1, 1, 1)):
    """Soft creases of worn cloth."""
    return lambda P: amp * ((np.abs(noise(P * V(*flat), f, seed) - 0.5) * 2) ** 0.7 - 0.5) + amp * 0.5 * (np.abs(noise(P * V(*flat), f * 2.3, seed + 3) - 0.5) * 2 - 0.5)


class Patches:
    """Sewn-on pieces of other cloth: (point, outward direction, turn in degrees, half width, half height, colour)."""

    def __init__(self, items, thread=HOME_L):
        self.items, self.thread = [], thread
        for c, n, turn, w, h, col in items:
            M = frame(nrm(V(*n)))
            z = M[:, 2]
            up = V(0, 0, 1) - z * z[2]
            up = nrm(up) if np.linalg.norm(up) > 0.1 else M[:, 1]
            sd = np.cross(up, z)
            a = math.radians(turn)
            self.items.append((V(*c), np.stack([sd * math.cos(a) + up * math.sin(a), up * math.cos(a) - sd * math.sin(a), z], 1), w, h, np.array(col)))

    def edge(self, P, it):
        c, M, w, h, _ = it
        q = (P - c) @ M
        wob = 0.007 * (noise(P, 30, 5) - 0.5)
        return np.maximum(np.maximum(np.abs(q[..., 0]) - w, np.abs(q[..., 1]) - h) + wob, np.abs(q[..., 2]) - 0.075), q

    def bump(self, P):
        d = np.zeros(P.shape[:-1], np.float32)
        for it in self.items:
            e, _ = self.edge(P, it)
            d = np.minimum(d, -0.0042 * ss(0.002, -0.003, e))
        return d

    def paint(self, P, N, c):
        for it in self.items:
            e, q = self.edge(P, it)
            face = (N @ it[1][:, 2]) > 0.15
            c = mix(c, it[4] * (0.75 + 0.5 * noise(P, 13, 7))[:, None], ss(0.001, -0.002, e) * face)
            c = mix(c, c * 0.35, ss(0.005, 0.0, np.abs(e)) * face * 0.7)
            along = np.where(np.abs(q[:, 0]) * it[3] > np.abs(q[:, 1]) * it[2], q[:, 1], q[:, 0])
            st = (np.abs(np.mod(along / 0.026, 1) - 0.5) < 0.13) & (np.abs(e + 0.002) < 0.0085)
            c = mix(c, self.thread * 0.9, st * face * 0.6)
        return c


NONE = Patches([])


def homespun(pt=NONE, z=0.45, seed=0, fade=None, hem=None, worn=HOME_L):
    """Undyed cloth: uneven, faded where the sun was, wet and earthy at the hem, sweat and soot in blots."""
    def f(P, N, c):
        n = fbm(P, 7, 4, seed)
        c = c * (0.68 + 0.64 * n)[:, None]
        c = mix(c, np.asarray(worn if fade is None else fade), ss(0.5, 0.72, fbm(P, 5, 3, seed + 5)) * 0.4)
        c = mix(c, c * 0.45, ss(0.54, 0.72, fbm(P + 5, 8, 4, seed + 9)) * 0.55)
        c = pt.paint(P, N, c)
        c = c * (0.86 + 0.28 * noise(P * V(1, 1, 0.3), 60, seed + 2))[:, None]
        if hem is not None:
            c = mix(c, rgb("#2b2620"), ss(hem + 0.16, hem - 0.02, P[:, 2] + 0.12 * (n - 0.5)) * 0.75)
        return mix(c, rgb("#28231d"), ss(z, 0.0, P[:, 2] + (n - 0.5) * 0.25) * 0.6)
    return f


def straw(it, p, d, n, L, spread, rng, w=0.011, sag=0.35, r=0.02):
    """A tuft of wet straw at p along d."""
    p, d = V(*p), nrm(V(*d))
    M = frame(d)
    for _ in range(n):
        a, u = rng.uniform(0, math.tau), math.sqrt(rng.random())
        o = M @ V(math.cos(a) * u, math.sin(a) * u, 0)
        e = nrm(d + o * spread)
        l = L * rng.uniform(0.55, 1.2)
        q = p + o * r
        side = V(*rng.normal(0, 0.09, 3)) * l
        c = STRAW[rng.integers(len(STRAW))] * rng.uniform(0.75, 1.15)
        it.append(([q - e * 0.02, q + e * l * 0.5 + side * 0.4 - V(0, 0, sag * l * 0.12), q + e * l + side - V(0, 0, sag * l * 0.55)], w * rng.uniform(0.7, 1.3), nrm(o + V(*rng.normal(0, 0.5, 3)) + V(0, 0, 0.2)), c * 0.55, c))


def ring_straw(it, c, d, r, n, L, flare, rng, w=0.011, sag=0.5):
    """Straw all round a cuff or a collar: c = middle, d = the way it points."""
    c, d = V(*c), nrm(V(*d))
    M = frame(d)
    r = np.broadcast_to(r, 2)
    for i in range(n):
        a = (i + rng.uniform(-0.4, 0.4)) * math.tau / n
        o = M @ V(math.cos(a), math.sin(a), 0)
        q = c + M @ V(math.cos(a) * r[0], math.sin(a) * r[1], 0)
        e = nrm(d + o * flare * rng.uniform(0.5, 1.5) + V(*rng.normal(0, 0.12, 3)))
        l = L * rng.choice([0.4, 0.7, 0.95, 1.2, 1.5]) * rng.uniform(0.85, 1.15)
        cc = STRAW[rng.integers(len(STRAW))] * rng.uniform(0.5, 1.1)
        it.append(([q - d * 0.02, q + e * l * 0.5, q + e * l - V(0, 0, sag * l * 0.4)], w * rng.uniform(0.7, 1.35), nrm(o + d * 0.2), cc * 0.5, cc))


def clog(s, an, sx, col=WOOD, k=1.0, turn=0.0):
    """A wooden shoe with a turned-up toe."""
    g, M = V(an[0], an[1], 0), rot(z=sx * turn)
    q = lambda x, y, z: g + M @ V(x, y, z) * k  # noqa: E731
    s.ell(q(0, 0.012, 0.052), V(0.05, 0.078, 0.052) * k, M, k=0.02, col=col)
    s.ell(q(0, -0.085, 0.046), V(0.054, 0.1, 0.045) * k, M, k=0.045, col=col)
    s.cone(q(0, -0.145, 0.045), q(sx * -0.004, -0.196, 0.068), 0.036 * k, 0.017 * k, k=0.03, col=col)
    s.cone(q(0, 0.005, 0.085), q(0, 0.0, 0.16), 0.041 * k, 0.06 * k, k=0.006, mode="-")
    s.box(q(0, -0.03, 0.0), V(0.09, 0.03, 0.011) * k, M, k=0.012, mode="-", round=0.004)


def clogs(name, legs, k=1.0, col=WOOD, turn=8, seed=3):
    s = Sdf()
    for side, sx in (("R", -1), ("L", 1)):
        clog(s, legs[side][2], sx, col, k, turn)
    s.box((0, 0, -0.06), (2, 2, 0.06), mode="-", k=0.003, round=0.001)

    def f(P, N, c):
        c = c * (0.55 + 0.7 * noise(P * V(1, 0.2, 1), 60, seed))[:, None]
        return mix(c, rgb("#241f19"), ss(0.09, 0.0, P[:, 2] + 0.08 * (fbm(P, 12, 3, seed) - 0.5)) * 0.8)
    return S.body(name, s, mat("wood"), 0.0066, 6000, f, uv=5)


def legwear(legs, r, hose, bands, lo=0.42, hi=0.97, turns=7):
    """Hose and the strips wound round the shins -> (hose field, strips field)."""
    a, b = Sdf(), Sdf()
    for side in "RL":
        hp, kn, an = (V(*p) for p in legs[side])
        a.chain([hp, lerp(hp, kn, 0.5) + V(0, -0.01, 0), kn], [r[0], r[0] * 0.92, r[1]], k=0.03, col=hose)
        a.chain([kn, lerp(kn, an, 0.4) + V(0, 0.015, 0), an], [r[1], r[1] * 0.96, r[2]], k=0.02, col=hose)
        wrap(b, lerp(kn, an, lo) + V(0, 0.008, 0), lerp(kn, an, hi), r[1] * 0.93, bands, turns, 0.3)
    a.disp(lambda P: np.sin(P[..., 2] * 95 + noise(P, 9, 1) * 9) * 0.004)
    return a, b


def sleeve(s, sh, el, wr, r, col, end=0.92, cuff=1.25, roll=None):
    """A wide sleeve with an open cuff; end = where on the forearm it stops."""
    sh, el, wr = V(*sh), V(*el), V(*wr)
    s.chain([sh, lerp(sh, el, 0.5) - V(0, 0, 0.008), el], [r[0], r[0] * 0.95, r[1]], k=0.03, col=col)
    e = lerp(el, wr, end)
    d = nrm(wr - el)
    s.chain([el, lerp(el, e, 0.55) - V(0, 0, 0.01), e], [r[1], r[2] * 1.04, r[2] * cuff], k=0.025, col=col)
    s.cone(e - d * 0.012, e + d * 0.09, r[2] * cuff * 0.8, r[2] * cuff * 0.98, k=0.006, mode="-")
    if roll is not None:
        for i in range(2):
            s.ell(e - d * (0.004 + 0.022 * i), (r[2] * cuff * 1.13, r[2] * cuff * 1.13, 0.0175), frame(d) @ rot(x=6 * (-1) ** i), k=0.004, col=roll)


def smock(o, top, hem, waist, n=9, amp=0.012, t=0.014, seed=0, torn=0.03, col=HOME, split=None):
    """Cloth over the field `o`: solid above the waist, hanging hollow below it, a ragged hem."""
    s = Sdf()
    wave = folds(n, amp, waist, hem + 0.05, seed)
    q = lambda P: o.eval(P) + wave(P)  # noqa: E731
    lo, hi = o.lo, o.hi
    s.fn(lambda P: np.maximum(q(P), -(q(P) + t * 2) * (P[..., 2] < waist) - 9 * (P[..., 2] >= waist)), lo, hi, k=0.004, col=col)
    s.clip(lambda P: P[..., 2] - top)
    s.clip(rag(hem, torn, 6, seed + 3))
    if split:
        s.clip(split)
    return s


class Form(Sdf):
    """A field that knows how far it reaches (for clothes made from it)."""
    @property
    def lo(self):
        return np.min([o[2] for o in self.ops if o[2] is not None], 0) - 0.05

    @property
    def hi(self):
        return np.max([o[3] for o in self.ops if o[3] is not None], 0) + 0.05


# ------------------------------------------------------------------ sacks for heads

class Head:
    """A place for a head: h = its middle, turned by M, k = its size."""

    def __init__(self, h, M=None, k=1.0):
        self.h, self.M, self.k = V(*h), rot() if M is None else M, k

    def at(self, x, y, z):
        return self.h + self.M @ (V(x, y, z) * self.k)

    def loc(self, P):
        return ((P - self.h) @ self.M) / self.k

    def r(self, *a):
        return V(*a) * self.k


# Those with hats: the head, and the hat on it (middle of the brim in the head's place, its own tilt, its radius).
HEADS = {"hexed_reaper": Head((0, -0.13, 1.85), rot(x=6, y=6, z=-6), 1.06), "hedge_witch": Head((0, -0.205, 1.195), rot(x=-11, y=-5, z=-4), 1.2), "witch_matron": Head((0, -0.115, 1.775), rot(x=-3, y=4, z=5), 1.15)}
HATS = {"hexed_reaper": ((0, 0.022, 0.088), rot(x=-27, y=-6), 0.33), "hedge_witch": ((0, 0.026, 0.097), rot(x=-23, y=5), 0.22), "witch_matron": ((0, 0.027, 0.096), rot(x=-22, y=-4), 0.28)}


def sack_head(H, col, seed=1, holes=((0.041, 0.016, 0.0225, 0.0185, 14), (-0.042, 0.013, 0.02, 0.0165, -16)), tears=0.0, corners=((0.142, 0.012, 0.098), (-0.112, 0.02, 0.17)), mark=None, patches=(), full=1.0, frill=0.13, light=1.2, neck=0.066, deep=0.02):
    """A sack pulled over a head and tied at the neck: what is under it can just be guessed: brow, nose, the cloth sucked in at the mouth."""
    s, at, r, k, M = Sdf(), H.at, H.r, H.k, H.M
    s.ell(at(0, 0.012, 0.022), r(0.104 * full, 0.118, 0.122), M, k=0.03 * k, col=col)
    s.ell(at(0, -0.012, -0.055), r(0.086 * full, 0.1, 0.078), M, k=0.05 * k, col=col)
    for x, y, z in corners:  # the corners of the sack
        s.cone(at(x * 0.45, y + 0.01, 0.105), at(x, y, z), 0.04 * k, 0.011 * k, k=0.035 * k, col=col, squash=(tuple(M @ V(0, 1, 0)), 0.42))
    a, b = corners[0], corners[1]
    s.chain([at(a[0] * 0.8, a[1], a[2] * 0.9), at(0, 0.01, 0.146), at(b[0] * 0.8, b[1], b[2] * 0.9)], [0.008 * k, 0.012 * k, 0.008 * k], k=0.02 * k, col=col * 0.85)
    s.cone(at(0.012, -0.094, 0.05), at(0.058, -0.075, 0.042), 0.014 * k, 0.012 * k, k=0.03 * k, col=col)
    s.cone(at(-0.012, -0.094, 0.05), at(-0.058, -0.075, 0.042), 0.014 * k, 0.012 * k, k=0.03 * k, col=col)
    s.chain([at(0, -0.1, 0.035), at(0.002, -0.122, -0.012), at(0, -0.108, -0.034)], [0.007 * k, 0.0085 * k, 0.005 * k], k=0.034 * k, col=col)
    s.ell(at(0.003, -0.118, -0.066), r(0.03, 0.016, 0.0125), M, k=0.022 * k, mode="-")
    s.ell(at(0, -0.088, -0.095), r(0.034, 0.024, 0.018), M, k=0.04 * k, col=col)
    # Tied: the neck of the sack and the frill below the cord.
    s.cone(at(0, 0.012, -0.1), at(0, 0.018, -0.15), 0.082 * k, neck * k, k=0.035 * k, col=col)
    s.cone(at(0, 0.018, -0.155), at(0, 0.022, -0.225), neck * 0.97 * k, frill * k, k=0.014 * k, col=col)

    def gather(P):
        q = H.loc(P)
        a = np.arctan2(q[..., 0], -q[..., 1])
        near = ss(0.07, 0.0, np.abs(q[..., 2] + 0.152)) + 0.75 * ss(-0.155, -0.2, q[..., 2])
        up = ss(0.09, 0.15, q[..., 2])
        return k * (np.sin(a * 15 + noise(P, 7, seed) * 5) * 0.0065 * near + np.sin(q[..., 0] * 170 + noise(P, 9, seed) * 6) * 0.0035 * up)
    s.disp(gather)
    s.disp(crumple(0.0085 * k, 15 / k, seed, (1, 1, 0.55)))
    pt = Patches([(at(*c), M @ V(*n), t, w * k, h * k, cc) for c, n, t, w, h, cc in patches])
    s.disp(pt.bump)
    H_ = []
    for x, z, w, h, t in holes:  # burnt through: ragged, a little hanging at the outer corner
        R_ = M @ rot(y=t)
        c = at(x, -0.115, z)
        s.fn(lambda P, c=c, R_=R_, w=w, h=h: ((np.sqrt((((P - c) @ R_)[..., 0] / (w * k)) ** 2 + (((P - c) @ R_)[..., 2] / (h * k)) ** 2) - 1) * h * k + 0.0075 * k * (noise(P, 60 / k, seed + 4) - 0.5) + 9 * (np.abs(((P - c) @ R_)[..., 1]) > 0.055 * k)) * 0.8,
             c - 0.07 * k, c + 0.07 * k, k=0.003, mode="-")
        H_.append((c, R_, w * k, h * k))

    def shred(P):  # torn lower edge of the frill
        q = H.loc(P)
        a = np.arctan2(q[..., 0], -q[..., 1])
        return (-0.205 + 0.018 * np.sin(a * 5 + seed) + 0.03 * (noise(np.stack([np.cos(a), np.sin(a), a * 0], -1).astype(np.float32), 6, seed) - 0.5) - q[..., 2]) * k
    s.clip(shred)
    base = homespun(pt, 0.0, seed, fade=lerp(np.array(col), rgb("#b5a98a"), 0.5))

    def f(P, N, c):
        q = H.loc(P)
        c = base(P, N, c)
        front = q[:, 1] < 0
        if mark:
            c = mark(q, c, front, P)
        seam = np.abs(q[:, 0] - 0.082 - 0.01 * np.sin(q[:, 2] * 30)) + (q[:, 1] > 0.05)
        c = mix(c, c * 0.35, ss(0.004, 0.001, seam) * 0.8)
        d = np.min([np.sqrt((((P - e) @ R_)[:, 0] / w) ** 2 + (((P - e) @ R_)[:, 2] / h) ** 2) + 9 * ~front for e, R_, w, h in H_], 0)
        n = noise(P, 45 / k, 3)
        c = mix(c, rgb("#3a281c"), ss(2.3, 1.3, d + (n - 0.5) * 0.9) * 0.75)   # scorched brown, then black
        c = mix(c, rgb("#0b0908"), ss(1.5, 1.08, d + (n - 0.5) * 0.35))
        if tears:  # soot ran down
            for e, R_, w, h in H_:
                p = H.loc(e)
                x = np.abs(q[:, 0] - p[0] - 0.004 * np.sin(q[:, 2] * 60))
                c = mix(c, rgb("#16110e"), front * ss(0.0105, 0.003, x + 0.008 * ss(p[2], p[2] - tears, q[:, 2])) * (q[:, 2] < p[2]) * ss(p[2] - tears * 1.1, p[2] - tears * 0.4, q[:, 2]) * 0.8)
        mouth = ss(1.5, 0.6, np.linalg.norm((q - V(0, -0.11, -0.069)) / V(0.036, 0.05, 0.022), axis=1))
        c = mix(c, rgb("#2e261e"), mouth * 0.6)  # damp where the breath was
        inside = (np.linalg.norm((q - V(0, 0.01, 0.0)) / V(0.09, 0.095, 0.105), axis=1) < 0.9) & front
        return mix(c, rgb("#050404"), inside * 0.96)
    ob = S.body("sack", s, mat("sackcloth"), 0.0056 * min(k, 1.25), 26000, f, uv=7, ao=0.7)
    cord = Sdf()
    for i, z in enumerate((-0.146, -0.16)):
        ropes(cord, [at(math.sin(a) * neck * 1.1, 0.018 - math.cos(a) * neck * 1.1, z + 0.004 * math.sin(a * 2 + i)) for a in np.linspace(0, math.tau, 13)], 0.0085 * k, ROPE, 80 / k)
    kn = at(0.03, 0.018 - neck * 1.16, -0.153)
    cord.ell(kn, 0.016 * k, k=0.006, col=ROPE)
    for dx, L in ((0.02, 0.1), (-0.012, 0.075)):
        ropes(cord, [kn, kn + V(dx, -0.03, -L * 0.45) * k, kn + V(dx * 1.6, -0.022, -L) * k], 0.0066 * k, ROPE, 90 / k)
    ey = []
    for (c, R_, w, h) in H_:
        for back, rad, much in ((0.0, 0.0145, 0.2), (-0.0055, 0.0106, 0.6)):  # an ember: a dim rim, a small bright heart before it
            ey.append((c + M @ V(-0.004 * np.sign(H.loc(c)[0]), deep + back, -0.005) * k, rad * k, CANDLE * light * much))
    e = S.eyes("eyes", ey, mat("glow"), 10)
    ob["dense"] = 1.5
    return [ob, S.body("sack_cord", cord, mat("cloth"), 0.0045 * min(k, 1.25), 5000, PF.dirt(0, 2), uv=7), e]


# ------------------------------------------------------------------ the farmer

FA_ARMS = {"R": ((-0.185, -0.05, 1.31), (-0.31, 0.045, 1.08), (-0.335, -0.19, 1.03)), "L": ((0.185, -0.05, 1.31), (0.285, 0.0, 1.05), (0.27, -0.17, 0.86))}
FA_LEGS = {"R": ((-0.095, 0.05, 0.86), (-0.125, -0.02, 0.475), (-0.135, 0.09, 0.1)), "L": ((0.095, 0.05, 0.86), (0.135, -0.1, 0.48), (0.14, -0.05, 0.1))}
FORK = nrm(V(-0.03, -0.09, 1.0))


def grip(arms, side="R", d=0.066):
    return PF.grip_of(arms, side, d)


def human_hands(arms, r_shaft, ax, back, f=0.0145, col=DEAD, left=((0.9, 0.1, 0.35), (0.1, 0.9, 0.55)), arc=(10, 118), d=0.066, side=-1, shut=None, wrap_=None):
    """Bare, bony hands; the right one closed round a shaft, the left hanging half open (or shut round something of radius `shut`)."""
    s = Sdf()
    for sd, sx in (("R", -1), ("L", 1)):
        e, w = V(*arms[sd][1]), V(*arms[sd][2])
        c = grip(arms, sd, d)
        s.chain([lerp(e, w, 0.45), lerp(e, w, 0.8), w, lerp(w, c, 0.35)], [f * 2.5, f * 2.05, f * 1.75, f * 1.8], k=0.012, col=col)
        if sd == "R":
            hand(s, c, ax, back, r_shaft, f, col, side=side)
        elif shut:
            hand(s, c, left[0], left[1], shut, f, col, side=1)
        else:
            hand(s, c, left[0], left[1], f * 2.3, f, col, side=-1, arc=arc)
    s.disp(lambda P: (fbm(P, 55, 3) - 0.5) * 0.004)

    def paint(P, N, c):
        n = fbm(P, 22, 4, 3)
        c = c * (0.6 + 0.75 * n)[:, None]
        c = mix(c, rgb("#5e4a48"), ss(0.55, 0.7, fbm(P, 30, 3, 8)) * 0.4)
        return mix(c, rgb("#2c261f"), ss(0.5, 0.68, fbm(P, 14, 4, 5)) * 0.6)
    return S.body("hands", s, mat("old_skin"), 0.0056, 14000, paint, uv=6, ao=0.75)


def grain(col=None, seed=2, wet=0.6):
    """Tool wood: dark grain, polished where hands were, black with rain."""
    def f(P, N, c):
        c = c * (0.55 + 0.75 * noise(P * V(1, 1, 0.12), 70, seed))[:, None]
        return mix(c, WOOD_D * 0.7, ss(0.45, 0.7, fbm(P, 6, 3, seed + 4)) * wet)
    return f


def pitchfork(g, ax, down, up):
    """Ash shaft, an iron socket, three long tines, one bent."""
    q = lambda u, x=0.0, y=0.0: g + ax * u + V(x, y, 0)  # noqa: E731
    sh = Sdf().chain([q(-down), q(-down * 0.5, 0.007), q(0), q(up * 0.5, -0.009), q(up)], [0.0165, 0.0165, 0.0155, 0.0165, 0.0175], k=0.006, col=WOOD)
    sh.ell(q(up * 0.42, -0.008), (0.021, 0.021, 0.016), k=0.012, col=WOOD)
    sd = nrm(np.cross(ax, V(0, -1, 0)))
    fw = nrm(np.cross(sd, ax))
    ir = [([q(up - 0.1), q(up - 0.02), q(up + 0.03)], [0.0215, 0.023, 0.016], IRON * 0.8, IRON)]
    b = q(up + 0.015)
    for x, L, lean in ((-0.088, 0.33, 0.0), (0.0, 0.35, 0.0), (0.09, 0.3, 0.05)):
        ir.append(([b, b + sd * x * 0.75 + ax * 0.03, b + sd * x + ax * 0.1 - fw * 0.012, b + sd * (x * 1.05 + lean * 0.4) + ax * L * 0.7 - fw * 0.0, b + sd * (x * 1.0 + lean) + ax * L + fw * 0.03], [0.0115, 0.0125, 0.011, 0.009, 0.0012], IRON * 0.7, IRON * 1.5))
    tie = Sdf()
    wrap(tie, q(up - 0.17), q(up - 0.09), 0.022, HOME, 5)
    for x, L in ((0.02, 0.13), (-0.018, 0.09)):
        tie.chain([q(up - 0.15, x), q(up - 0.15 - L * 0.5, x * 2.2, -0.012), q(up - 0.15 - L, x * 1.7, 0.004)], [0.008, 0.014, 0.005], k=0.004, squash=((0.2, 1, 0), 0.35), col=HOME)
    it = S.spikes("fork_iron", ir, mat("iron"), 7, 4)
    recolour(it, lambda P, c: mix(c * (0.6 + 0.8 * fbm(P, 22, 3))[:, None], rgb("#5b3d2b"), ss(0.42, 0.6, fbm(P, 16, 4, 3)) * 0.75))
    return [S.body("fork", sh, mat("wood"), 0.0058, 4500, grain(), uv=5), it, S.body("fork_tie", tie, mat("cloth"), 0.0052, 1800, cloth(0, 3), uv=6)]


def hexed_farmer():
    rng = np.random.default_rng(301)
    H = Head((0, -0.215, 1.475), rot(x=17, z=5), 1.13)
    # The smock: gathered yoke, wide body, hanging to the knees.
    o = Form()
    o.chain([(0, -0.1, 1.37), (0, -0.045, 1.27), (0, 0.03, 1.1), (0, 0.07, 0.92), (0, 0.055, 0.74), (0, 0.04, 0.5)], [0.12, 0.175, 0.178, 0.172, 0.222, 0.275], k=0.05, squash=((0, 1, 0), 0.84))
    o.ell((0.14, -0.05, 1.31), (0.105, 0.1, 0.088), k=0.07, sym=True)
    o.ell((0, 0.075, 1.25), (0.15, 0.11, 0.13), k=0.07)  # the bent back
    o.chain([(math.sin(a) * 0.165, 0.055 - math.cos(a) * 0.14, 0.985) for a in np.linspace(0, math.tau, 13)], [0.034] * 13, n=1, k=0.05)  # bloused over the cord
    pt = Patches([((0.11, -0.15, 0.78), (0.35, -1, 0.05), 6, 0.062, 0.07, SLATE), ((-0.13, -0.16, 1.03), (-0.4, -1, 0), -9, 0.05, 0.045, SACK), ((-0.02, 0.2, 1.1), (0, 1, 0.2), 5, 0.08, 0.075, SACK * 0.85), ((-0.15, 0.16, 0.72), (-0.5, 1, 0), -12, 0.055, 0.07, BLOOD * 0.9),
                  ((0.29, 0.0, 1.06), (1, 0.6, 0.1), 10, 0.04, 0.045, SLATE), ((0.15, 0.03, 1.38), (0.3, 0.2, 1), 20, 0.045, 0.05, SACK), ((-0.2, -0.1, 0.64), (-1, -1, 0), 4, 0.05, 0.04, MAUVE)])
    s = smock(o, 1.42, 0.55, 0.93, 11, 0.021, 0.011, 4, 0.045, HOME)
    s.disp(crumple(0.015, 8, 4, (1, 1, 0.45)))
    s.disp(lambda P: 0.0035 * np.sin(C.angle(P, (0, 0)) * 52) * ss(1.17, 1.24, P[..., 2]) * ss(1.36, 1.3, P[..., 2]) * (P[..., 1] < 0.05) * (np.abs(P[..., 0]) < 0.12))  # the smocking on the breast
    s.disp(pt.bump)
    lin = homespun(pt, 0.5, 4, hem=0.56)
    parts = [tidy(S.body("smock", s, mat("cloth"), 0.0088, 26000, lin, uv=4))]
    sl = Sdf()
    for a in "RL":
        sleeve(sl, *FA_ARMS[a], (0.088, 0.066, 0.052), HOME, 0.8 if a == "R" else 0.9, 1.2, HOME_D if a == "R" else None)
    sl.disp(crumple(0.009, 12, 6, (1, 1, 0.8)))
    sl.disp(pt.bump)
    parts.append(S.body("sleeves", sl, mat("cloth"), 0.0076, 9000, homespun(pt, 0, 4), uv=5))
    parts += sack_head(H, SACK, 5, patches=[((-0.075, -0.07, 0.085), (-0.7, -0.6, 0.5), 15, 0.03, 0.026, HOME_D)])
    # Hose, leg wraps, clogs.
    hose, bands = legwear(FA_LEGS, (0.088, 0.066, 0.046), HOME_D * 0.8, rgb("#8a7f69"))
    parts += [S.body("hose", hose, mat("cloth"), 0.009, 5000, homespun(NONE, 0.5, 7, fade=HOME_D), uv=5), S.body("bands", bands, mat("cloth"), 0.0062, 8000, homespun(NONE, 0.35, 8, fade=HOME_L), uv=6), clogs("clogs", FA_LEGS, 1.06)]
    # A cord for a belt, the sower's bag at the hip, a small sickle-shaped iron he forgot there.
    be, bg = Sdf(), Sdf()
    fld = lambda z, d, y=0.03: S.hit(o, (0, y, z), d, 0.5)  # noqa: E731
    for i in range(2):
        ropes(be, [fld(0.945 + 0.02 * i - 0.018 * math.cos(a), V(math.sin(a), -math.cos(a), 0)) + V(math.sin(a), -math.cos(a), 0) * 0.008 for a in np.linspace(0, math.tau, 17)], 0.0105, ROPE, 60)
    kn = fld(0.94, V(-0.25, -1, 0)) + V(0, -0.016, 0)
    be.ell(kn, 0.019, k=0.006, col=ROPE)
    for dx, L in ((-0.02, 0.2), (0.022, 0.15)):
        ropes(be, [kn, kn + V(dx, -0.02, -L * 0.5), kn + V(dx * 1.4, -0.028, -L)], 0.0085, ROPE, 70)
    sdf_o = Form()
    sdf_o.ops += o.ops
    band(bg, o, (0.62, 0.08, 0.72), float(V(0.12, -0.15, 1.2) @ nrm(V(0.62, 0.08, 0.72))), 0.017, 0.012, (-0.3, -0.35, 0.9), (0.3, 0.35, 1.5), SACK_D)
    b = V(0.235, 0.02, 0.8)
    bg.ell(b, (0.062, 0.1, 0.105), rot(z=-8), k=0.02, col=SACK * 0.8)
    bg.ell(b + V(0, 0, 0.09), (0.056, 0.085, 0.035), k=0.02, col=SACK * 0.75)
    bg.ell(b + V(0, 0, 0.125), (0.04, 0.066, 0.03), k=0.008, mode="-")
    bg.disp(crumple(0.007, 18, 2))
    parts += [S.body("belt", be, mat("cloth"), 0.0062, 6000, PF.dirt(0, 2), uv=6), S.body("bag", bg, mat("sackcloth"), 0.0072, 6000, homespun(Patches([(b + V(0.06, -0.02, -0.02), (1, -0.2, 0), 8, 0.032, 0.035, MOSSY)]), 0, 9), uv=5)]
    g = grip(FA_ARMS)
    parts.append(human_hands(FA_ARMS, 0.0165, FORK, (0.15, 1, 0.1)))
    parts += pitchfork(g, FORK, 0.98, 0.58)
    # Barley that has grown in the bag's mouth and straw at the neck: green, it never ripened.
    it = []
    straw(it, b + V(0, 0, 0.1), (0.35, -0.1, 1), 16, 0.15, 0.6, rng, 0.01)
    straw(it, H.at(0.03, -0.06, -0.19), (0.3, -1, -0.6), 9, 0.08, 0.9, rng, 0.009)
    straw(it, H.at(-0.04, 0.09, -0.19), (-0.3, 1, -0.3), 9, 0.09, 0.9, rng, 0.009)
    parts.append(locks("straw", it, m="leaf"))
    want(parts, smock=4300, sleeves=1300, sack=2600, sack_cord=420, hose=700, bands=900, clogs=900, belt=600, bag=700, hands=1900, fork=300, fork_iron=300, fork_tie=160)
    return parts


# ------------------------------------------------------------------ hats

def felt_hat(H, c, tilt, R, crown, col, seed, bite=(), droop=0.07, front=0.045, t=0.0075, wave=0.022, dent=0.03, oval=1.04):
    """A wide hat in the head's place H: c = middle of the brim there, tilt = its own turn. crown = [(x, y, z, radius)] from the brim up."""
    s, k = Sdf(), H.k
    M = H.M @ tilt
    o = H.at(*c)
    loc = lambda P: ((P - o) @ M) / k  # noqa: E731
    pt = lambda x, y, z: o + M @ (V(x, y, z) * k)  # noqa: E731

    def height(x, y, r, th):
        u = r / R
        return -droop * u ** 2 + front * ss(0.25, 1.0, u) * ss(0.0, -1.0, y / np.maximum(r, 1e-4)) + wave * u ** 1.5 * (np.sin(2 * th + seed) + 0.6 * np.sin(3 * th + seed * 2.1) + 0.3 * np.sin(7 * th + seed))

    def brim(P):
        q = loc(P)
        x, y = q[..., 0], q[..., 1]
        r, th = np.hypot(x, y / oval), np.arctan2(x, -y)
        e = r - R * (1 + 0.03 * np.sin(3 * th + seed) + 0.05 * (noise(np.stack([np.cos(th), np.sin(th), th * 0], -1).astype(np.float32), 5, seed) - 0.5))
        for a, w, d in bite:
            e = np.maximum(e, d * R - np.hypot(np.abs(np.angle(np.exp(1j * (th - math.radians(a))))) * r * (0.5 * R / w), R - r) - 0.01 * noise(P, 50, 2))
        return np.maximum(e, np.abs(q[..., 2] - height(x, y, r, th)) - t * lerp(1.3, 0.85, np.clip(r / R, 0, 1))) * 0.75 * k
    b = R * 1.25 * k
    s.fn(brim, o - b, o + b, k=0.004, col=col)
    cr = S.spline(crown, 5)
    for a, b_ in zip(cr[:-1], cr[1:]):
        s.cone(pt(*a[:3]), pt(*b_[:3]), float(a[3]) * k, float(b_[3]) * k, k=0.022 * k, col=col)
    if dent:
        top = crown[-1]
        s.ell(pt(top[0] + 0.02, top[1], top[2] + top[3] * 1.25), V(top[3] * 1.1, top[3] * 0.8, dent * 1.35) * k, M, k=0.03 * k, mode="-")
    s.disp(crumple(0.009 * k, 11 / k, seed))
    return s, pt, height


def felt(col2, seed=0, z=0.0, moss=0.0):
    def f(P, N, c):
        n = fbm(P, 9, 4, seed)
        c = c * (0.5 + 0.95 * n)[:, None]
        c = mix(c, np.asarray(col2), ss(0.5, 0.7, fbm(P, 6, 4, seed + 3)) * 0.5)
        c = mix(c, rgb("#8d8877"), ss(0.55, 0.9, N[:, 2]) * ss(0.45, 0.65, fbm(P, 16, 3, seed + 7)) * 0.35)  # rain-bleached on top
        return mix(c, rgb("#48553a"), ss(0.3, 0.9, N[:, 2]) * ss(0.52, 0.64, fbm(P, 12, 4, seed + 11)) * moss)
    return f


# ------------------------------------------------------------------ the reaper

RE_ARMS = {"R": ((-0.195, -0.03, 1.655), (-0.36, 0.07, 1.36), (-0.39, -0.2, 1.25)), "L": ((0.195, -0.03, 1.655), (0.32, 0.05, 1.32), (0.33, -0.13, 1.03))}
RE_LEGS = {"R": ((-0.085, 0.03, 1.08), (-0.115, 0.0, 0.6), (-0.125, 0.11, 0.11)), "L": ((0.085, 0.03, 1.08), (0.135, -0.1, 0.6), (0.145, -0.06, 0.11))}
SNATH = nrm(V(0.02, -0.03, 1.0))


def scythe(g, ax, down=1.22, up=1.3):
    q = lambda u, x=0.0, y=0.0: g + ax * u + V(x, y, 0)  # noqa: E731
    s = Sdf()
    s.chain([q(-down, 0.03, 0.05), q(-down * 0.6, 0.0, 0.035), q(-0.25, 0.0, 0.0), q(0), q(0.3, 0.0, -0.004), q(up * 0.62, -0.015, 0.035), q(up, 0.0, 0.0)], [0.0165, 0.0175, 0.0165, 0.0155, 0.017, 0.0185, 0.021], k=0.006, col=WOOD * 0.8)
    for u, d in ((0.42, V(-0.35, -1, 0.1)), (-0.42, V(-0.2, -1, 0.1))):  # the two grips
        d = nrm(d)
        s.cone(q(u), q(u) + d * 0.11, 0.013, 0.0125, k=0.008, col=WOOD * 0.8)
        s.ell(q(u) + d * 0.125, 0.0175, k=0.008, col=WOOD * 0.7)
        s.ell(q(u), (0.024, 0.024, 0.022), k=0.008, col=WOOD * 0.7)
    d = nrm(V(0.9, -0.42, 0.0))
    b = q(up - 0.03)
    z = V(0, 0, 1)
    n = nrm(np.cross(d, z))
    back = [(0.0, 0.015), (0.18, 0.085), (0.42, 0.075), (0.66, -0.01), (0.86, -0.16), (0.96, -0.29)]
    edge = [(0.02, -0.075), (0.2, -0.015), (0.42, -0.015), (0.62, -0.075), (0.82, -0.2), (0.958, -0.294)]
    bl = steel("scythe_blade", [b + d * x + z * y for x, y in back], [b + d * x + z * y for x, y in edge], n, 0.0065, rgb("#3f4040"), rgb("#8f9490"), seed=7, chips=0.12)
    recolour(bl, lambda P, c: mix(c, rgb("#55392a"), ss(0.45, 0.62, fbm(P, 13, 4, 3)) * 0.65))
    ir = Sdf()
    ir.cone(q(up - 0.13), q(up + 0.01), 0.026, 0.027, k=0.004, col=IRON)
    ir.chain([b + d * 0.09 + z * 0.02, b + d * 0.02, b - d * 0.012 - z * 0.06], [0.014, 0.017, 0.012], k=0.01, col=IRON)
    tie = Sdf()
    wrap(tie, q(-0.13), q(-0.07), 0.02, HOME_D, 4)
    wrap(tie, q(up - 0.24), q(up - 0.14), 0.0235, ROPE, 7)
    return [S.body("scythe", s, mat("wood"), 0.006, 6000, grain(None, 5, 0.75), uv=5), bl, S.body("scythe_iron", ir, mat("iron"), 0.0056, 2200, rusted, uv=6), S.body("scythe_tie", tie, mat("cloth"), 0.0055, 1800, PF.dirt(0, 4), uv=6)]


def hexed_reaper():
    rng = np.random.default_rng(303)
    H = HEADS["hexed_reaper"]
    COAT = rgb("#4d4c44")
    o = Form()
    o.chain([(0, -0.05, 1.73), (0, -0.025, 1.62), (0, 0.02, 1.42), (0, 0.035, 1.17), (0, 0.04, 0.92), (0, 0.06, 0.4)], [0.1, 0.158, 0.142, 0.128, 0.175, 0.255], k=0.05, squash=((0, 1, 0), 0.84))
    o.ell((0.155, -0.03, 1.655), (0.08, 0.085, 0.07), k=0.06, sym=True)
    o.ell((0, 0.06, 1.6), (0.13, 0.09, 0.1), k=0.06)
    pt = Patches([((0.13, -0.14, 0.83), (0.4, -1, 0), 7, 0.055, 0.075, SACK * 0.8), ((-0.13, 0.17, 0.95), (-0.3, 1, 0), -8, 0.07, 0.08, SLATE * 0.9), ((-0.18, -0.1, 0.62), (-1, -0.7, 0), 5, 0.05, 0.06, HOME), ((0.32, 0.03, 1.36), (1, -0.3, 0.3), 12, 0.04, 0.05, BLOOD * 0.8),
                  ((0.12, 0.2, 0.68), (0.5, 1, 0), 10, 0.05, 0.05, HOME_L * 0.8)])
    open_ = lambda P: np.where((P[..., 1] < 0.0) & (P[..., 2] < 1.12), 0.012 + 0.13 * np.clip(1.12 - P[..., 2], 0, 1) - np.abs(P[..., 0] - 0.01), -0.05)  # noqa: E731
    s = smock(o, 1.74, 0.42, 1.12, 9, 0.019, 0.011, 8, 0.1, COAT, open_)
    s.disp(crumple(0.013, 8, 8, (1, 1, 0.4)))
    s.disp(pt.bump)
    parts = [tidy(S.body("coat", s, mat("cloth"), 0.0088, 26000, homespun(pt, 0.3, 8, fade=rgb("#6d6b5d"), hem=0.42), uv=4))]
    # A cape of sacking over the shoulders, roped across the breast.
    ca = Form()
    ca.chain([(0, -0.055, 1.755), (0, -0.03, 1.66), (0, 0.0, 1.5), (0, 0.01, 1.32)], [0.105, 0.172, 0.215, 0.24], k=0.05, squash=((0, 1, 0), 0.88))
    ca.ell((0.165, -0.03, 1.655), (0.1, 0.1, 0.083), k=0.07, sym=True)
    ca.ell((0, 0.07, 1.6), (0.14, 0.1, 0.11), k=0.06)
    cp = Patches([((0.12, 0.13, 1.6), (0.4, 1, 0.5), 15, 0.05, 0.06, HOME_D), ((-0.15, -0.12, 1.55), (-0.6, -1, 0.4), -10, 0.045, 0.045, MOSSY)])
    c = smock(ca, 1.765, 1.42, 1.67, 10, 0.02, 0.01, 12, 0.075, SACK * 0.85)
    c.disp(crumple(0.012, 9, 3, (1, 1, 0.5)))
    c.disp(cp.bump)
    parts.append(tidy(S.body("cape", c, mat("sackcloth"), 0.0082, 14000, homespun(cp, 0, 12, fade=SACK), uv=5)))
    sl = Sdf()
    for a in "RL":
        sleeve(sl, *RE_ARMS[a], (0.074, 0.055, 0.046), COAT, 0.9 if a == "R" else 0.86, 1.3)
    sl.disp(crumple(0.008, 12, 6, (1, 1, 0.8)))
    sl.disp(pt.bump)
    parts.append(S.body("sleeves", sl, mat("cloth"), 0.0072, 9000, homespun(pt, 0, 8, fade=rgb("#6d6b5d")), uv=5))
    parts += sack_head(H, SACK * 1.35, 11, holes=((0.04, 0.012, 0.018, 0.021, 20), (-0.041, 0.016, 0.0195, 0.0165, -12)), tears=0.085, corners=((0.07, 0.03, 0.12), (-0.07, 0.03, 0.12)), frill=0.12, light=1.25)
    hat, hp, hh = felt_hat(H, *HATS["hexed_reaper"], [(0, 0.005, -0.004, 0.115), (0.002, 0.008, 0.045, 0.108), (0.012, 0.022, 0.085, 0.082), (0.02, 0.03, 0.1, 0.055)], rgb("#4a463c"), 2.0, dent=0, bite=((62, 0.1, 0.2), (-160, 0.16, 0.13)), droop=0.075, front=0.1)
    parts.append(S.body("hat", hat, mat("cloth"), 0.0076, 14000, felt(rgb("#2a2723"), 4, moss=0.45), uv=4))
    hb = Sdf()
    ropes(hb, [hp(math.sin(a) * 0.121, 0.007 - math.cos(a) * 0.121, 0.028 + 0.006 * math.sin(a * 2)) for a in np.linspace(0, math.tau, 17)], 0.0095, ROPE, 70)
    # Legs: thin poles in rags.
    hose, bands = legwear(RE_LEGS, (0.075, 0.055, 0.041), rgb("#3e3a33"), HOME * 0.9, 0.2, 0.96, 9)
    parts += [S.body("hose", hose, mat("cloth"), 0.009, 5000, homespun(NONE, 0.5, 7, fade=HOME_D), uv=5), S.body("bands", bands, mat("cloth"), 0.0064, 9000, homespun(NONE, 0.35, 8), uv=6), clogs("clogs", RE_LEGS, 1.08, WOOD * 0.75)]
    fld = lambda z, a, f=o: S.hit(f, (0, 0.03, z), V(math.sin(a), -math.cos(a), 0), 0.5) + V(math.sin(a), -math.cos(a), 0) * 0.009  # noqa: E731
    for z, t in ((1.2, 0.02), (1.165, -0.015), (1.13, 0.012)):
        ropes(hb if False else hb, [fld(z + t * math.sin(a + z * 9), a) for a in np.linspace(0, math.tau, 17)], 0.0105, ROPE * (0.8 + z * 0.1), 60)
    kn = fld(1.16, -0.35) + V(0, -0.012, 0)
    hb.ell(kn, 0.02, k=0.006, col=ROPE)
    for dx, L in ((-0.03, 0.26), (0.015, 0.2)):
        ropes(hb, [kn, kn + V(dx, -0.03, -L * 0.5), kn + V(dx * 1.4, -0.04, -L)], 0.0085, ROPE, 70)
    parts.append(S.body("cords", hb, mat("cloth"), 0.0062, 9000, PF.dirt(0, 2), uv=6))
    parts.append(human_hands(RE_ARMS, 0.0165, SNATH, (0.15, 1, 0.1), 0.0155, rgb("#4a4034"), left=((0.7, 0.25, 0.45), (0.15, 0.9, 0.5)), arc=(8, 96)))
    g = grip(RE_ARMS)
    parts += scythe(g, SNATH)
    it = []
    ring_straw(it, V(0, -0.055, 1.755), (0, -0.05, -1), (0.125, 0.118), 58, 0.15, 1.5, rng, 0.0085, 0.35)
    ring_straw(it, V(0, -0.05, 1.775), (0, -0.05, -1), (0.112, 0.105), 44, 0.1, 2.6, rng, 0.0075, 0.3)       # out of the collar
    ring_straw(it, H.at(0, 0.01, -0.165), H.M @ V(0, 0, -0.3), 0.085, 18, 0.1, 2.5, rng, 0.0105, 0.4)
    for sx in (-1, 1):  # under the hat, like hair, at the sides and behind
        for a_ in np.linspace(0.45, math.pi, 9):
            straw(it, H.at(sx * math.sin(a_) * 0.116, 0.02 - math.cos(a_) * 0.122, 0.05), H.M @ V(sx * math.sin(a_) * 0.5, -math.cos(a_) * 0.5, -1), 2, 0.13, 0.4, rng, 0.011)
    for a, e_ in (("R", 0.92), ("L", 0.9)):
        _, el, wr = (V(*p) for p in RE_ARMS[a])
        ring_straw(it, lerp(el, wr, e_), wr - el, 0.042, 46, 0.18, 0.75, rng, 0.0085, 0.6)
    for x, z, m in ((0.03, 1.1, 14), (-0.03, 1.02, 10)):
        straw(it, fld(z, x * 8) - V(0, -0.03, 0), (x * 5, -1, -0.7), m * 2, 0.2, 0.8, rng, 0.0085, 0.8)
    straw(it, V(0.24, -0.05, 1.63), (1, -0.3, 0.25), 18, 0.13, 0.9, rng, 0.0085)
    straw(it, V(-0.22, 0.05, 1.68), (-0.8, 0.5, 0.7), 16, 0.12, 0.9, rng, 0.0085)
    parts.append(locks("straw", it, m="leaf"))
    want(parts, coat=3900, cape=2100, sleeves=1200, sack=2100, sack_cord=350, hat=1700, hose=600, bands=900, clogs=800, cords=1000, hands=1700, scythe=500, scythe_blade=200, scythe_iron=220, scythe_tie=200)
    return parts


# ------------------------------------------------------------------ the miller

MI_ARMS = {"R": ((-0.4, -0.02, 1.76), (-0.65, 0.09, 1.43), (-0.7, -0.19, 1.24)), "L": ((0.4, -0.02, 1.76), (0.64, 0.05, 1.41), (0.66, -0.17, 1.12))}
MI_LEGS = {"R": ((-0.17, 0.05, 0.98), (-0.23, -0.05, 0.54), (-0.25, 0.09, 0.13)), "L": ((0.17, 0.05, 0.98), (0.25, -0.15, 0.55), (0.27, -0.08, 0.13))}
FLOUR = rgb("#a59f90")
STONE_R, STONE_Z = 0.29, 0.72  # radius; how far its middle hangs below the fist


def floury(base, seed=0, much=0.8):
    """Flour lies on everything that looks up and in every crease; damp has caked it."""
    def f(P, N, c):
        c = base(P, N, c)
        n = fbm(P, 8, 4, seed + 21)
        m = ss(0.42, 0.62, n + 0.22 * N[:, 2] - 0.12 * N[:, 1])
        return mix(c, FLOUR * (0.75 + 0.5 * noise(P, 40, 3))[:, None], m * much)
    return f


def millstone(g):
    """The runner of his own mill, hung on a rope through its eye."""
    c = g - V(0, 0, STONE_Z)
    s = Sdf()

    def disc(P):
        q = P - c
        r, a = np.hypot(q[..., 0], q[..., 2]), np.arctan2(q[..., 0], q[..., 2])
        rim = r - STONE_R - 0.006 * np.sin(a * 5) - 0.02 * (noise(P, 13, 5) - 0.5)
        gone = 0.075 - np.hypot(q[..., 0] + 0.24, q[..., 2] + 0.2) + 0.03 * (noise(P, 30, 2) - 0.5)  # a corner has broken off
        w = np.mod(a, math.pi / 4) - math.pi / 8
        fur = np.full(r.shape, 9.0)
        for k in range(3):  # the furrows that ground the corn
            fur = np.minimum(fur, np.abs(r * np.sin(w + 0.35) - 0.03 - k * 0.055 * 1.0) + 0.3 * np.maximum(0.075 - r, 0) + 0.5 * np.maximum(r - STONE_R + 0.02, 0) + 9 * (r * np.sin(w + 0.35) < 0))
        d = np.maximum(np.abs(q[..., 1]) - 0.062 + 0.011 * ss(0.012, 0.004, fur), rim)
        return np.maximum(np.maximum(d, gone), 0.045 - r) * 0.85
    s.fn(disc, c - 0.36, c + 0.36, k=0.002, col=rgb("#77766e"))
    s.disp(lambda P: (fbm(P, 26, 3, 4) - 0.5) * 0.009)

    def paint(P, N, col):
        n = fbm(P, 14, 4, 3)
        col = col * (0.45 + 1.0 * n)[:, None]
        col = mix(col, FLOUR, ss(0.5, 0.62, fbm(P, 9, 4, 8)) * 0.5)
        col = mix(col, rgb("#4b5a3c"), ss(0.55, 0.66, fbm(P, 7, 4, 15)) * 0.6)
        return mix(col, rgb("#2b2824"), ss(0.012, 0.0, np.abs(fbm(P, 8, 3, 9) - 0.5)) * 0.6)
    ro = Sdf()
    ropes(ro, [g - V(0, 0, 0.0), g - V(0.004, 0, 0.17), g - V(0, 0, STONE_Z - STONE_R - 0.09)], 0.021, ROPE, 26)
    k = g - V(0, 0, STONE_Z - STONE_R - 0.08)
    ro.ell(k, (0.042, 0.042, 0.036), k=0.01, col=ROPE)
    lo = Sdf()
    for sy in (-1, 1):
        ropes(lo, [k, c + V(0, sy * 0.085, STONE_R * 0.75), c + V(0, sy * 0.08, STONE_R * 0.3), c + V(0, 0, 0.012)], 0.018, ROPE, 30)
    return [S.body("millstone", s, mat("stone"), 0.0095, 14000, paint, uv=3), S.body("rope", ro, mat("cloth"), 0.0072, 3500, PF.dirt(0, 5), uv=5), S.body("stone_loop", lo, mat("cloth"), 0.0072, 3000, PF.dirt(0, 5), uv=5)]


def hexed_miller():
    rng = np.random.default_rng(307)
    H = Head((0, -0.27, 1.99), rot(x=14, z=6), 1.52)
    SHIRT, TROUS = rgb("#7a7364"), rgb("#4d4539")
    o = Form()
    o.ell((0, -0.07, 1.26), (0.395, 0.37, 0.33), k=0.1)
    o.ell((0, 0.02, 1.6), (0.385, 0.29, 0.26), k=0.14)
    o.ell((0.36, -0.01, 1.77), (0.15, 0.16, 0.135), k=0.1, sym=True)
    o.ell((0, 0.1, 1.76), (0.28, 0.2, 0.17), k=0.12)
    o.ell((0.17, -0.18, 1.6), (0.16, 0.13, 0.12), k=0.08, sym=True)
    o.cone((0, -0.02, 1.02), (0, 0.0, 0.84), 0.33, 0.355, k=0.12)
    pt = Patches([((-0.27, 0.22, 1.5), (-0.6, 1, 0), 12, 0.09, 0.1, SLATE), ((0.2, 0.33, 1.3), (0.3, 1, 0), -6, 0.1, 0.085, SACK * 0.8)])
    s = smock(o, 1.95, 0.8, 1.0, 13, 0.022, 0.013, 5, 0.03, SHIRT)
    s.disp(lambda P, f=crumple(0.02, 5, 4, (1, 1, 0.6)): f(P) * (1 - 0.7 * (P[..., 1] < -0.15) * (np.abs(P[..., 0]) < 0.3)))
    s.disp(pt.bump)
    parts = [tidy(S.body("shirt", s, mat("cloth"), 0.0125, 24000, floury(homespun(pt, 0, 4, fade=HOME_L), 1, 0.65), uv=3))]
    sl = Sdf()
    for a in "RL":
        sleeve(sl, *MI_ARMS[a], (0.158, 0.118, 0.1), SHIRT, 0.12, 1.12, SHIRT * 0.95)
    sl.disp(crumple(0.014, 8, 6))
    parts.append(S.body("sleeves", sl, mat("cloth"), 0.0105, 8000, floury(homespun(NONE, 0, 4, fade=HOME_L), 2, 0.6), uv=4))
    # Forearms like posts, fists white with flour.
    ar = Sdf()
    f = 0.0285
    for a, sx in (("R", -1), ("L", 1)):
        _, e, w = (V(*p) for p in MI_ARMS[a])
        c = grip(MI_ARMS, a, 0.115)
        ar.chain([e, lerp(e, w, 0.4), w, lerp(w, c, 0.4)], [0.088, 0.093, 0.062, 0.062], k=0.03, col=DEAD)
        hand(ar, c, (1, 0.05, 0.0) if sx < 0 else (0.85, 0.25, 0.35), (0.1, 0.5, 1) if sx < 0 else (0.1, 0.9, 0.55), 0.024 if sx < 0 else 0.06, f, DEAD, side=-1, arc=(25, 215) if sx < 0 else (10, 122))
    ar.disp(lambda P: (fbm(P, 24, 3) - 0.5) * 0.009)

    def skin(P, N, c):
        c = c * (0.6 + 0.7 * fbm(P, 14, 4, 3))[:, None]
        c = mix(c, rgb("#66504c"), ss(0.55, 0.7, fbm(P, 18, 3, 8)) * 0.4)
        return mix(c, rgb("#5a6068"), ss(0.02, 0.0, np.abs(fbm(P, 9, 2, 5) - 0.5)) * 0.4)
    parts.append(S.body("hands", ar, mat("old_skin"), 0.0095, 14000, floury(skin, 3, 0.42), uv=4, ao=0.75))
    mill = rgb("#4d6070")

    def mark(q, c, front, P):
        """The mark of the mill, printed on the sack: four sails in a ring, nearly washed out."""
        x, z = q[:, 0] - 0.004, q[:, 2] - 0.085
        r, a = np.hypot(x, z), np.arctan2(x, z)
        sail = np.abs(np.mod(a + 0.35, math.pi / 2) - math.pi / 4)
        m = np.maximum(ss(0.0035, 0.002, np.abs(r - 0.043)), (sail * r < 0.0065) * (r < 0.036) * (r > 0.006))
        return mix(c, mill, m * front * ss(0.3, 0.55, fbm(P, 20, 3, 2)) * 0.85)
    parts += sack_head(H, rgb("#a39b87"), 17, holes=((0.037, 0.0, 0.0165, 0.0145, 16), (-0.04, 0.003, 0.0185, 0.0135, -14)), corners=((0.095, 0.01, 0.165), (-0.152, 0.02, 0.055)), mark=mark, full=1.12, frill=0.135, neck=0.08, light=1.25, deep=0.019)
    # The apron: bib, broad skirt, pocket; strings round the neck and the waist.
    ap = Sdf()
    a0 = Form()
    a0.ops += o.ops
    a0.cone((0, -0.06, 1.1), (0, -0.09, 0.45), 0.36, 0.4, k=0.1)
    wav = folds(9, 0.026, 1.12, 0.6, 9)
    pkt = lambda P: np.maximum(np.abs(P[..., 0] - 0.1) - 0.1, np.abs(P[..., 2] - 0.93) - 0.085)  # noqa: E731
    w_ = lambda P: np.interp(P[..., 2], [0.4, 0.95, 1.15, 1.35, 1.7], [0.31, 0.33, 0.3, 0.2, 0.17])  # noqa: E731
    ap.fn(lambda P: np.maximum(np.maximum(np.abs(a0.eval(P) + wav(P) - 0.045 - 0.008 * ss(0.004, -0.004, pkt(P))) - 0.0155, np.abs(P[..., 0]) - w_(P) - 0.006 * np.sin(P[..., 2] * 25)), np.maximum(P[..., 2] - 1.69 + 0.25 * P[..., 0] ** 2, P[..., 1] - 0.05)) * 0.85,
          (-0.45, -0.6, 0.35), (0.45, 0.1, 1.75), k=0.004, col=rgb("#8f8876"))
    ap.clip(rag(0.47, 0.04, 6, 4))
    ap.disp(crumple(0.014, 6, 9, (1, 1, 0.5)))
    app = Patches([((-0.14, -0.45, 0.8), (-0.3, -1, 0), 8, 0.075, 0.085, SACK * 0.8), ((0.08, -0.45, 1.33), (0.1, -1, 0.2), -7, 0.06, 0.055, SLATE)])
    ap.disp(app.bump)

    def linen(P, N, c):
        c = floury(homespun(app, 0, 14, fade=rgb("#a69e8b"), hem=0.47), 5, 0.75)(P, N, c)
        c = mix(c, c * 0.4, ss(0.007, 0.0, np.abs(pkt(P))) * (P[:, 1] < -0.2) * 0.7)
        return mix(c, rgb("#4a3a30"), ss(0.55, 0.68, fbm(P, 5, 4, 31)) * 0.45)
    parts.append(tidy(S.body("apron", ap, mat("sackcloth"), 0.0105, 14000, linen, uv=4)))
    st = Sdf()
    fld = lambda z, a, off=0.012: S.hit(o, (0, 0.0, z), V(math.sin(a), -math.cos(a), 0), 0.8) + V(math.sin(a), -math.cos(a), 0) * off  # noqa: E731
    ropes(st, [fld(1.13 + 0.03 * math.cos(a), a, 0.016 if abs(math.sin(a / 2)) > 0.45 else 0.045) for a in np.linspace(0, math.tau, 25)], 0.0155, ROPE, 40)
    kn = fld(1.1, math.pi, 0.02)
    st.ell(kn, 0.028, k=0.008, col=ROPE)
    for dx, L in ((0.05, 0.3), (-0.06, 0.24)):
        ropes(st, [kn, kn + V(dx, 0.04, -L * 0.5), kn + V(dx * 1.5, 0.045, -L)], 0.0125, ROPE, 45)
    for sx in (-1, 1):
        st.chain([V(sx * 0.155, float(fld(1.68, sx * 0.4)[1]) - 0.02, 1.665), V(sx * 0.2, -0.2, 1.84), V(sx * 0.19, -0.02, 1.945), V(sx * 0.1, 0.16, 1.95), V(0, 0.2, 1.94)], [0.018] * 5, k=0.006, squash=((0, 0.6, 1), 0.45), col=rgb("#857d6c"))
    # A miller's tools on the string: a scoop and a bunch of keys nobody needs.
    p = fld(1.08, 1.15, 0.03)
    st.cone(p, p - V(0, 0, 0.1), 0.012, k=0.004, col=WOOD)
    st.ell(p - V(0, 0, 0.17), (0.05, 0.03, 0.075), k=0.012, col=WOOD)
    st.ell(p - V(0, 0.035, 0.18), (0.038, 0.03, 0.06), k=0.006, mode="-")
    parts.append(S.body("strings", st, mat("cloth"), 0.0085, 9000, floury(PF.dirt(0, 2), 2, 0.4), uv=5))
    hose, bands = legwear(MI_LEGS, (0.175, 0.125, 0.085), TROUS, rgb("#8a816d"), 0.35, 0.95, 7)
    hose.ell((0, 0.03, 0.96), (0.29, 0.25, 0.16), k=0.1, col=TROUS)
    parts += [S.body("hose", hose, mat("cloth"), 0.0125, 6000, floury(homespun(NONE, 0.5, 7, fade=rgb("#6d6453")), 4, 0.3), uv=4), S.body("bands", bands, mat("cloth"), 0.0095, 8000, homespun(NONE, 0.4, 8), uv=5), clogs("clogs", MI_LEGS, 1.55, WOOD * 0.85, 10)]
    g = grip(MI_ARMS, "R", 0.115)
    parts += millstone(g)
    rp = Sdf()  # two turns round the fist
    _, e, w = (V(*q) for q in MI_ARMS["R"])
    for i, u in enumerate((0.72, 0.8, 0.89)):
        c, M = lerp(e, w, u), frame(nrm(w - e))
        ropes(rp, [c + M @ V(math.cos(a) * (0.083 - 0.012 * i), math.sin(a) * (0.083 - 0.012 * i), 0.01 * math.sin(a)) for a in np.linspace(0, math.tau, 13)], 0.0175, ROPE, 34)
    ropes(rp, [lerp(e, w, 0.92) - V(0, 0, 0.06), w - V(0.0, 0.05, 0.078), g - V(0, 0, 0.055)], 0.018, ROPE, 34)
    parts.append(S.body("fist_rope", rp, mat("cloth"), 0.0072, 4500, PF.dirt(0, 5), uv=5))
    want(parts, shirt=3300, sleeves=1200, hands=2700, sack=2600, sack_cord=450, apron=2700, strings=900, hose=900, bands=900, clogs=900, millstone=1900, rope=420, stone_loop=360, fist_rope=600)
    return parts


# ------------------------------------------------------------------ old women

EYE, ER = V(0.0345, -0.0665, 0.006), 0.0168


def opening(x, wide=1.0, droop=0.0):
    """Upper and lower edge of the opened lids at |x|, in the head's place."""
    u = (np.abs(x) - EYE[0]) / 0.0185
    a = np.clip(1 - u * u, -1, 1)
    return EYE[2] + (0.0082 * wide) * a - 0.002 * u - droop * (0.5 + 0.5 * u), EYE[2] - 0.0072 * a - 0.0012 * u


def old_face(H, sk, nose=1.0, hook=0.0, chin=1.0, gaunt=1.0, wart=((0.021, -0.115, -0.02, 0.0052),), wide=1.0, droop=0.002, smile=0.004, iris="#7f9a72", seed=3, look=(0, 0), brow="#8f8b82"):
    """A face with eighty winters in it: hooked nose, sunken cheeks, jutting chin, heavy lids over clear wet eyes."""
    s, at, r, k, M = Sdf(), H.at, H.r, H.k, H.M
    ell = lambda c, q, **kw: s.ell(at(*c), r(*q), M @ kw.pop("R", rot()), k=kw.pop("k", 0.03) * k, col=kw.pop("col", sk), **kw)  # noqa: E731

    def both(c, q, R=None, **kw):
        for sx in (-1, 1):
            R_ = rot() if R is None else (R if sx > 0 else np.diag([-1, 1, 1]) @ R @ np.diag([-1, 1, 1]))
            ell((sx * c[0], c[1], c[2]), q, R=R_, **dict(kw))

    def line(pts, rr, sym=False, **kw):
        for sx in ((-1, 1) if sym else (1,)):
            s.chain([at(sx * x, y, z) for x, y, z in pts], [q * k for q in rr], k=kw.get("k", 0.01) * k, col=kw.get("col", sk), mode=kw.get("mode", "+"), n=kw.get("n", 4))
    ell((0, 0.02, 0.045), (0.08, 0.096, 0.082))
    ell((0, -0.036, 0.052), (0.063, 0.05, 0.05), k=0.04)
    ell((0, -0.02, -0.032), (0.056, 0.058, 0.062), k=0.04)
    line([(0.06, 0.014, -0.02), (0.05, 0.004, -0.068), (0.022, -0.066, -0.1)], [0.013, 0.0115, 0.013], True, k=0.036)
    ell((0, -0.092 - 0.012 * chin, -0.103 + 0.004 * chin), (0.018, 0.0185 * chin, 0.0145), k=0.026)              # the chin comes to meet the nose
    both((0.047, -0.056, -0.022), (0.021, 0.0185, 0.0145), rot(z=-30), k=0.04)                    # cheekbones
    line([(0.055, -0.042, -0.016), (0.071, 0.002, -0.002)], [0.0105, 0.0075], True, k=0.034)
    both((0.069, -0.05, -0.06), (0.012 + 0.0055 * gaunt, 0.03, 0.027), k=0.042, mode="-")         # and nothing under them
    both((0.082, -0.03, 0.04), (0.012, 0.028, 0.028), k=0.03, mode="-")
    line([(0.012, -0.089, 0.029), (0.036, -0.0835, 0.0375), (0.06, -0.058, 0.03)], [0.0078, 0.0085, 0.0065], True, k=0.016)  # brows
    both((0.0335, -0.1035, 0.006), (0.0185, 0.021, 0.0135), k=0.016, mode="-")
    both((0.034, -0.055, -0.006), (0.03, 0.02, 0.016), k=0.02)
    for sx in (-1, 1):
        s.ell(at(sx * EYE[0], EYE[1], EYE[2]), (ER + 0.0036) * k, k=0.0065 * k, col=sk * 0.9)
    for off, dep in ((0.0055, 0.0014), (-0.0058, 0.0013)):  # crease of the lid, two bags below
        pts = []
        for u in np.linspace(-0.95, 1.1, 7) if off > 0 else np.linspace(-0.75, 0.75, 7):
            x = EYE[0] + u * 0.0185
            up, lo = opening(x, wide, droop)
            z = (up if off > 0 else lo) + off * (1 - 0.35 * u * u)
            d2 = (ER + 0.0036) ** 2 - (x - EYE[0]) ** 2 - (z - EYE[2]) ** 2
            pts.append((x, EYE[1] - math.sqrt(max(d2, 3e-5)), z))
        line(pts, [0.0006] + [dep] * 5 + [0.0006], True, k=0.0035, mode="-", n=2)

    def slit(P):
        q = H.loc(P)
        up, lo = opening(q[..., 0], wide, droop)
        return np.maximum(np.maximum(q[..., 2] - up, lo - q[..., 2]) * 0.8, q[..., 1] - EYE[1] + 0.003) * k
    for sx in (-1, 1):
        c = at(sx * EYE[0], EYE[1] - 0.012, EYE[2])
        s.fn(slit, c - 0.026 * k, c + 0.026 * k, k=0.001 * k, mode="-")
    n = nose  # the nose: long, with a bump, its tip hanging
    line([(0, -0.082, 0.024), (0, -0.103 - 0.004 * n, 0.008), (0, -0.114 - 0.013 * n, -0.013), (0, -0.115 - 0.022 * n, -0.034 - 0.004 * hook), (0, -0.112 - 0.02 * n, -0.0475 - 0.009 * hook)], [0.006, 0.0078, 0.0072, 0.0074, 0.0044], k=0.012)
    line([(0.006, -0.087, 0.002), (0.0095, -0.093, -0.03)], [0.0072, 0.0088], True, k=0.016)
    both((0.0108, -0.107, -0.035), (0.0068, 0.0115, 0.0068), k=0.007)
    both((0.0062, -0.1155, -0.0415), (0.0032, 0.0062, 0.004), k=0.003, mode="-")
    ell((0, -0.074, -0.066), (0.03, 0.026, 0.022), k=0.022)                                       # mouth: fallen in, few teeth behind it
    lip = mix(sk, rgb("#6c4448"), 0.55)
    line([(0.0, -0.1, -0.0625), (0.013, -0.096, -0.063), (0.0255, -0.083, -0.0675 + smile)], [0.0036, 0.0032, 0.0012], True, k=0.005, col=lip)
    line([(0.0, -0.1015, -0.0745), (0.012, -0.0975, -0.074), (0.0235, -0.084, -0.0705 + smile)], [0.0046, 0.004, 0.0014], True, k=0.005, col=lip)
    line([(0.0, -0.1075, -0.0687), (0.008, -0.1055, -0.0682), (0.017, -0.0985, -0.0688), (0.031, -0.084, -0.0705 + smile * 1.6)], [0.0013, 0.0015, 0.0014, 0.0008], True, k=0.0022, mode="-")
    line([(0.0185, -0.1, -0.035), (0.0295, -0.0935, -0.05), (0.0355, -0.081, -0.072), (0.034, -0.07, -0.09)], [0.0008, 0.0022, 0.002, 0.0006], True, k=0.008, mode="-")  # the deep fold
    line([(0.0, -0.103, -0.086), (0.012, -0.096, -0.086)], [0.0022, 0.001], True, k=0.007, mode="-")
    both((0.0795, 0.014, -0.004), (0.0065, 0.0185, 0.031), rot(x=-12, z=-22), k=0.008)            # ears
    both((0.0865, 0.008, 0.0), (0.0055, 0.011, 0.021), rot(x=-12, z=-22), k=0.004, mode="-")
    for x, y, z, q in wart:
        s.ell(at(x, y, z), q * k, k=0.003 * k, col=mix(sk, rgb("#6a4a44"), 0.4))
    s.chain([at(0, 0.03, -0.05), at(0, 0.045, -0.13), at(0, 0.07, -0.22)], [0.046 * k, 0.041 * k, 0.05 * k], k=0.025 * k, col=sk)
    for sx in (-1, 1):  # cords of the neck
        s.cone(at(sx * 0.044, 0.02, -0.07), at(sx * 0.012, 0.0, -0.2), 0.008 * k, 0.009 * k, k=0.012 * k, col=sk)

    def lines(P):
        q = H.loc(P)
        x, y, z = np.abs(q[..., 0]), q[..., 1], q[..., 2]
        w = noise(q, 16, seed)
        e = np.sqrt((x - EYE[0]) ** 2 + (z - EYE[2]) ** 2)
        fr = y < 0.0
        f = lambda a: (1 - np.abs(np.sin(a))) ** 3  # noqa: E731
        fore = f(z * 300 + w * 4 + 25 * x * x * 40) * ss(0.044, 0.054, z) * ss(0.07, 0.045, x)
        crow = f(np.arctan2(z - EYE[2], x - EYE[0]) * 6 + w * 1.5) * ss(0.024, 0.03, e) * ss(0.052, 0.036, e) * (x > EYE[0] + 0.012)
        cheek = f((x * 0.75 + z * 0.65) * 330 + w * 5) * ss(-0.03, -0.045, z) * ss(0.036, 0.045, x) * ss(-0.105, -0.085, z)
        lips = f(x * 620 + w * 2) * ss(0.017, 0.012, np.abs(z + 0.0685)) * ss(0.0035, 0.007, np.abs(z + 0.0685)) * ss(0.026, 0.018, x)
        frown = f((x - 0.0055) * 420) * ss(0.012, 0.008, x) * ss(0.014, 0.02, z) * ss(0.045, 0.035, z)
        neck = f(q[..., 2] * 260 + w * 5) * ss(-0.115, -0.13, z) * 0.8
        return (fore * 0.95 + crow * 0.9 + cheek * 0.9 + lips * 0.75 + frown + neck) * fr
    s.disp(lambda P: lines(P) * 0.0019 * k + ((noise(P, 26 / k, 5) - 0.5) * 0.003 + (fbm(P, 90 / k, 2, 8) - 0.5) * 0.0011) * k)

    def paint(P, N, c):
        q = H.loc(P)
        x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
        c = c * (0.76 + 0.48 * fbm(P, 26 / k, 4, seed))[:, None]
        red = rgb("#8a5a50")
        c = mix(c, red, ss(0.024, 0.006, np.linalg.norm((q - V(0, -0.135, -0.034)) * V(1, 0.6, 1), axis=1)) * 0.55)
        c = mix(c, red, ss(0.03, 0.01, np.sqrt((x - 0.053) ** 2 + (z + 0.024) ** 2)) * (y < 0) * 0.3)
        e = np.sqrt(((x - EYE[0]) / 1.35) ** 2 + (z - EYE[2] + 0.002) ** 2)
        c = mix(c, rgb("#4d3d42"), ss(0.028, 0.01, e) * (y < -0.02) * 0.62)
        c = mix(c, rgb("#7c4a48"), ss(0.0045, 0.0012, np.minimum(np.abs(z - opening(x, wide, droop)[0]), np.abs(z - opening(x, wide, droop)[1]))) * (np.abs(x - EYE[0]) < 0.0185) * (y < -0.05) * 0.6)
        c = mix(c, rgb("#5d4a3c"), ss(0.6, 0.68, noise(P, 75 / k, 12)) * 0.45)                           # spots of age
        c = mix(c, c * 0.35, np.clip(lines(P) * 1.1, 0, 0.75))
        c = mix(c, rgb("#33241f"), ss(0.003, 0.0008, np.abs(z + 0.0687 - 0.0 - (x / 0.031) ** 2 * (smile * 1.6 - 0.0018))) * (x < 0.03) * (y < -0.075) * 0.85)
        c = mix(c, rgb("#2b1f1c"), (np.linalg.norm((np.stack([x, y, z], 1) - V(0.0066, -0.12, -0.0445)) / V(0.004, 0.01, 0.0045), axis=1) < 1) * 0.8)
        c = mix(c, c * 0.45, ss(-0.09, -0.15, z) * 0.6)
        thin = rgb(brow) * (0.45 + 0.9 * noise(P * V(1, 0.15, 0.4), 210 / k, 6))[:, None]  # thin combed hair, seen when the hat has fallen
        return mix(c, thin, ss(0.0, 0.012, (z - 0.043) + 0.75 * (y + 0.045) + 0.01 * (noise(P, 60, 9) - 0.5)) * (x < 0.079))
    f = S.body("face", s, mat("old_skin"), 0.0025 * k, 40000, paint, uv=8, ao=0.65)
    f["dense"] = 2.0
    out = [f, eyeballs(H, iris, look)]
    hair = []
    rng = np.random.default_rng(seed)
    for sx in (-1, 1):  # bushy brows
        for u in np.linspace(0, 1, 15):
            x = 0.011 + 0.05 * u
            p = at(sx * x, -0.1005 + 0.55 * max(x - 0.03, 0) ** 1.1 * 1.6, 0.0315 + 0.0075 * math.sin(u * 2.4) + rng.uniform(-0.003, 0.003))
            d = M @ nrm(V(sx * (0.9 + 0.3 * u), -0.55 + 0.4 * u, 0.55 - 0.9 * u + rng.uniform(-0.2, 0.2)))
            L = k * rng.uniform(0.014, 0.024)
            c = rgb(brow) * rng.uniform(0.7, 1.15)
            hair.append(([p, p + d * L * 0.5, p + d * L - V(0, 0, L * 0.3)], 0.0038 * k, M @ V(0, -1, 0.5), c * 0.7, c))
    return out, hair


def eyeballs(H, iris, look=(0, 0), rim="#23251f"):
    Vt, Fc, Ct, base = [], [], [], 0
    seg, rad = 16, [0, 0.2, 0.26, 0.42, 0.56, 0.64, 0.95, 1.5, 2.2, math.pi]
    I = rgb(iris)
    cols = [rgb("#060606"), rgb("#060606"), I * 1.25, I * 1.05, I * 0.6, rgb(rim), rgb("#b9b1a0"), rgb("#a3968a"), rgb("#8a6f68"), rgb("#8a6f68")]
    d0 = H.M @ nrm(V(math.sin(math.radians(look[0])), -math.cos(math.radians(look[0])), math.sin(math.radians(look[1]))))
    F_ = frame(d0)
    if np.linalg.det(F_) < 0:
        F_ = F_ @ np.diag([-1, 1, 1])
    for sx in (-1, 1):
        c = H.at(sx * EYE[0], EYE[1], EYE[2])
        for a, col in zip(rad, cols):
            for i in range(seg):
                b = math.tau * i / seg
                r_ = ER * H.k * (1.035 if a < 0.5 else 1.0)
                Vt.append(c + F_ @ V(math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a)) * r_)
                Ct.append(col)
        for i in range(len(rad) - 1):
            for j in range(seg):
                j2 = (j + 1) % seg
                Fc.append((base + i * seg + j, base + (i + 1) * seg + j, base + (i + 1) * seg + j2, base + i * seg + j2))
        base += len(rad) * seg
    Vt = np.array(Vt, np.float32)
    # A spot of light that is always there: what makes an eye alive in the shade of a hat.
    ob = S.to_object("eyeballs", Vt, np.array(Fc), mat("wet"), np.array(Ct, np.float32), Vt[:, :2])
    ob["dense"] = 2.0
    return ob


def tress(it, pts, n, spread, w, cols, rng, face=None):
    """Thin hair hanging along pts, n strands of it."""
    pts = [V(*p) for p in pts]
    for _ in range(n):
        o, e = V(*rng.normal(0, spread, 3)), V(*rng.normal(0, spread * 1.8, 3))
        m = len(pts) - 1
        cut = rng.uniform(0.75, 1.1)
        q = [p + lerp(o * 0.4, e, i / m) for i, p in enumerate(pts)]
        q[-1] = lerp(q[-2], q[-1], cut)
        c = cols[rng.integers(len(cols))] * rng.uniform(0.75, 1.2)
        mid = q[len(q) // 2]
        it.append((q, w * rng.uniform(0.7, 1.3), nrm(V(mid[0], mid[1] + 0.05, 0.1)) if face is None else face, c * 0.5, c))


GREY = [rgb(x) for x in ("#8d8a82", "#a5a199", "#6f6d68", "#b4b0a4", "#5b5955")]


def fringe(name, s, z, n, L, cols, rng, c=(0, 0), w=0.012, a0=0.0, span=math.tau, off=0.0):
    """Threads hanging from the lower edge of a shawl: z(angle) = that edge."""
    it = []
    for i in range(n):
        a = a0 + span * (i + rng.uniform(-0.3, 0.3)) / n
        d = V(math.sin(a), -math.cos(a), 0)
        zz = z(a)
        p = S.hit(s, (c[0], c[1], zz), d, 0.7)
        if p is None or np.linalg.norm(p[:2] - V(*c, 0)[:2]) < 0.03:
            continue
        p = p + d * off
        l = L * rng.uniform(0.6, 1.2)
        cc = cols[rng.integers(len(cols))] * rng.uniform(0.7, 1.15)
        it.append(([p + V(0, 0, 0.015), p + d * 0.008 - V(0, 0, l * 0.5), p + d * 0.012 + V(rng.normal(0, 0.008), rng.normal(0, 0.008), -l)], w, d, cc * 0.7, cc))
    return it


def shoes(legs, k=1.0):
    return clogs("clogs", legs, k, rgb("#4a4038"), 10, 9)


# ------------------------------------------------------------------ the hedge witch

HW_ARMS = {"R": ((-0.155, -0.045, 1.035), (-0.29, 0.03, 0.87), (-0.31, -0.17, 0.86)), "L": ((0.155, -0.045, 1.035), (0.27, 0.02, 0.84), (0.215, -0.17, 0.86))}
HW_LEGS = {"R": ((-0.075, 0.07, 0.6), (-0.095, -0.0, 0.34), (-0.1, 0.07, 0.09)), "L": ((0.075, 0.07, 0.6), (0.105, -0.05, 0.34), (0.11, -0.03, 0.09))}
CROOK = nrm(V(0.0, -0.02, 1.0))


def gourd(c, k=1.0, col=rgb("#7c8a78")):
    """A pale bottle gourd, dried, cut through with small slits; something green burns in it."""
    s = Sdf()
    s.ell(c, V(0.062, 0.062, 0.06) * k, k=0.01, col=col)
    s.ell(c + V(0.004, 0, 0.07) * k, V(0.034, 0.034, 0.038) * k, k=0.035 * k, col=col)
    s.chain([c + V(0.004, 0, 0.1) * k, c + V(0.0, 0, 0.128) * k, c + V(0.012, 0, 0.15) * k], [0.015 * k, 0.01 * k, 0.008 * k], k=0.02 * k, col=rgb("#5d5848"))
    s.disp(lambda P: 0.0035 * k * np.cos(np.arctan2((P - c)[..., 0], (P - c)[..., 1]) * 9) + (fbm(P, 40, 3) - 0.5) * 0.004)
    s.ell(c, V(0.05, 0.05, 0.049) * k, k=0.003, mode="-")
    for i in range(6):  # leaf-shaped slits, two rows of small round holes
        a = math.tau * i / 6 + 0.3
        d = V(math.sin(a), -math.cos(a), 0)
        s.ell(c + d * 0.058 * k + V(0, 0, -0.002) * k, V(0.0125, 0.03, 0.031) * k, rot(z=math.degrees(a)) @ rot(y=14), k=0.002, mode="-")
        a += math.pi / 6
        d = V(math.sin(a), -math.cos(a), 0)
        s.ell(c + d * 0.052 * k + V(0, 0, 0.034) * k, 0.0068 * k, k=0.002, mode="-")
        s.ell(c + d * 0.052 * k + V(0, 0, -0.034) * k, 0.0068 * k, k=0.002, mode="-")

    def paint(P, N, q):
        q = q * (0.6 + 0.8 * fbm(P, 24, 4, 3))[:, None]
        q = mix(q, rgb("#c6c2a8"), ss(0.5, 0.65, fbm(P, 18, 3, 6)) * 0.5)
        return mix(q, WITCH * 0.75, (np.linalg.norm((P - c) / (0.0535 * k), axis=1) < 1.0) * 0.85)
    g = S.body("gourd", s, mat("wood"), 0.0036 * k, 7000, paint, uv=5, ao=0.5)
    return [g, S.eyes("gourd_light", [(c, 0.047 * k, WITCH * 0.75)], mat("glow"), 14)]


def crooked_staff(g, ax, down, up, hook, r=0.0175, seed=4):
    """A stick as it grew, bent over at the top -> (field, where a cord hangs from)."""
    s = Sdf()
    q = lambda u, x=0.0, y=0.0: g + ax * u + V(x, y, 0)  # noqa: E731
    s.chain([q(-down, 0.012), q(-down * 0.6, -0.012, 0.006), q(-0.14, 0.004), q(0), q(0.14, -0.002), q(up * 0.55, 0.016, 0.004), q(up * 0.8, -0.012, 0.0)], [r * 0.8, r * 0.95, r, r * 0.92, r, r * 1.15, r * 1.25], k=0.008, col=WOOD * 0.8)
    top = [q(up * 0.8, -0.012, 0.0)] + [q(0) + ax * (up * 0.8) + V(*h) for h in hook]
    s.chain(top, np.linspace(r * 1.25, r * 0.55, len(top)), k=0.008, col=WOOD * 0.8)
    for u, x, y in ((-down * 0.35, 0.012, -0.008), (up * 0.3, -0.012, -0.01), (up * 0.68, 0.014, 0.006)):
        s.ell(q(u, x, y), (r * 1.15, r * 1.15, r * 1.3), k=0.014, col=WOOD * 0.7)
    s.disp(lambda P: 0.003 * np.sin(np.arctan2(P[..., 0] - g[0], P[..., 1] - g[1]) * 5 + P[..., 2] * 25 + noise(P, 12, seed) * 5) + (fbm(P, 50, 3, seed) - 0.5) * 0.004)
    return s, top


def hedge_witch():
    rng = np.random.default_rng(311)
    H = HEADS["hedge_witch"]
    SK = rgb("#a08c78")
    GOWN, SHAWL, OVER = rgb("#56503f") * 0.95, rgb("#5b6158"), rgb("#6b5a5c")
    # The gown: bent back, wide skirt that brushes the ground.
    o = Form()
    o.chain([(0, -0.09, 1.07), (0, -0.03, 0.98), (0, 0.035, 0.84), (0, 0.055, 0.68), (0, 0.045, 0.45), (0, 0.03, 0.12)], [0.09, 0.145, 0.158, 0.155, 0.215, 0.285], k=0.05, squash=((0, 1, 0), 0.9))
    o.ell((0, 0.09, 0.98), (0.125, 0.1, 0.105), k=0.06)
    pt = Patches([((0.12, -0.2, 0.42), (0.4, -1, 0), 8, 0.055, 0.06, SACK * 0.8), ((-0.08, -0.22, 0.27), (-0.3, -1, 0), -10, 0.06, 0.05, SLATE), ((-0.12, 0.22, 0.4), (-0.5, 1, 0), 6, 0.06, 0.075, BLOOD * 0.85), ((0.16, 0.18, 0.25), (0.7, 1, 0), -12, 0.05, 0.05, HOME)])
    s = smock(o, 1.1, 0.07, 0.66, 12, 0.026, 0.012, 21, 0.04, GOWN)
    s.disp(crumple(0.011, 9, 4, (1, 1, 0.4)))
    s.disp(pt.bump)
    parts = [tidy(S.body("gown", s, mat("cloth"), 0.0085, 24000, homespun(pt, 0.3, 21, fade=rgb("#777060"), hem=0.07), uv=4))]
    sl = Sdf()
    for a in "RL":
        sleeve(sl, *HW_ARMS[a], (0.068, 0.054, 0.05), GOWN, 0.8, 1.35, GOWN * 1.1)
    sl.disp(crumple(0.008, 13, 6))
    parts.append(S.body("sleeves", sl, mat("cloth"), 0.007, 8000, homespun(NONE, 0, 21, fade=rgb("#777060")), uv=5))
    # Apron of sacking with a pocket full of herbs.
    ap = Sdf()
    wav = folds(12, 0.026, 0.66, 0.12, 21)
    ap.fn(lambda P: np.maximum(np.maximum(np.abs(o.eval(P) + wav(P) - 0.021) - 0.0085, np.abs(P[..., 0] + 0.01) - 0.1 - 0.12 * np.clip(0.72 - P[..., 2], 0, 1)), np.maximum(P[..., 2] - 0.735, P[..., 1] - 0.0)) * 0.85, (-0.35, -0.42, 0.1), (0.35, 0.05, 0.8), k=0.004, col=SACK * 0.95)
    ap.clip(rag(0.2, 0.04, 7, 5))
    ap.disp(crumple(0.008, 10, 9, (1, 1, 0.4)))
    parts.append(tidy(S.body("apron", ap, mat("sackcloth"), 0.0078, 7000, homespun(NONE, 0.3, 14, fade=SACK, hem=0.2), uv=5)))
    # Two shawls, the upper one knotted on the breast; its point hangs down behind.
    low = Form()
    low.chain([(0, -0.1, 1.1), (0, -0.045, 1.01), (0, 0.02, 0.88), (0, 0.045, 0.7)], [0.1, 0.17, 0.225, 0.262], k=0.05, squash=((0, 1, 0), 0.92))
    low.ell((0.15, -0.04, 1.02), (0.09, 0.09, 0.08), k=0.07, sym=True)
    low.ell((0, 0.1, 0.99), (0.14, 0.1, 0.11), k=0.06)
    edge = lambda P, z0, z1, f, sd: lerp(z0, z1, ss(-0.12, 0.2, P[..., 1])) + 0.035 * np.clip(np.abs(P[..., 0]) / 0.25, 0, 1) + 0.014 * np.sin(C.angle(P, (0, 0)) * f + sd)  # noqa: E731

    def shawl(name, o_, z0, z1, top, col, seed, stripe, gap):
        c = smock(o_, top, 0.3, 1.02, 9, 0.018, 0.009, seed, 0.0, col)
        c.clip(lambda P: edge(P, z0, z1, 7, seed) - P[..., 2])
        c.clip(lambda P: gap(P) - 9 * (P[..., 1] > -0.02))
        c.disp(crumple(0.01, 9, seed, (1, 1, 0.5)))
        base = homespun(NONE, 0, seed, fade=col * 1.35)

        def f(P, N, q):
            q = base(P, N, q)
            up = P[:, 2] - edge(P, z0, z1, 7, seed)
            for u, w in ((0.03, 0.006), (0.048, 0.003), (0.075, 0.009)):
                q = mix(q, stripe, ss(w, w * 0.5, np.abs(up - u)) * 0.55)
            return q
        ob = tidy(S.body(name, c, mat("cloth"), 0.0078, 12000, f, uv=5))
        return ob, c
    s1, c1 = shawl("shawl", low, 0.83, 0.62, 1.06, SHAWL, 31, rgb("#a39c86"), lambda P: 0.02 + 0.32 * np.clip(1.0 - P[..., 2], 0, 1) - np.abs(P[..., 0] + 0.02))
    hi_ = Form()
    hi_.chain([(0, -0.115, 1.13), (0, -0.07, 1.055), (0, -0.01, 0.93), (0, 0.02, 0.8)], [0.105, 0.178, 0.232, 0.262], k=0.05, squash=((0, 1, 0), 0.94))
    hi_.ell((0.15, -0.045, 1.045), (0.105, 0.105, 0.085), k=0.07, sym=True)
    hi_.ell((0, 0.105, 1.02), (0.145, 0.105, 0.105), k=0.06)
    s2, c2 = shawl("overshawl", hi_, 0.975, 0.8, 1.17, OVER, 37, rgb("#8f8674"), lambda P: 0.01 + 0.6 * np.clip(0.985 - P[..., 2], 0, 1) - np.abs(P[..., 0] - 0.01))
    parts += [s1, s2]
    kn = Sdf()
    p0 = S.hit(hi_, (0.01, 0, 1.005), (0, -1, 0), 0.6) + V(0, -0.012, 0)
    kn.ell(p0, (0.032, 0.022, 0.026), k=0.01, col=OVER * 0.95)
    for sx, L in ((-1, 0.15), (1, 0.12)):
        kn.chain([p0, p0 + V(sx * 0.03, -0.012, -L * 0.45), p0 + V(sx * 0.05, 0.0, -L)], [0.014, 0.022, 0.026], k=0.006, squash=((0, 1, 0), 0.4), col=OVER)
    kn.disp(crumple(0.006, 22, 3))
    parts.append(S.body("knot", kn, mat("cloth"), 0.0058, 2500, homespun(NONE, 0, 37, fade=OVER * 1.3), uv=6))
    # The face, wisps of hair, the hat.
    fc, hair = old_face(H, SK, 1.25, 1.0, 1.15, 0.9, smile=0.006, droop=0.0015, wide=1.1, iris="#76865f", look=(-3, 6))
    parts += fc
    for sx in (-1, 1):
        for y, n in ((-0.045, 5), (-0.01, 8), (0.04, 8)):
            tress(hair, [H.at(sx * 0.083, y, 0.055), H.at(sx * 0.1, y - 0.004, 0.0), H.at(sx * (0.108 + 0.01 * rng.random()), y - 0.018, -0.07), H.at(sx * 0.115, y - 0.03, -0.15)], n, 0.0085, 0.013, GREY, rng, H.M @ V(sx, -0.4, 0.1))
    tress(hair, [H.at(0.05, 0.1, 0.03), H.at(0.02, 0.135, -0.04), H.at(0.0, 0.15, -0.13)], 12, 0.02, 0.018, GREY, rng, V(0, 1, 0.2))
    tress(hair, [H.at(-0.05, 0.1, 0.03), H.at(-0.02, 0.135, -0.04), H.at(0.0, 0.15, -0.13)], 12, 0.02, 0.018, GREY, rng, V(0, 1, 0.2))
    parts.append(locks("hair", hair))
    hat, hp, hh = felt_hat(H, *HATS["hedge_witch"], [(0, 0.0, -0.002, 0.106), (0.002, 0.008, 0.055, 0.099), (0.012, 0.03, 0.125, 0.073), (0.038, 0.062, 0.185, 0.05), (0.085, 0.085, 0.225, 0.034), (0.135, 0.085, 0.215, 0.02), (0.158, 0.078, 0.185, 0.009)],
                          rgb("#494740"), 0.7, bite=((-70, 0.09, 0.2),), droop=0.045, front=0.035, wave=0.026, dent=0)
    hpt = Patches([(hp(-0.05, -0.075, 0.09), H.M @ V(-0.5, -1, 0.4), 10, 0.03, 0.032, BLOOD * 0.9)])
    hat.disp(hpt.bump)
    f0 = felt(rgb("#2c2b28"), 4, moss=0.25)
    parts.append(S.body("hat", hat, mat("cloth"), 0.0066, 14000, lambda P, N, c: hpt.paint(P, N, f0(P, N, c)), uv=5))
    bd = Sdf()  # a strip of cloth round it, a jay's feather and dried yarrow stuck in
    for i, z in enumerate((0.02, 0.034)):
        bd.chain([hp(math.sin(a) * 0.112, 0.002 - math.cos(a) * 0.112, z + 0.004 * math.sin(a * 2 + i)) for a in np.linspace(0, math.tau, 17)], [0.0105] * 17, n=2, k=0.004, col=rgb("#7b7059"))
    fea = []
    root = hp(0.112, -0.025, 0.025)
    for (dx, dy, dz), L, col in (((0.7, 0.1, 1), 0.17, SLATE), ((0.95, 0.3, 0.8), 0.13, rgb("#8f8b80"))):
        d = H.M @ nrm(V(dx, dy, dz))
        fea.append(([root, root + d * L * 0.35, root + d * L * 0.75 + V(0.01, 0, 0), root + d * L + V(0.025, 0, -0.01)], 0.03, H.M @ V(0.3, -1, 0.2), col * 0.6, col * 1.3))
    straw(fea, hp(0.1, -0.06, 0.03), H.M @ V(0.5, -0.6, 0.8), 8, 0.085, 0.6, rng, 0.009)
    parts += [S.body("hat_band", bd, mat("cloth"), 0.0055, 2500, PF.dirt(0, 4), uv=6), locks("feathers", fea, m="leaf")]
    # Hands, staff and lantern.
    g = grip(HW_ARMS, "R", 0.058)
    parts.append(human_hands(HW_ARMS, 0.0175, CROOK, (0.15, 1, 0.1), 0.0135, SK * 0.92, left=((0.8, 0.25, 0.4), (0.1, 0.75, 0.75)), arc=(10, 125), d=0.058))
    st, top = crooked_staff(g, CROOK, 0.83, 0.98, [(0.02, -0.005, 0.1), (0.01, -0.02, 0.18), (-0.045, -0.04, 0.225), (-0.115, -0.06, 0.2), (-0.14, -0.07, 0.15)], 0.0165)
    parts.append(S.body("staff", st, mat("wood"), 0.0058, 7000, grain(None, 6, 0.7), uv=5))
    e = top[-2]
    co = Sdf()
    c = V(e[0], e[1], e[2] - 0.35)
    ropes(co, [e + V(0, 0, 0.012), e - V(0, 0, 0.09), c + V(0.004, 0, 0.12)], 0.0055, ROPE, 80)
    wrap(co, e - V(0.012, -0.008, 0.0), e + V(0.012, -0.008, -0.002), 0.0145, ROPE, 3)
    wrap(co, g + CROOK * 0.42, g + CROOK * 0.5, 0.0185, BLOOD * 0.9, 4)
    parts.append(S.body("staff_cord", co, mat("cloth"), 0.0044, 3000, PF.dirt(0, 4), uv=6))
    parts += gourd(c, 1.12)
    tw = []
    for dx, dy, L in ((0.02, -0.01, 0.17), (-0.02, 0.0, 0.14), (0.0, 0.015, 0.19)):  # ribbons and a bunch of herbs under the binding
        p = g + CROOK * 0.43 + V(dx, dy - 0.012, 0)
        tw.append(([p, p + V(dx, dy, -L * 0.5), p + V(dx * 1.8, dy * 1.5, -L)], 0.018, V(0.2, -1, 0), BLOOD * 0.6, MAUVE))
    parts.append(locks("ribbons", tw, m="leaf"))
    # At the waist: bundles of herbs, a little bag, a knife for roots.
    be, hb = Sdf(), []
    rope_at = lambda a, z=0.72, off=0.012: S.hit(o, (0, 0.05, z), V(math.sin(a), -math.cos(a), 0), 0.6) + V(math.sin(a), -math.cos(a), 0) * off  # noqa: E731
    ropes(be, [rope_at(a, off=0.034 if abs(math.sin(a / 2)) < 0.42 else 0.012) for a in np.linspace(0, math.tau, 19)], 0.0115, ROPE, 60)
    for a, cs in ((0.55, ("#6d7a55", "#55643f")), (-0.75, ("#7a6f78", "#5f5563"))):
        p = rope_at(a, 0.71, 0.045)
        wrap(be, p - V(0, 0, 0.03), p - V(0, 0, 0.055), 0.013, ROPE, 3)
        for _ in range(16):
            d = nrm(V(rng.normal(0, 0.25), rng.normal(0, 0.25), -1))
            cc = rgb(cs[rng.integers(2)]) * rng.uniform(0.8, 1.2)
            hb.append(([p + V(d[0], d[1], 0.03) * 0.5, p - V(0, 0, 0.045), p + d * rng.uniform(0.12, 0.19)], 0.014, V(math.sin(a), -math.cos(a), 0.0) + V(*rng.normal(0, 0.4, 3)), cc * 0.6, cc))
    b = rope_at(1.25, 0.64, 0.05)
    be.ell(b, (0.045, 0.045, 0.055), k=0.012, col=rgb("#4b3f33"))
    be.cone(b + V(0, 0, 0.045), b + V(0, 0, 0.08), 0.016, 0.028, k=0.01, col=rgb("#4b3f33"))
    parts += [S.body("belt", be, mat("leather"), 0.0062, 5000, PF.dirt(0, 2), uv=6), locks("herbs", hb, m="leaf")]
    z1 = lambda a: 0.0  # noqa: E731,F841

    def rim(z0, z1_, seed):
        def f(a):
            P = V(math.sin(a) * 0.25, -math.cos(a) * 0.25, 0)[None]
            return float(edge(P, z0, z1_, 7, seed)[0]) + 0.012
        return f
    fr = fringe("f", low, rim(0.83, 0.62, 31), 64, 0.07, [SHAWL, SHAWL * 1.4, rgb("#8f8a78")], rng, w=0.011, a0=0.45, span=math.tau - 0.9)
    fr += fringe("f", hi_, rim(0.975, 0.8, 37), 56, 0.055, [OVER, OVER * 1.35, rgb("#8f8674")], rng, w=0.0105, a0=0.4, span=math.tau - 0.8)
    parts.append(locks("fringe", fr))
    hose, _ = legwear(HW_LEGS, (0.05, 0.043, 0.034), HOME_D, HOME)
    hose.clip(lambda P: P[..., 2] - 0.3)  # no knees that could come through the skirt
    parts += [S.body("hose", hose, mat("cloth"), 0.0085, 1500, homespun(NONE, 0.4, 7), uv=5), shoes(HW_LEGS, 0.86)]
    want(parts, gown=3000, sleeves=800, apron=800, shawl=1500, overshawl=1500, knot=300, face=3400, eyeballs=560, hat=1700, hat_band=350, hands=2100, staff=650, staff_cord=350, gourd=700, gourd_light=160, belt=500, clogs=600)
    return parts


# ------------------------------------------------------------------ the matron

WM_ARMS = {"R": ((-0.18, 0.0, 1.555), (-0.32, 0.075, 1.27), (-0.345, -0.18, 1.21)), "L": ((0.18, 0.0, 1.555), (0.31, 0.04, 1.27), (0.33, -0.2, 1.2))}
WM_LEGS = {"R": ((-0.08, 0.03, 1.0), (-0.095, 0.0, 0.55), (-0.1, 0.08, 0.1)), "L": ((0.08, 0.03, 1.0), (0.105, -0.06, 0.55), (0.11, -0.05, 0.1))}


def censer(p, L=0.3, k=1.0):
    """An old church censer on three chains, turned to another use."""
    c = p - V(0, 0, L)
    s, ch = Sdf(), Sdf()
    col = rgb("#4a4a45")
    s.ell(c, V(0.062, 0.062, 0.045) * k, k=0.008, col=col)
    s.cone(c + V(0, 0, 0.02) * k, c + V(0, 0, 0.095) * k, 0.057 * k, 0.014 * k, k=0.008, col=col)
    s.ell(c + V(0, 0, 0.108) * k, 0.014 * k, k=0.006, col=col)
    s.cone(c - V(0, 0, 0.04) * k, c - V(0, 0, 0.066) * k, 0.02 * k, 0.034 * k, k=0.012 * k, col=col)
    s.fn(lambda P: np.maximum(np.abs(np.hypot(P[..., 0] - c[0], P[..., 1] - c[1]) - 0.064 * k) - 0.006, np.abs(P[..., 2] - c[2] - 0.012) - 0.006), c - 0.09 * k, c + 0.09 * k, k=0.004, col=col * 1.3)
    s.ell(c + V(0, 0, 0.02) * k, V(0.047, 0.047, 0.045) * k, k=0.003, mode="-")
    for i in range(7):
        a = math.tau * i / 7
        d = V(math.sin(a), -math.cos(a), 0)
        s.ell(c + d * 0.046 * k + V(0, 0, 0.044) * k, V(0.009, 0.03, 0.017) * k, rot(z=math.degrees(a)), k=0.002, mode="-")
        s.ell(c + d * 0.03 * k + V(0, 0, 0.075) * k, 0.0062 * k, k=0.002, mode="-")
    for i in range(3):
        a = math.tau * i / 3 + 0.5
        q0 = c + V(math.sin(a) * 0.063, -math.cos(a) * 0.063, 0.014) * k
        q1 = p - V(0, 0, 0.045)
        n = 11
        for j in range(n):
            m0 = lerp(q0, q1, j / n)
            m1 = lerp(q0, q1, (j + 1.15) / n)
            sd = nrm(np.cross(m1 - m0, V(math.sin(a + (j % 2) * 1.57), -math.cos(a + (j % 2) * 1.57), 0.01))) * 0.0052
            for e in (-1, 1):
                ch.cone(m0 + sd * e, m1 + sd * e, 0.0031, k=0.003, col=IRON * 0.9)
    ropes(ch, [p - V(0, 0, 0.045), p - V(0, 0, 0.02), p + V(0, 0, 0.012)], 0.0055, IRON, 60)

    def paint(P, N, q):
        q = rusted(P, N, q)
        q = mix(q, rgb("#5f7d6c"), ss(0.5, 0.64, fbm(P, 20, 4, 9)) * 0.55)
        return mix(q, WITCH * 0.6, (np.linalg.norm((P - c - V(0, 0, 0.02) * k) / (0.0515 * k), axis=1) < 1) * 0.7)
    return [S.body("censer", s, mat("iron"), 0.0036, 6500, paint, uv=5, ao=0.5), S.body("chains", ch, mat("iron"), 0.0032, 6000, rusted, uv=6), S.eyes("embers", [(c + V(0, 0, 0.018) * k, 0.036 * k, WITCH * 0.7)], mat("glow"), 12)]


def witch_matron():
    rng = np.random.default_rng(313)
    H = HEADS["witch_matron"]
    SK = rgb("#8f867b")
    DRESS, UNDER = rgb("#4a4b4c"), rgb("#736c5e")
    o = Form()
    o.chain([(0, -0.03, 1.63), (0, -0.01, 1.53), (0, 0.025, 1.34), (0, 0.035, 1.16), (0, 0.035, 0.95), (0, 0.04, 0.55), (0, 0.06, 0.05)], [0.075, 0.135, 0.124, 0.106, 0.152, 0.225, 0.33], k=0.045, squash=((0, 1, 0), 0.86))
    o.ell((0.15, 0.0, 1.55), (0.07, 0.075, 0.06), k=0.06, sym=True)
    o.ell((0, 0.055, 1.52), (0.11, 0.08, 0.09), k=0.05)
    pt = Patches([((-0.1, -0.2, 0.68), (-0.4, -1, 0), 7, 0.06, 0.085, MAUVE), ((0.18, 0.12, 0.5), (1, 0.8, 0), -8, 0.07, 0.07, SLATE), ((-0.1, 0.24, 0.62), (-0.4, 1, 0), 9, 0.07, 0.08, HOME_D), ((0.09, -0.29, 0.28), (0.3, -1, 0), 4, 0.055, 0.055, BLOOD * 0.7)])
    open_ = lambda P: np.where((P[..., 1] < 0.0) & (P[..., 2] < 1.02), 0.004 + 0.24 * np.clip(1.02 - P[..., 2], 0, 1.2) - np.abs(P[..., 0] - 0.02), -0.05)  # noqa: E731
    s = smock(o, 1.655, 0.1, 1.05, 12, 0.03, 0.012, 41, 0.13, DRESS, open_)
    s.disp(crumple(0.011, 9, 4, (1, 1, 0.3)))
    s.disp(pt.bump)
    parts = [tidy(S.body("dress", s, mat("cloth"), 0.0092, 28000, homespun(pt, 0.35, 41, fade=rgb("#6c6a66"), hem=0.12), uv=4))]
    u = Sdf()  # an underdress of undyed linen shows where the dress has torn
    skirt(u, [(0, 0.035, 1.06), (0, 0.035, 0.92), (0, 0.04, 0.55), (0, 0.05, 0.08)], [0.09, 0.128, 0.195, 0.275], 0.019, UNDER, 1.05, 9, 0.07, 0.04, 11, squash=((0, 1, 0), 0.86), fold=0.02)
    u.disp(crumple(0.005, 10, 14, (1, 1, 0.3)))
    parts.append(tidy(S.body("underdress", u, mat("cloth"), 0.0092, 9000, homespun(NONE, 0.35, 43, fade=HOME_L, hem=0.08), uv=4)))
    # Wide sleeves torn into points.
    sl = Sdf()
    for a in "RL":
        sh, el, wr = (V(*p) for p in WM_ARMS[a])
        d = nrm(wr - el)
        dn = V(0, 0, -1)
        sl.chain([sh, lerp(sh, el, 0.5), el], [0.066, 0.056, 0.055], k=0.03, col=DRESS)
        e = lerp(el, wr, 0.78)
        sl.chain([el, lerp(el, e, 0.55) + dn * 0.012, e + dn * 0.035], [0.055, 0.062, 0.088], k=0.03, col=DRESS)
        sl.cone(e + dn * 0.085, e + dn * 0.2 - d * 0.03, 0.05, 0.02, k=0.04, col=DRESS, squash=(tuple(nrm(np.cross(d, dn))), 0.55))
        sl.cone(lerp(el, e, 0.55) + dn * 0.02, e + d * 0.16 + dn * 0.045, 0.036, 0.098, k=0.01, mode="-")
        sl.cone(e + dn * 0.06 + d * 0.02, e + dn * 0.23 + d * 0.0, 0.043, 0.012, k=0.02, mode="-", squash=(tuple(nrm(np.cross(d, dn))), 0.5))
    sl.disp(crumple(0.008, 13, 6))
    sl.disp(lambda P: 0.008 * (noise(P * V(1, 1, 0.3), 30, 7) - 0.5))
    parts.append(tidy(S.body("sleeves", sl, mat("cloth"), 0.0068, 12000, homespun(NONE, 0, 41, fade=rgb("#5d5c5c")), uv=5)))
    # A mourning shawl, crossed and pinned with a bone.
    sh_ = Form()
    sh_.chain([(0, -0.04, 1.66), (0, -0.015, 1.57), (0, 0.01, 1.42), (0, 0.02, 1.25)], [0.095, 0.152, 0.195, 0.225], k=0.05, squash=((0, 1, 0), 0.92))
    sh_.ell((0.155, 0.0, 1.56), (0.095, 0.095, 0.075), k=0.06, sym=True)
    sh_.ell((0, 0.06, 1.54), (0.12, 0.085, 0.095), k=0.05)
    low = lambda P: lerp(1.42, 1.1, ss(-0.1, 0.18, P[..., 1])) + 0.05 * np.clip(np.abs(P[..., 0]) / 0.25, 0, 1) + 0.035 * np.sin(C.angle(P, (0, 0)) * 9 + 2) * ss(0.35, 0.7, noise(P, 7, 3) + 0.2)  # noqa: E731
    c = smock(sh_, 1.665, 1.0, 1.56, 8, 0.022, 0.009, 47, 0.0, MAUVE * 1.15)
    c.clip(lambda P: low(P) - P[..., 2])
    c.clip(lambda P: 0.5 * np.clip(1.5 - P[..., 2], 0, 1) - np.abs(P[..., 0] + 0.01) - 9 * (P[..., 1] > -0.02))
    c.disp(crumple(0.01, 10, 7, (1, 1, 0.5)))
    parts.append(tidy(S.body("shawl", c, mat("cloth"), 0.0078, 12000, homespun(NONE, 0, 47, fade=rgb("#857a80")), uv=5)))
    sfr = fringe("f", sh_, lambda a: float(low(V(math.sin(a) * 0.24, -math.cos(a) * 0.24, 0)[None])[0]) + 0.012, 70, 0.075, [MAUVE, MAUVE * 1.4, rgb("#8b8378")], rng, (0, 0.01), 0.0105, 0.5, math.tau - 1.0)
    parts.append(locks("fringe", sfr))
    p0 = S.hit(sh_, (0, 0, 1.53), (0, -1, 0), 0.5) + V(0, -0.012, 0)
    parts.append(S.spikes("pin", [([p0 + V(-0.06, 0.012, 0.02), p0 + V(0, -0.004, 0), p0 + V(0.065, 0.014, -0.022)], [0.0085, 0.0065, 0.002], rgb("#7f785f"), rgb("#c2b99f")), ([p0 + V(-0.072, 0.014, 0.03), p0 + V(-0.058, 0.01, 0.012)], [0.011, 0.01], rgb("#a39b80"), rgb("#c2b99f"))], mat("bone"), 8, 3))
    fc, hair = old_face(H, SK, 1.1, 0.7, 0.85, 1.5, wart=((-0.03, -0.09, -0.083, 0.0045),), wide=0.95, droop=0.0025, smile=-0.004, iris="#a9b39c", seed=9, look=(2, 4), brow="#5e5c5a")
    parts += fc
    WHITE = [rgb(x) for x in ("#6b6b6c", "#8b8a88", "#50514f", "#a3a19c", "#3f4042")]
    for sx in (-1, 1):
        for y, n, L in ((-0.05, 7, 0.36), (-0.02, 11, 0.42), (0.03, 11, 0.4)):
            tress(hair, [H.at(sx * 0.08, y, 0.06), H.at(sx * 0.098, y - 0.008, 0.0), H.at(sx * 0.103, y - 0.02, -0.1), H.at(sx * 0.12, y - 0.07, -0.2), H.at(sx * 0.115, y - 0.085, -L)], n, 0.009, 0.0135, WHITE, rng, H.M @ V(sx * 0.8, -0.6, 0.1))
        tress(hair, [H.at(sx * 0.045, 0.1, 0.04), H.at(sx * 0.045, 0.128, -0.05), H.at(sx * 0.05, 0.15, -0.18), H.at(sx * 0.055, 0.17, -0.36)], 20, 0.021, 0.019, WHITE, rng, V(0, 1, 0.15))
    parts.append(locks("hair", hair, stations=5))
    hat, hp, hh = felt_hat(H, *HATS["witch_matron"], [(0, 0.0, -0.002, 0.105), (0.0, 0.006, 0.07, 0.093), (-0.004, 0.018, 0.17, 0.068), (0.004, 0.04, 0.27, 0.048), (0.03, 0.08, 0.355, 0.031), (0.055, 0.135, 0.4, 0.018), (0.06, 0.18, 0.39, 0.007)],
                          rgb("#353536"), 3.3, bite=((100, 0.13, 0.16), (-35, 0.07, 0.1)), droop=0.055, front=0.062, wave=0.024, dent=0)
    parts.append(S.body("hat", hat, mat("cloth"), 0.0072, 16000, felt(rgb("#23232a"), 14, moss=0.15), uv=4))
    # Thorn twigs wound round the crown, their ends sticking out like antlers.
    th = []
    for i in range(3):
        a0, tw = i * 2.1, []
        for j in range(26):
            a = a0 + j * 0.36
            z = 0.012 + 0.0075 * j * (0.75 + 0.2 * i)
            c_ = hp(0.0, 0.004 + 0.12 * z, z)
            d_ = nrm(hp(math.sin(a), 0.004 + 0.12 * z - math.cos(a), z) - c_)
            tw.append(S.hit(hat, c_, d_, 0.16) + d_ * (0.009 + 0.006 * math.sin(j * 1.9 + i)) + V(0, 0, 0.006))
        out = nrm(tw[-1] - tw[-2]) * 0.6 + H.M @ V((-1, 1, 0.2)[i] * 0.7, -0.15, 0.6)
        for j in range(1, 6):
            tw.append(tw[25] + nrm(out) * 0.034 * j + V(0.012 * math.sin(j * 2 + i), 0.01 * math.cos(j * 3), 0.0025 * j * j))
        th.append((tw, list(np.linspace(0.0092, 0.0028, len(tw))), rgb("#3a322b"), rgb("#6a5f52")))
        for j in range(2, len(tw) - 1, 2):
            mid = hp(0, 0.01, 0)
            d = tw[j] - mid
            d = nrm(nrm(V(d[0], d[1], 0)) + nrm(tw[j + 1] - tw[j]) * rng.uniform(0.1, 0.8) + V(0, 0, rng.uniform(-0.2, 0.7)))
            th.append(([tw[j], tw[j] + d * rng.uniform(0.022, 0.04)], [0.0045, 0.0006], rgb("#4a4038"), rgb("#8d8371")))
    parts.append(S.spikes("thorns", th, mat("wood"), 5, 1))
    # Hands: long. The broom of birch twigs carried head up, bound with red thread.
    g = grip(WM_ARMS, "R", 0.068)
    ax = nrm(V(0.0, -0.03, 1.0))
    gl = grip(WM_ARMS, "L", 0.068)
    parts.append(human_hands(WM_ARMS, 0.0165, ax, (0.15, 1, 0.1), 0.0135, SK * 0.95, left=((0.95, 0.15, 0.1), (0.1, 0.5, 1)), shut=0.011))
    st, top = crooked_staff(g, ax, 1.17, 0.62, [(-0.004, -0.004, 0.06), (0.004, -0.004, 0.16)], 0.0165, 8)
    parts.append(S.body("broom", st, mat("wood"), 0.0058, 6000, grain(rgb("#8a8780"), 6, 0.6), uv=5))
    bi, tw = Sdf(), []
    b0 = g + ax * 0.47
    for z in (0.03, 0.09, 0.15):
        wrap(bi, b0 + ax * z, b0 + ax * (z + 0.022), 0.034 - 0.02 * abs(z - 0.09), BLOOD if z == 0.09 else ROPE, 3)
    for i in range(60):
        a, q = i * 2.399, math.sqrt((i + 0.5) / 60)
        d = V(math.cos(a) * q, math.sin(a) * q, 0)
        L = rng.uniform(0.42, 0.62) * (1.1 - 0.25 * q)
        p1 = b0 + d * 0.026
        p2 = b0 + ax * 0.2 + d * 0.036
        p3 = b0 + ax * (0.2 + L * 0.55) + d * (0.085 + 0.03 * rng.random()) + V(*rng.normal(0, 0.008, 3))
        p4 = b0 + ax * (0.2 + L) + d * (0.13 + 0.06 * rng.random()) + V(*rng.normal(0, 0.022, 3)) + V(0, 0.015, 0)
        c0 = rgb("#544840") * rng.uniform(0.7, 1.25)
        tw.append(([p1 - ax * 0.05, p1 + ax * 0.09, p2, p3, p4], [0.0055, 0.0062, 0.0058, 0.0042, 0.0012], c0 * 0.7, c0 * 1.3))
        if i % 2:
            tw.append(([p3, lerp(p3, p4, 0.5) + d * 0.02 + V(*rng.normal(0, 0.015, 3)), p4 + d * 0.05 - ax * 0.06 + V(*rng.normal(0, 0.02, 3))], [0.0036, 0.003, 0.0008], c0, c0 * 1.3))
    parts += [S.body("bindings", bi, mat("cloth"), 0.0056, 3500, PF.dirt(0, 4), uv=6), S.spikes("twigs", tw, mat("wood"), 4, 1)]
    parts += censer(gl, 0.36, 1.18)
    # Belt of cord with keys and little bones.
    be = Sdf()
    rp = lambda a, z=1.13, off=0.012: S.hit(o, (0, 0.03, z), V(math.sin(a), -math.cos(a), 0), 0.6) + V(math.sin(a), -math.cos(a), 0) * off  # noqa: E731
    for i in range(2):
        ropes(be, [rp(a, 1.12 + 0.02 * i - 0.02 * math.cos(a)) for a in np.linspace(0, math.tau, 17)], 0.0095, rgb("#6d6455"), 60)
    k0 = rp(0.3, 1.1, 0.02)
    be.ell(k0, 0.018, k=0.006, col=ROPE)
    for dx, L in ((0.02, 0.42), (-0.015, 0.34)):
        ropes(be, [k0, k0 + V(dx, -0.03, -L * 0.5), k0 + V(dx * 1.6, -0.06, -L)], 0.0075, ROPE, 70)
        be.ell(k0 + V(dx * 1.6, -0.06, -L - 0.012), 0.014, k=0.005, col=ROPE)
    parts.append(S.body("belt", be, mat("cloth"), 0.0056, 5000, PF.dirt(0, 2), uv=6))
    bo = []
    for i, a in enumerate((-0.5, -0.65, -0.82)):
        q = rp(a, 1.09, 0.02)
        L = (0.1, 0.13, 0.09)[i]
        bo.append(([q, q - V(0, -0.0, L * 0.5), q - V(0.0, 0.004, L)], [0.0085, 0.0052, 0.0095], rgb("#8c836c"), rgb("#b8af96")))
    parts.append(S.spikes("charms", bo, mat("bone"), 6, 2))
    hose, _ = legwear(WM_LEGS, (0.055, 0.045, 0.036), rgb("#35332f"), HOME)
    hose.clip(lambda P: P[..., 2] - 0.42)
    parts += [S.body("hose", hose, mat("cloth"), 0.0085, 1500, homespun(NONE, 0.4, 7), uv=5), shoes(WM_LEGS, 1.0)]
    want(parts, dress=4300, underdress=1000, sleeves=1500, shawl=1500, pin=80, face=3300, eyeballs=560, hat=1800, thorns=1000, hands=1500, broom=420, bindings=300, twigs=1300, censer=1900, chains=900, embers=120, belt=600, charms=80, clogs=600)
    return parts


# ------------------------------------------------------------------ the shroud walker

SW_GRIP = V(-0.313, -0.22, 1.005)
SW_AX = nrm(V(-0.1, -0.75, 0.35))


def spade(g, ax, back=0.62, fore=0.62):
    """A gravedigger's spade: ash shaft, T-handle, a wooden blade shod with iron, clay still on it."""
    up = nrm(V(0, 0, 1) - ax * ax[2])
    sd = nrm(np.cross(ax, up))
    q = lambda u, x=0.0, z=0.0: g + ax * u + sd * x + up * z  # noqa: E731
    s = Sdf()
    s.chain([q(-back), q(-back * 0.5, 0.005), q(0), q(fore * 0.6, -0.004), q(fore)], [0.0145, 0.0155, 0.0148, 0.0165, 0.02], k=0.006, col=WOOD)
    s.cone(q(-back, -0.062), q(-back, 0.062), 0.0165, k=0.008, col=WOOD * 0.9)
    M = np.stack([sd, up, ax], 1)
    c = q(fore + 0.17)
    s.box(c, (0.086, 0.0105, 0.165), M, 0.008, k=0.01, col=WOOD * 0.8)
    s.cone(q(fore - 0.03), q(fore + 0.12), 0.021, 0.009, k=0.02, col=WOOD * 0.85)
    ir = Sdf()

    def shoe(P):
        a = (P - c) @ M
        w = 0.094 - 0.016 * ss(0.08, 0.2, a[..., 2]) - 0.02 * ss(0.17, 0.21, a[..., 2])
        end = 0.205 - 1.3 * a[..., 0] ** 2 + 0.006 * (noise(P, 45, 3) - 0.5)
        rim = np.minimum(a[..., 2] - 0.045 - 0.35 * np.abs(a[..., 0]) * 0, 0.0 * a[..., 2] + 9)
        side = np.abs(a[..., 0]) - 0.068
        on = np.maximum(rim, side)
        t = 0.0145 - 0.0125 * ss(0.12, 0.205, a[..., 2])
        return np.maximum(np.maximum(np.maximum(np.abs(a[..., 0]) - w, np.abs(a[..., 1]) - t), np.maximum(a[..., 2] - end, -0.12 - a[..., 2])), -on) * 0.8
    ir.fn(shoe, c - 0.26, c + 0.26, k=0.002, col=IRON)
    for x in (-0.078, 0.078):
        ir.ell(c + M @ V(x, 0.013, -0.06), 0.008, k=0.003, col=IRON * 1.2)

    def clay(P, N, q_):
        q_ = rusted(P, N, q_)
        a = (P - c) @ M
        return mix(q_, rgb("#3e342a"), ss(0.42, 0.56, fbm(P, 15, 4, 3) + 0.5 * a[:, 2]) * 0.9)
    return [S.body("spade", s, mat("wood"), 0.0062, 6000, grain(None, 5, 0.7), uv=5), S.body("spade_iron", ir, mat("iron"), 0.005, 5000, clay, uv=5)]


def shroud_walker():
    rng = np.random.default_rng(317)
    parts = [p for p in C.skeleton() if p.name.split(".")[0] in ("bones", "skull", "teeth", "ey")]
    for ob in [o for o in bpy.data.objects if o.type == "MESH" and o not in parts]:
        bpy.data.objects.remove(ob, do_unlink=True)
    earth, pale = rgb("#3f352b"), rgb("#a79e86")

    def oldbone(P, c):
        g = c.mean(1)
        c = pale * (g / max(g.mean(), 1e-3)).clip(0.12, 1.35)[:, None]
        n = fbm(P, 12, 4, 3)
        c = mix(c, earth, ss(0.44, 0.62, n + 0.15 * ss(0.7, 0.0, P[:, 2])) * 0.8)
        c = mix(c, earth, ss(1.64, 1.59, P[:, 2]) * ss(1.5, 1.55, P[:, 2]) * ss(0.4, 0.55, n + 0.08) * 0.75)
        return mix(c, rgb("#59624a"), ss(0.55, 0.68, fbm(P, 9, 3, 18)) * 0.45)
    for n in ("bones", "skull", "teeth"):
        recolour(part(parts, n), oldbone)
    recolour(part(parts, "skull"), lambda P, c: mix(c, rgb("#0d0a08"), ss(0.0135, 0.0105, np.abs(P[:, 0]) + 0.42 * np.abs(P[:, 2] - 1.652)) * (P[:, 1] < -0.13) * (P[:, 2] < 1.672) * 0.95))
    e = part(parts, "ey")
    Q = S.verts(e)
    for sx in (-1, 1):  # two small, far lights deep in the sockets
        v = Q[:, 0] * sx > 0
        m = Q[v].mean(0)
        Q[v] = m + (Q[v] - m) * 0.5 + V(0, 0.012, 0)
    e.data.vertices.foreach_set("co", Q.astype(np.float32).ravel())
    recolour(e, lambda P, c: np.broadcast_to(WISP * 0.42, c.shape))
    part(parts, "skull")["dense"] = 1.4
    h = V(0, -0.07, 1.68)
    LIN, LIN_D = rgb("#878070"), rgb("#4f483b")
    # The shroud: pulled over the skull and knotted on the crown, wound over the left shoulder, hanging to the shins, rotten through.
    hd = Form()
    hd.ell(h + V(0, 0.03, 0.03), (0.107, 0.13, 0.112), k=0.03)
    hd.chain([h + V(0, 0.045, -0.04), V(0, 0.045, 1.56), V(0, 0.035, 1.47)], [0.1, 0.095, 0.12], k=0.05)
    hd.ell((0.165, 0.02, 1.455), (0.068, 0.085, 0.052), k=0.09, sym=True)
    hd.chain([V(0, 0.02, 1.42), V(0, 0.005, 1.25), V(0, 0.01, 1.05), V(0, 0.015, 0.8), V(0, 0.02, 0.35)], [0.165, 0.18, 0.176, 0.21, 0.28], k=0.07, squash=((0, 1, 0), 0.9))
    s = Sdf()
    wv = folds(9, 0.022, 1.45, 0.75, 51)
    q = lambda P: hd.eval(P) + wv(P)  # noqa: E731
    s.fn(lambda P: np.maximum(q(P), -(q(P) + 0.021)), hd.lo, hd.hi, k=0.004, col=LIN)
    c0 = h + V(0, 0.02, 0.145)  # the knot on the crown and its two ears
    s.ell(c0, (0.03, 0.03, 0.026), k=0.022, col=LIN)
    s.chain([c0, c0 + V(0.03, 0.03, 0.03), c0 + V(0.085, 0.07, 0.0), c0 + V(0.115, 0.1, -0.075), c0 + V(0.11, 0.115, -0.16)], [0.02, 0.017, 0.026, 0.034, 0.026], k=0.012, squash=((1, 0.6, 0), 0.4), col=LIN)
    s.chain([c0, c0 + V(-0.03, 0.02, 0.022), c0 + V(-0.062, 0.035, 0.0)], [0.018, 0.017, 0.014], k=0.012, squash=((0, 1, 0), 0.5), col=LIN)
    s.disp(lambda P: 0.006 * np.sin(np.arctan2(P[..., 0], P[..., 1] - 0.0) * 13 + noise(P, 9, 2) * 5) * ss(1.76, 1.8, P[..., 2]))
    s.disp(crumple(0.006, 9, 5, (1, 1, 0.45)))
    face = lambda P: 0.082 - np.sqrt(((P[..., 0] - h[0]) / 0.96) ** 2 + ((P[..., 2] - h[2] + 0.018) / 1.28) ** 2) - 9 * (P[..., 1] > h[1] - 0.005)  # noqa: E731
    s.clip(face)
    # Open in front from the breast down, slantwise: the ribs, the hollow where a man was.
    s.clip(lambda P: np.where((P[..., 1] < 0.06) & (P[..., 2] < 1.5), 0.02 + 0.075 * ss(1.47, 1.3, P[..., 2]) + 0.1 * ss(1.0, 0.4, P[..., 2]) - np.abs(P[..., 0] + 0.055 - 0.3 * (1.25 - P[..., 2]) * 0.35) + 0.03 * (noise(P, 14, 6) - 0.5), -0.05))
    # The arms come out through it; the right side is gone nearly to the elbow.
    s.clip(lambda P: 0.075 - np.linalg.norm((P - V(-0.285, -0.02, 1.27)) * V(0.8, 1, 0.55), axis=-1))
    s.clip(lambda P: 0.075 - np.linalg.norm((P - V(0.27, -0.06, 1.25)) * V(0.8, 1, 0.55), axis=-1))
    s.clip(lambda P: 0.055 * ss(0.66, 0.72, noise(P * V(1, 1, 0.6), 6, 23)) * (P[..., 2] < 1.38) * (P[..., 2] > 0.4) - 0.01)
    s.clip(rag(0.42, 0.16, 5, 9))

    def linen(P, N, c):
        n = fbm(P, 7, 4, 3)
        c = c * (0.62 + 0.72 * n)[:, None]
        c = mix(c, LIN_D, ss(0.46, 0.66, fbm(P * V(1, 1, 0.5), 8, 4, 8)) * 0.7)
        c = mix(c, rgb("#57604a"), ss(0.56, 0.7, fbm(P, 6, 3, 28)) * 0.4)
        c = mix(c, earth, ss(1.0, 0.35, P[:, 2] + (n - 0.5) * 0.9) * 0.85)
        c = mix(c, earth, ss(0.3, 0.9, N[:, 2]) * ss(0.5, 0.62, fbm(P, 13, 3, 4)) * 0.8)
        c = mix(c, rgb("#4c3a34"), ss(0.13, 0.04, np.linalg.norm(P - V(0.1, -0.1, 1.3), axis=1) + 0.1 * (n - 0.5)) * 0.4)
        return c * (0.85 + 0.3 * noise(P * V(1, 1, 0.2), 70, 2))[:, None]
    parts.append(tidy(S.body("shroud", s, mat("sackcloth"), 0.0085, 30000, linen, uv=4)))
    # Grave ropes: round the hips and the breast, as he was bound; the ends drag.
    ro = Sdf()
    rp = lambda a, z, off=0.012: S.hit(hd, (0, 0.02, z), V(math.sin(a), -math.cos(a), 0), 0.6) + V(math.sin(a), -math.cos(a), 0) * off  # noqa: E731
    for z, t in ((1.03, 0.03), (1.0, -0.02), (1.27, 0.09)):
        ropes(ro, [rp(a, z + t * math.sin(a), 0.016) for a in np.linspace(0, math.tau, 17)], 0.0105, ROPE * 0.8, 55)
    k0 = rp(0.35, 1.0, 0.012)
    ro.ell(k0, 0.021, k=0.006, col=ROPE * 0.8)
    for dx, L in ((0.03, 0.4), (-0.01, 0.28)):
        ropes(ro, [k0, k0 + V(dx, -0.03, -L * 0.5), k0 + V(dx * 1.7, -0.03, -L)], 0.009, ROPE * 0.8, 60)
    parts.append(S.body("ropes", ro, mat("cloth"), 0.0064, 6000, PF.dirt(0, 2), uv=6))
    # Earth he brought up with him, and what grew in it.
    cl = Sdf()
    for x, y, z, r in ((0.16, 0.03, 1.525, 0.05), (0.22, 0.05, 1.49, 0.04), (0.1, 0.09, 1.53, 0.045), (-0.17, 0.05, 1.52, 0.042), (-0.21, 0.02, 1.49, 0.03), (0.02, 0.11, 1.815, 0.0), (0.0, 0.03, 1.1, 0.055), (0.03, 0.04, 1.06, 0.05)):
        if r:
            cl.ell((x, y, z), (r, r, r * 0.6), k=0.025, col=earth)
    cl.disp(lambda P: (fbm(P, 24, 4, 3) - 0.5) * 0.032)
    parts.append(S.body("earth", cl, mat("earth"), 0.0075, 4000, lambda P, N, c: c * (0.45 + 1.1 * fbm(P, 30, 4, 2))[:, None], uv=5))
    rt = []

    def root(pts, r0):
        pts = S.spline([V(*p) for p in pts], 5)
        pts = [p + V(*rng.normal(0, 0.006, 3)) for p in pts]
        rt.append((pts, list(np.linspace(r0, 0.0012, len(pts))), rgb("#352b22"), rgb("#75685a")))
        for j in range(3, len(pts) - 2, 3):
            d = nrm(pts[j] - pts[j - 1]) + V(*rng.normal(0, 0.6, 3)) - V(0, 0, 0.4)
            L = rng.uniform(0.05, 0.12)
            rt.append(([pts[j], pts[j] + d * L * 0.5, pts[j] + d * L - V(0, 0, 0.03)], [r0 * 0.4, r0 * 0.3, 0.0007], rgb("#352b22"), rgb("#75685a")))
    root([(0.2, 0.03, 1.5), (0.13, -0.1, 1.44), (0.03, -0.135, 1.34), (-0.05, -0.12, 1.22), (-0.09, -0.12, 1.08), (-0.1, -0.14, 0.92)], 0.0105)
    root([(0.16, 0.06, 1.52), (0.26, 0.0, 1.38), (0.3, 0.05, 1.25), (0.27, -0.06, 1.16), (0.25, -0.17, 1.17)], 0.009)
    root([(-0.19, 0.04, 1.5), (-0.27, 0.09, 1.38), (-0.285, 0.04, 1.25), (-0.33, 0.06, 1.16), (-0.33, -0.05, 1.06)], 0.008)
    root([(0.08, 0.1, 1.53), (0.03, 0.17, 1.4), (-0.05, 0.19, 1.2), (-0.04, 0.2, 1.0), (0.03, 0.22, 0.75)], 0.011)
    root([(0.0, 0.0, 1.1), (0.05, -0.08, 0.98), (0.09, -0.06, 0.8), (0.11, -0.12, 0.6), (0.15, -0.11, 0.42), (0.13, -0.1, 0.25)], 0.0095)
    parts.append(S.spikes("roots", rt, mat("wood"), 5, 1))
    gr = []
    for p, n in (((0.17, 0.03, 1.545), 13), ((0.1, 0.09, 1.55), 9), ((-0.18, 0.04, 1.54), 8)):
        for _ in range(n):  # thin churchyard grass, blind and pale
            d = nrm(V(rng.normal(0, 0.45), rng.normal(0, 0.45), 1))
            L = rng.uniform(0.06, 0.13)
            q0 = V(*p) + V(rng.normal(0, 0.025), rng.normal(0, 0.025), 0)
            cc = rgb(("#7c8468", "#66704f", "#9a9c82")[rng.integers(3)])
            gr.append(([q0, q0 + d * L * 0.55, q0 + d * L + V(d[0], d[1], -0.3) * L * 0.4], 0.0085, V(*rng.normal(0, 1, 3)), cc * 0.5, cc))
    parts.append(locks("grass", gr, m="leaf"))
    parts += spade(SW_GRIP, SW_AX)
    want(parts, bones=6200, skull=2000, teeth=0, ey=160, shroud=4600, ropes=650, earth=600, roots=0, spade=420, spade_iron=460)
    for n in ("teeth", "roots"):
        keep(part(parts, n))
    return parts


# ------------------------------------------------------------------ the list

FOLK = {"hexed_farmer": hexed_farmer, "hexed_reaper": hexed_reaper, "hexed_miller": hexed_miller, "hedge_witch": hedge_witch, "witch_matron": witch_matron, "shroud_walker": shroud_walker}
TRIS = {"hexed_farmer": 15300, "hexed_reaper": 18000, "hexed_miller": 20000, "hedge_witch": 19000, "witch_matron": 22500, "shroud_walker": 17000}
REACH = {"hexed_miller": 0.013}
FACE = {"hexed_farmer": (0, -0.22, 1.48, 0.27), "hexed_reaper": (0, -0.13, 1.88, 0.36), "hexed_miller": (0, -0.27, 2.0, 0.36), "hedge_witch": (0, -0.22, 1.22, 0.24), "witch_matron": (0, -0.12, 1.8, 0.26), "shroud_walker": (0, -0.08, 1.68, 0.23)}
C.CREATURES.update({n: (f, 1) for n, f in FOLK.items()})
G.GAME.update({n: (n, TRIS[n], 2048, REACH.get(n, 0.009)) for n in FOLK})
C.VIEWS.update({n: (-28, 8) for n in FOLK})
PF.FACE.update(FACE)


def look(n, folder, views):
    """Pictures of the detailed model."""
    os.makedirs(folder, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts = FOLK[n]()
    print("PARTS", {p.name: G.tris(p) for p in parts})
    ob = S.join(n, parts)
    P = S.verts(ob)
    lo, hi = P.min(0), P.max(0)
    print("SIZE", n, lo.round(2), hi.round(2))
    sc, cam = C.studio((640, 640), 12, extent=float(np.linalg.norm(hi - lo)) / 2 * 1.1, centre=(lo + hi) / 2)
    PF.evening(sc)
    c = np.array(FACE[n], np.float32)
    face = P[np.linalg.norm(P - c[:3], axis=1) < c[3]]
    out = []
    for v, Q, y, p in (("a", P, -28, 8), ("b", P, 145, 14), ("c", face, -26, 5), ("d", P, 90, 5), ("e", P, 0, 4), ("f", P, -25, 50), ("g", face, 0, 0), ("h", face, 70, 5), ("i", face, -20, 48)):
        if v in views:
            C.fit(sc, cam, Q, y, p, margin=1.06)
            out.append(PF.pixels(sc, os.path.join(folder, n + "_tmp.png")))
    PF.sheet(out, min(3, len(out)), os.path.join(folder, n + "_look.jpg"))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = lambda k, d=None: next((a[len(k) + 1:] for a in argv if a.startswith(k + "=")), d)  # noqa: E731
    ids = opt("only", ",".join(FOLK)).split(",")
    if opt("look"):
        for n in ids:
            look(n, opt("look"), opt("views", "a,b,c,d,e,f").split(","))
        return
    sys.modules["gloam_folk"] = sys.modules[__name__]  # one and the same module for the rig, its wrappers put on once
    import gloam_folk_rig  # noqa: F401
    tmp = bpy.app.tempdir
    if opt("overview"):
        return PF.overview(opt("overview"), ids, tmp)
    if opt("poses"):
        return PF.sheet([c for n in ids for c in PF.shots(n, tmp, 300, PF.POSES, False)], len(PF.POSES), opt("poses"))
    for n in ids:
        if "check" in argv:
            gloam_folk_rig.check(n)
            continue
        if "rig" in argv:
            R.rig(n)
        elif not opt("shots"):
            G.make(n)
        if opt("shots"):
            os.makedirs(opt("shots"), exist_ok=True)
            PF.shots(n, opt("shots"))


if __name__ == "__main__":
    main()

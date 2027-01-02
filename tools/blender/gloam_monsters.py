"""The monsters of the Gloamfields (docs/gloam/GLOAM_PLAN.md), sculpted like creatures.py, elites.py and plains_monsters.py:

  field_scarecrow   straw and sacking, the crossbar still through its sleeves; one leg is its old pole, one a bundle of twigs; sickles for hands
  harvest_effigy    wicker giant, 4.5 m: sheaves for shoulders, a cage for a chest, candles burning deep inside it
  pumpkin_head      lean body of twisted vines, a mantle of leaves, a hollow carved slate-green pumpkin with a candle in it
  gourd_crawler     a ribbed, warty gourd on six root legs; its upper half opens on a mouth full of teeth
  mandrake          knee-high shrieking root-man with leaves for hair

Look (keeps the built model as <dir>/<id>.blend):  tools/blender/blend.sh tools/blender/gloam_monsters.py look=/dir only=mandrake [views=a,b,f,t] [pose=idle:0,attack:0.5] [cached]
Game version:   tools/blender/blend.sh tools/blender/gloam_monsters.py only=mandrake [from=/dir]     (from = bake the kept .blend)
Bones and clips again:  tools/blender/blend.sh tools/blender/gloam_monsters.py rig [only=mandrake]
Pictures of the finished file:  ... shots=/dir [only=...] [frames=walk:0:75:6,die:1:40:28]    (clip : share : yaw : pitch)
Sheet of poses:  ... poses=/abs/monsters_poses.jpg
  -> assets/source_models/creatures/<id>.gltf. Every part keeps its name into the finished file (mesh extras "parts"): the rules in
gloam_monsters_rig.py say part by part what moves with what, for the detailed model and for the light one alike."""
import json
import math
import os
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import plains_folk as PF  # noqa: E402  (cloth, locks, blades, ropes, pictures)
from plains_folk import C, G, S, locks, recolour, ropes, rusted, steel, tidy, wrap  # noqa: E402
from plains_monsters import Tufts, limb, twigs  # noqa: E402,F401
from arms3d import frame  # noqa: E402
from creatures import DARK, folds, mix, rag  # noqa: E402
from sculpt import Sdf, V, fbm, lerp, noise, nrm, rgb, rot, smoothstep as ss  # noqa: E402
import gloam_monsters_rig as GR  # noqa: E402

mat = PF.mat
C.MATS["sackcloth"] = ("cloth", 0.95, 0.0, 0.0, True)
C.MATS["rind"] = ("none", 0.84, 0.0, 0.0, False)
C.MATS["flesh"] = ("skin", 0.55, 0.0, 0.0, False)
C.MATS["root"] = ("skin", 0.86, 0.0, 0.0, False)
C.MATS["foliole"] = ("none", 0.8, 0.0, 0.0, False)
C.MATS["wax"] = ("none", 0.5, 0.0, 0.0, False)

HOME, HOME_D, HOME_L = rgb("#7d7364"), rgb("#4b443b"), rgb("#978d7b")
SACK, SACK_D = rgb("#978969"), rgb("#574c39")
SLATE, BLOOD, MAUVE = rgb("#4b5255"), rgb("#5c3630"), rgb("#5f545b")
ROPE = rgb("#80765c")
WOOD, WOOD_D = rgb("#7a6f60"), rgb("#332d27")
IRON = rgb("#565656")
MUD = rgb("#28231d")
MOSS = rgb("#46553a")
STRAW = [rgb(x) for x in ("#8f8b68", "#757854", "#a09a78", "#5e6346", "#6f6a4c")]
LEAF = [rgb(x) for x in ("#465c3c", "#54693c", "#3b5038", "#5f7550", "#4b6448")]
CANDLE, CANDLE_L = rgb("#ff9a3c"), rgb("#ffd890")


# ------------------------------------------------------------------ small helpers

def named(ob, tris=None, dense=None, keep=False):
    """tris = how many triangles it gets in the game; dense = its share of the picture against the others."""
    if tris:
        ob["want"] = int(tris)
    if dense:
        ob["dense"] = float(dense)
    if keep:
        ob["keep"] = 1
    return ob


def crumple(amp=0.005, f=9.0, seed=0, flat=(1, 1, 1)):
    return lambda P: amp * ((np.abs(noise(P * V(*flat), f, seed) - 0.5) * 2) ** 0.7 - 0.5) + amp * 0.5 * (np.abs(noise(P * V(*flat), f * 2.3, seed + 3) - 0.5) * 2 - 0.5)


class Patches:
    """Sewn-on pieces of other cloth: (point, outward direction, turn in degrees, half width, half height, colour). As in gloam_folk.py."""

    def __init__(self, items, thread=HOME_L):
        self.items, self.thread = [], thread
        for c, n, turn, w, h, col in items:
            z = nrm(V(*n))
            up = V(0, 0, 1) - z * z[2]
            up = nrm(up) if np.linalg.norm(up) > 0.1 else V(0, -1, 0)
            sd = np.cross(up, z)
            a = math.radians(turn)
            self.items.append((V(*c), np.stack([sd * math.cos(a) + up * math.sin(a), up * math.cos(a) - sd * math.sin(a), z], 1), w, h, np.array(col)))

    def edge(self, P, it):
        c, M, w, h, _ = it
        q = (P - c) @ M
        return np.maximum(np.maximum(np.abs(q[..., 0]) - w, np.abs(q[..., 1]) - h) + 0.007 * (noise(P, 30, 5) - 0.5), np.abs(q[..., 2]) - 0.075), q

    def bump(self, P):
        d = np.zeros(P.shape[:-1], np.float32)
        for it in self.items:
            d = np.minimum(d, -0.0045 * ss(0.002, -0.003, self.edge(P, it)[0]))
        return d

    def paint(self, P, N, c):
        for it in self.items:
            e, q = self.edge(P, it)
            face = (N @ it[1][:, 2]) > 0.15
            c = mix(c, it[4] * (0.75 + 0.5 * noise(P, 13, 7))[:, None], ss(0.001, -0.002, e) * face)
            c = mix(c, c * 0.35, ss(0.005, 0.0, np.abs(e)) * face * 0.7)
            along = np.where(np.abs(q[:, 0]) * it[3] > np.abs(q[:, 1]) * it[2], q[:, 1], q[:, 0])
            c = mix(c, self.thread * 1.15, ((np.abs(np.mod(along / 0.019, 1) - 0.5) < 0.17) & (np.abs(e + 0.003) < 0.0085)) * face * 0.85)
        return c


NONE = Patches([])


def homespun(pt=NONE, z=0.45, seed=0, fade=HOME_L, hem=None):
    """Undyed cloth: uneven, faded, blotted, wet and earthy below."""
    def f(P, N, c):
        n = fbm(P, 7, 4, seed)
        c = c * (0.68 + 0.64 * n)[:, None]
        c = mix(c, np.asarray(fade), ss(0.5, 0.72, fbm(P, 5, 3, seed + 5)) * 0.4)
        c = mix(c, c * 0.45, ss(0.54, 0.72, fbm(P + 5, 8, 4, seed + 9)) * 0.55)
        c = pt.paint(P, N, c)
        c = c * (0.86 + 0.28 * noise(P * V(1, 1, 0.3), 60, seed + 2))[:, None]
        if hem is not None:
            c = mix(c, MUD, ss(hem + 0.16, hem - 0.02, P[:, 2] + 0.12 * (n - 0.5)) * 0.7)
        return mix(c, MUD, ss(z, 0.0, P[:, 2] + (n - 0.5) * 0.25) * 0.6)
    return f


def grain(seed=2, wet=0.6, axis=(1, 1, 0.12), moss=0.0, mud=0.0):
    """Old wood out in the rain."""
    def f(P, N, c):
        n = noise(P * V(*axis), 70, seed)
        c = c * (0.5 + 0.8 * n)[:, None]
        c = mix(c, WOOD_D, ss(0.45, 0.7, fbm(P, 6, 3, seed + 4)) * wet)
        c = mix(c, WOOD_D * 0.5, ss(0.03, 0.0, np.abs(fbm(P * V(*axis), 22, 3, seed + 9) - 0.5)) * 0.8)
        if moss:
            c = mix(c, MOSS, ss(0.1, 0.8, N[:, 2]) * ss(0.44, 0.58, fbm(P, 9, 3, seed + 6)) * moss)
        if mud:
            c = mix(c, MUD * 0.8, ss(mud, mud * 0.3, P[:, 2] + 0.1 * (fbm(P, 9, 3, 2) - 0.5)) * 0.85)
        return c
    return f


def straw(it, p, d, n, L, spread, rng, w=0.011, sag=0.35, r=0.02, pal=STRAW, light=1.0):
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
        c = pal[rng.integers(len(pal))] * rng.uniform(0.75, 1.15) * light
        it.append(([q - e * 0.02, q + e * l * 0.5 + side * 0.4 - V(0, 0, sag * l * 0.12), q + e * l + side - V(0, 0, sag * l * 0.55)], w * rng.uniform(0.7, 1.3), nrm(o + V(*rng.normal(0, 0.5, 3)) + V(0, 0, 0.2)), c * 0.5, c))


def ring_straw(it, c, d, r, n, L, flare, rng, w=0.011, sag=0.5, pal=STRAW, light=1.0):
    """Straw all round a cuff or a collar: c = middle, d = the way it points."""
    c, d = V(*c), nrm(V(*d))
    M = frame(d)
    r = np.broadcast_to(r, 2)
    for i in range(n):
        a = (i + rng.uniform(-0.4, 0.4)) * math.tau / n
        o = M @ V(math.cos(a), math.sin(a), 0)
        q = c + M @ V(math.cos(a) * r[0], math.sin(a) * r[1], 0)
        e = nrm(d + o * flare * rng.uniform(0.5, 1.5) + V(*rng.normal(0, 0.12, 3)))
        l = L * rng.uniform(0.35, 1.35)
        cc = pal[rng.integers(len(pal))] * rng.uniform(0.75, 1.15) * light
        it.append(([q - d * 0.02, q + e * l * 0.5, q + e * l - V(0, 0, sag * l * 0.4)], w * rng.uniform(0.7, 1.35), nrm(o + d * 0.2), cc * 0.5, cc))


class Form(Sdf):
    """A field that knows how far it reaches (for clothes made from it)."""
    @property
    def lo(self):
        return np.min([o[2] for o in self.ops if o[2] is not None], 0) - 0.05

    @property
    def hi(self):
        return np.max([o[3] for o in self.ops if o[3] is not None], 0) + 0.05


def smock(o, top, hem, waist, n=9, amp=0.012, t=0.014, seed=0, torn=0.03, col=HOME, split=None):
    """Cloth over the field `o`: solid above the waist, hanging hollow below it, a ragged hem."""
    s = Sdf()
    wave = folds(n, amp, waist + 0.1, hem + 0.05, seed)
    q = lambda P: o.eval(P) + wave(P)  # noqa: E731
    s.fn(lambda P: np.maximum(q(P), -(q(P) + t * 2) * (P[..., 2] < waist) - 9 * (P[..., 2] >= waist)), o.lo, o.hi, k=0.004, col=col)
    s.clip(lambda P: P[..., 2] - top)
    s.clip(rag(hem, torn, 6, seed + 3))
    if split:
        s.clip(split)
    return s


def poly(x, z, pts):
    """Signed distance to a flat outline."""
    d, s = np.full(x.shape, 1e9, np.float32), np.ones(x.shape, np.float32)
    n = len(pts)
    for i in range(n):
        (ax, az), (bx, bz) = pts[i], pts[i - 1]
        ex, ez, wx, wz = bx - ax, bz - az, x - ax, z - az
        t = np.clip((wx * ex + wz * ez) / (ex * ex + ez * ez + 1e-12), 0, 1)
        d = np.minimum(d, (wx - ex * t) ** 2 + (wz - ez * t) ** 2)
        a, b, c = z >= az, z < bz, ex * wz > ez * wx
        s = np.where((a & b & c) | (~a & ~b & ~c), -s, s)
    return s * np.sqrt(d)


def foils(name, items, m="foliole", tris=None, dense=None):
    """Broad leaves with a skin above and one below, veins in the paint. items: (foot, direction, face, length, half width, colour, droop, cup, shape, seed)
    shape: 'gourd' = round, five lobes; 'lance' = long and crinkled. The game gets each leaf from the same surface with fewer points."""
    def surface(it, nu, nv):
        p, d, up, L, W, col, droop, cup, shape, seed = it
        g = np.random.default_rng(seed)
        d = nrm(V(*d))
        sd = nrm(np.cross(d, V(*up)))
        n = np.cross(sd, d)
        u, v = np.meshgrid(np.array(nu), np.array(nv), indexing="ij")
        if shape == "gourd":
            half = np.interp(u, (0, 0.06, 0.18, 0.3, 0.42, 0.55, 0.66, 0.78, 0.9, 1), (0.10, 0.72, 0.98, 0.8, 1.05, 0.98, 0.7, 0.62, 0.34, 0.03))
            back = -0.24 * np.abs(v) ** 1.4 * ss(0.4, 0.0, u)  # the two ears beside the stalk
        else:
            half = np.interp(u, (0, 0.12, 0.35, 0.6, 0.82, 1), (0.16, 0.34, 0.86, 1.0, 0.62, 0.03))
            back = 0 * u
        ph = g.uniform(0, 6, 3)
        k = 7 if shape == "gourd" else 12
        rib = np.abs(((u - 0.35 * np.abs(v)) * k + 0.25) % 1 - 0.5) * 2  # 0 on a side vein, 1 between two
        wave = 0.13 * W * np.abs(v) ** 1.5 * np.sin(u * 13 + ph[0] + np.sign(v) * 1.3) + 0.07 * W * np.sin(u * 5 + ph[1]) + 0.05 * W * np.sqrt(np.clip(rib, 0, 1)) * ss(0.0, 0.3, np.abs(v)) - 0.05 * W * ss(0.12, 0.0, np.abs(v))
        bend = u * u
        P = V(*p) + d * ((u + back) * L)[..., None] + sd * (half * v * W)[..., None] + n * (cup * W * np.abs(v) ** 1.3 + wave)[..., None] + V(0, 0, -1) * (droop * L * bend)[..., None]
        P = P + sd * (0.12 * L * math.sin(ph[2]) * bend)[..., None]
        # paint: pale midrib, side veins, dark between, dry and bitten at the rim
        vein = np.maximum(ss(0.1, 0.02, np.abs(v)), 0.75 * ss(0.3, 0.06, rib) * ss(1.0, 0.7, np.abs(v)))
        n_ = fbm(P.astype(np.float32), 16, 3, int(seed) % 7)
        c = np.asarray(col) * V(0.74, 0.70, 0.56) * (0.42 + 0.85 * n_ + 0.14 * u)[..., None]
        c = c * (1.12 - 0.3 * rib)[..., None]
        c = mix(c, np.asarray(col) * 1.2 + 0.02, vein * 0.6)
        c = mix(c, rgb("#4a4230"), ss(0.72, 1.0, np.maximum(np.abs(v), u * 0.95) + 0.7 * (n_ - 0.5)) * 0.8)
        c = mix(c, rgb("#37301f"), ss(0.6, 0.72, fbm(P.astype(np.float32) * 1.0, 13, 3, 9 + int(seed) % 4)) * 0.75)
        c = mix(c, rgb("#8d9684"), ss(0.56, 0.68, fbm(P.astype(np.float32), 24, 2, 3 + int(seed) % 5)) * 0.3)  # mildew
        return P, c

    def build(nm, U, W_, thick=0.0035):
        Vt, Fc, Ct = [], [], []
        nu, nv = len(U), len(W_)
        k = np.arange(nu * nv).reshape(nu, nv)
        q = np.stack([k[:-1, :-1], k[1:, :-1], k[1:, 1:], k[:-1, 1:]], -1).reshape(-1, 4)
        b = 0
        for it in items:
            P, c = surface(it, U, W_)
            n = nrm(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
            t = min(thick, it[3] * 0.02)
            Vt += [(P + n * t).reshape(-1, 3), (P - n * t).reshape(-1, 3)]
            Ct += [c.reshape(-1, 3), (c * 0.62 + 0.012).reshape(-1, 3)]
            Fc += [q + b, q[:, ::-1] + b + nu * nv]
            b += 2 * nu * nv
        Vt = np.concatenate(Vt)
        ob = S.to_object(nm, Vt, np.concatenate(Fc), mat(m), np.clip(np.concatenate(Ct), 0, 1), Vt[:, :2] * 4)
        gu, gv = np.meshgrid(np.arange(nu) / (nu - 1) if nu > 9 else np.array(U), np.array(W_), indexing="ij")
        for k_, a in (("lf", np.repeat(np.arange(len(items) * 2), nu * nv)), ("lu", np.tile(gu.ravel(), len(items) * 2)), ("lv", np.tile(gv.ravel(), len(items) * 2))):  # which leaf (and side), where on it
            ob.data.attributes.new(k_, "FLOAT", "POINT").data.foreach_set("value", a.astype(np.float32))
        ob["grid"] = [nu, nv]
        return ob
    gourd = any(i[8] == "gourd" for i in items)
    hi = build(name, np.linspace(0, 1, 43), np.linspace(-1, 1, 27))
    lo = build("low_" + name, (0, 0.18, 0.42, 0.66, 1) if gourd else (0, 0.3, 0.6, 0.82, 1), (-1, 0, 1))
    hi["low"] = lo.name
    return named(hi, dense=dense)


FIRE = rgb("#ffb050")  # candle light on what stands round it, as on the kit's carved lanterns


def ember(ob, f):
    """What the part gives off as light in the game: f(P, N) -> colour. Baked by itself into the glow picture (fire)."""
    n = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.vertices.foreach_get("normal", n)
    c = np.clip(f(S.verts(ob), n.reshape(-1, 3)), 0, 1)
    a = ob.data.attributes.get("ember") or ob.data.attributes.new("ember", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.concatenate([c, np.ones((len(c), 1))], 1).astype(np.float32).ravel())
    return ob


def fire(name, pairs, solid, size, reach):
    """The glow picture again, from what `ember` said; parts of the material glow burn in their own colour."""
    for hi in solid:
        me = hi.data
        c = np.zeros(len(me.vertices) * 4, np.float32)
        if "ember" in me.attributes:
            me.attributes["ember"].data.foreach_get("color", c)
        elif me.materials[0].name == "glow":
            me.color_attributes["Color"].data.foreach_get("color", c)
        S.set_colour(me, c.reshape(-1, 4)[:, :3])
        me.materials.clear()
        me.materials.append(mat("glow"))
        me.polygons.foreach_set("material_index", np.zeros(len(me.polygons), np.int32))
    for lo, _ in pairs:
        lo.data.materials.clear()  # else it bakes into the picture of the first round
    was, G.PASSES = G.PASSES, ("glow",)
    try:
        im = G.bake(name, pairs, size, reach)["glow"]
    finally:
        G.PASSES = was
    a = np.empty(len(im.pixels), np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(-1, 4)[:, :3].max(1)
    print("FIRE %s: %.2f %% of the picture glows, brightest %.2f" % (name, 100 * (a > 0.1).mean(), a.max()), flush=True)
    assert a.max() > 0.5, "the glow picture is black"
    return im


def shell_of(name, ob, inside, by, col="#9c6a34"):
    """The faces of ob whose points are all `inside`, lifted by `by`: a skin that can go dark by itself."""
    P = S.verts(ob)
    n = np.empty(len(P) * 3, np.float32)
    ob.data.vertices.foreach_get("normal", n)
    n = n.reshape(-1, 3)
    ob.data.calc_loop_triangles()
    F = np.empty(len(ob.data.loop_triangles) * 3, np.int32)
    ob.data.loop_triangles.foreach_get("vertices", F)
    F = F.reshape(-1, 3)
    F = F[inside(P[F].mean(1))]
    use, F = np.unique(F, return_inverse=True)
    F = F.reshape(-1, 3)
    return S.to_object(name, P[use] + n[use] * by, F, mat("rind"), np.tile(rgb(col), (len(use), 1)), P[use][:, :2] * 4, normals=n[use])


def sheetgrid(name, surf, paint, m, hi, lo, thick=0.0, dense=None):
    """A bent sheet P = surf(u 0..1, v -1..1) with paint(P, N); thick = it has two sides. The light one has the points lo = (us, vs)."""
    def build(nm, U, W_):
        nu, nv = len(U), len(W_)
        u, v = np.meshgrid(np.array(U), np.array(W_), indexing="ij")
        P = surf(u, v).astype(np.float32)
        N = nrm(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)))
        k = np.arange(nu * nv).reshape(nu, nv)
        q = np.stack([k[:-1, :-1], k[1:, :-1], k[1:, 1:], k[:-1, 1:]], -1).reshape(-1, 4)
        V_, F_, n_ = [(P + N * thick / 2).reshape(-1, 3)], [q], [N.reshape(-1, 3)]
        if thick:
            V_, F_, n_ = V_ + [(P - N * thick / 2).reshape(-1, 3)], F_ + [q[:, ::-1] + nu * nv], n_ + [-n_[0]]
        V_, n_ = np.concatenate(V_), np.concatenate(n_)
        ob = S.to_object(nm, V_, np.concatenate(F_), mat(m), np.clip(paint(V_, n_), 0, 1), V_[:, :2] * 4)
        sides = 2 if thick else 1
        gu, gv = np.meshgrid(np.linspace(0, 1, nu) if nm == name else np.array(U), np.array(W_), indexing="ij")
        for k_, a in (("lf", np.repeat(np.arange(sides), nu * nv)), ("lu", np.tile(gu.ravel(), sides)), ("lv", np.tile(gv.ravel(), sides))):
            ob.data.attributes.new(k_, "FLOAT", "POINT").data.foreach_set("value", a.astype(np.float32))
        ob["grid"] = [nu, nv]
        return ob
    ob = build(name, np.linspace(0, 1, hi[0]), np.linspace(-1, 1, hi[1]))
    ob["low"] = build("low_" + name, *lo).name
    return named(ob, dense=dense)


def tube(name, items, m, seg=5, steps=3, tris=None, dense=None):
    return named(S.spikes(name, items, mat(m), seg, steps), tris, dense, keep=tris is None)


def flame(p, h=0.09, r=0.022):
    p = V(*p)
    return ([p, p + V(0, 0, h * 0.28), p + V(r * 0.15, 0, h * 0.62), p + V(r * 0.05, 0, h)], [r * 0.55, r, r * 0.55, 0.0008], CANDLE_L, CANDLE)


def tufted(T, name):
    return T.build(name)


# ------------------------------------------------------------------ the scarecrow

def sickle(sd, sx, w):
    """In place of a hand: an old sickle tied to the wrist. Along the arm (sx, 0, 0), its blade falls. w = the wrist."""
    q = lambda x, y, z: w + V(sx * x, y, z)  # noqa: E731
    h = Sdf()
    h.chain([q(-0.1, 0, 0.0), q(0.03, 0, 0.004), q(0.13, 0, -0.002)], [0.016, 0.0185, 0.0165], k=0.006, col=WOOD * 0.8)
    h.ell(q(0.135, 0, -0.002), (0.012, 0.022, 0.022), k=0.004, col=WOOD * 0.7)
    big = 1.0 if sx > 0 else 1.18
    ang = np.radians(np.array([100, 72, 40, 8, -26, -62, -96]) if sx > 0 else np.array([100, 72, 40, 8, -26, -66, -108]))
    r1 = np.array([0.2, 0.208, 0.214, 0.216, 0.214, 0.208, 0.198]) * big
    r0 = np.array([0.178, 0.168, 0.16, 0.158, 0.164, 0.176, 0.196]) * big
    c = V(0.165, 0, -0.195 * big + 0.01)
    back = [q(c[0] + math.cos(a) * r * 0.92, 0, c[2] + math.sin(a) * r) for a, r in zip(ang, r1)]
    edge = [q(c[0] + math.cos(a) * r * 0.92, 0, c[2] + math.sin(a) * r) for a, r in zip(ang, r0)]
    bl = steel("blade" + sd, back, edge, V(0, 1, 0), 0.007, rgb("#3d3f40"), rgb("#8f9490"), seed=5 + sx, chips=0.25, span=5)
    recolour(bl, lambda P, c: mix(c, rgb("#59402f"), ss(0.44, 0.6, fbm(P, 14, 4, 3)) * 0.75))
    t = Sdf()
    wrap(t, q(-0.085, 0, 0), q(0.02, 0, 0), 0.031, ROPE, 6, 0.3)
    wrap(t, q(0.1, 0, 0), q(0.13, 0, 0), 0.021, IRON * 0.8, 2, 0.3)
    k = q(-0.03, -0.034, 0.0)
    for dx, L in ((0.012, 0.13), (-0.02, 0.09)):
        ropes(t, [k, k + V(dx, -0.012, -L * 0.5), k + V(dx * 1.6, 0.0, -L)], 0.006, ROPE, 80)
    return [named(S.body("haft" + sd, h, mat("wood"), 0.0055, 2500, grain(3, 0.5, (0.12, 1, 1)), uv=6), 150), named(bl, dense=1.2), named(S.body("tie" + sd, t, mat("cloth"), 0.0052, 5000, PF.dirt(0, 3), uv=7), 380)]


def field_scarecrow():
    rng = np.random.default_rng(601)
    B = GR.SCARE
    COAT, SLEEVE = rgb("#55584d"), rgb("#6d6556")
    parts = []
    # The old crossbar, still lashed to what is left of the pole.
    BZ, BY = B["bar"][2], B["bar"][1]
    b = Sdf()
    b.chain([(-0.74, BY, BZ - 0.004), (-0.4, BY + 0.006, BZ + 0.008), (0, BY, BZ), (0.38, BY - 0.008, BZ - 0.01), (0.7, BY, BZ + 0.004)], [0.029, 0.034, 0.037, 0.034, 0.03], k=0.006, col=WOOD)
    b.cone((0, BY + 0.05, BZ - 0.35), (0.0, BY + 0.045, BZ + 0.2), 0.036, 0.032, k=0.006, col=WOOD * 0.9)
    b.fn(lambda P: (0.72 - np.abs(P[..., 0]) - 0.05 * noise(P * V(0.1, 1, 1), 38, 3)), (0.62, BY - 0.06, BZ - 0.06), (0.86, BY + 0.06, BZ + 0.06), k=0.004, mode="-")
    b.fn(lambda P: (0.76 - np.abs(P[..., 0]) - 0.07 * noise(P * V(0.1, 1, 1), 38, 5)), (-0.86, BY - 0.06, BZ - 0.06), (-0.64, BY + 0.06, BZ + 0.06), k=0.004, mode="-")
    b.disp(lambda P: 0.004 * (fbm(P * V(0.15, 1, 1), 60, 2, 2) - 0.5))
    parts.append(named(S.body("bar", b, mat("wood"), 0.0068, 9000, grain(4, 0.5, (0.12, 1, 1), 0.8), uv=5), 420))
    lash = Sdf()
    for sg in (-1, 1):
        for i in range(3):
            o = (i - 1) * 0.024
            c0 = V(o, BY + 0.024, BZ - sg * o)
            M = rot(y=sg * 45)
            q = [c0 + M @ V(math.cos(a) * 0.056, math.sin(a) * 0.064, 0) for a in np.linspace(0, math.tau, 9)]
            ropes(lash, q, 0.0085, ROPE, 70)
    parts.append(named(S.body("lash", lash, mat("cloth"), 0.0062, 7000, PF.dirt(0, 2), uv=6), 420))
    # Coat: a stuffed trunk, long torn tails, open in front over sacking.
    o = Form()
    o.chain([(0, 0.0, 1.66), (0, 0.0, 1.54), (0.005, 0.015, 1.34), (0, 0.02, 1.12), (0, 0.03, 0.9), (0, 0.055, 0.42)], [0.105, 0.155, 0.158, 0.138, 0.178, 0.27], k=0.05, squash=((0, 1, 0), 0.82))
    for sx in (-1, 1):
        o.cone((sx * 0.06, 0.04, BZ - 0.03), (sx * 0.185, BY - 0.005, BZ), 0.1, 0.082, k=0.05)
    pt = Patches([((0.12, -0.13, 1.2), (0.35, -1, 0), 8, 0.052, 0.06, BLOOD), ((-0.1, -0.12, 1.42), (-0.4, -1, 0.1), -14, 0.045, 0.05, SACK * 0.9), ((-0.2, -0.13, 0.76), (-0.8, -1, 0), 6, 0.06, 0.08, SLATE), ((0.08, 0.17, 1.34), (0.3, 1, 0), 10, 0.075, 0.08, HOME),
                  ((-0.12, 0.25, 0.78), (-0.4, 1, 0), -7, 0.07, 0.07, SACK * 0.8), ((0.25, 0.1, 0.7), (1, 0.3, 0), 5, 0.055, 0.075, HOME_D)])
    gap = lambda P: np.where((P[..., 1] < 0.0) & (P[..., 2] < 1.08), 0.01 + 0.2 * np.clip(1.08 - P[..., 2], 0, 1) - np.abs(P[..., 0] + 0.02), -0.05)  # noqa: E731
    o.disp(crumple(0.026, 7.5, 4, (1, 1, 0.45)))
    s = smock(o, 1.665, 0.43, 1.06, 8, 0.032, 0.0125, 21, 0.14, COAT, gap)
    s.disp(pt.bump)
    s.ell((-0.02, -0.19, 1.36), (0.05, 0.085, 0.16), rot(y=-6), k=0.02, mode="-")  # it gapes where the stuffing came out
    cpaint = homespun(pt, 0.3, 21, fade=rgb("#74735f"), hem=0.42)

    def coat(P, N, c):
        c = cpaint(P, N, c)
        c = mix(c, rgb("#19150f"), ss(0.07, 0.035, np.linalg.norm((P - V(-0.02, -0.12, 1.36)) * V(1, 0.5, 0.36), axis=1)) * (P[:, 1] < -0.02) * 0.85)
        return mix(c, MOSS, ss(0.3, 0.9, N[:, 2]) * ss(0.5, 0.62, fbm(P, 9, 3, 5)) * 0.4)
    parts.append(named(tidy(S.body("coat", s, mat("cloth"), 0.0088, 30000, coat, uv=4)), 4200))
    # Sleeves on the bar: one of the coat, one of an older sack, both torn open at the elbow.
    for sd, sx, col in (("L", 1, SACK * 0.82), ("R", -1, SLEEVE)):
        el, wr = B["el"], B["wr"]
        q = lambda x, z=0.0, y=0.0: V(sx * x, BY + y, BZ + z)  # noqa: E731
        up = Sdf()
        up.chain([q(0.13, -0.005), q(0.27, -0.03), q(0.41, -0.034), q(el - 0.015, -0.012)], [0.086, 0.081, 0.077, 0.066], k=0.03, col=col)
        up.chain([q(0.2, -0.075), q(0.32, -0.125), q(0.43, -0.085)], [0.04, 0.03, 0.03], k=0.05, col=col)  # the cloth hangs down from the bar
        up.cone(q(el - 0.05), q(el + 0.08), 0.045, 0.07, k=0.008, mode="-")
        up.clip(lambda P, sx=sx: sx * P[..., 0] - el + 0.02 - 0.03 * np.sin(np.arctan2(P[..., 2] - BZ, P[..., 1] - BY) * 4 + sx) - 0.02 * noise(P, 40, 3))
        p2 = Patches([(q(0.3, 0.05, -0.02), (0, -0.4, 1), 10, 0.05, 0.045, HOME_D if sx > 0 else BLOOD * 0.9), (q(0.36, -0.03, -0.07), (0, -1, 0), -8, 0.04, 0.045, SLATE if sx > 0 else SACK)])
        fo = Sdf()
        fo.chain([q(el + 0.03, -0.008), q(el + 0.16, -0.026), q(el + 0.29, -0.024), q(wr - 0.015, -0.006)], [0.06, 0.07, 0.063, 0.062], k=0.03, col=col)
        fo.chain([q(el + 0.1, -0.07), q(el + 0.22, -0.105), q(el + 0.33, -0.05)], [0.03, 0.026, 0.02], k=0.05, col=col)
        fo.cone(q(wr - 0.055), q(wr + 0.07), 0.038, 0.07, k=0.008, mode="-")
        fo.clip(lambda P, sx=sx: sx * P[..., 0] - wr + 0.01 - 0.022 * np.sin(np.arctan2(P[..., 2] - BZ, P[..., 1] - BY) * 5 + sx) - 0.02 * noise(P, 40, 5))
        fo.clip(lambda P, sx=sx: el + 0.012 + 0.02 * np.sin(np.arctan2(P[..., 2] - BZ, P[..., 1] - BY) * 3 + sx) - sx * P[..., 0])
        for f in (up, fo):
            f.disp(crumple(0.012, 11, 7 + sx, (0.55, 1, 1)))
            f.disp(p2.bump)
        parts.append(named(S.body("up" + sd, up, mat("sackcloth"), 0.0072, 9000, homespun(p2, 0, 12 + sx, fade=col * 1.25), uv=5), 760))
        parts.append(named(S.body("fore" + sd, fo, mat("sackcloth"), 0.0072, 9000, homespun(p2, 0, 15 + sx, fade=col * 1.25), uv=5), 760))
        parts += sickle(sd, sx, q(wr))
    # Head: a stuffed sack that has slipped to one side, cloth folded over the eyes.
    h, M = V(*B["head"]), rot(x=9, y=B["tilt"], z=-4)
    at = lambda x, y, z: h + M @ V(x, y, z)  # noqa: E731
    loc = lambda P: (P - h) @ M  # noqa: E731
    s = Sdf()
    s.ell(at(0, 0.012, 0.03), (0.13, 0.135, 0.135), M, k=0.03, col=SACK)
    s.ell(at(0.045, -0.035, -0.07), (0.078, 0.085, 0.078), M, k=0.06, col=SACK)
    s.ell(at(-0.05, -0.03, -0.06), (0.074, 0.082, 0.085), M, k=0.06, col=SACK)
    s.cone(at(0, 0.0, -0.1), at(0, 0.03, -0.185), 0.082, 0.055, k=0.04, col=SACK)
    s.cone(at(0, 0.03, -0.19), at(0.005, 0.02, -0.255), 0.055, 0.125, k=0.014, col=SACK)
    s.chain([at(-0.115, -0.085, 0.03), at(-0.06, -0.138, 0.062), at(-0.012, -0.135, 0.038)], [0.006, 0.008, 0.005], k=0.03, col=SACK)
    s.chain([at(0.115, -0.085, 0.036), at(0.06, -0.142, 0.062), at(0.012, -0.135, 0.032)], [0.007, 0.009, 0.006], k=0.03, col=SACK)
    s.chain([at(0, -0.128, 0.03), at(0.006, -0.139, -0.018), at(0.002, -0.13, -0.036)], [0.006, 0.011, 0.006], k=0.03, col=SACK)
    for sx, z in ((-1, -0.032), (1, -0.026)):  # bags under the eyes
        s.chain([at(sx * 0.098, -0.098, z + 0.004), at(sx * 0.06, -0.126, z - 0.008), at(sx * 0.026, -0.13, z + 0.004)], [0.007, 0.0105, 0.006], k=0.02, col=SACK)
    s.ell(at(0.057, -0.13, 0.012), (0.03, 0.035, 0.026), M, k=0.025, mode="-")
    eye = at(-0.055, -0.118, 0.009)
    hole = lambda P: np.sqrt((loc(P)[..., 0] + 0.055) ** 2 + ((loc(P)[..., 2] - 0.010 - 0.25 * (loc(P)[..., 0] + 0.055)) * 1.05) ** 2) - 0.033 - 0.013 * (noise(P, 55, 4) - 0.5)  # noqa: E731
    s.fn(lambda P: np.maximum(hole(P), loc(P)[..., 1] + 0.035) * 0.8, eye - 0.09, eye + 0.09, k=0.005, mode="-")
    mouth = lambda x: -0.077 - 2.1 * (x - 0.006) ** 2 + 0.006 * np.sin(x * 55) + 0.1 * x  # noqa: E731
    face = lambda x, z, d=0.0: S.hit(s, at(x * 0.55, 0.0, z), M @ V(x * 1.5, -1, 0), 0.3) + nrm(M @ V(x * 5, -1, 0)) * d  # noqa: E731
    line = [face(x, float(mouth(x))) for x in np.linspace(-0.098, 0.1, 17)]
    s.chain(line, [0.003] + [0.0085] * 15 + [0.003], n=1, k=0.012, mode="-")
    s.disp(crumple(0.017, 12, 5, (1, 1, 0.55)))
    s.disp(lambda P: np.sin(np.arctan2(loc(P)[..., 0], -loc(P)[..., 1]) * 14 + noise(P, 7, 2) * 5) * 0.0065 * (ss(0.075, 0.0, np.abs(loc(P)[..., 2] + 0.19)) + 0.6 * ss(-0.2, -0.24, loc(P)[..., 2])))
    s.clip(lambda P: (-0.236 + 0.03 * (noise(P * V(1, 1, 0), 26, 3) - 0.5) - loc(P)[..., 2]))
    hp = Patches([(at(0.075, -0.1, 0.105), M @ V(0.6, -1, 0.4), 12, 0.032, 0.03, HOME_D), (at(-0.11, 0.0, -0.05), M @ V(-1, -0.2, 0), -10, 0.03, 0.035, SLATE * 0.9)])
    s.disp(hp.bump)
    hpaint = homespun(hp, 0, 31, fade=rgb("#ada082"))

    def sackface(P, N, c):
        q = loc(P)
        c = hpaint(P, N, c)
        n = noise(P, 48, 3)
        fr = q[:, 1] < 0.0
        d = hole(P) / 0.026
        c = mix(c, rgb("#37281c"), fr * ss(0.95, 0.2, d + (n - 0.5) * 0.7) * 0.7)
        c = mix(c, rgb("#0c0a08"), fr * ss(0.3, 0.0, d))
        c = mix(c, rgb("#2b2119"), fr * ss(0.036, 0.018, np.linalg.norm((q - V(0.057, -0.125, 0.01)) * V(1, 0.5, 1), axis=1)) * 0.5)
        lm = np.min([np.linalg.norm(P - p, axis=1) for p in line], 0)
        c = mix(c, rgb("#130e0a"), ss(0.0165, 0.008, lm) * 0.95)
        c = mix(c, c * 0.6, ss(0.05, 0.015, lm) * fr * 0.55)
        for x0, L, w in ((-0.06, 0.16, 0.012), (0.054, 0.12, 0.009)):  # rain has run out of the eyes
            run = np.abs(q[:, 0] - x0 - 0.005 * np.sin(q[:, 2] * 60))
            c = mix(c, rgb("#1d1711"), fr * ss(w, w * 0.3, run) * ss(0.0, -0.02, q[:, 2]) * ss(-L, -L * 0.4, q[:, 2]) * 0.6)
        seam = np.abs(q[:, 0] - 0.03 - 0.012 * np.sin(q[:, 2] * 25)) + (q[:, 2] < 0.075) + ~fr
        c = mix(c, c * 0.35, ss(0.004, 0.001, seam) * 0.8)
        inside = (np.linalg.norm((q - V(0, 0.012, 0.02)) / V(0.105, 0.11, 0.115), axis=1) < 0.93)
        return mix(c, rgb("#050403"), inside * 0.97)
    head = named(S.body("head", s, mat("sackcloth"), 0.0056, 30000, sackface, uv=7, ao=0.7), 2500, 1.9)
    light = PF._decimated(head, 2500)
    light.name = "low_head"
    head["low"] = light.name
    parts.append(head)
    eye = at(-0.054, -0.107, 0.004)  # what the eye lights round itself: it goes out with it
    near = lambda P: np.linalg.norm((P - eye) @ M * V(1, 0.8, 1), axis=1) < 0.046  # noqa: E731
    halo, thin = shell_of("eye_halo", head, near, 0.0016, "#4a3a26"), shell_of("low_eye_halo", light, near, 0.0016, "#4a3a26")
    halo["low"] = thin.name
    ember(halo, lambda P, N: FIRE * (0.6 * ss(0.046, 0.018, np.linalg.norm(P - eye, axis=1)))[:, None])
    parts.append(named(halo, dense=1.9))
    st = []
    for i, x in enumerate(np.linspace(-0.086, 0.088, 8)):  # the mouth sewn up with cord, crookedly; one stitch has burst
        if i == 5:
            continue
        z, l, k = float(mouth(x)), 0.031 * rng.uniform(0.75, 1.35), rng.uniform(-0.008, 0.008)
        a, b_, e = face(x + k, z + l, 0.0035), face(x, z, 0.0085), face(x - k, z - l, 0.0035)
        st.append(([a - (b_ - a) * 0.1 + V(0, 0.006, 0), a, b_, e, e + V(0, 0.006, -0.002)], [0.004, 0.006, 0.0064, 0.006, 0.004], rgb("#4a4232"), rgb("#6e644e")))
    e = face(0.047, float(mouth(0.047)) - 0.018, 0.004)
    st.append(([e, e + V(0.006, -0.018, -0.02), e + V(0.016, -0.012, -0.055)], [0.005, 0.0042, 0.003], rgb("#4a4232"), rgb("#6e644e")))
    parts.append(tube("stitches", st, "leather", 5, 2, dense=1.4))
    bt = Sdf()  # a horn button for the other eye, hanging by its thread
    bn = nrm(M @ V(0.42, -1, -0.12))
    bc = face(0.059, 0.007, 0.007)
    R_ = frame(bn)
    bt.ell(bc, (0.0235, 0.0235, 0.0065), R_, k=0.003, col=rgb("#2c2620"))
    bt.ell(bc + bn * 0.007, (0.0165, 0.0165, 0.0055), R_, k=0.003, mode="-")
    for x, y in ((-1, -1), (1, 1), (1, -1), (-1, 1)):
        bt.ell(bc + R_ @ V(x * 0.0052, y * 0.0052, 0), (0.0028, 0.0028, 0.02), R_, k=0.001, mode="-")
    parts.append(named(S.body("button", bt, mat("leather"), 0.0022, 6000, lambda P, N, c: c * (0.7 + 0.9 * fbm(P, 60, 3))[:, None], uv=6), 260, 1.8))
    parts.append(named(S.eyes("eye", [(eye, 0.0205, CANDLE)], mat("glow"), 10), keep=True))
    cd = Sdf()
    for i, z in enumerate((-0.18, -0.196)):
        ropes(cd, [at(math.sin(a) * 0.066, 0.03 - math.cos(a) * 0.066, z + 0.005 * math.sin(a * 2 + i)) for a in np.linspace(0, math.tau, 13)], 0.0085, ROPE, 80)
    kn = at(-0.03, -0.038, -0.19)
    for dx, L in ((0.02, 0.16), (-0.016, 0.11)):
        ropes(cd, [kn, kn + V(dx, -0.035, -L * 0.45), kn + V(dx * 1.6, -0.03, -L)], 0.007, ROPE, 80)
    parts.append(named(S.body("cord", cd, mat("cloth"), 0.0052, 6000, PF.dirt(0, 2), uv=7), 340))
    # Hat: wide, of plaited rushes, broken: the crown has a hole, a piece of the brim is gone, another hangs by a few stalks.
    ho, HM = at(0.0, 0.035, 0.112), M @ rot(x=-25, y=-13, z=0)
    HR = 0.43
    hl = lambda P: (P - ho) @ HM  # noqa: E731
    ang = lambda q: np.arctan2(q[..., 0], -q[..., 1])  # noqa: E731
    dif = lambda a, deg: np.abs(np.angle(np.exp(1j * (a - math.radians(deg)))))  # noqa: E731

    def brim_z(r, a):
        u = r / HR
        z = -0.085 * u ** 2 + 0.026 * u * np.sin(3 * a + 1.1) + 0.012 * u * np.sin(7 * a) + 0.05 * u ** 2 * ss(0.9, 0.2, dif(a, 0))
        return z - 0.24 * ss(0.56, 0.32, dif(a, 118)) * ss(0.42, 1.1, u) * u  # the broken piece

    def hat(P):
        q = hl(P)
        r, a = np.hypot(q[..., 0], q[..., 1]), ang(q)
        rim = r - HR * (1 + 0.05 * np.sin(5 * a + 2)) - (noise(np.stack([np.cos(a), np.sin(a), a * 0], -1).astype(np.float32), 9, 4) - 0.5) * 0.07
        bite = 0.62 * HR + 0.05 * noise(P, 18, 6) - np.hypot(dif(a, -28) * r * 0.85, HR * 1.08 - r)  # gone over the open eye
        bite = np.maximum(bite, -r + 0.16) * 0.55 + (dif(a, -28) > 0.9) * -1
        crack = 0.011 - dif(a, 88) * r - 9 * (r < 0.2)
        crack = np.maximum(crack, 0.009 - dif(a, 147) * r - 9 * (r < 0.2))
        b_ = np.maximum.reduce([np.abs(q[..., 2] - brim_z(r, a)) - 0.0088 * (1 + 1.6 * ss(0.58, 0.34, dif(a, 118)) * ss(0.4, 0.9, r / HR)), rim, bite, crack])
        lean = q - V(0.0, 0.0, 0.0)
        x, y = lean[..., 0] - 0.35 * np.maximum(q[..., 2], 0) ** 1.6, lean[..., 1] - 0.55 * np.maximum(q[..., 2], 0) ** 1.4
        hgt = 0.215
        rr = np.hypot(x / 0.142, y / 0.15)
        top = np.maximum(rr - 1 + 0.32 * np.clip(q[..., 2] / hgt, 0, 1) ** 2, q[..., 2] / hgt - 1 + 0.45 * np.exp(-((x - 0.02) ** 2 + (y + 0.01) ** 2) / 0.0035)) * 0.14
        cr = np.maximum(np.abs(top + 0.0085) - 0.0085, -q[..., 2] - 0.01)
        cr = np.maximum(cr, 0.052 - np.linalg.norm(q - V(-0.09, 0.08, 0.17), axis=-1) + 0.02 * (noise(P, 40, 8) - 0.5))
        return np.minimum(b_, cr) * 0.65
    ht = Sdf()
    ht.fn(hat, ho - 0.56, ho + 0.56, k=0.004, col=rgb("#7f7960"))
    smooth_hat = tidy(S.body("low_hat", ht, mat("wood"), 0.0105, 2300, uv=4, ao=0))
    row = lambda q: np.hypot(q[..., 0], q[..., 1]) * 300 + np.maximum(q[..., 2], 0) * 300  # noqa: E731
    ht.disp(lambda P: 0.0022 * np.sin(row(hl(P))) + 0.0012 * np.sin(ang(hl(P)) * 70 + 1.57 * np.sign(np.sin(row(hl(P)) / 2))))

    def plait(P, N, c):
        q = hl(P)
        r, a = np.hypot(q[:, 0], q[:, 1]), ang(q)
        c = c * (0.42 + 0.6 * fbm(P, 9, 3) + 0.32 * (np.sin(row(q) / 2) * np.sin(a * 60) > 0))[:, None]
        c = mix(c, rgb("#2f2a20"), ss(0.48, 0.68, fbm(P, 6, 4, 8)) * 0.65)
        c = mix(c, MOSS, ss(0.3, 0.8, N[:, 2]) * ss(0.52, 0.62, fbm(P, 11, 3, 14)) * 0.65)
        c = mix(c, rgb("#4a4438") * (0.55 + 0.7 * noise(P, 25))[:, None], ss(0.034, 0.028, np.abs(q[:, 2] - 0.042)) * (r < 0.17) * (r > 0.1))
        return mix(c, rgb("#15110c"), (N @ HM[:, 2] < -0.3) * 0.55)
    ob = named(tidy(S.body("hat", ht, mat("wood"), 0.0072, 26000, plait, uv=4)), dense=1.2)
    ob["low"] = smooth_hat.name
    parts.append(ob)
    # Legs: breeches; the right one is only his old pole, the left a bundle of twigs with a joint of rope.
    br = Sdf()
    hr, hlg, kl, al = (V(*B[k]) for k in ("hipR", "hipL", "knee", "ankle"))
    tipR = V(*B["peg"])
    br.ell((0, 0.02, 0.985), (0.135, 0.105, 0.1), k=0.05, col=HOME)
    sR = lerp(hr, tipR, 0.4)
    br.chain([hr + V(0, 0, 0.02), lerp(hr, sR, 0.5) + V(-0.012, 0, 0), sR], [0.098, 0.088, 0.078], k=0.03, col=HOME)
    br.cone(lerp(hr, sR, 0.88), lerp(hr, sR, 1.25), 0.055, 0.085, k=0.008, mode="-")
    br.clip(lambda P: np.where(P[..., 0] < 0, sR[2] + 0.02 + 0.05 * (noise(P * V(1, 1, 0), 22, 4) - 0.5) - P[..., 2], -1))
    br.disp(crumple(0.012, 10, 9, (1, 1, 0.6)))
    bp = Patches([(lerp(hr, sR, 0.6) + V(-0.03, -0.09, 0), (-0.2, -1, 0), 8, 0.045, 0.05, BLOOD * 0.9)])
    br.disp(bp.bump)
    parts.append(named(S.body("breech", br, mat("cloth"), 0.0078, 8000, homespun(bp, 0.5, 41, fade=HOME_L), uv=5), 700))
    th = Sdf()
    th.chain([hlg + V(0, 0, 0.03), lerp(hlg, kl, 0.5) + V(0.01, -0.005, 0), lerp(hlg, kl, 0.93)], [0.098, 0.092, 0.062], k=0.03, col=HOME)
    th.disp(crumple(0.012, 10, 11, (1, 1, 0.6)))
    tp = Patches([(kl + V(0.02, -0.08, 0.07), (0.1, -1, 0.1), -10, 0.05, 0.05, SLATE)])
    th.disp(tp.bump)
    parts.append(named(S.body("thigh", th, mat("cloth"), 0.0078, 7000, homespun(tp, 0.4, 43, fade=HOME_L), uv=5), 640))
    pl = Sdf()
    pl.chain([hr + V(0, 0, 0.0), lerp(hr, tipR, 0.45), lerp(hr, tipR, 0.8), tipR + V(0, 0, 0.0)], [0.036, 0.039, 0.04, 0.02], k=0.006, col=WOOD * 0.95)
    pl.cone(tipR + V(0, 0, 0.1), tipR - V(0, 0, 0.02), 0.03, 0.01, k=0.03, col=WOOD * 0.7)
    pl.cone(lerp(hr, tipR, 0.66), lerp(hr, tipR, 0.63) + V(-0.075, -0.03, 0.04), 0.016, 0.012, k=0.012, col=WOOD * 0.85)  # a stub of a side branch
    pl.disp(lambda P: 0.006 * (fbm(P * V(1, 1, 0.15), 50, 2, 2) - 0.5) + 0.006 * ss(0.035, 0.0, np.abs(fbm(P * V(1, 1, 0.12), 14, 2, 6) - 0.5)))
    parts.append(named(S.body("peg", pl, mat("wood"), 0.0062, 7000, grain(6, 0.55, moss=0.5, mud=0.4), uv=5), 420))
    tw, ft, tl = [], [], Sdf()
    d = nrm(al - kl)
    F_ = frame(d)
    for i in range(17):  # shin: twigs bound together, all a little crooked
        a, u = i * 2.4, 0.044 * math.sqrt((i + 0.6) / 17)
        o_ = F_ @ V(math.cos(a) * u, math.sin(a) * u, 0)
        w1, w2 = V(*rng.normal(0, 0.013, 3)), V(*rng.normal(0, 0.011, 3))
        r = rng.uniform(0.0085, 0.0135)
        c = WOOD * rng.uniform(0.45, 0.95)
        tw.append(([kl - d * rng.uniform(0.02, 0.07) + o_ * 1.5, lerp(kl, al, 0.3) + o_ * 1.05 + w1, lerp(kl, al, 0.68) + o_ * 1.2 + w2, al + o_ * 1.1], [r * 0.7, r, r, r * 0.9], c, c * 0.8))
        o2 = nrm(V(o_[0], o_[1], 0) + V(0, -0.012, 0))  # foot: they spread like a broom
        L = rng.uniform(0.1, 0.17) * (1.25 if o2[1] < 0 else 0.8)
        ft.append(([al + o_ * 1.1 - d * -0.0, al + o_ * 1.5 + d * 0.035 + o2 * 0.02, V(al[0], al[1], 0.022) + o2 * L * 0.6, V(al[0], al[1], 0.004) + o2 * L + V(*rng.normal(0, 0.012, 2), 0)], [r * 0.95, r * 0.95, r * 0.7, 0.002], c * 0.85, c * 0.5))
    for f, s_ in ((0.45, 1), (0.7, -1), (0.2, -1)):  # some stick out
        p = lerp(kl, al, f)
        tw.append(([p, p + V(s_ * 0.05, -0.03, 0.03), p + V(s_ * 0.1, -0.035, 0.09)], [0.008, 0.006, 0.0015], WOOD * 0.7, WOOD * 0.4))
    parts += [tube("shin", tw, "wood", 5, 2), tube("foot", ft, "wood", 5, 2)]
    wrap(tl, lerp(kl, al, 0.0), lerp(kl, al, 0.12), 0.058, ROPE, 4, 0.25)
    wrap(tl, lerp(kl, al, 0.52), lerp(kl, al, 0.6), 0.054, ROPE * 0.85, 3, 0.25)
    wrap(tl, lerp(kl, al, 0.9), lerp(kl, al, 0.99), 0.056, ROPE, 4, 0.25)
    parts.append(named(S.body("shintie", tl, mat("cloth"), 0.0058, 6000, PF.dirt(0.3, 5), uv=6), 420))
    # Belt of rope, a horseshoe on it.
    be = Sdf()
    fld = lambda z, a, k=0.009: S.hit(o, (0, 0.02, z), V(math.sin(a), -math.cos(a), 0), 0.5) + V(math.sin(a), -math.cos(a), 0) * k  # noqa: E731
    for z, t in ((1.105, 0.014), (1.08, -0.01)):
        ropes(be, [fld(z + t * math.sin(a + z * 9), a) for a in np.linspace(0, math.tau, 17)], 0.0105, ROPE, 60)
    kn = fld(1.09, -0.5) + V(0, -0.012, 0)
    be.ell(kn, 0.021, k=0.006, col=ROPE)
    for dx, L in ((-0.03, 0.3), (0.012, 0.22)):
        ropes(be, [kn, kn + V(dx, -0.035, -L * 0.5), kn + V(dx * 1.4, -0.05, -L)], 0.0085, ROPE, 70)
    parts.append(named(S.body("belt", be, mat("cloth"), 0.0062, 9000, PF.dirt(0, 2), uv=6), 620))
    # A rag of a scarf.
    sc = Sdf()
    sc.chain([V(math.sin(a) * 0.115, 0.0 - math.cos(a) * 0.105, 1.655 + 0.02 * math.sin(a + 0.6)) for a in np.linspace(0, math.tau, 13)], [0.033 + 0.007 * math.sin(i * 2.1) for i in range(13)], k=0.012, col=BLOOD)
    parts_sc = [V(0.06, -0.12, 1.64), V(0.09, -0.18, 1.55), V(0.1, -0.185, 1.42), V(0.12, -0.19, 1.27)]
    sc.chain(parts_sc, [0.03, 0.036, 0.042, 0.046], k=0.02, col=BLOOD, squash=((0.25, -1, 0), 0.3))
    sc.disp(crumple(0.011, 14, 3, (1, 1, 0.7)))
    sc.clip(lambda P: 1.3 + 0.05 * np.sin(P[..., 0] * 90) - P[..., 2])
    parts.append(named(S.body("scarf", sc, mat("sackcloth"), 0.0066, 7000, homespun(NONE, 0, 51, fade=rgb("#7b574c")), uv=6), 760))
    # Straw at every end.
    groups = {n: [] for n in ("st_neck", "st_chest", "st_hat", "st_elL", "st_elR", "st_wrL", "st_wrR", "st_feL", "st_feR", "st_hipR", "st_knee", "st_face", "st_ankle", "st_bar")}
    ring_straw(groups["st_neck"], at(0, 0.02, -0.225), M @ V(0, -0.1, -1), 0.085, 44, 0.15, 1.9, rng, 0.0095, 0.7)
    ring_straw(groups["st_face"], at(0, 0.035, 0.085), M @ V(0, 0, -1), (0.125, 0.13), 20, 0.12, 0.45, rng, 0.0115, 0.3)
    straw(groups["st_face"], face(0.055, float(mouth(0.055)), -0.01), M @ V(0.4, -1, -0.5), 6, 0.075, 0.5, rng, 0.008, 0.5, 0.007)
    straw(groups["st_face"], at(-0.055, -0.1, -0.014), M @ V(-0.2, -1, -0.7), 4, 0.05, 0.5, rng, 0.007, 0.5, 0.008)
    for _ in range(9):
        straw(groups["st_chest"], (-0.02 + rng.normal(0, 0.022), -0.115, 1.36 + rng.normal(0, 0.07)), (rng.normal(0, 0.5), -1, rng.normal(-0.3, 0.4)), 4, 0.15, 0.6, rng, 0.013, 0.7)
    straw(groups["st_hat"], ho + HM @ V(-0.085, 0.085, 0.165), HM @ V(-0.5, 0.45, 0.8), 16, 0.19, 0.6, rng, 0.013, 0.2)
    for i in range(24):  # stalks that work loose from the brim
        a = i * math.tau / 24 + rng.uniform(-0.1, 0.1)
        if dif(np.array(a), -28) < 0.75:
            continue
        r = HR * 0.94
        p = ho + HM @ V(math.sin(a) * r, -math.cos(a) * r, float(brim_z(np.array(r), np.array(a))))
        straw(groups["st_hat"], p, HM @ V(math.sin(a + rng.normal(0, 0.3)), -math.cos(a), -0.35), 2, 0.12, 0.35, rng, 0.0115, 0.3, 0.012, [rgb("#7f7960"), rgb("#6b664e"), rgb("#959074")])
    for sd, sx in (("L", 1), ("R", -1)):
        x = lambda v, z=0.0: V(sx * v, BY, BZ + z)  # noqa: E731
        ring_straw(groups["st_el" + sd], x(B["el"] - 0.05, -0.01), (sx, 0, -0.25), 0.045, 22, 0.17, 0.75, rng, 0.013, 0.5)
        ring_straw(groups["st_fe" + sd], x(B["el"] + 0.06, -0.01), (-sx, 0, -0.1), 0.045, 18, 0.13, 0.8, rng, 0.0125, 0.4)
        ring_straw(groups["st_wr" + sd], x(B["wr"] - 0.05, -0.006), (sx, 0, -0.12), 0.043, 30, 0.2, 0.7, rng, 0.0135, 0.45)
        straw(groups["st_bar"], (sx * 0.15, 0.0, BZ + 0.075), (sx * 0.4, -0.2, 1), 9, 0.12, 0.9, rng, 0.012)
    ring_straw(groups["st_hipR"], lerp(hr, sR, 0.93), tipR - hr, 0.05, 26, 0.2, 0.75, rng, 0.0135, 0.35)
    ring_straw(groups["st_knee"], lerp(hlg, kl, 0.88), kl - hlg, 0.045, 22, 0.16, 0.8, rng, 0.013, 0.4)
    ring_straw(groups["st_ankle"], lerp(kl, al, 0.86), al - kl, 0.045, 16, 0.12, 0.9, rng, 0.0115, 0.4)
    parts += [locks(n, it, m="leaf") for n, it in groups.items() if it]
    return parts


# ------------------------------------------------------------------ wicker

class Axis:
    """How far along a line of points something lies, and on which side of it."""

    def __init__(self, pts, ref=(0, -1, 0)):
        self.q = S.spline([tuple(p) for p in pts], 4) if len(pts) > 2 else np.array([V(*p) for p in pts])
        self.ref = V(*ref)

    def at(self, P):
        best = np.full(P.shape[:-1], 1e9, np.float32)
        s_, a_ = np.zeros_like(best), np.zeros_like(best)
        acc = 0.0
        for a, b in zip(self.q, self.q[1:]):
            L = float(np.linalg.norm(b - a))
            d = (b - a) / L
            u = nrm(self.ref - d * (self.ref @ d))
            w = np.cross(d, u)
            r = P - a
            t = r @ d
            x, y = r @ u, r @ w
            dist = np.hypot(x, y) + np.abs(t - np.clip(t, 0, L)) * 1.5
            on = dist < best
            best = np.where(on, dist, best)
            s_, a_ = np.where(on, acc + t, s_), np.where(on, np.arctan2(y, x), a_)
            acc += L
        return s_, a_


def weave(ax, row, stakes):
    """0 (gap) .. 1 (top of a withy) of a basket's wall; stakes = 0: coils laid one on another."""
    def f(P):
        s, a = ax.at(P)
        i = np.floor(s / row)
        b = np.abs(np.sin(np.pi * s / row)) ** 0.6
        if not stakes:
            return b
        return b * (0.55 + 0.45 * np.sin(a * stakes / 2 + np.pi * i))
    return f


WILLOW, WILLOW_D = rgb("#726a55"), rgb("#2b261e")


def wicker(w, seed=0, col=WILLOW, moss=0.7):
    def f(P, N, c):
        h = w(P)
        n = fbm(P, 5, 4, seed)
        c = np.asarray(col) * (0.55 + 0.75 * noise(P * V(1, 1, 2.5), 26, seed + 1))[:, None]
        c = mix(c, rgb("#8c8875"), ss(0.5, 0.7, n) * 0.5)
        c = mix(c, rgb("#4a4a3c"), ss(0.52, 0.7, fbm(P + 3, 3, 4, seed + 7)) * 0.6)
        c = mix(WILLOW_D * 0.6, c, 0.12 + 0.88 * ss(0.12, 0.62, h))
        c = mix(c, MOSS * (0.6 + 0.8 * noise(P, 40))[:, None], ss(-0.1, 0.7, N[:, 2]) * ss(0.45, 0.6, fbm(P, 6, 3, seed + 3)) * moss)
        return mix(c, MUD, ss(0.7, 0.0, P[:, 2] + (n - 0.5) * 0.4) * 0.55)
    return f


def basket(name, pts, radii, row=0.045, stakes=18, amp=0.016, vox=0.0125, tris=14000, want=700, col=WILLOW, seed=0, more=None, uv=3, dense=None, ref=(0, -1, 0)):
    s = Sdf()
    s.chain(pts, radii, k=0.03)
    w = weave(Axis(pts, ref), row, stakes)
    s.disp(lambda P: -amp * w(P) + 0.012 * (fbm(P, 4, 2, seed) - 0.5))
    if more:
        more(s)
    return named(S.body(name, s, mat("wood"), vox, tris, wicker(w, seed, col), uv=uv), want, dense)


def bound(name, items, want=300, vox=0.0095, tris=7000, col=ROPE):
    """Rope wound round things: (from, to, radius, turns)."""
    s = Sdf()
    for a, b, r, n in items:
        wrap(s, V(*a), V(*b), r, np.asarray(col), n, 0.3)
    return named(S.body(name, s, mat("cloth"), vox, tris, PF.dirt(0.4, 2), uv=4), want)


def sheaf(name, a, b, r, seed, want=620):
    """A bound bundle of stalks from a to b: narrow at the string, open at both ends."""
    a, b = V(*a), V(*b)
    ax = Axis([a, b], (0, 0, 1))
    L = float(np.linalg.norm(b - a))
    s = Sdf()
    s.chain([a, lerp(a, b, 0.4), b], [r * 1.0, r * 0.68, r * 1.2], k=0.02)
    plain = S.body("low_" + name, s, mat("wood"), 0.03, want, ao=0)

    def groove(P):
        x, y = ax.at(P)
        return 0.030 * (noise(np.stack([np.cos(y) * 1.0, np.sin(y) * 1.0, x * 0.35], -1).astype(np.float32), 13, seed) - 0.5) + 0.012 * np.sin(y * 34 + 3 * np.sin(x * 5))
    s.disp(groove)

    def paint(P, N, c):
        x, y = ax.at(P)
        q = np.stack([np.cos(y), np.sin(y), x * 0.12], -1).astype(np.float32)
        n = noise(q, 30, seed + 1)
        c = mix(STRAW[3] * 0.55, STRAW[2] * 0.95, ss(0.25, 0.75, n))
        c = mix(c, STRAW[1], ss(0.5, 0.65, noise(q, 8, seed + 2)) * 0.6)
        c = c * (0.55 + 0.6 * ss(0.012, -0.02, groove(P)))[:, None]
        return mix(c, rgb("#33301f"), ss(0.46, 0.64, fbm(P, 4, 4, seed + 4)) * 0.6)
    ob = named(S.body(name, s, mat("wood"), 0.0125, 11000, paint, uv=3))
    ob["low"] = plain.name
    return ob, L


def melted(s, p, h, r, rng):
    """A candle burnt down unevenly; returns where its wick is."""
    p = V(*p)
    s.cone(p, p + V(0, 0, h), r * 1.05, r * 0.92, k=0.01, col=rgb("#b7ab8b"))
    s.ell(p + V(0, 0, h + r * 0.5), (r * 0.72, r * 0.72, r * 0.62), k=0.01, mode="-")
    s.ell(p + V(0, 0, 0.004), (r * 1.9, r * 1.7, r * 0.45), k=0.03, col=rgb("#a89c7e"))
    for _ in range(4):
        a = rng.uniform(0, math.tau)
        o = V(math.cos(a), math.sin(a), 0) * r
        s.cone(p + o + V(0, 0, h * 0.97), p + o * 1.12 + V(0, 0, h * rng.uniform(0.2, 0.6)), r * 0.2, r * 0.3, k=0.01, col=rgb("#b7ab8b"))
    return p + V(0, 0, h * 0.99)


def waxen(lights, reach=0.09):
    def f(P, N, c):
        d = np.min([np.linalg.norm(P - p, axis=1) for p in lights], 0)
        c = c * mix(rgb("#ffffff"), rgb("#d8a468"), 0.6) * (0.32 + 0.35 * fbm(P, 20, 3))[:, None]
        c = mix(c, rgb("#5c5140"), ss(0.5, 0.7, fbm(P, 9, 3, 5)) * 0.5)
        return mix(c, rgb("#e2a75f"), ss(reach, 0.0, d) * 0.8)
    return f


def strip(pts, width, seed, col, face=(0, -1, 0), tear=0.05):
    """A torn strip of old cloth, folded a little."""
    pts = [V(*p) for p in pts]
    s = Sdf()
    d = nrm(pts[-1] - pts[0])
    n = nrm(V(*face) - d * (V(*face) @ d))
    sd = np.cross(d, n)
    q = S.spline([tuple(p) for p in pts], 4)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]

    def f(P):
        r = P - pts[0]
        t = np.clip(r @ d / (float((pts[-1] - pts[0]) @ d)), 0, 1)
        c = np.stack([np.interp(t * L[-1], L, q[:, k]) for k in range(3)], -1)
        o = P - c
        x, y = o @ sd, o @ n
        wave = 0.35 * width * np.sin(x / width * 2.4 + seed) + 0.02 * np.sin(t * 9 + seed)
        w = width * (0.75 + 0.35 * t) * (1 + 0.3 * (noise(np.stack([t * 6, x * 0 + seed, x * 0], -1).astype(np.float32), 1, 3) - 0.5))
        end = (r @ d) - L[-1] + tear * (0.5 + np.sin(x / width * 5 + seed) + noise(P, 22, seed))
        return np.maximum.reduce([np.abs(y - wave) - 0.009, np.abs(x) - w, end, -(r @ d) - 0.02]) * 0.6
    lo, hi = np.min(q, 0) - width * 1.6 - 0.05, np.max(q, 0) + width * 1.6 + 0.05
    s.fn(f, lo, hi, k=0.004, col=col)
    return s


# ------------------------------------------------------------------ the harvest effigy

def harvest_effigy():
    rng = np.random.default_rng(710)
    E = GR.EFFIGY
    parts, light = [], []
    pal = STRAW
    knots = {n: [] for n in ("body", "chest", "head", "armL1", "armR1", "armL2", "armR2", "legL1", "legR1", "legL2", "legR2")}
    bind = {n: [] for n in knots}
    for sd, sx in (("L", 1), ("R", -1)):
        hip, knee, ank = (V(*p) for p in E["leg" + sd])
        parts.append(basket("thigh" + sd, [hip + V(0, 0, 0.05), lerp(hip, knee, 0.5) + V(sx * 0.03, -0.02, 0), lerp(hip, knee, 0.95)], [0.25, 0.235, 0.165], want=640, seed=3 + sx))
        parts.append(basket("shank" + sd, [lerp(knee, ank, 0.05), lerp(knee, ank, 0.4) + V(0, 0.03, 0), lerp(knee, ank, 0.93)], [0.165, 0.205, 0.135], want=580, seed=6 + sx))
        bind["legi1".replace("i", sd)].append((lerp(hip, knee, 0.9), lerp(hip, knee, 1.02), 0.17, 4))
        bind["leg%s2" % sd].append((lerp(knee, ank, 0.84), lerp(knee, ank, 0.97), 0.15, 4))
        ring_straw(knots["leg%s1" % sd], lerp(hip, knee, 0.9), knee - hip, 0.15, 30, 0.36, 0.75, rng, 0.026, 0.4)
        ring_straw(knots["leg%s2" % sd], lerp(knee, ank, 0.84), ank - knee, 0.12, 24, 0.17, 1.0, rng, 0.024, 0.3)
        # foot: roots and stakes splayed on the ground
        f = Sdf()
        for i, a in enumerate((-62, -30, 0, 28, 60, 150, 205)):
            d = V(math.sin(math.radians(a + sx * 8)), -math.cos(math.radians(a + sx * 8)), 0)
            L = (0.36 if abs(a) < 100 else 0.24) * rng.uniform(0.85, 1.15)
            limb(f, rng, [ank + d * 0.03 + V(0, 0, 0.05), ank * V(1, 1, 0) + d * L * 0.45 + V(0, 0, 0.15), ank * V(1, 1, 0) + d * L + V(0, 0, 0.008)], [0.075, 0.058, 0.018], 4, 1.2, WOOD * 0.85, n=3, k=0.012)
        parts.append(named(S.body("foot" + sd, f, mat("wood"), 0.0115, 9000, grain(4, 0.7, (1, 1, 0.4), 0.6, 0.3), uv=3), 620))
        # arm
        sh, el, wr, tip = (V(*p) for p in E["arm" + sd])
        parts.append(basket("upper" + sd, [sh, lerp(sh, el, 0.5) + V(sx * 0.02, 0, 0), lerp(sh, el, 0.95)], [0.165, 0.155, 0.115], 0.04, 14, want=460, seed=9 + sx))
        parts.append(basket("lower" + sd, [lerp(el, wr, 0.05), lerp(el, wr, 0.45) + V(0, 0.03, 0), lerp(el, wr, 0.95)], [0.115, 0.16, 0.105], 0.04, 14, want=480, seed=12 + sx))
        bind["arm%s1" % sd].append((lerp(sh, el, 0.88), lerp(sh, el, 1.02), 0.12, 4))
        bind["arm%s2" % sd].append((lerp(el, wr, 0.86), lerp(el, wr, 1.0), 0.115, 4))
        ring_straw(knots["arm%s1" % sd], lerp(sh, el, 0.88), el - sh, 0.11, 26, 0.32, 0.8, rng, 0.024, 0.4)
        ring_straw(knots["arm%s2" % sd], lerp(el, wr, 0.87), wr - el, 0.1, 30, 0.34, 0.75, rng, 0.024, 0.4)
        d = nrm(tip - wr)
        fg = []
        for i, (a, L) in enumerate(((-0.55, 0.5), (-0.2, 0.62), (0.14, 0.64), (0.5, 0.52), (1.25, 0.36))):
            o = V(0, -math.sin(a), 0) + V(-sx * 0.35 * math.cos(a * 2), 0, 0)
            p1 = wr + d * 0.05 + V(0, -a * 0.07, 0)
            p2 = p1 + nrm(d + o * 0.75 + V(sx * 0.35, 0, 0)) * L * 0.45
            p3 = p2 + nrm(d * 1.1 + o * 0.35 + V(-sx * 0.25, 0, 0)) * L * 0.32
            p4 = p3 + nrm(d + V(-sx * 0.75, -0.1, 0)) * L * 0.33
            fg.append(([p1 - d * 0.1, p2, p3, p4], [0.042, 0.036, 0.026, 0.003], WOOD * 0.8, WOOD_D * 1.6))
            q = lerp(p2, p3, 0.4)
            fg.append(([q, q + V(sx * 0.05, -0.03, 0.05), q + V(sx * 0.1, -0.03, 0.03)], [0.016, 0.011, 0.002], WOOD * 0.7, WOOD_D * 1.6))
        parts.append(tube("hand" + sd, fg, "bark", 5, 2))
        # sheaves for shoulders
        a, b = V(sx * 0.5, 0.0, 3.3 + 0.05 * sx), V(sx * 1.24, 0.03, 3.44 + 0.1 * sx)
        ob, L = sheaf("sheaf" + sd, a, b, 0.25, 21 + sx)
        parts.append(ob)
        it = []
        dd = nrm(b - a)
        ring_straw(it, lerp(a, b, 0.9), dd, 0.24, 52, 0.42, 0.55, rng, 0.03, 0.5)
        straw(it, lerp(a, b, 1.05), dd, 40, 0.34, 0.75, rng, 0.034, 0.4, 0.19)
        ring_straw(it, lerp(a, b, 0.12), -dd, 0.2, 26, 0.24, 0.6, rng, 0.028, 0.4)
        ring_straw(it, lerp(a, b, 0.5), dd * 0.5 + V(0, 0, -1), (0.12, 0.2), 26, 0.55, 0.35, rng, 0.03, 0.2)
        parts.append(locks("st_sheaf" + sd, it, m="leaf"))
        bind["chest"].append((lerp(a, b, 0.36), lerp(a, b, 0.46), 0.18, 4))
    # Pelvis and a skirt of straw in two rows.
    parts.append(basket("pelvis", [(0, 0.06, 1.66), (0, 0.06, 1.86), (0, 0.06, 2.02)], [0.34, 0.31, 0.24], want=400, seed=2, tris=11000))
    sk = []
    for z, r, L, n in ((1.92, 0.31, 0.82, 58), (2.06, 0.3, 0.6, 50)):
        ring_straw(sk, (0, 0.06, z), (0, 0, -1), (r, r * 0.92), n, L, 0.3, rng, 0.036, 0.0)
    parts.append(locks("skirt", sk, m="leaf"))
    bind["body"] += [((0, 0.06, 1.93), (0, 0.06, 2.05), 0.31, 4)]
    # The cage: ribs of bent rods, hoops, broken in front; a lashed post behind.
    c, R = V(0, 0.04, 2.78), V(0.6, 0.47, 0.76)

    def shell(a, h, k=1.0):
        h = max(-0.985, min(0.985, h))
        w = math.sqrt(1 - h * h) ** 0.8
        return c + V(math.sin(a) * w * R[0], -math.cos(a) * w * R[1], h * R[2]) * V(k, k, 1)
    cage = []
    for i in range(17):
        a = (i + 0.5) * math.tau / 17 + rng.uniform(-0.05, 0.05)
        hs = np.linspace(-0.97, 0.97, 9)
        r = rng.uniform(0.021, 0.03)
        col = WOOD * rng.uniform(0.6, 1.05)
        pts = [shell(a + 0.05 * math.sin(h * 4 + i), h, 1 + rng.uniform(-0.02, 0.02)) for h in hs]
        if i in (0, 15):  # two ribs are broken: one looks in there
            k = 4 if i else 3
            cage.append((pts[:k] + [pts[k] + V(0.05, -0.1, 0.02)], [r] * k + [0.006], col, col * 0.6))
            cage.append((pts[:5 + (i == 0)][::-1][:0] + pts[::-1][:4] + [pts[5] + V(-0.03, -0.08, -0.03)], [r] * 4 + [0.006], col, col * 0.6))
        else:
            cage.append((pts, [r] * 9, col, col * 0.8))
    for h in (-0.8, -0.5, -0.14, 0.24, 0.58, 0.84):
        r = rng.uniform(0.017, 0.022)
        for off in (-0.022, 0.022):
            pts = [shell(a, h + off + 0.025 * math.sin(a * 2 + h * 9), 1.03 + 0.045 * math.cos(a * 8.5 + (0 if off > 0 else math.pi))) for a in np.linspace(-math.pi, math.pi, 18)]
            col = WOOD * rng.uniform(0.6, 1.0)
            cage.append((pts, [r] * 18, col, col))
    cage.append(([(0, 0.4, 1.8), (0.03, 0.43, 2.6), (0, 0.32, 3.3), (0, 0.1, 3.62)], [0.09, 0.085, 0.08, 0.07], WOOD * 0.7, WOOD * 0.6))
    for sx in (-1, 1):
        cage.append(([(sx * 0.1, 0.1, 3.36), (sx * 0.5, 0.03, 3.33), (sx * 0.8, 0.02, 3.28)], [0.07, 0.065, 0.055], WOOD * 0.7, WOOD * 0.6))
        cage.append(([(sx * 0.42, -0.2, 2.2), (sx * 0.1, 0.33, 2.75), (-sx * 0.2, 0.28, 3.2)], [0.03, 0.03, 0.03], WOOD * 0.6, WOOD * 0.6))
    parts.append(tube("cage", [x for x in cage if len(x[0]) > 2], "bark", 4, 1))
    # Deep inside: a board with candles, burnt down; over them hangs a doll of straw.
    b = Sdf()
    for i in range(5):
        y = 0.06 + (i - 2) * 0.115
        b.box((0.01 * (i % 2), y, 2.36 + 0.006 * (i % 3)), (math.sqrt(max(0.36 ** 2 - (y - 0.06) ** 2, 0.01)), 0.052, 0.016), rot(z=rng.uniform(-2, 2)), 0.006, k=0.003, col=WOOD * 0.75)
    parts.append(named(S.body("board", b, mat("wood"), 0.0105, 3000, grain(8, 0.5, (0.12, 1, 1)), uv=3), 160))
    wx, fl = Sdf(), []
    for x, y, h, r in ((0.02, -0.06, 0.19, 0.045), (-0.13, 0.0, 0.11, 0.05), (0.14, 0.04, 0.14, 0.042), (-0.05, 0.13, 0.27, 0.046), (0.1, 0.2, 0.09, 0.05), (-0.21, 0.14, 0.07, 0.044), (0.23, -0.07, 0.06, 0.044)):
        p = melted(wx, (x, y, 2.37), h, r, rng)
        light.append(p)
        fl.append(flame(p - V(0, 0, 0.012), 0.115 * rng.uniform(0.85, 1.2), 0.025))
    parts.append(named(S.body("wax", wx, mat("wax"), 0.0078, 9000, waxen(light), uv=4, ao=0.3), 440, 1.3))
    ember(parts[-1], lambda P, N: FIRE * (0.3 + 0.6 * ss(0.14, 0.0, np.min([np.linalg.norm(P - p, axis=1) for p in light], 0)))[:, None])
    parts.append(tube("flames", fl, "glow", 5, 1))
    d = Sdf()
    d.chain([(0.02, 0.1, 3.4), (0.02, 0.09, 3.12)], [0.008, 0.008], k=0.005, col=ROPE)
    d.ell((0.02, 0.09, 3.06), (0.05, 0.05, 0.06), k=0.02, col=STRAW[4])
    d.chain([(0.02, 0.09, 3.02), (0.02, 0.09, 2.92), (0.02, 0.09, 2.78)], [0.028, 0.04, 0.085], k=0.02, col=STRAW[4])
    d.chain([(-0.12, 0.08, 2.9), (0.02, 0.09, 2.98), (0.16, 0.1, 2.88)], [0.018, 0.022, 0.018], k=0.015, col=STRAW[4])
    d.disp(lambda P: 0.006 * np.sin(np.arctan2(P[..., 1] - 0.09, P[..., 0] - 0.02) * 16))
    parts.append(named(S.body("doll", d, mat("wood"), 0.0085, 4000, lambda P, N, c: mix(c * (0.5 + 0.8 * noise(P * V(1, 1, 0.2), 60))[:, None], rgb("#c98a4a"), ss(2.98, 2.76, P[:, 2]) * 0.35), uv=4), 260))
    ember(parts[-1], lambda P, N: FIRE * (0.3 * ss(2.98, 2.76, P[:, 2]) * ss(0.4, -0.6, N[:, 2]))[:, None])
    # The back of the cage is closed by a mat, brown with the light of the candles.
    row = lambda P: np.sin(P[..., 2] * 95) * np.sign(np.sin(np.arctan2(P[..., 0], P[..., 1]) * 16 + np.pi * np.floor(P[..., 2] * 95 / np.pi)))  # noqa: E731

    def mat_at(u, v):
        h_ = -0.74 + u * (1.42 + 0.05 * np.sin(v * 17) + 0.04 * np.sin(v * 7 + 1))
        P = np.stack([np.sin(v * 1.25), np.cos(v * 1.25), h_ * 0], -1) * np.sqrt(np.clip(1 - h_ * h_, 0, 1))[..., None] ** 0.8 * R * 0.93
        P[..., 2] = h_ * R[2]
        P = P + c
        return P + nrm((P - c) * V(1, 1, 0)) * (0.007 * row(P))[..., None]

    def matting(P, N, q=None):
        out = ((P - c) * N).sum(1) > 0
        q = WILLOW * (0.35 + 0.6 * noise(P, 22))[:, None] * (0.6 + 0.4 * row(P))[:, None]
        lit = ~out * ss(0.8, 0.15, np.linalg.norm(P - V(0, 0.1, 2.6), axis=1))
        return mix(q, rgb("#a86b34") * (0.6 + 0.5 * noise(P, 22))[:, None], lit * 0.75)
    parts.append(sheetgrid("backmat", mat_at, matting, "wood", (113, 113), (np.linspace(0, 1, 9), np.linspace(-1, 1, 13)), 0.02))

    def warm(P, N):  # its inner side in the light of the candles
        d = np.linalg.norm(P - V(0, 0.12, 2.55), axis=1)
        return mix(FIRE, rgb("#c8601c"), ss(0.3, 0.75, d)) * ((((P - c) * N).sum(1) < 0) * (0.25 + 0.95 * ss(1.0, 0.25, d)) * (0.45 + 0.4 * row(P) + 0.3 * noise(P, 22)))[:, None]
    ember(parts[-1], warm)
    # Head: a skep of straw, hollow; two burnt holes and the bees' door for a mouth.
    h, M = V(*E["head"]), rot(x=10, y=7, z=-3)
    at = lambda x, y, z: h + M @ V(x, y, z)  # noqa: E731
    loc = lambda P: (P - h) @ M  # noqa: E731
    prof = lambda z: np.interp(z, (-0.36, -0.3, -0.12, 0.1, 0.27, 0.38, 0.45, 0.47), (0.33, 0.345, 0.35, 0.315, 0.235, 0.14, 0.05, 0.0))  # noqa: E731
    coil = lambda P: np.abs(np.sin(np.pi * (loc(P)[..., 2] + 0.36 + 0.05 * np.arctan2(loc(P)[..., 0], -loc(P)[..., 1]) / math.tau) / 0.05)) ** 0.7  # noqa: E731

    def skep(P):
        q = loc(P)
        r = np.hypot(q[..., 0], q[..., 1] * 1.05)
        out = np.maximum(r - prof(q[..., 2]), np.maximum(q[..., 2] - 0.47, -0.36 - q[..., 2] + 0.02 * np.sin(np.arctan2(q[..., 0], q[..., 1]) * 5))) * 0.8 - 0.017 * coil(P)
        ins = np.maximum(r - prof(q[..., 2] + 0.045) + 0.052, q[..., 2] - 0.38) * 0.8
        return np.maximum(out, -ins)
    s = Sdf()
    s.fn(skep, h - 0.6, h + 0.6, k=0.004)
    polys = {"R": [(-0.215, 0.035), (-0.12, 0.085), (-0.05, 0.05), (-0.065, -0.01), (-0.15, -0.045), (-0.21, -0.02)], "L": [(0.06, 0.035), (0.13, 0.055), (0.21, -0.005), (0.215, -0.055), (0.14, -0.06), (0.075, -0.025)],
             "M": [(-0.115, -0.29), (-0.1, -0.2), (-0.045, -0.165), (0.05, -0.16), (0.1, -0.205), (0.115, -0.28), (0.04, -0.25), (-0.03, -0.265)]}
    cut = lambda P: np.min([poly(loc(P)[..., 0], loc(P)[..., 2], p) for p in polys.values()], 0) - 0.012 + 0.03 * (noise(P, 20, 4) - 0.5)  # noqa: E731
    s.fn(lambda P: np.maximum(cut(P), loc(P)[..., 1] + 0.05) * 0.8, h - 0.5, h + 0.5, k=0.012, mode="-")

    def strawhat(P, N, c_):
        q = loc(P)
        n = noise(np.stack([np.arctan2(q[:, 0], -q[:, 1]) * 0.35, q[:, 2] * 9, q[:, 1] * 0], -1).astype(np.float32), 10, 3)
        c_ = mix(STRAW[3] * 0.75, STRAW[0] * 0.95, n)
        a = np.arctan2(q[:, 0], -q[:, 1])
        c_ = c_ * (0.35 + 0.75 * coil(P))[:, None]
        c_ = mix(c_, ROPE * 0.55, (np.abs(np.sin(a * 13 + np.floor((q[:, 2] + 0.36) / 0.05) * 0.8)) < 0.16) * 0.7)
        c_ = mix(c_, rgb("#2d2a1f"), ss(0.46, 0.66, fbm(P, 5, 4, 8)) * 0.6)
        c_ = mix(c_, MOSS, ss(0.2, 0.8, N[:, 2]) * ss(0.45, 0.6, fbm(P, 8, 3, 6)) * 0.7)
        fr = q[:, 1] < 0
        c_ = mix(c_, rgb("#120d09"), fr * ss(0.055, 0.0, cut(P)) * 0.9)
        ins = np.hypot(q[:, 0], q[:, 1] * 1.05) < prof(q[:, 2]) - 0.025
        lit = ss(0.32, -0.25, q[:, 2])
        return mix(c_, rgb("#8a4f22") * (0.35 + 0.9 * lit)[:, None], ins * 0.9)
    parts.append(named(S.body("skep", s, mat("wood"), 0.0105, 30000, strawhat, uv=3, ao=0.6), 1500, 1.7))

    def hollow(P, N):
        q = loc(P)
        ins = np.hypot(q[:, 0], q[:, 1] * 1.05) < prof(q[:, 2]) - 0.02
        return mix(rgb("#c8601c"), FIRE, ss(0.1, -0.3, q[:, 2])) * (ins * (0.5 + 0.5 * ss(0.32, -0.25, q[:, 2])) * (0.5 + 0.5 * coil(P)))[:, None]
    ember(parts[-1], hollow)
    parts += lantern("head_", h, M, V(0.27, 0.25, 0.24), 0.2, V(0.02, 0.0, -0.24), rng, 0.85)
    cr = []
    for i in range(17):  # a crown of thin bare twigs, woven at the foot
        a = i * math.tau / 17 + rng.uniform(-0.1, 0.1)
        r0, up = 0.215, rng.uniform(0.3, 0.62) * (1.25 if abs(math.cos(a)) < 0.6 else 0.8)
        p = at(math.sin(a) * r0, -math.cos(a) * r0, 0.27)
        o = M @ V(math.sin(a), -math.cos(a), 0)
        q = p + o * 0.1 + V(0, 0, up * 0.45)
        cr.append(([p, q, q + o * 0.11 + V(rng.normal(0, 0.05), 0, up * 0.55)], [0.019, 0.013, 0.002], WOOD * 0.7, WOOD_D * 1.5))
        if i % 2:
            cr.append(([q, q + o * 0.05 + V(rng.normal(0, 0.09), rng.normal(0, 0.05), 0.12), q + o * 0.12 + V(rng.normal(0, 0.12), 0, 0.2)], [0.01, 0.007, 0.0015], WOOD * 0.6, WOOD_D * 1.5))
    for j in range(3):
        cr.append(([at(math.sin(a) * (0.235 + 0.018 * math.sin(a * 5 + j * 2)), -math.cos(a) * (0.225 + 0.018 * math.sin(a * 5 + j * 2)), 0.27 + 0.028 * j + 0.018 * math.cos(a * 5 + j * 2)) for a in np.linspace(0, math.tau, 21)], [0.017] * 21, WOOD * 0.75, WOOD * 0.75))
    parts.append(tube("crown", cr, "bark", 4, 1))
    it = knots["head"]
    for i in range(16):
        a = i * math.tau / 16 + rng.uniform(-0.15, 0.15)
        straw(it, at(math.sin(a) * 0.21, -math.cos(a) * 0.21, 0.3), M @ V(math.sin(a) * 0.7, -math.cos(a) * 0.7, 1), 3, 0.38, 0.35, rng, 0.026, 0.7, 0.02)
    ring_straw(it, at(0, 0, -0.33), M @ V(0, 0, -1), 0.3, 44, 0.3, 0.5, rng, 0.028, 0.2)
    bind["chest"].append(((0, 0.02, 3.42), (0, -0.05, 3.56), 0.1, 5))
    # Ribbons of the harvest feast, long faded.
    for nm, pts, w, col, f in (("ragR", [(-0.92, -0.2, 3.3), (-0.96, -0.32, 3.0), (-0.95, -0.27, 2.5)], 0.055, BLOOD * 0.95, (0, -1, 0)), ("ragL", [(0.98, -0.22, 3.42), (1.0, -0.34, 3.1), (0.98, -0.28, 2.72)], 0.05, HOME, (0, -1, 0)),
                              ("ragB", [(0.12, -0.32, 2.02), (0.14, -0.42, 1.7), (0.13, -0.38, 1.18)], 0.075, SLATE, (0, -1, 0)), ("ragC", [(-0.13, -0.32, 2.02), (-0.16, -0.41, 1.75), (-0.15, -0.4, 1.36)], 0.06, BLOOD * 0.9, (0, -1, 0))):
        s = strip(pts, w, len(pts) + w * 90, col, f)
        parts.append(named(S.body(nm, s, mat("sackcloth"), 0.0098, 4000, homespun(NONE, 0, 5, fade=np.asarray(col) * 1.3), uv=4), 240))
    for n, it in knots.items():
        if it:
            parts.append(locks("st_" + n, it, m="leaf"))
        if bind[n]:
            parts.append(bound("tie_" + n, bind[n], 120 * len(bind[n])))
    return parts


def lantern(pre, h, M, R, wax_h, foot, rng, dim=1.0):
    """What burns in a hollow head: a candle, and the back of the hollow lit by it (the front stays open)."""
    s = Sdf()
    p = melted(s, h + M @ foot, wax_h, 0.042, rng)
    out = [named(S.body(pre + "candle", s, mat("wax"), 0.0065, 3000, waxen([p]), uv=5, ao=0.2), 170), tube(pre + "flame", [flame(p - V(0, 0, 0.01), 0.085, 0.021)], "glow", 7, 3)]
    def bowl(u, v):  # the back half of an egg, seen from within
        a, b = v * 1.72, (u - 0.5) * math.pi * 0.985
        return h + (np.stack([np.sin(a) * np.cos(b), np.cos(a) * np.cos(b), np.sin(b)], -1) * R) @ M.T

    def lit(P, N):
        d = np.linalg.norm(P - p - V(0, 0, 0.05), axis=1)
        q = (P - h) @ M
        c = mix(rgb("#d98a45"), rgb("#2e1206"), ss(0.07, 0.42, d))
        return c * (0.55 + 0.6 * fbm(P, 16, 3))[:, None] * ss(0.24, -0.08, q[:, 2])[:, None] * dim
    ember(out[0], lambda P, N: FIRE * (0.3 + 0.6 * ss(0.14, 0.0, np.linalg.norm(P - p, axis=1)))[:, None])

    def lamp(P, N):
        d = np.linalg.norm(P - p - V(0, 0, 0.05), axis=1)
        c = mix(FIRE, rgb("#c8601c"), ss(0.08, 0.36, d))
        return c * (0.55 + 0.6 * fbm(P, 16, 3))[:, None] * (0.65 + 0.35 * ss(0.24, -0.02, ((P - h) @ M)[:, 2]))[:, None] * 1.35
    out.append(sheetgrid(pre + "lining", bowl, lit, "glow_soft", (41, 57), (np.linspace(0, 1, 9), np.linspace(-1, 1, 12))))
    ember(out[-1], lamp)
    return out


C.MATS["glow_soft"] = ("none", 0.9, 0.0, 0.34, True)


# ------------------------------------------------------------------ pumpkin head

RIND, RIND_B, RIND_L = rgb("#54693c"), rgb("#8c9c94"), rgb("#c6c2a8")


def rind(axis_ang, ribs, seed=0, base=lerp(RIND, rgb("#5e6f5e"), 0.55), dark=None):
    """Weathered skin of a gourd: ribs darker in the furrows, bone streaks, warts, mildew."""
    def f(P, N, c):
        a = axis_ang(P)
        fur_ = np.abs(np.cos(a * ribs / 2)) ** 0.5
        n = fbm(P, 9, 4, seed)
        c = np.asarray(base) * (0.36 + 0.62 * n)[:, None]
        q = np.stack([np.cos(a) * 1.2, np.sin(a) * 1.2, (P * V(0.4, 0.4, 0.4)).sum(1)], -1).astype(np.float32)
        c = mix(c, RIND_B * 0.5, ss(0.52, 0.7, noise(q, 7, seed + 1)) * 0.6)
        c = mix(c, RIND_L * 0.58, ss(0.63, 0.74, noise(q, 13, seed + 2)) * ss(0.4, 0.8, fur_) * 0.7)
        c = c * (0.45 + 0.6 * fur_)[:, None]
        c = mix(c, rgb("#3a3626"), ss(0.56, 0.7, fbm(P + 2, 6, 4, seed + 5)) * 0.7)
        return mix(c, rgb("#7d8272"), ss(0.6, 0.7, noise(P, 55, seed + 6)) * ss(0.4, 0.6, fbm(P, 7, 3, seed + 8)) * 0.45)
    return f


def curl(p, d, L, r, seed, turns=2.2):
    """A tendril."""
    g = np.random.default_rng(seed)
    p, d = V(*p), nrm(V(*d))
    M = frame(d)
    pts = []
    for i in range(13):
        f = i / 12
        R = L * 0.13 * f * (1.25 - f * 0.7)
        a = f * turns * math.tau + g.uniform(0, 6) * (i == 0)
        pts.append(p + d * L * f * (1 - 0.25 * f) + M @ V(math.cos(a) * R, math.sin(a) * R, 0) - V(0, 0, 0.25 * L * f * f))
    return (pts, [r * (1 - 0.75 * i / 12) for i in range(13)], rgb("#5d6a42"), rgb("#7c8358"))


VINE = rgb("#5a5a40")


def viny(seed=0, mud=0.3):
    def f(P, N, c):
        c = c * (0.5 + 0.8 * noise(P * V(1, 1, 0.5), 32, seed))[:, None]
        c = mix(c, rgb("#4d6038"), ss(0.48, 0.64, fbm(P, 6, 3, seed + 2)) * 0.6)
        c = mix(c, WOOD_D * 0.8, ss(0.5, 0.68, fbm(P + 4, 8, 4, seed + 3)) * 0.65)
        c = mix(c, rgb("#8e8d74"), ss(0.62, 0.72, noise(P, 48, seed + 4)) * 0.35)
        return mix(c, MUD, ss(mud, 0.0, P[:, 2] + 0.12 * (fbm(P, 8, 3) - 0.5)) * 0.75)
    return f


def pumpkin_head():
    rng = np.random.default_rng(820)
    E = GR.PUMPKIN
    parts = []
    s = Sdf()
    limb(s, rng, [(0, 0.05, 0.9), (0.01, 0.1, 1.12), (0, 0.13, 1.36), (0, 0.08, 1.58), (0, -0.02, 1.8)], [0.115, 0.095, 0.15, 0.17, 0.095], 9, 2.6, VINE, thick=0.36, core=0.74, k=0.004)
    for sx in (-1, 1):
        sh = V(*E["armL" if sx > 0 else "armR"][0])
        limb(s, rng, [(sx * 0.03, 0.08, 1.5), (sx * 0.1, 0.07, 1.64), sh], [0.07, 0.075, 0.072], 4, 1.2, VINE, k=0.012)
        limb(s, rng, [(sx * 0.03, 0.08, 1.05), (sx * 0.09, 0.06, 0.98), (sx * 0.12, 0.04, 0.9)], [0.07, 0.08, 0.075], 4, 1, VINE, k=0.012)
        for z in (1.28, 1.4, 1.51):  # vines round the hollow chest like ribs
            s.chain([(0.0, 0.2, z + 0.06), (sx * 0.15, 0.13, z + 0.04), (sx * 0.15, -0.03, z), (sx * 0.02, -0.075, z - 0.04)], [0.016, 0.019, 0.018, 0.01], k=0.01, col=VINE * 1.15)
    s.disp(lambda P: 0.008 * (fbm(P, 22, 3, 3) - 0.5))
    parts.append(named(S.body("trunk", s, mat("bark"), 0.0085, 26000, viny(1), uv=4), 2300))
    ups, tips = [], []
    for sd, sx in (("L", 1), ("R", -1)):
        a = [V(*p) for p in E["arm" + sd]]
        s = Sdf()
        limb(s, rng, [a[0], lerp(a[0], a[1], 0.5) + V(sx * 0.02, 0.01, 0), a[1], lerp(a[1], a[2], 0.5) + V(sx * 0.01, 0.01, 0), a[2] + (a[3] - a[2]) * 0.1], [0.07, 0.056, 0.055, 0.05, 0.044], 5, 3.4, VINE, thick=0.46, core=0.66, k=0.003)
        s.ell(a[1], (0.055, 0.055, 0.06), k=0.03, col=VINE * 0.8)
        d = nrm(a[3] - a[2])
        for i, (f, L) in enumerate(((-0.6, 0.32), (-0.2, 0.41), (0.2, 0.4), (0.55, 0.33), (1.5, 0.24))):  # fingers of vine, long as sickles
            o = V(sx * 0.12 * (1 - abs(f)), -math.sin(f), 0)
            p0 = a[2] + d * 0.03 + V(0, -f * 0.035, 0)
            p1 = p0 + nrm(d + o * 0.7 + V(sx * 0.3, 0, 0)) * L * 0.4
            p2 = p1 + nrm(d + o * 0.45) * L * 0.3
            p3 = p2 + nrm(d + V(-sx * 0.5, -0.35, 0)) * L * 0.32
            s.chain([p0, p1, p2], [0.024, 0.02, 0.015], k=0.012, col=VINE * 0.9)
            s.ell(p1, 0.0215, k=0.01, col=VINE * 0.7)
            s.chain([p2, p3], [0.0145, 0.0035], k=0.006, col=rgb("#2f2a20"))
        s.disp(lambda P: 0.006 * (fbm(P, 26, 3, 3) - 0.5))
        parts.append(named(S.body("arm" + sd, s, mat("bark"), 0.0066, 17000, viny(3 + sx, 0.0), uv=5), 1750))
        g = [V(*p) for p in E["leg" + sd]]
        s = Sdf()
        limb(s, rng, [g[0] + V(0, 0, 0.02), lerp(g[0], g[1], 0.5) + V(sx * 0.02, 0, 0), g[1], lerp(g[1], g[2], 0.5) + V(0, 0.015, 0), g[2]], [0.09, 0.075, 0.062, 0.057, 0.05], 5, 3.0, VINE, thick=0.46, core=0.66, k=0.003)
        s.ell(g[1] + V(0, -0.02, 0), (0.06, 0.06, 0.07), k=0.03, col=VINE * 0.8)
        for f, L in ((-55, 0.2), (-20, 0.27), (14, 0.26), (48, 0.19), (170, 0.15)):
            dd = V(math.sin(math.radians(f)), -math.cos(math.radians(f)), 0)
            q = g[2] * V(1, 1, 0)
            s.chain([g[2], q + dd * L * 0.4 + V(0, 0, 0.055), q + dd * L * 0.75 + V(0, 0, 0.02), q + dd * L + V(0, 0, 0.002)], [0.04, 0.03, 0.02, 0.006], k=0.02, col=VINE * 0.75)
        s.disp(lambda P: 0.007 * (fbm(P, 24, 3, 5) - 0.5))
        parts.append(named(S.body("leg" + sd, s, mat("bark"), 0.0076, 15000, viny(6 + sx), uv=5), 1500))
        ups.append(curl(a[1] + V(sx * 0.03, 0.03, 0), (sx, 0.3, 0.5), 0.24, 0.007, 11 + sx))
        ups.append(curl(lerp(a[0], a[1], 0.6), (sx, -0.6, 0.1), 0.18, 0.006, 21 + sx))
    # The head: hollow, its wall a thumb thick.
    h, M = V(*E["head"]), rot(x=-9, y=7, z=0)
    at = lambda x, y, z: h + M @ V(x, y, z)  # noqa: E731
    loc = lambda P: (P - h) @ M  # noqa: E731
    ang = lambda P: np.arctan2(loc(P)[..., 0], -loc(P)[..., 1])  # noqa: E731
    R = V(0.31, 0.29, 0.235)

    def field(P, k):
        q = loc(P) / k
        r = np.hypot(q[..., 0], q[..., 1])
        rib = 1 + (0.052 * np.abs(np.cos(ang(P) * 6)) ** 0.6 - 0.035) * ss(0.0, 0.2, r)
        z = q[..., 2] + 0.055 * np.exp(-(r / 0.09) ** 2) * np.sign(q[..., 2]) + 0.03 * q[..., 0]
        return (np.sqrt((r / rib) ** 2 + (z * R[0] / R[2]) ** 2) - R[0]) * 0.72
    s = Sdf()
    s.fn(lambda P: np.maximum(field(P, 1.0), -field(P, V(0.885, 0.885, 0.86))), h - 0.42, h + 0.42, k=0.004)
    polys = {"R": [(-0.2, 0.012), (-0.15, 0.062), (-0.055, 0.1), (-0.036, 0.055), (-0.07, 0.018), (-0.13, -0.01), (-0.19, -0.03)],
             "L": [(0.05, 0.072), (0.13, 0.052), (0.205, -0.012), (0.2, -0.045), (0.135, -0.028), (0.075, 0.0), (0.042, 0.035)],
             "N": [(-0.012, 0.012), (0.014, -0.032), (-0.022, -0.038)],
             "M": [(-0.205, -0.14), (-0.165, -0.085), (-0.1, -0.06), (-0.062, -0.058), (-0.058, -0.086), (-0.02, -0.088), (-0.016, -0.056), (0.05, -0.056), (0.12, -0.075), (0.195, -0.13), (0.19, -0.152), (0.12, -0.12), (0.075, -0.112), (0.07, -0.09), (0.035, -0.088), (0.03, -0.11), (-0.05, -0.118), (-0.12, -0.128), (-0.18, -0.15)]}
    cut = lambda P: np.min([poly(loc(P)[..., 0], loc(P)[..., 2], p) for p in polys.values()], 0) - 0.004 + 0.008 * (noise(P, 30, 4) - 0.5)  # noqa: E731
    s.fn(lambda P: np.maximum(cut(P), loc(P)[..., 1] + 0.06), h - 0.4, h + 0.4, k=0.007, mode="-")
    lid = lambda P: np.hypot(loc(P)[..., 0], loc(P)[..., 1]) - 0.135 - 0.013 * np.sin(ang(P) * 5) - 0.012 * np.sin(ang(P) * 11)  # noqa: E731
    s.disp(lambda P: 0.016 * ss(0.007, 0.0, np.abs(lid(P))) * (loc(P)[..., 2] > 0.1))
    warts = [(S.hit(s, h, M @ V(math.sin(a), -math.cos(a), z), 0.6), r) for a, z, r in zip(rng.uniform(0.5, 5.8, 40), rng.uniform(-0.4, 0.8, 40), rng.uniform(0.006, 0.017, 40))]
    for p, r in warts:
        s.ell(p, r, k=0.012)
    s.disp(lambda P: 0.006 * (fbm(P, 16, 3, 3) - 0.5))
    skin_ = rind(ang, 12, 3)

    def carved(P, N, c):
        q = loc(P)
        c = skin_(P, N, c)
        for p, r in warts:
            c = mix(c, RIND_L * 0.5, ss(r * 1.8, r * 0.8, np.linalg.norm(P - p, axis=1)) * 0.6)
        out = field(P, 1.0) > -0.0085
        flesh = rgb("#9c8452") * (0.55 + 0.7 * fbm(P, 30, 3))[:, None]
        c = np.where((~out & (cut(P) > -0.03) & (field(P, V(0.885, 0.885, 0.86)) > 0.002))[:, None], flesh, c)
        c = mix(c, rgb("#1b140c"), out * (q[:, 1] < 0) * ss(0.017, 0.0, cut(P)) * 0.8)
        for x0, z0, L in ((-0.15, -0.01, 0.1), (0.15, -0.035, 0.1), (0.07, -0.1, 0.09)):
            c = mix(c, rgb("#262015"), out * (q[:, 1] < 0) * ss(0.012, 0.003, np.abs(q[:, 0] - x0 - 0.006 * np.sin(q[:, 2] * 50))) * ss(z0, z0 - 0.02, q[:, 2]) * ss(z0 - L, z0 - L * 0.4, q[:, 2]) * 0.6)
        ins = field(P, V(0.885, 0.885, 0.86)) < 0.004
        return np.where(ins[:, None], rgb("#7a4a22") * (0.25 + 0.5 * ss(0.2, -0.15, q[:, 2]))[:, None], c)
    head = named(S.body("head", s, mat("rind"), 0.0062, 34000, carved, uv=4, ao=0.6), 3300, 1.8)
    light = PF._decimated(head, 3300)
    light.name = "low_head"
    head["low"] = light.name
    parts.append(head)

    def cutwall(P):  # the flesh of the openings and a little of the hollow round them
        return (field(P, 1.0) < -0.007) & (cut(P) > -0.03) & (cut(P) < 0.03) & (loc(P)[..., 1] < 0.0) & (loc(P)[..., 2] > -0.162)
    wall, thin = shell_of("in_walls", head, cutwall, 0.0025), shell_of("low_in_walls", light, cutwall, 0.0025)
    wall["low"] = thin.name
    ember(wall, lambda P, N: FIRE * (0.3 + 0.45 * ss(-0.007, -0.03, field(P, 1.0)))[:, None] * (0.7 + 0.5 * fbm(P, 30, 3))[:, None])
    parts.append(named(wall, dense=1.8))
    parts += lantern("in_", h, M, R * V(0.8, 0.8, 0.77), 0.085, V(0.015, 0.0, -0.165), rng, 0.75)
    st = Sdf()
    st.chain([at(0, 0, 0.17), at(0.0, 0.015, 0.23), at(0.035, 0.04, 0.3), at(0.1, 0.045, 0.335)], [0.05, 0.034, 0.027, 0.031], k=0.015, col=rgb("#6f7050"))
    for i in range(5):
        a = i * math.tau / 5
        st.chain([at(0, 0, 0.225), at(math.sin(a) * 0.055, -math.cos(a) * 0.055, 0.186), at(math.sin(a) * 0.115, -math.cos(a) * 0.115, 0.2)], [0.02, 0.017, 0.005], k=0.014, col=rgb("#6f7050"))
    st.disp(lambda P: 0.006 * np.sin(ang(P) * 6))
    parts.append(named(S.body("stem", st, mat("bark"), 0.0058, 4500, grain(5, 0.4, moss=0.5), uv=5), 380))
    ups.append(curl(at(0.03, 0.03, 0.27), M @ V(-1, 0.2, 0.7), 0.28, 0.008, 33))
    parts.append(tube("curl_head", [ups.pop()], "bark", 4, 1))
    parts += [tube("curl_arm" + sd, ups[i:i + 2], "bark", 4, 1) for sd, i in (("L", 0), ("R", 2))]
    # The mantle: big sick leaves in three rows over the shoulders, longer down the back.
    ch, up_ = [], {"L": [], "R": []}
    k = 0
    for row, (z, r, L, n, droop) in enumerate(((1.6, 0.17, 0.42, 9, 0.85), (1.68, 0.15, 0.35, 9, 0.6), (1.76, 0.1, 0.27, 8, 0.35))):
        for i in range(n):
            a = (i + 0.5 * (row % 2)) * math.tau / n + rng.uniform(-0.12, 0.12)
            back = 0.5 - 0.5 * math.cos(a)
            if row == 0 and back < 0.18:
                continue
            o = V(math.sin(a), -math.cos(a), 0)
            LL = L * (0.85 + 0.55 * back) * rng.uniform(0.85, 1.15)
            p = V(0, 0.05, z) + o * V(r * 1.45, r, 0)
            tw = V(*rng.normal(0, 0.22, 3))
            ch.append((p, o + V(0, 0, -0.12) + tw, V(0, 0, 1) + o * 0.5 + tw, LL, LL * rng.uniform(0.38, 0.5), LEAF[k % 5] * rng.uniform(0.65, 1.2), droop * rng.uniform(0.9, 1.5), -0.24, "gourd", 100 + k))
            k += 1
    for sd, sx in (("L", 1), ("R", -1)):
        a = [V(*p) for p in E["arm" + sd]]
        for f, y, L in ((0.12, -0.6, 0.27), (0.3, 0.5, 0.27), (0.5, -0.2, 0.22), (0.8, 0.6, 0.17)):
            up_[sd].append((lerp(a[0], a[1], f), V(sx, y, 0.1), V(sx * 0.3, 0, 1), L, L * 0.47, LEAF[k % 5] * rng.uniform(0.8, 1.1), 0.75, -0.18, "gourd", 100 + k))
            k += 1
    parts += [foils("mantle", ch, dense=0.8), foils("leavesL", up_["L"], dense=0.8), foils("leavesR", up_["R"], dense=0.8)]
    hd = [(at(-0.03, 0.05, 0.215), M @ V(-0.8, 0.75, 0.2), V(0, 0, 1), 0.24, 0.125, LEAF[1], 0.45, -0.15, "gourd", 301), (at(0.06, 0.06, 0.21), M @ V(0.9, 0.5, 0.25), V(0, 0, 1), 0.2, 0.1, LEAF[3], 0.4, -0.15, "gourd", 302)]
    parts.append(foils("leaves_head", hd, dense=0.8))
    # At the hip hang two small ones that never ripened, and a skirt of leaves.
    g = Sdf()
    small = [(V(-0.255, 0.02, 0.86), 0.07, 0.9), (V(-0.235, 0.12, 0.75), 0.052, 1.1)]
    for c, r, f in small:
        g.fn(lambda P, c=c, r=r, f=f: (np.sqrt((np.hypot(P[..., 0] - c[0], P[..., 1] - c[1]) / (1 + 0.09 * np.abs(np.cos(np.arctan2(P[..., 0] - c[0], P[..., 1] - c[1]) * 4)))) ** 2 + ((P[..., 2] - c[2]) * f) ** 2) - r) * 0.8, c - 0.12, c + 0.12, k=0.004)
        g.chain([c + V(0, 0, r * 0.8), c + V(0.01, 0.03, r + 0.05), V(-0.12, 0.05, 1.03)], [0.013, 0.009, 0.01], k=0.01, col=VINE)
    a2 = lambda P: np.where(P[:, 2] > 0.8, np.arctan2(P[:, 0] + 0.255, P[:, 1] - 0.02), np.arctan2(P[:, 0] + 0.235, P[:, 1] - 0.12))  # noqa: E731
    parts.append(named(S.body("small", g, mat("rind"), 0.0062, 5000, lambda P, N, c: np.where((P[:, 2] > 0.925)[:, None], viny(2)(P, N, c), rind(a2, 8, 9, base=rgb("#64715a"))(P, N, c)), uv=5), 420))
    sk = []
    for i, a in enumerate((0.75, 1.7, 2.35, 3.05, 3.7, 4.5, 5.75)):  # torn leaves hang from the hips, most of them behind
        o = V(math.sin(a), -math.cos(a), 0)
        L = 0.36 * rng.uniform(0.75, 1.25)
        sk.append((V(0, 0.05, 1.02) + o * 0.11, o * 0.42 + V(0, 0, -1), o + V(0, 0, 0.3), L, L * rng.uniform(0.28, 0.38), LEAF[i % 5] * 0.8, 0.12, -0.3, "gourd" if i % 2 else "lance", 400 + i))
    parts.append(foils("skirt", sk, dense=0.8))
    return parts


# ------------------------------------------------------------------ gourd crawler

def gourd_crawler():
    rng = np.random.default_rng(930)
    E = GR.GOURD
    parts = []
    c, R = V(*E["mid"]), V(0.45, 0.56, 0.35)
    ang = lambda P: np.arctan2(P[..., 0] - c[0], P[..., 2] - c[2])  # noqa: E731  ribs run from the stalk behind to the snout

    def field(P, k=1.0):
        q = (P - c) / k
        a = np.arctan2(q[..., 0], q[..., 2])
        rib = 1 + (0.085 * np.abs(np.cos(a * 5 + 0.4 * np.sin(q[..., 1] * 5))) ** 0.7 - 0.05)
        wide = 1 + 0.10 * np.sin(q[..., 1] * 5.5 + 2.4)  # pear-shaped: a waist before the stalk
        r = np.hypot(q[..., 0] / R[0], q[..., 2] / R[2]) / rib / wide
        y = (q[..., 1] + 0.05 * np.exp(-(r / 0.2) ** 2) * -np.sign(q[..., 1])) / R[1]
        return (np.sqrt(r * r + y * y) - 1) * 0.33 * k

    def split(P):  # where it has burst: a crooked line, higher behind
        x, y = P[..., 0], P[..., 1]
        a = np.arctan2(x, -(y - 0.1))
        return P[..., 2] - (c[2] + 0.035 + 0.12 * (y + 0.1) + 0.022 * np.abs(((a * 3.1 + 0.3) % 2) - 1) + 0.02 * np.sin(a * 9 + 1) + 0.03 * np.sin(a * 2))
    warts = []
    for a, y, r in zip(rng.uniform(0, math.tau, 90), rng.uniform(-0.9, 0.85, 90), rng.uniform(0.008, 0.03, 90) ** 1.0):
        d = nrm(V(math.sin(a) * math.sqrt(1 - y * y), y, math.cos(a) * math.sqrt(1 - y * y)))
        q = c + d * np.linspace(0.2, 0.75, 111)[:, None]
        p = q[np.argmin(np.abs(field(q.astype(np.float32))))]
        if abs(float(split(p[None])[0])) > r + 0.015:
            warts.append((p, r * (1.0 if p[2] > c[2] else 0.7)))
    skin_ = rind(lambda P: ang(P) + 0.08 * np.sin((P[..., 1] - c[1]) * 5), 10, 5, base=rgb("#6c7a62"))

    def shell(up):
        s = Sdf()
        s.fn(lambda P: field(P), c - 0.72, c + 0.72, k=0.004)
        for p, r in warts:
            if (p[2] > c[2] + 0.03) == up:
                s.ell(p, (r, r, r * 0.85), k=0.02)
        s.fn(lambda P: field(P, 0.865), c - 0.72, c + 0.72, k=0.012, mode="-")
        s.disp(lambda P: 0.008 * (fbm(P, 12, 3, 3) - 0.5))
        if up:
            s.clip(lambda P: 0.006 - split(P))
        else:
            s.clip(lambda P: np.where(P[..., 1] > 0.36, -1.0, split(P) + 0.006))
        return s

    def paint(P, N, q):
        q = skin_(P, N, q)
        for p, r in warts:
            q = mix(q, RIND_L * 0.5, ss(r * 1.5, r * 0.5, np.linalg.norm(P - p, axis=1)) * 0.55)
        d = field(P)
        sp = np.abs(split(P))
        q = mix(q, rgb("#231d14"), (d > -0.012) * ss(0.028, 0.004, sp) * 0.75)
        meat = mix(rgb("#6f6644"), rgb("#2c2718"), ss(0.02, 0.22, -split(P) + 0.1 * (fbm(P, 9, 3) - 0.5)))
        meat = meat * (0.5 + 0.8 * noise(P * V(1, 0.5, 1), 34, 3))[:, None]
        q = np.where((d < -0.0125)[:, None], meat, q)
        return mix(q, MUD, ss(0.36, 0.2, P[:, 2] + 0.08 * (fbm(P, 9, 3) - 0.5)) * 0.65)
    parts.append(named(S.body("lid", shell(True), mat("rind"), 0.0095, 30000, paint, uv=3), 3000, 1.3))
    parts.append(named(S.body("bowl", shell(False), mat("rind"), 0.0095, 30000, paint, uv=3), 2900, 1.2))
    # Teeth of splintered rind and bone along both rims, crooked, of all lengths; two rows below.
    up_, lo_ = [], []

    def rim(a, k):
        d = V(math.sin(a), -math.cos(a), 0)
        y = np.linspace(0.05, 0.9, 200)[:, None] * d + V(0, 0.05, 0)
        z = c[2] + 0 * y[:, 0]
        q = np.stack([y[:, 0], y[:, 1], z], 1).astype(np.float32)
        q[:, 2] -= split(q)
        i = int(np.argmin(np.abs(field(q, k))))
        return q[i], d
    for up, n, big in ((True, 23, 1.0), (False, 21, 1.1)):
        for i in range(n):
            a = -2.15 + 4.3 * (i + rng.uniform(0.25, 0.75)) / n
            p, d = rim(a, 0.95)
            front = 0.45 + 0.55 * max(0.0, math.cos(a * 0.75))
            L = 0.15 * big * front * rng.uniform(0.55, 1.35)
            sg = -1 if up else 1
            out = d * (0.02 if up else 0.045) + V(*rng.normal(0, 0.02, 3))
            b = p - V(0, 0, sg * 0.03) - d * 0.006
            col = lerp(rgb("#a89f80"), rgb("#6e6850"), rng.uniform(0, 1))
            (up_ if up else lo_).append(([b, b + V(0, 0, sg * (0.03 + L * 0.45)) + out, b + V(0, 0, sg * (0.03 + L)) + out * 0.6 - d * 0.015], [0.021 * (0.6 + 0.5 * front), 0.015 * (0.6 + 0.5 * front), 0.0015], col * 0.62, col * 1.1))
    for i in range(13):
        a = -1.5 + 3.0 * (i + rng.uniform(0.2, 0.8)) / 13
        p, d = rim(a, 0.8)
        b = p - V(0, 0, 0.07)
        lo_.append(([b, b + V(0, 0, 0.05) - d * 0.012, b + V(0, 0, 0.085) - d * 0.035], [0.015, 0.011, 0.0012], rgb("#665f48"), rgb("#9b9274")))
    parts += [tube("teethU", up_, "bone", 6, 2, dense=1.2), tube("teethL", lo_, "bone", 6, 2, dense=1.2)]
    # Pulp: strings and flat seeds, sagging between the halves.
    s = Sdf()
    s.ell(c + V(0, 0.05, -0.13), (0.33, 0.42, 0.13), k=0.03)
    s.ell(c + V(0, -0.02, -0.03), (0.15, 0.27, 0.05), k=0.05, mode="-")  # the gullet
    s.ell(c + V(0, 0.12, -0.08), (0.075, 0.13, 0.16), k=0.05, mode="-")
    s.disp(lambda P: 0.03 * (np.abs(noise(P * V(1, 0.45, 1), 13, 3) - 0.5) * 2 - 0.4))

    def pulp(P, N, q):
        n = fbm(P * V(1, 0.4, 1), 22, 3)
        q = mix(rgb("#4a3c20"), rgb("#83744c"), ss(0.3, 0.7, n))
        return mix(q, rgb("#130e08"), ss(0.17, 0.05, np.linalg.norm((P - c - V(0, 0.08, -0.06)) * V(1.1, 0.6, 0.8), axis=1)) * 0.95)
    parts.append(named(S.body("pulp", s, mat("flesh"), 0.0105, 9000, pulp, uv=4), 800))
    sd, strings = [], []
    for i in range(26):
        a, r = rng.uniform(-1.9, 1.9), rng.uniform(0.17, 0.29)
        p = c + V(math.sin(a) * r, 0.03 - math.cos(a) * r * 1.2, -0.03 + rng.uniform(-0.03, 0.012))
        d = V(*rng.normal(0, 1, 3)) * V(1, 1, 0.5)
        d = nrm(d) * 0.024
        sd.append(([p - d, p, p + d], [0.003, 0.0125, 0.0015], rgb("#8d8463"), rgb("#b9b08c")))
    parts.append(tube("seeds", sd, "bone", 5, 2))
    for i in range(9):  # slime strings hang from the upper half
        a = rng.uniform(-1.6, 1.6)
        p, d = rim(a, 0.84)
        p = p + V(0, 0, 0.03)
        L = rng.uniform(0.05, 0.15)
        strings.append(([p, p + V(0.006, 0, -L * 0.5), p + V(0, 0.01, -L)], [0.008, 0.0042, 0.0062], rgb("#8c7b4b"), rgb("#a8986a")))
    parts.append(tube("strings", strings, "flesh", 4, 2))
    # Stalk and a trailing vine with leaves, a tail.
    st = Sdf()
    y0 = c[1] + R[1]
    path = [V(0, y0 - 0.06, c[2] + 0.02), V(0.01, y0 + 0.07, c[2] + 0.07), V(0.05, y0 + 0.2, c[2] + 0.03), V(0.09, y0 + 0.34, c[2] - 0.16), V(0.04, y0 + 0.52, c[2] - 0.28), V(-0.05, y0 + 0.7, c[2] - 0.24)]
    st.chain(path, [0.075, 0.043, 0.034, 0.028, 0.02, 0.008], k=0.02, col=rgb("#6a6b4b"))
    for i in range(5):
        a = i * math.tau / 5 + 0.3
        o = V(math.sin(a), 0, math.cos(a))
        st.chain([path[0] + V(0, 0.07, 0.01), path[0] + V(0, 0.035, 0) + o * 0.085, path[0] + V(0, -0.03, 0) + o * 0.17], [0.03, 0.025, 0.007], k=0.02, col=rgb("#6a6b4b"))
    st.disp(lambda P: 0.007 * np.sin(np.arctan2(P[..., 0] - 0.03, P[..., 2] - c[2]) * 7))
    parts.append(named(S.body("tail", st, mat("bark"), 0.0085, 8000, viny(4, 0), uv=4), 640))
    lv = []
    for i, (q, d, L) in enumerate(((path[1], (-0.9, 0.3, 0.55), 0.34), (path[1], (0.9, 0.0, 0.7), 0.36), (path[2], (0.8, 0.7, 0.4), 0.28), (path[3], (-0.8, 0.7, 0.5), 0.26), (path[4], (0.7, 0.8, 0.5), 0.2), (path[1], (0.1, -0.6, 1), 0.33))):
        lv.append((V(*q), V(*d), V(0, 0, 1), L, L * 0.47, LEAF[i % 5], 0.45, -0.18, "gourd", 500 + i))
    parts.append(foils("leaves", lv, dense=0.8))
    cu = [curl(path[1], (0.6, 0.5, 0.8), 0.3, 0.008, 5), curl(path[2], (-0.7, 0.5, 0.5), 0.26, 0.007, 6), curl(path[4], (-0.8, 0.4, 0.4), 0.22, 0.006, 7)]
    parts.append(tube("curls", cu, "bark", 4, 1))
    # Six legs of twisted root.
    for n, (hip, knee, shin, tip) in GR.gourd_legs().items():
        s = Sdf()
        r = 0.052 if n[-1] != "1" else 0.046
        inn = V(*hip) * V(0.55, 0.8, 1) + V(0, 0, 0.02)
        limb(s, rng, [inn, hip, lerp(V(*hip), V(*knee), 0.55) + V(0, 0, 0.03), knee], [r * 1.35, r * 1.2, r * 0.95, r * 0.8], 4, 2.6, VINE * 0.95, thick=0.5, core=0.66, k=0.003)
        limb(s, rng, [knee, shin, lerp(V(*shin), V(*tip), 0.55) + V(0, 0, 0.02), tip], [r * 0.85, r * 0.72, r * 0.5, 0.006], 4, 3.4, VINE * 0.85, thick=0.5, core=0.66, k=0.003)
        s.ell(knee, (r * 1.15,) * 3, k=0.03, col=VINE * 0.7)
        out = nrm(V(*knee) * V(1, 1, 0))
        s.chain([knee, V(*knee) + out * 0.03 + V(0, 0, 0.09)], [r * 0.5, 0.004], k=0.02, col=VINE * 0.6)
        for j in range(3):  # side roots
            q = lerp(V(*shin), V(*tip), 0.2 + 0.24 * j)
            a = rng.uniform(0, 6)
            s.chain([q, q + V(math.cos(a) * 0.06, math.sin(a) * 0.06, 0.0), q + V(math.cos(a) * 0.1, math.sin(a) * 0.1, -0.05)], [0.012, 0.009, 0.003], k=0.01, col=VINE * 0.75)
        s.disp(lambda P: 0.008 * (fbm(P, 22, 3, 3) - 0.5))
        parts.append(named(S.body(n, s, mat("bark"), 0.0078, 11000, viny(int(n[-1]) + 3, 0.25), uv=4), 900))
    return parts


# ------------------------------------------------------------------ mandrake

def mandrake():
    rng = np.random.default_rng(1040)
    E = GR.MANDRAKE
    parts = []
    SKIN, SKIN_D, SKIN_L = rgb("#8b7a5b"), rgb("#4b3b29"), rgb("#b5a684")
    s = Sdf()
    # A forked root with a belly and hardly any neck.
    s.chain([(0, 0.0, 0.15), (0.006, -0.004, 0.2), (0.012, 0.0, 0.265), (0.004, 0.0, 0.325), (-0.003, 0.0, 0.395), (0, 0.004, 0.465), (0.004, 0.006, 0.53)], [0.056, 0.077, 0.056, 0.042, 0.071, 0.068, 0.036], k=0.03, col=SKIN)
    s.ell((0, -0.03, 0.205), (0.062, 0.055, 0.055), k=0.04, col=SKIN)
    for sd, sx in (("L", 1), ("R", -1)):
        a, b, d = (V(*p) for p in E["leg" + sd])
        s.chain([a + V(0, 0, 0.02), lerp(a, b, 0.5) + V(sx * 0.006, 0, 0), b, lerp(b, d, 0.55), d], [0.045, 0.039, 0.03, 0.031, 0.022], k=0.022, col=SKIN)
        for f, L in ((-38, 0.075), (0, 0.09), (36, 0.07), (165, 0.05)):  # root toes
            o = V(math.sin(math.radians(f + sx * 12)), -math.cos(math.radians(f + sx * 12)), 0)
            q = d * V(1, 1, 0)
            s.chain([d, q + o * L * 0.5 + V(0, 0, 0.016), q + o * L + V(0, 0, 0.003)], [0.019, 0.0125, 0.0028], k=0.012, col=SKIN * 0.85)
        a, b, d, e = (V(*p) for p in E["arm" + sd])
        s.chain([a * V(0.6, 1, 1), a, lerp(a, b, 0.5), b, lerp(b, d, 0.5), d], [0.03, 0.026, 0.021, 0.0185, 0.017, 0.0145], k=0.018, col=SKIN)
        dd = nrm(e - d)
        for f, L in ((-0.75, 0.05), (-0.25, 0.07), (0.25, 0.066), (0.8, 0.046)):
            o = nrm(dd + V(sx * 0.1, -math.sin(f), 0.3 * math.cos(f * 3)))
            s.chain([d, d + o * L * 0.55 + dd * 0.01, d + o * L + V(-sx * 0.012, 0, -0.008)], [0.012, 0.0085, 0.0018], k=0.008, col=SKIN * 0.85)
    # Face: eyes screwed up under heavy lids, bags, a crooked nose of a root stub, the mouth torn open in a scream.
    for sx in (-1, 1):
        s.chain([(sx * 0.069, -0.04, 0.461), (sx * 0.04, -0.072, 0.4815 + sx * 0.003), (sx * 0.011, -0.079, 0.4765)], [0.0105, 0.0165, 0.0105], k=0.013, col=SKIN)
        s.chain([(sx * 0.064, -0.045, 0.437), (sx * 0.038, -0.071, 0.4325), (sx * 0.015, -0.075, 0.441)], [0.008, 0.0125, 0.007], k=0.012, col=SKIN)
        s.ell((sx * 0.037, -0.073, 0.4575), (0.0205, 0.018, 0.0085), rot(y=sx * 16), k=0.009, mode="-")
    s.chain([(0.0, -0.066, 0.472), (0.005, -0.09, 0.449), (0.02, -0.113, 0.425), (0.024, -0.113, 0.405)], [0.0095, 0.0112, 0.0062, 0.0018], k=0.012, col=SKIN)
    m = V(0.002, -0.066, 0.372)
    ring_ = [m + V(math.sin(a) * 0.041, -0.006 + 0.016 * abs(math.sin(a)), math.cos(a) * 0.047) for a in np.linspace(0, math.tau, 13)]
    s.chain(ring_, [0.0105] * 13, k=0.018, col=SKIN)
    s.ell(m + V(0, 0.0, 0), (0.0345, 0.05, 0.0405), k=0.008, mode="-")
    s.ell(m + V(0, 0.03, -0.002), (0.028, 0.045, 0.032), k=0.012, mode="-")
    for i in range(20):  # gnarls
        a, z = rng.uniform(0.9, 5.4), rng.uniform(0.17, 0.5)
        p = S.hit(s, (0, 0, z), (math.sin(a), -math.cos(a), 0), 0.2)
        s.ell(p, rng.uniform(0.006, 0.015), k=0.014, col=SKIN)
    rings = lambda P: np.sin(P[..., 2] * 235 + 17 * fbm(P, 9, 3, 3) + 2.6 * np.sin(np.arctan2(P[..., 0], P[..., 1]) * 2 + P[..., 2] * 9)) * ss(0.36, 0.56, fbm(P, 11, 2, 8))  # noqa: E731
    face = lambda P: ss(0.35, 0.37, P[..., 2]) * (P[..., 1] < -0.03)  # noqa: E731
    s.disp(lambda P: 0.0048 * np.clip(rings(P), 0.1, 1) ** 2 * (1 - 0.5 * face(P)) + 0.0075 * (np.abs(noise(P * V(1, 1, 0.45), 34, 5) - 0.5) * 2 - 0.4) + 0.006 * (fbm(P, 30, 3, 5) - 0.5))

    def root(P, N, c):
        c = c * (0.34 + 0.85 * fbm(P, 22, 4, 2))[:, None]
        c = mix(c, SKIN_L * 0.8, ss(0.52, 0.7, noise(P, 45, 4)) * 0.5)
        c = mix(c, SKIN_D, ss(0.3, 0.9, rings(P)) * 0.55 * (1 - 0.5 * face(P)))
        c = mix(c, rgb("#6d7347"), ss(0.47, 0.54, P[:, 2]) * 0.6)  # green towards the leaves
        c = mix(c, rgb("#2d2318"), ss(0.48, 0.62, fbm(P + 3, 14, 4, 6)) * 0.85)  # earth still on it
        c = mix(c, MUD, ss(0.09, 0.0, P[:, 2]) * 0.7)
        in_ = np.linalg.norm((P - m - V(0, 0.02, 0)) / V(0.036, 0.062, 0.042), axis=1)
        c = mix(c, rgb("#4e2a20"), ss(1.25, 0.95, in_) * 0.85)
        return mix(c, rgb("#0d0705"), ss(1.0, 0.7, in_) * ss(-0.075, -0.05, P[:, 1]))
    plain = S.body("low_body", s, mat("root"), 0.0052, 9000, ao=0)
    ob = named(S.body("body", s, mat("root"), 0.0034, 46000, root, uv=8, ao=0.75), dense=1.2)
    ob["low"] = plain.name
    parts.append(ob)
    t = Sdf()
    t.chain([m + V(0, 0.028, -0.026), m + V(0.002, 0.005, -0.024), m + V(0.004, -0.014, -0.018)], [0.013, 0.0135, 0.0085], k=0.01, squash=((0, 0, 1), 0.55))
    parts.append(named(S.body("tongue", t, mat("flesh"), 0.003, 1500, lambda P, N, c: rgb("#6e4538") * (0.6 + 0.7 * fbm(P, 60, 3))[:, None], uv=9), 160))
    th = []
    for i, (a, L) in enumerate(((-0.75, 0.011), (-0.25, 0.017), (0.42, 0.013), (2.75, 0.012), (3.6, 0.016))):
        p = m + V(math.sin(a) * 0.031, -0.008, math.cos(a) * 0.036)
        d = -nrm(p - m) * V(1, 0, 1)
        th.append(([p - d * 0.005, p + d * L * 0.6, p + d * L + V(0.001, 0, 0)], [0.0055, 0.0046, 0.0024], rgb("#7b6c49"), rgb("#a99c74")))
    parts.append(tube("teeth", th, "bone", 6, 2, dense=1.4))
    parts.append(named(S.eyes("eyes", [((sx * 0.037, -0.0625, 0.457), 0.0128, rgb("#8f8458")) for sx in (-1, 1)], mat("wet"), 10), dense=1.5, keep=True))
    parts.append(named(S.eyes("pupils", [((sx * 0.0345, -0.0745, 0.4555), 0.0036, rgb("#0d0a07")) for sx in (-1, 1)], mat("wet"), 6), keep=True))
    # Hair roots on chin, belly, elbows, crown.
    hr = []
    for i in range(46):
        a, z = rng.uniform(-math.pi, math.pi), rng.choice([rng.uniform(0.13, 0.3), rng.uniform(0.3, 0.345), rng.uniform(0.02, 0.12)])
        o = V(math.sin(a), -math.cos(a), 0)
        if z < 0.12:
            q = V(*E["legL" if i % 2 else "legR"][1]) * V(1, 1, 0) + V(0, 0, z)
            p = S.hit(s, q, o, 0.2)
        else:
            p = S.hit(s, (0, 0, z), o, 0.2)
        L = rng.uniform(0.03, 0.075)
        hr.append(([p - o * 0.004, p + o * L * 0.5 + V(0, 0, -L * 0.15), p + o * L * 0.7 + V(rng.normal(0, 0.012), rng.normal(0, 0.012), -L * 0.7)], [0.0036, 0.0024, 0.0006], SKIN * 0.7, SKIN_D))
    for i in range(7):  # a beard
        x = (i - 3) * 0.011
        p = S.hit(s, (x, 0, 0.322), (x * 4, -1, 0), 0.2)
        hr.append(([p + V(0, 0.004, 0), p + V(x * 0.2, -0.016, -0.02), p + V(x * 0.5 + rng.normal(0, 0.006), -0.012, -0.05 - 0.03 * rng.random())], [0.0042, 0.003, 0.0006], SKIN * 0.75, SKIN_D))
    parts.append(tube("hairs", hr, "bark", 3, 2))
    # Leaves for hair: a rosette of long crinkled ones, the outer ones hanging into the face and down the neck.
    it = []
    k = 0
    for row, (n, el, L, droop) in enumerate(((8, 0.1, 0.26, 0.85), (7, 0.7, 0.29, 0.6), (5, 1.9, 0.27, 0.25))):
        for i in range(n):
            a = (i + 0.5 * row) * math.tau / n + rng.uniform(-0.2, 0.2)
            o = V(math.sin(a), -math.cos(a), 0)
            front = max(0.0, math.cos(a))
            LL = L * rng.uniform(0.8, 1.2) * (1 - 0.62 * front)
            e = el + 0.75 * front
            it.append((V(0, 0.004, 0.54) + o * (0.026 - 0.008 * row), nrm(o + V(0, 0, e)), V(0, 0, 1) - o * 0.3, LL, LL * rng.uniform(0.15, 0.2), LEAF[k % 5] * rng.uniform(0.7, 1.15), droop * (1 - 0.5 * front) * rng.uniform(0.8, 1.3), -0.4, "lance", 600 + k))
            k += 1
    parts.append(foils("leaves", it, dense=1.1))
    # Between them pale unripe berries on stalks.
    b, sk = [], []
    for i in range(5):
        a = i * math.tau / 5 + 0.6
        p0, p1 = V(0, 0.004, 0.545), V(math.sin(a) * 0.05, 0.004 - math.cos(a) * 0.05, 0.63 + 0.02 * (i % 2))
        sk.append(([p0, lerp(p0, p1, 0.6) + V(0, 0, 0.02), p1], [0.0045, 0.0035, 0.0035], LEAF[2], LEAF[1]))
        b.append((p1 + V(math.sin(a) * 0.004, -math.cos(a) * 0.004, 0.006), 0.0125, rgb("#6e6e42") * rng.uniform(0.8, 1.1)))
    parts += [named(S.eyes("berries", b, mat("wet"), 8), keep=True), tube("stalks", sk, "foliole", 4, 2)]
    return parts

MONSTERS = {"field_scarecrow": field_scarecrow, "harvest_effigy": harvest_effigy, "pumpkin_head": pumpkin_head, "gourd_crawler": gourd_crawler, "mandrake": mandrake}
REACH = {"field_scarecrow": 0.009, "harvest_effigy": 0.016, "pumpkin_head": 0.012, "gourd_crawler": 0.01, "mandrake": 0.0075}
VIEWS = {"field_scarecrow": (-24, 8), "harvest_effigy": (-24, 7), "pumpkin_head": (-26, 8), "gourd_crawler": (-34, 24), "mandrake": (-24, 14)}


# ------------------------------------------------------------------ the game version

def unwrap(lows, size):
    """One layout for all parts as in creatures_game.py, but a part may ask for more of the picture (part["dense"])."""
    dens, tmp = [float(o.get("dense", 1.0)) for o in lows], []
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
    return [got[n] for n in tmp]


def spread_out(lo, hi):
    """A stand-in for a light leaf while baking: the same picture layout and normals, but lying exactly on the detailed leaf. (The
    light one is too far from it: the rays would miss, or find the neighbours.)"""
    import bmesh
    me = lo.data.copy()
    me.materials.clear()
    n = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("normal", n)
    n = n.reshape(-1, 3)
    for i, k in enumerate("xyz"):
        me.attributes.new("n" + k, "FLOAT", "POINT").data.foreach_set("value", n[:, i])
    b = bmesh.new()
    b.from_mesh(me)
    bmesh.ops.subdivide_edges(b, edges=b.edges[:], cuts=6, use_grid_fill=True)
    b.to_mesh(me)
    b.free()

    def get(k):
        a = np.empty(len(me.vertices), np.float32)
        me.attributes[k].data.foreach_get("value", a)
        return a
    nu, nv = hi["grid"]
    P = S.verts(hi).reshape(-1, nu, nv, 3)
    leaf, u, v = np.round(get("lf")).astype(int), np.clip(get("lu"), 0, 1) * (nu - 1), (np.clip(get("lv"), -1, 1) + 1) / 2 * (nv - 1)
    i, j = np.minimum(u.astype(int), nu - 2), np.minimum(v.astype(int), nv - 2)
    a, c = (u - i)[:, None], (v - j)[:, None]
    Q = (P[leaf, i, j] * (1 - a) + P[leaf, i + 1, j] * a) * (1 - c) + (P[leaf, i, j + 1] * (1 - a) + P[leaf, i + 1, j + 1] * a) * c
    me.vertices.foreach_set("co", Q.astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.update()
    me.normals_split_custom_set_from_vertices(nrm(np.stack([get("nx"), get("ny"), get("nz")], 1)).tolist())
    ob = bpy.data.objects.new("mid_" + hi.name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


BRIGHT = {"harvest_effigy": 0.55}  # times the glow picture, 1 for the others: its cage is a big surface
STEP = 2.0  # the number of its part rides in the whole steps of u while the file is written


def shift_u(ob, by):
    d = ob.data.uv_layers.active.data
    uv = np.empty(len(d) * 2, np.float32)
    d.foreach_get("uv", uv)
    uv[0::2] += by
    d.foreach_set("uv", uv)


def remember(path, names):
    """Takes the numbers out of u again and writes which vertex is of which part."""
    g = json.load(open(path))
    bp = os.path.join(os.path.dirname(path), g["buffers"][0]["uri"])
    data = bytearray(open(bp, "rb").read())
    runs = []
    for p in g["meshes"][0]["primitives"]:
        a = g["accessors"][p["attributes"]["TEXCOORD_0"]]
        v = g["bufferViews"][a["bufferView"]]
        uv = np.frombuffer(data, np.float32, a["count"] * 2, v.get("byteOffset", 0) + a.get("byteOffset", 0))
        step = STEP if g["materials"][p["material"]]["name"].startswith("cr_") else 256.0
        k = np.floor(uv[0::2] / step).astype(int)
        uv[0::2] -= (k * step + (0.5 if step == STEP else 8)).astype(np.float32)
        a.pop("min", None), a.pop("max", None)
        cut = np.r_[0, np.nonzero(np.diff(k))[0] + 1, len(k)]
        runs.append([int(x) for i in range(len(cut) - 1) for x in (k[cut[i]], cut[i + 1] - cut[i])])
    open(bp, "wb").write(bytes(data))
    for m in g["materials"]:
        if "emissiveTexture" in m:  # light enough for the grey fields
            m["emissiveFactor"] = [1.0, 1.0, 1.0]
            m.setdefault("extensions", {})["KHR_materials_emissive_strength"] = {"emissiveStrength": BRIGHT.get(os.path.basename(path).split(".")[0], 1.0)}
            g["extensionsUsed"] = sorted(set(g.get("extensionsUsed", [])) | {"KHR_materials_emissive_strength"})
    g["meshes"][0]["extras"] = {"parts": {"names": names, "runs": runs}}
    json.dump(g, open(path, "w"), separators=(",", ":"))
    print("PARTS", len(names), "runs", [len(r) // 2 for r in runs])


def built(name, cached):
    path = os.path.join(cached, name + ".blend") if cached else None
    if path and os.path.exists(path):
        bpy.ops.wm.open_mainfile(filepath=path)
        order = json.loads(bpy.context.scene["parts"])
        return [bpy.data.objects[n] for n in order]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    t0 = time.time()
    parts = MONSTERS[name]()
    for p in parts:
        p.name = p.name.split(".")[0]
    print("BUILT %s %.0f s" % (name, time.time() - t0), {p.name: G.tris(p) for p in parts}, flush=True)
    return parts


def make(name, cached=None, size=2048):
    t0 = time.time()
    parts = built(name, cached)
    names = [p.name for p in parts]
    heavy = sum(G.tris(p) for p in parts)
    lock = [p for p in parts if "stations" in p]
    solid = [p for p in parts if p not in lock]
    lows = []
    for p in solid:
        if "low" in p:
            lows.append(bpy.data.objects[p["low"]])
        else:
            lows.append(PF._decimated(p, 10 ** 9 if "keep" in p else p["want"]))
    print("LOWS", {p.name: G.tris(o) for p, o in zip(solid, lows)}, "locks", {p.name: G.tris(p) // 2 // 9 * 3 for p in lock}, flush=True)
    for p, o in zip(solid, lows):
        o["dense"] = float(p.get("dense", 1.0))
    lows = unwrap(lows, size)
    mids = [spread_out(lo, hi) if "grid" in hi else lo for lo, hi in zip(lows, solid)]
    im = G.bake(name, [(lo, [hi]) for lo, hi in zip(mids, solid)], size, REACH[name])
    if any("ember" in p.data.attributes for p in solid):
        im["glow"] = fire(name, [(lo, [hi]) for lo, hi in zip(mids, solid)], solid, size, REACH[name])
        im["glow"].name = "cr_%s_glow" % name
    for a, b in zip(mids, lows):
        if a is not b:
            bpy.data.objects.remove(a)
    if not any(p.data.materials[0].name == "glow" for p in solid):
        im.pop("glow")
    m = G.baked_material(name, im)
    for p, lo in zip(solid, lows):
        lo.data.materials.clear()
        lo.data.materials.append(m)
        S.set_colour(lo.data, np.ones((len(lo.data.vertices), 3), np.float32))
        shift_u(lo, names.index(p.name) * STEP + 0.5)
    soft = []
    for p in lock:
        lo = G.light_locks(p)
        shift_u(lo, names.index(p.name) * 256.0 + 8)
        soft.append(lo)
    for p in parts:
        bpy.data.objects.remove(p)
    ob = S.join(name, lows + soft)
    print("GAME %s: %d -> %d tris, %d surfaces, %.0f s" % (name, heavy, G.tris(ob), len(ob.data.materials), time.time() - t0), np.ptp(S.verts(ob), 0).round(2), flush=True)
    G.select([ob], ob)
    path = os.path.join(C.OUT, name + ".gltf")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLTF_SEPARATE", export_texture_dir="textures", use_selection=True, export_apply=True, export_vertex_color="MATERIAL", export_normals=True, export_yup=True,
                              export_extras=False, export_cameras=False, export_lights=False)
    remember(path, names)
    GR.rig(name, C.OUT)


# ------------------------------------------------------------------ pictures

def dusk(sc):
    """Grey light of the fields."""
    for o in sc.objects:
        if o.type == "LIGHT" and o.name == "key":
            o.data.color = (1, 0.96, 0.9)
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.9


def look(name, folder, views, poses, cached, px=620):
    os.makedirs(folder, exist_ok=True)
    parts = built(name, folder if cached else None)
    if not cached:
        bpy.context.scene["parts"] = json.dumps([p.name for p in parts])
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, name + ".blend"), compress=False)
    make_rig, clips_of = GR.K.CREATURES[name]
    r = make_rig()
    clips = clips_of(r)
    rest = [S.verts(p) for p in parts]
    W = GR.weigh(r, [(p.name, P, p["stations"] * 3 if "stations" in p else 0) for p, P in zip(parts, rest)])
    for o in list(bpy.data.objects):
        if o.name.startswith("low_"):
            bpy.data.objects.remove(o)
    P = np.concatenate(rest)
    lo, hi = P.min(0), P.max(0)
    print("SIZE", name, lo.round(2), hi.round(2), "game tris about", sum(int(p.get("want", 0)) or (2300 if p.name == "hat" else G.tris(p) // 14 if "foliole" in p.data.materials[0].name else G.tris(p) if "keep" in p else 600 if "low" in p else G.tris(p) // 2 // (p["stations"] * 2 - 2) * 3) for p in parts), flush=True)
    sc, cam = C.studio((px, px), 14, extent=float(np.linalg.norm(hi - lo)) / 2 * 1.1, centre=(lo + hi) / 2)
    dusk(sc)
    out = []
    for pose in poses:
        if pose != "rest":
            clip, share = pose.split(":")
            p = GR.K.Pose(r)
            clips[clip][1](p, float(share))
        Q = [Q0 if pose == "rest" else GR.posed(r, p, Q0, w) for Q0, w in zip(rest, W)]
        for ob, q in zip(parts, Q):
            ob.data.vertices.foreach_set("co", q.astype(np.float32).ravel())
            ob.data.update()
        Q = np.concatenate(Q).astype(np.float32)
        for v in views:
            yaw, pitch = {"a": VIEWS[name], "b": (150, 14), "s": (90, 6), "t": (-25, 50), "f": (-14, 5), "g": (0, 45), "h": (55, 5), "z": (0, 4)}[v]
            F_ = Q
            if v in "fgh":
                c, rad = GR.FACES[name]
                F_ = np.array(c) + np.array([(x, y, z) for x in (-rad, rad) for y in (-rad, rad) for z in (-rad, rad)])
            C.fit(sc, cam, F_.astype(np.float32), yaw, pitch, margin=1.05)
            out.append(PF.pixels(sc, os.path.join(folder, name + "_tmp.png")))
    PF.sheet(out, len(views) if len(poses) > 1 else min(3, len(out)), os.path.join(folder, name + "_look.jpg"))
    print("LOOKED", name, flush=True)


STAND = [("idle", 0, 0, 5), ("idle", 0, -35, 9), ("idle", 0, 90, 5), ("idle", 0, 150, 14), ("idle", 0, -25, 50)]
MOVES = [("walk", 0.0, 75, 6), ("walk", 0.25, 75, 6), ("walk", 0.5, 75, 6), ("walk", 0.75, 75, 6), ("run", 0.1, 75, 6), ("attack", 0.33, -40, 8), ("attack", 0.5, -40, 8), ("attack", 0.6, 75, 6), ("hurt", 0.25, -30, 8), ("run", 0.6, -30, 40),
         ("die", 0.3, 75, 8), ("die", 0.5, 75, 8), ("die", 0.7, 75, 8), ("die", 1.0, 40, 28), ("die", 1.0, 75, 3)]


def shots(cid, frames, size=380):
    """Frames of the finished file."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ob, arm, play, clips = PF.final(cid)
    P = play("idle", 0)
    lo, hi = P.min(0), P.max(0)
    print("CLIPS", cid, clips, "low %.3f top %.2f" % (lo[2], hi[2]), "tris", sum(len(p.vertices) - 2 for p in ob.data.polygons))
    for c in clips:
        z = [play(c, float(t))[:, 2] for t in np.linspace(0, 1, 9)]
        print("  LOW", c, [round(float(x.min()), 3) for x in z], "under ground at the end: %.1f %%, deeper than 10 cm %.2f %%" % (100 * float((z[-1] < -0.05).mean()), 100 * float((z[-1] < -0.1).mean())))
    sc, cam = C.studio((size, size), 12, extent=float(np.linalg.norm(hi - lo)) / 2 * 1.1, centre=(lo + hi) / 2)
    dusk(sc)
    out = []
    for clip, t, yaw, pitch in frames:
        C.fit(sc, cam, play(clip, t), yaw, pitch, margin=1.08)
        out.append(PF.pixels(sc, os.path.join(bpy.app.tempdir, cid + "_tmp.png")))
    return out


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = lambda k, d=None: next((a[len(k) + 1:] for a in argv if a.startswith(k + "=")), d)  # noqa: E731
    ids = opt("only", ",".join(MONSTERS)).split(",")
    if opt("poses"):
        return PF.sheet([c for n in ids for c in shots(n, POSES.get(n, POSES["all"]), 300)], 8, opt("poses"))
    for n in ids:
        if opt("look"):
            look(n, opt("look"), opt("views", "a,b,f,t").split(","), opt("pose", "idle:0").split(","), "cached" in argv, int(opt("px", "620")))
        elif opt("shots"):
            os.makedirs(opt("shots"), exist_ok=True)
            fr = [(a, float(b), float(c), float(d)) for a, b, c, d in (f.split(":") for f in opt("frames").split(","))] if opt("frames") else STAND + MOVES
            PF.sheet(shots(n, fr, int(opt("px", "380"))), 5, os.path.join(opt("shots"), n + opt("tag", "_final") + ".jpg"))
        elif "rig" in argv:
            GR.rig(n, C.OUT)
        else:
            make(n, opt("from"))


POSES = {"all": [("walk", 0.1, 60, 8), ("walk", 0.6, 60, 8), ("run", 0.1, 60, 8), ("attack", 0.33, -40, 8), ("attack", 0.5, -40, 8), ("hurt", 0.25, -30, 8), ("die", 0.5, 75, 8), ("die", 1.0, 40, 28)],
         "field_scarecrow": [("lurk", 0.0, -20, 6), ("wake", 0.5, -20, 6), ("walk", 0.1, 60, 8), ("run", 0.1, 60, 8), ("attack", 0.33, -40, 8), ("attack", 0.5, -40, 8), ("die", 0.6, 75, 8), ("die", 1.0, 40, 28)],
         "gourd_crawler": [("walk", 0.1, 60, 8), ("run", 0.1, 60, 8), ("attack", 0.33, -40, 8), ("attack", 0.5, -40, 8), ("cast", 0.38, -40, 8), ("cast", 0.5, -40, 8), ("hurt", 0.25, -30, 8), ("die", 1.0, 40, 28)]}


if __name__ == "__main__":
    main()

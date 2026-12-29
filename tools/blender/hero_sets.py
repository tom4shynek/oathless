"""The twelve armour sets on the hero's new body (Blender, headless). The makers of armor3d.py, war_sets.py and
druid_sets.py stay as they are; here their parts get more detail (cloth that breaks into folds, stitches, rivets, rubbed
edges, welted boots) and are then refitted: every point keeps its distance from the skin, but the skin is hero_body.py's.
The game's sets come from here since 2026-12-30 (before: war_sets.py and druid_sets.py, which are only the makers now).

Run:
  Blender -b --factory-startup --python tools/blender/hero_sets.py -- game [only=iron_armor] [to=/dir]   -> assets/source_models/armor (then re-import)
  Blender -b --factory-startup --python tools/blender/hero_sets.py -- out=/dir only=iron_armor [rough=1.5] [views=front,back,close] [head=/kept.blend]
"""
import math
import os
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import armor3d as D  # noqa: E402
import creatures_game as G  # noqa: E402
import druid_sets as X  # noqa: E402
import gear_magic as M  # noqa: E402
import hero as H  # noqa: E402
import hero_body as B  # noqa: E402
import hero_sculpt as HS  # noqa: E402
import lighten as L  # noqa: E402
import sculpt as S  # noqa: E402
import war_sets as W  # noqa: E402
from creatures import mix  # noqa: E402
from sculpt import Sdf, V, fbm, lerp, noise, nrm, rgb, smoothstep as ss  # noqa: E402

SETS = {**W.SETS, **X.SETS}
ROUGH = 1.0
EXTRA = {}  # name of a part -> the small things sewn or riveted on it


# ------------------------------------------------------------------ more detail

def noted(f, note):
    """The same maker, but the field remembers what was laid on it."""
    def g(s, *a, **kw):
        r = f(s, *a, **kw)
        note(s, *a, **kw)
        return r
    return g


def note_shell(s, base, t, window, lo, hi, col, k=0.003, off=0.0):
    s.__dict__.setdefault("laid", []).append((base, window, (-0.0115, -0.0058), V(*lo), V(*hi), off + t, col))


def note_band(s, base, n, o, w, t, lo, hi, col, k=0.004):
    if w > 0.0125:
        q = V(*n)
        q = q / np.linalg.norm(q)
        s.__dict__.setdefault("laid", []).append((base, lambda P: np.abs(P @ q - o) - w, (None, -0.0088), V(*lo), V(*hi), t, col))


def shoe(s, sx, col, sole, toe=1.0):
    """Foot of a boot on a welted sole with a heel."""
    c = D.joints(sx)[2]
    g = V(c[0], c[1], 0)
    s.ell(g + V(0, 0.028, 0.052), (0.0385, 0.0420, 0.0440), k=0.025, col=col)
    s.chain([g + V(0, -0.012, 0.090), g + V(sx * 0.003, -0.060, 0.068), g + V(sx * 0.008, -0.105, 0.048)], [0.0420, 0.0390, 0.0335], k=0.025, col=col)
    s.ell(g + V(sx * 0.009, -0.112, 0.041), (0.0440, 0.0570, 0.0300), S.rot(z=-sx * 6), k=0.022, col=col)
    s.ell(g + V(sx * 0.004, -0.150, 0.037), (0.0340, 0.0290, 0.0235), k=0.020, col=col)

    def edge(P):
        y = P[..., 1] - g[1]
        w = np.interp(y, [-0.188, -0.174, -0.125, -0.05, 0.0, 0.045, 0.070, 0.079], [0.004, 0.027, 0.0495, 0.0410, 0.0365, 0.0400, 0.027, 0.004])
        return np.maximum(np.abs(P[..., 0] - g[0] - sx * 0.010 * ss(0.02, -0.12, y)) - w, np.abs(y + 0.0545) - 0.1335) * 0.8
    lo, hi = g + V(-0.075, -0.20, -0.01), g + V(0.075, 0.09, 0.04)
    s.fn(lambda P: np.maximum(edge(P), np.abs(P[..., 2] - 0.0155) - 0.0065), lo, hi, k=0.002, col=sole)
    s.fn(lambda P: np.maximum(np.maximum(edge(P) + 0.003, np.abs(P[..., 2] - 0.0055) - 0.0055), -(P[..., 1] - g[1] + 0.004)), lo, hi, k=0.001, col=sole * 0.7)
    s.fn(lambda P: np.maximum(np.maximum(edge(P) + 0.004, np.abs(P[..., 2] - 0.0070) - 0.0045), P[..., 1] - g[1] + 0.055), lo, hi, k=0.001, col=sole * 0.7)
    return g


def still(s):
    """Takes the old waves off a field."""
    s.ops = [o for o in s.ops if o[0] != "d"]
    return s


PLAINBODY = S.body


def body(name, sdf, mat, vox, tris, paint=None, **kw):
    kind, crest = mat.name.split(".")[0], B.crest
    z = lambda P: P[..., 2]  # noqa: E731
    if name in ("sleeves", "sleeve"):
        still(sdf).disp(lambda P: 0.006 - B.crumple(P, B.arm_axis, 2, 1.0, 15.0, 0.03) * (0.0070 + 0.0100 * B.bump(z(P), 1.16, 0.07) + 0.0060 * B.bump(z(P), 1.33, 0.07)))
    elif name in ("padding", "trousers"):
        still(sdf).disp(lambda P: 0.008 - B.crumple(P, B.leg_axis, 5, 1.2, 12.0, 0.035) * (0.0055 + 0.0085 * B.bump(z(P), 0.50, 0.08) + 0.0055 * B.bump(z(P), 0.80, 0.08)))
    elif name in ("coat", "robe", "inner_robe", "cape", "hood", "cowl", "coif"):
        a = 0.0045 if name in ("coat", "robe", "inner_robe") else 0.0032
        sdf.disp(lambda P: -a * crest(noise(P * V(1, 1, 0.55), 14, 4)))
    elif name == "boots":
        sdf.disp(lambda P: 0.001 - B.crumple(P, B.leg_axis, 7, 0.9, 21.0, 0.018) * (0.0014 + 0.0075 * B.bump(z(P), 0.150, 0.045) + 0.0026 * B.bump(z(P), 0.32, 0.06)) * ss(0.055, 0.09, z(P)))
    elif kind == "leather":
        sdf.disp(lambda P: -0.0011 * crest(noise(P * V(1, 1, 0.7), 13, 9)))
    elif name in ("tassets", "cuisses", "splints"):  # thin plates: a finer grid, no dents
        vox *= 0.78
    elif name == "plates":
        vox *= 0.85
    elif kind == "plate" and vox > 0.0034:
        sdf.disp(lambda P: (noise(P, 17, 6) - 0.5) * 0.0022)
    old = paint
    if kind in ("leather", "plate"):
        def paint(P, N, c):
            c = old(P, N, c) if old else c
            if kind == "plate":
                return B.wear(sdf, P, N, c, np.clip(c * 1.9 + 0.03, 0, 0.8), 0.6)
            c = mix(c, rgb("#120c08"), ss(0.56, 0.72, fbm(P, 16, 3, 8)) * 0.3)
            return B.wear(sdf, P, N, c, np.clip(c * 2.1 + rgb("#140b05"), 0, 0.6), 0.45)
    ob = PLAINBODY(name, sdf, mat, vox * ROUGH, None if ROUGH > 1 or not tris else int(tris * 1.7), paint, **kw)
    more = []
    if kind in ("plate", "leather", "cloth") and vox > 0.0034:
        for base, g, (rivet, stitch), lo, hi, lift, col in sdf.__dict__.get("laid", ()):
            plate = kind == "plate"
            if plate and rivet is None:
                continue
            P, m = B.curve(base, g, rivet if plate else stitch, lo, hi, 0.030 if plate else 0.0115, lift=lift, tries=14000)
            if len(P):
                e = sdf.eval(P)
                ok = (e > -0.0030) & (e < 0.0035)  # neither where another layer covers it nor where the plate is cut away
                P, m = P[ok], m[ok]
            if len(P) and plate:
                more.append(B.stamp("rivet", "metal", B.ball(8, 5), P, m, (0.0036, 0.0036, 0.0022), np.clip(np.array(col) * 1.5, 0, 0.7)))
            elif len(P):
                more.append(B.stamp("stitch", "cloth", B.ball(6, 4), P, m, (0.0040, 0.0013, 0.0013), B.THREAD))
    if more:
        EXTRA[ob.name] = more
    return ob


def improve():
    S.body = body
    for m in (D, W, X):
        for n, f in (("shell", noted(D_SHELL, note_shell)), ("band", noted(D_BAND, note_band)), ("shoe", shoe)):
            if hasattr(m, n):
                setattr(m, n, f)


D_SHELL, D_BAND = D.shell, D.band


# ------------------------------------------------------------------ from the old body to the new one

ZS, AS = np.linspace(0.0, 1.62, 109), np.linspace(-math.pi, math.pi, 49)


def reach(field, axis, far=0.36):
    """How far the surface of a field lies from an axis: a table by height and by angle."""
    Z, A = np.meshgrid(ZS, AS, indexing="ij")
    x, y = axis(Z.astype(np.float32))
    d = np.stack([np.sin(A), -np.cos(A), 0 * A], -1)
    o = np.stack([x + 0 * A, y + 0 * A, Z], -1)
    rs = np.linspace(0.0, far, 181)
    inside = np.stack([field((o + d * r).astype(np.float32)) for r in rs], -1) < 0
    last = np.where(inside.any(-1), inside.shape[-1] - 1 - np.argmax(inside[..., ::-1], -1), 0)
    return rs[last]


def look(T, z, a):
    """Reads such a table between its points."""
    i = np.clip((z - ZS[0]) / (ZS[1] - ZS[0]), 0, len(ZS) - 1.001)
    j = np.clip((a - AS[0]) / (AS[1] - AS[0]), 0, len(AS) - 1.001)
    i0, j0 = i.astype(int), j.astype(int)
    u, v = i - i0, j - j0
    return (T[i0, j0] * (1 - u) + T[i0 + 1, j0] * u) * (1 - v) + (T[i0, j0 + 1] * (1 - u) + T[i0 + 1, j0 + 1] * u) * v


def blur(T, n=2):
    for _ in range(n):
        T = np.concatenate([T[:1], (T[:-2] + 2 * T[1:-1] + T[2:]) / 4, T[-1:]])
        q = np.concatenate([T[:, -2:-1], T, T[:, 1:2]], 1)
        T = (q[:, :-2] + 2 * q[:, 1:-1] + q[:, 2:]) / 4
    return T


class Fit:
    """Moves points out or in with the skin under them."""

    def __init__(self):
        mid = lambda z: (0 * z, 0 * z + 0.010)  # noqa: E731
        core = lambda F_: (lambda P: np.where(np.abs(P[..., 0]) < 0.205, F_.eval(P), 1.0))  # noqa: E731
        a = HS.trunk(0.0)
        a.chain([(0, 0.012, 0.99), (0, 0.012, 0.88), (0, 0.012, 0.55)], [0.152, 0.18, 0.206], k=0.04, squash=((0, 1, 0), 0.82))
        b = Sdf()
        b.ops = list(B.trunk(0.0).ops)
        f, lo, hi = B.loft(B.SKIRT, 0.0)
        b.fn(f, lo, hi, k=0.02)
        self.trunk = blur(reach(core(a), mid), 6), blur(reach(core(b), mid), 9)  # armour smooths over what lies beneath
        arm = lambda P: P[..., 0] > 0.10  # noqa: E731
        ax = lambda z: tuple(np.asarray(q) for q in B.arm_axis(z))  # noqa: E731
        lx = lambda z: tuple(np.asarray(q) for q in B.leg_axis(z))  # noqa: E731
        Z = ZS[:, None] + 0 * AS[None]
        old = np.interp(Z, [0.86, 0.89, 1.02, 1.15, 1.28, 1.38, 1.45], [0.040, 0.043, 0.051, 0.0525, 0.062, 0.070, 0.072])
        s = Sdf()
        B.arm_shape(s, 1, (1, 1, 1), 0.0065, 1.6)
        up = blur(reach(lambda P: np.where(arm(P), s.eval(P), 1.0), ax, 0.14))
        fore = np.interp(Z, [0.86, 0.905, 0.96, 1.02, 1.10], [0.031, 0.0325, 0.0375, 0.0455, 0.0510])
        self.arm = old, lerp(fore, up, ss(1.05, 1.14, Z))
        t, n = Sdf(), Sdf()
        t.ops = list(D.trousers((1, 1, 1)).ops)
        B.leg_shape(n, 1, (1, 1, 1), 0.0070, 1.6)
        leg = lambda F_: (lambda P: np.where(P[..., 0] > 0.004, F_.eval(P), 1.0))  # noqa: E731
        t0, n0 = blur(reach(leg(t), lx, 0.16)), blur(reach(leg(n), lx, 0.16))
        back = (1 - np.cos(AS))[None] / 2
        b0 = np.interp(Z, [0.0, 0.085, 0.23, 0.36, 0.44, 0.52], [0.048, 0.048, 0.055, 0.069, 0.070, 0.066])
        b1 = np.interp(Z, [0.0, 0.085, 0.23, 0.36, 0.44, 0.52], [0.048, 0.0465, 0.0445, 0.0545, 0.0575, 0.0570]) + back * 0.010 * np.exp(-((Z - 0.38) / 0.09) ** 2)
        k = ss(0.50, 0.60, Z)
        self.leg = lerp(b0, t0, k), lerp(b1, n0, k)

    @staticmethod
    def radial(P, axis, T, side, tight=1.0, z=None):
        z = P[:, 2] if z is None else z
        x, y = axis(P[:, 2])
        dx, dy = np.abs(P[:, 0]) - x if side else P[:, 0] - x, P[:, 1] - y
        r = np.hypot(dx, dy) + 1e-6
        a = np.arctan2(dx, -dy)
        r0, r1 = look(T[0], z, a), look(T[1], z, a)
        o = r - r0
        o = np.where(o > 0.018, 0.018 + (o - 0.018) * tight, o)
        new = np.where(r > r0, r1 + o, r * r1 / np.maximum(r0, 0.02))
        q = (new - r) / r
        m = np.zeros_like(P)
        m[:, 0] = dx * q * (np.sign(P[:, 0]) if side else 1)
        m[:, 1] = dy * q
        return m

    def torso(self, P, plate=False, share=0.9):
        z = P[:, 2]
        t = np.where((z > 1.10) & plate, 0.72, 1.0)
        m = self.radial(P, lambda z: (0 * z, 0 * z + 0.010), self.trunk, False, t, np.clip(z, 0.70, 1.42))
        waist = 1 - (1 - share) * np.exp(-((z - 1.10) / 0.12) ** 2)
        return m * (waist * (1 - ss(1.44, 1.52, z) * 0.75) * ss(0.35, 0.66, z))[:, None]

    def arms(self, P):
        z = P[:, 2]
        return self.radial(P, B.arm_axis, self.arm, True) * (ss(0.835, 0.885, z) * (1 - ss(1.40, 1.47, z)))[:, None]

    def legs(self, P):
        z = P[:, 2]
        k = ss(0.84, 0.93, z)[:, None]
        return self.radial(P, B.leg_axis, self.leg, True) * (1 - k) * ss(0.055, 0.12, z)[:, None] + self.torso(P) * k

    def shoulders(self, P):
        """The plates lie flatter on the shoulder; what stands on them goes with them whole."""
        sx = np.where(P[:, 0] > 0, 1.0, -1.0)
        a = D.joints(1)[3]
        d = P - np.stack([sx * a[0], 0 * sx + a[1], 0 * sx + a[2]], 1)
        m = np.zeros_like(P)
        k = 0.10
        up = np.maximum(d[:, 2], 0)
        m[:, 2] = np.where(d[:, 2] > 0, -0.30 * np.minimum(up, k), 0) - 0.013
        side = np.abs(d[:, 1])
        m[:, 1] = -np.sign(d[:, 1]) * 0.08 * np.minimum(side, k)
        out = d[:, 0] * sx
        m[:, 0] = -sx * (0.10 * np.clip(out, -k, k) - 0.004)
        return m

    share = 0.9  # of the narrow waist that the clothes show

    @staticmethod
    def neck(P):
        """Hoods and mail hang closer to the neck, so that the shoulders come out from under them."""
        k = B.bump(P[:, 2], 1.505, 0.075)
        m = np.zeros_like(P)
        m[:, 0] = -P[:, 0] * 0.17 * k
        y = P[:, 1] - 0.0
        m[:, 1] = -y * np.where(y > 0, 0.20, 0.06) * k
        return m

    def __call__(self, kind, P):
        if kind in ("trunk", "robe", "cape", "tail", "mantle"):
            return self.torso(P, kind == "trunk", self.share)
        if kind == "hood":
            return self.torso(P) * (1 - ss(1.44, 1.52, P[:, 2]))[:, None] + self.neck(P)
        if kind in ("sleeve", "bracer", "glove"):
            return self.arms(P)
        if kind in ("legs", "boots"):
            return self.legs(P)
        if kind == "pauldron":
            return self.shoulders(P)
        return np.zeros_like(P)


def refit(ob, kind, fit):
    P = S.verts(ob)
    if ob.name.startswith(("boot_roots", "boot_leaves")):  # roots keep to the slimmer ankle
        x, y = B.leg_axis(P[:, 2])
        c = np.stack([np.sign(P[:, 0]) * x, y, P[:, 2]], 1)
        P = c + (P - c) * (1 - 0.20 * ss(0.24, 0.12, P[:, 2]))[:, None]
    ob.data.vertices.foreach_set("co", (P + fit(kind, P)).astype(np.float32).ravel())
    ob.data.update()


# ------------------------------------------------------------------ pictures

TALL = {"front": (-24, 4, (0, 0.02, 1.06), 5.0, (1000, 1500)), "back": (158, 6, (0, 0.02, 1.06), 5.0, (1000, 1500)), "close": (-20, 4, (0, 0, 1.36), 2.75, (1200, 1300))}  # room for antlers

# Triangles of a set for the game (its fur and leaves come on top); smooth shells in plain sight get more of them.
TRIS = dict(iron_armor=30000, reinforced_iron=36000, guardian_iron=42000, forest_guardian=46000, scout_armor=28000, reinforced_scout=32000, shadow_scout=32000, forest_stalker=38000,
            druid_armor=28000, wildwood_druid=32000, ancient_druid=38000, forestheart_druid=42000)
SHARE = dict(D.SHARE, boot_cords=1.7, glove_wrap=2.0, glove_silk=1.6, ancient_shoulder=3.4, great_pauldron=2.6, plates=1.3, splints=1.4, glove_plates=1.5, boot_silk=2.0, wraps=1.3,
             sleeves=1.7, sleeve=1.7, glove=1.6, trousers=1.5, padding=1.3, boots=1.2,
             forest_guardian_chestplate=0.9, forest_stalker_tunic=0.78, forestheart_druid_robe=0.83)  # no piece over 26 000 (a test asks)
SIZE, REACH = 3072, 0.008


def made(name, fit):
    """The parts of a set on the new body: [(piece, kind, object)], small things marked with the part they lie on."""
    EXTRA.clear()
    fit.share = 0.45 if name in X.SETS else 0.9
    parts = [(piece, k, o) for piece, f in SETS[name].items() for k, o in f()]
    for piece, k, o in list(parts):
        if "plain" in o:
            refit(bpy.data.objects[o["plain"]], k, fit)
        for e in EXTRA.get(o.name, ()):
            e["on"] = o.name
            parts.append((piece, k, e))
    for _, k, o in parts:
        refit(o, k, fit)
    mine = {o.name for _, _, o in parts} | {o["plain"] for _, _, o in parts if "plain" in o}
    for ob in [o for o in bpy.data.objects if o.name not in mine]:
        bpy.data.objects.remove(ob)  # sewn on parts that the set left out
    return parts


def game(name, fit, to):
    t0 = time.time()
    parts = made(name, fit)
    pieces, heavy = L.lighten(parts, name, TRIS[name], SIZE, REACH, SHARE)
    arm = H.make_armature()
    total = 0
    for piece, q in pieces.items():
        counts = [(k, len(o.data.vertices)) for k, o in q]
        ob = S.join(piece, [o for _, o in q])
        D.bind(ob, counts)
        ob.parent = arm
        ob.modifiers.new("rig", "ARMATURE").object = arm
        total += G.tris(ob)
        print("ARMOR   %-16s %6d tris" % (piece, G.tris(ob)))
    print("ARMOR %s: %d -> %d tris, %.0f s" % (name, heavy, total, time.time() - t0), flush=True)
    os.makedirs(to, exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=os.path.join(to, name + ".gltf"), export_format="GLTF_SEPARATE", export_texture_dir="textures", export_apply=False, export_yup=True,
                              export_vertex_color="MATERIAL", export_animations=False, export_skins=True, export_cameras=False, export_lights=False, export_extras=False)


def main():
    global ROUGH
    opt = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:] if "=" in a)
    ROUGH = float(opt.get("rough", 1.0))
    if "game" in sys.argv:
        M.keep_leaves()
        improve()
        fit, plain = Fit(), D.weights
        D.weights = lambda kind, P: HS.weights("Hands", "", P) if kind == "glove" else plain(kind, P)
        for name in opt.get("only", ",".join(SETS)).split(","):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            game(name, fit, opt.get("to", D.OUT))
        return
    os.makedirs(opt["out"], exist_ok=True)
    B.VIEWS.update(TALL)
    M.keep_leaves()
    improve()
    fit = Fit()
    plain = D.weights
    kinds = lambda kind, P: HS.weights("Hands", "", P) if kind == "glove" else plain(kind, P)  # noqa: E731
    for name in opt.get("only", ",".join(SETS)).split(","):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        EXTRA.clear()
        fit.share = 0.45 if name in X.SETS else 0.9
        parts = [q for f in SETS[name].values() for q in f()]
        for ob in [bpy.data.objects[o["plain"]] for _, o in parts if "plain" in o]:
            bpy.data.objects.remove(ob)
        parts += [(k, e) for k, o in parts for e in EXTRA.get(o.name, ())]
        mine = {o for _, o in parts}
        for ob in [o for o in bpy.data.objects if o.name.startswith(("rivet", "stitch")) and o not in mine]:
            bpy.data.objects.remove(ob)  # sewn on parts that the set left out
        for k, o in parts:
            refit(o, k, fit)
        face = B.head(opt.get("head"))
        arm = H.make_armature()
        B.posed({"Head": face}, arm)
        for k, o in parts:
            P = S.verts(o)
            for b, w in kinds(k, P).items():
                g = o.vertex_groups.new(name=b)
                q = np.round(np.broadcast_to(w, len(P)), 2)
                for v in np.unique(q[q > 0.01]):
                    g.add(np.nonzero(q == v)[0].tolist(), float(v), "REPLACE")
            o.parent = arm
            o.modifiers.new("rig", "ARMATURE").object = arm
        arm.animation_data.action = H.make_action(arm, "idle", B.ease, 75, True)
        for tr in arm.animation_data.nla_tracks:
            tr.mute = True
        HS.ground(arm, 1.0)
        bpy.context.scene.frame_set(10)
        print("SET", name, len(parts), "parts", sum(len(o.data.polygons) for _, o in parts), "faces", flush=True)
        B.shoot(opt["out"], name, opt.get("views", "front,back,close").split(","), arm)


if __name__ == "__main__":
    main()

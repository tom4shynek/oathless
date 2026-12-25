"""The four elite enemies of the Content Bible (chapter 9.3) and the treants of the corrupted forest. Each starts from the parts of its common relative in
creatures.py and is made bigger, heavier and given its own gear:

  alpha_wolf        the wolf: black and silver, raised hackles, long fangs, hunters' arrows, a scarred eye
  giant_bear        the bear: a mossy hump, grizzled fur, a broken spear, one blind eye
  goblin_shaman     the goblin: crow mantle, skull cap, ragged cape, war paint, crystal staff, spirit vials
  ancient_guardian  the skeleton: carved stone and gold armour, a glowing core in the ribs, greatsword and stone shield
  bandit_captain    the bandit: a plundered captain's helm with one antler, plates, the Company's ragged cloak, a scroll case
  blighted_treant   the treant with the Guardian's green sap instead of the violet (not an elite)
  elder_treant      a third bigger: antlers of root, thorns, a heart of green fire in the open chest, a mantle of moss

Detailed check pictures:  Blender -b --factory-startup --python tools/blender/elites.py -- look=/dir [only=alpha_wolf]
Game versions:            Blender -b --factory-startup --python tools/blender/elites.py -- [only=alpha_wolf,giant_bear]
  -> assets/source_models/creatures/<id>.gltf, made light and baked by creatures_game.py"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import creatures as C  # noqa: E402
import creatures_game as G  # noqa: E402
import sculpt as S  # noqa: E402
from arms3d import crystal, feather, lenses, runes  # noqa: E402
from creatures import BONE0, BONE1, DARK, band, blade, folds, grime, mat, mix, rag  # noqa: E402
from sculpt import Sdf, V, fbm, lerp, noise, nrm, rgb, rot, smoothstep as ss  # noqa: E402

C.MATS["stone"] = ("none", 0.88, 0.0, 0.0, False)
C.MATS["gold"] = ("none", 0.38, 0.9, 0.0, False)
GOLD, GOLD_D = rgb("#b58a3c"), rgb("#5c4018")
STONE, STONE_D = rgb("#4c504a"), rgb("#1c1e19")
MOSS, TEAL, TEAL_L = rgb("#4a5524"), rgb("#0c7c6c"), rgb("#5cf0d0")


# ------------------------------------------------------------------ working on finished parts

def part(parts, name):
    return next(p for p in parts if p.name.split(".")[0] == name)


def drop(parts, *names):
    for n in names:
        p = part(parts, n)
        parts.remove(p)
        bpy.data.objects.remove(p)


def put(ob, P):
    ob.data.vertices.foreach_set("co", np.asarray(P, np.float32).ravel())
    ob.data.update()


def colours(ob):
    a = np.empty(len(ob.data.vertices) * 4, np.float32)
    ob.data.color_attributes["Color"].data.foreach_get("color", a)
    return a.reshape(-1, 4)[:, :3]


def warp(parts, fn):
    for p in parts:
        put(p, fn(S.verts(p)))


def relock(ob, fn):
    """fn(roots) -> (length factor, lift along z as a share of the length); 0 removes the lock."""
    st = ob["stations"]
    P = S.verts(ob).reshape(-1, st * 3, 3)
    root = P[:, :3].mean(1)
    k, up = (np.broadcast_to(x, len(P)).astype(np.float32) for x in fn(root))
    L = np.linalg.norm(P[:, -2] - root, axis=1)
    t = np.repeat(np.linspace(0, 1, st), 3)[None, :, None]
    Q = root[:, None] + (P - root[:, None]) * k[:, None, None]
    Q[:, :, 2:] += (L * up * k)[:, None, None] * t ** 1.4
    Q[k == 0] = root[k == 0][:, None] * V(0.8, 1, 0.8)  # sunk into the body
    put(ob, Q.reshape(-1, 3))


def recolour(ob, fn):
    """fn(P, C) -> C; locks are coloured by where their root is, keeping their shading."""
    P, col = S.verts(ob), colours(ob)
    if "stations" in ob:
        m = ob["stations"] * 3
        P = np.repeat(P.reshape(-1, m, 3)[:, :3].mean(1), m, 0)
    S.set_colour(ob.data, fn(P, col))


def shade(col, to, t):
    """Moves towards the colour `to`, but keeps the light and dark of the strokes."""
    v = col.mean(-1, keepdims=True) / max(float(col.mean()), 1e-4)
    return mix(col, np.asarray(to) * v, t)


class Skin:
    """The finished surface of a part, to stand things on."""

    def __init__(self, ob):
        P = S.verts(ob)
        self.t = BVHTree.FromPolygons([Vector(p) for p in P], [tuple(f.vertices) for f in ob.data.polygons])

    def near(self, p):
        a, n, _, _ = self.t.find_nearest(Vector(p))
        return V(*a), V(*n)

    def hit(self, p, d):
        a, n, _, _ = self.t.ray_cast(Vector(p), Vector(nrm(V(*d))))
        return (V(*a), V(*n)) if a else self.near(p)


def scar(skin, pts, r, col0=rgb("#4c2a24"), col1=rgb("#6c4038")):
    q = []
    for p in S.spline(pts, 5):
        a, n = skin.near(p)
        q.append(a + n * r * 0.25)
    m = len(q) - 1
    return (q, [r * (0.15 + 0.85 * math.sin(math.pi * (0.06 + 0.88 * i / m))) for i in range(m + 1)], col0, col1)


def shaft(skin, p, d, L, r, wood, hairs=None, broken=False):
    """An arrow or spear that hit from p along d and stayed."""
    a, _ = skin.hit(p, d)
    d = nrm(V(*d))
    e = a - d * L
    wood.append(([a + d * 0.05, a - d * L * 0.5 + V(0, 0, -0.004), e], [r, r, r * (0.9 if not broken else 0.8)], rgb("#4a3420"), rgb("#8a6a44")))
    if broken:
        for o in ((0.5, 0.2, 0.3), (-0.3, 0.5, -0.2), (0.1, -0.5, 0.4)):
            wood.append(([e + V(*o) * r, e - d * r * 4 + V(*o) * r * 2], [r * 0.5, 0.001], rgb("#a88858"), rgb("#c8a878")))
    if hairs is not None:
        x = nrm(np.cross(d, V(0, 0, 1)))
        for an in (0, 2.1, 4.2):
            o = x * math.cos(an) + np.cross(d, x) * math.sin(an)
            hairs.append(feather(e + d * 0.13 + o * 0.016, -d, np.cross(d, o), 0.12, 0.016, rgb("#54201a"), rgb("#8c7c64"), seed=int(an * 9)))


def keep(ob):
    ob["keep"] = 1  # too thin to be simplified
    return ob


def scaled(parts, k):
    warp(parts, lambda P: P * k)
    return parts


def moss_on(name, spots, rng, length=0.05, extra=None):
    ms = Sdf()
    for p, n, r in spots:
        ms.ell(p, (r, r, r * 0.36), np.array(Vector(n).to_track_quat("Z", "Y").to_matrix(), np.float32), k=r * 0.5, col=MOSS)
    if extra:
        extra(ms)
    ms.disp(lambda P: (fbm(P, 24, 3) - 0.5) * 0.025)
    mo = S.body(name, ms, mat("cloth"), 0.014, 4000, lambda P, N, c: c * (0.3 + 0.8 * fbm(P, 18, 3))[:, None], uv=4)
    return [mo, S.fur(name + "_grass", mo, ms, mat("leaf"), lambda P, N: V(0, 0.25, 1) + N * 0.8, lambda P, N: (np.where(N[:, 2] > 0.1, length, 0), length * 0.2), rng, tries=14000, spacing=0.95, lift=0.75, tip=1.8, root=0.5, stations=3,
                      pal=[MOSS * 0.7, MOSS, rgb("#545f28"), rgb("#2c3818")])]


# ------------------------------------------------------------------ beasts

def alpha_wolf():
    parts = C.wolf()
    h = V(0, -0.9, 0.94)
    black, coal, silver = rgb("#0c0d11"), rgb("#23262e"), rgb("#a0a6b0")
    body, fur = part(parts, "wolf"), part(parts, "wolf_fur")

    def bulk(P):
        y, z = P[:, 1], P[:, 2]
        sh = np.exp(-((y + 0.36) / 0.3) ** 2) * ss(0.35, 0.75, z)
        P = P.copy()
        P[:, 0] *= 1 + 0.2 * sh + 0.1 * ss(0.5, 0.2, z) * 0
        P[:, 2] += 0.055 * sh * ss(0.6, 0.95, z)
        w = ss(-0.66, -0.86, P[:, 1])[:, None]
        return h + (P - h) * (1 + 0.16 * w)

    def coat(P, c):
        y, z = P[:, 1], P[:, 2]
        n = fbm(P, 8, 3, 2)
        c = shade(c, coal, 0.9)
        c = shade(c, black, ss(0.66, 0.9, z + (n - 0.5) * 0.2) * 0.85)
        mane = ss(-0.3, -0.55, y) * ss(-0.93, -0.8, y) * ss(0.98, 0.72, z + (n - 0.5) * 0.2) * ss(0.45, 0.6, z)
        c = shade(c, silver, np.clip(mane + ss(0.52, 0.6, noise(P, 30, 4)) * ss(0.75, 0.95, z) * 0.5, 0, 1) * 0.85)
        return shade(c, black, ss(0.3, 0.08, z) * 0.6)

    def face(P, c):
        f = P - h
        n = fbm(P, 12, 3)
        head = ss(0.02, -0.04, f[:, 1])
        dark = c.mean(1) < 0.012
        out = coat(P, c)
        out = mix(out, silver * (0.55 + 0.6 * n)[:, None], head * ss(0.02, -0.035, f[:, 2] + (n - 0.5) * 0.03) * ss(-0.275, -0.25, f[:, 1]) * 0.85)
        red = (c[:, 0] > c[:, 1] * 2.2) & (f[:, 1] < -0.08)
        return np.where((dark | red)[:, None] & (f[:, 1] < -0.05)[:, None], c, out)
    recolour(body, face)
    recolour(fur, coat)
    relock(fur, lambda r: (1 + 0.45 * ss(0.1, -0.35, r[:, 1]) * ss(-0.86, -0.78, r[:, 1]) * ss(0.5, 0.7, r[:, 2]),
                           0.5 * np.exp(-(r[:, 0] / 0.09) ** 2) * ss(0.8, 0.92, r[:, 2]) * (r[:, 1] > -0.85) * (r[:, 1] < 0.6)))
    eyes = part(parts, "eyes")
    S.set_colour(eyes.data, np.tile(rgb("#58c8ff"), (len(eyes.data.vertices), 1)))
    big = []
    for sx in (-1, 1):
        for y, z, l, up in ((-0.238, -0.06, 0.074, -1), (-0.205, -0.115, 0.05, 1)):
            a = h + V(sx * 0.026, y, z)
            big.append(([a, a + V(sx * 0.003, -0.01, up * l * 0.6), a + V(0, 0.006, up * l)], [0.0105, 0.0075, 0.0007], BONE0 * 1.2, BONE1))
    parts.append(S.spikes("fangs", big, mat("bone"), 7, 3))
    warp(parts, bulk)
    skin = Skin(body)
    sc = [scar(skin, [(0.02, -0.965, 1.06), (0.066, -1.0, 1.0), (0.075, -1.03, 0.95), (0.07, -1.08, 0.9)], 0.0062),
          scar(skin, [(0.045, -0.95, 1.06), (0.085, -0.98, 1.0), (0.095, -1.0, 0.94)], 0.0048),
          scar(skin, [(-0.03, -1.12, 0.97), (-0.05, -1.15, 0.93), (-0.045, -1.17, 0.9)], 0.0045)]
    parts.append(S.spikes("scars", sc, mat("skin"), 6, 1))
    wood, fl = [], []
    shaft(skin, (0.5, -0.1, 1.35), (-0.45, -0.05, -0.65), 0.5, 0.0075, wood, fl)
    shaft(skin, (0.55, 0.3, 1.2), (-0.6, 0.12, -0.6), 0.34, 0.0075, wood, None, True)
    shaft(skin, (-0.5, -0.3, 1.35), (0.5, -0.12, -0.7), 0.46, 0.0075, wood, fl)
    parts += [keep(S.spikes("arrows", wood, mat("wood"), 6, 2)), keep(lenses("fletching", fl))]
    return scaled(parts, 1.38)


def giant_bear():
    rng = np.random.default_rng(23)
    parts = C.bear()
    h = V(0, -1.22, 0.96)
    body, fur = part(parts, "bear"), part(parts, "bf")
    deep, grey, tip = rgb("#1e1814"), rgb("#3c3630"), rgb("#8c8070")

    def coat(P, c):
        n = fbm(P, 5, 3, 4)
        c = shade(c, grey, 0.45)
        c = shade(c, deep, ss(0.75, 0.3, P[:, 2] + (n - 0.5) * 0.3) * 0.8)
        return shade(c, tip, ss(0.5, 0.62, noise(P, 16, 7)) * ss(0.85, 1.15, P[:, 2]) * ss(0.45, -0.2, P[:, 1]) * 0.75)
    recolour(body, lambda P, c: np.where(((P - h)[:, 1] < -0.1)[:, None], c * 0.85, coat(P, c)))
    recolour(fur, coat)

    def bulk(P):
        y, z = P[:, 1], P[:, 2]
        sh = np.exp(-((y + 0.42) / 0.42) ** 2) * ss(0.5, 1.0, z)
        P = P.copy()
        P[:, 0] *= 1 + 0.14 * sh
        P[:, 2] += 0.16 * sh * ss(0.9, 1.35, z)
        w = ss(-0.95, -1.2, P[:, 1])[:, None]
        return h + (P - h) * (1 + 0.08 * w)
    big = []
    for sx in (-1, 1):
        for y, z, l, up in ((-0.305, -0.085, 0.115, -1), (-0.272, -0.19, 0.085, 1)):
            a = h + V(sx * 0.044, y, z)
            big.append(([a, a + V(sx * 0.005, -0.015, up * l * 0.6), a + V(0, 0.01, up * l)], [0.0175, 0.0125, 0.001], BONE0 * 1.2, BONE1))
    # A longer sickle over each front claw.
    for x, y in ((0.25, -0.72), (-0.25, -0.48)):
        for o in (-0.6, -0.21, 0.21, 0.6):
            a = V(x + o * 0.1365, y - (0.145 if abs(o) < 0.3 else 0.115), 0.062)
            big.append(([a, a + V(o * 0.015, -0.07, 0.012), a + V(o * 0.03, -0.14, -0.052)], [0.02, 0.0155, 0.001], rgb("#241e18"), rgb("#7c6c54")))
    parts.append(S.spikes("giant_claws", big, mat("bone"), 7, 3))
    eyes = part(parts, "eyes")
    P = S.verts(eyes)
    S.set_colour(eyes.data, np.where((P[:, 0] > 0)[:, None], rgb("#7c8484") * 0.6, rgb("#ff4a08")))  # the left one is blind
    warp(parts, bulk)
    skin = Skin(body)
    # The forest has settled on its hump.
    spots = []
    for x, y, r in ((0.0, -0.5, 0.15), (0.16, -0.36, 0.12), (-0.17, -0.42, 0.13), (0.03, -0.24, 0.14), (-0.13, -0.1, 0.12), (0.2, -0.6, 0.09), (-0.02, 0.1, 0.11), (0.17, 0.28, 0.1), (-0.24, -0.26, 0.09), (0.22, -0.08, 0.09), (-0.12, 0.42, 0.09)):
        a, n = skin.hit((x, y, 2.2), (0, 0, -1))
        spots.append((a + n * 0.03, nrm(n + V(0, 0, 0.15)), r))
    relock(fur, lambda r: (np.where(np.min([np.linalg.norm(r - p, axis=1) / (q * 0.62) for p, _, q in spots], 0) < 1, 0.0, np.where((r[:, 1] < -1.12) & (r[:, 2] < 0.95), np.where(r[:, 2] < 0.88, 0.0, 0.5), 1) + 0.25 * ss(0.1, -0.4, r[:, 1]) * ss(0.6, 0.8, r[:, 2])), 0.0))
    parts += moss_on("bear_moss", spots, rng, 0.06)
    mu = Sdf()
    for i, r in ((0, 0.045), (1, 0.03), (3, 0.036), (4, 0.024), (2, 0.026)):
        p, n, q = spots[i]
        p = p + V(0.05 * (-1) ** i, 0.03, q * 0.3)
        mu.cone(p - n * 0.03, p + V(0, 0, r * 1.5), r * 0.26, r * 0.2, k=0.004, col=rgb("#b8a888"))
        mu.ell(p + V(0, 0, r * 1.6), (r, r, r * 0.55), k=0.004, col=rgb("#8c3a20"))
        mu.ell(p + V(0, 0, r * 1.15), (r * 0.85, r * 0.85, r * 0.4), k=0.004, mode="-")
    parts.append(S.body("bear_mushrooms", mu, mat("skin"), 0.006, 3000, lambda P, N, c: c * (0.7 + 0.6 * noise(P, 60))[:, None], uv=5, width=0.004))
    sc = [scar(skin, [(0.05, -1.28, 1.14), (0.09, -1.36, 1.05), (0.1, -1.42, 0.97), (0.085, -1.47, 0.9)], 0.011),
          scar(skin, [(0.085, -1.26, 1.13), (0.125, -1.33, 1.04), (0.135, -1.38, 0.95)], 0.009),
          scar(skin, [(0.02, -1.38, 1.07), (0.05, -1.46, 1.0), (0.045, -1.53, 0.95)], 0.009)]
    parts.append(S.spikes("scars", sc, mat("skin"), 6, 1))
    wood, fl = [], []
    shaft(skin, (0.7, 0.2, 1.75), (-0.5, -0.1, -0.7), 0.62, 0.02, wood, None, True)
    shaft(skin, (-0.7, -0.1, 1.8), (0.55, 0.1, -0.65), 0.56, 0.0075, wood, fl)
    shaft(skin, (-0.7, 0.3, 1.6), (0.6, -0.1, -0.5), 0.5, 0.0075, wood, fl)
    shaft(skin, (0.75, -0.25, 1.7), (-0.6, 0.15, -0.6), 0.55, 0.0075, wood, fl)
    parts += [keep(S.spikes("arrows", wood, mat("wood"), 6, 2)), keep(lenses("fletching", fl))]
    return scaled(parts, 1.42)


# ------------------------------------------------------------------ goblin shaman

def goblin_shaman():
    parts = C.goblin()
    h = V(0, -0.17, 1.03)
    drop(parts, "sick", "wr")
    # Only the twigs of the crown stay of "tw": the sickle's handle goes.
    tw = part(parts, "tw")
    P = S.verts(tw)
    put(tw, np.where((P[:, 2] < 1.0)[:, None] & (P[:, 0] < -0.15)[:, None], V(0, 0.03, 0.6), P))
    skin, pale, paint_ = rgb("#46503c"), rgb("#8a8a6a"), rgb("#c8c0a8")

    def painted(P, c):
        f = P - h
        c = shade(c, skin, 0.4)
        n = noise(P, 60, 3)
        line = np.zeros(len(P))
        for z in (-0.05, -0.028):  # stripes over the cheeks
            line = np.maximum(line, ss(0.008, 0.004, np.abs(f[:, 2] - z + np.abs(f[:, 0]) * 0.25)) * (np.abs(f[:, 0]) > 0.04) * (f[:, 1] < -0.03))
        line = np.maximum(line, ss(0.011, 0.006, np.abs(f[:, 0])) * (f[:, 2] > 0.03) * (f[:, 1] < 0))
        for z0 in (0.8, 0.76, 0.72):  # rings on the arms
            line = np.maximum(line, ss(0.009, 0.005, np.abs(P[:, 2] - z0)) * (np.abs(P[:, 0]) > 0.19) * (P[:, 1] > -0.1))
        for z0 in (0.4, 0.36):
            line = np.maximum(line, ss(0.009, 0.005, np.abs(P[:, 2] - z0)) * (np.abs(P[:, 0]) > 0.05))
        return mix(c, paint_, line * (0.45 + 0.5 * n))
    recolour(part(parts, "gob"), painted)
    # Room under the clothes and the skull, so that the light versions don't cut into each other.
    gob, le = part(parts, "gob"), part(parts, "le")
    P = S.verts(gob)
    c = V(0, 0, 0) + np.stack([P[:, 0] * 0, np.interp(P[:, 2], (0.45, 0.65, 0.8), (0.03, 0.0, -0.03)), P[:, 2]], 1)
    w = ss(0.4, 0.46, P[:, 2]) * ss(0.77, 0.7, P[:, 2] + P[:, 0] * 0.4) * (np.abs(P[:, 0]) < 0.17)
    P = P + (c - P) * (0.1 * w)[:, None]
    o = h + V(0, 0.02, 0.02)
    P = P + (o - P) * (0.07 * ss(1.1, 1.13, P[:, 2]) * (np.abs(P[:, 0]) < 0.125))[:, None]
    put(gob, P)
    n = np.empty(len(le.data.vertices) * 3, np.float32)
    le.data.vertex_normals.foreach_get("vector", n)
    put(le, S.verts(le) + n.reshape(-1, 3) * 0.004)
    crow = [rgb(x) for x in ("#14161c", "#1c2230", "#0e0e12", "#262a34", "#4c1c18")]
    lv = part(parts, "lv")
    rng = np.random.default_rng(5)
    m = lv["stations"] * 3
    pick = np.repeat(np.array(crow)[rng.choice(5, len(lv.data.vertices) // m, p=(0.32, 0.26, 0.2, 0.14, 0.08))], m, 0)
    t = np.tile(np.repeat(np.linspace(0.75, 1.9, lv["stations"]), 3), len(pick) // m)[:, None]
    S.set_colour(lv.data, pick * t)
    relock(lv, lambda r: (1.5, 0.1))
    S.set_colour(part(parts, "ma").data, np.tile(rgb("#14120f"), (len(part(parts, "ma").data.vertices), 1)))
    ey = part(parts, "ey")
    S.set_colour(ey.data, np.tile(rgb("#b060ff"), (len(ey.data.vertices), 1)))
    # A ragged cape down the back, a long front cloth.
    ca = Sdf()
    c0, c1 = rgb("#3a2430"), rgb("#4c2c24")
    ca.chain([(0, 0.05, 0.9), (0, 0.06, 0.62), (0, 0.08, 0.3), (0, 0.11, 0.08)], [0.165, 0.235, 0.275, 0.3], k=0.05, col=c0)
    ca.chain([(0, 0.035, 0.95), (0, 0.045, 0.62), (0, 0.065, 0.3), (0, 0.095, 0.0)], [0.148, 0.215, 0.255, 0.28], k=0.03, mode="-")
    ca.disp(folds(10, 0.013, 0.85, 0.35, 2))
    ca.clip(lambda P: 0.115 - P[..., 1] + 0.05 * np.abs(P[..., 0]))
    ca.clip(lambda P: P[..., 2] - 0.86)
    ca.clip(rag(0.1, 0.075, 7, 3))
    hem = lambda P, N, c: mix(mix(grime(P, c, 0.3, 4, 0.6), rgb("#a08a5c"), ss(0.012, 0.006, np.abs(np.mod(P[:, 2], 0.22) - 0.11 + 0.02 * np.sin(P[:, 0] * 60))) * 0.6), c1, ss(0.5, 0.7, fbm(P, 6, 3, 5)) * 0.4)  # noqa: E731
    parts.append(S.body("cape", ca, mat("cloth"), 0.0085, 9000, hem, uv=4))
    fr = Sdf()
    fr.fn(lambda P: np.maximum(np.maximum(np.abs(P[..., 1] + 0.175 + 0.012 * np.sin(P[..., 0] * 55) - (0.5 - P[..., 2]) * 0.12) - 0.008, np.abs(P[..., 0]) - 0.085 + (0.5 - P[..., 2]) * 0.05), P[..., 2] - 0.53) * 0.8, (-0.12, -0.26, 0.1), (0.12, -0.05, 0.55), col=c0, k=0.002)
    fr.clip(rag(0.2, 0.05, 8, 6))
    mark = Sdf()
    runes(mark, [(0, -0.172, 0.42), (0, -0.162, 0.33)], 0.028, spread=(1, 0, 0), rad=0.0055, col=paint_)
    parts += [S.body("apron", fr, mat("cloth"), 0.0065, 3000, hem, uv=4), S.body("apron_signs", mark, mat("cloth"), 0.0035, 1500, None, uv=4)]
    # The skull of a young boar worn over the brow.
    sk, b0 = Sdf(), rgb("#a89878")
    o = h + V(0, 0.0, 0.115)
    sk.ell(o + V(0, 0.015, -0.005), (0.126, 0.134, 0.078), k=0.03, col=b0)
    sk.cone(o + V(0, -0.08, 0.012), o + V(0, -0.215, -0.018), 0.055, 0.026, k=0.04, col=b0)
    sk.cone(o + V(0.03, -0.08, 0.04), o + V(0.085, -0.02, 0.025), 0.018, 0.015, k=0.015, col=b0, sym=True)
    sk.ell(o + V(0.053, -0.082, 0.014), (0.024, 0.03, 0.02), k=0.008, mode="-", sym=True)
    sk.ell(o + V(0.011, -0.232, -0.012), (0.009, 0.02, 0.008), k=0.004, mode="-", sym=True)
    sk.ell(h + V(0, 0.02, 0.02), (0.114, 0.121, 0.108), k=0.004, mode="-")
    sk.box(o + V(0, -0.14, -0.095), (0.12, 0.13, 0.05), rot(x=8), mode="-", k=0.01)
    sk.disp(lambda P: (fbm(P, 45, 3) - 0.5) * 0.005 + 0.004 * ss(0.0035, 0.001, np.abs(P[..., 0] + 0.006 * np.sin(P[..., 1] * 90))))
    parts.append(S.body("skullcap", sk, mat("bone"), 0.0045, 9000, lambda P, N, c: mix(mix(grime(P, c, 0, 3, 0.6), DARK, C.eye_mask(P - o, (0.053, -0.08, 0.014), 0.018, 0.03) * 0.9),
                                                                                     rgb("#7c1c14"), ss(0.007, 0.003, np.abs(np.abs(P[:, 0]) - 0.024)) * (P[:, 2] > o[2] + 0.02) * 0.8), uv=5))
    it = []
    for sx in (-1, 1):
        a = o + V(sx * 0.035, -0.19, -0.028)
        it.append(([a, a + V(sx * 0.028, -0.03, 0.005), a + V(sx * 0.034, -0.045, 0.045)], [0.0105, 0.008, 0.001], BONE0 * 1.2, BONE1))
        a = o + V(sx * 0.075, 0.02, 0.035)  # horns
        it.append(([a, a + V(sx * 0.07, 0.01, 0.03), a + V(sx * 0.12, -0.02, 0.1), a + V(sx * 0.1, -0.05, 0.17)], [0.022, 0.018, 0.012, 0.001], rgb("#2c2420"), rgb("#8c7a5c")))
    # Necklace of teeth and little bones.
    base = Skin(part(parts, "gob"))
    cord = []
    for i in range(13):
        a = (i / 12 - 0.5) * 2.5
        p, n = base.hit((math.sin(a) * 0.4, -0.02 - math.cos(a) * 0.4, 0.865 - 0.085 * math.cos(a * 1.15)), (-math.sin(a), math.cos(a), 0))
        p = p + n * 0.012
        cord.append(p)
        if 1 < i < 11:
            l = 0.034 + 0.012 * (i % 2)
            it.append(([p, p + V(0, -0.006, -l * 0.6), p + V(0, 0.0, -l)], [0.0075, 0.006, 0.001], BONE0, BONE1))
    parts.append(S.spikes("bones", it, mat("bone"), 7, 3))
    # Staff: a crooked root with a crystal caught in its fork.
    el, wr = V(-0.27, 0.05, 0.7), V(-0.3, -0.16, 0.66)
    grip = wr + nrm(wr - el) * 0.062
    ax = nrm(V(0.15, -0.35, 1))
    q = lambda t, x=0.0, y=0.0: grip + ax * t + V(x, y, 0)  # noqa: E731
    st, w0, w1 = Sdf(), rgb("#3a2a1c"), rgb("#6a5238")
    st.chain([tuple(q(-0.61)), tuple(q(-0.4, 0.008)), tuple(q(-0.15, -0.004)), tuple(q(0)), tuple(q(0.2, -0.006)), tuple(q(0.45, 0.012)), tuple(q(0.62, 0.0, 0.008))], [0.011, 0.015, 0.0145, 0.0135, 0.016, 0.018, 0.026], k=0.012, col=w0)
    top = q(0.76)
    for a0 in (0.4, 2.0, 3.6, 5.2):
        pts = [q(0.6)]
        for t, r in ((0.66, 0.052), (0.74, 0.074), (0.83, 0.062), (0.9, 0.02 if a0 < 4 else 0.055)):
            a = a0 + (t - 0.6) * 2.5
            pts.append(q(t, math.cos(a) * r, math.sin(a) * r))
        st.chain([tuple(p) for p in pts], [0.016, 0.0125, 0.0105, 0.008, 0.003], k=0.01, col=w1)
    st.disp(lambda P: np.sin(P @ ax * 46 + noise(P, 30, 2) * 9) * 0.0018 + (fbm(P, 40, 3) - 0.5) * 0.004)
    parts.append(S.body("staff", st, mat("wood"), 0.0055, 9000, lambda P, N, c: grime(P, c, 0.1, 2, 0.6), uv=4))
    vi, vl = rgb("#3c0c98"), rgb("#9858f0")
    parts.append(keep(crystal("staff_crystal", [(q(0.66), ax, 0.2, 0.034, vi, vl), (q(0.66), ax + V(0.45, 0.2, 0), 0.12, 0.02, vi, vl), (q(0.66), ax + V(-0.4, 0.3, 0), 0.11, 0.019, vi, vl), (q(0.66), ax + V(0.05, -0.5, 0), 0.1, 0.018, vi, vl)])))
    # Feathers, cords and spirit vials.
    fe = []
    for i, (t, x) in enumerate(((0.56, -0.03), (0.54, 0.02), (0.55, 0.0))):
        fe.append(feather(q(t, x, 0.015), V(x * 9, 0.25 * i, -1), (0.2, 1, 0), 0.17 - 0.02 * i, 0.022, crow[1], crow[3] if i else rgb("#8c2c1c"), seed=i + 4))
    for sx, y in ((-1, 0.07), (1, 0.07)):
        for j in range(2):
            a = h + V(sx * (0.105 - 0.02 * j), y + 0.02 * j, 0.07)
            fe.append(feather(a, (sx * (0.7 - 0.2 * j), 0.5, 0.7), (0, 1, -0.4), 0.2 - 0.03 * j, 0.024, crow[0], crow[3] * 1.6, seed=j + 9))
    parts.append(keep(lenses("feathers", fe)))
    leather = Skin(part(parts, "le"))
    gl, cap, fluid = Sdf(), Sdf(), []
    for x, y, z, c in ((0.12, -0.16, 0.455, "#a050ff"), (-0.1, -0.17, 0.45, "#50ffb0"), (0.17, -0.06, 0.465, "#50ffb0")):
        n = nrm(V(x * 1.6, y - 0.02, 0))
        p, _ = leather.hit(V(0, 0.02, z) + n * 0.6, -n)
        p = p + n * 0.026
        cap.cone(p + V(0, 0, 0.022), p + V(0, 0, 0.042), 0.0105, 0.012, k=0.002, col=rgb("#5c4028"))
        cap.cone(p + V(0, 0, 0.04), p - n * 0.012 + V(0, 0, 0.085), 0.004, k=0.002, col=rgb("#6e5f48"))
        fluid.append((p, 0.0225, rgb(c)))
    cap.chain([tuple(p) for p in cord], [0.005] * 13, n=2, k=0.003, col=rgb("#3c2a1c"))
    cap.disp(lambda P: 0 * P[..., 0])
    parts += [S.eyes("vials", fluid, mat("glow"), 12), S.body("cords", cap, mat("leather"), 0.0035, 5000, None, uv=6)]
    return scaled(parts, 1.16)


# ------------------------------------------------------------------ bandit captain

def bandit_captain():
    """Garrick Vane, who took the Company's colours with him when he ran: the bandit in a plundered captain's gear, a steel
    helm with one antler left, a breastplate and a shoulder of plates, the Company's red cloak in rags, the Oath's scroll case."""
    parts = C.bandit()
    drop(parts, "hood", "mf", "mantle")
    h = V(0, -0.05, 1.66)
    red, red_d, brass = rgb("#6e1f18"), rgb("#34100c"), rgb("#a8813c")
    steel, steel_d, horn, horn_d = rgb("#6c6e70"), rgb("#2a2624"), rgb("#b09a74"), rgb("#4c3a28")

    def worn(P, N, c):
        c = c * (0.55 + 0.9 * fbm(P, 14, 4, 2))[:, None]
        c = mix(c, rgb("#5a3420"), ss(0.56, 0.74, fbm(P, 9, 4, 8)) * 0.6)
        return mix(c, steel_d, ss(0.02, 0.0, np.abs(fbm(P, 13, 3, 4) - 0.5)) * 0.35)
    recolour(part(parts, "scarf"), lambda P, c: shade(c, rgb("#2c2824"), 0.8))
    recolour(part(parts, "jerkin"), lambda P, c: shade(c, rgb("#33241a"), 0.5))
    metal, gold = Sdf(), Sdf()
    # Helm: a round bowl, a brow band, a nose guard, cheek plates and a neck guard.
    o = Sdf().ell(h + V(0, 0.022, 0.035), (0.108, 0.126, 0.118), k=0.02)
    o.ell(h + V(0, 0.03, -0.05), (0.102, 0.112, 0.085), k=0.04)

    def helm(P):
        f = P - h
        face = np.maximum(np.maximum(np.abs(f[..., 0]) - 0.066, f[..., 2] - 0.05), f[..., 1] + 0.02)
        return np.maximum(-face, -0.085 - f[..., 2] + 0.05 * ss(0.0, -0.06, f[..., 1]))
    plate(metal, o, 0.009, helm, h - 0.22, h + 0.22, steel, 0.009)
    plate(gold, o, 0.012, lambda P: np.abs((P - h)[..., 2] - 0.058) - 0.011, h - 0.2, h + 0.2, brass, 0.012)
    plate(metal, o, 0.012, lambda P: np.maximum(np.abs((P - h)[..., 0]) - 0.009, 0.06 - (P - h)[..., 2]), h - 0.2, h + 0.22, steel * 0.9, 0.013)
    metal.cone(h + V(0, -0.127, 0.06), h + V(0, -0.135, -0.012), 0.012, 0.009, k=0.006, col=steel)
    # Breastplate with a ridge, dented; a gorget under it.
    rib = Sdf().chain([(0, 0.02, 1.02), (0, 0.0, 1.14), (0, -0.004, 1.28), (0, 0.01, 1.4)], [0.17, 0.164, 0.185, 0.172], k=0.05, squash=((0, 1, 0), 0.88))
    lo, hi = V(-0.3, -0.32, 1.0), V(0.3, 0.3, 1.56)

    def breast(P):
        x, z = P[..., 0], P[..., 2]
        out = np.maximum(z - 1.44 + 0.05 * ss(0.1, 0.02, np.abs(x)), 1.075 - z - 0.04 * ss(0.12, 0.0, np.abs(x)))
        arm = 0.1 - np.sqrt((np.abs(x) - 0.235) ** 2 + ((z - 1.41) * 0.8) ** 2)
        return np.maximum(np.maximum(out, arm), P[..., 1] - 0.03)
    plate(metal, rib, 0.011, breast, lo, hi, steel, 0.018)
    metal.disp(lambda P: -0.007 * ss(0.05, 0.0, np.abs(P[..., 0])) * (P[..., 1] < -0.08) * (P[..., 2] < 1.42) * (P[..., 2] > 1.08) + 0.006 * ss(0.045, 0.0, np.sqrt((P[..., 0] - 0.09) ** 2 + (P[..., 2] - 1.27) ** 2)) * (P[..., 1] < 0))
    plate(gold, rib, 0.015, lambda P: np.maximum(np.abs(P[..., 2] - 1.1 + 0.03 * ss(0.12, 0.0, np.abs(P[..., 0]))) - 0.008, breast(P) - 0.012), lo, hi, brass, 0.018)
    # The Company's mark on the breast: antlers round a blade.
    front = lambda x, z: V(x, float(S.hit(rib, (x, 0, z), (0, -1, 0))[1]) - 0.028 - 0.009 * max(0.0, 1 - abs(x) / 0.05), z)  # noqa: E731
    gold.chain([tuple(front(0, z)) for z in (1.38, 1.3, 1.2)], [0.006, 0.0075, 0.002], k=0.003, col=brass)
    gold.cone(front(-0.028, 1.345), front(0.028, 1.345), 0.005, k=0.002, col=brass)
    for sx in (-1, 1):
        gold.chain([tuple(front(sx * x, z)) for x, z in ((0.012, 1.24), (0.045, 1.265), (0.068, 1.31), (0.07, 1.365))], [0.0065, 0.006, 0.005, 0.002], k=0.003, col=brass)
        gold.cone(front(sx * 0.05, 1.27), front(sx * 0.092, 1.295), 0.005, 0.002, k=0.003, col=brass)
        gold.cone(front(sx * 0.068, 1.31), front(sx * 0.04, 1.345), 0.005, 0.002, k=0.003, col=brass)
    # One great shoulder of three plates on the axe's side, a small one on the other.
    for sx, n in ((-1, 3), (1, 2)):
        c = V(sx * 0.215, 0.01, 1.43)
        for i in range(n):
            r = (0.128 if sx < 0 else 0.108) - i * 0.008
            e = Sdf().ell(c + V(sx * 0.024 * i, 0, -0.042 * i), (r, r * 1.06, r * 0.95))
            z1 = c[2] - 0.004 - 0.05 * i
            w = lambda P, z1=z1, sx=sx: np.maximum(z1 - P[..., 2] - sx * (P[..., 0] - sx * 0.2) * 0.35, 0.115 - sx * P[..., 0])  # noqa: E731
            plate(metal, e, 0.0105, w, c - 0.24, c + 0.24, steel * (1.08 - 0.12 * i), 0.0)
            plate(gold, e, 0.0135, lambda P, w=w, sx=sx: np.maximum(np.abs(w(P) + 0.006) - 0.0055, 0.115 - sx * P[..., 0]), c - 0.24, c + 0.24, brass, 0.0)
    parts += [S.body("plates", metal, mat("metal"), 0.0055, 26000, worn, uv=4), S.body("brass", gold, mat("gold"), 0.0042, 15000, aged, uv=4)]
    # The crest: a stag's antler on the left of the helm, on the right only a stump.
    it = []
    a = h + V(0.098, 0.02, 0.085)
    main = [a, a + V(0.07, 0.03, 0.06), a + V(0.14, 0.04, 0.15), a + V(0.145, 0.01, 0.27), a + V(0.1, -0.03, 0.37)]
    it.append((main, [0.019, 0.017, 0.0145, 0.011, 0.001], horn_d, horn))
    for k, d, L in ((1, V(0.05, -0.12, 0.09), 1.0), (2, V(0.11, -0.05, 0.1), 1.0), (3, V(0.1, -0.02, 0.09), 0.9)):
        it.append(([main[k], main[k] + d * 0.55 * L, main[k] + d * L + V(0, 0, 0.03)], [0.0125, 0.0095, 0.001], horn_d, horn))
    b = h + V(-0.098, 0.02, 0.085)
    it.append(([b, b + V(-0.05, 0.02, 0.04), b + V(-0.072, 0.024, 0.062)], [0.019, 0.017, 0.013], horn_d, horn * 0.8))
    parts.append(S.spikes("antler", it, mat("bone"), 8, 4))
    # The Company's cloak in rags, hung from both shoulders, a fur collar over it.
    ca = Sdf()
    ca.chain([(0, 0.05, 1.45), (0, 0.075, 1.15), (0, 0.12, 0.7), (0, 0.17, 0.28)], [0.2, 0.25, 0.3, 0.34], k=0.05, col=red)
    ca.chain([(0, 0.032, 1.5), (0, 0.055, 1.15), (0, 0.1, 0.7), (0, 0.15, 0.2)], [0.183, 0.23, 0.28, 0.32], k=0.03, mode="-")
    ca.disp(folds(11, 0.015, 1.4, 0.5, 2))
    ca.clip(lambda P: 0.105 - P[..., 1] + 0.03 * np.abs(P[..., 0]))
    ca.clip(lambda P: P[..., 2] - 1.45)
    ca.clip(rag(0.34, 0.13, 7, 3))

    def cloak(P, N, c):
        c = mix(grime(P, c, 0.45, 4, 0.8), red_d, ss(0.42, 0.7, fbm(P, 5, 3, 5)) * 0.6)
        hem = ss(0.014, 0.008, np.abs(np.abs(P[:, 0]) - 0.205 - 0.09 * (1.2 - P[:, 2])))
        return mix(c, brass * 0.7, hem * 0.55 * (P[:, 2] < 1.3))
    parts.append(S.body("cloak", ca, mat("cloth"), 0.0105, 12000, cloak, uv=4))
    fc, m = rgb("#2c2622"), Sdf()
    m.ell((0, 0.09, 1.47), (0.2, 0.09, 0.06), k=0.05, col=fc)
    m.ell((0.14, 0.05, 1.475), (0.08, 0.09, 0.05), k=0.05, col=fc, sym=True)
    m.ell((0, -0.08, 1.52), (0.115, 0.13, 0.12), k=0.04, mode="-")
    mo = S.body("collar", m, mat("fur"), 0.013, 3000, None, uv=4)
    parts += [mo, S.fur("collar_fur", mo, m, mat("fur"), lambda P, N: np.stack([P[:, 0] * 2.0, np.where(P[:, 1] > 0.02, 0.8, -0.5), P[:, 2] * 0 - 0.6], 1),
                        lambda P, N: (0.1, 0.03), np.random.default_rng(14), split=3, stations=4, lift=0.3, spacing=0.45, tip=1.7, root=0.5)]
    # The scroll case at his belt: dark leather, brass caps.
    tube, caps = Sdf(), Sdf()
    p0, p1 = V(0.235, -0.1, 0.98), V(0.29, 0.14, 0.83)
    tube.cone(p0, p1, 0.031, 0.031, k=0.003, col=rgb("#3c2416"))
    for t in (0.0, 0.5, 1.0):
        q = lerp(p0, p1, t)
        d = nrm(p1 - p0) * (0.017 if t != 0.5 else 0.007)
        caps.cone(q - d, q + d, 0.036, 0.036, k=0.003, col=brass)
    parts += [S.body("scrollcase", tube, mat("leather"), 0.0055, 2500, lambda P, N, c: grime(P, c, 0.4, 2), uv=4), S.body("casecaps", caps, mat("gold"), 0.0045, 2500, aged, uv=4)]
    return scaled(parts, 1.16)


# ------------------------------------------------------------------ ancient guardian

def rock(P, N, c):
    """Old carved granite: light edges, dirt in the hollows, moss on top."""
    n = fbm(P, 10, 4, 3)
    c = c * (0.3 + 1.4 * n)[:, None]
    c = mix(c, rgb("#5c5238"), ss(0.5, 0.68, fbm(P, 5, 4, 7)) * 0.5)
    c = mix(c, STONE_D, ss(0.55, 0.72, fbm(P, 15, 4, 5)) * 0.7)
    c = mix(c, STONE_D * 0.5, ss(0.012, 0.0, np.abs(fbm(P, 7, 3, 9) - 0.5)) * 0.7)
    return mix(c, MOSS * 0.9, ss(0.2, 0.8, N[:, 2]) * ss(0.48, 0.6, fbm(P, 9, 3, 1)) * 0.75)


def aged(P, N, c):
    c = c * (0.55 + 0.9 * fbm(P, 16, 4, 2))[:, None]
    return mix(c, rgb("#2c6c5c"), ss(0.58, 0.72, fbm(P, 12, 3, 6)) * 0.55)


def plate(s, base, t, window, lo, hi, col, off=0.0, k=0.003):
    s.fn(lambda P: np.maximum(np.abs(base.eval(P) - off) - t, window(P)) * 0.8, lo, hi, k=k, col=col)


def ancient_guardian():
    parts = C.skeleton()
    drop(parts, "hood", "skirt", "belt", "sw", "hilt", "guard", "sh", "ir")
    h = V(0, -0.07, 1.68)
    bones, skull = part(parts, "bones"), part(parts, "skull")
    for ob, w in ((bones, 0.0065), (skull, 0.002)):  # heavier bones
        n = np.empty(len(ob.data.vertices) * 3, np.float32)
        ob.data.vertex_normals.foreach_get("vector", n)
        put(ob, S.verts(ob) + n.reshape(-1, 3) * w)
        recolour(ob, lambda P, c: shade(c, rgb("#6c685c"), 0.62))
    ey = part(parts, "ey")
    S.set_colour(ey.data, np.tile(TEAL_L, (len(ey.data.vertices), 1)))
    gold, stone, glow = Sdf(), Sdf(), Sdf()
    # Breastplate: one side has crumbled away and shows the ribs.
    rib = Sdf().chain([(0, 0.0, 1.44), (0, 0.0, 1.34), (0, 0.005, 1.18)], [0.15, 0.168, 0.15], k=0.06, squash=((0, 1, 0), 0.82))
    core = V(0.0, -0.135, 1.315)
    lo, hi = V(-0.3, -0.25, 1.05), V(0.3, 0.25, 1.62)

    def breast(P):
        x, z = P[..., 0], P[..., 2]
        n = (noise(P, 15, 3) - 0.5) * 0.07
        out = np.maximum(z - 1.475 + 0.05 * ss(0.1, 0.02, np.abs(x)), 1.165 - z - 0.03 * ss(0.12, 0.0, np.abs(x)))
        arm = 0.085 - np.sqrt((np.abs(x) - 0.215) ** 2 + ((z - 1.42) * 0.8) ** 2)
        hole = 0.062 - np.sqrt((x - core[0]) ** 2 + (z - core[2]) ** 2) - (P[..., 1] > 0) * 1.0
        broke = (-x * 0.8 - (z - 1.3) * 0.75 - 0.075 + n) * (P[..., 1] < 0.04) - (P[..., 1] >= 0.04)
        return np.maximum(np.maximum(np.maximum(out, arm), hole), broke)
    plate(stone, rib, 0.012, breast, lo, hi, STONE, 0.012)
    stone.disp(lambda P: 0.004 * ss(0.004, 0.0015, np.abs(np.abs(P[..., 0]) - 0.105)) * (P[..., 1] < 0) * (P[..., 2] > 1.17) * (P[..., 2] < 1.44) * (np.abs(P[..., 0]) < 0.14))
    plate(gold, rib, 0.016, lambda P: np.maximum(np.abs(np.sqrt((P[..., 0] - core[0]) ** 2 + (P[..., 2] - core[2]) ** 2) - 0.069) - 0.0095, P[..., 1]), lo, hi, GOLD, 0.014)
    plate(gold, rib, 0.016, lambda P: np.maximum(np.abs(P[..., 2] - 1.172 + 0.03 * ss(0.12, 0.0, np.abs(P[..., 0]))) - 0.0095, breast(P) - 0.012), lo, hi, GOLD, 0.012)
    for k in range(8):  # rays round the core
        a = k * math.tau / 8 + 0.39
        p0, p1 = (core + V(math.cos(a) * r, 0, math.sin(a) * r) for r in (0.078, 0.118 if k % 2 else 0.1))
        if float(breast(p1[None])[0]) < 0:
            q0, q1 = (p + V(0, 0.004 + 0.9 * abs(p[0]) ** 1.5, 0) for p in (p0, p1))
            gold.cone(q0, q1, 0.0085, 0.003, k=0.003, col=GOLD)
    # Pauldrons, stepped like the ruins.
    for sx, n in ((-1, 2), (1, 3)):
        c = V(sx * 0.2, 0.01, 1.455)
        for i in range(n):
            r = 0.125 - i * 0.012
            e = Sdf().ell(c + V(sx * 0.022 * i, 0, -0.04 * i), (r, r * 1.05, r * 0.92))
            z1 = c[2] - 0.005 - 0.048 * i
            w = lambda P, z1=z1, sx=sx: np.maximum(z1 - P[..., 2] - sx * (P[..., 0] - sx * 0.2) * 0.35, 0.105 - sx * P[..., 0])  # noqa: E731
            plate(stone, e, 0.014, w, c - 0.22, c + 0.22, STONE * (1.1 - 0.12 * i), -0.008)
            plate(gold, e, 0.018, lambda P, w=w: np.maximum(np.abs(w(P) + 0.0065) - 0.0065, 0.105 - sx * P[..., 0]), c - 0.22, c + 0.22, GOLD, -0.008)
        for k in (-1, 1) if sx > 0 else (0,):
            a = k * 0.42
            d = nrm(V(sx * math.cos(a) * 0.8, math.sin(a) * 0.9 - 0.45, 0.45))
            e = Sdf().ell(c, (0.131, 0.1375, 0.121))
            p = S.hit(e, c, d)
            runes(glow, [p], 0.021, seed=k + 5, spread=tuple(nrm(np.cross(d, V(0, 0, 1)))), rad=0.006, col=TEAL_L)
    # Helmet with a crest like a broken crown.
    o = Sdf().ell(h + V(0, 0.022, 0.03), (0.106, 0.124, 0.112), k=0.02)
    o.ell(h + V(0, 0.02, -0.05), (0.096, 0.108, 0.085), k=0.04)

    def visor(P):
        f = P - h
        face = np.maximum(np.maximum(np.abs(f[..., 0]) - 0.064 - 0.02 * ss(0.0, -0.08, f[..., 2]), f[..., 2] - 0.032 - 0.2 * np.abs(f[..., 0])), f[..., 1])
        return np.maximum(-face, np.maximum(-0.1 - f[..., 2] - 0.0, -1))
    plate(stone, o, 0.0105, visor, h - 0.2, h + 0.2, STONE * 1.05, 0.004)
    plate(gold, o, 0.0135, lambda P: np.maximum(np.abs(visor(P) + 0.0065) - 0.0065, (P - h)[..., 1] - 0.005), h - 0.2, h + 0.2, GOLD, 0.004)
    gold.cone(h + V(0, -0.118, 0.06), h + V(0, -0.117, -0.012), 0.0135, 0.0085, k=0.008, col=GOLD)
    for k, (a, L) in enumerate(((-95, 0.1), (-50, 0.15), (0, 0.23), (50, 0.08), (95, 0.14), (180, 0.1))):
        a = math.radians(a)
        d = V(math.sin(a), -math.cos(a) * 0.8, 0)
        p = h + V(0, 0.022, 0.085) + d * V(0.094, 0.11, 0)
        stone.cone(p, p + d * 0.022 + V(0, 0, L), 0.034, 0.0075, k=0.012, col=STONE * 1.1, squash=(tuple(d), 0.5))
    plate(gold, o, 0.0145, lambda P: np.abs(P[..., 2] - h[2] - 0.072 - 0.14 * np.maximum(0, -(P - h)[..., 1])) - 0.0095, h - 0.2, h + 0.2, GOLD, 0.005)
    # Belt, stone tassets, gold buckle.
    hip = Sdf().chain([(0, 0.01, 1.1), (0, 0.01, 0.95), (0, 0.015, 0.7)], [0.158, 0.182, 0.21], k=0.02)
    for a0, w_, z1 in ((0, 0.28, 0.72), (0.85, 0.26, 0.78), (-0.85, 0.26, 0.8), (1.7, 0.28, 0.84), (-1.7, 0.28, 0.76)):
        w = lambda P, a0=a0, w_=w_, z1=z1: np.maximum((np.abs(C.angle(P, (0, 0.01)) - a0) - w_) * 0.17, np.maximum(P[..., 2] - 1.02, z1 + 0.25 * np.abs(C.angle(P, (0, 0.01)) - a0) ** 2 - P[..., 2]))  # noqa: E731
        plate(stone, hip, 0.0115, w, (-0.3, -0.3, 0.65), (0.3, 0.3, 1.1), STONE * 0.95, 0.018)
        plate(gold, hip, 0.015, lambda P, w=w: np.maximum(np.abs(w(P) + 0.006) - 0.006, P[..., 2] - 0.97), (-0.3, -0.3, 0.65), (0.3, 0.3, 1.1), GOLD_D * 1.6, 0.018)
    band(gold, hip, (0, 0, 1), 1.035, 0.021, 0.026, (-0.3, -0.3, 0.95), (0.3, 0.3, 1.12), GOLD_D * 1.5)
    gold.ell((0, -0.188, 1.035), (0.045, 0.018, 0.045), k=0.004, col=GOLD)
    runes(glow, [(0, -0.2085, 1.036)], 0.018, seed=3, spread=(1, 0, 0), rad=0.0045, col=TEAL_L)
    runes(glow, [(0, -0.232, 0.9), (0, -0.243, 0.82)], 0.022, seed=8, spread=(1, 0, 0), rad=0.005, col=TEAL_L)
    # Vambraces and greaves.
    for a, b, r, f0, f1 in (((-0.3, 0.07, 1.17), (-0.31, -0.15, 1.04), 0.046, 0.12, 0.86), ((0.29, 0.02, 1.16), (0.22, -0.21, 1.15), 0.046, 0.12, 0.86),
                            ((0.13, -0.09, 0.53), (0.14, -0.06, 0.1), 0.058, 0.06, 0.84), ((-0.14, 0.01, 0.53), (-0.17, 0.12, 0.1), 0.058, 0.06, 0.84)):
        a, b = V(*a), V(*b)
        stone.cone(lerp(a, b, f0), lerp(a, b, f1), r, r * 0.78, k=0.005, col=STONE)
        d = nrm(b - a)
        for f, g in ((f0, 1.0), (f1, 0.8)):
            p = lerp(a, b, f)
            gold.fn(lambda P, p=p, d=d, R=r * g: np.maximum(np.abs((P - p) @ d) - 0.0095, np.linalg.norm((P - p) - ((P - p) @ d)[..., None] * d, axis=-1) - R - 0.006) * 0.8, p - 0.1, p + 0.1, k=0.002, col=GOLD)
    for sx, kn in ((1, (0.13, -0.09, 0.53)), (-1, (-0.14, 0.01, 0.53))):
        stone.ell(V(*kn) + V(0, -0.012, 0.0), (0.06, 0.062, 0.066), k=0.01, col=STONE * 1.1)
    stone.disp(lambda P: (fbm(P, 26, 3, 2) - 0.5) * 0.005)
    # Cloth of a forgotten order.
    cl, c0 = Sdf(), rgb("#1c3a3a")
    cl.chain([(0, 0.01, 1.05), (0, 0.01, 0.85), (0, 0.03, 0.35)], [0.155, 0.185, 0.235], k=0.03, col=c0)
    cl.chain([(0, 0.01, 1.15), (0, 0.01, 0.85), (0, 0.03, 0.25)], [0.135, 0.165, 0.215], k=0.01, mode="-")
    cl.ell((0, 0.01, 1.03), (0.17, 0.15, 0.035), k=0.01, col=c0)
    cl.disp(folds(10, 0.013, 1.0, 0.6, 6))
    cl.clip(lambda P: P[..., 2] - 1.04)
    cl.clip(rag(0.42, 0.12, 6, 9))
    cl.clip(lambda P: 0.02 + (0.95 - P[..., 2]) * 0.16 - np.abs(np.abs(P[..., 0]) - 0.12))
    cape = Sdf()
    cape.chain([(0, 0.06, 1.48), (0, 0.1, 1.1), (0, 0.14, 0.7), (0, 0.19, 0.25)], [0.19, 0.2, 0.235, 0.27], k=0.05, col=c0)
    cape.chain([(0, 0.04, 1.55), (0, 0.08, 1.1), (0, 0.12, 0.7), (0, 0.17, 0.15)], [0.175, 0.18, 0.215, 0.25], k=0.03, mode="-")
    cape.disp(folds(9, 0.014, 1.4, 0.7, 2))
    cape.clip(lambda P: 0.12 - P[..., 1])
    cape.clip(lambda P: P[..., 2] - 1.5)
    cape.clip(rag(0.28, 0.13, 6, 5))
    cape.clip(lambda P: 0.05 - np.abs(P[..., 0] - 0.07 + 0.02 * np.sin(P[..., 2] * 40)) * 2.2 - np.maximum(P[..., 2] - 0.42, 0) * 0.28)
    worn = lambda P, N, c: mix(mix(grime(P, c, 0.5, 3, 0.55), rgb("#8c7434"), ss(0.011, 0.006, np.abs(np.mod(P[:, 2] + 0.03 * np.abs(np.sin(C.angle(P) * 9)), 0.34) - 0.17)) * 0.55), MOSS, ss(0.55, 0.68, fbm(P, 7, 3)) * 0.4)  # noqa: E731
    parts += [S.body("skirts", cl, mat("cloth"), 0.009, 8000, worn, uv=4), S.body("cape", cape, mat("cloth"), 0.01, 9000, worn, uv=4)]
    # Greatsword of black stone, its signs still burning.
    wrr = V(-0.31, -0.15, 1.04)
    grip = wrr + V(-0.003, -0.07, -0.035)
    gax = nrm(V(-0.1, -0.75, 0.35))
    up = nrm(V(0.35, 0.2, 1))
    flat = nrm(np.cross(gax, up))     # normal of the blade's face
    edge = nrm(np.cross(flat, gax))
    M = np.stack([edge, flat, gax], 1)
    bl = Sdf()

    def slab(P):
        q = (P - grip) @ M
        x, y, z = np.abs(q[..., 0]), np.abs(q[..., 1]), q[..., 2]
        w = 0.058 + 0.012 * ss(0.4, 0.8, z) + (noise(P, 28, 4) - 0.5) * 0.02
        w = np.minimum(w, (1.12 - z) * 0.55)
        return np.maximum(np.maximum(x - w, y - 0.019 * np.clip(1.25 - x / 0.07, 0.15, 1)), 0.1 - z) * 0.7
    tip = grip + gax * 1.15
    bl.fn(slab, np.minimum(grip, tip) - 0.12, np.maximum(grip, tip) + 0.12, k=0.002, col=rgb("#3c4044"))
    for t in (0.24, 0.35, 0.46, 0.57, 0.68):
        for sy in (-1, 1):
            p = grip + gax * t + flat * sy * 0.0185
            for a_, b_ in (((0, -1), (0, 1)), ((0, 0.8), (0.75, 0.2)), ((0, -0.2), (-0.7 if t * 100 % 2 < 1 else 0.7, -0.8))):
                A, B = (p + edge * v[0] * 0.024 + gax * v[1] * 0.034 for v in (a_, b_))
                glow.cone(A, B, 0.0046, k=0.002, col=TEAL_L)
    gold.cone(grip - edge * 0.12 + gax * 0.095, grip + gax * 0.08, 0.015, 0.023, k=0.006, col=GOLD)
    gold.cone(grip + edge * 0.12 + gax * 0.095, grip + gax * 0.08, 0.015, 0.023, k=0.006, col=GOLD)
    gold.ell(grip - gax * 0.155, 0.03, k=0.006, col=GOLD)
    ha = Sdf().cone(grip - gax * 0.14, grip + gax * 0.07, 0.0155, k=0.003, col=rgb("#2f1d11"))
    parts += [S.body("greatsword", bl, mat("stone"), 0.0075, 9000, rock, uv=4), S.body("haft", ha, mat("leather"), 0.006, 900, None, uv=5)]
    # A door of the ruins for a shield.
    gl = V(0.22, -0.21, 1.15) + V(-0.03, -0.055, 0.0)
    sc = gl + V(0.12, -0.06, -0.16)
    R = rot(z=16)
    loc = lambda P: (P - sc) @ R  # noqa: E731

    def outline(q):
        x, z = np.abs(q[..., 0]), q[..., 2]
        return np.maximum(np.maximum(x - 0.205, -0.4 - z + x * 0.35), np.sqrt(x ** 2 + np.maximum(z - 0.16, 0) ** 2) - 0.205)

    def door(P):
        q = loc(P)
        n = (noise(P, 16, 3) - 0.5) * 0.06
        chip = np.maximum(q[..., 0] + q[..., 2] - 0.4 + n, -q[..., 0] * 0.9 - q[..., 2] - 0.43 + n)
        y = q[..., 1] - q[..., 0] ** 2 * 0.7
        o_ = outline(q)
        return np.maximum(np.maximum(o_, np.abs(y) - 0.021 + 0.007 * ss(0.006, 0.002, np.abs(o_ + 0.06))), chip) * 0.8
    sh = Sdf().fn(door, sc - 0.5, sc + 0.5, col=STONE, k=0.002)
    gold.fn(lambda P: np.maximum(np.maximum(np.abs(outline(loc(P)) + 0.0115) - 0.0115, np.abs(loc(P)[..., 1] - loc(P)[..., 0] ** 2 * 0.7) - 0.027), door(P) - 0.006) * 0.8, sc - 0.5, sc + 0.5, col=GOLD, k=0.002)
    onto = lambda x, z, d=0.0: sc + R @ V(x, x * x * 0.7 - 0.022 - d, z)  # noqa: E731
    ring = [onto(math.cos(a) * 0.09, 0.09 + math.sin(a) * 0.09) for a in np.linspace(0, math.tau, 19)]
    gold.chain([tuple(p) for p in ring], [0.0095] * 19, n=2, k=0.003, col=GOLD)
    for a_, b_ in (((0, -0.05), (0, 0.16)), ((0, 0.06), (0.055, 0.125)), ((0, 0.06), (-0.055, 0.125)), ((0, 0.02), (0.035, -0.02)), ((0, 0.02), (-0.035, -0.02))):
        glow.cone(onto(*a_), onto(*b_), 0.0065, k=0.003, col=TEAL_L)
    for i, z in enumerate((-0.13, -0.22, -0.31)):
        for x in ((-0.09, 0.0, 0.09) if i < 2 else (0.0,)):
            runes(glow, [onto(x, z)], 0.024, seed=i * 3 + int(x * 20) + 9, spread=tuple(R @ V(1, 0, 0)), rad=0.005, col=TEAL_L * 0.8)
    parts += [S.body("door", sh, mat("stone"), 0.0085, 9000, rock, uv=3), S.body("armour", stone, mat("stone"), 0.0065, 46000, rock, uv=4, width=0.004),
              S.body("gilding", gold, mat("gold"), 0.0055, 40000, aged, uv=5, width=0.004), S.body("signs", glow, mat("glow"), 0.004, 9000, None, uv=5, ao=0)]
    parts.append(keep(crystal("core", [(core + V(0, 0.03, -0.05), (0, 0, 1), 0.105, 0.042, TEAL, TEAL_L)])))
    spots = [(V(x, y, z), V(0, 0, 1), r) for x, y, z, r in ((0.22, 0.03, 1.575, 0.055), (0.15, 0.06, 1.55, 0.04), (-0.22, 0.04, 1.57, 0.04))]
    drop(parts, "moss", "mf")
    parts += moss_on("guard_moss", spots, np.random.default_rng(3), 0.035)
    return scaled(parts, 1.32)

# ------------------------------------------------------------------ the Guardian's own

SAP, SAP_L = rgb("#58e824"), rgb("#b8ff5c")


def greened(parts):
    """All that is violet about the treant turns into the Guardian's green; the rest keeps its colour."""
    def turn(P, c):
        violet = np.clip((np.minimum(c[:, 0], c[:, 2]) - c[:, 1]) / np.maximum(c.max(1), 1e-4), 0, 1)
        g = np.stack([c[:, 0] * 0.4, np.maximum(c[:, 2], c[:, 0]) * 0.95, c[:, 1] * 0.35], 1)
        return mix(c, g, np.clip(violet * 3.0, 0, 1))
    for p in parts:
        n = p.name.split(".")[0]
        if n in ("veins", "ey"):
            recolour(p, lambda P, c: c.max(1, keepdims=True) * SAP)
        else:
            recolour(p, turn)
    return parts


def blighted_treant():
    return greened(C.treant())


def elder_treant():
    parts = greened(C.treant())
    rng = np.random.default_rng(77)
    bark, dark, pale = rgb("#40362c"), rgb("#1a1512"), rgb("#8c7c60")
    body = part(parts, "treant")

    def bulk(P):
        """Broad in the shoulders, deep in the chest."""
        P = P.copy()
        t = np.exp(-((P[:, 2] - 1.95) / 0.42) ** 2)
        P[:, 0] *= 1 + 0.2 * t * (np.abs(P[:, 0]) < 0.75)
        P[:, 0] += 0.15 * np.sign(P[:, 0]) * t * ss(0.7, 0.8, np.abs(P[:, 0]))
        P[:, 1] = P[:, 1] * (1 + 0.16 * t * ss(0.5, 0.2, np.abs(P[:, 0])))
        return P
    warp(parts, bulk)
    skin = Skin(body)
    # Antlers: two great roots that rise from the shoulders and fork.
    horn = []
    tip = lambda a, d, l, r: horn.append(([a, a + d * l * 0.5 + V(0, 0, 0.03), a + d * l + V(0, 0, 0.1 * l)], [r, r * 0.7, 0.002], bark, pale))  # noqa: E731
    for sx in (-1, 1):
        main = [V(sx * 0.2, 0.06, 2.3), V(sx * 0.42, 0.08, 2.66), V(sx * 0.82, 0.02, 2.9), V(sx * 1.1, -0.1, 3.28), V(sx * 1.06, -0.2, 3.72), V(sx * 1.2, -0.3, 4.05)]
        q = S.spline(main, 4)
        n = len(q) - 1
        horn.append((q, [0.125 * (1 - i / n) ** 0.8 + 0.004 for i in range(n + 1)], bark, pale))
        for i, d, l in ((4, (0.1, 0.1, 1), 0.5), (8, (0.9, -0.2, 0.5), 0.55), (10, (-0.5, 0.1, 1), 0.6), (13, (1, -0.1, 0.4), 0.5), (15, (-0.7, -0.1, 0.7), 0.38), (17, (0.9, 0, 0.6), 0.3)):
            e = nrm(V(sx * d[0], d[1], d[2]))
            tip(q[i], e, l, 0.07 * (1 - i / n) + 0.02)
            tip(q[i] + e * l * 0.5, nrm(e + V(sx * rng.uniform(-0.6, 0.6), rng.uniform(-0.5, 0.2), 0.5)), l * 0.5, 0.03)
    # Thorns break through the shoulders, the arms and the back.
    for _ in range(64):
        sx = rng.choice((-1, 1))
        a, b = ((V(sx * 0.3, 0.0, 2.15), V(sx * 0.95, 0.06, 2.0)), (V(sx * 0.95, 0.0, 1.95), V(sx * 1.1, -0.3, 1.4)), (V(0, 0.1, 1.2), V(0, 0.1, 2.4)))[rng.integers(0, 3)]
        c = lerp(a, b, rng.uniform(0.0, 1.0))
        d = nrm(V(rng.normal(sx * 0.4, 0.5), rng.normal(0.35, 0.6), rng.normal(0.5, 0.5)))
        p, n = skin.near(c + d * 0.6)
        l = rng.uniform(0.12, 0.34)
        horn.append(([p - n * 0.03, p + nrm(n + d) * l * 0.5, p + nrm(n + d) * l + V(0, 0, 0.12 * l)], [0.036, 0.02, 0.001], dark, pale))
    parts.append(S.spikes("antlers", horn, mat("bark"), 7, 4))
    # The chest has burst open: a green heart behind ribs of root.
    f = V(0.02, skin.hit((0.02, -1.5, 1.5), (0, 1, 0))[0][1], 1.5)
    ribs = []
    for sx in (-1, 1):
        for k in range(4):
            z = 0.2 - 0.13 * k
            w = 0.27 - 0.02 * abs(k - 1)
            ribs.append((S.spline([f + V(sx * w, 0.1, z + 0.05), f + V(sx * w * 0.75, -0.08, z + 0.03), f + V(sx * w * 0.35, -0.15, z), f + V(sx * 0.02, -0.11, z - 0.05)], 4), [0.04 - 0.0026 * i for i in range(13)], bark, pale))
    for p, r, *_ in ribs:
        del r[len(p):]
    parts.append(S.spikes("ribs", ribs, mat("bark"), 7, 3))
    parts.append(S.eyes("heart", [(f + V(0, -0.02, 0.02), 0.15, SAP * 0.4), (f + V(0.06, -0.05, 0.1), 0.08, SAP * 0.7), (f + V(-0.05, -0.05, -0.08), 0.085, SAP * 0.55)], mat("glow")))
    # Sap runs up the antlers.
    vn = []
    for sx in (-1, 1):
        for k in range(3):
            q = [V(*p) + V(0.0, -0.085 + 0.012 * i * 0.4, 0.02 * (k - 1)) * (1 - i / 26) for i, p in enumerate(S.spline([V(sx * 0.16, -0.06, 2.2), V(sx * 0.42, 0.05, 2.66), V(sx * 0.82, -0.02, 2.9), V(sx * 1.1, -0.12, 3.28)], 6))]
            vn.append((q, [0.017 * (1 - i / len(q)) ** 0.6 + 0.001 for i in range(len(q))], SAP, SAP_L))
    parts.append(S.spikes("sap", vn, mat("glow"), 5, 2))
    pods = [skin.near(V(*p)) for p in ((0.6, 0.3, 2.3), (0.45, 0.4, 2.2), (-0.62, 0.35, 2.25), (-0.4, 0.45, 2.1), (0.2, 0.6, 1.8), (-0.15, 0.6, 1.6), (1.0, -0.2, 2.1), (-1.1, 0.1, 1.9))]
    parts.append(S.eyes("pods", [(p + n * 0.02, r, SAP * 0.8) for (p, n), r in zip(pods, (0.075, 0.05, 0.08, 0.055, 0.07, 0.05, 0.045, 0.05))], mat("glow")))
    spots = [(skin.near(V(x, y, 2.7))[0], V(0, 0, 1), r) for x, y, r in ((0.5, 0.06, 0.16), (0.32, 0.12, 0.15), (0.72, 0.06, 0.12), (-0.5, 0.06, 0.17), (-0.32, 0.14, 0.14), (-0.75, 0.08, 0.12))]
    parts += moss_on("mantle", spots, rng, 0.17)
    return scaled(parts, 1.36)


ELITES = {"alpha_wolf": alpha_wolf, "giant_bear": giant_bear, "goblin_shaman": goblin_shaman, "ancient_guardian": ancient_guardian, "blighted_treant": blighted_treant, "elder_treant": elder_treant, "bandit_captain": bandit_captain}
# name: (file id, triangles for the baked parts, texture size, bake ray reach in metres)
G.GAME.update({"alpha_wolf": ("alpha_wolf", 7500, 2048, 0.016), "giant_bear": ("giant_bear", 8500, 2048, 0.028), "goblin_shaman": ("goblin_shaman", 20000, 2048, 0.01),
        "ancient_guardian": ("ancient_guardian", 24000, 2048, 0.01), "blighted_treant": ("blighted_treant", 15000, 2048, 0.024), "elder_treant": ("elder_treant", 20000, 2048, 0.032), "bandit_captain": ("bandit_captain", 21000, 2048, 0.01)})
C.CREATURES.update({n: (f, 1) for n, f in ELITES.items()})
C.VIEWS.update({"blighted_treant": (-18, 7), "elder_treant": (-18, 7), "goblin_shaman": (-25, 9), "ancient_guardian": (-22, 8), "bandit_captain": (-26, 8)})


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    folder = next((a[5:] for a in argv if a.startswith("look=")), None)
    for n in next((a[5:].split(",") for a in argv if a.startswith("only=")), list(ELITES)):
        if not folder:
            G.make(n)
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        ob = C.build(n)
        P = S.verts(ob)
        lo, hi = P.min(0), P.max(0)
        sc, cam = C.studio((1000, 950), 24, extent=float(np.linalg.norm(hi - lo)) / 2 * 1.1, centre=(lo + hi) / 2)
        for v, (yaw, pitch) in (("a", C.VIEWS.get(n, (-40, 12))), ("b", (140, 14))):
            C.fit(sc, cam, P, yaw, pitch, margin=1.1)
            sc.render.filepath = os.path.join(folder, "%s_%s.png" % (n, v))
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()

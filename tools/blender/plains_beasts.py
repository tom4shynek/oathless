"""Wildlife and beasts of the Windy Plains, second version "quiet magic" (Blender, headless), in the style of creatures.py:

  mere_deer         slender, grey-dun, pale dapples; antlers hung with water moss and small white blossoms
  reed_hare         long ears, thick pale ruff, white feet
  mist_horse        wild, blue-grey dun, long pale mane and tail
  moon_unicorn      pale silver, one spiral horn, mane and hooves faintly alight (rare)
  moss_ox           huge shaggy lake ox, wide horns, moss and flowers growing on its back
  mere_wolf         lean, blue-grey, a wet crest of long fur, pale eyes
  mere_wolf_alpha   the wolf grown big: scars, a crystal grown through its shoulder (elite)
  lake_bear         dark blue-brown, water weed and lily leaves on its back, faintly glowing eyes

Detailed check pictures:  tools/blender/blend.sh tools/blender/plains_beasts.py look=/dir [only=mist_horse]
Game versions with rigs:  tools/blender/blend.sh tools/blender/plains_beasts.py [only=mist_horse,mere_wolf]
Rigs and clips only:      tools/blender/blend.sh tools/blender/plains_beasts.py rig [only=...]
  -> assets/source_models/creatures/<id>.gltf + textures (creatures_game.py bakes, creatures_rig.py moves them)
"""
import math
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import creatures as C  # noqa: E402
import creatures_game as G  # noqa: E402
import creatures_rig as R  # noqa: E402
import sculpt as S  # noqa: E402
from arms3d import crystal  # noqa: E402
from creatures import BONE0, BONE1, DARK, eye_mask, mat, mix  # noqa: E402
from elites import Skin, keep, part, recolour, relock, scar, shade, warp  # noqa: E402
from sculpt import Sdf, V, fbm, lerp, noise, nrm, rgb, rot, smoothstep as ss  # noqa: E402

C.MATS["hair"] = ("fur", 0.7, 0.0, 0.0, True)  # hair that may shine by itself (the unicorn)
C.MATS["weed"] = ("skin", 0.52, 0.0, 0.0, True)  # wet
C.MATS["glow_soft"] = ("none", 0.5, 0.0, 0.35, False)
ICE, ICE_L = rgb("#7fc4e6"), rgb("#dff4fb")
WEED0, WEED1 = rgb("#1b2b28"), rgb("#3f5f52")
MOSS0, MOSS1, MOSS2 = rgb("#26382c"), rgb("#3f5a42"), rgb("#5d7a5e")
PETAL, LILAC, BLUE = rgb("#dfe6e4"), rgb("#a79cc6"), rgb("#7d9fcb")


# ------------------------------------------------------------------ helpers

class Frame:
    """Places things on a head that looks along d: f(x, along the face, up from it)."""

    def __init__(self, o, d):
        self.o, self.d = V(*o), nrm(V(*d))
        self.u = nrm(np.cross(self.d, V(1, 0, 0)))
        self.u = self.u if self.u[2] > 0 else -self.u
        self.M = np.stack([V(1, 0, 0), self.d, self.u], 1)

    def __call__(self, x, a, u):
        return self.o + V(x, 0, 0) + self.d * a + self.u * u

    def loc(self, P):
        """x, along, up of points."""
        q = P - self.o
        return np.stack([q[..., 0], q @ self.d, q @ self.u], -1)


def cells(P, freq, seed=0):
    """Distance to the nearest of scattered points (in cells) and a random number of that point."""
    q = P * freq + 50
    i = np.floor(q).astype(int)
    best, who = np.full(P.shape[:-1], 9.0, np.float32), np.zeros(P.shape[:-1], np.float32)
    for o in np.ndindex(3, 3, 3):
        c = i + np.array(o) - 1
        h = (c[..., 0] * 73856093 ^ c[..., 1] * 19349663 ^ c[..., 2] * 83492791 ^ (seed * 7919)) & 0x7FFFFFFF
        r = np.stack([((h * m) % 1009) / 1009.0 for m in (17, 31, 47)], -1)
        d = np.linalg.norm(q - c - 0.15 - 0.7 * r, axis=-1)
        near = d < best
        best, who = np.where(near, d, best), np.where(near, ((h * 61) % 997) / 997.0, who)
    return best, who


def tresses(name, m, roots, dirs, bends, L, W, face, c0, c1, rng, sdf=None, stations=5, uv=6.0, thick=0.22, soft=0.6, gap=0.008, strand=True, vary=0.22, wave_=0.0, hug=0.0, path=None, norm=None):
    """Long free locks (manes, tails, weed) in the layout of sculpt.fur(). Path = root + dir * L * s + bend * L * s^2; with sdf they
    lie on the body (or path of drape() is followed; norm: the light falls on them as on one mass) instead of running through it (hug 0..1: and do not stand off it). strand: the game version keeps their curve (light_strands)."""
    n = len(roots)
    B = lambda a: np.broadcast_to(np.asarray(a, np.float32), (n, 3))  # noqa: E731
    P, D, K, Fa = np.asarray(roots, np.float32), nrm(B(dirs)), B(bends), nrm(B(face))
    L, W = np.broadcast_to(L, n) * rng.uniform(1 - vary, 1 + vary * 0.8, n), np.broadcast_to(W, n) * rng.uniform(1 - vary, 1 + vary, n)
    br, hue = rng.uniform(0.84, 1.16, n)[:, None], 1 + rng.normal(0, 0.02, (n, 3))
    ph = rng.uniform(0, 6.3, n)
    c0, c1 = B(c0), B(c1)
    Vt, Nt, Ct, Uv = [], [], [], []
    for si in range(stations):
        s = si / (stations - 1)
        q = P + (D * s + K * s * s) * L[:, None]
        if sdf is not None:
            for _ in range(2):
                d = sdf.eval(q)
                far = gap * (1 + 2 * s) - d
                q = q + sdf.normal(q, 0.01) * np.where(far > 0, np.minimum(far, 0.3), np.maximum(far, -0.4) * hug * min(1, s * 1.6))[:, None]
        t = nrm(D + 2 * K * s)
        if path is not None:
            q, t = path[:, si].copy(), nrm(path[:, min(si + 1, stations - 1)] - path[:, max(si - 1, 0)])
        sd = nrm(np.cross(Fa, t))
        nn = nrm(np.cross(t, sd))
        if wave_:
            q = q + sd * (np.sin(ph + s * 5.5) * wave_ * L * s)[:, None]
        prof = 0.6 + 0.4 * s / 0.4 if s < 0.4 else max(1 - ((s - 0.4) / 0.6) ** 1.8, 0.02)
        for off in (-1, 0, 1):
            Vt.append(q + sd * (W * 0.5 * prof * off)[:, None] - nn * (W * thick * (1 - 0.7 * s) * (0.8 if off else 0))[:, None])
            Nt.append(nrm(nn * soft + nrm(nn + sd * off * 0.9) * (1 - soft)) if norm is None else nrm(norm + nn * 0.2 + sd * off * 0.15))
            Ct.append(np.clip(lerp(c0, c1, s) * br * hue * (1 if off == 0 else 0.86), 0, 1))
            Uv.append(np.stack([(off * 0.5 + 0.5) * W * uv + br[:, 0] * 9, L * s * uv + br[:, 0] * 5], 1))
    Vt, Nt, Ct, Uv = (np.stack(a, 1).reshape(n * stations * 3, -1) for a in (Vt, Nt, Ct, Uv))
    f = np.array([(si * 3 + j, si * 3 + j + 3, si * 3 + j + 4, si * 3 + j + 1) for si in range(stations - 1) for j in (0, 1)])
    f = (f[None] + (np.arange(n) * stations * 3)[:, None, None]).reshape(-1, 4)
    o = S.to_object(name, Vt, f, m, Ct, Uv, normals=Nt)
    o["stations"] = stations
    if strand:
        o["strand"] = 1
    return o


def drape(sdf, roots, dirs, L, st, rng, gap, group, pull=0.12, sub=3):
    """Paths of wet strands that run down over the body from their roots and hang where it ends; those of a group stick together."""
    p, d = np.asarray(roots, np.float32).copy(), nrm(np.asarray(dirs, np.float32))
    out, down, n = [p.copy()], V(0, 0, -1), len(p)
    step, count = (np.asarray(L) / ((st - 1) * sub))[:, None], np.maximum(np.bincount(group), 1)
    for _ in range(st - 1):
        lean = rng.normal(0, 0.3, (n, 3)) * V(0.3, 1, 0)
        for _ in range(sub):
            N = sdf.normal(p, 0.01)
            d = nrm(d * 0.5 + (down - N * (N @ down)[:, None]) * 0.6 + down * 0.15 + lean * 0.35)
            p = p + d * step
            N, far = sdf.normal(p, 0.01), gap - sdf.eval(p)
            p = p + N * np.where(far > 0, far, np.where(N[:, 2] > -0.4, np.maximum(far, -0.06), 0))[:, None]
            for a in (0, 1):
                p[:, a] += (np.bincount(group, p[:, a])[group] / count[group] - p[:, a]) * pull
        out.append(p.copy())
    return np.stack(out, 1)


def gaze(items, lids=True):
    """Eyes with a pupil, a dim iris and heavy lids: (centre, look direction, radius, iris colour)."""
    Vt, Fc, Ct, lid, seg = [], [], [], [], 14
    black = rgb("#07090b")
    for c, d, r, col in items:
        c, d = V(*c), nrm(V(*d))
        s = nrm(np.cross(d, V(0, 0, 1)))
        u = np.cross(s, d)
        b = len(Vt)
        for a, k in ((3, black), (13, black), (17, col * 0.8), (30, col), (60, col), (70, col * 0.4), (78, black), (90, black), (135, black), (178, black)):
            a = math.radians(a)
            for i in range(seg):
                q = math.tau * i / seg
                Vt.append(c + r * (d * math.cos(a) + (s * math.cos(q) + u * math.sin(q)) * math.sin(a)))
                Ct.append(k)
        for j in range(8):
            Fc += [(b + j * seg + i, b + j * seg + (i + 1) % seg, b + (j + 1) * seg + (i + 1) % seg, b + (j + 1) * seg + i) for i in range(seg)]  # faces look outwards: a game draws only the front
        fwd = 1 if s[1] < 0 else -1  # towards the nose
        for h, thick in ((0.7, 0.32), (-0.8, 0.22)):
            ps = [c + r * 1.04 * nrm(d * 0.8 + s * math.sin(t) * 1.15 + u * (h * math.cos(t) + 0.05 - 0.28 * fwd * math.sin(t) * (h > 0))) for t in np.linspace(-1.35, 1.35, 7)]
            lid.append((ps, [r * thick * k for k in (0.3, 0.75, 1, 1, 1, 0.75, 0.3)], rgb("#15151a"), rgb("#15151a")))
    Vt = np.array(Vt, np.float32)
    e = S.to_object("eyes", Vt, np.array(Fc), mat("glow"), np.array(Ct, np.float32), Vt[:, :2])
    return [e] + ([S.spikes("lids", lid, mat("skin"), 6, 1)] if lids else [])


def sleek(ob, uv, H=None, lo=0.0, near=None, ears=9.0, mid=-0.01, wide=0.07, slant=None):
    """Hair strokes without patches: round the head they run from the nose backwards (a cylinder about its axis, whole number of
    pictures round it), up the ears, and obliquely where slant(centres) is True (neck into body)."""
    me = ob.data
    n, nl = len(me.polygons), len(me.loops)
    P, get = S.verts(ob), lambda col, k, m, t=np.float32: (lambda a: (col.foreach_get(k, a), a)[1])(np.empty(m, t))
    li, tot = get(me.loops, "vertex_index", nl, np.int32), get(me.polygons, "loop_total", n, np.int32)
    cen, nor = get(me.polygons, "center", n * 3).reshape(-1, 3), get(me.polygons, "normal", n * 3).reshape(-1, 3)
    fi, layer = np.repeat(np.arange(n), tot), me.uv_layers["UVMap"].data
    U, p = get(layer, "uv", nl * 2).reshape(-1, 2), P[li]
    if slant is not None:
        m = (slant(cen) & (np.abs(nor[:, 0]) > 0.45))[fi]
        U[m] = np.stack([p[m] @ V(0, 0.83, 0.55), p[m] @ V(0, 0.55, -0.83)], 1) * uv
    if H is not None:
        f, g = H.loc(cen), H.loc(p)
        hd = (f[:, 1] > lo) & near(cen)
        ang = lambda q: np.arctan2(q[:, 0], q[:, 2] - mid)  # noqa: E731
        a0 = ang(f)
        d = ang(g) - a0[fi]
        d = (d + math.pi) % math.tau - math.pi
        turns = max(1, round(math.tau * wide * uv))
        m = hd[fi]
        U[m] = np.stack([(a0[fi] + d) / math.tau * turns, -g[:, 1] * uv], 1)[m]
        m = (hd & (f[:, 2] > ears))[fi]
        U[m] = np.stack([g[:, 0] + g[:, 1], g[:, 2]], 1)[m] * uv
    layer.foreach_set("uv", U.astype(np.float32).ravel())


def light_strands(ob):
    """A long lock for the game: two edges at every station and one tip, so that it still bends."""
    st, me = ob["stations"], ob.data
    P = S.verts(ob).reshape(-1, st, 3, 3)
    n = len(P)
    col = np.empty(n * st * 3 * 4, np.float32)
    me.color_attributes["Color"].data.foreach_get("color", col)
    col = col.reshape(n, st, 3, 4)[..., :3]
    li = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", li)
    uv = np.empty(len(li) * 2, np.float32)
    me.uv_layers["UVMap"].data.foreach_get("uv", uv)
    nr = np.empty(len(li) * 3, np.float32)
    me.corner_normals.foreach_get("vector", nr)
    U, N = np.zeros((n * st * 3, 2), np.float32), np.zeros((n * st * 3, 3), np.float32)
    U[li], N[li] = uv.reshape(-1, 2), nr.reshape(-1, 3)
    pick = lambda X: np.concatenate([X[:, :-1][:, :, [0, 2]].reshape(n, 2 * (st - 1), -1), X[:, -1:, 1]], 1)  # noqa: E731
    lift = (P[:, :, 1:2] - (P[:, :, :1] + P[:, :, 2:]) / 2) * 0.6
    F = []
    for i in range(st - 2):
        a = i * 2
        F += [(a, a + 2, a + 3), (a, a + 3, a + 1)]
    a = (st - 2) * 2
    F.append((a, a + 2, a + 1))
    F = (np.array(F)[None] + (np.arange(n) * (2 * st - 1))[:, None, None]).reshape(-1, 3)
    return S.to_object(ob.name + "_lo", pick(P + lift).reshape(-1, 3), F, me.materials[0], pick(col).reshape(-1, 3), pick(U.reshape(n, st, 3, 2)).reshape(-1, 2),
                       normals=nrm(pick(N.reshape(n, st, 3, 3)).reshape(-1, 3)))


_locks = G.light_locks
G.light_locks = lambda ob: light_strands(ob) if "strand" in ob else _locks(ob)


def shine(m, colour, strength):
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = (*colour, 1)
    b.inputs["Emission Strength"].default_value = strength
    return m


def blossoms(name, spots, rng, n=5):
    """Small flowers of n petals: (centre, axis, radius, colour)."""
    rt, dr, ln, fc, c0, c1 = [], [], [], [], [], []
    for p, ax, r, col in spots:
        ax = nrm(V(*ax))
        x = nrm(np.cross(ax, V(0.3, 1, 0.2)))
        y = np.cross(ax, x)
        a0 = rng.uniform(0, 6.3)
        for i in range(n):
            a = a0 + math.tau * i / n
            o = x * math.cos(a) + y * math.sin(a)
            rt.append(V(*p) + o * r * 0.08)
            dr.append(o + ax * 0.35)
            ln.append(r)
            fc.append(ax + o * -0.2)
            c0.append(np.asarray(col) * 0.62)
            c1.append(np.clip(np.asarray(col) * 1.1, 0, 1))
    ln = np.array(ln)
    return tresses(name, mat("leaf"), rt, np.array(dr), V(0, 0, 0), ln, ln * 0.95, np.array(fc), np.array(c0), np.array(c1), rng, stations=3, strand=False, vary=0.1, soft=0.9, thick=0.1)


def one_hoof(s, x, y, size, col):
    """A horse's hoof: a leaning cone, cut flat, with an edge at the crown."""
    top = size * 1.2

    def f(P):
        q = np.clip(P[..., 2] / top, 0, 1)
        d = np.sqrt((P[..., 0] - x) ** 2 + ((P[..., 1] - y + size * (0.32 - 0.42 * q)) / 1.12) ** 2)
        return np.maximum(np.maximum(d - size * (1.12 - 0.36 * q), P[..., 2] - top), -P[..., 2]) * 0.85
    s.fn(f, (x - size * 1.2, y - size * 1.7, 0), (x + size * 1.2, y + size * 1.3, top), k=size * 0.08, col=col)


def teeth(H, rows):
    """rows: (x, along, up, length, direction), mirrored."""
    out = []
    for x, a, u, l, up in rows:
        for sx in (-1, 1):
            p = H(sx * x, a, u)
            out.append(([p, p + H.u * up * l * 0.6 + H.d * l * 0.08, p + H.u * up * l - H.d * l * 0.06], [l * 0.19, l * 0.14, 0.0006], BONE1, BONE1 * 1.1))
    return out


def moss(name, spots, rng, length, extra=None, tris=1500):
    """Cushions of moss lying on the body, with short grass: spots of (point, normal, radius)."""
    from mathutils import Vector
    ms = Sdf()
    for p, n, r in spots:
        ms.ell(p, (r, r, r * 0.34), np.array(Vector(n).to_track_quat("Z", "Y").to_matrix(), np.float32), k=r * 0.6, col=MOSS0)
    ms.disp(lambda P: (fbm(P, 22, 3) - 0.5) * 0.03)
    mo = S.body(name, ms, mat("cloth"), 0.018, tris * 2, lambda P, N, c: mix(c, MOSS1, ss(0.4, 0.65, fbm(P, 9, 3))) * (0.45 + 0.75 * fbm(P, 20, 3))[:, None], uv=4)
    return [mo, S.fur(name + "_grass", mo, ms, mat("leaf"), lambda P, N: V(0.15, 0.2, 1) + N * 0.8, lambda P, N: (np.where(N[:, 2] > 0.0, length * (0.6 + 0.9 * noise(P, 7)), 0), length * 0.24), rng,
                      tries=16000, spacing=0.95, lift=0.6, tip=1.5, root=0.5, stations=3, pal=[MOSS0, MOSS1, MOSS2, rgb("#3c5f57"), MOSS1 * 0.8])]


# ------------------------------------------------------------------ deer

DEER_H = Frame((0, -0.7, 1.7), (0, -0.84, -0.54))


def mere_deer():
    rng = np.random.default_rng(301)
    back, side, pale, dark = rgb("#48433d"), rgb("#7a7164"), rgb("#b5b0a2"), rgb("#2f2f33")
    s, H = Sdf(), DEER_H
    # Trunk: deep narrow chest, tucked belly, round croup.
    s.ell((0, -0.27, 1.0), (0.132, 0.27, 0.205), rot(x=-6), k=0.08, col=side)
    s.chain([(0, -0.12, 1.02), (0, 0.16, 1.035), (0, 0.42, 1.05)], [0.152, 0.13, 0.134], k=0.08, col=side)
    s.ell((0, -0.29, 1.165), (0.048, 0.19, 0.075), k=0.08, col=side)
    s.ell((0.072, 0.43, 0.98), (0.074, 0.165, 0.19), rot(x=10), k=0.06, col=side, sym=True)
    s.ell((0, 0.49, 1.1), (0.085, 0.12, 0.08), k=0.07, col=side)
    s.ell((0, -0.47, 1.06), (0.07, 0.08, 0.12), k=0.08, col=side)
    # Neck: thick at the base, thin and upright at the throat.
    s.chain([(0, -0.38, 1.1), (0, -0.53, 1.29), (0, -0.62, 1.49), (0, -0.665, 1.66)], [0.142, 0.103, 0.074, 0.056], k=0.06, col=side, squash=((1, 0, 0), 0.82))
    # Head: fine and long.
    s.ell(H(0, 0.0, 0.0), (0.052, 0.078, 0.056), H.M, k=0.03, col=side)
    s.ell(H(0.028, 0.03, -0.03), (0.026, 0.066, 0.034), H.M, k=0.028, col=side, sym=True)
    s.cone(H(0, 0.05, 0.002), H(0, 0.198, -0.004), 0.042, 0.025, k=0.03, col=side)
    s.cone(H(0, 0.05, -0.034), H(0, 0.182, -0.026), 0.029, 0.018, k=0.015, col=pale)
    s.ell(H(0, 0.212, 0.0), (0.024, 0.017, 0.019), H.M, k=0.01, col=DARK)
    s.ell(H(0.0125, 0.224, 0.003), (0.0055, 0.006, 0.0045), H.M, k=0.003, mode="-", sym=True)
    s.box(H(0, 0.2, -0.0215), (0.04, 0.045, 0.0015), H.M, k=0.003, round=0.0005, mode="-")
    s.cone(H(0.026, 0.02, 0.04), H(0.047, 0.07, 0.027), 0.01, 0.009, k=0.018, col=side, sym=True)
    eye = V(0.0475, 0.05, 0.008)
    s.ell(H(*eye), (0.013, 0.021, 0.014), H.M, k=0.008, mode="-", sym=True)
    for pts, rr, mode, k in ((((0.036, -0.035, 0.035), (0.088, -0.062, 0.08), (0.158, -0.082, 0.122)), (0.017, 0.037, 0.004), "+", 0.012),
                             (((0.056, -0.034, 0.055), (0.096, -0.05, 0.088), (0.147, -0.07, 0.118)), (0.006, 0.024, 0.002), "-", 0.005)):
        s.chain([tuple(H(*p)) for p in pts], list(rr), k=k, col=side if mode == "+" else None, sym=True, mode=mode, squash=((0.1, -0.85, 0.5), 0.35))
    # Legs: dry, with clear joints.
    hf = rgb("#1b1d21")
    for sx, fy, hy in ((1, -0.06, 0.06), (-1, 0.05, -0.07)):
        x = sx * 0.085
        s.ell((x, -0.34, 0.95), (0.045, 0.095, 0.17), rot(x=-14), k=0.06, col=side)
        s.chain([(x, -0.33, 0.86), (x, -0.32 + fy * 0.5, 0.69), (x, -0.335 + fy, 0.5)], [0.068, 0.043, 0.029], k=0.03, col=side)
        s.ell((x, -0.342 + fy, 0.485), (0.0265, 0.029, 0.038), k=0.018, col=side)
        s.chain([(x, -0.335 + fy, 0.46), (x, -0.33 + fy, 0.3), (x, -0.33 + fy, 0.155)], [0.0245, 0.0185, 0.0215], k=0.012, col=side)
        s.ell((x, -0.325 + fy, 0.14), (0.022, 0.026, 0.025), k=0.012, col=side)
        s.cone((x, -0.335 + fy, 0.13), (x, -0.362 + fy, 0.062), 0.0195, 0.022, k=0.012, col=side)
        C.hoof(s, x, -0.375 + fy, 0.036, hf)
        s.chain([(x, 0.42, 0.93), (x * 1.08, 0.345 + hy * 0.4, 0.75), (x, 0.52 + hy, 0.545)], [0.125, 0.072, 0.031], k=0.035, col=side)
        s.cone((x, 0.565 + hy, 0.56), (x, 0.545 + hy, 0.49), 0.0155, 0.022, k=0.02, col=side)
        s.chain([(x, 0.54 + hy, 0.5), (x, 0.525 + hy, 0.32), (x, 0.515 + hy, 0.155)], [0.0295, 0.0215, 0.0225], k=0.014, col=side)
        s.ell((x, 0.52 + hy, 0.14), (0.0225, 0.027, 0.026), k=0.012, col=side)
        s.cone((x, 0.51 + hy, 0.13), (x, 0.485 + hy, 0.062), 0.0195, 0.022, k=0.012, col=side)
        C.hoof(s, x, 0.475 + hy, 0.035, hf)
    s.chain([(0, 0.575, 1.11), (0, 0.65, 1.07), (0, 0.675, 0.99)], [0.024, 0.027, 0.009], k=0.02, col=pale)
    s.disp(lambda P: (fbm(P, 16, 3) - 0.5) * 0.005)

    def paint(P, N, C_):
        n, y, z = fbm(P, 8, 3), P[:, 1], P[:, 2]
        f = H.loc(P)
        hd = (y < -0.62) & (z > 1.5) & (f[:, 1] > -0.09)
        C_ = mix(C_, back, ss(1.06, 1.18, z + (n - 0.5) * 0.12) * (y > -0.4) * 0.85)
        C_ = mix(C_, back, ss(0.0, 0.5, N[:, 1]) * (y < -0.3) * (z > 1.15) * ~hd * 0.6)
        C_ = mix(C_, pale, ss(-0.2, -0.75, N[:, 2]) * (z > 0.75) * (z < 1.2) * 0.9)
        C_ = mix(C_, pale, ss(-0.2, -0.8, N[:, 1]) * (y < -0.4) * (z > 1.05) * ~hd * 0.75)
        C_ = mix(C_, pale, ss(0.52, 0.58, y + (n - 0.5) * 0.04) * (z > 0.8) * (np.abs(P[:, 0]) < 0.1) * 0.9)
        d, w = cells(P * V(1, 0.9, 1.1), 19, 4)  # dapples in loose rows
        on = ss(0.33, 0.24, d + 0.12 * w) * ss(-0.3, -0.12, y) * ss(0.56, 0.46, y) * ss(0.95, 1.0, z) * ss(0.35, 0.65, np.abs(N[:, 0]) + 0.35 * N[:, 2])
        C_ = mix(C_, rgb("#c4c6c0"), on * 0.8)
        C_ = mix(C_, dark, ss(0.7, 0.36, z + (n - 0.5) * 0.1) * 0.78)
        C_ = np.where((z < 0.045)[:, None], hf, C_)
        C_ = mix(C_, pale, hd * ss(-0.018, -0.04, f[:, 2]) * ss(-0.03, 0.04, f[:, 1]) * 0.7)
        C_ = mix(C_, back, hd * ss(0.02, 0.0, np.abs(f[:, 0])) * (f[:, 2] > 0.0) * 0.7)
        C_ = mix(C_, pale, hd * ss(0.172, 0.182, f[:, 1]) * ss(0.2, 0.193, f[:, 1]) * 0.7)
        C_ = mix(C_, DARK, hd * ss(0.196, 0.203, f[:, 1]) * (f[:, 2] > -0.02))
        C_ = mix(C_, pale, hd * eye_mask(f, eye, 0.023, 0.034) * 0.6)
        C_ = mix(C_, DARK, hd * eye_mask(f, eye, 0.0165, 0.024))
        return C_ * (0.82 + 0.36 * n)[:, None]
    ob = S.body("deer", s, mat("fur"), 0.009, 17000, paint, uv=4.5, along=lambda c: (c[:, 2] > 0.82) & (c[:, 2] < 1.22) & (c[:, 1] > -0.42))
    sleek(ob, 4.5, slant=lambda c: (c[:, 1] < -0.4) & (c[:, 2] > 0.95) & (c[:, 2] < 1.55))

    def region(P, N):
        y, z = P[:, 1], P[:, 2]
        f = H.loc(P)
        ruff = ss(1.6, 1.46, z) * ss(0.92, 1.04, z) * ss(-0.32, -0.42, y)
        front = ss(0.4, -0.5, N[:, 1])
        L = np.where((z > 0.9) & (y > -0.45) & (N[:, 2] > 0.8) & (z < 1.3), 0.05, 0)
        L = np.where(ruff > 0.15, 0.055 + 0.075 * ruff * front, L)
        L = np.where((y > 0.52) & (z > 0.9), 0.075, L)
        L = np.where((f[:, 1] > -0.05) & (z > 1.5), 0, L)
        return L, 0.024 + 0.014 * ruff

    def flow(P, N):
        d = C.backflow(0.3)(P, N)
        d[(P[:, 1] < -0.36) & (P[:, 2] > 0.95)] = (0, 0.3, -1)
        d[P[:, 1] > 0.5] = (0, 0.4, -1)
        return d
    fr = S.fur("coat", ob, s, mat("fur"), flow, region, rng, tries=16000, split=2, stations=4, spacing=0.52, lift=0.1, uv=6, tip=1.35, root=0.78, curl=0.18)
    # Antlers: slender open lyre, silvered; moss and blossoms live on them.
    antl, c0, c1, tips, limbs = [], rgb("#4a4a47"), rgb("#b9b9ae"), [], []
    for sx in (-1, 1):
        b = H(sx * 0.024, -0.02, 0.048)
        beam = [b, b + V(sx * 0.07, 0.08, 0.1), b + V(sx * 0.2, 0.16, 0.26), b + V(sx * 0.29, 0.11, 0.46), b + V(sx * 0.24, 0.0, 0.64)]
        antl.append((beam, [0.0185, 0.016, 0.0145, 0.0105, 0.0015], c0, c1))
        sp = S.spline(beam, 12)
        limbs.append(sp[14:44])
        for at, d, l in ((0.1, (0.12, -1, 0.5), 0.16), (0.36, (0.2, -1, 0.6), 0.17), (0.6, (0.7, -0.7, 0.8), 0.2), (0.7, (0.45, 0.7, 0.9), 0.17), (0.84, (-0.35, 0.35, 1), 0.13)):
            p = sp[int(at * (len(sp) - 1))]
            dd = nrm(V(d[0] * sx, d[1], d[2]))
            q = [p, p + dd * l * 0.55, p + dd * l * 0.92 + V(0, 0, l * 0.32)]
            antl.append((q, [0.0115, 0.009, 0.001], lerp(c0, c1, at * 0.6), c1))
            limbs.append(S.spline(q, 5)[:9])
            tips.append(q[1])
    rt, dr, ln = [], [], []
    for li in limbs:
        big = len(li) > 20
        for _ in range(30 if big else 6):
            p = li[rng.integers(0, len(li))]
            rt.append(p + V(0, 0, 0.004))
            dr.append(V(rng.normal(0.08, 0.18), rng.normal(0, 0.18), -1))
            ln.append(rng.uniform(0.08, 0.24) if big else rng.uniform(0.05, 0.13))
    dr = np.array(dr)
    weed = tresses("water_moss", mat("leaf"), rt, dr, V(0.12, 0.02, -0.1), np.array(ln), 0.012, rng.normal(0, 1, (len(rt), 3)) * V(1, 1, 0) + V(0, 0, 0.01), WEED0 * 1.4, WEED1 * 1.15, rng, stations=4, wave_=0.05)
    fl = []
    for li in limbs:
        for _ in range(3 if len(li) > 20 else 1):
            p = li[rng.integers(0, len(li))]
            a = V(rng.normal(0, 0.6), rng.normal(-0.3, 0.6), 0.8)
            fl.append((p + nrm(a) * 0.012, a, rng.uniform(0.02, 0.029), PETAL))
    hearts = S.eyes("hearts", [(p + nrm(V(*a)) * 0.004, 0.0052, ICE_L) for p, a, _, _ in fl], mat("glow_soft"), seg=6)
    return [ob, fr, S.spikes("antlers", antl, mat("bone"), 7, 4), weed, blossoms("blossoms", fl, rng), hearts,
            S.eyes("eyes", [(H(sx * 0.0425, 0.05, 0.008), 0.0152, rgb("#12100f")) for sx in (-1, 1)], mat("wet"))]


def pad(s, x, y, size, col):
    """A flat sole under a paw of creatures.paw(), so that it stands and does not rock."""
    s.ell((x, y - size * 0.1, size * 0.2), (size * 0.8, size * 1.12, size * 0.24), k=size * 0.16, col=col)
    s.box((x, y, -0.05), (size * 2, size * 2.6, 0.05), k=0.002, round=0.001, mode="-")


# ------------------------------------------------------------------ hare (built small, then scaled)

HARE_K = 1.3


def reed_hare():
    rng = np.random.default_rng(311)
    back, side, pale, dark = rgb("#443f3a"), rgb("#776d60"), rgb("#bdb8ab"), rgb("#201f22")
    s = Sdf()
    s.ell((0, 0.1, 0.15), (0.074, 0.135, 0.115), rot(x=-14), k=0.05, col=side)
    s.ell((0, -0.055, 0.168), (0.055, 0.088, 0.08), k=0.05, col=side)
    s.ell((0.055, 0.105, 0.108), (0.036, 0.09, 0.09), rot(x=-18), k=0.025, col=side, sym=True)
    s.ell((0.058, 0.02, 0.016), (0.0185, 0.082, 0.0165), k=0.014, col=pale, sym=True)
    s.cone((0.058, 0.13, 0.045), (0.058, 0.09, 0.02), 0.022, 0.018, k=0.02, col=side, sym=True)
    s.chain([(0, -0.09, 0.2), (0, -0.13, 0.25), (0, -0.155, 0.285)], [0.054, 0.042, 0.034], k=0.03, col=side)
    H = Frame((0, -0.175, 0.31), (0, -0.92, -0.38))
    s.ell(H(0, 0, 0), (0.035, 0.05, 0.038), H.M, k=0.018, col=side)
    s.ell(H(0.018, 0.02, -0.016), (0.02, 0.03, 0.022), H.M, k=0.014, col=side, sym=True)
    s.cone(H(0, 0.03, -0.002), H(0, 0.07, -0.008), 0.024, 0.0165, k=0.016, col=side)
    s.ell(H(0.009, 0.077, -0.013), (0.0115, 0.0125, 0.01), H.M, k=0.006, col=pale, sym=True)
    s.ell(H(0, 0.088, -0.003), (0.007, 0.0045, 0.0045), H.M, k=0.003, col=rgb("#5a4a4a"))
    eye = V(0.032, 0.022, 0.009)
    s.ell(H(*eye), (0.009, 0.0125, 0.0105), H.M, k=0.005, mode="-", sym=True)
    ear = [(0.014, -0.022, 0.028), (0.026, -0.05, 0.095), (0.036, -0.088, 0.165), (0.043, -0.128, 0.228)]
    s.chain([tuple(H(*p)) for p in ear], [0.0115, 0.0215, 0.02, 0.0035], k=0.008, col=side, sym=True, squash=((0.35, -0.75, -0.3), 0.38))
    s.chain([tuple(H(p[0] + 0.004, p[1] + 0.011, p[2] + (0.004 if i < 2 else -0.004))) for i, p in enumerate(ear[:3])], [0.004, 0.0135, 0.005], k=0.004, sym=True, mode="-", squash=((0.35, -0.75, -0.3), 0.5))
    for sx in (-1, 1):
        y = 0.014 * sx
        s.chain([(sx * 0.031, -0.09, 0.145), (sx * 0.032, -0.1 + y * 0.5, 0.085), (sx * 0.03, -0.115 + y, 0.028)], [0.027, 0.0165, 0.0125], k=0.012, col=side)
        s.ell((sx * 0.03, -0.13 + y, 0.013), (0.014, 0.025, 0.013), k=0.01, col=pale)
    s.ell((0, 0.235, 0.135), (0.026, 0.028, 0.034), k=0.012, col=pale)
    s.disp(lambda P: (fbm(P, 60, 3) - 0.5) * 0.0035)
    s.box((0, 0, -0.05), (0.5, 0.5, 0.05), mode="-", k=0.003, round=0.001)

    def paint(P, N, C_):
        n, y, z = fbm(P, 28, 3), P[:, 1], P[:, 2]
        f = H.loc(P)
        hd = (f[:, 1] > -0.03) & (z > 0.25)
        C_ = mix(C_, back, ss(0.15, 0.25, z + (n - 0.5) * 0.08) * (y > -0.1) * 0.75)
        C_ = mix(C_, pale, ss(-0.1, -0.8, N[:, 2]) * ~hd * 0.8)
        C_ = mix(C_, pale, ss(0.05, -0.6, N[:, 1]) * (y < -0.08) * (z < 0.26) * (z > 0.13) * 0.85)
        C_ = mix(C_, pale, ss(0.055, 0.03, z + (n - 0.5) * 0.015) * ((np.abs(P[:, 0]) > 0.012)))
        earz = f[:, 2] > 0.055
        C_ = mix(C_, back, earz * 0.5)
        C_ = mix(C_, rgb("#8d8088"), earz * ss(-0.1, -0.5, N[:, 1]) * 0.5)
        C_ = mix(C_, dark, ss(0.18, 0.2, f[:, 2] + (n - 0.5) * 0.02))
        C_ = mix(C_, back, hd * ss(0.016, 0.0, np.abs(f[:, 0])) * (f[:, 2] > 0.008) * ~earz * 0.6)
        C_ = mix(C_, pale, hd * ss(-0.01, -0.024, f[:, 2]) * 0.7)
        C_ = mix(C_, pale, hd * eye_mask(f, eye, 0.0145, 0.021) * 0.85)
        C_ = mix(C_, DARK, hd * eye_mask(f, eye, 0.0095, 0.0135))
        return C_ * (0.82 + 0.36 * n)[:, None]
    ob = S.body("hare", s, mat("fur"), 0.0042, 10000, paint, uv=9, along=lambda c: (c[:, 2] > 0.06) & (c[:, 2] < 0.27))

    def region(P, N):
        y, z = P[:, 1], P[:, 2]
        f = H.loc(P)
        hd = (f[:, 1] > -0.012) & (z > 0.26)
        L = np.full(len(P), 0.038, np.float32)
        L = np.where(hd, np.where((np.abs(f[:, 0]) > 0.026) & (f[:, 2] < -0.004) & (f[:, 1] < 0.03), 0.022, 0), L)
        ru = ss(-0.045, -0.085, y) * ss(0.165, 0.2, z) * ~hd  # the ruff: thick soft collar, longest under the chin
        L = L + 0.034 * ru * (0.75 + 0.5 * ss(0.2, -0.6, N[:, 1]))
        L = np.where((z < 0.045) | (f[:, 2] > 0.034), 0, L)
        return L, np.where(y > 0.215, 0.013, 0.0145 + 0.0035 * ru)

    def flow(P, N):
        d = C.backflow(0.45)(P, N)
        d[P[:, 1] < -0.07] = (0, 0.3, -1)
        t = P[:, 1] > 0.215
        d[t] = P[t] - V(0, 0.2, 0.1)
        return d
    sleek(ob, 9, H, -0.02, lambda c: c[:, 2] > 0.27, 0.045, 0, 0.032)
    fr = S.fur("coat", ob, s, mat("fur"), flow, region, rng, tries=20000, split=2, stations=4, spacing=0.47, lift=0.16, uv=14, tip=1.4, root=0.75, curl=0.18)
    recolour(fr, lambda P, c: shade(c, rgb("#c6c2b6"), ss(-0.05, -0.085, P[:, 1]) * ss(0.16, 0.19, P[:, 2]) * ss(0.3, 0.26, P[:, 2]) * 0.8))
    whisk = []
    for sx in (-1, 1):
        for i in range(3):
            a = H(sx * 0.018, 0.074, -0.01 - i * 0.003)
            whisk.append(([a, a + V(sx * 0.03, -0.002, 0.004 - 0.004 * i), a + V(sx * 0.058, 0.008, -0.004 - 0.006 * i)], [0.0007, 0.0005, 0.0003], pale, pale))
    parts = [ob, fr, S.spikes("whiskers", whisk, mat("bone"), 4, 2), S.eyes("eyes", [(H(sx * 0.0285, 0.022, 0.009), 0.0108, rgb("#141012")) for sx in (-1, 1)], mat("wet"))]
    warp(parts, lambda P: P * HARE_K)
    return parts


# ------------------------------------------------------------------ horse and unicorn

HORSE_H = Frame((0, -0.99, 1.83), (0, -0.66, -0.75))


def horse(uni=False):
    rng = np.random.default_rng(321)
    if uni:
        back, side, pale, dark, hoof_c = rgb("#7e868f"), rgb("#a0a6ab"), rgb("#ced2d3"), rgb("#6a727b"), rgb("#7f9cad")
    else:
        back, side, pale, dark, hoof_c = rgb("#43444a"), rgb("#6b6a68"), rgb("#98958b"), rgb("#2b2b2f"), rgb("#171619")
    w = 0.94 if uni else 1.0  # finer bones
    s, H = Sdf(), HORSE_H
    # Trunk: deep girth, ribs that flow into the flank, a strong round croup.
    s.chain([(0, -0.42, 1.12), (0, -0.14, 1.085), (0, 0.18, 1.1), (0, 0.46, 1.17)], [0.262, 0.288 * w, (0.262 if not uni else 0.238), 0.225 * w], k=0.12, col=side, squash=((1, 0, 0), 0.88))
    s.ell((0, -0.3, 1.36), (0.07, 0.25, 0.14), k=0.15, col=side)
    s.chain([(0, -0.34, 1.35), (0, -0.08, 1.305), (0, 0.2, 1.295), (0, 0.46, 1.29)], [0.11, 0.115, 0.115, 0.12], k=0.13, col=side)  # one level line of the back
    s.ell((0.085, 0.5, 1.17), (0.13 * w, 0.25, 0.2), rot(x=-6), k=0.11, col=side, sym=True)
    s.ell((0, 0.5, 1.29), (0.1, 0.24, 0.085), rot(x=-8), k=0.14, col=side)
    s.ell((0.105, -0.47, 1.12), (0.1, 0.17, 0.25), rot(x=-26), k=0.1, col=side, sym=True)
    s.ell((0.06, -0.585, 1.12), (0.085, 0.08, 0.13), k=0.1, col=side, sym=True)
    # Neck: broad at the shoulder, arched crest, clean throat.
    arch = 0.025 if uni else 0.0
    s.chain([(0, -0.43, 1.24), (0, -0.65, 1.43), (0, -0.84, 1.63), (0, -0.95, 1.78)], [0.25, 0.188, 0.14 * w, 0.11 * w], k=0.08, col=side, squash=((1, 0, 0), 0.66))
    s.chain([(0, -0.28, 1.45), (0, -0.51, 1.64 + arch), (0, -0.74, 1.82 + arch), (0, -0.93, 1.9)], [0.06, 0.066, 0.058, 0.048], k=0.1, col=side)
    # Head.
    s.ell(H(0, 0.07, 0.0), (0.08, 0.135, 0.09), H.M, k=0.04, col=side)
    s.ell(H(0.036, 0.13, -0.088), (0.04, 0.115, 0.095), H.M, k=0.05, col=side, sym=True)
    s.cone(H(0, 0.12, 0.008), H(0, 0.45, -0.004), 0.078 * w, 0.057, k=0.045, col=side, squash=((1, 0, 0), 0.9))
    s.cone(H(0, 0.16, -0.09), H(0, 0.45, -0.07), 0.06, 0.047, k=0.035, col=side)
    s.cone(H(0.058, 0.17, -0.012), H(0.04, 0.34, -0.012), 0.015, 0.006, k=0.035, col=side, sym=True)
    s.ell(H(0, 0.49, -0.016), (0.056, 0.064, 0.064), H.M, k=0.035, col=side)
    s.ell(H(0, 0.497, -0.092), (0.043, 0.044, 0.034), H.M, k=0.014, col=side)
    s.ell(H(0.04, 0.51, 0.012), (0.027, 0.036, 0.031), H.M, k=0.018, col=side, sym=True)
    s.ell(H(0.06, 0.532, 0.01), (0.02, 0.025, 0.018), H.M @ rot(z=28), k=0.006, mode="-", sym=True)
    s.box(H(0, 0.52, -0.062), (0.075, 0.07, 0.0045), H.M @ rot(x=6), k=0.007, round=0.001, mode="-")
    s.cone(H(0.046, 0.12, 0.058), H(0.073, 0.175, 0.05), 0.014, 0.012, k=0.03, col=side, sym=True)
    eye = V(0.08, 0.175, 0.02)
    s.ell(H(*eye), (0.02, 0.031, 0.02), H.M, k=0.012, mode="-", sym=True)
    for (a, b, c), (r0, r1), mode, k in ((((0.042, 0.02, 0.06), (0.06, -0.03, 0.135), (0.052, -0.045, 0.225)), (0.024, 0.032), "+", 0.018),
                                         (((0.054, 0.014, 0.085), (0.07, -0.014, 0.135), (0.058, -0.034, 0.2)), (0.009, 0.019), "-", 0.006)):
        s.chain([tuple(H(*a)), tuple(H(*b)), tuple(H(*c))], [r0, r1, 0.004], k=k, col=side if mode == "+" else None, sym=True, mode=mode, squash=((0.35, -0.75, 0.3), 0.5))
    # Legs: muscle above, bone and sinew below.
    for sx, fy, hy in ((1, -0.07, 0.06), (-1, 0.06, -0.09)):
        x = sx * 0.14
        s.ell((x, -0.41, 0.96), (0.075, 0.135, 0.22), rot(x=-12), k=0.1, col=side)
        s.chain([(x, -0.41, 0.9), (x, -0.415 + fy * 0.5, 0.73), (x, -0.435 + fy, 0.55)], [0.115 * w, 0.082 * w, 0.056 * w], k=0.06, col=side)
        s.ell((x, -0.45 + fy, 0.51), (0.051 * w, 0.055 * w, 0.064), k=0.03, col=side)
        s.chain([(x, -0.44 + fy, 0.46), (x, -0.435 + fy, 0.32), (x, -0.435 + fy, 0.2)], [0.045 * w, 0.039 * w, 0.041 * w], k=0.02, col=side)
        s.ell((x, -0.43 + fy, 0.175), (0.044 * w, 0.051 * w, 0.046), k=0.02, col=side)
        s.cone((x, -0.44 + fy, 0.16), (x, -0.474 + fy, 0.09), 0.039 * w, 0.041 * w, k=0.02, col=side)
        one_hoof(s, x, -0.49 + fy, 0.067 * w, hoof_c)
        s.ell((x * 0.92, 0.5, 1.02), (0.1 * w, 0.2, 0.25), rot(x=16), k=0.1, col=side)
        s.chain([(x, 0.45, 0.95), (x * 1.06, 0.47 + hy * 0.5, 0.81), (x, 0.605 + hy, 0.62)], [0.145 * w, 0.108 * w, 0.068 * w], k=0.07, col=side)
        s.cone((x, 0.69 + hy, 0.645), (x, 0.655 + hy, 0.54), 0.024, 0.035, k=0.035, col=side)
        s.ell((x, 0.64 + hy, 0.575), (0.04 * w, 0.053, 0.072), k=0.035, col=side)
        s.chain([(x, 0.645 + hy, 0.54), (x, 0.625 + hy, 0.35), (x, 0.61 + hy, 0.2)], [0.05 * w, 0.042 * w, 0.043 * w], k=0.02, col=side)
        s.ell((x, 0.615 + hy, 0.175), (0.045 * w, 0.052 * w, 0.046), k=0.02, col=side)
        s.cone((x, 0.605 + hy, 0.16), (x, 0.571 + hy, 0.09), 0.039 * w, 0.041 * w, k=0.02, col=side)
        one_hoof(s, x, 0.555 + hy, 0.065 * w, hoof_c)
    dock = [(0, 0.67, 1.31), (0.0, 0.775, 1.27), (0.01, 0.84, 1.13), (0.02, 0.865, 0.96)]
    s.chain(dock, [0.045, 0.042, 0.034, 0.018], k=0.035, col=side)
    s.disp(lambda P: (fbm(P, 12, 3) - 0.5) * 0.006)
    # The hollow before the hip, a hint of ribs and the groove of the shoulder.
    s.disp(lambda P: 0.012 * np.exp(-(((P[..., 1] - 0.27) / 0.09) ** 2 + ((P[..., 2] - 1.17) / 0.11) ** 2)) * (np.abs(P[..., 0]) > 0.1))
    s.disp(lambda P: 0.011 * np.exp(-((P[..., 1] + 0.25 + 0.5 * (P[..., 2] - 1.15)) / 0.045) ** 2) * ss(0.95, 1.05, P[..., 2]) * ss(1.42, 1.3, P[..., 2]) * (np.abs(P[..., 0]) > 0.1))

    def paint(P, N, C_):
        n, x, y, z = fbm(P, 7, 3), np.abs(P[:, 0]), P[:, 1], P[:, 2]
        f = H.loc(P)
        head = (y < -0.9) & (f[:, 1] > -0.02)
        C_ = mix(C_, back, ss(1.2, 1.46, z + (n - 0.5) * 0.25) * (y > -0.85) * 0.6)
        C_ = mix(C_, pale, ss(-0.2, -0.85, N[:, 2]) * (z > 0.75) * (z < 1.2) * 0.7)
        C_ = mix(C_, pale, ss(1.12, 0.98, z + (n - 0.5) * 0.12) * (z > 0.8) * 0.3)
        d, q = cells(P + (n - 0.5)[:, None] * 0.03, 11, 5)
        if uni:
            C_ = mix(C_, pale, ss(0.55, 0.3, d + 0.06 * q) * ss(0.8, 1.0, z) * ss(-0.75, -0.55, y) * 0.6)
        else:
            C_ = mix(C_, pale, ss(0.5, 0.25, d + 0.1 * q) * ss(0.95, 1.05, z) * ss(1.42, 1.3, z) * ss(0.1, 0.3, y) * 0.28)
            C_ = mix(C_, dark, ss(0.026, 0.014, x) * (N[:, 2] > 0.3) * (y > -0.4) * (y < 0.7) * 0.85)  # the stripe down the back
            C_ = mix(C_, dark, ss(0.03, 0.012, np.abs(y + 0.3 + 0.12 * (1.4 - z))) * ss(1.2, 1.3, z) * (y > -0.45) * 0.4)  # and over the withers
            bars = ss(0.1, 0.45, np.sin(z * 70 + (n - 0.5) * 7 + y * 5)) * ss(0.86, 0.78, z) * ss(0.52, 0.6, z)
            C_ = mix(C_, dark, bars * 0.35)
        C_ = mix(C_, dark, ss(0.76, 0.46, z + (n - 0.5) * 0.14) * (0.85 if not uni else 0.45))
        C_ = mix(C_, dark, head * ss(0.3, 0.5, f[:, 1] + (n - 0.5) * 0.1) * (0.6 if not uni else 0.5))
        C_ = mix(C_, dark, (f[:, 2] > 0.17) * ss(0.17, 0.22, f[:, 2]) * (y < -0.8) * 0.8)
        C_ = mix(C_, DARK, eye_mask(f, eye, 0.021, 0.034) * (0.9 if not uni else 0.65))
        C_ = mix(C_, DARK, eye_mask(f, V(0.062, 0.533, 0.01), 0.017, 0.027) * 0.92)
        C_ = mix(C_, DARK, (np.abs(f[:, 2] + 0.062 - 0.1 * (f[:, 1] - 0.52)) < 0.0065) * ss(0.4, 0.44, f[:, 1]) * 0.8)
        crown = 0.067 * w * 1.2
        C_ = np.where((z < crown * 0.97)[:, None], hoof_c * (0.75 + 0.5 * noise(P * V(1, 1, 0.2), 60))[:, None], C_)
        if uni:  # light rises in the hooves
            C_ = mix(C_, ICE_L, ss(crown, 0.0, z) * 0.35)
        return C_ * (0.86 + 0.28 * n)[:, None]
    ob = S.body("horse", s, mat("fur"), 0.0105, 26000, paint, uv=4, along=lambda c: (c[:, 2] > 0.85) & (c[:, 1] > -0.6))
    sleek(ob, 4, slant=lambda c: (c[:, 1] < -0.45) & (c[:, 2] > 1.0) & (H.loc(c)[:, 1] < 0.0))
    parts = [ob]
    if uni:
        hm = shine(mat("hair"), ICE * 0.6 + ICE_L * 0.4, 0.2)
        h0, h1 = rgb("#7893a6"), rgb("#d9e4e8")
    else:
        hm = mat("fur")
        h0, h1 = rgb("#5e5d5a"), rgb("#b9b6aa")
    # Mane: hangs along the neck, most of it to the left (+X, downwind), a thinner sheet on the other side.
    crest = S.spline([(0, -1.0, 1.85), (0, -0.88, 1.81 + arch), (0, -0.7, 1.7 + arch), (0, -0.5, 1.55 + arch), (0, -0.31, 1.42)], 24)
    tan = nrm(np.gradient(crest, axis=0))
    up = nrm(np.cross(tan, V(1, 0, 0)))
    up = up * np.sign(up[:, 2:])
    rt, dr, bn, ln, c_ = [], [], [], [], []
    for k in range(330 if not uni else 360):
        i = rng.integers(0, len(crest))
        t = i / (len(crest) - 1)
        sx = 1 if rng.random() < 0.68 else -1
        a = up[i] + V(sx * rng.uniform(-0.1, 0.5), 0, 0)
        p = S.hit(s, crest[i], a, 0.3)
        rt.append(p - nrm(a) * 0.012)
        fly = rng.random() ** 3
        dr.append(up[i] * rng.uniform(0.1, 0.35) + V(sx * rng.uniform(0.55, 0.9), rng.uniform(-0.2, 0.12), 0.05))
        bn.append(V(sx * (-0.4 + 0.3 * fly) + 0.05, 0.05 + 0.2 * fly, rng.uniform(-1.3, -1.0) + 0.35 * fly))
        ln.append((0.34 + 0.13 * math.sin(math.pi * min(t * 1.1, 1))) * (1 if sx > 0 else 0.75) * (1.2 if uni else 1) * rng.uniform(0.75, 1.15))
        c_.append(rng.uniform(0.62, 1.0))
    c_ = np.array(c_)[:, None]
    parts.append(tresses("mane", hm, rt, np.array(dr), np.array(bn), np.array(ln), 0.05, np.sign(np.array(dr)[:, :1]) * V(1, 0, 0) + V(0, 0, 0.35), h0 * c_, h1 * c_, rng, s, uv=5, wave_=0.045, gap=0.014, hug=0.6))
    # Forelock between the ears, down the forehead.
    rt = [H(rng.uniform(-0.03, 0.03), rng.uniform(-0.035, 0.03), 0.1) for _ in range(34)]
    rt = [p - H.u * float(np.clip(s.eval(p[None])[0], -0.1, 0.1)) for p in rt]
    parts.append(tresses("forelock", hm, rt, np.array([H.d + H.u * rng.uniform(0.15, 0.45) + V(rng.uniform(-0.3, 0.35), 0, 0) for _ in rt]), np.array([V(rng.uniform(-0.1, 0.12), 0, -0.2) - H.u * 0.3 for _ in rt]),
                         0.25, 0.036, H.u, h0, h1, rng, s, uv=5, stations=4))
    # Tail: from the whole dock, falling to the fetlocks.
    dk = S.spline(dock, 16)
    rt, dr, bn, ln = [], [], [], []
    for _ in range(210 if not uni else 240):
        t = rng.random() ** 0.85
        i = min(int(t * (len(dk) - 1)), len(dk) - 2)
        a = rng.uniform(0, math.tau)
        d = nrm(dk[i + 1] - dk[i])
        o = nrm(np.cross(d, V(1, 0, 0))) * math.cos(a) + V(1, 0, 0) * math.sin(a)
        o = o - d * float(o @ d)
        rt.append(dk[i] + o * (0.03 - 0.016 * t))
        dr.append(d * 0.8 + o * rng.uniform(0.08, 0.3) + V(0.03, 0.1, -0.15))
        fly = rng.random() ** 2
        bn.append(V(0.06 + 0.12 * fly, -0.3 + 0.14 * fly, -0.6 + 0.2 * fly))
        ln.append(0.41 + 0.09 * t)
    rt, dr = np.array(rt), np.array(dr)
    c_ = rng.uniform(0.86, 1.0, (len(rt), 1))
    mid = rt + nrm(dr) * np.array(ln)[:, None] * 0.55 + np.array(bn) * np.array(ln)[:, None] * 0.3
    out = nrm((mid - mid.mean(0)) * V(1.5, 1, 0) + V(0, 0.015, 0))  # one soft fall of hair, lit as a whole
    parts.append(tresses("tail", hm, rt, dr, np.array(bn), np.array(ln), 0.06, out + V(0, 0, 0.1), lerp(h0, h1, 0.35) * c_, h1 * 0.95 * c_, rng, uv=5, wave_=0.05, norm=out + V(0, 0, 0.45)))
    # Feathers behind the hooves.
    rt, dr = [], []
    for sx, fy, hy in ((1, -0.07, 0.06), (-1, 0.06, -0.09)):
        for y in (-0.43 + fy, 0.615 + hy):
            for _ in range(26):
                a = rng.uniform(-0.4, math.pi + 0.4)
                o = V(math.cos(a), math.sin(a), 0)
                rt.append(V(sx * 0.14, y, rng.uniform(0.15, 0.25)) + o * 0.032)
                dr.append(o * 0.4 + V(0, 0.1, -1))
    dr = np.array(dr)
    f_ = 1.0 if uni else 0.62
    parts.append(tresses("feathers", hm, rt, dr, V(0, 0.08, -0.1), 0.1, 0.03, dr * V(1, 1, 0.05), h0 * f_, h1 * f_, rng, uv=6, stations=3, strand=False))
    parts.append(S.eyes("eyes", [(H(sx * 0.072, 0.175, 0.018), 0.021, rgb("#14110f") if not uni else rgb("#1b2a3a")) for sx in (-1, 1)], mat("wet")))
    hs = Sdf()
    for sx, fy, hy in ((1, -0.07, 0.06), (-1, 0.06, -0.09)):
        for yy, sz in ((-0.49 + fy, 0.067 * w), (0.555 + hy, 0.065 * w)):
            one_hoof(hs, sx * 0.14, yy, sz * 1.035, ICE)
    if not uni:
        horn = lambda P, N, c: hoof_c * (0.7 + 0.6 * noise(P * V(0.15, 0.15, 1), 90) * (0.6 + 0.8 * noise(P * V(1, 1, 0.1), 70)))[:, None]  # noqa: E731
        parts.append(S.body("hooves", hs, mat("bone"), 0.007, 2600, horn, uv=5, ao=0.3))
        return parts
    rt = [S.hit(s, H(rng.normal(0, 0.01), rng.uniform(0.36, 0.45), -0.06), -H.u, 0.2) + H.u * 0.006 for _ in range(18)]  # a small beard
    parts.append(tresses("beard", hm, rt, np.array([V(rng.normal(0, 0.15), 0.25, -1) for _ in rt]), V(0, 0.15, -0.1), 0.075, 0.014, V(1, -0.4, 0), h0, h1, rng, uv=6, stations=4))
    # Horn: two strands wound round each other, pearl to ice.
    b, d = H(0, 0.115, 0.075), nrm(H.u * 0.86 - H.d * 0.0 + V(0, -0.12, 0.42))
    L, seg, st, tw = 0.56, 14, 46, 5.5
    x = V(1, 0, 0)
    y = np.cross(d, x)
    Vt, Ct, Fc = [], [], []
    for i in range(st):
        t = i / (st - 1)
        r = 0.027 * (1 - t) ** 0.85 + 0.0012
        for k in range(seg):
            a = math.tau * k / seg
            g = 0.5 + 0.5 * math.cos(2 * a - tw * math.tau * t * (1 + 0.4 * t))
            rr = r * (0.8 + 0.26 * g ** 0.7)
            Vt.append(b + d * L * t + (x * math.cos(a) + y * math.sin(a)) * rr)
            Ct.append(lerp(rgb("#6f7f90"), rgb("#eef3f4"), g ** 0.8) * (0.8 + 0.2 * t))
        if i:
            for k in range(seg):
                k2 = (k + 1) % seg
                e = (i - 1) * seg
                Fc += [(e + k, e + k2, e + seg + k2), (e + k, e + seg + k2, e + seg + k)]
    parts.append(S.to_object("horn", np.array(Vt, np.float32), np.array(Fc), mat("bone"), np.array(Ct, np.float32), np.array(Vt, np.float32)[:, :2] * 6))
    # A thread of light runs up the groove of the horn; the hooves are lit from within.
    g = []
    sp = []
    for i in range(40):
        t = 0.04 + 0.9 * i / 39
        r = (0.027 * (1 - t) ** 0.85 + 0.0012) * 0.86
        a = (tw * math.tau * t * (1 + 0.4 * t) + math.pi) / 2
        sp.append(b + d * L * t + (x * math.cos(a) + y * math.sin(a)) * r)
    g.append((sp, [0.0042 * (1 - 0.7 * i / 39) for i in range(40)], ICE, ICE_L))
    parts.append(S.body("bright_hooves", hs, mat("glow_soft"), 0.007, 2600, lambda P, N, c: mix(rgb("#4f7288"), ICE_L, ss(0.07, 0.0, P[:, 2])) * (0.45 + 0.75 * noise(P * V(1, 1, 0.12), 85))[:, None], ao=0))
    parts.append(S.spikes("light", g, mat("glow_soft"), 5, 1))
    return parts


# ------------------------------------------------------------------ ox

OX_H = Frame((0, -1.27, 1.33), (0, -0.62, -0.785))


def moss_ox():
    rng = np.random.default_rng(331)
    wool, side, pale, dark = rgb("#2d2c2d"), rgb("#4a4641"), rgb("#837b6d"), rgb("#1a1a1d")
    s, H = Sdf(), OX_H
    s.chain([(0, -0.5, 1.1), (0, -0.05, 1.04), (0, 0.4, 1.05), (0, 0.8, 1.1)], [0.41, 0.43, 0.39, 0.31], k=0.14, col=side, squash=((1, 0, 0), 0.88))
    s.ell((0, -0.44, 1.42), (0.2, 0.42, 0.27), rot(x=5), k=0.18, col=wool)
    s.ell((0, 0.2, 1.36), (0.15, 0.6, 0.13), k=0.16, col=wool)
    s.ell((0.17, -0.52, 1.05), (0.17, 0.28, 0.38), rot(x=-10), k=0.14, col=wool, sym=True)
    s.ell((0.16, 0.76, 1.04), (0.16, 0.27, 0.32), k=0.12, col=side, sym=True)
    s.chain([(0, -0.7, 1.28), (0, -0.96, 1.3), (0, -1.18, 1.3)], [0.33, 0.25, 0.18], k=0.12, col=wool)
    # Head: broad brow, long straight face, wide wet muzzle.
    s.ell(H(0, 0.02, 0.0), (0.135, 0.15, 0.125), H.M, k=0.06, col=wool)
    s.ell(H(0, -0.06, 0.07), (0.13, 0.07, 0.06), H.M, k=0.05, col=wool)
    s.cone(H(0, 0.1, 0.0), H(0, 0.42, -0.008), 0.118, 0.08, k=0.06, col=side, squash=((1, 0, 0), 0.94))
    s.ell(H(0.06, 0.13, -0.09), (0.06, 0.15, 0.085), H.M, k=0.06, col=side, sym=True)
    s.cone(H(0, 0.17, -0.105), H(0, 0.43, -0.068), 0.068, 0.05, k=0.05, col=side)
    s.ell(H(0, 0.465, -0.01), (0.092, 0.058, 0.068), H.M, k=0.04, col=dark)
    s.ell(H(0, 0.48, -0.074), (0.062, 0.043, 0.032), H.M, k=0.015, col=pale)
    s.ell(H(0.058, 0.505, 0.008), (0.021, 0.026, 0.017), H.M @ rot(z=30), k=0.01, mode="-", sym=True)
    s.box(H(0, 0.5, -0.05), (0.12, 0.085, 0.004), H.M @ rot(x=5), k=0.01, round=0.002, mode="-")
    s.cone(H(0.085, 0.1, 0.07), H(0.122, 0.17, 0.045), 0.026, 0.022, k=0.03, col=wool, sym=True)
    eye = V(0.118, 0.175, 0.012)
    s.ell(H(*eye), (0.022, 0.03, 0.02), H.M, k=0.013, mode="-", sym=True)
    s.chain([tuple(H(0.12, -0.0, 0.015)), tuple(H(0.21, 0.03, 0.01)), tuple(H(0.3, 0.075, -0.02))], [0.03, 0.055, 0.012], k=0.02, col=wool, sym=True, squash=((0.1, 0.5, 0.85), 0.42))
    hf = rgb("#1e1f22")
    for sx, fy, hy in ((1, -0.11, 0.09), (-1, 0.1, -0.11)):
        x = sx * 0.22
        s.ell((x, -0.5, 0.86), (0.13, 0.2, 0.26), k=0.1, col=wool)
        s.chain([(x, -0.5, 0.76), (x, -0.48 + fy * 0.5, 0.58), (x, -0.51 + fy, 0.4), (x, -0.5 + fy, 0.24), (x, -0.51 + fy, 0.13)], [0.15, 0.112, 0.085, 0.064, 0.072], k=0.05, col=wool)
        C.hoof(s, x, -0.54 + fy, 0.112, hf)
        s.chain([(x, 0.74, 0.88), (x * 1.06, 0.62 + hy * 0.4, 0.64), (x, 0.82 + hy, 0.46), (x, 0.79 + hy, 0.27), (x, 0.77 + hy, 0.13)], [0.22, 0.14, 0.082, 0.06, 0.068], k=0.05, col=side)
        C.hoof(s, x, 0.74 + hy, 0.104, hf)
    tail = [(0, 1.06, 1.24), (0.01, 1.15, 1.12), (0.02, 1.17, 0.9), (0.03, 1.17, 0.7)]
    s.chain(tail, [0.036, 0.027, 0.021, 0.022], k=0.03, col=side)
    s.disp(lambda P: (fbm(P, 11, 3) - 0.5) * 0.02)

    def paint(P, N, C_):
        n, y, z = fbm(P, 5, 3), P[:, 1], P[:, 2]
        f = H.loc(P)
        fc = (y < -1.2) & (f[:, 1] > 0.05)
        C_ = mix(C_, wool, ss(0.3, -0.3, y + (n - 0.5) * 0.5) * 0.8)
        C_ = mix(C_, pale, ss(1.25, 1.42, z + (n - 0.5) * 0.25) * ss(-0.75, -0.4, y) * 0.5)  # the weathered saddle
        C_ = mix(C_, dark, ss(0.62, 0.3, z) * 0.75)
        C_ = mix(C_, dark, fc * ss(0.41, 0.45, f[:, 1]) * 0.9)
        C_ = mix(C_, pale, fc * ss(0.36, 0.39, f[:, 1] + (n - 0.5) * 0.03) * ss(0.44, 0.415, f[:, 1]) * 0.75)  # the pale ring round the muzzle
        C_ = mix(C_, pale, fc * ss(-0.07, -0.085, f[:, 2]) * (f[:, 1] > 0.42) * 0.6)
        C_ = mix(C_, DARK, (y < -1.1) * eye_mask(f, eye, 0.024, 0.044))
        C_ = np.where((z < 0.11)[:, None], hf, C_)
        return C_ * (0.78 + 0.44 * n)[:, None]
    ob = S.body("ox", s, mat("fur"), 0.019, 20000, paint, uv=2.8, along=lambda c: c[:, 2] > 0.75)
    sleek(ob, 2.8, H, 0.0, lambda c: c[:, 1] < -1.1, 9, -0.03, 0.12)

    def region(P, N):
        y, z = P[:, 1], P[:, 2]
        f = H.loc(P)
        low = ss(1.35, 0.95, z)
        fore = ss(0.2, -0.4, y)
        L, W = 0.15 + 0.1 * low + 0.05 * fore, 0.062 + 0.016 * low
        head = (y < -1.12) & (f[:, 1] > -0.05)
        L = np.where(head, np.where((f[:, 2] < -0.06) & (f[:, 1] < 0.36), 0.12, 0), L)
        L = np.where(z < np.where(y < 0, 0.5, 0.56), 0, L)
        L = np.where(y > 1.09, 0, L)
        return L, np.where(head, 0.045, W)

    def flow(P, N):
        d = C.backflow(1.1, 0.25)(P, N)
        d[P[:, 2] < 1.05] = (0.03, 0.25, -1)
        d[P[:, 1] < -1.12] = H.d * 0.9 + V(0, 0, -0.5)
        return d
    fr = S.fur("coat", ob, s, mat("fur"), flow, region, rng, tries=20000, split=2, stations=4, spacing=0.52, lift=0.12, uv=4, tip=1.7, root=0.6, curl=0.16)
    recolour(fr, lambda P, c: shade(c, pale, ss(0.52, 0.66, noise(P, 7, 3)) * ss(1.0, 1.3, P[:, 2]) * 0.45))
    # Long hair: skirt along the flanks, breast and beard, fringe over the brow, ears, tassel.
    rt, dr, ln, wd = [], [], [], []

    def lock(p, d, l, w_=0.075):
        rt.append(p), dr.append(d), ln.append(l), wd.append(w_)
    for sx in (-1, 1):
        for _ in range(150):
            y = rng.uniform(-0.62, 0.98)
            z = rng.uniform(0.76, 1.0)
            p = S.hit(s, (0, y, z), (sx, 0, -0.25), 0.7)
            lock(p - V(sx * 0.015, 0, 0), V(sx * 0.22, rng.normal(0.12, 0.12), -1), (0.36 + 0.08 * math.sin(y * 4)) * rng.uniform(0.75, 1.15), rng.uniform(0.045, 0.07))
        for _ in range(16):
            a = rng.random()
            lock(H(sx * (0.13 + 0.16 * a), 0.01 + 0.06 * a, -0.01 - 0.03 * a), V(sx * 0.3, 0.05, -1), 0.17, 0.045)
    for _ in range(80):
        x = rng.normal(0, 0.11)
        lock(S.hit(s, (x, rng.uniform(-1.12, -0.62), 1.15), (0, -0.4, -1), 0.7) + V(0, 0, 0.01), V(x * 1.2, 0.2, -1), 0.36)
    for _ in range(36):
        x = rng.normal(0, 0.045)
        lock(S.hit(s, H(x, rng.uniform(0.14, 0.36), -0.06), -H.u, 0.4) + H.u * 0.012, V(x * 2, 0.15, -1), 0.24, 0.05)
    skirt = tresses("skirt", mat("fur"), rt, np.array(dr), V(0.05, 0.05, -0.1), np.array(ln), np.array(wd), np.array(dr) * V(1, 1, 0) * 3 + np.array(rt) * V(1.5, 0, 0) + V(0, -0.15, 0.1), rgb("#25282c"), rgb("#5b5b58"), rng, uv=4, stations=4, wave_=0.02)
    rt, dr, bn, ln = [], [], [], []
    for _ in range(64):  # the fringe
        x = rng.uniform(-0.12, 0.12)
        p = H(x, rng.uniform(-0.09, 0.03), 0.2)
        rt.append(S.hit(s, H(x, rng.uniform(-0.08, 0.03), 0.0), H.u, 0.3) - H.u * 0.01)
        dr.append(H.d * 0.7 + H.u * 0.45 + V(x * 4 + rng.normal(0, 0.1), 0, 0))
        bn.append(-H.u * 0.45 + V(x * 1.5, 0, -0.3))
        ln.append(rng.uniform(0.2, 0.31))
    fringe = tresses("fringe", mat("fur"), rt, np.array(dr), np.array(bn), np.array(ln), 0.055, H.u + V(0, 0, 0.1), rgb("#3a3c3e"), rgb("#8b877c"), rng, s, uv=4, stations=4)
    rt = [V(0.03, 1.17, rng.uniform(0.68, 0.8)) + V(math.cos(a), math.sin(a), 0) * 0.014 for a in rng.uniform(0, 6.28, 26)]
    dr = np.array([(p - V(0.03, 1.17, p[2])) * 18 + V(0.02, 0, -1) for p in rt])
    tassel = tresses("tassel", mat("fur"), rt, dr, V(0, 0, -0.1), 0.26, 0.045, dr * V(1, 1, 0) + V(0.01, 0.01, 0), rgb("#22252a"), rgb("#4b4b4a"), rng, uv=4, stations=3, strand=False)
    horns = []
    for sx in (-1, 1):
        a = H(sx * 0.1, -0.055, 0.075)
        horns.append(([a, a + V(sx * 0.2, 0.0, -0.015), a + V(sx * 0.46, -0.06, -0.01), a + V(sx * 0.68, -0.16, 0.13), a + V(sx * 0.74, -0.2, 0.36)], [0.066, 0.062, 0.05, 0.032, 0.002], rgb("#6d6b62"), rgb("#26282b")))
        horns.append(([a - V(sx * 0.03, 0, 0), a + V(sx * 0.03, 0, 0.0), a + V(sx * 0.075, 0, -0.005)], [0.074, 0.08, 0.066], rgb("#4a4a45"), rgb("#5c5b54")))
    # The meadow on its back.
    skin, spots = Skin(ob), []
    for x, y, r in ((0.0, -0.5, 0.2), (0.17, -0.34, 0.16), (-0.18, -0.4, 0.17), (0.02, -0.18, 0.19), (-0.15, -0.06, 0.16), (0.16, 0.05, 0.15), (0.0, 0.2, 0.17), (-0.14, 0.38, 0.13), (0.1, 0.46, 0.14), (0.0, 0.7, 0.12), (0.25, -0.12, 0.11), (-0.27, -0.2, 0.11)):
        a, n = skin.hit((x, y, 2.4), (0, 0, -1))
        spots.append((a + n * 0.03, nrm(n + V(0, 0, 0.12)), r))
    relock(fr, lambda r: (np.where(np.min([np.linalg.norm(r - p, axis=1) / (q * 0.8) for p, _, q in spots], 0) < 1, 0.0, 1.0), 0.0))
    green = moss("ox_moss", spots, rng, 0.065)
    top = Skin(green[0])
    fl, stalk, hearts, wt, wd_, wl = [], [], [], [], [], []
    for i in range(30):
        p, n, q = spots[rng.integers(0, len(spots))]
        a, r = rng.uniform(0, 6.28), q * math.sqrt(rng.random()) * 0.85
        b, m = top.hit(p + V(math.cos(a) * r, math.sin(a) * r, 0.6), (0, 0, -1))
        h = rng.uniform(0.05, 0.14)
        e = b + V(rng.normal(0.02, 0.02), rng.normal(0, 0.02), h)
        stalk.append(([b - V(0, 0, 0.02), (b + e) / 2 + V(0.006, 0, 0), e], [0.0042, 0.0035, 0.003], MOSS0, MOSS1))
        fl.append((e, V(rng.normal(0, 0.4), rng.normal(-0.25, 0.4), 1), rng.uniform(0.03, 0.046), (PETAL, PETAL, LILAC, BLUE)[i % 4]))
        hearts.append((e + V(0, 0, 0.006), 0.0085, ICE_L if i % 4 < 2 else PETAL * 0.7))
    for p, n, q in spots:  # moss hangs over the edges
        for _ in range(17):
            a = rng.uniform(0, 6.28)
            b, m = skin.hit(p + V(math.cos(a) * q * 0.95, math.sin(a) * q * 0.95, 0.5), (0, 0, -1))
            if abs(b[0]) < 0.13:
                continue
            wt.append(b + m * 0.03)
            wd_.append(V(np.sign(b[0]) * 0.55, 0.05, -0.8))
            wl.append(rng.uniform(0.12, 0.3))
    hang = tresses("hanging_moss", mat("leaf"), wt, np.array(wd_), V(0, 0, -0.35), np.array(wl), 0.026, np.array(wd_) * V(1, 0, 0) + V(0, 0, 0.6), MOSS0, MOSS2 * 0.8, rng, s, stations=4, gap=0.03, wave_=0.05, hug=0.8)
    return [ob, fr, skirt, fringe, tassel, S.spikes("horns", horns, mat("bone"), 10, 5), *green, hang, S.spikes("stalks", stalk, mat("bark"), 4, 1), blossoms("flowers", fl, rng),
            S.eyes("hearts", hearts, mat("glow_soft"), seg=6), S.eyes("eyes", [(H(sx * 0.11, 0.178, 0.014), 0.0225, rgb("#15110f")) for sx in (-1, 1)], mat("wet"))]


# ------------------------------------------------------------------ wolf

WOLF_H = Frame((0, -0.94, 1.0), (0, -0.955, -0.295))
WOLF_K = 1.36


def mere_wolf(alpha=False):
    rng = np.random.default_rng(341)
    back, side, pale, dark = rgb("#23292f"), rgb("#495057"), rgb("#868c8c"), rgb("#171a1f")
    s, claws, H = Sdf(), [], WOLF_H
    # Lean trunk: deep narrow chest, waist drawn up, long loins.
    s.ell((0, -0.27, 0.77), (0.122, 0.29, 0.2), rot(x=-6), k=0.08, col=side)
    s.chain([(0, -0.1, 0.8), (0, 0.16, 0.835), (0, 0.42, 0.82)], [0.138, 0.1, 0.112], k=0.09, col=side)
    s.ell((0, -0.33, 0.94), (0.055, 0.2, 0.08), k=0.1, col=back)
    s.ell((0.066, 0.42, 0.76), (0.064, 0.155, 0.17), rot(x=8), k=0.06, col=side, sym=True)
    s.ell((0, 0.47, 0.86), (0.075, 0.11, 0.065), k=0.06, col=back)
    s.chain([(0, -0.42, 0.87), (0, -0.64, 0.95), (0, -0.85, 1.0)], [0.15, 0.118, 0.09], k=0.07, col=side)
    # Head.
    s.ell(H(0, 0, 0), (0.079, 0.095, 0.068), H.M, k=0.04, col=side)
    s.ell(H(0.052, 0.012, -0.03), (0.036, 0.07, 0.044), H.M, k=0.04, col=side, sym=True)
    s.cone(H(0, 0.06, -0.004), H(0, 0.228, -0.012), 0.049, 0.031, k=0.035, col=side)
    s.ell(H(0.02, 0.205, -0.024), (0.019, 0.045, 0.02), H.M, k=0.015, col=pale, sym=True)
    s.ell(H(0, 0.25, 0.0), (0.0235, 0.0175, 0.0185), H.M, k=0.008, col=DARK)
    s.ell(H(0.0115, 0.262, 0.0), (0.0055, 0.006, 0.0045), H.M, k=0.003, mode="-", sym=True)
    s.cone(H(0.018, 0.085, 0.04), H(0.055, 0.045, 0.052), 0.013, 0.016, k=0.022, col=back, sym=True)
    s.box(H(0, 0.185, -0.053), (0.06, 0.1, 0.0105), H.M @ rot(x=-5), k=0.006, round=0.004, mode="-")
    s.cone(H(0, 0.03, -0.055), H(0, 0.205, -0.079), 0.036, 0.018, k=0.02, col=pale)
    eye = V(0.044, 0.083, 0.022)
    s.ell(H(*eye), (0.0125, 0.0165, 0.0095), H.M @ rot(x=14), k=0.008, mode="-", sym=True)
    s.cone(H(0.047, -0.03, 0.045), H(0.07, -0.062, 0.158), 0.04, 0.005, k=0.022, col=back, sym=True, squash=((0.1, 0.9, 0.25), 0.42))
    s.cone(H(0.052, -0.012, 0.062), H(0.066, -0.046, 0.125), 0.023, 0.002, k=0.008, sym=True, mode="-", squash=((0.1, 0.9, 0.25), 0.6))
    if alpha:  # a torn ear
        s.box(H(0.098, -0.05, 0.12), (0.02, 0.04, 0.009), rot(y=-35), k=0.004, mode="-")
    for sx, fy, hy in ((1, -0.1, 0.06), (-1, 0.08, -0.1)):
        x = sx * 0.1
        s.ell((x, -0.36, 0.72), (0.05, 0.1, 0.17), rot(x=-14), k=0.06, col=side)
        s.chain([(x, -0.34, 0.65), (x, -0.31 + fy * 0.3, 0.49), (x, -0.35 + fy, 0.28), (x, -0.35 + fy * 1.05, 0.085)], [0.072, 0.052, 0.034, 0.029], k=0.03, col=side)
        s.ell((x, -0.362 + fy, 0.27), (0.031, 0.034, 0.042), k=0.02, col=side)
        C.paw(s, claws, x, -0.385 + fy * 1.05, 0.062, pale)
        pad(s, x, -0.385 + fy * 1.05, 0.062, pale)
        s.chain([(x, 0.41, 0.71), (x * 1.1, 0.32 + hy * 0.4, 0.52), (x, 0.53 + hy, 0.315)], [0.112, 0.068, 0.034], k=0.035, col=side)
        s.cone((x, 0.57 + hy, 0.325), (x, 0.55 + hy, 0.26), 0.016, 0.024, k=0.02, col=side)
        s.chain([(x, 0.545 + hy, 0.29), (x, 0.525 + hy, 0.18), (x, 0.505 + hy * 1.05, 0.08)], [0.033, 0.028, 0.028], k=0.02, col=side)
        C.paw(s, claws, x, 0.47 + hy * 1.05, 0.058, pale)
        pad(s, x, 0.47 + hy * 1.05, 0.058, pale)
    tail = [(0, 0.54, 0.86), (0.005, 0.655, 0.79), (0.015, 0.725, 0.64), (0.025, 0.76, 0.46)]
    s.chain(tail, [0.036, 0.042, 0.038, 0.012], k=0.035, col=side)
    s.disp(lambda P: (fbm(P, 22, 3) - 0.5) * 0.006)

    def paint(P, N, C_):
        n, y, z = fbm(P, 9, 3), P[:, 1], P[:, 2]
        f = H.loc(P)
        face = (f[:, 1] > 0.0) & (y < -0.85)
        C_ = mix(C_, back, ss(0.76, 0.92, z + (n - 0.5) * 0.16) * ~face * (y < 0.6) * 0.85)
        C_ = mix(C_, pale, ss(0.0, -0.75, N[:, 2]) * (z > 0.5) * ~face * 0.7)
        C_ = mix(C_, pale, ss(-0.2, -0.8, N[:, 1]) * (y < -0.35) * (z > 0.6) * ~face * 0.55)
        C_ = mix(C_, pale, ss(0.45, 0.28, z + (n - 0.5) * 0.1) * 0.22)
        C_ = mix(C_, dark, ss(-0.1, -0.5, N[:, 1]) * ss(0.5, 0.44, z) * (z > 0.13) * (y < 0) * 0.35)
        C_ = mix(C_, pale, face * ss(0.0, -0.022, f[:, 2] + (n - 0.5) * 0.02) * 0.85)
        C_ = mix(C_, back, face * ss(0.05, 0.018, np.abs(f[:, 0])) * ss(-0.01, 0.015, f[:, 2]) * 0.85)
        C_ = mix(C_, pale, face * eye_mask(f, V(0.036, 0.075, 0.047), 0.008, 0.017) * 0.7)  # pale brows
        C_ = mix(C_, pale, face * eye_mask(f, eye - V(0, 0.0, 0.02), 0.012, 0.024) * 0.5)
        C_ = mix(C_, DARK, face * eye_mask(f, eye, 0.0155, 0.0255))
        mouth = face & (f[:, 1] > 0.075) & (f[:, 2] < -0.04) & (f[:, 2] > -0.066) & (np.abs(N @ H.u) > 0.5)
        C_ = mix(C_, rgb("#3a1c1f"), mouth)
        C_ = mix(C_, DARK, face * (np.abs(f[:, 2] + 0.041) < 0.006) * (f[:, 1] > 0.07) * 0.8)
        C_ = mix(C_, DARK, ss(0.238, 0.245, f[:, 1]) * (f[:, 2] > -0.025))
        C_ = mix(C_, dark, (y > 0.62) * ss(0.62, 0.5, z) * 0.7)
        C_ = mix(C_, side, ss(0.1, 0.05, z) * 0.75)
        return C_ * (0.82 + 0.36 * n)[:, None]
    ob = S.body("wolf", s, mat("fur"), 0.0095, 17000, paint, uv=4.0, along=lambda c: c[:, 2] > 0.58)
    sleek(ob, 4, H, -0.05, lambda c: c[:, 1] < -0.85, 0.068, -0.015, 0.055)

    def region(P, N):
        y, z = P[:, 1], P[:, 2]
        f = H.loc(P)
        ruff = ss(-0.3, -0.5, y) * ss(0.62, 0.78, z)
        L, W = 0.07 + 0.055 * ruff, 0.03 + 0.012 * ruff
        L = np.where(z < np.where(y > 0.15, 0.44, 0.5), 0, L)
        hd = (f[:, 1] > -0.045) & (y < -0.8)
        ck = hd & (f[:, 1] < 0.03) & (np.abs(P[:, 0]) > 0.055) & (f[:, 2] < 0.02)
        L = np.where(hd, np.where(ck, 0.075, 0), L)
        tl = (y > 0.6) & (z < 0.86) & (z > 0.42) & (np.abs(P[:, 0]) < 0.075)
        return np.where(tl, 0.13, L), np.where(tl, 0.036, W)

    def flow(P, N):
        d = C.backflow(0.45, 0.1)(P, N)
        d[P[:, 2] < 0.68] = (0, 0.35, -1)
        d[(P[:, 1] < -0.4) & (P[:, 2] < 0.95)] = (0, 0.5, -1)
        d[(P[:, 1] > 0.6) & (P[:, 2] < 0.86)] = (0.03, 0.3, -1)
        return d
    fr = S.fur("coat", ob, s, mat("fur"), flow, region, rng, split=2, stations=4, spacing=0.5, lift=0.1, uv=5, tip=1.4, root=0.7, curl=0.16)
    # The crest: long wet hair growing out of the coat from the nape to the loins, laid back, here and there stuck into points.
    rt, dr, bn, ln = [], [], [], []
    mid = [(lerp(-0.78, 0.16, rng.random() ** 1.15), rng.normal(0, 0.016), rng.normal(0, 0.3), rng.uniform(0.6, 1.2)) for _ in range(44)]
    for i in range(250):
        y0, x0, side_, k = mid[rng.integers(44)] if i % 3 else (rng.uniform(-0.8, 0.2), rng.normal(0, 0.03), rng.normal(0, 0.4), rng.uniform(0.6, 1.0))
        o, x1 = rng.normal(0, 0.028), x0 + rng.normal(0, 0.013)
        t = ss(-0.8, 0.2, y0)
        rt.append(S.hit(s, (x1, y0 + o, 0.8), (0, -0.25 if y0 < -0.5 else 0, 1), 0.5) - V(0, 0, 0.012))
        dr.append(V(x1 * 14 + side_ * 0.45, 1.0, 0.26 - 0.12 * t))
        bn.append(V(side_ * 0.35 + x1 * 5 - (x1 - x0) * 12, -o * 3, -0.42))
        ln.append((0.21 - 0.09 * t) * k * (1.2 if alpha else 1.0))
    crest = tresses("crest", mat("fur"), rt, np.array(dr), np.array(bn), np.array(ln), 0.021, np.array(dr) * V(1, 0, 0) + V(0, -0.1, 0.8), rgb("#171b20"), rgb("#363d44"), rng, s, uv=5, stations=5, gap=0.026, vary=0.15, wave_=0.05, hug=0.85)
    # Wet hair under the throat and at the elbows.
    rt, dr, ln = [], [], []
    for _ in range(46):
        x = rng.normal(0, 0.045)
        rt.append(S.hit(s, (x, rng.uniform(-0.66, -0.36), 0.93), (0, -0.55, -1), 0.4) + V(0, 0.004, 0.008))
        dr.append(V(x * 2, 0.35, -1))
        ln.append(0.15)
    throat = tresses("throat", mat("fur"), rt, np.array(dr), V(0, 0.1, -0.1), np.array(ln), 0.036, np.array(dr) * V(2, 0, 0) + V(0, -1, 0), rgb("#565c60"), rgb("#939997"), rng, uv=5, stations=3, strand=False)
    t = teeth(H, ((0.02, 0.222, -0.036, 0.034, -1), (0.008, 0.238, -0.034, 0.012, -1), (0.026, 0.18, -0.038, 0.014, -1), (0.031, 0.145, -0.04, 0.016, -1),
                  (0.0155, 0.2, -0.064, 0.026, 1), (0.02, 0.165, -0.06, 0.012, 1), (0.025, 0.135, -0.057, 0.012, 1)))
    return [ob, fr, crest, throat, S.spikes("claws", claws + t, mat("bone"), 6, 2),
            *gaze([(H(sx * 0.0425, 0.084, 0.0255), H.d * 0.55 + V(sx, 0, 0.35), 0.0142, rgb("#7fd0f2")) for sx in (-1, 1)])]


def mere_wolf_alpha():
    rng = np.random.default_rng(351)
    parts = mere_wolf(True)
    H = WOLF_H
    coal, slate, silver = rgb("#14181f"), rgb("#363f4a"), rgb("#a9b2b8")
    body, fur, crest = part(parts, "wolf"), part(parts, "coat"), part(parts, "crest")

    def coat(P, c):
        y, z = P[:, 1], P[:, 2]
        n = fbm(P, 7, 3, 3)
        c = shade(c, slate, 0.6)
        c = shade(c, coal, ss(0.72, 0.92, z + (n - 0.5) * 0.2) * 0.75)
        c = shade(c, silver, ss(-0.36, -0.56, y) * ss(0.98, 0.8, z + (n - 0.5) * 0.2) * ss(0.55, 0.7, z) * 0.6)
        return shade(c, coal, ss(0.36, 0.12, z) * 0.55)

    def face(P, c):
        f = H.loc(P)
        fc = (f[:, 1] > 0.0) & (P[:, 1] < -0.85)
        return np.where(fc[:, None], shade(c, silver, ss(0.1, 0.2, f[:, 1]) * (c.mean(1) > 0.03) * 0.5) * 0.9, coat(P, c))
    recolour(body, face)
    recolour(fur, coat)
    recolour(crest, lambda P, c: shade(c, silver, ss(0.5, 0.68, noise(P, 26, 2)) * 0.12))

    def bulk(P):
        y, z = P[:, 1], P[:, 2]
        sh = np.exp(-((y + 0.34) / 0.3) ** 2) * ss(0.4, 0.8, z)
        P = P.copy()
        P[:, 0] *= 1 + 0.18 * sh + 0.08 * ss(0.65, 0.3, z)
        P[:, 2] += 0.045 * sh * ss(0.65, 0.98, z)
        w = ss(-0.7, -0.88, y)[:, None]
        return H.o + (P - H.o) * (1 + 0.1 * w)
    warp(parts, bulk)
    skin = Skin(body)
    g = lambda x, a, u: tuple(H.o + (H(x, a, u) - H.o) * 1.1)  # noqa: E731
    red0, red1 = rgb("#2e2628"), rgb("#4d4144")

    def scar(skin, pts, r, c0, c1):  # hairless lines sunk into the skin
        q = [skin.near(p) for p in S.spline(pts, 6)]
        m = len(q) - 1
        return ([a - n * r * 0.55 for a, n in q], [r * (0.45 + 0.55 * math.sin(math.pi * i / m)) for i in range(m + 1)], c0, c1)
    sc = [scar(skin, [g(-0.01, 0.02, 0.09), g(-0.045, 0.06, 0.06), g(-0.055, 0.095, 0.03), g(-0.05, 0.135, 0.0)], 0.0042, red0, red1),
          scar(skin, [g(-0.03, 0.01, 0.09), g(-0.063, 0.05, 0.055), g(-0.07, 0.08, 0.02)], 0.0036, red0, red1),
          scar(skin, [g(0.02, 0.17, 0.05), g(0.04, 0.2, 0.02), g(0.045, 0.215, -0.01)], 0.0034, red0, red1),
          scar(skin, [(-0.2, -0.46, 0.56), (-0.2, -0.42, 0.47), (-0.18, -0.36, 0.38)], 0.007, red0, red1), scar(skin, [(-0.2, -0.42, 0.57), (-0.2, -0.37, 0.48), (-0.18, -0.32, 0.41)], 0.006, red0, red1)]
    parts.append(S.spikes("scars", sc, mat("skin"), 6, 1))
    # The crystal: it went in behind the left shoulder blade and has been growing ever since.
    c, n = skin.hit((0.75, -0.3, 1.25), (-0.75, 0.02, -0.42))
    n = nrm(n + V(0.1, 0.25, 0.55))
    d0, d1 = rgb("#232c33"), rgb("#62757f")
    x, y = nrm(np.cross(n, V(0, 1, 0))), None
    y = np.cross(n, x)
    items = [(c - n * 0.06, n, 0.3, 0.033, d0, d1)]
    for a, r, l, k, lean in ((0.4, 0.05, 0.21, 0.026, 0.45), (1.5, 0.055, 0.15, 0.021, 0.6), (2.6, 0.05, 0.24, 0.027, 0.35), (3.7, 0.06, 0.13, 0.019, 0.7), (4.7, 0.05, 0.18, 0.023, 0.5), (5.6, 0.065, 0.11, 0.017, 0.8), (0.95, 0.09, 0.085, 0.014, 0.9), (3.1, 0.095, 0.09, 0.014, 0.8)):
        o = x * math.cos(a) + y * math.sin(a)
        p, m = skin.near(c + o * r)
        items.append((p - m * 0.03, n + o * lean, l, k, d0, d1))
    for _ in range(13):  # splinters pushing out through the hair round it
        a, q = rng.uniform(0, math.tau), rng.uniform(0.075, 0.17)
        o = x * math.cos(a) + y * math.sin(a)
        p, m = skin.near(c + o * q)
        l = rng.uniform(0.06, 0.12) * (1.25 - 3 * (q - 0.075))
        items.append((p - m * 0.028, m + o * rng.uniform(0.2, 0.8) + V(0, 0.2, 0), l, l * rng.uniform(0.09, 0.14), d0, d1 * 0.85))
    p2, n2 = skin.hit((0.7, -0.36, 0.86), (-1, 0, 0))  # the point of it shows again lower down
    items += [(p2 - n2 * 0.02, n2 + V(0, 0.2, -0.5), 0.1, 0.016, d0, d1), (p2 - n2 * 0.02 + V(0, 0.035, 0.02), n2 + V(0, 0.6, -0.1), 0.07, 0.012, d0, d1)]
    parts.append(keep(crystal("shard", items, "glow_soft")))
    relock(fur, lambda r: (np.where(np.linalg.norm(r - c, axis=1) < 0.055, 0.0, np.where(np.linalg.norm(r - p2, axis=1) < 0.03, 0, 1.0)), 0.55 * ss(0.17, 0.07, np.linalg.norm(r - c, axis=1))))
    relock(crest, lambda r: (np.where((np.linalg.norm(r - c, axis=1) < 0.12), 0.0, 1.0), 0.0))
    big = []
    for sx in (-1, 1):
        a = V(*g(sx * 0.021, 0.224, -0.034))
        big.append(([a, a - H.u * 0.032 + H.d * 0.005, a - H.u * 0.058 - H.d * 0.004], [0.009, 0.0065, 0.0007], BONE0 * 1.4, BONE1))
    parts.append(S.spikes("fangs", big, mat("bone"), 7, 3))
    warp(parts, lambda P: P * WOLF_K)
    return parts


# ------------------------------------------------------------------ bear

BEAR_H = Frame((0, -1.24, 1.0), (0, -0.93, -0.37))
BEAR_K = 1.08


def lily_pads(items):
    """Round leaves with a cut, a raised rim and veins: (centre, normal, radius, turn, colour)."""
    Vt, Fc, Ct = [], [], []
    m = 13
    for c, n, r, turn, col in items:
        n = nrm(V(*n))
        x = nrm(np.cross(n, V(math.sin(turn), math.cos(turn), 0.1)))
        y = np.cross(n, x)
        b = len(Vt)
        for face in (0, 1):
            Vt.append(c - n * (0.004 + 0.008 * face))
            Ct.append(col * (1.25 if not face else 0.5))
            for ring, up in ((0.62, 0.0), (1.0, 0.1)):
                for i in range(m):
                    a = 0.22 + (math.tau - 0.44) * i / (m - 1)
                    k = r * ring * (1 + 0.04 * math.sin(a * 3 + turn))
                    Vt.append(c + (x * math.cos(a) + y * math.sin(a)) * k + n * (up * r + 0.05 * r * math.sin(a * 2 + turn * 2) * ring - 0.006 * face))
                    Ct.append(col * ((0.85 + 0.3 * (i % 2)) * (1.0 if ring < 1 else 0.7) if not face else 0.45))
        w = 1 + 2 * m
        for face in (0, 1):
            o = b + face * w
            for i in range(m - 1):
                t = [(o, o + 1 + i, o + 2 + i), (o + 1 + i, o + 1 + m + i, o + 2 + m + i), (o + 1 + i, o + 2 + m + i, o + 2 + i)]
                Fc += t if not face else [q[::-1] for q in t]
        rim = [b] + [b + 1 + i * m for i in (0, 1)] + [b + 1 + m + i for i in range(1, m)] + [b + m]
        for i in range(len(rim)):
            p, q = rim[i], rim[(i + 1) % len(rim)]
            Fc += [(p, p + w, q + w), (p, q + w, q)]
    Vt = np.array(Vt, np.float32)
    return keep(S.to_object("lily_pads", Vt, np.array(Fc), mat("skin"), np.clip(np.array(Ct, np.float32), 0, 1), Vt[:, :2] * 5))


def lake_bear():
    rng = np.random.default_rng(361)
    back, side, pale, dark = rgb("#171b21"), rgb("#2a2c30"), rgb("#6b665c"), rgb("#101216")
    s, claws, H = Sdf(), [], BEAR_H
    s.ell((0, -0.36, 0.92), (0.33, 0.48, 0.38), k=0.14, col=side)
    s.ell((0, -0.46, 1.25), (0.22, 0.31, 0.23), k=0.18, col=side)
    s.chain([(0, -0.1, 0.94), (0, 0.3, 0.93), (0, 0.62, 0.92)], [0.36, 0.36, 0.33], k=0.14, col=side)
    s.ell((0, 0.6, 1.1), (0.2, 0.26, 0.16), k=0.14, col=side)
    s.ell((0.14, 0.63, 0.84), (0.19, 0.29, 0.32), k=0.12, col=side, sym=True)
    s.chain([(0, -0.7, 1.12), (0, -0.96, 1.07), (0, -1.14, 1.03)], [0.29, 0.225, 0.175], k=0.12, col=side)
    # Head: wide skull, dished face, long muzzle.
    s.ell(H(0, 0, 0), (0.158, 0.165, 0.135), H.M, k=0.06, col=side)
    s.ell(H(0.095, -0.01, -0.045), (0.065, 0.115, 0.08), H.M, k=0.06, col=side, sym=True)
    s.cone(H(0, 0.1, -0.004), H(0, 0.3, -0.008), 0.112, 0.08, k=0.055, col=pale)
    s.ell(H(0.04, 0.3, -0.052), (0.044, 0.075, 0.036), H.M, k=0.025, col=pale, sym=True)
    s.cone(H(0.03, 0.14, 0.062), H(0.1, 0.07, 0.072), 0.026, 0.03, k=0.035, col=side, sym=True)
    s.ell(H(0, 0.368, 0.022), (0.05, 0.03, 0.035), H.M, k=0.012, col=DARK)
    s.ell(H(0.021, 0.393, 0.022), (0.011, 0.012, 0.01), H.M, k=0.005, mode="-", sym=True)
    look_ = nrm(H.d * 0.75 + V(1, 0, 0) + H.u * 0.1)
    at = S.hit(s, H(0, 0.09, 0.055), look_, 0.3)
    eye = H.loc(at)
    s.cone(H(eye[0] - 0.02, eye[1] + 0.03, eye[2] + 0.024), H(eye[0] + 0.012, eye[1] - 0.035, eye[2] + 0.034), 0.017, 0.022, k=0.02, col=side, sym=True)
    s.ell(H(*eye), (0.019, 0.021, 0.014), H.M, k=0.012, mode="-", sym=True)
    s.box(H(0, 0.28, -0.098), (0.1, 0.13, 0.014), H.M @ rot(x=-6), k=0.01, round=0.006, mode="-")
    s.cone(H(0, 0.03, -0.1), H(0, 0.285, -0.15), 0.096, 0.054, k=0.03, col=pale)
    s.ell(H(0.132, -0.03, 0.158), (0.066, 0.036, 0.07), H.M @ rot(y=24), k=0.03, col=side, sym=True)
    s.ell(H(0.138, 0.007, 0.17), (0.04, 0.02, 0.042), H.M @ rot(y=24), k=0.012, sym=True, mode="-")
    for sx, fy, hy in ((1, -0.14, 0.08), (-1, 0.1, -0.12)):
        x = sx * 0.24
        s.ell((x * 0.95, -0.46, 0.84), (0.13, 0.2, 0.28), k=0.12, col=side)
        s.chain([(x, -0.46, 0.74), (x * 1.05, -0.44 + fy * 0.4, 0.5), (x, -0.5 + fy, 0.27), (x, -0.52 + fy, 0.13)], [0.17, 0.135, 0.105, 0.095], k=0.07, col=side)
        C.paw(s, claws, x, -0.57 + fy, 0.125, back, claw=1.6)
        pad(s, x, -0.57 + fy, 0.125, back)
        s.chain([(x * 0.9, 0.58, 0.72), (x, 0.48 + hy * 0.5, 0.48), (x, 0.64 + hy, 0.28), (x, 0.62 + hy, 0.13)], [0.215, 0.155, 0.108, 0.098], k=0.07, col=side)
        C.paw(s, claws, x, 0.55 + hy, 0.12, back, claw=1.2)
        pad(s, x, 0.55 + hy, 0.12, back)
    s.ell((0, 0.97, 0.99), (0.06, 0.07, 0.06), k=0.05, col=side)
    s.disp(lambda P: (fbm(P, 13, 3) - 0.5) * 0.018)

    def paint(P, N, C_):
        n, y, z = fbm(P, 6, 3), P[:, 1], P[:, 2]
        f = H.loc(P)
        fc = (f[:, 1] > 0.02) & (y < -1.1)
        C_ = mix(C_, back, ss(0.95, 1.25, z + (n - 0.5) * 0.3) * ~fc * 0.7)
        C_ = mix(C_, dark, ss(0.6, 0.2, z) * 0.75)
        C_ = mix(C_, side, fc * ss(0.2, 0.12, f[:, 1] + (n - 0.5) * 0.06) * 0.8)
        C_ = mix(C_, side, fc * ss(-0.02, 0.02, f[:, 2]) * ss(0.33, 0.2, f[:, 1]) * 0.6)
        mouth = fc & (f[:, 1] > 0.13) & (f[:, 2] < -0.075) & (f[:, 2] > -0.125) & (np.abs(N @ H.u) > 0.5)
        C_ = mix(C_, rgb("#3c1d1f"), mouth)
        C_ = mix(C_, DARK, fc * (np.abs(f[:, 2] + 0.081) < 0.01) * (f[:, 1] > 0.12) * 0.75)
        C_ = mix(C_, DARK, fc * eye_mask(f, eye, 0.019, 0.034))
        C_ = mix(C_, DARK, ss(0.345, 0.355, f[:, 1]) * (f[:, 2] > -0.012))
        return C_ * (0.78 + 0.44 * n)[:, None]
    ob = S.body("bear", s, mat("fur"), 0.018, 18000, paint, uv=2.8, along=lambda c: c[:, 2] > 0.6)
    sleek(ob, 2.8, H, -0.04, lambda c: c[:, 1] < -1.05, 0.15, -0.02, 0.12)

    def region(P, N):
        y, z = P[:, 1], P[:, 2]
        f = H.loc(P)
        mane = ss(0.0, -0.45, y) * ss(0.55, 0.85, z)
        L, W = 0.15 + 0.09 * mane, 0.056 + 0.016 * mane
        L, W = np.where(z < 0.55, 0.12, L), np.where(z < 0.55, 0.05, W)
        hd = (f[:, 1] > -0.03) & (y < -1.05)
        ck = hd & (f[:, 1] < 0.1) & (f[:, 2] < 0.06) & (np.abs(f[:, 0]) > 0.05)
        top = hd & (f[:, 1] < 0.05) & (f[:, 2] >= 0.06)
        L = np.where(hd, np.where(ck, 0.095, np.where(top, 0.06, 0)), L)
        ear = (np.abs(f[:, 0]) > 0.07) & (f[:, 2] > 0.115) & (f[:, 1] > -0.1)
        L = np.where(ear, np.where(N @ H.d < 0.2, 0.055, 0), L)  # furry backs and rims, bare hollows
        return np.where(z < 0.22, 0, L), np.where(ear, 0.03, np.where(hd, 0.042, W))

    def flow(P, N):
        d = C.backflow(0.7, 0.15)(P, N)
        d[P[:, 2] < 0.75] = (0, 0.3, -1)
        d[(P[:, 1] < -0.75) & (P[:, 2] < 1.0)] = (0, 0.5, -1)
        f = H.loc(P)
        hd = (f[:, 1] > -0.1) & (P[:, 1] < -1.0)
        d[hd] = -H.d + V(0, 0, -0.35)
        e = hd & (f[:, 2] > 0.115) & (np.abs(f[:, 0]) > 0.07)
        d[e] = H.u + np.sign(P[e, :1]) * V(0.35, 0, 0) - H.d * 0.3
        return d
    fr = S.fur("coat", ob, s, mat("fur"), flow, region, rng, tries=22000, split=2, stations=4, spacing=0.5, lift=0.1, uv=4, tip=1.7, root=0.6, curl=0.16)
    recolour(fr, lambda P, c: shade(c, rgb("#434c54"), ss(0.55, 0.68, noise(P, 9, 6)) * ss(0.7, 1.0, P[:, 2]) * 0.4))
    t = teeth(H, ((0.048, 0.305, -0.08, 0.05, -1), (0.018, 0.34, -0.078, 0.018, -1), (0.06, 0.25, -0.083, 0.022, -1), (0.068, 0.205, -0.084, 0.024, -1),
                  (0.04, 0.285, -0.118, 0.04, 1), (0.052, 0.24, -0.114, 0.018, 1), (0.06, 0.2, -0.11, 0.018, 1)))
    # What the lake left on its back: leaves, weed drawn down over the flanks, one white lotus.
    skin, pads = Skin(ob), []
    greens = (rgb("#345243"), rgb("#42634c"), rgb("#2f4d49"), rgb("#4b6853"))
    for i, (x, y, r) in enumerate(((0.05, -0.52, 0.15), (-0.17, -0.36, 0.13), (0.2, -0.26, 0.115), (0.0, -0.1, 0.135), (-0.2, 0.08, 0.1), (0.15, 0.2, 0.14), (-0.07, 0.42, 0.125), (0.19, 0.55, 0.09), (0.27, -0.52, 0.08), (-0.26, -0.62, 0.085))):
        a, n = skin.hit((x, y, 2.2), (0, 0, -1))
        pads.append((a + n * 0.045, nrm(n + V(rng.normal(0, 0.1), rng.normal(0, 0.1), 0.1)), r, rng.uniform(0, 6.28), greens[i % 4]))
    flat = lambda r: np.min([np.linalg.norm(r - p, axis=1) / q for p, _, q, _, _ in pads], 0)  # noqa: E731
    relock(fr, lambda r: (np.where(flat(r) < 0.8, 0.2, np.where(flat(r) < 1.1, 0.7, 1.0)), 0.0))
    rt, dr, ln, gr = [], [], [], []
    for g in range(34):
        sx, y, x, l, m = rng.choice((-1, 1)), rng.uniform(-0.72, 0.78), rng.uniform(0.02, 0.24), rng.uniform(0.3, 0.8), rng.integers(3, 11)
        for _ in range(m):
            a, n = skin.hit((sx * x + rng.normal(0, 0.025), y + rng.normal(0, 0.045), 2.2), (0, 0, -1))
            rt.append(a + n * 0.035)
            dr.append(V(sx, rng.normal(0.1, 0.35), -0.1))
            ln.append(l * rng.uniform(0.55, 1.1))
            gr.append(g)
    path = drape(s, rt, dr, np.array(ln), 7, rng, 0.04, np.array(gr))
    weed = tresses("water_weed", mat("weed"), rt, dr, 0, np.array(ln), 0.0145, s.normal(path[:, 3], 0.02), WEED0 * 0.8, WEED1 * 0.75, rng, stations=7, path=path)
    a, n = skin.hit((0.03, -0.3, 2.2), (0, 0, -1))
    a = a + n * 0.06
    fl = [(a, n + V(0, 0, 0.3), 0.085, PETAL), (a + n * 0.012, n + V(0.05, -0.1, 0.6), 0.066, PETAL * 1.05), (a + n * 0.024, n + V(0, 0, 0.9), 0.045, PETAL * 1.1)]
    for x, y, r in ((-0.15, 0.24, 0.045), (0.13, -0.68, 0.038)):
        b, m = skin.hit((x, y, 2.2), (0, 0, -1))
        fl.append((b + m * 0.06, m + V(0, 0, 0.3), r, LILAC))
        fl.append((b + m * 0.07, m + V(0, 0, 0.9), r * 0.65, PETAL))
    flower = blossoms("lotus", fl, rng, n=8)
    flower.data.materials[0] = mat("weed")  # one surface with the weed
    heart = S.eyes("heart", [(a + n * 0.04, 0.016, ICE_L)], mat("glow_soft"), seg=8)
    parts = [ob, fr, weed, lily_pads(pads), flower, heart, S.spikes("claws", claws + t, mat("bone"), 6, 2), *gaze([(V(sx * at[0], at[1], at[2]) - look_ * V(sx, 1, 1) * -0.003, look_ * V(sx, 1, 1) + V(0, 0, 0.3), 0.022, rgb("#78c8ec")) for sx in (-1, 1)])]
    warp(parts, lambda P: P * BEAR_K)
    return parts


BEASTS = {"mere_deer": mere_deer, "reed_hare": reed_hare, "mist_horse": horse, "moon_unicorn": lambda: horse(True), "moss_ox": moss_ox,
          "mere_wolf": mere_wolf, "mere_wolf_alpha": mere_wolf_alpha, "lake_bear": lake_bear}
HEADS = {"mere_deer": (0, -0.75, 1.75, 0.36), "reed_hare": (0, -0.24, 0.42, 0.17), "mist_horse": (0, -1.1, 1.75, 0.45), "moon_unicorn": (0, -1.1, 1.8, 0.5), "moss_ox": (0, -1.35, 1.25, 0.6),
         "mere_wolf": (0, -1.0, 0.98, 0.26), "mere_wolf_alpha": (0, -1.38, 1.34, 0.4), "lake_bear": (0, -1.45, 1.05, 0.42)}


def look(n, folder):
    """The animal with the fur of the game version, not yet baked: side, three-quarter, from the game's camera, head."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts = BEASTS[n]()
    for p in [p for p in parts if "stations" in p]:
        parts[parts.index(p)] = G.light_locks(p)
        print("LOCKS", p.name, G.tris(parts[-1]) and len(p.data.vertices) // (3 * p["stations"]))
        bpy.data.objects.remove(p)
    ob = S.join(n, parts)
    P = S.verts(ob)
    lo, hi = P.min(0), P.max(0)
    print("LOOK", n, G.tris(ob), (hi - lo).round(2), "lowest", lo[2].round(3))
    size = (760, 640)
    sc, cam = C.studio(size, 14, extent=float(np.linalg.norm(hi - lo)) / 2 * 1.1, centre=(lo + hi) / 2)
    sc.view_settings.exposure = 0.9
    x, y, z, r = HEADS[n]
    box = V(x, y, z) + np.array([(a, b, c) for a in (-r, r) for b in (-r, r) for c in (-r, r)], np.float32) * 0.7
    a = []
    for i, (pts, yaw, pitch) in enumerate(((P, 90, 3), (P, 40, 10), (P, 30, 48), (box, 48, 8))):
        C.fit(sc, cam, pts, yaw, pitch, margin=1.06)
        p = os.path.join(folder, "%s_%d.png" % (n, i))
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(p)
        b = np.empty(size[0] * size[1] * 4, np.float32)
        im.pixels.foreach_get(b)
        a.append(b.reshape(size[1], size[0], 4))
        os.remove(p)
    a = np.concatenate([np.concatenate(a[2:], 1), np.concatenate(a[:2], 1)], 0)
    i = bpy.data.images.new("s", a.shape[1], a.shape[0])
    i.pixels.foreach_set(a.ravel())
    i.filepath_raw, i.file_format = os.path.join(folder, n + ".jpg"), "JPEG"
    i.save(quality=88)


# ------------------------------------------------------------------ bones and movements
# Stagger: how far the left foot of a pair stands behind (+) or before (-) the middle, as in the models above.

DEER = {"mid": (0, 0.1, 1.02), "front": (0, -0.3, 1.0), "back": (0, 0.46, 1.04), "neck": [(0, -0.4, 1.14), (0, -0.665, 1.65)], "nose": (0, -0.89, 1.58),
        "tail": [(0, 0.58, 1.11), (0, 0.68, 0.99)], "fore": [(0.085, -0.34, 0.9), (0.085, -0.325, 0.69), (0.085, -0.335, 0.49), (0.085, -0.37, 0.04)],
        "hind": [(0.085, 0.42, 0.92), (0.092, 0.345, 0.75), (0.085, 0.545, 0.53), (0.085, 0.48, 0.04)], "stagger": {"fore": -0.055, "hind": 0.065},
        "r_body": 0.14, "r_neck": 0.08, "r_head": 0.065, "r_tail": 0.025, "r_leg": (0.06, 0.035, 0.024), "wag": 14, "held": [("head", (0, -0.66, 1.78), (0, -0.55, 2.5), 0.45)],
        "moves": {"walk": 0.46, "walk_t": 1.1, "run": 1.05, "run_t": 0.56, "lift": 0.11, "curl": 30, "run_neck": 16, "flex": 9, "pitch": 8, "hop": 0.07, "graze": (10, 96, -30)}}
HARE = {"mid": (0, 0.03, 0.155), "front": (0, -0.08, 0.165), "back": (0, 0.14, 0.14), "neck": [(0, -0.09, 0.2), (0, -0.155, 0.285)], "nose": (0, -0.255, 0.28),
        "tail": [(0, 0.21, 0.135), (0, 0.255, 0.14)], "fore": [(0.031, -0.085, 0.14), (0.032, -0.1, 0.085), (0.03, -0.112, 0.045), (0.03, -0.125, 0.012)],
        "hind": [(0.055, 0.12, 0.125), (0.058, 0.04, 0.088), (0.058, 0.125, 0.038), (0.058, 0.0, 0.013)], "stagger": {"fore": 0.014, "hind": 0.0},
        "r_body": 0.07, "r_neck": 0.04, "r_head": 0.045, "r_tail": 0.022, "r_leg": (0.032, 0.02, 0.0135), "wag": 14,
        "moves": {"walk": 0.12, "walk_t": 0.6, "run": 0.32, "run_t": 0.34, "lift": 0.045, "curl": 34, "run_neck": 6, "flex": 20, "pitch": 12, "hop": 0.06, "graze": (12, 44, 6)}}
HORSE = {"mid": (0, 0.05, 1.12), "front": (0, -0.4, 1.16), "back": (0, 0.52, 1.17), "neck": [(0, -0.5, 1.33), (0, -0.95, 1.8)], "nose": (0, -1.33, 1.45),
         "tail": [(0, 0.69, 1.3), (0.01, 0.84, 1.1), (0.03, 0.87, 0.55)], "fore": [(0.14, -0.4, 1.0), (0.14, -0.45, 0.51), (0.14, -0.435, 0.18), (0.14, -0.5, 0.03)],
         "hind": [(0.135, 0.5, 1.08), (0.148, 0.45, 0.83), (0.14, 0.65, 0.58), (0.14, 0.55, 0.03)], "stagger": {"fore": -0.065, "hind": 0.075},
         "r_body": 0.25, "r_neck": 0.13, "r_head": 0.1, "r_tail": 0.05, "r_leg": (0.09, 0.05, 0.045), "wag": 9,
         "moves": {"walk": 0.76, "walk_t": 1.15, "run": 1.35, "run_t": 0.56, "lift": 0.1, "curl": 26, "run_neck": 14, "flex": 6, "pitch": 7, "hop": 0.07, "graze": (5, 86, -80), "reach": True}}
OX = {"mid": (0, 0.15, 1.06), "front": (0, -0.45, 1.14), "back": (0, 0.75, 1.06), "neck": [(0, -0.76, 1.28), (0, -1.16, 1.3)], "nose": (0, -1.57, 0.95),
      "tail": [(0, 1.04, 1.24), (0.015, 1.16, 1.05), (0.03, 1.17, 0.6)], "fore": [(0.22, -0.5, 0.86), (0.22, -0.47, 0.58), (0.22, -0.51, 0.27), (0.22, -0.535, 0.05)],
      "hind": [(0.22, 0.72, 0.92), (0.232, 0.62, 0.64), (0.22, 0.82, 0.46), (0.22, 0.745, 0.05)], "stagger": {"fore": -0.105, "hind": 0.1},
      "r_body": 0.38, "r_neck": 0.24, "r_head": 0.16, "r_tail": 0.03, "r_leg": (0.15, 0.09, 0.07), "wag": 14, "held": [("head", (-1.0, -1.35, 1.55), (1.0, -1.35, 1.55), 0.36)],
      "moves": {"walk": 0.56, "walk_t": 1.5, "run": 1.0, "run_t": 0.62, "lift": 0.11, "curl": 26, "attack": "charge", "run_neck": 8, "flex": 6, "pitch": 6, "graze": (7, 54, -26), "lie": 72}}
WOLF = {"mid": (0, 0.14, 0.81), "front": (0, -0.35, 0.79), "back": (0, 0.48, 0.82), "neck": [(0, -0.42, 0.87), (0, -0.85, 0.99)], "nose": (0, -1.18, 0.93),
        "tail": [(0, 0.55, 0.85), (0.01, 0.7, 0.72), (0.025, 0.77, 0.38)], "fore": [(0.1, -0.35, 0.67), (0.1, -0.31, 0.49), (0.1, -0.35, 0.25), (0.1, -0.39, 0.05)],
        "hind": [(0.1, 0.41, 0.72), (0.11, 0.32, 0.52), (0.1, 0.55, 0.3), (0.1, 0.48, 0.05)], "stagger": {"fore": -0.095, "hind": 0.085},
        "r_body": 0.15, "r_neck": 0.11, "r_head": 0.085, "r_tail": 0.045, "r_leg": (0.066, 0.042, 0.035), "wag": 12,
        "moves": {"walk": 0.44, "walk_t": 1.0, "run": 0.84, "run_t": 0.52, "lift": 0.09, "curl": 26, "attack": "bite", "howl": True, "stream": 26, "run_neck": 8, "walk_neck": 5, "flex": 12}}
BEAR = {"mid": (0, 0.1, 0.92), "front": (0, -0.5, 0.92), "back": (0, 0.62, 0.88), "neck": [(0, -0.64, 1.08), (0, -1.12, 1.03)], "nose": (0, -1.6, 0.85),
        "tail": [(0, 0.9, 0.96), (0, 0.98, 0.9)], "fore": [(0.24, -0.46, 0.74), (0.252, -0.44, 0.5), (0.24, -0.5, 0.27), (0.24, -0.56, 0.07)],
        "hind": [(0.216, 0.58, 0.72), (0.24, 0.48, 0.48), (0.24, 0.64, 0.28), (0.24, 0.56, 0.07)], "stagger": {"fore": -0.12, "hind": 0.1},
        "r_body": 0.32, "r_neck": 0.21, "r_head": 0.145, "r_tail": 0.04, "r_leg": (0.14, 0.11, 0.09), "wag": 4,
        "moves": {"walk": 0.5, "walk_t": 1.35, "run": 0.82, "run_t": 0.66, "lift": 0.11, "curl": 30, "attack": "swipe", "run_neck": 10, "flex": 8}}

key, wave = R.key, R.wave


def by_root(r, prims, W):
    """Every lock, strand, leaf and petal goes with the skin its root stands on; the hair of the tail bends with the tail."""
    i0 = next(i for i, p in enumerate(prims) if p[0].startswith("cr_"))
    Q, QW = prims[i0][1], W[i0]
    tl = [i for i, n in enumerate(r.names) if n in ("tail", "tail2")]
    for i, (name, P, F) in enumerate(prims):
        if i == i0:
            continue
        _, lab, _ = R.islands(P, F)
        order = np.argsort(lab, kind="stable")
        first = np.unique(lab[order], return_index=True)[1]
        second = np.minimum(first + 1, len(order) - 1)
        root = (P[order[first]] + P[order[second]]) / 2
        near = np.concatenate([((Q[None] - c[:, None]) ** 2).sum(2).argmin(1) for c in np.array_split(root, max(1, len(root) // 200))])
        who = np.searchsorted(np.unique(lab), lab)
        W[i] = QW[near][who]
        if r.c["moves"].get("reach"):  # the last locks of the mane stay on the withers when the neck goes down
            ne, ch = r.names.index("neck"), r.names.index("chest")
            stay = (W[i][:, ne] * 0.75 * np.clip((root[:, 1] + 0.72) / 0.2, 0, 1)[who]).copy()
            W[i][:, ne] -= stay
            W[i][:, ch] += stay
        if len(tl) > 1:
            own = W[i][:, tl].sum(1) > 0.5
            D = np.stack([R.seg_dist(P, r.head[r.names[j]], r.tail[r.names[j]]) for j in tl], 1)
            low = np.clip((D[:, 0] - D[:, 1]) / (0.12 * r.k) * 0.5 + 0.5, 0, 1)
            w = np.zeros_like(W[i])
            w[:, tl[0]], w[:, tl[1]] = 1 - low, low
            W[i][own] = w[own]
    return W


_skin = R.skin


def skin(rig, prims, soft=0.03):
    """creatures_rig.skin() counts five points to a lock; long strands have more, so their number is made up to a multiple of five."""
    full = [(n, np.concatenate([P, np.repeat(P[-1:], -len(P) % 5, 0)]) if n in ("fur", "leaf") else P, F) for n, P, F in prims]
    return [w[:len(p[1])] for w, p in zip(_skin(rig, full, soft), prims)]


R.skin = skin


def four(c, k=1.0):
    r = R.quadruped(c, k)
    if len(c["tail"]) > 2:
        r.bone("tail2", "tail", c["tail"][1], c["tail"][2], c["r_tail"])
    for h in c.get("held", ()):
        r.hold(*h)
    r.own = by_root
    return r


def four_clips(r):
    """The common clips of creatures_rig.quad_clips(), a swinging end of the tail and the ox's blow and fall."""
    m, wag = r.c["moves"], r.c["wag"]
    clips = R.quad_clips(r)

    def charge(p, t):
        """Head down, two heavy steps, and up with the horns."""
        p.shift("body", (0, float(key(t, (0, 0), (0.3, 0.2), (0.5, -0.5), (0.68, -0.34), (1, 0))), float(key(t, (0, 0), (0.3, -0.1), (0.52, 0.05), (1, 0)))))
        p.turn("body", x=float(key(t, (0, 0), (0.32, 6), (0.54, -7), (1, 0))))
        p.turn("neck", *key(t, (0, (0, 0, 0)), (0.34, (18, 0, -6)), (0.54, (-20, 0, 10)), (0.7, (-8, 0, 3)), (1, (0, 0, 0))))
        p.turn("head", *key(t, (0, (0, 0, 0)), (0.34, (16, 0, 0)), (0.54, (-20, 12, 0)), (1, (0, 0, 0))))
        p.turn("tail", x=float(key(t, (0, 0), (0.4, -40), (1, 0))))
        f = float(key(t, (0.24, 0), (0.46, -0.42), (0.7, -0.34), (1, 0)))
        up = float(key(t, (0.24, 0), (0.35, 0.14), (0.46, 0)))
        R.stand(p, {"foreL": ((0, f, up), 160 * up), "foreR": ((0, f * 0.75, up), 160 * up), "hindL": ((0, f * 0.45, 0), 0), "hindR": ((0, f * 0.55, 0), 0)})
    if m.get("attack") == "charge":
        clips["attack"] = (1.05, charge)
    if m.get("reach"):  # a long neck goes forward and down in one line, the front sinks, one foreleg steps out
        def reach(p, t):
            d = float(key(t, (0, 0), (0.2, 1), (0.82, 1), (1, 0)))
            a, b, c = m["graze"]
            p.shift("body", (0, -0.03 * d, -0.012 * d))
            p.turn("body", x=2.5 * d)
            p.turn("chest", x=a * d)
            p.turn("neck", x=(b + 1.5 * wave(t * 2)) * d, z=5 * d * wave(t))
            p.turn("head", x=(c + 4 * wave(t * 7)) * d)
            p.turn("tail", z=wag * wave(t * 3))
            lift = 0.05 * float(key(t, (0, 0), (0.08, 1), (0.16, 0), (0.86, 0), (0.93, 1), (1, 0)))
            R.stand(p, {"foreL": ((0.05 * d, -0.13 * d, lift), 0), "foreR": ((-0.05 * d, 0.05 * d, 0), 0)})
        clips["graze"] = (4.5, reach)
    if m.get("lie"):  # its horns do not let it lie flat
        T0, fall = clips["die"]
        end = m["lie"]

        def lie(p, t):
            fall(p, t)
            p.turn("root", x=float(key(t, (0, 0), (0.25, 5), (0.6, 0))), y=float(key(t, (0, 0), (0.18, -6), (0.62, end), (0.72, end - 4), (0.82, end))))
            q = float(key(t, (0.2, 0), (0.7, 1)))
            p.shift("root", (0, 0, 0.035 * q))
            p.turn("neck", x=8 * q, y=-32 * q)
            p.turn("head", x=4 * q, y=-34 * q)
        clips["die"] = (1.5, lie)
    if "tail2" in r.names:
        for n, (T, fn) in list(clips.items()):
            def both(p, t, fn=fn, n=n):
                fn(p, t)
                q = {"idle": wave(t * 2, 0.02), "walk": wave(t, 0.12), "run": 0.5 * wave(t, 0.2), "graze": wave(t * 3, -0.2)}.get(n, 0.0)
                # The common clips lift upright tails; a hanging one must stream out behind instead of swinging under the belly.
                f = wave(t, 0.1)
                p.turn("tail", x=float({"run": m.get("stream", 58) + 22 * f, "walk": 11, "attack": key(t, (0, 0), (0.4, 62), (1, 0))}.get(n, 0)))
                p.turn("tail2", z=wag * 1.3 * q, x=float({"run": 10 + 12 * wave(t, -0.1), "walk": 3 + 3 * wave(t * 2)}.get(n, 0)))
            clips[n] = (T, both)
    return clips


R.CREATURES.update({n: (lambda c=c, k=k: four(c, k), four_clips) for n, c, k in (
    ("mere_deer", DEER, 1.0), ("reed_hare", HARE, HARE_K), ("mist_horse", HORSE, 1.0), ("moon_unicorn", HORSE, 1.0), ("moss_ox", OX, 1.0),
    ("mere_wolf", WOLF, 1.0), ("mere_wolf_alpha", WOLF, WOLF_K), ("lake_bear", BEAR, BEAR_K))})
R.SOFT.update({"mere_deer": 0.016, "reed_hare": 0.012, "mist_horse": 0.032, "moon_unicorn": 0.032, "moss_ox": 0.07, "mere_wolf": 0.022, "mere_wolf_alpha": 0.022, "lake_bear": 0.06})
# name: (file id, triangles for the baked parts, texture size, bake ray reach in metres)
G.GAME.update({"mere_deer": ("mere_deer", 8500, 2048, 0.009), "reed_hare": ("reed_hare", 3400, 1024, 0.005), "mist_horse": ("mist_horse", 9000, 2048, 0.014), "moon_unicorn": ("moon_unicorn", 10500, 2048, 0.014),
               "moss_ox": ("moss_ox", 9500, 2048, 0.024), "mere_wolf": ("mere_wolf", 7000, 2048, 0.011), "mere_wolf_alpha": ("mere_wolf_alpha", 9500, 2048, 0.014), "lake_bear": ("lake_bear", 8500, 2048, 0.02)})
C.CREATURES.update({n: (f, 1) for n, f in BEASTS.items()})


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    folder = next((a[5:] for a in argv if a.startswith("look=")), None)
    for n in next((a[5:].split(",") for a in argv if a.startswith("only=")), list(BEASTS)):
        if folder:
            look(n, folder)
        elif "rig" in argv:
            R.rig(n)
        else:
            G.make(n)


if __name__ == "__main__":
    main()

"""The monsters of the Windy Plains (second biome, "quiet magic"), in the style of creatures.py / elites.py:

  willow_walker   a leaning willow that got up: twisted trunk, a curtain of leaves for hair, legs of roots
  elder_willow    their mother, 5 m: she grew round a Moon shrine, its lantern burns in her chest; a crown of small lights
  crystal_crab    a broad lake crab with crystals grown on its shell, one claw bigger than the other
  water_wisp      a turning body of water with a light in it; reeds, a lily pad and two small fish are caught inside
  glow_moth       a moth as big as a man, pale fur, eye spots that glow
  sky_heron       white and blue heron; standing it wears a second, folded pair of wings (like the crow)
The boss, the Mere Wyrm, is in plains_boss.py. Bones and movements: plains_monsters_rig.py.

Detailed check pictures:  tools/blender/blend.sh tools/blender/plains_monsters.py look=/dir only=willow_walker [views=a,b,f,s,t]
Game versions:            tools/blender/blend.sh tools/blender/plains_monsters.py [only=willow_walker]
Bones and clips again:    tools/blender/blend.sh tools/blender/plains_monsters.py rig [only=willow_walker]
  -> assets/source_models/creatures/<id>.gltf"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import creatures as C  # noqa: E402
import creatures_game as G  # noqa: E402
import sculpt as S  # noqa: E402
import plains_monsters_rig as PR  # noqa: E402
from creatures import DARK, angle, mat, mix  # noqa: E402
from sculpt import Sdf, V, fbm, lerp, noise, nrm, rgb, rot, smoothstep as ss  # noqa: E402

C.MATS.setdefault("stone", ("none", 0.88, 0.0, 0.0, False))
C.MATS["crystal"] = ("none", 0.16, 0.0, 0.0, False)
C.MATS["glow_soft"] = ("none", 0.2, 0.0, 0.2, False)  # a light deep inside
C.MATS["silver"] = ("metal", 0.4, 0.8, 0.0, False)

ICE, ICE_L, AQUA = rgb("#7fd0f0"), rgb("#d3f3ff"), rgb("#58d8cf")
WILLOW = [rgb(x) for x in ("#35604f", "#467560", "#2f5a58", "#5b8a70", "#3d6b72", "#6f9d86", "#2c5546")]
BARK, BARK_D, BARK_L = rgb("#6c706d"), rgb("#171b1c"), rgb("#b0b5b0")
MOSS = [rgb(x) for x in ("#2f5a45", "#3c6e52", "#28504a", "#4d7d60")]
PETAL = [rgb(x) for x in ("#e4ecf0", "#cfdcea", "#d9d4ea")]
MOON, MOON_D = rgb("#949fa1"), rgb("#4a5659")


# ------------------------------------------------------------------ shared parts

class Tufts:
    """Leaves, petals, grass, barbs: single locks laid by hand; in the game each is three triangles. A lock with a tag belongs
    to a hanging strand (level = how far down it is, 0-15); both are kept in whole steps of its uv, where the rig finds them."""

    def __init__(self, seed=1):
        self.g, self.it = np.random.default_rng(seed), []

    def add(self, p, d, n, L, W, c, droop=0.0, tip=1.35, root=0.6, tag=-1, lev=0):
        self.it.append((V(*p), nrm(V(*d)), V(*n), L, W, np.asarray(c), droop, tip, root, tag, lev))

    def burst(self, p, d, count, L, W, spread=0.5, r=0.02, pal=MOSS, droop=0.25, tip=1.35, root=0.55, tag=-1, lev=0):
        """A bunch that breaks out at p along d."""
        g, d = self.g, nrm(V(*d))
        for _ in range(count):
            o = g.normal(0, 1, 3)
            e = nrm(d + o * spread * 0.6)
            q = V(*p) + (o - d * float(o @ d)) * r * 0.6
            self.add(q - e * L * 0.12, e, g.normal(0, 1, 3), L * g.uniform(0.65, 1.25), W * g.uniform(0.75, 1.25), pal[g.integers(len(pal))] * g.uniform(0.8, 1.15), droop * g.uniform(0.3, 1.4), tip, root, tag, lev)

    def flower(self, p, n, r, pal=PETAL, petals=6, cup=0.45, tag=-1, lev=0):
        n = nrm(V(*n))
        x = nrm(np.cross(n, self.g.normal(0, 1, 3)))
        y = np.cross(n, x)
        for ring_, (k, rr, up) in enumerate(((petals, 1.0, cup), (petals - 1, 0.7, cup * 2.2))):
            for i in range(k):
                a = i * math.tau / k + ring_ * 0.5
                o = x * math.cos(a) + y * math.sin(a)
                self.add(V(*p) + n * 0.1 * r, o + n * up, n - o * 0.4, r * rr, r * 0.6 * rr, pal[self.g.integers(len(pal))] * self.g.uniform(0.9, 1.05), 0.05, 1.1, 0.72, tag, lev)

    def strand(self, p, d, L, tag=-1, whole=1.0, leaf=0.17, W=0.036, gap=0.075, pal=WILLOW, turn=0.3, light=1.0, wide=0.5):
        """A hanging willow twig: leaves left and right of a line that starts along d and soon falls. whole = length at which level 15 is reached."""
        g, k = self.g, getattr(self, "thin", 1.0)  # fewer, a little bigger leaves
        gap, leaf, W = gap * k, leaf * k ** 0.45, W * k ** 0.6
        q, d = V(*p), nrm(V(*d))
        out = nrm(d * V(1, 1, 0) + V(1e-4, 0, 0))
        side = np.cross(out, V(0, 0, 1))
        n = max(3, int(L / gap))
        ph, base = g.uniform(0, 6), pal[g.integers(len(pal))]
        ends = []
        for i in range(n):
            f = i / (n - 1)
            s = i * gap
            e = nrm(lerp(d, V(0, 0, -1), float(ss(0, turn, s))) + side * 0.07 * math.sin(s * 5 + ph) + out * 0.05 * math.sin(s * 4 + ph * 2))
            sg = 1 if i % 2 else -1
            t = nrm(side * sg * g.uniform(0.7, 1.2) + out * g.uniform(-0.5, 0.9))
            c = lerp(base, pal[g.integers(len(pal))], 0.4) * lerp(0.62, 1.25, f) * g.uniform(0.85, 1.15) * light
            k = (0.72 + 0.5 * math.sin(math.pi * min(1, 0.2 + 0.75 * f))) * g.uniform(0.85, 1.15)
            self.add(q, e + t * wide * (0.6 if f > 0.9 else 1), np.cross(e, t) + out * 0.3, leaf * k, W * k, c, 0.12, 1.25, 0.62, tag, int(min(15, 15 * s / whole)))
            ends.append(q + e * min(gap, 0.075))
            q = q + e * gap
        return ends

    def build(self, name, m="leaf", st=4):
        n = len(self.it)
        P, D, N, L, W, Cc, dr, tip, root, tag, lev = (np.array([i[k] for i in self.it], np.float32) for k in range(11))
        sd = nrm(np.cross(N, D))
        bad = np.linalg.norm(np.cross(N, D), axis=1) < 1e-4
        sd[bad] = nrm(np.cross(D[bad], V(0.3, 0.5, 0.9)))
        up = np.cross(D, sd)
        u0 = np.where(tag >= 0, 2 * (tag + 20), 0)
        Vt, Nt, Ct, Uv = [], [], [], []
        prof = lambda s: 0.6 + 0.4 * (s / 0.35) if s < 0.35 else max(1 - ((s - 0.35) / 0.65) ** 1.7, 0.0)  # noqa: E731
        for si in range(st):
            s = si / (st - 1)
            q = P + D * (L * s)[:, None] + V(0, 0, -1) * (dr * L * s * s)[:, None]
            w = W * 0.5 * (prof(s) if s < 1 else 0.03)
            for off in (-1, 0, 1):
                Vt.append(q + sd * (w * off)[:, None] - up * (W * 0.22 * (0.75 if off else 0) * (1 - s * 0.7))[:, None])
                Nt.append(nrm(up + sd * off * 0.5))
                Ct.append(np.clip(Cc * (lerp(root, tip, s ** 0.9) * (1.0 if off == 0 else 0.86))[:, None], 0, 1))
                Uv.append(np.stack([u0 + 0.5 + 0.44 * off, 2 * lev + 0.06 + 0.88 * s], 1))
        Vt, Nt, Ct, Uv = (np.stack(a, 1) for a in (Vt, Nt, Ct, Uv))
        Fc = np.array([(a, a + 3, a + 4, a + 1) for si in range(st - 1) for a in (si * 3, si * 3 + 1)])
        Fc = (Fc[None] + (np.arange(n) * st * 3)[:, None, None]).reshape(-1, 4)
        o = S.to_object(name, Vt.reshape(-1, 3), Fc, mat(m), Ct.reshape(-1, 3), Uv.reshape(-1, 2), normals=Nt.reshape(-1, 3))
        o["stations"] = st
        return o


def keep(ob):
    ob["keep"] = 1  # too thin to be simplified
    return ob


def raw(ob):
    ob["raw"] = 1  # goes into the game as it is, with its own material
    return ob


def on(ob, target):
    ob["on"] = target  # only painted on that part when baked
    return ob


def limb(s, rng, pts, radii, strands=6, turn=1.6, col=BARK, n=5, thick=0.42, core=0.7, k=0.006):
    """A limb twisted from withies: a thin core and strands that wind round it."""
    p = S.spline([list(a) + [r] for a, r in zip(pts, radii)], n)
    q, r = p[:, :3], p[:, 3]
    s.chain(pts, [a * core for a in radii], k=0.02, col=np.asarray(col) * 0.5)
    t = nrm(np.gradient(q, axis=0))
    ref = V(0, 1, 0) if abs(t[0][1]) < 0.8 else V(1, 0, 0)
    u, fr = nrm(np.cross(t[0], ref)), []
    for i in range(len(q)):
        u = nrm(u - t[i] * (u @ t[i]))
        fr.append((u, np.cross(t[i], u)))
    for j in range(strands):
        a0, w, big = j * math.tau / strands + rng.uniform(-0.2, 0.2), turn * rng.uniform(0.8, 1.2), rng.uniform(0.8, 1.15)
        c = np.asarray(col) * rng.uniform(0.75, 1.3)
        path = []
        for i in range(len(q)):
            f = i / (len(q) - 1)
            a = a0 + w * f + 0.25 * math.sin(f * 7 + j * 2)
            o = fr[i][0] * math.cos(a) + fr[i][1] * math.sin(a)
            path.append((q[i] + o * r[i] * (0.72 + 0.12 * math.sin(f * 9 + j)), r[i] * thick * big * (0.88 + 0.2 * math.sin(f * 11 + j * 1.7))))
        for (a, ra), (b, rb) in zip(path, path[1:]):
            s.cone(a, b, ra, rb, k=k, col=c)


def quills(name, items, m="fur"):
    """Great feathers as thin closed solids. items: (foot, direction, face, length, width, bend, colour fn(t) -> rgb, ragged)."""
    Vt, Fc, Ct = [], [], []
    g = np.random.default_rng(len(items))
    longest = max(i[3] for i in items)
    for a, d, face, L, w, bend, col, torn in items:
        st = 5 if L > 0.6 * longest else 4
        a, d, face, bend = V(*a), nrm(V(*d)), V(*face), V(*bend)
        t = np.linspace(0, 1, st)
        p = a + d * (L * t)[:, None] + bend * (t * t)[:, None]
        q = ss(0, 0.22, t) * np.where(t < 0.8, 1, np.sqrt(np.clip(1 - ((t - 0.8) / 0.2) ** 2, 0, 1))) * (1 - torn * g.uniform(0, 0.75, st) * (t > 0.3))
        tt = nrm(np.gradient(p, axis=0))
        sd = nrm(np.cross(tt, np.broadcast_to(face, p.shape)))
        n = nrm(np.cross(sd, tt))
        b0 = len(Vt)
        for i in range(st):
            c = np.asarray(col(t[i]))
            k0 = w * (q[i] * 0.92 + 0.07)
            for pt, k in ((p[i] - sd[i] * k0 * 0.7, 0.8), (p[i] + n[i] * w * 0.13, 1.2), (p[i] + sd[i] * k0 * 1.15, 0.95), (p[i] - n[i] * w * 0.1, 0.85)):
                Vt.append(pt)
                Ct.append(np.clip(c * k, 0, 1))
        for i in range(st - 1):
            for k in range(4):
                x, y = b0 + i * 4 + k, b0 + i * 4 + (k + 1) % 4
                Fc += [(x, y, y + 4), (x, y + 4, x + 4)]
        e = b0 + (st - 1) * 4
        Fc += [(b0, b0 + 2, b0 + 1), (b0, b0 + 3, b0 + 2), (e, e + 1, e + 2), (e, e + 2, e + 3)]
    Vt, Fc = np.array(Vt, np.float32), np.array(Fc)
    ob = S.to_object(name, Vt, Fc, mat(m), np.array(Ct, np.float32), Vt[:, :2] * 4, smooth=False)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return keep(ob)


def bars(base, dark, tip, n=3, seed=0):
    """Colour of a flight feather along its length: dark bars, a darker end."""
    def f(t):
        c = lerp(np.asarray(base), np.asarray(dark), float(ss(0.35, 0.6, math.sin(t * n * math.tau + seed) * 0.5 + 0.5)) * 0.75)
        return lerp(c, np.asarray(tip), float(ss(0.72, 0.95, t)))
    return f


def wing(items, sx, pts, back, k, look, rng, ragged=0.0, prim=10, sec=11, start=0.2):
    """Feathers of a spread wing. pts: shoulder, elbow, wrist, tip; back: where the feathers trail; look: (base, dark, tip, small)."""
    a, b, c, d = (V(sx * p[0], p[1], p[2]) for p in pts)
    back = nrm(V(sx * back[0], back[1], back[2]))
    out = nrm(d - c)
    up = nrm(np.cross(out, back)) * sx
    up = up if up[2] > 0 or abs(up[2]) < 0.5 else -up
    base, dark, tip, small = look
    for i in range(prim):
        f = i / (prim - 1)
        p = lerp(c, d, 0.12 + 0.88 * f)
        an = math.radians(lerp(14, 84, f ** 1.15))
        e = back * math.cos(an) + out * math.sin(an)
        L = k * (0.40 + 0.2 * math.sin(math.pi * (0.22 + 0.62 * f))) * rng.uniform(1 - ragged * 0.35, 1.04)
        items.append((p + up * 0.004 * (i % 2), e, up, L, 0.031 * k * (1.05 - 0.25 * f), up * L * 0.12 + back * L * 0.1 * f, bars(base, dark, tip, 3, i), ragged))
    for i in range(sec):
        f = i / (sec - 1)
        p = lerp(lerp(a, b, start), b, f / 0.35) if f < 0.35 else lerp(b, c, (f - 0.35) / 0.65)
        L = k * (0.30 + 0.06 * f) * rng.uniform(1 - ragged * 0.4, 1.05)
        items.append((p - up * 0.004 * (i % 2), back + out * (0.02 + 0.22 * f), up, L, 0.039 * k, up * L * 0.05 - up * 0.0, bars(base, dark, tip, 2.5, i * 1.3), ragged))
    chain = [lerp(a, b, start), b, c, d]
    for row, (n, L, w, off) in enumerate(((15, 0.23, 0.034, 0.016), (15, 0.165, 0.032, 0.03), (16, 0.12, 0.03, 0.04))):
        for side in (1, -1):
            for i in range(n):
                f = (i + 0.5 * (row % 2)) / n * 2.96
                j = int(f)
                p = lerp(chain[j], chain[j + 1], f - j)
                fan = 0.05 + 0.75 * max(0, f - 1.7)
                l = L * k * (1.15 if f > 2 else 1.0) * rng.uniform(0.88, 1.1)
                cc = np.asarray(small if side > 0 else base) * rng.uniform(0.8, 1.2) * (1.0 + 0.12 * row)
                items.append((p + up * side * off * k - back * (0.012, 0.03, 0.05)[row] * k, back + out * fan, up * side, l, w * k, up * side * l * -0.06, (lambda t, cc=cc: lerp(cc * 0.75, cc * 1.35, t)), ragged * 0.5))
    return a, b, c, d


def moss_fur(name, ob, s, mask, rng, L=0.06, W=0.016, tries=9000, spacing=0.8, pal=MOSS):
    """Short upright moss wherever mask(P, N) says so."""
    return S.fur(name, ob, s, mat("leaf"), lambda P, N: N * 0.2 + V(0, 0.2, -0.6), lambda P, N: (np.where(mask(P, N), L, 0), W), rng, tries=tries, spacing=spacing,
                 lift=0.7, tip=1.6, root=0.55, stations=3, curl=0.6, thick=0.15, pal=pal)


def barky(P, N, c, z0=0.0, moss=0.55, seed=0):
    """Old willow bark: silver on the ridges, black in the cracks, green where the rain sits, wet feet."""
    q = P * V(1, 1, 0.22)
    r = np.abs(fbm(q, 13, 4, seed) - 0.5) * 2
    c = c * (0.55 + 0.75 * fbm(P, 7, 4, seed + 1))[:, None]
    c = mix(c, BARK_D, ss(0.16, 0.02, r) * 0.85)
    c = mix(c, BARK_L, ss(0.3, 0.7, r) * 0.4)
    c = mix(c, MOSS[0] * (0.6 + 0.8 * noise(P, 40))[:, None], ss(0.1, 0.7, N[:, 2] + 0.25 * N[:, 1]) * ss(0.42, 0.56, fbm(P, 3.5, 3, seed + 5)) * moss * 1.5)
    c = mix(c, rgb("#8fa39a"), ss(0.62, 0.68, fbm(P, 9, 2, seed + 8)) * 0.4)  # lichen
    return mix(c, rgb("#1b2a27"), ss(0.4, 0.0, P[:, 2] - z0) * 0.55)


def barkrelief(P, seed=0, k=1.0):
    q = P * V(1, 1, 0.22)
    return k * (0.022 * ss(0.2, 0.0, np.abs(fbm(q, 13, 4, seed) - 0.5) * 2) + (fbm(P, 16, 3, seed) - 0.5) * 0.018)


def toes(s, rng, f, count, L, r, col, a0=0.0, z=0.0):
    """Roots that spread from a foot and dive into the ground."""
    f = V(*f)
    for i in range(count):
        a = a0 + i * math.tau / count + rng.uniform(-0.2, 0.2)
        d = V(math.sin(a), -math.cos(a), 0)
        o = V(d[1], -d[0], 0) * rng.uniform(-0.35, 0.35)
        l = L * rng.uniform(0.75, 1.2)
        g = f * V(1, 1, 0)
        inward = -d[0] * np.sign(f[0])
        if inward > 0.05:  # never as far as the other foot's
            l = min(l, max(0.12, (abs(f[0]) - 0.06 - r * 0.6) / inward))
        s.chain([f + V(0, 0, 0.02), g + d * l * 0.35 + V(0, 0, f[2] * 0.5), g + d * l * 0.7 + o * l * 0.4 + V(0, 0, 0.03), g + d * l + o * l + V(0, 0, -0.03)], [r, r * 0.72, r * 0.45, r * 0.12], k=0.04, col=np.asarray(col) * rng.uniform(0.85, 1.15))


def twigs(tw, rng, c, dirs, l, r, down=0.5):
    """Long fingers: each of three pieces, bending down. Returns their ends."""
    ends = []
    for d, k in dirs:
        d = nrm(V(*d))
        p1 = c + d * l * k * 0.4
        p2 = p1 + nrm(d + V(0, 0, -down * 0.5)) * l * k * 0.33
        p3 = p2 + nrm(d + V(0, 0, -down * 1.3)) * l * k * 0.35
        tw.append(([c, p1, p2, p3], [r, r * 0.72, r * 0.5, 0.002], BARK * 0.8, BARK_D * 2))
        ends.append(p2)
    return ends


# ------------------------------------------------------------------ willow walker

def nearest_tag(hang, tags, p):
    return min(tags, key=lambda t: float(np.linalg.norm((V(*hang[t][1]) - p) * V(1, 1, 0.3))))


def willow_walker():
    rng = np.random.default_rng(12)
    T, tw, s = Tufts(5), [], Sdf()
    T.thin = 1.35
    c, H = PR.WALKER, PR.WALKER_HANG
    limb(s, rng, [(0, 0.1, 0.86), (0.05, 0.16, 1.2), (0.08, 0.15, 1.6), (0.03, 0.05, 2.0), (-0.02, -0.12, 2.32)], [0.27, 0.215, 0.225, 0.24, 0.19], 8, 2.4, BARK, thick=0.36, core=0.8, k=0.025)
    h = V(-0.02, -0.29, 2.4)
    s.ell(h + V(0, 0.07, 0.06), (0.2, 0.22, 0.25), k=0.08, col=BARK)
    s.cone(h + V(0, 0.0, -0.08), h + V(0.0, -0.06, -0.33), 0.15, 0.075, k=0.07, col=BARK)
    # A long sad face: brow, nose of one old branch, hollows.
    for sx in (-1, 1):
        s.chain([h + V(sx * 0.012, -0.175, 0.075), h + V(sx * 0.09, -0.19, 0.075), h + V(sx * 0.21, -0.07, 0.03)], [0.026, 0.036, 0.03], k=0.02, col=BARK)
        s.chain([h + V(sx * 0.15, -0.07, -0.02), h + V(sx * 0.12, -0.12, -0.12), h + V(sx * 0.05, -0.13, -0.28)], [0.035, 0.035, 0.025], k=0.03, col=BARK)
        s.ell(h + V(sx * 0.085, -0.175, 0.012), (0.056, 0.1, 0.026), rot(y=sx * 20), k=0.012, mode="-")
    s.chain([h + V(0, -0.16, 0.12), h + V(0.012, -0.2, 0.0), h + V(-0.006, -0.225, -0.095)], [0.016, 0.022, 0.03], k=0.03, col=BARK)
    for x, y, z0, z1 in ((0.05, -0.17, -0.07, -0.34), (-0.035, -0.18, -0.1, -0.38), (0.0, -0.19, -0.24, -0.42)):  # root hairs over mouth and chin
        s.chain([h + V(x, y, z0), h + V(x * 1.3, y - 0.015, (z0 + z1) / 2), h + V(x * 0.9, y + 0.05, z1)], [0.008, 0.013, 0.006], k=0.012, col=BARK)
    s.ell(h + V(0.01, -0.16, -0.205), (0.085, 0.09, 0.02), rot(y=9), k=0.02, mode="-")
    for sx, a, l in ((1, c["armL"], c["legL"]), (-1, c["armR"], c["legR"])):
        a, l = [V(*p) for p in a], [V(*p) for p in l]
        s.cone((sx * 0.08, 0.06, 1.98), a[0], 0.16, 0.13, k=0.08, col=BARK)
        limb(s, rng, [a[0], lerp(a[0], a[1], 0.5) + V(sx * 0.02, 0.03, 0.05), a[1]], [0.125, 0.092, 0.075], 5, 1.8, BARK, thick=0.42, core=0.75, k=0.018)
        s.ell(a[1], 0.092, k=0.05, col=BARK)
        limb(s, rng, [a[1], lerp(a[1], a[2], 0.5) + V(sx * 0.03, 0.02, 0), a[2]], [0.075, 0.078, 0.055], 5, 1.6, BARK, thick=0.42, core=0.75, k=0.015)
        s.ell(a[2], (0.07, 0.07, 0.065), k=0.04, col=BARK)
        d = nrm(a[3] - a[2])
        u = nrm(np.cross(np.cross(d, V(0, 0, 1)), d))
        x = np.cross(d, u)
        ends = twigs(tw, rng, a[2] + d * 0.03, [(d + x * k * 0.55 + u * 0.12, m) for k, m in ((-1, 0.85), (-0.35, 1.05), (0.35, 1.0), (1.0, 0.8))] + [(d * 0.5 + x * -sx * 1.2 - u * 0.3, 0.6)], 0.52, 0.042, 0.6)
        for e in ends[:4]:
            T.strand(e, (0, 0, -1), rng.uniform(0.3, 0.5), 8 if sx > 0 else 9, 0.5, 0.12, 0.026, 0.06)
        for f in np.linspace(0.05, 0.95, 9):  # sleeves of leaves under the forearm
            q = lerp(a[1], a[2], f) + V(rng.normal(0, 0.03), 0.02, -0.05)
            T.strand(q, (rng.normal(0, 0.4), rng.normal(0, 0.4), -1), (0.3 + 0.42 * math.sin(math.pi * f)) * rng.uniform(0.8, 1.15), 6 if sx > 0 else 7, 0.7, 0.14, 0.03)
        # a leg of several roots twisted together
        limb(s, rng, [V(sx * 0.1, 0.1, 1.04), lerp(l[0], l[1], 0.55) + V(sx * 0.03, 0, 0), l[1]], [0.17, 0.135, 0.11], 5, 1.5, BARK, thick=0.45, core=0.7, k=0.02)
        limb(s, rng, [l[1], lerp(l[1], l[2], 0.5) + V(sx * 0.02, 0.03, 0), l[2]], [0.11, 0.1, 0.105], 5, 1.4, BARK, thick=0.45, core=0.7, k=0.02)
        toes(s, rng, l[2], 7, 0.46, 0.07, BARK, 0.2 * sx)
    # A hole where an owl once lived, a broken bough on the back.
    s.ell((0.1, -0.1, 1.55), (0.06, 0.1, 0.09), rot(y=-12), k=0.04, mode="-")
    s.chain([(0.08, 0.3, 1.75), (0.14, 0.44, 1.95), (0.18, 0.5, 2.12)], [0.075, 0.055, 0.045], k=0.05, col=BARK)
    near = lambda P: ss(0.3, 0.16, np.linalg.norm((P - h - V(0, -0.12, -0.08)) * V(1, 1, 0.62), axis=-1))  # noqa: E731

    def plates(P):
        """Upright splinters the face is carved of: 0 at one edge of a plate, 1 at the other."""
        f = P - h
        return ((np.abs(f[..., 0]) * 24 + 0.05 + 1.3 * (fbm(P * V(1, 1, 0.35), 6, 2, 4) - 0.5) + 0.35 * np.sin(f[..., 2] * 13)) % 1)

    def carve(P):
        a = plates(P)
        grain = np.abs(fbm(P * V(1, 1, 0.13), 34, 3, 7) - 0.5) * 2
        return barkrelief(P, 0, 1.35) * (1 - 0.6 * near(P)) + 0.009 * ss(0.22, 0.02, grain) + near(P) * (0.017 * a - 0.006 + 0.012 * ss(0.12, 0.0, np.minimum(a, 1 - a)))
    s.disp(carve)

    def paint(P, N, cc):
        f = P - h
        cc = barky(P, N, cc)
        grain = np.abs(fbm(P * V(1, 1, 0.13), 34, 3, 7) - 0.5) * 2
        cc = mix(cc, BARK_D, ss(0.24, 0.04, grain) * 0.75)
        cc = mix(cc, BARK_L, ss(0.45, 0.8, grain) * 0.35)
        a = plates(P)
        cc = mix(cc, BARK_D, near(P) * ss(0.16, 0.02, np.minimum(a, 1 - a)) * 0.8) * 1.3
        cc = mix(cc, DARK, np.maximum(C.eye_mask(f, (0.085, -0.14, 0.012), 0.032, 0.062), ss(0.09, 0.05, np.linalg.norm((f - V(0.01, -0.13, -0.205)) * V(0.9, 0.6, 2.4), axis=1))) * 0.92)
        return mix(cc, DARK, ss(0.1, 0.05, np.linalg.norm(P - V(0.1, -0.07, 1.55), axis=1)) * 0.85)
    ob = S.body("trunk", s, mat("bark"), 0.0108, 105000, paint, uv=1.6, ao=0.8)
    slit = [([h + V(sx * x, y, z) for x, y, z in ((0.043, -0.128, 0.024), (0.064, -0.13, 0.018), (0.085, -0.126, 0.01), (0.106, -0.114, 0.002), (0.124, -0.1, -0.006))], [0.002, 0.008, 0.0105, 0.008, 0.002], ICE_L, ICE_L) for sx in (-1, 1)]
    out = [ob, keep(S.spikes("eyes", slit, mat("glow"), 7, 3))]
    # Crown: boughs that rise from the head and bow over, leaves falling from them like hair.
    top, cz = h + V(0, 0.1, 0.18), h + V(0, 0.1, 0.0)
    reach = lambda a: 0.56 - 0.2 * max(0.0, math.cos(a)) ** 2 + 0.06 * math.sin(a * 3 + 1)  # noqa: E731
    dome = lambda a, f: cz + V(math.sin(a) * reach(a) * f, -math.cos(a) * reach(a) * f, 0.14 + 0.42 * math.cos(min(f, 1.15) * 1.25) + 0.05 * math.sin(a * 2))  # noqa: E731
    for i in range(10):
        a = (i + 0.5) * math.tau / 10 + rng.uniform(-0.1, 0.1)
        path = [top - V(0, 0, 0.14), dome(a, 0.3) - V(0, 0, 0.04), dome(a, 0.65), dome(a, 1.05)]
        tw.append((path, [0.055, 0.036, 0.022, 0.004], BARK * 0.9, BARK * 0.6))
    for a, l, t in ((0.9, 0.62, 0.5), (-1.3, 0.5, 0.7), (2.6, 0.7, 0.35), (-2.4, 0.42, 0.6), (0.1, 0.36, 0.3)):  # bare boughs that stick out above
        q = top + V(0, 0, 0.05)
        d = nrm(V(math.sin(a) * t, -math.cos(a) * t, 1))
        m_ = q + d * l * 0.55
        e = m_ + nrm(d + V(math.sin(a + 1) * 0.6, -math.cos(a + 1) * 0.6, 0.2)) * l * 0.5
        tw.append(([q - d * 0.1, q + d * l * 0.25, m_, e], [0.05, 0.036, 0.024, 0.003], BARK, BARK_D * 3))
        tw.append(([m_ - d * 0.03, m_ + nrm(d + V(math.cos(a) * 0.8, math.sin(a) * 0.8, 0)) * l * 0.35], [0.016, 0.002], BARK, BARK_D * 3))
    n = 74
    for i in range(n):
        a, f = i * 2.399963 % math.tau, 0.3 + 0.75 * math.sqrt((i + 0.5) / n)
        q = dome(a, f)
        off = abs((a + math.pi) % math.tau - math.pi)  # 0 = in front
        L = float(np.interp(off, (0, 0.5, 0.75, 1.3, 2.2, 3.15), (0.1, 0.16, 0.75, 1.15, 1.45, 1.2))) * (1.15 if math.sin(a) < 0 else 0.92) * rng.uniform(0.65, 1.15)
        T.strand(q, (math.sin(a), -math.cos(a), 0.3), max(L, 0.16), nearest_tag(H, range(6), q), 1.4, 0.165, 0.031, 0.075)
    for i in range(26):
        a, f = i * 2.399963, 0.1 + 0.5 * math.sqrt((i + 0.5) / 26)
        T.strand(dome(a, f), (math.sin(a), -math.cos(a), 0.8), 0.22, nearest_tag(H, range(6), dome(a, f)), 1.4, 0.16, 0.036, 0.07, light=1.1, wide=0.9)
    for i in range(9):  # roots that hang between the legs
        x = (i - 4) * 0.055
        q = V(x, 0.02 + 0.08 * (i % 2), 0.88)
        tw.append(([q + V(0, 0, 0.1), q + V(x * 0.3, 0.01, -0.08), q + V(x * 0.6 + rng.normal(0, 0.03), 0.03, -0.2 - 0.12 * rng.random())], [0.045, 0.028, 0.003], BARK * 0.8, BARK_D * 2))
    for sx, y, z in ((-0.38, 0.0, 2.82), (0.33, 0.1, 2.88), (0.12, -0.36, 2.92), (-0.15, 0.2, 2.96), (0.38, -0.28, 2.8), (-0.3, -0.3, 2.86)):  # a few pale blossoms
        T.flower((sx, y, z), (sx, y, 1.2), 0.075, tag=nearest_tag(H, range(6), V(sx, y, z)))
    out.append(S.spikes("boughs", tw, mat("bark"), 7, 3))
    # Shelf fungi, pale as the moon.
    fu = Sdf()
    for a, z, r in ((62, 1.25, 0.1), (75, 1.37, 0.075), (52, 1.47, 0.06), (-120, 1.7, 0.1), (-108, 1.82, 0.07)):
        d = V(math.sin(math.radians(a)), -math.cos(math.radians(a)), 0)
        p = S.hit(s, V(0.05, 0.14, z), d, 0.6)
        fu.ell(p + d * r * 0.2, (r, r, r * 0.3), k=0.01, col=rgb("#aebfc4"))
        fu.ell(p + d * r * 0.2 - V(0, 0, r * 0.28), (r * 0.95, r * 0.95, r * 0.25), k=0.01, mode="-")
    out.append(S.body("fungi", fu, mat("skin"), 0.01, 4000, lambda P, N, cc: mix(cc, rgb("#5f7f88"), ss(0.4, 0.8, np.abs(np.sin(np.linalg.norm(P[:, :2], axis=1) * 100))) * 0.5), uv=3))
    out.append(moss_fur("moss", ob, s, lambda P, N: (N[:, 2] > 0.45) & (P[:, 2] > 0.12) & (P[:, 2] < 2.2) & (noise(P, 5, 3) > 0.42), rng, 0.066, 0.024, 14000, 0.85))
    out.append(T.build("leaves"))
    return out


# ------------------------------------------------------------------ elder willow

def gothic(x, z, w, zs, c):
    """Distance to a pointed arch opening: half width w, springing at zs, centres c beyond the middle."""
    x = np.abs(x)
    return np.where(z < zs, x - w, np.sqrt((x + c) ** 2 + (z - zs) ** 2) - (w + c))


def elder_willow():
    rng = np.random.default_rng(33)
    T, tw, s, st = Tufts(9), [], Sdf(), Sdf()
    T.thin = 1.62
    c, H = PR.ELDER, PR.ELDER_HANG
    limb(s, rng, [(0, 0.12, 1.3), (0, 0.17, 1.75), (0, 0.2, 2.3), (0, 0.13, 2.78), (0, 0.02, 3.1)], [0.42, 0.37, 0.47, 0.44, 0.24], 9, 1.7, BARK, thick=0.34, core=0.86, k=0.04)
    # The hollow of the chest, and roots that flow round it.
    zs, w = 2.34, 0.2
    s.fn(lambda P: np.maximum(np.maximum(gothic(P[..., 0], P[..., 2], w + 0.015, zs, 0.2), 1.98 - P[..., 2]), P[..., 1] - 0.16), (-0.24, -0.7, 1.96), (0.24, 0.18, 2.76), k=0.05, mode="-")
    for sx in (-1, 1):
        for k, (r, dx) in enumerate(((0.07, 0.0), (0.06, 0.1), (0.05, 0.19))):
            s.chain([(sx * (0.06 + dx * 0.6), -0.22 - 0.02 * k, 1.42), (sx * (0.17 + dx), -0.27, 1.8), (sx * (0.32 + dx), -0.25 + dx * 0.6, 2.25), (sx * (0.24 + dx * 1.1), -0.27 + dx * 0.6, 2.66), (sx * (0.06 + dx * 1.3), -0.24 + dx * 0.4, 2.92)], [r * 0.8, r, r * 1.1, r, r * 0.6], k=0.04, col=BARK)
    # Head: a long calm mask with closed lids, light under them.
    h = V(0, -0.22, 3.38)
    s.ell(h + V(0, 0.08, 0.1), (0.24, 0.25, 0.32), k=0.1, col=BARK)
    s.ell(h + V(0, -0.02, 0.02), (0.185, 0.18, 0.31), k=0.05, col=BARK_L * 0.9)
    s.cone(h + V(0, -0.03, -0.12), h + V(0, -0.08, -0.33), 0.13, 0.06, k=0.06, col=BARK_L * 0.85)
    face = BARK_L * 0.95
    for sx in (-1, 1):
        s.ell(h + V(sx * 0.088, -0.18, 0.045), (0.064, 0.07, 0.05), rot(y=sx * 14), k=0.025, mode="-")
        s.ell(h + V(sx * 0.086, -0.145, 0.05), (0.05, 0.045, 0.038), rot(y=sx * 14), k=0.008, col=face)
        s.chain([h + V(sx * 0.012, -0.195, 0.08), h + V(sx * 0.09, -0.185, 0.13), h + V(sx * 0.18, -0.09, 0.17), h + V(sx * 0.17, 0.04, 0.42)], [0.024, 0.03, 0.036, 0.055], k=0.025, col=BARK)
        s.chain([h + V(sx * 0.15, -0.1, -0.02), h + V(sx * 0.115, -0.145, -0.1), h + V(sx * 0.045, -0.14, -0.27)], [0.04, 0.036, 0.022], k=0.04, col=face)
    s.chain([h + V(0, -0.19, 0.11), h + V(0, -0.225, 0.0), h + V(0, -0.24, -0.09)], [0.02, 0.026, 0.028], k=0.025, col=face)
    s.chain([h + V(-0.05, -0.175, -0.178), h + V(0, -0.2, -0.168), h + V(0.05, -0.175, -0.178)], [0.005, 0.011, 0.005], k=0.012, mode="-")
    s.cone(h + V(-0.025, -0.17, -0.2), h + V(0.025, -0.17, -0.2), 0.02, k=0.02, col=face)
    ends = {}
    for sx, a, l in ((1, c["armL"], c["legL"]), (-1, c["armR"], c["legR"])):
        a, l = [V(*p) for p in a], [V(*p) for p in l]
        s.cone((sx * 0.2, 0.1, 2.76), a[0], 0.3, 0.22, k=0.14, col=BARK)
        limb(s, rng, [a[0], lerp(a[0], a[1], 0.5) + V(sx * 0.04, 0.04, 0.09), a[1]], [0.2, 0.145, 0.115], 6, 1.7, BARK, thick=0.42, core=0.75, k=0.025)
        s.ell(a[1], 0.14, k=0.07, col=BARK)
        limb(s, rng, [a[1], lerp(a[1], a[2], 0.5) + V(sx * 0.04, 0.02, 0), a[2]], [0.115, 0.115, 0.075], 6, 1.6, BARK, thick=0.42, core=0.75, k=0.02)
        s.ell(a[2], (0.1, 0.1, 0.09), k=0.05, col=BARK)
        d = nrm(a[3] - a[2])
        if sx > 0:
            u = nrm(np.cross(np.cross(d, V(0, 0, 1)), d))
            x = np.cross(d, u)
            ends[sx] = twigs(tw, rng, a[2] + d * 0.03, [(d + x * k * 0.5 + u * 0.15, m) for k, m in ((-1, 0.85), (-0.35, 1.05), (0.35, 1.0), (1.0, 0.8))] + [(d * 0.5 - x * 1.2 - u * 0.3, 0.6)], 0.82, 0.058, 0.45)
        else:  # the open hand, palm up, a light blossom over it
            m_ = a[2] + d * 0.12
            for k in range(6):
                an = (k - 2.5) * 0.52
                o = V(math.sin(an) * 0.9, -math.cos(an), 0) if k < 6 else V(0, 1, 0)
                q1 = m_ + o * 0.24 + V(0, 0, -0.01)
                q2 = q1 + o * 0.13 + V(0, 0, 0.1)
                tw.append(([a[2] - d * 0.03, m_ + o * 0.08 - V(0, 0, 0.03), q1, q2, q2 + o * 0.0 + V(0, 0, 0.13)], [0.06, 0.05, 0.038, 0.026, 0.003], BARK * 0.85, BARK_D * 2))
            s.ell(m_ + V(0, 0, -0.02), (0.11, 0.11, 0.05), k=0.04, col=BARK)
            palm = m_ + V(0, -0.03, 0.1)
        for f in np.linspace(0.02, 0.98, 17):  # sleeves of leaves
            q = lerp(a[1], a[2], f) + V(rng.normal(0, 0.05), 0.02, -0.07)
            T.strand(q, (rng.normal(0, 0.4), rng.normal(0, 0.4), -1), (0.55 + 0.75 * math.sin(math.pi * min(1, f * 0.9 + 0.1))) * rng.uniform(0.75, 1.15), 8 if sx > 0 else 9, 1.2, 0.19, 0.04, 0.09)
        limb(s, rng, [V(sx * 0.14, 0.12, 1.55), lerp(l[0], l[1], 0.55) + V(sx * 0.04, 0, 0), l[1]], [0.27, 0.21, 0.165], 6, 1.4, BARK, thick=0.44, core=0.72, k=0.03)
        limb(s, rng, [l[1], lerp(l[1], l[2], 0.5) + V(sx * 0.03, 0.03, 0), l[2]], [0.165, 0.15, 0.155], 6, 1.3, BARK, thick=0.44, core=0.72, k=0.03)
        toes(s, rng, l[2], 9, 0.72, 0.1, BARK, 0.2 * sx)
    crown_ = h + V(0, 0.16, 0.3)
    for i in range(13):
        a = (i + 0.5) * math.tau / 13
        d = V(math.sin(a), -math.cos(a), 0)
        s.chain([crown_ + d * 0.06 - V(0, 0, 0.2), crown_ + d * 0.15 + V(0, 0, 0.02), crown_ + d * (0.24 - 0.05 * max(0.0, math.cos(a))) + V(0, 0, 0.36)], [0.09, 0.07, 0.05], k=0.04, col=BARK * rng.uniform(0.8, 1.15))
    for sx in (-1, 1):  # a root plait on each side of the face
        s.chain([h + V(sx * 0.22, 0.02, 0.22), h + V(sx * 0.225, -0.02, -0.05), h + V(sx * 0.17, -0.02, -0.33), h + V(sx * 0.2, 0.0, -0.55)], [0.05, 0.045, 0.045, 0.05], k=0.03, col=BARK)
    fz = lambda P: ss(0.18, 0.4, np.linalg.norm((P - h - V(0, -0.12, -0.04)) * V(1, 1, 0.65), axis=-1))  # noqa: E731
    s.disp(lambda P: barkrelief(P * 0.75, 3, 1.35) * fz(P) + (fbm(P, 22, 2) - 0.5) * 0.007)
    lamp = V(0, -0.13, 2.33)

    def paint(P, N, cc):
        f = P - h
        cc = lerp(cc * (0.75 + 0.45 * fbm(P * V(1, 1, 0.3), 24, 3))[:, None], barky(P, N, cc, 0, 0.6, 3), fz(P)[:, None])
        lid = C.eye_mask(f, (0.088, -0.19, 0.045), 0.04, 0.075)
        cc = mix(cc, BARK_D * 1.5, lid * 0.55)
        cc = mix(cc, DARK, ss(0.035, 0.012, np.linalg.norm((f - V(0, -0.2, -0.175)) * V(0.5, 0.5, 1.6), axis=1)) * 0.8)
        inside = ss(0.0, -0.05, gothic(P[:, 0], P[:, 2], w, zs, 0.2)) * (P[:, 2] > 1.95) * (P[:, 1] < 0.2)
        lit = np.exp(-(np.linalg.norm(P - lamp, axis=1) / 0.24) ** 2)
        cc = mix(cc, rgb("#2b4c58"), inside * 0.75)
        return mix(cc, rgb("#6fb4cc"), inside * lit * 0.8)
    ob = S.body("trunk", s, mat("bark"), 0.02, 80000, paint, uv=1.1, ao=0.8)
    out = [ob]
    # What she grew round: the pointed arch of a small Moon shrine, a lantern under it.
    blocks = []
    for sx in (-1, 1):
        for z0, z1 in ((1.98, 2.155), (2.165, 2.335)):
            blocks.append((V(sx * (w + 0.045), -0.3, (z0 + z1) / 2), (0.05, 0.1, (z1 - z0) / 2 - 0.006), 0.0))
        for a0, a1 in ((2, 27), (30, 52)):
            am = math.radians((a0 + a1) / 2)
            R_ = w + 0.2 + 0.045
            blocks.append((V(sx * (-0.2 + R_ * math.cos(am)), -0.3, zs + R_ * math.sin(am)), (0.05, 0.1, R_ * math.radians(a1 - a0) / 2 - 0.005), -sx * math.degrees(am)))
    for p, hh, ry in blocks:
        st.box(p + V(0, rng.uniform(-0.015, 0.015), 0), hh, rot(y=ry, x=rng.uniform(-3, 3), z=rng.uniform(-4, 4)), round=0.006, k=0.001, col=MOON * rng.uniform(0.75, 1.1))
    st.box((0, -0.31, zs + 0.405), (0.062, 0.115, 0.085), rot(y=3), round=0.014, k=0.001, col=MOON)
    st.box((0, -0.24, 1.955), (0.3, 0.17, 0.035), rot(y=-2), round=0.012, k=0.001, col=MOON * 0.95)
    st.box((0, -0.22, 2.02), (0.13, 0.12, 0.05), rot(z=4), round=0.012, k=0.004, col=MOON * 0.9)
    st.ell((-0.018, -0.425, zs + 0.41), (0.032, 0.03, 0.045), k=0.004, mode="-")
    for p, r_, yy in (((-0.42, 0.34, 2.98), (0.13, 0.12, 0.1), 24), ((-0.2, 0.52, 2.55), (0.15, 0.1, 0.12), -14), ((0.3, 0.45, 2.2), (0.12, 0.1, 0.15), 9)):  # more of it, lifted on her back
        st.box(p, r_, rot(x=yy * 0.6, y=yy, z=yy * 1.4), round=0.018, k=0.001, col=MOON * rng.uniform(0.8, 1.0))
    st.disp(lambda P: (fbm(P, 24, 3) - 0.5) * 0.013 + 0.012 * ss(0.03, 0.0, np.abs(fbm(P, 6, 3, 9) - 0.5)))

    def moon(P, N, cc):
        cc = cc * (0.65 + 0.6 * fbm(P, 12, 4))[:, None]
        cc = mix(cc, MOON_D * 0.5, ss(0.03, 0.0, np.abs(fbm(P, 6, 3, 9) - 0.5)) * 0.7)
        return mix(cc, MOSS[1] * 0.8, ss(0.3, 0.8, N[:, 2]) * ss(0.45, 0.6, noise(P, 9, 4)) * 0.8)
    out.append(S.body("shrine", st, mat("stone"), 0.008, 16000, moon, uv=3))
    ln, hood = [], Sdf()
    for i in range(6):
        a = i * math.tau / 6
        o = V(math.sin(a), -math.cos(a), 0)
        ln.append(([lamp + o * 0.075 + V(0, 0, -0.15), lamp + o * 0.115 + V(0, 0, -0.04), lamp + o * 0.115 + V(0, 0, 0.05), lamp + o * 0.05 + V(0, 0, 0.14)], [0.0085] * 4, rgb("#8d999b"), rgb("#6a8f88")))
    ln.append(([lamp + V(0, 0, 0.2), lamp + V(0, 0.0, 0.28), lamp + V(0, 0.02, 0.37)], [0.012, 0.008, 0.008], rgb("#6a8f88"), rgb("#4d5c5c")))
    hood.cone(lamp + V(0, 0, 0.125), lamp + V(0, 0, 0.215), 0.085, 0.012, k=0.01, col=rgb("#8d999b"))
    hood.ell(lamp + V(0, 0, 0.12), (0.115, 0.115, 0.018), k=0.02, col=rgb("#6a8f88"))
    hood.ell(lamp + V(0, 0, -0.155), (0.095, 0.095, 0.022), k=0.02, col=rgb("#6a8f88"))
    hood.cone(lamp + V(0, 0, -0.16), lamp + V(0, 0, -0.25), 0.03, 0.045, k=0.02, col=rgb("#8d999b"))
    out += [S.spikes("cage", ln, mat("silver"), 5, 2), S.body("hood", hood, mat("silver"), 0.006, 3000, lambda P, N, cc: cc * (0.55 + 0.8 * fbm(P, 30, 3))[:, None], uv=5)]
    out.append(S.eyes("lantern", [(lamp, 0.088, ICE), (lamp + V(0, -0.03, 0.0), 0.07, ICE_L)], mat("glow"), 20))
    lids = []
    for sx in (-1, 1):  # light under the closed lids, a crescent on the keystone
        q = [h + V(sx * (0.088 + x), -0.196 + abs(x) * 0.5, 0.027 - 0.006 * (1 - (x / 0.045) ** 2) + sx * 0.0) for x in np.linspace(-0.042, 0.042, 5)]
        lids.append((q, [0.002, 0.0085, 0.011, 0.0085, 0.002], ICE_L, ICE_L))
    q = [V(-0.018 + 0.036 * math.cos(a), -0.428, zs + 0.41 + 0.045 * math.sin(a)) for a in np.linspace(-1.9, 1.9, 7)]
    lids.append((q, [0.002, 0.008, 0.011, 0.012, 0.011, 0.008, 0.002], ICE, ICE))
    out.append(keep(S.spikes("lids", lids, mat("glow"), 5, 2)))
    # Crown: boughs in a wide dome, tall bare ones inside it with a light at each tip.
    top, cy = h + V(0, 0.16, 0.3), 0.1
    beads = []
    reach = lambda a: 1.38 - 0.72 * max(0.0, math.cos(a)) ** 1.5 + 0.12 * max(0.0, -math.cos(a))  # noqa: E731
    dome = lambda a, f: V(math.sin(a) * reach(a) * f, cy - math.cos(a) * reach(a) * f, 3.84 + 0.66 * math.cos(min(f, 1.12) * 1.32) + 0.05 * math.sin(a * 3) + 0.07 * max(0.0, math.cos(a)))  # noqa: E731
    for i in range(13):
        a = (i + 0.5) * math.tau / 13 + rng.uniform(-0.08, 0.08)
        d = V(math.sin(a), -math.cos(a), 0)
        path = [lerp(top, dome(a, 0.3), 0.45), dome(a, 0.32) - V(0, 0, 0.05), dome(a, 0.55) - V(0, 0, 0.03), dome(a, 0.8), dome(a, 1.04)]
        tw.append((path, [0.06, 0.056, 0.042, 0.026, 0.005], BARK * 0.95, BARK * 0.6))
        for f, sg in ((0.5, 1), (0.62, -1), (0.75, 1)):
            q = dome(a, f)
            e = dome(a + sg * 0.26, min(1.0, f + 0.24))
            tw.append(([q, lerp(q, e, 0.5) + V(0, 0, 0.05), e], [0.03, 0.02, 0.003], BARK * 0.8, BARK * 0.6))
    n = 150
    for i in range(n):
        a = i * 2.399963 % math.tau
        f = 0.34 + 0.68 * math.sqrt((i + 0.5) / n)
        p = dome(a, f) + V(0, 0, -0.02)
        fc = math.cos(a)  # 1 = in front
        L = float(np.interp(fc, (-1, -0.4, 0.2, 0.62, 1), (2.35, 2.0, 1.35, 0.7, 0.32))) * (0.55 + 0.45 * f) * rng.uniform(0.7, 1.12)
        if abs(p[0]) < 0.4 and p[1] < -0.1:
            L = min(L, 0.34)
        tag = nearest_tag(H, range(8), p)
        q = T.strand(p, (math.sin(a) * 1.2, -math.cos(a) * 1.2, 0.35), L, tag, 2.0, 0.21, 0.046, 0.098, turn=0.35)
        if i % 5 == 0 and L > 0.4:
            beads.append((q[-1] + V(0, 0, -0.045), 0.03, ICE_L))
            if L > 1.2:
                beads.append((q[len(q) // 2] + V(0.02, -0.03, 0), 0.022, ICE))
    for i in range(46):  # the top is closed with short leaves
        a, f = i * 2.399963, 0.14 + 0.6 * math.sqrt((i + 0.5) / 46)
        p = dome(a, f)
        T.strand(p, (math.sin(a), -math.cos(a), 0.5), 0.3, nearest_tag(H, range(8), p), 2.0, 0.2, 0.05, 0.085, light=1.15, wide=0.9)
    lights = []
    lamp_ = lambda e, u, k: lights.extend(((e + u * 0.03 * k, 0.03 * k, ICE_L), (e + u * 0.062 * k, 0.019 * k, ICE_L)))  # noqa: E731
    for i in range(7):  # the crown itself: bare silver boughs, a small light on every tip
        a = (i - 3) * 0.47
        d = nrm(V(math.sin(a) * 1.0, 0.16 - 0.3 * math.cos(a), 0.0)) * min(1.0, 0.25 + 0.3 * abs(i - 3))
        k = 1.12 - 0.11 * abs(i - 3)
        path = [top - V(0, 0, 0.05), top + d * 0.3 + V(0, 0, 0.45 * k), top + d * 0.62 + V(0, 0, 0.95 * k), top + d * 0.6 + V(0, 0, 1.5 * k)]
        q = S.spline(path, 4)
        tw.append((path, [0.06, 0.044, 0.028, 0.005], BARK_L * 0.75, BARK_L * 1.1))
        lamp_(path[-1], V(0, 0, 1), 1.15)
        for f, sg, l in ((7, 1, 0.42), (9, -1, 0.32)):
            o = nrm(V(sg * 0.8 + 0.5 * math.sin(a), -0.2, 0.9))
            e = q[f] + o * l * k + V(0, 0, 0.08)
            tw.append(([q[f], q[f] + o * l * 0.5 * k - V(0, 0, 0.02), e], [0.022, 0.016, 0.003], BARK_L * 0.75, BARK_L * 1.1))
            lamp_(e, V(0, 0, 1), 0.8)
    out.append(keep(S.eyes("crownlights", lights, mat("glow"), 6)))
    out.append(keep(S.eyes("beads", beads, mat("glow"), 6)))
    T.flower(palm, (0, 0, 1), 0.17, petals=7, cup=0.5)
    out.append(S.eyes("handlight", [(palm + V(0, 0, 0.09), 0.045, ICE_L)], mat("glow"), 18))
    # A gown of leaves over the roots, open in front; a beard of pale lichen.
    for i in range(64):
        a = lerp(-2.62, 2.62, i / 63) + math.pi
        d = V(math.sin(a), -math.cos(a), 0)
        k = i % 2
        p = V(0, 0.15, 1.5 + 0.42 * k + rng.uniform(-0.08, 0.08)) + d * V(0.4 + 0.05 * k, 0.38, 0)
        T.strand(p, d * 0.55 + V(0, 0, -1), rng.uniform(0.95, 1.4) + 0.2 * k, nearest_tag(H, (10, 11, 12), p), 1.3, 0.19, 0.036, 0.088, light=0.85 + 0.15 * k, turn=0.5)
    for i in range(15):  # roots that never reached the ground
        a = lerp(-2.9, 2.9, i / 14) + (math.pi if i % 2 else 0) * 0
        d = V(math.sin(a), -math.cos(a), 0)
        p = V(0, 0.12, 1.42) + d * V(0.3, 0.3, 0)
        l = rng.uniform(0.5, 0.85) * (0.75 if abs(a) < 0.7 else 1)
        tw.insert(0, ([p + V(0, 0, 0.12), p + d * 0.08 + V(0, 0, -l * 0.35), p + d * 0.05 + V(rng.normal(0, 0.04), 0, -l * 0.7), p + d * 0.1 + V(rng.normal(0, 0.05), 0, -l)], [0.075, 0.055, 0.034, 0.004], BARK * 0.75, BARK_D * 2))
    pale = [rgb(x) for x in ("#9fb5ad", "#b7c7c0", "#86a19b")]
    for i in range(15):
        x = (i - 7) / 7
        T.strand(h + V(x * 0.1, -0.12 - 0.05 * (1 - x * x), -0.27 - 0.05 * (1 - abs(x))), (x * 0.3, -0.25, -1), rng.uniform(0.2, 0.42) * (1.15 - 0.5 * abs(x)), 13, 0.5, 0.11, 0.02, 0.045, pale)
    out.append(keep(S.spikes("boughs", tw, mat("bark"), 4, 2)))
    # Shoulders of moss with small white blossoms.
    out.append(moss_fur("moss", ob, s, lambda P, N: (N[:, 2] > 0.35) & (P[:, 2] > 2.35) & (P[:, 2] < 3.12) & (np.abs(P[:, 0]) < 1.0) & (np.abs(P[:, 0]) > 0.16) & (noise(P, 4, 3) > 0.33), rng, 0.095, 0.036, 14000, 0.8))
    for x, y in ((0.5, -0.12), (0.62, 0.05), (0.4, 0.1), (0.78, 0.02), (-0.46, -0.1), (-0.6, 0.08), (-0.75, 0.1), (-0.36, 0.05), (0.3, -0.14)):
        p = S.hit(s, (x, y, 2.4), (0, 0, 1), 0.9)
        T.flower(p + V(0, 0, 0.06), (x * 0.3, -0.35, 1), 0.085)
    out.append(T.build("leaves"))
    return out


# ------------------------------------------------------------------ crystal crab

def crystals(name, items, m="crystal"):
    """Six-sided crystals with cut tips. items: (foot, direction, length, radius, colour at the foot, colour at the tip)."""
    g = np.random.default_rng(len(items))
    Vt, Fc, Ct = [], [], []
    for p, d, L, r, c0, c1 in items:
        p, d = V(*p), nrm(V(*d))
        x = nrm(np.cross(d, V(0.31, 0.2, 0.93) if abs(d[2]) < 0.9 else V(1, 0.2, 0)))
        y = np.cross(d, x)
        a = np.arange(6) * math.tau / 6 + g.uniform(0, 1)
        k = g.uniform(0.72, 1.2, 6)
        o = (x[None] * np.cos(a)[:, None] + y[None] * np.sin(a)[:, None]) * k[:, None] * r
        cut = L * (0.72 + 0.1 * g.uniform(-1, 1, 6))
        low, mid, top = p + o * 0.8, p + o + d * cut[:, None], p + d * L + o[0] * 0.2
        waist = p + o * 1.04 + d * (L * 0.36)
        for i in range(6):
            j, sh = (i + 1) % 6, g.uniform(0.72, 1.25)
            cw, cm = lerp(c0, c1, 0.2) * sh, lerp(c0, c1, 0.62) * sh
            for tri, cc in (((low[i], low[j], waist[j]), (c0 * sh, c0 * sh, cw)), ((low[i], waist[j], waist[i]), (c0 * sh, cw, cw)), ((waist[i], waist[j], mid[j]), (cw, cw, cm)), ((waist[i], mid[j], mid[i]), (cw, cm, cm)), ((mid[i], mid[j], top), (cm, cm, c1 * 1.2))):
                Fc.append((len(Vt), len(Vt) + 1, len(Vt) + 2))
                Vt += list(tri)
                Ct += list(cc)
    Vt = np.array(Vt, np.float32)
    return keep(S.to_object(name, Vt, np.array(Fc), mat(m), np.clip(np.array(Ct, np.float32), 0, 1), Vt[:, :2], smooth=False))


def crystal_crab():
    rng = np.random.default_rng(71)
    C.MATS["shell"] = ("chitin", 0.66, 0.0, 0.0, False)  # dull and dry, not lacquered
    top, rim, pale, dark, joint = rgb("#3a4d54"), rgb("#8ba39f"), rgb("#a8ada0"), rgb("#101d24"), rgb("#7d86a0")
    s, sp, T = Sdf(), [], Tufts(31)
    spike = lambda p, d, l, r, c0=top, c1=rim: sp.append(([V(*p) - nrm(V(*d)) * r, V(*p) + nrm(V(*d)) * l * 0.5, V(*p) + nrm(V(*d)) * l + V(0, 0, 0.008)], [r, r * 0.6, 0.002], c0, c1))  # noqa: E731
    # Shell: wide, domed, a sharp rim with teeth, pale belly under it.
    s.ell((0, -0.04, 0.55), (0.6, 0.36, 0.215), k=0.03, col=top)
    s.ell((0, 0.14, 0.56), (0.47, 0.32, 0.2), k=0.12, col=top)
    s.ell((0, -0.09, 0.525), (0.635, 0.35, 0.07), k=0.03, col=rim * 0.8)
    s.ell((0.24, 0.0, 0.67), (0.17, 0.2, 0.09), k=0.08, col=top, sym=True)
    s.ell((0, 0.12, 0.7), (0.15, 0.17, 0.08), k=0.08, col=top)
    s.ell((0, 0.03, 0.44), (0.46, 0.34, 0.12), k=0.04, col=pale)
    for a in (-1.62, -1.38, -1.16, -0.94, -0.72, -0.52):
        for sx in (-1, 1):
            p = V(sx * -math.sin(a) * 0.615, -0.09 - math.cos(a) * 0.34, 0.53)
            spike(p, (sx * -math.sin(a), -math.cos(a) * 0.8 - 0.15, 0.12), 0.1 if a > -1.5 else 0.15, 0.036)
    # Face: eye sockets, two doors of the mouth, short feelers.
    s.ell((0.13, -0.41, 0.6), (0.055, 0.06, 0.045), k=0.02, mode="-", sym=True)
    s.cone((0.0, -0.4, 0.6), (0.0, -0.44, 0.57), 0.035, 0.025, k=0.03, col=rim)
    for sx in (-1, 1):  # the mouth: two flat shut doors, a small palp beside each
        s.ell((sx * 0.047, -0.392, 0.484), (0.043, 0.026, 0.058), rot(x=-14), k=0.004, col=rim * 0.6)
        s.chain([(sx * 0.105, -0.36, 0.44), (sx * 0.118, -0.4, 0.49), (sx * 0.085, -0.415, 0.525)], [0.02, 0.017, 0.007], k=0.004, col=top * 1.2)
    ey = []
    for sx in (-1, 1):
        a, b = V(sx * 0.12, -0.4, 0.6), V(sx * 0.155, -0.455, 0.735)
        s.chain([a, lerp(a, b, 0.6) + V(sx * 0.008, 0, 0), b], [0.027, 0.02, 0.028], k=0.01, col=joint)
        ey.append((b + V(0, -0.002, 0.016), 0.029, rgb("#070c0f")))
        sp.append(([V(sx * 0.05, -0.42, 0.57), V(sx * 0.09, -0.52, 0.66), V(sx * 0.17, -0.62, 0.7)], [0.012, 0.008, 0.001], joint, dark))
    # Legs: flat long joints, pale at the knees, dark needles for feet.
    for sx in (-1, 1):
        for i, (hip, knee, shin, tip) in enumerate(PR.crab_legs(sx)):
            hip, knee, shin, tip = (V(*p) for p in (hip, knee, shin, tip))
            f = nrm(np.cross(knee - hip, V(0, 0, 1)))
            k = 0.92 if i == 3 else 1.0
            s.cone(hip * V(0.8, 0.9, 0.98), hip, 0.085, 0.066, k=0.03, col=pale * 0.8)
            s.ell(hip, 0.06, k=0.01, col=joint)
            s.chain([lerp(hip, knee, 0.05), lerp(hip, knee, 0.5) + V(0, 0, 0.018), lerp(hip, knee, 0.95)], [0.052 * k, 0.078 * k, 0.062 * k], k=0.01, col=top * 1.1, squash=(tuple(f), 0.66))
            s.ell(knee, 0.047 * k, k=0.012, col=joint)
            s.chain([lerp(knee, shin, 0.12), lerp(knee, shin, 0.6), lerp(knee, shin, 0.95)], [0.045 * k, 0.057 * k, 0.045 * k], k=0.01, col=top * 1.25, squash=(tuple(f), 0.7))
            s.ell(shin, 0.034 * k, k=0.01, col=joint)
            m = lerp(shin, tip, 0.5) + V(sx * 0.03, 0, 0.0)
            sp.append(([lerp(shin, tip, -0.02), m, tip + V(0, 0, -0.012)], [0.037 * k, 0.03 * k, 0.001], top * 1.3, dark))
            for q in (0.35, 0.62, 0.88):
                spike(lerp(hip, knee, q) + V(0, 0, 0.055), (sx * 0.5, 0, 1), 0.05, 0.014)
    # Claws.
    for q, sx in (("L", 1), ("R", -1)):
        k = PR.CRAB_CLAW[q]
        a, b, w = (V(sx * p[0], p[1], p[2]) for p in PR.CRAB_ARM)
        s.cone(a * V(0.72, 0.8, 1), a, 0.1, 0.08, k=0.03, col=pale * 0.8)
        s.ell(a, 0.075, k=0.01, col=joint)
        s.chain([lerp(a, b, 0.1), lerp(a, b, 0.55) + V(0, 0, 0.02), lerp(a, b, 0.92)], [0.075, 0.1, 0.092], k=0.012, col=top * 1.1)
        s.ell(b, 0.078, k=0.012, col=joint)
        s.chain([lerp(b, w, 0.14), lerp(b, w, 0.55) + V(sx * 0.02, 0, 0.015), lerp(b, w, 0.88)], [0.085, 0.108, 0.085], k=0.012, col=top * 1.1)
        s.ell(w, 0.062 + 0.012 * k, k=0.012, col=joint)
        for t in (0.35, 0.7):
            spike(lerp(b, w, t) + V(sx * 0.1, 0, 0.03), (sx, -0.3, 0.4), 0.09, 0.026)
        c = w + V(sx * 0.01, -0.19 * k, 0)
        s.ell(c, V(0.155, 0.2, 0.118) * k, rot(z=sx * 6), k=0.02, col=top * 1.15)
        s.ell(c + V(sx * 0.02, 0.0, -0.035 * k), V(0.13, 0.18, 0.09) * k, k=0.03, col=pale)
        f0 = c + V(sx * 0.07 * k, -0.12 * k, -0.005)
        s.chain([f0, f0 + V(sx * 0.055, -0.13, 0.0) * k, f0 + V(sx * 0.03, -0.26, 0.0) * k, f0 + V(-sx * 0.055, -0.37, -0.005) * k], [0.085 * k, 0.066 * k, 0.048 * k, 0.012 * k], k=0.02, col=lerp(top, rim, 0.45))
        g0 = V(*PR.crab_finger(q))
        mv = [g0 + V(0, 0.03, 0) * k, g0 + V(-sx * 0.055, -0.09, 0.012) * k, g0 + V(-sx * 0.045, -0.21, 0.008) * k, g0 + V(sx * 0.04, -0.315, -0.005) * k]
        s2 = Sdf()
        s2.chain(mv, [0.058 * k, 0.06 * k, 0.045 * k, 0.011 * k], k=0.015, col=lerp(top, rim, 0.6))
        s2.disp(lambda P: (fbm(P, 24, 3) - 0.5) * 0.012)
        sp += [([p + V(e * 0.02 * k, 0, 0), p + V(e * (0.045 + h_) * k, -0.004, 0), p + V(e * (0.062 + h_ * 1.6) * k, -0.01, 0)], [0.024 * k, 0.017 * k, 0.004], rim, pale * 1.1)
               for path, e in ((S.spline([f0, f0 + V(sx * 0.055, -0.13, 0.0) * k, f0 + V(sx * 0.03, -0.26, 0.0) * k, f0 + V(-sx * 0.055, -0.37, -0.005) * k], 4)[3:10:2], -sx), (S.spline(mv, 4)[4:11:2], sx)) for p, h_ in zip(path, (0.004, 0.012, 0.004, 0.0))]
        fin = S.body("finger" + q, s2, mat("shell"), 0.007, 6000, lambda P, N, cc: mix(cc * (0.6 + 0.7 * fbm(P, 12, 3))[:, None], dark, ss(-0.17 * k, -0.33 * k, P[:, 1] - g0[1]) * 0.85), uv=4)
        T_ = fin if q == "L" else (T_, fin)
        spike(c + V(sx * 0.08 * k, 0.05, 0.09 * k), (sx * 0.4, 0.2, 1), 0.07 * k, 0.024 * k)
        spike(c + V(sx * 0.11 * k, -0.06 * k, 0.07 * k), (sx * 0.7, 0, 0.8), 0.06 * k, 0.022 * k)
    groove = lambda P: np.minimum(np.abs(np.abs(P[..., 0]) - 0.13 - 0.35 * np.maximum(P[..., 1] - 0.02, 0) - 0.5 * np.maximum(-P[..., 1] - 0.05, 0)), np.abs(P[..., 1] - 0.02 - 0.5 * P[..., 0] ** 2) + 0.6 * np.maximum(np.abs(P[..., 0]) - 0.4, 0))  # noqa: E731
    onback = lambda P: ss(0.58, 0.64, P[..., 2]) * (np.abs(P[..., 0]) < 0.6) * (P[..., 1] > -0.38) * (P[..., 1] < 0.48)  # noqa: E731

    def skin(P):
        wart = ss(0.62, 0.86, noise(P, 30, 5)) + 0.6 * ss(0.62, 0.86, noise(P, 55, 2))
        return 0.02 * ss(0.035, 0.0, groove(P)) * onback(P) - 0.009 * wart * ss(0.47, 0.58, P[..., 2]) + (fbm(P, 9, 3) - 0.5) * 0.02
    s.disp(skin)

    def paint(P, N, cc):
        n = fbm(P, 5, 4, 3)
        cc = cc * (0.62 + 0.75 * fbm(P, 11, 4))[:, None]
        b = onback(P)
        cc = mix(cc, rgb("#4b6469"), b * ss(0.48, 0.62, n) * 0.6)
        wart = ss(0.62, 0.86, noise(P, 30, 5))
        cc = mix(cc, rgb("#5f7070"), wart * 0.5)
        li = ss(0.56, 0.62, fbm(P, 8, 4, 12)) * ss(0.35, 0.75, noise(P, 70, 3))
        cc = mix(cc, rgb("#6a7a5e"), li * ss(0.1, 0.6, N[:, 2]) * 0.75)  # lichen
        cc = mix(cc, rgb("#3a362c") * (0.7 + 0.6 * noise(P, 50))[:, None], ss(0.5, 0.6, fbm(P, 6, 4, 21)) * ss(0.5, -0.4, N[:, 2]) * 0.8)  # dry mud
        cc = mix(cc, dark, b * ss(0.03, 0.0, groove(P)) * 0.75)
        for q, sx in (("L", 1), ("R", -1)):
            k = PR.CRAB_CLAW[q]
            cc = mix(cc, dark, (P[:, 0] * sx > 0.4) * ss(-1.33, -1.5, (P[:, 1] + 0.86) / k - 0.86) * 0.9)
        cc = mix(cc, MOSS[1] * (0.7 + 0.6 * noise(P, 40))[:, None], ss(0.3, 0.8, N[:, 2]) * ss(0.5, 0.62, fbm(P, 3.3, 3, 9)) * ss(0.02, 0.2, P[:, 1]) * b)
        return mix(cc, rgb("#1c2a26"), ss(0.3, 0.05, P[:, 2]) * 0.5)
    ob = S.body("crab", s, mat("shell"), 0.0105, 110000, paint, uv=3, width=0.012, ao=0.8)
    # Crystals: one great cluster on its back, smaller ones on the shoulder and on the great claw; the small ones at their feet hold the light.
    cd, ct = rgb("#081c26"), rgb("#6fafc0")
    big, small = [], []
    at = lambda x, y: S.hit(s, (x, y, 0.5), (0, 0, 1), 0.6) - V(0, 0, 0.035)  # noqa: E731
    for x, y, dx, dy, L, r in ((-0.05, 0.1, -0.1, 0.22, 0.66, 0.088), (0.09, 0.14, 0.32, 0.3, 0.52, 0.07), (-0.17, 0.16, -0.5, 0.3, 0.46, 0.066), (0.0, 0.24, 0.02, 0.7, 0.44, 0.06), (0.03, -0.01, 0.18, -0.25, 0.38, 0.055),
                               (-0.15, 0.02, -0.55, -0.15, 0.32, 0.05), (0.2, 0.04, 0.75, 0.0, 0.31, 0.05), (0.17, 0.26, 0.6, 0.8, 0.28, 0.045), (-0.2, 0.28, -0.7, 0.8, 0.26, 0.043)):
        big.append((at(x, y), (dx, dy, 1), L, r, cd, ct))
    for x, y, dx, dy, L, r in ((0.4, -0.05, 0.6, -0.1, 0.24, 0.042), (0.34, 0.04, 0.2, 0.3, 0.17, 0.034), (0.46, 0.03, 1.0, 0.2, 0.14, 0.03), (-0.42, 0.14, -0.7, 0.3, 0.17, 0.034), (-0.36, 0.2, -0.3, 0.6, 0.12, 0.028)):
        big.append((at(x, y), (dx, dy, 1), L, r, cd, ct))
    kc = V(-0.75, -1.12, 0.5)
    for dx, dy, L, r in ((-0.35, 0.2, 0.2, 0.036), (0.2, 0.35, 0.15, 0.03), (-0.8, -0.1, 0.13, 0.027)):
        p = S.hit(s, kc + V(dx * 0.06, dy * 0.08, 0), (0, 0, 1), 0.4) - V(0, 0, 0.02)
        big.append((p, (dx, dy, 1), L, r, cd, ct))
    for i in range(13):
        a = i * 2.4
        r = 0.1 + 0.13 * rng.random()
        small.append((at(-0.02 + math.sin(a) * r, 0.12 + math.cos(a) * r), (math.sin(a), math.cos(a), 1.1), rng.uniform(0.09, 0.17), rng.uniform(0.018, 0.028), ICE * 0.55, ICE_L))
    for x, y in ((0.4, 0.05), (0.37, -0.1), (-0.4, 0.21)):
        small.append((at(x, y), (x, 0.1, 1), 0.09, 0.018, ICE * 0.55, ICE_L))
    # Snails and barnacles that ride with it.
    sn = Sdf()
    for x, y, r in ((-0.44, -0.08, 0.055), (0.28, 0.33, 0.045), (-0.3, -0.16, 0.036)):
        p, sg = at(x, y) + V(0, 0, 0.04 + r * 0.5), 1 if x > 0 else -1
        for i in range(14):
            a = i * 0.62
            q = r * (1 - i / 15)
            sn.ell(p + V(sg * i * r * 0.07, math.cos(a) * q * 0.55, math.sin(a) * q * 0.55), q * 0.6, k=0.004, col=lerp(rgb("#c9cfc6"), rgb("#6f7d8c"), (i % 3) / 3))
    for i in range(16):
        x, y = rng.uniform(-0.52, 0.52), rng.uniform(-0.3, 0.02)
        p = at(x, y) + V(0, 0, 0.035)
        r = rng.uniform(0.013, 0.023)
        sn.cone(p, p + V(x * 0.02, 0, r * 1.3), r * 1.15, r * 0.7, k=0.003, col=pale * 1.15)
        sn.ell(p + V(x * 0.02, 0, r * 2.0), r * 0.5, k=0.002, mode="-")
    # Moss and lake weed trailing from the rear, one white blossom.
    for i in range(20):
        x = lerp(-0.4, 0.4, i / 19)
        p = S.hit(s, (x, 0.1, 0.56), (0, 1, 0.12), 0.6) - V(0, 0.02, 0)
        T.strand(p, (x * 0.8, 1, 0.15), rng.uniform(0.2, 0.4), -1, 1, 0.13, 0.024, 0.055, MOSS, turn=0.25)
    out = [ob, T_[0], T_[1], S.spikes("spines", sp, mat("shell"), 6, 3), S.eyes("eyes", ey, mat("wet"), 12),
           crystals("crystals", big), crystals("shards", small, "glow_soft"),
           S.body("snails", sn, mat("bone"), 0.005, 7000, lambda P, N, cc: cc * (0.6 + 0.6 * fbm(P, 30, 3))[:, None], uv=6)]
    out.append(moss_fur("moss", ob, s, lambda P, N: (N[:, 2] > 0.3) & (P[:, 1] > 0.0) & (P[:, 1] < 0.45) & (P[:, 2] > 0.6) & (np.abs(P[:, 0]) < 0.5) & (fbm(P, 3.3, 3, 9) > 0.5), rng, 0.055, 0.017, 14000, 0.75))
    T.flower(at(0.3, 0.2) + V(0, 0, 0.06), (0.4, 0.2, 1), 0.075)
    out.append(T.build("weed"))
    return out


# ------------------------------------------------------------------ water wisp

def water_wisp():
    rng = np.random.default_rng(55)
    deep, clear, foam = rgb("#5fb0bd"), rgb("#a9dfe6"), rgb("#dff4f5")
    s = Sdf()
    # A column that turns: wide foot, a waist, a full belly, a crest that breaks forward.
    s.ell((0, 0, 0.02), (0.56, 0.56, 0.075), k=0.05, col=deep)
    # A wave that stood up: a broad skirt of water, a narrow waist, wide shoulders, a small head whose crown is a splash.
    s.chain([(0, 0.02, 0.04), (0.02, 0.03, 0.2), (0.03, 0.05, 0.46), (0.0, 0.06, 0.78), (0, 0.05, 1.0), (0, 0.05, 1.16)], [0.46, 0.3, 0.17, 0.2, 0.19, 0.1], n=5, k=0.08, col=clear)
    s.ell((0, 0.05, 1.06), (0.31, 0.15, 0.11), k=0.1, col=clear)
    s.ell((0, 0.03, 1.36), (0.135, 0.15, 0.165), k=0.07, col=lerp(clear, foam, 0.2))
    # The crest: one sheet of spray blown back and to its left, torn into streams of unequal length; the face stays open.
    for (x, y, z), (ex, ey, ez), h, r in (((-0.07, 0.05, 1.45), (0.12, 0.42, 1.84), 0.2, 0.07), ((-0.03, 0.05, 1.47), (0.5, 0.36, 1.86), 0.24, 0.078), ((0.03, 0.05, 1.45), (0.68, 0.22, 1.62), 0.24, 0.074),
                                          ((0.07, 0.07, 1.4), (0.5, 0.26, 1.42), 0.15, 0.06), ((-0.02, 0.12, 1.42), (0.34, 0.6, 1.66), 0.17, 0.066), ((0.05, 0.12, 1.36), (0.4, 0.5, 1.36), 0.1, 0.056), ((-0.1, 0.07, 1.41), (-0.14, 0.36, 1.6), 0.09, 0.048)):
        b, e = V(x, y, z), V(ex, ey, ez)
        s.chain([b, lerp(b, e, 0.3) + V(0, 0, h * 0.72), lerp(b, e, 0.62) + V(0, 0, h), lerp(b, e, 0.88) + V(0, 0, h * 0.62), e], [r, r * 0.88, r * 0.58, r * 0.27, 0.002], n=5, k=0.07, col=lerp(clear, foam, 0.4))
    for i in range(9):  # the pool runs out in tongues
        a = i * math.tau / 9 + rng.uniform(-0.15, 0.15)
        d = V(math.sin(a), -math.cos(a), 0)
        o = V(-d[1], d[0], 0)
        l, r = rng.uniform(0.55, 0.78), rng.uniform(0.045, 0.08)
        s.chain([d * 0.34 + V(0, 0, 0.06), d * l * 0.85 + o * 0.1 + V(0, 0, 0.035), d * l + o * 0.24 + V(0, 0, 0.02)], [r, r * 0.8, r * 0.55], k=0.07, col=deep)
    for arm, w_ in ((PR.WISP_ARM["L"], 1.0), (PR.WISP_ARM["R"], 0.85)):  # arms: water thrown to one side and dropped on the other
        s.chain([V(*p) for p in arm], [q * w_ for q in (0.085, 0.05, 0.034, 0.022, 0.003)], n=5, k=0.06, col=lerp(clear, foam, 0.3))
        s.chain([V(p[0] + 0.05 * math.sin(i * 2.3 + 1), p[1] + 0.05 * math.cos(i * 2.3), p[2] - 0.05 + 0.02 * i) for i, p in enumerate(arm[:-1])], [0.045, 0.03, 0.018, 0.003], n=5, k=0.025, col=foam)
    for a0, l in ((0.5, 0.26), (1.5, 0.2), (2.4, 0.32), (3.6, 0.28), (4.5, 0.22), (5.6, 0.34)):  # small waves thrown up from the pool
        d = lambda f: V(math.sin(a0 + 0.9 * f), -math.cos(a0 + 0.9 * f), 0)  # noqa: E731
        s.chain([d(0) * 0.36 + V(0, 0, 0.04), d(0.5) * 0.42 + V(0, 0, l * 0.6), d(1) * 0.52 + V(0, 0, l)], [0.095, 0.05, 0.006], n=4, k=0.05, col=lerp(deep, clear, 0.5))
    s.box((0, 0, -0.5), (2, 2, 0.5), mode="-", k=0.004, round=0.001)
    twist = lambda P, n, w: np.sin(np.arctan2(P[..., 0], -P[..., 1]) * n + P[..., 2] * w)  # noqa: E731

    def flutes(P):
        r = np.hypot(P[..., 0], P[..., 1])
        k = ss(0.05, 0.3, P[..., 2]) * ss(1.65, 1.35, P[..., 2]) * ss(0.12, 0.25, r) * ss(0.5, 0.4, np.abs(P[..., 0]))
        k = k * ss(0.24, 0.36, np.linalg.norm(P - V(0, -0.2, 1.38), axis=-1))
        return -0.075 * k * (np.abs(twist(P, 2, 6.5)) ** 0.7 - 0.62) * np.minimum(1, r / 0.24) - 0.008 * k * twist(P, 7, 19) + 0.012 * (r > 0.4) * np.sin(r * 40) * ss(0.2, 0.05, P[..., 2]) + (fbm(P, 5, 2) - 0.5) * 0.03
    s.disp(flutes)

    def paint(P, N, c):
        c = c * (0.85 + 0.3 * fbm(P, 4, 2))[:, None]
        return mix(c, foam, np.maximum(ss(0.015, 0.03, -flutes(P)) * 0.4, ss(1.5, 1.9, P[:, 2]) * 0.35))
    shell = S.body("water", s, mat("slime"), 0.0135, 26000, paint, uv=2, ao=0.12)
    shell["tris"] = 7000
    # Drops and thin threads of water that circle round it.
    dr, th = [], []
    for z, r0, n in ((0.3, 0.6, 8), (1.2, 0.5, 5)):
        for i in range(n):
            a = i * math.tau / n + rng.uniform(-0.3, 0.3)
            dr.append((V(math.sin(a) * r0 * rng.uniform(0.85, 1.1), -math.cos(a) * r0 * rng.uniform(0.85, 1.1), z + rng.uniform(-0.12, 0.16)), rng.uniform(0.016, 0.036), foam))
    for z, r0, a0 in ((0.24, 0.54, 0.4), (0.38, 0.5, 2.6), (0.3, 0.58, 4.4), (1.22, 0.5, 1.2), (1.34, 0.43, 4.0)):
        path = [V(math.sin(a0 + q) * (r0 + 0.05 * q), -math.cos(a0 + q) * (r0 + 0.05 * q), z + 0.08 * q) for q in np.linspace(0, 1.5, 6)]
        th.append((path, [0.003, 0.014, 0.022, 0.021, 0.014, 0.004], clear, foam))
    for q in "LR":  # what flies off the arms, and spray round the crest
        e, b_ = V(*PR.WISP_ARM[q][-1]), V(*PR.WISP_ARM[q][-2])
        d = nrm(e - b_) if q == "L" else V(0, -0.1, -1)
        dr += [(e + d * 0.04, 0.022, foam), (e + d * 0.11 + V(0.02, 0, 0), 0.016, foam), (e + d * 0.18 - V(0.01, 0, 0.02), 0.011, foam)]
    for _ in range(12):
        a = rng.uniform(-1, 1)
        dr.append((V(0.55 + 0.22 * a, 0.35 + 0.13 * rng.normal(), rng.uniform(1.4, 1.95)), rng.uniform(0.008, 0.02), foam))
    drops, threads = S.eyes("drops", dr, mat("slime"), 10), S.spikes("threads", th, mat("slime"), 7, 4)
    drops["tris"] = threads["tris"] = 10 ** 9
    # The light: a small bright heart, thin wisps winding out of it.
    c = V(*PR.WISP_CORE)
    out = [shell, drops, threads, S.eyes("core", [(c, 0.056, ICE), (c, 0.059, ICE_L * 0.92)], mat("glow"), 22)]
    out.append(S.eyes("eyes", [(V(*PR.WISP_EYE) * V(sx, 1, 1), 0.024, ICE_L) for sx in (-1, 1)], mat("glow"), 14))
    # What it took from the lake: cattails, a broken stem, a lily pad with its flower.
    T, st, hd = Tufts(3), [], Sdf()
    for (x, y, z), d, l in (((0.05, 0.08, 0.3), (0.03, 0.02, 1), 0.72), ((-0.03, 0.05, 0.24), (-0.05, 0.03, 1), 0.68), ((0.03, 0.01, 0.42), (0.1, 0.03, 1), 0.46)):
        p, d = V(x, y, z), nrm(V(*d))
        e = p + d * l
        st.append(([p, p + d * l * 0.5 + V(0.015, 0, 0), e, e + d * 0.09], [0.012, 0.011, 0.009, 0.002], rgb("#4a6a45"), rgb("#7d8a5a")))
        hd.cone(e - d * 0.13, e - d * 0.02, 0.028, 0.026, k=0.004, col=rgb("#4b3424"))
        for _ in range(5):
            T.add(p + d * rng.uniform(0, 0.12), d + rng.normal(0, 0.22, 3), rng.normal(0, 1, 3), rng.uniform(0.28, 0.42), 0.022, WILLOW[rng.integers(7)] * 1.2, 0.25, 1.3, 0.7)
    for q, (pc, R, r0) in enumerate(((V(-0.02, 0.04, 0.76), rot(x=16, y=-14), 0.155), (V(0.03, 0.04, 0.46), rot(x=-20, y=26), 0.09), (V(0.08, 0.12, 0.98), rot(x=24, y=30), 0.07))):  # lily pads adrift at three heights
        def local(P, pc=pc, R=R):
            f = (P - pc) @ R
            return f, np.hypot(f[..., 0], f[..., 1]), np.arctan2(f[..., 0], f[..., 1])

        def pad(P, local=local, r0=r0):
            f, r_, a = local(P)
            return np.maximum(np.maximum(np.abs(f[..., 2] - 0.3 * r_ * r_ - 0.012 * np.sin(a * 5) * r_ / 0.2) - 0.007, r_ - r0 - 0.007 * np.sin(a * 7)), 0.025 - np.abs(a - 0.4) * r_) * 0.8

        def veins(P, N, cc, local=local):
            a = local(P)[2]
            return mix(cc * (0.7 + 0.5 * fbm(P, 16, 3))[:, None], rgb("#86a78a"), ss(0.12, 0.03, np.abs(((a / math.tau * 13) % 1) - 0.5)) * 0.5)
        pd = Sdf()
        pd.fn(pad, pc - r0 - 0.03, pc + r0 + 0.03, k=0.001, col=rgb("#3f6b58"))
        out.append(S.body("pad%d" % q, pd, mat("skin"), 0.0055, 5000, veins, uv=4))
        if q < 2:
            T.flower(pc + R @ V(0.04, 0.03, 0.025), R @ V(0, 0, 1), 0.095 - 0.03 * q, petals=7, cup=0.7)
    # Two small fish, silver-blue, noses the way they swim.
    for q, k in zip(PR.WISP_FISH, (1.0, 0.78)):
        f = Sdf()
        p = V(*q)
        fwd = nrm(np.cross(V(0, 0, 1), p * V(1, 1, 0))) * -1  # the way swirl turns
        f.chain([p + fwd * 0.085 * k, p + fwd * 0.03 * k, p - fwd * 0.05 * k, p - fwd * 0.1 * k], [0.012 * k, 0.034 * k, 0.026 * k, 0.009 * k], k=0.006, col=rgb("#8fa9bd"), squash=(tuple(np.cross(fwd, V(0, 0, 1))), 0.5))
        for up in (1, -1):
            f.cone(p - fwd * 0.095 * k, p - fwd * 0.15 * k + V(0, 0, up * 0.04 * k), 0.011 * k, 0.004 * k, k=0.006, col=rgb("#b9c9dc"))
        f.cone(p + V(0, 0, 0.026 * k), p - fwd * 0.04 * k + V(0, 0, 0.05 * k), 0.01 * k, 0.003 * k, k=0.006, col=rgb("#b9c9dc"))
        out.append(S.body("fish", f, mat("wet"), 0.004, 1600, lambda P, N, cc, p=p: mix(cc, rgb("#35506b"), ss(0.0, 0.02, P[:, 2] - p[2])), uv=6))
    out.append(T.build("reeds"))
    return out


# ------------------------------------------------------------------ glow moth

def wing_sheet(name, edges, sx, z0, nu, nv, paint, curve, m="dust", thick=0.006, flip=1.0):
    """A closed thin wing between two edges (splines over x, y); paint(u, v, P, top) -> colour; curve(u, v, x, y) -> height."""
    A_, B_ = (S.spline(e, 24) for e in edges)
    u = np.linspace(0, 1, nu)
    row = lambda e: np.stack([np.interp(u * (len(e) - 1), np.arange(len(e)), e[:, i]) for i in (0, 1)], 1)  # noqa: E731
    a, b = row(A_), row(B_)
    v = np.linspace(0, 1, nv)
    k = ss(0.3, 0.5, u) * (1 - 0.6 * ss(0.93, 1, u))
    torn = sum(d_ * np.exp(-((u - m_) / 0.016) ** 2) for m_, d_ in ((0.61, 0.13), (0.83, 0.09) if sx > 0 else (0.72, 0.15)))
    nick = (a - b) * (k * (0.055 * (0.5 + 0.5 * np.cos(u * 8 * math.tau)) + torn))[:, None]
    xy = a[:, None] * (1 - v[None, :, None]) + b[:, None] * v[None, :, None] + nick[:, None] * (ss(0.55, 1, v) ** 2)[None, :, None]
    U, W = np.meshgrid(u, v, indexing="ij")
    x, y = xy[..., 0], xy[..., 1]
    z = z0 + curve(U, W, x, y)
    edge = np.minimum(np.minimum(W, 1 - W) * 7, np.minimum(1 - U, U + 0.3) * 9)
    t = thick * (0.25 + 0.75 * np.clip(edge, 0, 1))
    Vt, Ct = [], []
    for top in (1, -1):
        P = np.stack([x * sx, y, z + t * top], -1)
        Vt.append(P.reshape(-1, 3))
        Ct.append(paint(U, W, P, top).reshape(-1, 3))
    n = nu * nv
    i = np.arange(n).reshape(nu, nv)
    q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    ring_ = np.concatenate([i[:-1, 0], i[-1, :-1], i[:0:-1, -1], i[0, :0:-1]])
    nx = np.roll(ring_, -1)
    F_ = np.concatenate([q, q[:, ::-1] + n, np.stack([ring_, ring_ + n, nx + n, nx], -1)])
    if sx < 0:
        F_ = F_[:, ::-1]
    # the first sheet must look up
    p = np.concatenate(Vt)
    f0 = F_[0]
    if np.cross(p[f0[1]] - p[f0[0]], p[f0[2]] - p[f0[1]])[2] < 0:
        F_ = F_[:, ::-1]
    return S.to_object(name, p.astype(np.float32), F_, mat(m), np.clip(np.concatenate(Ct), 0, 1).astype(np.float32), p[:, :2].astype(np.float32) * 2)


def glow_moth():
    rng = np.random.default_rng(88)
    C.MATS["dust"] = ("none", 0.72, 0.0, 0.0, False)
    white, blue, lilac, dusk, night = rgb("#cbd6da"), rgb("#7fa3b8"), rgb("#a9a5c6"), rgb("#3d5870"), rgb("#1b2a3a")
    z = PR.MOTH_Z
    s, T = Sdf(), Tufts(14)
    s.ell((0, 0.02, z - 0.06), (0.165, 0.25, 0.165), k=0.04, col=white)
    s.ell((0, -0.12, z - 0.05), (0.15, 0.14, 0.14), k=0.05, col=white)
    tail = [(0, 0.2, z - 0.13), (0, 0.42, z - 0.26), (0, 0.6, z - 0.44), (0, 0.7, z - 0.64)]
    s.chain(tail, [0.15, 0.135, 0.1, 0.035], k=0.05, col=white)
    tl = S.spline(tail, 12)
    s.disp(lambda P: 0.012 * np.sin(np.stack([np.linalg.norm(P - p, axis=-1) for p in tl[::2]], -1).argmin(-1) / 18 * 9 * math.tau) * ss(0.2, 0.3, P[..., 1]))
    h = V(0, -0.33, z + 0.02)
    s.ell(h, (0.092, 0.09, 0.09), k=0.04, col=white)
    legs = []
    for sx in (-1, 1):
        for pts in PR.MOTH_LEGS:
            p = [V(sx * q[0], q[1], q[2]) for q in pts]
            s.chain([p[0], lerp(p[0], p[1], 0.5), p[1]], [0.034, 0.034, 0.022], k=0.015, col=white * 0.8)
            s.chain([p[1], p[2]], [0.022, 0.014], k=0.01, col=dusk)
            legs.append(([lerp(p[1], p[2], 0.9), p[2], p[3]], [0.013, 0.012, 0.002], dusk, night))
    ob = S.body("moth", s, mat("skin"), 0.0085, 16000, lambda P, N, c: mix(c, dusk, ss(0.0, 0.6, np.sin(np.stack([np.linalg.norm(P - p, axis=-1) for p in tl[::2]], -1).argmin(-1) / 18 * 9 * math.tau)) * ss(0.2, 0.3, P[:, 1]) * 0.4) * (0.7 + 0.5 * fbm(P, 22, 3))[:, None], uv=5)

    def region(P, N):
        x, y = np.abs(P[:, 0]), P[:, 1]
        ruff = (y < -0.02) & (y > -0.27) & (P[:, 2] > z - 0.26) & (x < 0.2)
        thor = (y >= -0.02) & (y < 0.24) & (P[:, 2] > z - 0.26) & (x < 0.2)
        abd = (y >= 0.24)
        face = y <= -0.27
        leg = ~ruff & ~thor & ~abd & ~face & (P[:, 2] > 0.88)
        eye = np.linalg.norm((P - h) * V(1, 1, 1) - np.stack([np.sign(P[:, 0]) * 0.066, x * 0 - 0.03, x * 0 + 0.012], 1), axis=1) < 0.062
        return np.where(eye, 0, np.where(ruff, 0.17, np.where(thor, 0.125, np.where(abd, 0.095, np.where(face, 0.05, np.where(leg, 0.07, 0)))))), np.where(ruff | thor, 0.034, np.where(abd, 0.032, 0.018))

    def flow(P, N):
        d = np.stack([P[:, 0] * 0.6, P[:, 0] * 0 + 1, P[:, 0] * 0 - 0.25], 1)
        d[P[:, 1] > 0.24] += V(0, 0, -0.5)
        r = (P[:, 1] < -0.02) & (P[:, 1] > -0.27)
        d[r] = np.stack([P[:, 0] * 5, P[:, 0] * 0 - 0.1, (P[:, 2] - z + 0.05) * 5], 1)[r]
        low = P[:, 2] < z - 0.26
        d[low & (P[:, 1] < 0.24)] = V(0, 0.2, -1)
        return d
    fr = S.fur("pelt", ob, s, mat("fur"), flow, region, rng, tries=30000, spacing=0.5, lift=0.32, tip=1.25, root=0.7, stations=4, curl=0.25, thick=0.2, pal=[white * 0.95, white * 0.85, rgb("#a9b7c4"), rgb("#aaa6c4"), rgb("#8397a8")])
    out = [ob, fr, keep(S.spikes("feet", legs, mat("skin"), 5, 2)), S.eyes("eyes", [(h + V(sx * 0.062, -0.034, 0.014), 0.058, rgb("#10202e")) for sx in (-1, 1)], mat("wet"), 14)]
    # Feathered antennae.
    ant = []
    for sx in (-1, 1):
        pts = S.spline([h + V(sx * 0.035, -0.05, 0.075), h + V(sx * 0.12, -0.16, 0.24), h + V(sx * 0.27, -0.27, 0.36), h + V(sx * 0.46, -0.32, 0.38)], 7)
        ant.append((pts[::3], [0.014, 0.012, 0.01, 0.008, 0.007, 0.005, 0.004, 0.002][: len(pts[::3])], dusk, white))
        t = nrm(np.gradient(pts, axis=0))
        for i in range(2, len(pts)):
            f = i / (len(pts) - 1)
            side = nrm(np.cross(t[i], V(0, 1, 0.3)))
            for sg in (-1, 1):
                T.add(pts[i], side * sg + t[i] * 0.75, V(0, 1, 0.3), 0.15 * math.sin(math.pi * (0.12 + 0.82 * f)) + 0.015, 0.02, lerp(blue, white, 0.6 + 0.4 * (i % 2)), 0.12, 1.2, 0.75)
    out += [S.spikes("feelers", ant, mat("skin"), 5, 1), T.build("combs")]
    F2 = Tufts(41)  # down that lies over the roots of the wings
    for i in range(150):
        sx = 1 if i % 2 else -1
        x, y = rng.uniform(0.08, 0.3), rng.uniform(-0.17, 0.42)
        F2.add(V(sx * x, y - 0.1 * x / 0.3 * (y < 0.1), z + 0.03 + 0.1 * x + 0.03 * rng.random() - 0.045 * (y > 0.2)), V(sx, 0.7 * (y > 0) + 0.25, 0.22), V(0, 0, 1), rng.uniform(0.08, 0.16) * (1.25 - 2 * x), 0.02, lerp(white, blue, rng.random() * 0.5) * rng.uniform(0.75, 1.0), 0.15, 1.2, 0.75)
    out.append(F2.build("rootfur"))
    # Wings: moon-pale, veined, a dusk border, an eye on each.
    spot = {"fore": V(1.0, -0.13), "hind": V(0.6, 0.68)}
    size = {"fore": 0.165, "hind": 0.14}
    curve = {"fore": lambda u, v, x, y: 0.1 * x - 0.03 * x * x + 0.05 * np.sin(math.pi * v) * ss(0, 0.4, u) - 0.03 * v * u, "hind": lambda u, v, x, y: -0.045 + 0.09 * x - 0.03 * np.maximum(y - 0.6, 0) + 0.03 * np.sin(math.pi * v) * ss(0, 0.3, u)}

    def painter(which):
        def paint(u, v, P, top):
            p2 = np.stack([np.abs(P[..., 0]), P[..., 1]], -1)
            q = P.astype(np.float32)
            n, fine = fbm(q, 9, 4, 2), fbm(q * V(1, 1, 0.2), 60, 3, 5)
            root_ = np.linalg.norm(p2, axis=-1) + (n - 0.5) * 0.35
            c = np.broadcast_to(rgb("#a7b4bb"), P.shape) * (0.72 + 0.35 * n + 0.3 * fine)[..., None]
            c = mix(c, rgb("#c3cdd2"), ss(0.42, 0.15, root_) * 0.7)
            c = mix(c, rgb("#6f6a9c"), ss(0.35, 0.75, root_) * 0.8)
            c = mix(c, rgb("#3f7688"), ss(0.8, 1.35, root_) * 0.85)
            fringe = 0.5 + 0.5 * np.sin((u * 44) if which == "fore" else (u * 36 + v * 30))
            if which == "fore":
                e = np.minimum((1 - u) * 1.5, (1 - v) * 0.62)  # distance from the outer edge
                line = [(0.36 + 0.03 * np.sin(v * 11), u, 0.02), (0.77 + 0.03 * np.sin(v * 16), u, 0.022), (0.82 + 0.03 * np.sin(v * 16), u, 0.012)]
                lead = ss(0.1, 0.03, v)
            else:
                e = np.minimum((1 - v) * 0.8, 1.0)
                line = [(0.7 + 0.03 * np.sin(u * 40), v, 0.03), (0.79 + 0.03 * np.sin(u * 40), v, 0.014)]
                lead = ss(0.88, 0.99, u) * 0.6
            c = mix(c, dusk, np.clip(sum(ss(w_, w_ * 0.4, np.abs(x_ - a_)) for a_, x_, w_ in line), 0, 1) * 0.8)
            ve = np.abs(((v * 7.5 + 0.35 * np.sin(u * 5)) % 1) - 0.5)
            c = mix(c, night * 1.5, ss(0.085, 0.02, ve) * ss(0.03, 0.15, u) * 0.75)
            c = mix(c, night * 1.3, np.maximum(ss(0.12, 0.05, e + 0.04 * fringe), lead) * 0.92)
            c = mix(c, rgb("#b9c9d3"), ss(0.02, 0.008, e) * ss(0.35, 0.65, fringe) * 0.8)
            r = np.linalg.norm((p2 - spot[which]) * V(1, 0.85), axis=-1) / size[which]
            c = mix(c, rgb("#c3cdd6"), ss(1.3, 1.16, r) * 0.8)
            c = mix(c, night, ss(1.1, 1.0, r) * 0.97)
            c = mix(c, rgb("#7a86b4"), ss(0.86, 0.8, r) * 0.85)
            c = mix(c, night * 0.6, ss(0.56, 0.5, r))
            return c ** 1.25 * (0.5 if top > 0 else 0.42)
        return paint
    glow = []
    for sx, q in ((1, "L"), (-1, "R")):
        for which, edges, nu, nv, lu, lv in (("fore", PR.MOTH_FORE, 170, 100, 36, 6), ("hind", PR.MOTH_HIND, 170, 90, 36, 5)):
            nm = which + q
            hi = wing_sheet(nm, edges, sx, z, nu, nv, painter(which), curve[which])
            wing_sheet("low_" + nm, edges, sx, z, lu, lv, painter(which), curve[which])
            hi["low"] = "low_" + nm
            out += [hi, bpy.data.objects["low_" + nm]]
            P = S.verts(hi)
            cen = V(sx * spot[which][0], spot[which][1])
            half = {1: P[: len(P) // 2], -1: P[len(P) // 2:]}
            height = lambda q, up: half[up][np.linalg.norm(half[up][:, None, :2] - q[None, :, :2], axis=2).argmin(0), 2]  # noqa: E731
            for up in (1, -1):  # flat lights just over the wing, small enough for the bake to see them whole
                a = np.linspace(0.3, math.tau - 0.3, 33)
                pq = np.stack([cen[0] + np.sin(a) * sx * 0.68 * size[which], cen[1] + np.cos(a) / 0.85 * 0.68 * size[which]], 1)
                pts = np.column_stack([pq, height(pq, up)])
                rg = S.spikes("eyering%s%d" % (nm, up), [(list(pts), [0.013 * (0.35 + 0.65 * math.sin(math.pi * i / 32)) for i in range(33)], ICE, ICE)], mat("glow_soft"), 8, 1)
                dot = S.eyes("eyedot%s%d" % (nm, up), [(V(*cen, 0), 0.024, ICE_L)], mat("glow"), 20)
                for ob_ in (rg, dot):
                    W = S.verts(ob_)
                    h_ = height(W, up)
                    mid = h_ if ob_ is rg else 0
                    W[:, 2] = h_ + up * 0.003 + np.clip((W[:, 2] - mid) * 0.3, -0.004, 0.004)
                    ob_.data.vertices.foreach_set("co", W.astype(np.float32).ravel())
                    ob_.data.update()
                    out.append(on(ob_, nm))
    return out


# ------------------------------------------------------------------ sky heron

def sky_heron():
    rng = np.random.default_rng(23)
    white, sky, slate, ink, horn, shank = rgb("#cfd3d0"), rgb("#8b9ca6"), rgb("#4c6478"), rgb("#18222e"), rgb("#59656b"), rgb("#4a5558")
    z = PR.HERON_Z
    o = V(0, 0, z)
    nk = [V(*p) for p in PR.HERON_NECK]
    s = Sdf()
    s.ell(o + V(0, 0.03, 0), (0.088, 0.215, 0.09), k=0.03, col=white)
    s.ell(o + V(0, -0.08, 0.0), (0.082, 0.13, 0.095), k=0.05, col=white)
    s.cone(o + V(0, 0.15, 0.0), o + V(0, 0.29, 0.006), 0.066, 0.026, k=0.05, col=sky)
    s.chain([o + V(0, -0.12, 0.02)] + nk, [0.072, 0.05, 0.031, 0.022, 0.02, 0.022], k=0.035, n=6, col=white)
    s.ell(o + V(0.052, 0.05, -0.065), (0.038, 0.07, 0.05), k=0.03, col=white, sym=True)
    front = S.spline(nk, 8)

    def body(P, N, c):
        c = c * (0.78 + 0.4 * fbm(P, 26, 3))[:, None]
        c = mix(c, sky, ss(-0.02, 0.06, P[:, 2] - z) * ss(-0.12, 0.0, P[:, 1]) * 0.9)
        up = P[:, 2] - z
        i = np.abs(P[:, 2][:, None] - front[None, :, 2]).argmin(1)
        fr = ss(-0.3, -0.8, N[:, 1]) * ss(0.05, 0.14, up) * ss(0.5, 0.42, up)
        dash = ss(0.1, 0.5, np.sin(P[:, 2] * 190)) * ss(0.018, 0.008, np.abs(np.abs(P[:, 0]) - 0.012 - 0.004 * np.sin(P[:, 2] * 60)))
        c = mix(c, ink, fr * dash * 0.85)
        nape = ss(0.2, 0.7, N[:, 1]) * ss(0.1, 0.2, up)
        return mix(c, sky, nape * 0.55)
    ob = S.body("heron", s, mat("fur"), 0.0055, 14000, body, uv=6)
    # Head: narrow, a dagger of a bill, dark brow that runs out into the crest.
    h = nk[-1] + V(0, -0.012, 0.012)
    e = Sdf()
    e.ell(h, (0.0285, 0.05, 0.029), k=0.015, col=white)
    e.cone(nk[-1] + V(0, 0.004, -0.02), h + V(0, 0.01, 0), 0.027, 0.028, k=0.02, col=white)
    e.cone(h + V(0, -0.03, -0.002), h + V(0, -0.062, -0.004), 0.0195, 0.0145, k=0.008, col=horn)
    e.cone(h + V(0.013, -0.045, 0.012), h + V(0.025, 0.0, 0.0165), 0.006, 0.0085, k=0.006, col=ink, sym=True)
    e.ell(h + V(0.0255, -0.022, 0.006), (0.009, 0.0105, 0.0085), k=0.004, mode="-", sym=True)

    def bill(P, N, c):
        f = P - h
        c = c * (0.8 + 0.35 * fbm(P, 50, 3))[:, None]
        c = mix(c, ink, ss(0.006, 0.013, f[:, 2] - 0.12 * f[:, 1]) * ss(-0.055, -0.04, f[:, 1]) * ss(0.004, 0.012, np.abs(f[:, 0])))
        c = mix(c, rgb("#8fb3c4"), ss(0.022, 0.012, np.linalg.norm((f - V(0, -0.04, 0.002)) * V(0.2, 1, 1.4), axis=1)) * 0.8)
        c = mix(c, ink, ss(-0.12, -0.2, f[:, 1]) * 0.75)
        return mix(c, ink, ss(0.0022, 0.0008, np.abs(f[:, 2] + 0.008 + 0.03 * (-0.05 - f[:, 1]))) * (f[:, 1] < -0.045) * 0.9)
    out = [ob, S.body("head", e, mat("skin"), 0.003, 7000, bill, uv=8)]
    out.append(S.eyes("eyes", [(h + V(sx * 0.0235, -0.022, 0.0062), 0.0068, rgb("#9fd0de")) for sx in (-1, 1)], mat("glow_soft"), 10))
    out.append(S.eyes("pupils", [(h + V(sx * 0.0252, -0.0235, 0.006), 0.0056, rgb("#05080b")) for sx in (-1, 1)], mat("wet"), 8))

    out.append(keep(S.spikes("bill", [([h + V(0, -0.05, 0.001 + up), h + V(0, -0.12, -0.003 + up * 0.7), h + V(0, -0.19 + dn, -0.009 + up * 0.3), h + V(0, -0.245 + dn, -0.014)], [0.0135, 0.0095, 0.0055, 0.0008], horn * k, ink * 1.4) for up, dn, k in ((0.0035, 0.0, 1.0), (-0.0065, 0.012, 0.75))], mat("skin"), 8, 2)))
    # Down of the body, long plumes on breast and back, the crest.
    def region(P, N):
        y, up = P[:, 1], P[:, 2] - z
        low = up < 0.13
        return np.where(low, 0.066, np.where(up < 0.5, 0.036, 0)), np.where(low, 0.026, 0.0125)

    def flow(P, N):
        i = np.linalg.norm(P[:, None] - front[None], axis=2).argmin(1)
        t = -nrm(np.gradient(front, axis=0))[i]
        b = np.stack([P[:, 0] * 0.4, P[:, 0] * 0 + 1, P[:, 0] * 0 - 0.12], 1)
        return np.where((P[:, 1] < -0.2)[:, None] | (P[:, 2] - z > 0.12)[:, None], t + V(0, 0, -0.1), b)
    fr = S.fur("down", ob, s, mat("leaf"), flow, region, rng, tries=15000, spacing=0.46, lift=0.09, tip=1.25, root=0.8, stations=4, curl=0.12, thick=0.14)
    P, m = S.verts(fr), fr["stations"] * 3
    root = np.repeat(P.reshape(-1, m, 3)[:, :3].mean(1), m, 0)
    k = np.repeat(np.random.default_rng(4).uniform(0.84, 1.12, len(P) // m), m) * np.tile(np.repeat(np.linspace(0.8, 1.15, m // 3), 3), len(P) // m)
    up = root[:, 2] - z
    col = np.broadcast_to(white, P.shape) * 1.0
    col = mix(col, sky, ss(-0.03, 0.05, up) * ss(-0.16, -0.03, root[:, 1]) * 0.85)
    col = mix(col, sky, ss(0.12, 0.2, up) * ss(-0.012, 0.012, root[:, 1] - np.interp(up, front[:, 2] - z, front[:, 1])) * 0.6)
    fro = (up > 0.08) & (up < 0.42) & (np.abs(np.abs(root[:, 0]) - 0.011) < 0.007) & (root[:, 1] < np.interp(up, front[:, 2] - z, front[:, 1]))
    col[fro & (np.sin(root[:, 2] * 150) > -0.1)] = ink * 1.5
    S.set_colour(fr.data, col * k[:, None])
    out.append(fr)
    T = Tufts(77)
    for i in range(48):  # breast
        a = rng.uniform(-1, 1)
        p = nk[0] + V(a * 0.045, -0.045 - 0.035 * rng.random() + 0.02 * abs(a), 0.02 + 0.05 * rng.random())
        T.add(p, V(a * 0.25, -0.35, -1), V(0, -1, 0.2), rng.uniform(0.1, 0.22), 0.0165, lerp(white, sky, rng.random() * 0.6) * rng.uniform(0.85, 1.05), 0.12, 1.2, 0.8)
    for i in range(22):  # back, over the folded wings
        a = lerp(-1, 1, i / 21)
        T.add(o + V(a * 0.07, -0.02 + 0.05 * rng.random(), 0.088 - 0.028 * a * a), V(a * 0.35, 1, 0.06), V(a * 0.5, 0, 1), rng.uniform(0.24, 0.36), 0.0135, lerp(sky, rgb("#b7b3cf"), rng.random() * 0.8), 0.1, 1.35, 0.8)
    for i, (L, a) in enumerate(((0.24, 0.0), (0.215, 0.5), (0.215, -0.5), (0.17, 0.9), (0.17, -0.9), (0.12, 0.3), (0.12, -0.3))):  # crest: ink with pale ends
        T.add(h + V(a * 0.014, 0.024, 0.024), V(a * 0.22, 1, 0.12 - 0.05 * i), V(0, 0, 1), L, 0.0115, ink * 1.3, 0.22, 4.5 if i < 3 else 1.6, 0.8)
    out.append(T.build("plumes"))
    look = (white * 0.96, sky * 0.95, ink, sky)
    prim = (slate, ink, ink * 0.8, sky)
    fe = []
    for i in range(-4, 5):  # tail, short
        f = i / 4
        fe.append((o + V(0.018 * f, 0.26, 0.004 - 0.003 * abs(i)), (0.3 * f, 1, -0.03), (0, 0, 1), 0.17 - 0.02 * abs(f), 0.028, (0, 0, -0.01), bars(sky * 1.1, sky, slate, 2, 0), 0.0))
    out.append(quills("tail", fe, "leaf"))
    for sx in (-1, 1):
        fe, dk = [], []
        arm = wing(fe, sx, PR.HERON_WING, (0.02, 1, -0.02), 0.77, look, rng, start=0.34)
        # the outer feathers are dark, the inner white with a blue end
        for i in range(10):
            a = list(fe[i])
            a[6] = bars(lerp(slate * 0.6, ink, i / 12), ink * 0.8, ink * 0.6, 2, i)
            fe[i] = tuple(a)
        for i in range(10, 21):
            a = list(fe[i])
            a[6] = (lambda t: lerp(white, slate, float(ss(0.62, 0.8, t))))
            fe[i] = tuple(a)
        w = Sdf()
        w.chain(arm, [0.022, 0.0125, 0.0095, 0.004], k=0.02, col=sky)
        out += [S.body("arm", w, mat("fur"), 0.006, 1500, None, uv=6), quills("spread", fe, "leaf")]
        fd, fo = Sdf(), []
        fd.ell(o + V(sx * 0.077, -0.06, 0.02), (0.026, 0.11, 0.056), rot(x=8), k=0.02, col=sky)
        out.append(S.body("shoulder", fd, mat("fur"), 0.006, 1500, None, uv=6))
        for row, (n, y0, y1, L, wd, x) in enumerate(((7, 0.05, 0.12, 0.27, 0.027, 0.082), (7, -0.01, 0.04, 0.21, 0.03, 0.093), (7, -0.08, -0.02, 0.13, 0.028, 0.102), (6, -0.14, -0.09, 0.095, 0.026, 0.105))):
            for i in range(n):
                f = i / (n - 1)
                cc = (slate if row == 0 else sky) * rng.uniform(0.88, 1.12) * (1 + 0.08 * row)
                cc = lerp(cc, white, 0.55) if row == 3 and i > 3 else cc
                fo.append((o + V(sx * (x - 0.016 * f), lerp(y1, y0, f), 0.066 - 0.092 * f), (-sx * (0.15 - 0.03 * row), 1, 0.02 - 0.1 * f), (sx, 0, 0.45), L * (1.06 - 0.22 * f), wd, (-sx * 0.01, 0, 0), bars(slate, ink, ink, 1, i) if row < 1 else (lambda t, cc=cc: lerp(cc * 0.85, cc * 1.25, t)), 0.0))
        out.append(quills("folded", fo, "leaf"))
        hip, knee, an = (V(sx * p[0], p[1], p[2]) for p in PR.HERON_LEG)
        lg, ft, cl = Sdf(), Sdf(), []
        lg.chain([hip, lerp(hip, knee, 0.5), lerp(hip, knee, 0.78)], [0.038, 0.021, 0.009], k=0.01, col=white)
        out.append(S.body("thigh", lg, mat("fur"), 0.005, 1500, None, uv=6))
        ft.chain([lerp(hip, knee, 0.6), lerp(hip, knee, 0.95)], [0.0085, 0.009], k=0.004, col=shank)
        ft.ell(knee, (0.0125, 0.013, 0.02), k=0.008, col=shank)
        ft.chain([knee, lerp(knee, an, 0.5), an], [0.0095, 0.0078, 0.0095], k=0.005, col=shank)
        for dx, dy, l in ((0.0, -1, 0.105), (0.55, -0.85, 0.09), (-0.55, -0.85, 0.09), (0.0, 1, 0.07)):
            d = nrm(V(dx, dy, 0))
            p, q = an + d * l * 0.5 + V(0, 0, -0.01), an + d * l + V(0, 0, -0.0155)
            ft.chain([an, p, q], [0.0085, 0.0066, 0.005], k=0.004, col=shank)
            cl.append(([q - d * 0.004, q + d * 0.01 + V(0, 0, 0.001), q + d * 0.02 + V(0, 0, -0.005)], [0.0045, 0.0035, 0.0006], ink, ink * 0.6))
        ring_ = lambda P, N, c: c * (0.65 + 0.5 * ss(-0.5, 0.6, np.sin(P[:, 2] * 520)) + 0.3 * fbm(P, 60, 3))[:, None]  # noqa: E731
        out += [S.body("foot", ft, mat("skin"), 0.0032, 4000, ring_, uv=9), keep(S.spikes("claws", cl, mat("bone"), 5, 1))]
    return out


MONSTERS = {"willow_walker": willow_walker, "elder_willow": elder_willow, "crystal_crab": crystal_crab, "water_wisp": water_wisp, "glow_moth": glow_moth, "sky_heron": sky_heron}
# file id: (triangles of the baked parts, texture size, bake ray reach in metres)
GAME = {"willow_walker": (9200, 2048, 0.016), "elder_willow": (16500, 2048, 0.02), "crystal_crab": (15500, 2048, 0.012), "water_wisp": (6500, 1024, 0.008), "glow_moth": (9500, 2048, 0.01), "sky_heron": (13000, 2048, 0.006)}
VIEWS = {"willow_walker": (-26, 8), "elder_willow": (-24, 8), "crystal_crab": (-32, 26), "water_wisp": (-20, 14), "glow_moth": (-32, 30), "sky_heron": (-50, 14)}


# ------------------------------------------------------------------ the game version

def thinned(ob, target):
    """G.decimated for sculpted surfaces where more than two faces meet at some edges, which stops the simplifying half way: a sound closed copy is made first."""
    if G.tris(ob) < 10000:
        return G.decimated(ob, target)
    whole = ob.copy()
    whole.data = ob.data.copy()
    whole.name = ob.name
    bpy.context.scene.collection.objects.link(whole)
    m = whole.modifiers.new("sound", "REMESH")
    m.mode, m.voxel_size = "VOXEL", float(np.ptp(S.verts(ob), 0).max()) / 330
    bpy.context.view_layer.objects.active = whole
    bpy.ops.object.modifier_apply(modifier="sound")
    if not whole.data.uv_layers:
        whole.data.uv_layers.new(name="UVMap")
    lo = G.decimated(whole, target)
    bpy.data.objects.remove(whole)
    return lo


def make(name):
    total, size, reach = GAME[name]
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts = MONSTERS[name]()
    heavy = sum(G.tris(p) for p in parts)
    locks = [p for p in parts if "stations" in p]
    water = [p for p in parts if p.data.materials[0].name == "slime"]
    parts = [p for p in parts if not p.name.startswith("low_")]
    asis = [p for p in parts if "raw" in p]
    paint = [p for p in parts if "on" in p]
    solid = [p for p in parts if p not in locks and p not in asis and p not in paint and p not in water]
    names = [p.name.split(".")[0] for p in solid]
    given = {p.name: bpy.data.objects[p["low"]] for p in solid if "low" in p}
    fixed = [p for p in solid if "keep" in p or "low" in p]
    free = [p for p in solid if p not in fixed]
    share = dict(zip([p.name for p in free], G.budget(free, total - sum(G.tris(given.get(p.name, p)) for p in fixed))))
    print("PARTS", [(p.name, G.tris(p), int(share.get(p.name, G.tris(p)))) for p in parts], flush=True)
    lows = [given[p.name] if p.name in given else (thinned if name == "elder_willow" and "keep" not in p else G.decimated)(p, share.get(p.name, 10 ** 9)) for p in solid]
    print("LOWS", [(p.name, G.tris(p)) for p in lows], flush=True)
    lows = G.unwrap(lows, size)
    im = G.bake(name, [(lo, [hi] + [p for p in paint if n in p["on"].split(",")]) for n, lo, hi in zip(names, lows, solid)], size, reach)
    if not any(p.data.materials[0].name == "glow" for p in solid + paint):
        im.pop("glow")
    m = G.baked_material(name, im)
    for lo in lows:
        lo.data.materials.clear()
        lo.data.materials.append(m)
        S.set_colour(lo.data, np.ones((len(lo.data.vertices), 3), np.float32))
    soft = [G.light_locks(p) for p in locks] + [G.decimated(p, p.get("tris", 5000)) for p in water]
    for p in parts:
        if p not in asis:
            bpy.data.objects.remove(p)
    ob = S.join(name, lows + soft + asis)
    print("GAME %s: %d -> %d tris, %d surfaces, %.0f s" % (name, heavy, G.tris(ob), len(ob.data.materials), time.time() - t0), np.ptp(S.verts(ob), 0).round(2), flush=True)
    G.select([ob], ob)
    bpy.ops.export_scene.gltf(filepath=os.path.join(C.OUT, name + ".gltf"), export_format="GLTF_SEPARATE", export_texture_dir="textures", use_selection=True,
                              export_apply=True, export_vertex_color="MATERIAL", export_normals=True, export_yup=True, export_extras=False, export_cameras=False, export_lights=False)
    if water:
        see_through(os.path.join(C.OUT, name + ".gltf"))
    PR.rig(name, C.OUT)


def see_through(path):
    """Without its shader (<id>_water.tres) the water is at least plain see-through."""
    g = json.load(open(path))
    for m in g["materials"]:
        if m["name"] == "slime":
            m["alphaMode"] = "BLEND"
            m.pop("extensions", None)
            m["pbrMetallicRoughness"]["baseColorFactor"] = [1, 1, 1, 0.45]
    json.dump(g, open(path, "w"), separators=(",", ":"))


def look(name, folder, views, size=(1000, 950)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    t0 = time.time()
    parts = [p for p in MONSTERS[name]() if not p.name.startswith("low_")]
    print("LOOK %s:" % name, [(p.name, G.tris(p)) for p in parts], "%.0f s" % (time.time() - t0), flush=True)
    ob = S.join(name, parts)
    P = S.verts(ob)
    lo, hi = P.min(0), P.max(0)
    print("  size", (hi - lo).round(2), "from", lo.round(2))
    sc, cam = C.studio(size, 24, extent=float(np.linalg.norm(hi - lo)) / 2 * 1.1, centre=(lo + hi) / 2)
    sc.view_settings.exposure = 0.7
    for v in views:
        yaw, pitch = {"a": VIEWS.get(name, (-30, 10)), "b": (145, 14), "s": (90, 6), "t": (-30, 50), "f": (0, 4)}.get(v[0], (0, 4))
        Q = P
        if v[0] == "f":  # the face, from close
            c, r = PR.FACES[name]
            Q = np.array(c) + np.array([(x, y, z) for x in (-r, r) for y in (-r, r) for z in (-r, r)])
            yaw, pitch = -20, 6
        C.fit(sc, cam, Q.astype(np.float32), yaw, pitch, margin=1.08)
        sc.render.filepath = os.path.join(folder, "%s_%s.png" % (name, v))
        bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    folder = next((a[5:] for a in argv if a.startswith("look=")), None)
    views = next((a[6:].split(",") for a in argv if a.startswith("views=")), ["a", "b", "f"])
    for n in next((a[5:].split(",") for a in argv if a.startswith("only=")), list(MONSTERS)):
        if folder:
            look(n, folder, views)
        elif "rig" in argv:
            PR.rig(n, C.OUT)
        else:
            make(n)


if __name__ == "__main__":
    main()

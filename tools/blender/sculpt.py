"""Sculpting kit for OATHLESS creatures (Blender, headless, numpy only).

Organic bodies are signed distance fields: round cones, ellipsoids and boxes that
melt into each other (smooth union), get carved (smooth subtraction) and displaced
by noise, then are turned into a mesh (surface nets), decimated, painted per vertex
(colour of the nearest parts, noise, ambient occlusion read from the field) and
given box UVs for tileable detail textures. Fur is geometry: layered pointed locks
that follow a flow direction and hug the field's surface.

Final look = detail texture (near white, tileable) x vertex colour, as in the
Wildwood kit, so everything exports to glTF.
"""
import math

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

F = np.float32


def V(*a):
    return np.array(a, dtype=F)


def nrm(a, axis=-1):
    return a / np.maximum(np.linalg.norm(a, axis=axis, keepdims=True), 1e-9)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def rgb(h):
    """'#rrggbb' (sRGB) -> linear rgb."""
    h = h.lstrip("#")
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(F)


# ------------------------------------------------------------------ 3D noise

_TAB = np.random.default_rng(77).random((32, 32, 32)).astype(F)


def noise(P, freq=1.0, seed=0):
    """Value noise 0..1."""
    q = P * freq + seed * 7.31
    i = np.floor(q).astype(np.int32)
    f = q - i
    f = f * f * (3 - 2 * f)
    x0, y0, z0 = (i[..., k] & 31 for k in range(3))
    x1, y1, z1 = (x0 + 1) & 31, (y0 + 1) & 31, (z0 + 1) & 31
    fx, fy, fz = f[..., 0], f[..., 1], f[..., 2]
    a = lerp(lerp(_TAB[x0, y0, z0], _TAB[x1, y0, z0], fx), lerp(_TAB[x0, y1, z0], _TAB[x1, y1, z0], fx), fy)
    b = lerp(lerp(_TAB[x0, y0, z1], _TAB[x1, y0, z1], fx), lerp(_TAB[x0, y1, z1], _TAB[x1, y1, z1], fx), fy)
    return lerp(a, b, fz)


def fbm(P, freq=1.0, octaves=4, seed=0, gain=0.5):
    out, amp, tot = 0.0, 1.0, 0.0
    for o in range(octaves):
        out = out + noise(P, freq * 2 ** o, seed + o) * amp
        tot += amp
        amp *= gain
    return out / tot


# ------------------------------------------------------------------ distance field

def rot(x=0, y=0, z=0):
    return np.array(Euler((math.radians(x), math.radians(y), math.radians(z))).to_matrix(), dtype=F)


def spline(pts, n):
    """Catmull-Rom through pts (any dimension), n samples per span."""
    p = np.array(pts, dtype=F)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        for k in range(n):
            t = k / n
            a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(p[-2])
    return np.array(out, dtype=F)


class Sdf:
    def __init__(self):
        self.ops = []  # (mode, fn, lo, hi, k, colour)

    def _add(self, mode, fn, lo, hi, k, col, sym):
        self.ops.append((mode, fn, np.array(lo, F), np.array(hi, F), k, None if col is None else np.array(col, F)))
        if sym:
            flip = V(-1, 1, 1)
            lo2, hi2 = np.array(lo, F) * flip, np.array(hi, F) * flip
            self.ops.append((mode, lambda P, fn=fn: fn(P * flip), np.minimum(lo2, hi2), np.maximum(lo2, hi2), k,
                             None if col is None else np.array(col, F)))
        return self

    def cone(self, a, b, ra, rb=None, k=0.03, col=None, sym=False, mode="+", squash=None):
        """Round cone; squash = (axis, factor): thinner (factor < 1) along that axis."""
        a, b = np.array(a, F), np.array(b, F)
        rb = ra if rb is None else rb
        ab = b - a
        L2 = max(float(ab @ ab), 1e-9)
        sq = None
        if squash is not None:
            ax = nrm(np.array(squash[0], F))
            sq = (ax, 1.0 / squash[1], squash[1])

        def fn(P):
            q = P - a
            t = np.clip((q @ ab) / L2, 0, 1)
            d = q - t[..., None] * ab
            if sq:
                c = d @ sq[0]
                d = d + (c * (sq[1] - 1))[..., None] * sq[0]
            r = ra + (rb - ra) * t
            o = np.sqrt((d * d).sum(-1)) - r
            return o * (0.5 + 0.5 * sq[2]) if sq else o
        r = max(ra, rb) * (max(1, squash[1]) if squash else 1)
        return self._add(mode, fn, np.minimum(a, b) - r, np.maximum(a, b) + r, k, col, sym)

    def chain(self, pts, radii, n=4, **kw):
        s = spline([list(p) + [r] for p, r in zip(pts, radii)], n) if len(pts) > 2 else np.array([list(p) + [r] for p, r in zip(pts, radii)], F)
        for i in range(len(s) - 1):
            self.cone(s[i, :3], s[i + 1, :3], max(float(s[i, 3]), 0.001), max(float(s[i + 1, 3]), 0.001), **kw)
        return self

    def ell(self, c, r, R=None, k=0.03, col=None, sym=False, mode="+"):
        c = np.array(c, F)
        r = np.array([r] * 3 if np.isscalar(r) else r, F)
        M = None if R is None else np.array(R, F)

        def fn(P):
            q = P - c
            if M is not None:
                q = q @ M  # into the local frame
            k0 = np.sqrt(((q / r) ** 2).sum(-1))
            k1 = np.sqrt(((q / (r * r)) ** 2).sum(-1))
            return np.where(k1 > 1e-6, k0 * (k0 - 1) / np.maximum(k1, 1e-6), -r.min())
        e = r if M is None else np.abs(M) @ r
        return self._add(mode, fn, c - e, c + e, k, col, sym)

    def box(self, c, h, R=None, round=0.01, k=0.02, col=None, sym=False, mode="+"):
        c, h = np.array(c, F), np.array(h, F)
        M = None if R is None else np.array(R, F)

        def fn(P):
            q = P - c
            if M is not None:
                q = q @ M
            q = np.abs(q) - (h - round)
            return np.sqrt((np.maximum(q, 0) ** 2).sum(-1)) + np.minimum(q.max(-1), 0) - round
        e = h if M is None else np.abs(M) @ h
        return self._add(mode, fn, c - e, c + e, k, col, sym)

    def fn(self, f, lo, hi, k=0.02, col=None, sym=False, mode="+"):
        return self._add(mode, f, lo, hi, k, col, sym)

    def disp(self, f):
        """Adds f(P) to the field (positive = carve in)."""
        self.ops.append(("d", f, None, None, 0, None))
        return self

    def clip(self, f, k=0.01):
        """Keeps only where f(P) < 0."""
        self.ops.append(("i", f, None, None, k, None))
        return self

    @staticmethod
    def _mix(mode, D, d, k):
        if mode == "+":
            h = np.maximum(k - np.abs(D - d), 0) / k
            return np.minimum(D, d) - h * h * k * 0.25
        d = -d if mode == "-" else d
        h = np.maximum(k - np.abs(D - d), 0) / k
        return np.maximum(D, d) + h * h * k * 0.25

    def eval(self, P):
        P = np.asarray(P, F)
        D = np.full(P.shape[:-1], 9.0, F)
        for mode, fn, lo, hi, k, _ in self.ops:
            if mode == "d":
                D = D + fn(P)
            else:
                D = self._mix(mode, D, fn(P), max(k, 1e-5))
        return D

    def normal(self, P, e=0.004):
        g = np.stack([self.eval(P + o) - self.eval(P - o) for o in np.eye(3, dtype=F) * e], -1)
        return nrm(g)

    def colour(self, P, width=0.02, default=(0.5, 0.5, 0.5)):
        w, c = np.full(P.shape[:-1], 1e-12, np.float64), np.zeros(P.shape, np.float64)
        for mode, fn, _, _, _, col in self.ops:
            if col is None or mode != "+":
                continue
            ww = np.exp(-np.clip(fn(P) / width, -6, 40))
            w += ww
            c += ww[..., None] * col
        return (c / w[..., None]).astype(F)

    def grid(self, vox):
        los = [o[2] for o in self.ops if o[0] == "+"]
        his = [o[3] for o in self.ops if o[0] == "+"]
        lo, hi = np.min(los, 0) - 5 * vox - 0.03, np.max(his, 0) + 5 * vox + 0.03
        n = np.ceil((hi - lo) / vox).astype(int) + 1
        ax = [lo[i] + np.arange(n[i], dtype=F) * vox for i in range(3)]
        D = np.full(tuple(n), 9.0, F)
        for mode, fn, a, b, k, _ in self.ops:
            if a is None:
                P = np.stack(np.meshgrid(*ax, indexing="ij"), -1)
                D = D + np.where(D < 8, fn(P), 0) if mode == "d" else self._mix(mode, D, fn(P), max(k, 1e-5))
                continue
            m = k + 4 * vox
            i0 = np.clip(np.floor((a - m - lo) / vox).astype(int), 0, n - 1)
            i1 = np.clip(np.ceil((b + m - lo) / vox).astype(int) + 1, 1, n)
            s = tuple(slice(i0[i], i1[i]) for i in range(3))
            P = np.stack(np.meshgrid(*(ax[i][s[i]] for i in range(3)), indexing="ij"), -1)
            D[s] = self._mix(mode, D[s], fn(P), max(k, 1e-5))
        return D, lo

    def mesh(self, vox):
        D, lo = self.grid(vox)
        v, q = surface_nets(D)
        P = (lo + v * vox).astype(F)
        for _ in range(2):  # pull onto the true surface
            d = self.eval(P)
            P = P - self.normal(P, vox * 0.5) * np.clip(d, -vox * 0.5, vox * 0.5)[:, None] * 0.8
        return P, q


def surface_nets(D):
    S = D < 0
    nx, ny, nz = D.shape
    cnt = np.zeros((nx - 1, ny - 1, nz - 1), F)
    pos = np.zeros((nx - 1, ny - 1, nz - 1, 3), F)
    sl = lambda o, n: slice(o, n - 1 + o)  # noqa: E731
    for ax in range(3):
        o1, o2 = [a for a in range(3) if a != ax]
        for a in (0, 1):
            for b in (0, 1):
                off0 = [0, 0, 0]
                off0[o1], off0[o2] = a, b
                off1 = list(off0)
                off1[ax] = 1
                s0 = tuple(sl(off0[i], D.shape[i]) for i in range(3))
                s1 = tuple(sl(off1[i], D.shape[i]) for i in range(3))
                d0, d1 = D[s0], D[s1]
                m = S[s0] != S[s1]
                t = np.where(m, d0 / np.where(m, d0 - d1, 1), 0)
                cnt += m
                for i in range(3):
                    pos[..., i] += m * (off0[i] + (t if i == ax else 0))
    act = cnt > 0
    idx = np.full(act.shape, -1, np.int64)
    idx[act] = np.arange(act.sum())
    c = np.argwhere(act)
    v = c + pos[act] / cnt[act][:, None]
    quads = []
    for ax in range(3):
        o1, o2 = (ax + 1) % 3, (ax + 2) % 3
        s0, s1 = [slice(None)] * 3, [slice(None)] * 3
        s0[ax], s1[ax] = slice(0, -1), slice(1, None)
        a, b = S[tuple(s0)], S[tuple(s1)]
        e = np.argwhere(a != b)
        e = e[(e[:, o1] > 0) & (e[:, o2] > 0) & (e[:, o1] < D.shape[o1] - 1) & (e[:, o2] < D.shape[o2] - 1)]
        inside = a[tuple(e.T)]
        u1, u2 = np.eye(3, dtype=int)[o1], np.eye(3, dtype=int)[o2]
        q = np.stack([idx[tuple((e - u1 - u2).T)], idx[tuple((e - u2).T)], idx[tuple(e.T)], idx[tuple((e - u1).T)]], 1)
        q[~inside] = q[~inside][:, ::-1]
        quads.append(q)
    return v, np.vstack(quads)


# ------------------------------------------------------------------ Blender meshes

def to_object(name, P, faces, mat, col=None, uv=None, smooth=True, normals=None):
    me = bpy.data.meshes.new(name)
    faces = np.asarray(faces)
    k = faces.shape[1]
    me.vertices.add(len(P))
    me.vertices.foreach_set("co", np.asarray(P, F).ravel())
    me.loops.add(faces.size)
    me.loops.foreach_set("vertex_index", faces.ravel().astype(np.int32))
    me.polygons.add(len(faces))
    me.polygons.foreach_set("loop_start", np.arange(0, faces.size, k, dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.full(len(faces), smooth))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(mat)
    if col is not None:
        set_colour(me, col)
    if uv is not None:
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray(uv, F)[faces.ravel()].ravel())
    if normals is not None:
        me.normals_split_custom_set_from_vertices(np.asarray(normals, F).tolist())
    return ob


def set_colour(me, col):
    a = me.color_attributes.get("Color") or me.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.concatenate([np.clip(col, 0, 1), np.ones((len(col), 1))], 1).astype(F).ravel())
    me.color_attributes.active_color = a


def verts(ob):
    a = np.empty(len(ob.data.vertices) * 3, F)
    ob.data.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


def box_uv(ob, scale, along=None):
    """Box projection; v runs along z on upright faces, or along y where along(centre) is True
    (so fur strokes follow a horizontal body and an upright leg)."""
    me = ob.data
    P = verts(ob)
    n, L = len(me.polygons), len(me.loops)
    N = np.empty(n * 3, F)
    me.polygons.foreach_get("normal", N)
    N = np.abs(N.reshape(-1, 3))
    C = np.empty(n * 3, F)
    me.polygons.foreach_get("center", C)
    C = C.reshape(-1, 3)
    tot = np.empty(n, np.int32)
    me.polygons.foreach_get("loop_total", tot)
    li = np.empty(L, np.int32)
    me.loops.foreach_get("vertex_index", li)
    fi = np.repeat(np.arange(n), tot)
    ax = N.argmax(1)[fi]
    hor = along(C)[fi] if along is not None else np.zeros(L, bool)
    p = P[li]
    u = np.where(ax == 0, np.where(hor, p[:, 2], p[:, 1]), p[:, 0])
    w = np.where(ax == 0, np.where(hor, p[:, 1], p[:, 2]), np.where(ax == 1, p[:, 2], p[:, 1]))
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", (np.stack([u, w], 1) * scale).astype(F).ravel())


def occlusion(sdf, P, N, hs=(0.02, 0.06, 0.14)):
    o = 0
    for h in hs:
        o = o + np.clip(sdf.eval(P + N * h) / h, 0, 1)
    return o / len(hs)


def body(name, sdf, mat, vox, tris, paint=None, uv=3.0, along=None, width=0.02, ao=0.65, smooth=True):
    """Field -> decimated, painted mesh. paint(P, N, C) -> C adjusts the colours."""
    P, q = sdf.mesh(vox)
    ob = to_object(name, P, q, mat)
    full = len(q) * 2
    if tris and full > tris:
        m = ob.modifiers.new("dec", "DECIMATE")
        m.ratio = tris / full
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.modifier_apply(modifier="dec")
        ob.data.polygons.foreach_set("use_smooth", np.full(len(ob.data.polygons), smooth))
    P = verts(ob)
    N = sdf.normal(P)
    C = sdf.colour(P, width)
    if paint:
        C = paint(P, N, C)
    if ao:
        C = C * (1 - ao + ao * occlusion(sdf, P, N))[:, None]
    set_colour(ob.data, C)
    box_uv(ob, uv, along)
    return ob


def surface_samples(ob, n, rng):
    """n random points on the mesh, with the barycentric-mixed colour."""
    me = ob.data
    me.calc_loop_triangles()
    T = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", T)
    T = T.reshape(-1, 3)
    P = verts(ob)
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    ar = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    i = rng.choice(len(T), n, p=ar / ar.sum())
    r1, r2 = np.sqrt(rng.random(n)), rng.random(n)
    w = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1)[..., None]
    col = np.empty(len(P) * 4, F)
    me.color_attributes["Color"].data.foreach_get("color", col)
    col = col.reshape(-1, 4)[:, :3]
    return (P[T[i]] * w).sum(1).astype(F), (col[T[i]] * w).sum(1).astype(F)


def fur(name, ob, sdf, mat, flow, region, rng, tries=20000, spacing=0.45, lift=0.22, tip=1.5, root=0.6,
        stations=5, uv=6.0, curl=0.25, body_normal=0.55, thick=0.3, pal=None, split=1):
    """Layered pointed locks. region(P, N) -> (length, width), 0 = none; flow(P, N) -> direction."""
    P, C = surface_samples(ob, tries, rng)
    N = sdf.normal(P, 0.01)
    L, W = region(P, N)
    L = np.broadcast_to(L, len(P)).copy()
    W = np.broadcast_to(W, len(P)).copy()
    ok = (L > 0.008) & (W > 0.002)
    P, C, N, L, W = P[ok], C[ok], N[ok], L[ok], W[ok]
    # Dart throwing: keep points at least spacing * mean(L, W) apart.
    R = spacing * np.sqrt(L * W)
    cell = max(float(R.max()), 1e-3)
    table, keep = {}, []
    for i in range(len(P)):
        key = tuple((P[i] // cell).astype(int))
        good = True
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for j in table.get((key[0] + dx, key[1] + dy, key[2] + dz), ()):
                        if ((P[i] - P[j]) ** 2).sum() < (0.5 * (R[i] + R[j])) ** 2:
                            good = False
                            break
        if good:
            table.setdefault(key, []).append(i)
            keep.append(i)
    P, C, N, L, W = P[keep], C[keep], N[keep], L[keep], W[keep]
    n = len(P)
    fl = flow(P, N) + rng.normal(0, curl, (n, 3))
    if split > 1:  # each lock = a tuft of narrower strands fanning from one root
        fl = nrm(fl)
        k = np.tile(np.arange(split), n) - (split - 1) / 2
        P, C, N, L, W, fl = (np.repeat(a, split, 0) for a in (P, C, N, L, W, fl))
        n = len(P)
        sd = np.cross(N, fl)
        P = P + (sd * (k * W * 0.3)[:, None]).astype(F) + (fl * (L * rng.uniform(-0.12, 0.12, n))[:, None]).astype(F)
        fl = fl + sd * (k * 0.17 + rng.normal(0, 0.07, n))[:, None]
        L, W = L * (1 - 0.16 * np.abs(k)) * rng.uniform(0.8, 1.1, n), W * 0.56
    fl = nrm(fl - (fl * N).sum(1, keepdims=True) * N).astype(F)
    L = L * rng.uniform(0.75, 1.25, n)
    W = W * rng.uniform(0.8, 1.2, n)
    side = np.cross(N, fl)
    bend = rng.normal(0, 0.18, n)
    hl = lift * rng.uniform(0.6, 1.4, n)
    Vt, Nt, Ct, Uv, Fc = [], [], [], [], []
    prof = lambda s: 0.72 + 0.28 * (s / 0.35) if s < 0.35 else max(1 - ((s - 0.35) / 0.65) ** 1.5, 0.0)  # noqa: E731
    br = rng.uniform(0.86, 1.14, n)
    hue = rng.normal(0, 0.03, (n, 3))
    if pal is not None:
        C = np.array(pal, F)[rng.integers(0, len(pal), n)]
    pc = P - fl * (L * 0.12)[:, None]
    for si in range(stations):
        s = si / (stations - 1)
        q = pc + fl * (L * s)[:, None] + side * (bend * L * s * s)[:, None]
        nn = sdf.normal(q, 0.01)
        h = W * thick * math.sin(math.pi * min(0.15 + 0.6 * s, 1)) + hl * L * s ** 1.6 - W * 0.12 * (1 - s)
        q = q + nn * (h - np.clip(sdf.eval(q), -0.2, 0.2))[:, None]
        w = W * 0.5 * prof(s) if s < 1 else W * 0.02
        ridge = W * thick * (1 - s * 0.7)
        sd = nrm(np.cross(nn, fl))
        for j, off in enumerate((-1, 0, 1)):
            vv = q + sd * (w * off)[:, None] - nn * (ridge * (0.75 if off else 0.0))[:, None]
            Vt.append(vv)
            Nt.append(nrm(nn * body_normal + nrm(nn + sd * off * 0.9) * (1 - body_normal)))
            shade = lerp(root, tip, s ** 0.9) * (1.0 if off == 0 else 0.86)
            Ct.append(np.clip(C * (shade * br)[:, None] * (1 + hue), 0, 1))
            Uv.append(np.stack([(off * 0.5 + 0.5) * W * uv + br * 9, L * s * uv + br * 5], 1))
    Vt, Nt, Ct, Uv = (np.stack(a, 1) for a in (Vt, Nt, Ct, Uv))  # n, stations*3, .
    m = stations * 3
    for si in range(stations - 1):
        for j in (0, 1):
            a = si * 3 + j
            Fc.append((a, a + 3, a + 4, a + 1))
    Fc = (np.array(Fc)[None] + (np.arange(n) * m)[:, None, None]).reshape(-1, 4)
    o = to_object(name, Vt.reshape(-1, 3), Fc, mat, Ct.reshape(-1, 3), Uv.reshape(-1, 2), normals=Nt.reshape(-1, 3))
    o["stations"] = stations  # marks layered locks, see creatures_game.py
    return o


def spikes(name, items, mat, seg=8, steps=6):
    """Curved horns, claws, teeth, thorns, branches: items of (points, radii, base colour, tip colour)."""
    Vt, Fc, Ct, Uv, base = [], [], [], [], 0
    for it in items:
        pts, radii, c0, c1 = it[:4]
        s = spline([list(p) + [r] for p, r in zip(pts, radii)], steps)
        p, r = s[:, :3], np.maximum(s[:, 3], 0.0004)
        m = len(p)
        t = nrm(np.gradient(p, axis=0))
        ref = V(0, 0, 1) if abs(t[0][2]) < 0.9 else V(1, 0, 0)
        u = nrm(np.cross(t[0], ref))
        acc = 0.0
        for i in range(m):
            u = nrm(u - t[i] * (u @ t[i]))
            w = np.cross(t[i], u)
            if i:
                acc += float(np.linalg.norm(p[i] - p[i - 1]))
            for k in range(seg):
                a = 2 * math.pi * k / seg
                Vt.append(p[i] + (u * math.cos(a) + w * math.sin(a)) * r[i])
                Ct.append(lerp(np.array(c0), np.array(c1), i / (m - 1)))
                Uv.append((k / seg * 0.4, acc * 4))
            if i:
                for k in range(seg):
                    k2 = (k + 1) % seg
                    Fc.append((base + (i - 1) * seg + k, base + (i - 1) * seg + k2, base + i * seg + k2, base + i * seg + k))
        Vt += [p[-1], p[0]]
        Ct += [np.array(c1), np.array(c0)]
        Uv += [(0, acc * 4), (0, 0)]
        e = base + m * seg
        for k in range(seg):
            k2 = (k + 1) % seg
            Fc.append((base + (m - 1) * seg + k, base + (m - 1) * seg + k2, e, e))
            Fc.append((base + k2, base + k, e + 1, e + 1))
        base = e + 2
    Fc = np.array(Fc)
    tri = Fc[Fc[:, 2] == Fc[:, 3]][:, :3]
    quad = Fc[Fc[:, 2] != Fc[:, 3]]
    allt = np.vstack([tri, quad[:, [0, 1, 2]], quad[:, [0, 2, 3]]])
    return to_object(name, np.array(Vt, F), allt, mat, np.array(Ct, F), np.array(Uv, F))


def eyes(name, items, mat, seg=12):
    """Spheres: items of (centre, radius, colour)."""
    Vt, Fc, Ct, base = [], [], [], 0
    rows = seg // 2
    for c, r, col in items:
        for i in range(rows + 1):
            a = math.pi * i / rows
            for k in range(seg):
                b = 2 * math.pi * k / seg
                Vt.append(np.array(c) + r * np.array((math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a))))
                Ct.append(col)
        for i in range(rows):
            for k in range(seg):
                k2 = (k + 1) % seg
                Fc.append((base + i * seg + k, base + (i + 1) * seg + k, base + (i + 1) * seg + k2, base + i * seg + k2))
        base += (rows + 1) * seg
    Vt = np.array(Vt, F)
    return to_object(name, Vt, np.array(Fc), mat, np.array(Ct, F), Vt[:, :2])


def join(name, objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = ob.data.name = name
    return ob


def hit(sdf, p, d, reach=0.5):
    """Last surface point met going from p along d."""
    d = nrm(np.array(d, F))
    t = np.linspace(0, reach, 400, dtype=F)
    P = np.array(p, F) + t[:, None] * d
    inside = np.nonzero(sdf.eval(P) < 0)[0]
    return P[inside[-1]] if len(inside) else P[0]


def creep(sdf, p, d, length, rng, steps=16, wander=0.35, out=0.0):
    """Path crawling over the surface from p towards d."""
    p, d, pts = np.array(p, F), nrm(np.array(d, F)), []
    for _ in range(steps):
        for _ in range(3):
            p = p - sdf.normal(p[None], 0.01)[0] * float(np.clip(sdf.eval(p[None])[0], -0.1, 0.1))
        n = sdf.normal(p[None], 0.01)[0]
        pts.append(p + n * out)
        d = nrm(d + rng.normal(0, wander, 3).astype(F))
        d = nrm(d - n * float(d @ n))
        p = p + d * length / steps
    return pts

"""The OATHLESS lettering and emblems, drawn from scratch (own letters, no font): O is a broken oath ring, T a sword.
Plain Python + numpy (Blender's own Python will do):
  python3 tools/blender/title_logo.py [only=gold,stone] [out=/dir]
-> <out>/logo_<style>.png, emblem_<kind>_<style>.png with a transparent background."""
import math
import os
import struct
import sys
import zlib

import numpy as np

ARGS = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = ARGS.get("out", os.path.join(ROOT, "docs/title/logo"))


# ---------------------------------------------------------------- shapes: a glyph = (solid polygons, holes), cap height 1

def curve(a, b, c, n=14):
    """Quadratic curve a -> c pulled to b."""
    t = np.linspace(0, 1, n)[:, None]
    a, b, c = map(np.array, (a, b, c))
    return list(map(tuple, (1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c))


def beam(p, q, w, flare=1.9, flare2=None, cup=0.018):
    """A stroke from p to q, waisted in the middle, flaring to sharp, slightly hollow ends."""
    p, q = np.array(p, float), np.array(q, float)
    d = q - p
    length = np.hypot(*d)
    d /= length
    n = np.array([-d[1], d[0]])
    h1, h2, m = w * 0.5 * flare, w * 0.5 * (flare if flare2 is None else flare2), w * 0.5
    reach = min(0.16, length * 0.4)

    def at(along, side):
        return tuple(p + d * along + n * side)
    out = []
    for s in (1, -1):
        edge = curve(at(0, s * h1), at(reach * 0.35, s * m * 1.02), at(reach, s * m)) + curve(at(length - reach, s * m), at(length - reach * 0.35, s * m * 1.02), at(length, s * h2))
        out.append(edge)
    end = curve(at(length, h2), at(length - cup * 2, 0), at(length, -h2), 8)
    start = curve(at(0, -h1), at(cup * 2, 0), at(0, h1), 8)
    return out[0] + end[1:-1] + out[1][::-1] + start[1:-1]


def ring(c, rx, ry, a0=0.0, a1=360.0, n=110):
    t = np.radians(np.linspace(a0, a1, n))
    return [(c[0] + rx * math.cos(x), c[1] + ry * math.sin(x)) for x in t]


def spine(points, widths, n=90):
    """A stroke of changing width along a smooth line through the points."""
    P = np.array(points, float)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    k = len(points) - 1
    out, ws = [], []
    for t in np.linspace(0, k - 1e-6, n):
        i = int(t)
        f = t - i
        a, b, c, d = P[i:i + 4]
        out.append(0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3))
        ws.append(np.interp(t, range(k + 1), widths))
    out, ws = np.array(out), np.array(ws)[:, None] * 0.5
    d = np.gradient(out, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    nn = np.stack([-d[:, 1], d[:, 0]], 1)
    return list(map(tuple, out + nn * ws)) + list(map(tuple, (out - nn * ws)[::-1]))


S = 0.135  # a stem


def glyph_o(broken=True):
    c = (0.5, 0.5)
    solid = [ring(c, 0.5, 0.53)]
    holes = [ring((0.5, 0.5), 0.345, 0.405)]
    if broken:  # the oath is broken: a jagged crack through the ring
        holes.append([(0.70, 0.78), (0.79, 0.845), (0.775, 0.90), (0.87, 0.955), (0.93, 1.05), (0.99, 1.02), (0.905, 0.915), (0.845, 0.875), (0.855, 0.815), (0.745, 0.735)])
        holes.append([(0.13, 0.30), (0.075, 0.275), (0.085, 0.235), (-0.02, 0.185), (-0.04, 0.225), (0.05, 0.268), (0.045, 0.305), (0.14, 0.335)])
    return solid, holes, 1.0


def glyph_a():
    thin = beam((0.06, 0), (0.40, 0.93), 0.085, 2.5, 1.0)
    thick = [p for p in beam((0.86, 0), (0.44, 1.0), 0.155, 1.7, 1.0)]
    tip = [(0.365, 0.80), (0.33, 0.935), (0.43, 1.075), (0.515, 0.99), (0.50, 0.80)]
    return [thin, thick, tip, beam((0.2, 0.30), (0.74, 0.30), 0.062, 1.0)], [], 0.92


def glyph_t(sword=True):
    if not sword:
        return [beam((0.42, 0), (0.42, 1.0), S), beam((0.0, 0.955), (0.84, 0.955), 0.07, 2.4)], [], 0.84
    x = 0.42
    blade = [(x - 0.075, 0.92), (x - 0.066, 0.1), (x - 0.056, -0.16), (x, -0.36), (x + 0.056, -0.16), (x + 0.066, 0.1), (x + 0.075, 0.92)]
    guard = curve((x - 0.43, 0.845), (x - 0.3, 0.925), (x, 0.915)) + curve((x, 0.915), (x + 0.3, 0.925), (x + 0.43, 0.845)) \
        + curve((x + 0.455, 0.965), (x + 0.28, 0.99), (x, 1.02)) + curve((x, 1.02), (x - 0.28, 0.99), (x - 0.455, 0.965))
    grip = [(x - 0.036, 1.0), (x - 0.047, 1.12), (x - 0.034, 1.25), (x + 0.034, 1.25), (x + 0.047, 1.12), (x + 0.036, 1.0)]
    pommel = [(x, 1.395), (x + 0.085, 1.31), (x, 1.225), (x - 0.085, 1.31)]
    return [blade, guard, grip, pommel], [], 0.84


def glyph_h():
    return [beam((0.09, 0), (0.09, 1), S), beam((0.71, 0), (0.71, 1), S), beam((0.07, 0.52), (0.73, 0.52), 0.06, 1.0)], [], 0.86


def glyph_l():
    return [beam((0.09, 0), (0.09, 1), S), spine([(0.09, 0.035), (0.35, 0.035), (0.50, 0.06), (0.575, 0.2)], [0.07, 0.07, 0.09, 0.02])], [], 0.60


def glyph_e():
    return [beam((0.09, 0), (0.09, 1), S), spine([(0.09, 0.035), (0.35, 0.035), (0.50, 0.06), (0.57, 0.19)], [0.07, 0.07, 0.09, 0.02]),
            spine([(0.09, 0.965), (0.34, 0.965), (0.47, 0.94), (0.53, 0.82)], [0.07, 0.07, 0.09, 0.02]), beam((0.1, 0.52), (0.44, 0.52), 0.056, 1.0, 2.5)], [], 0.60


def glyph_s():
    return [spine([(0.515, 0.80), (0.455, 0.925), (0.30, 0.975), (0.135, 0.895), (0.115, 0.725), (0.265, 0.565), (0.43, 0.425), (0.50, 0.27), (0.43, 0.10), (0.26, 0.025), (0.10, 0.075), (0.03, 0.22)],
                  [0.015, 0.085, 0.065, 0.10, 0.135, 0.155, 0.155, 0.135, 0.10, 0.065, 0.09, 0.015])], [], 0.56


def word(sword=True, broken=True, track=0.105):
    x, out = 0.0, []
    for g in (glyph_o(broken), glyph_a(), glyph_t(sword), glyph_h(), glyph_l(), glyph_e(), glyph_s(), glyph_s()):
        out.append(([[(p[0] + x, p[1]) for p in poly] for poly in g[0]], [[(p[0] + x, p[1]) for p in poly] for poly in g[1]]))
        x += g[2] + track
    # optical: A tucks under the O, the sword's guard over A and H
    return out, x - track


def emblem_ring():
    """The broken oath ring with the sword driven through it."""
    solid, holes, _ = glyph_o(True)
    r = ([[((p[0] - 0.5) * 1.5, (p[1] - 0.5) * 1.42 - 0.17) for p in q] for q in solid], [[((p[0] - 0.5) * 1.5, (p[1] - 0.5) * 1.42 - 0.17) for p in q] for q in holes])
    sw = [[((p[0] - 0.42) * 1.15, (p[1] - 0.5) * 1.45) for p in q] for q in glyph_t()[0]]
    gap = [[(p[0] * 1.0 + (0.045 if p[0] > 0 else -0.045 if p[0] < 0 else 0), p[1]) for p in q] for q in sw]
    return [(r[0], r[1] + gap), (sw, [])]


def emblem_tree():
    """A tree whose roots and crown grow out of the broken ring."""
    rng = np.random.default_rng(5)
    solid, holes, _ = glyph_o(True)
    k = 1.75
    rings = [((np.array(q) - 0.5) * k).tolist() for q in solid]
    thin = [ring((0, 0), 0.435 * k, 0.465 * k)] + [((np.array(q) - 0.5) * k * 1.0).tolist() for q in holes[1:]]
    limbs = []

    def grow(p, ang, length, w, depth, up):
        q = (p[0] + math.cos(ang) * length, p[1] + math.sin(ang) * length)
        m = ((p[0] + q[0]) / 2 + rng.normal(0, length * 0.09), (p[1] + q[1]) / 2 + rng.normal(0, length * 0.06))
        limbs.append(spine([p, m, q], [w, w * 0.8, w * 0.6 if depth else 0.006], 24))
        if depth == 0 or math.hypot(*q) > 0.70:
            return
        for s in ((-1, 1) if depth < 4 else (-1, 0.12, 1)):
            grow(q, ang + s * rng.uniform(0.34, 0.62) + (0.06 if up else -0.06) * math.cos(ang) * 1.5, length * rng.uniform(0.70, 0.84), w * 0.6, depth - 1, up)
    limbs.append(spine([(0, -0.30), (0.02, -0.1), (-0.01, 0.12)], [0.17, 0.105, 0.11]))
    grow((-0.01, 0.10), math.pi / 2, 0.15, 0.10, 4, True)
    grow((-0.005, 0.0), math.pi * 0.80, 0.26, 0.065, 3, True)
    grow((-0.005, 0.03), math.pi * 0.20, 0.26, 0.065, 3, True)
    for a, l in ((-1.57, 0.2), (-2.35, 0.24), (-0.80, 0.24)):
        grow((0, -0.27), a, l, 0.085, 2, False)
    return [(rings, thin), (limbs, [])]


def emblem_wolf():
    """A wolf's head in hard facets inside the ring."""
    solid, holes, _ = glyph_o(True)
    k = 1.75
    rings = [((np.array(q) - 0.5) * k).tolist() for q in solid]
    thin = [ring((0, 0), 0.435 * k, 0.465 * k)] + [((np.array(q) - 0.5) * k).tolist() for q in holes[1:]]
    half = [(0.0, 0.17), (0.13, 0.25), (0.22, 0.60), (0.36, 0.28), (0.47, 0.06), (0.40, 0.04), (0.45, -0.14), (0.345, -0.12), (0.36, -0.30), (0.235, -0.27), (0.135, -0.42), (0.085, -0.56), (0.0, -0.61)]
    head = half + [(-x, y) for x, y in half[::-1][1:-1]]
    cut = []
    for s in (1, -1):
        cut.append([(s * x, y) for x, y in [(0.105, -0.015), (0.27, 0.085), (0.235, -0.015), (0.16, -0.06)]])  # eyes
        cut.append([(s * x, y) for x, y in [(0.215, 0.44), (0.17, 0.24), (0.275, 0.23)]])  # ears
        cut.append([(s * x, y) for x, y in [(0.02, 0.10), (0.032, 0.10), (0.085, -0.30), (0.07, -0.32)]])  # the bridge of the nose
        cut.append([(s * x, y) for x, y in [(0.125, -0.17), (0.235, -0.25), (0.14, -0.215), (0.10, -0.40), (0.085, -0.40)]])  # cheeks
    cut.append([(-0.075, -0.40), (0.075, -0.40), (0.03, -0.475), (0.008, -0.49), (0.008, -0.56), (-0.008, -0.56), (-0.008, -0.49), (-0.03, -0.475)])
    return [(rings, thin), ([head], cut)]


# ---------------------------------------------------------------- raster

def inside(poly, X, Y):
    P = np.asarray(poly, float)
    r = np.zeros(X.shape, bool)
    a, b = P, np.roll(P, -1, 0)
    for (x1, y1), (x2, y2) in zip(a, b):
        if y1 == y2:
            continue
        c = (Y > min(y1, y2)) & (Y <= max(y1, y2))
        r[c] ^= X[c] < x1 + (Y[c] - y1) * (x2 - x1) / (y2 - y1)
    return r


def resample(poly, step):
    P = np.asarray(poly, float)
    Q = np.roll(P, -1, 0)
    out = []
    for p, q in zip(P, Q):
        n = max(1, int(np.hypot(*(q - p)) / step))
        out.append(p + (q - p) * (np.arange(n) / n)[:, None])
    return np.vstack(out)


def field(parts, W, H, scale, ox, oy):
    """Signed distance in pixels (inside > 0) and the direction away from the nearest edge, over the canvas."""
    best = np.full((H, W), -1e9, np.float32)
    gx, gy = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)
    M = 40
    for solid, holes in parts:
        px = [np.column_stack([np.array(p)[:, 0] * scale + ox, oy - np.array(p)[:, 1] * scale]) for p in solid]
        hx = [np.column_stack([np.array(p)[:, 0] * scale + ox, oy - np.array(p)[:, 1] * scale]) for p in holes]
        allp = np.vstack(px)
        x0, y0 = np.maximum(np.floor(allp.min(0)).astype(int) - M, 0)
        x1, y1 = np.floor(allp.max(0)).astype(int) + M
        x1, y1 = min(x1, W), min(y1, H)
        X, Y = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        ins = np.zeros(X.shape, bool)
        for p in px:
            ins |= inside(p, X, Y)
        for p in hx:
            ins &= ~inside(p, X, Y)
        B = []
        for i, p in enumerate(px):
            s = resample(p, 1.5)
            keep = np.ones(len(s), bool)
            for j, o in enumerate(px):
                if j != i:
                    keep &= ~inside(o, s[:, 0], s[:, 1])
            for o in hx:
                keep &= ~inside(o, s[:, 0], s[:, 1])
            B.append(s[keep])
        for i, p in enumerate(hx):
            s = resample(p, 1.5)
            keep = np.zeros(len(s), bool)
            for o in px:
                keep |= inside(o, s[:, 0], s[:, 1])
            for j, o in enumerate(hx):
                if j != i:
                    keep &= ~inside(o, s[:, 0], s[:, 1])
            B.append(s[keep])
        B = np.vstack(B).astype(np.float32)
        P = np.column_stack([X.ravel(), Y.ravel()]).astype(np.float32)
        d2, near = np.empty(len(P), np.float32), np.empty((len(P), 2), np.float32)
        for k in range(0, len(P), 20000):
            q = P[k:k + 20000]
            D = (q[:, None, 0] - B[None, :, 0]) ** 2 + (q[:, None, 1] - B[None, :, 1]) ** 2
            i = D.argmin(1)
            d2[k:k + 20000] = D[np.arange(len(q)), i]
            near[k:k + 20000] = B[i]
        d = np.sqrt(d2).reshape(X.shape)
        v = (P - near).reshape(*X.shape, 2) / np.maximum(d, 1e-3)[..., None]
        sd = np.where(ins, d, -d)
        box = (slice(y0, y1), slice(x0, x1))
        take = sd > best[box]
        best[box][take] = sd[take]
        gx[box][take] = v[..., 0][take]
        gy[box][take] = v[..., 1][take]
    return best, gx, gy


def noise(W, H, cell, seed, octaves=4):
    rng = np.random.default_rng(seed)
    out, amp, tot = np.zeros((H, W)), 1.0, 0.0
    for _ in range(octaves):
        gw, gh = int(W / cell) + 3, int(H / cell) + 3
        g = rng.random((gh, gw))
        x, y = np.arange(W) / cell, np.arange(H) / cell
        xi, yi = x.astype(int), y.astype(int)
        fx, fy = x - xi, y - yi
        fx, fy = fx * fx * (3 - 2 * fx), (fy * fy * (3 - 2 * fy))[:, None]
        a = g[yi][:, xi] * (1 - fx) + g[yi][:, xi + 1] * fx
        b = g[yi + 1][:, xi] * (1 - fx) + g[yi + 1][:, xi + 1] * fx
        out += (a * (1 - fy) + b * fy) * amp
        tot += amp
        amp *= 0.5
        cell = max(cell / 2, 1.01)
    return out / tot


def blur(a, r):
    for _ in range(3):
        for ax in (0, 1):
            c = np.cumsum(np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in (0, 1)], mode="edge"), ax)
            n = a.shape[ax]
            a = (np.take(c, range(2 * r + 1, 2 * r + 1 + n), ax) - np.take(c, range(n), ax)) / (2 * r + 1)
    return a


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * t[..., None]


def col(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def shade(parts, W, H, scale, ox, oy, style):
    d, gx, gy = field(parts, W, H, scale, ox, oy)
    u = scale / 300.0  # sizes below are for a cap height of 300 px
    n1, n2, n3 = noise(W, H, 90 * u, 1), noise(W, H, 16 * u, 2), noise(W, H, 3.2 * u, 3, 2)
    a = np.clip(d + 0.5, 0, 1)
    if style == "stone":  # chipped edges
        d = d - (smooth(0.55, 0.8, n2) * 4 + smooth(0.66, 0.85, n1) * 4) * u
        a = np.clip(d + 0.5, 0, 1)
    bevel = {"gold": 30, "steel": 60, "stone": 13, "bronze": 22, "ember": 16, "flat": 1}[style] * u
    slope = np.where(d < bevel, 1.0, 0.0) if style in ("steel",) else 1 - smooth(bevel * 0.75, bevel * 1.25, d)
    ny, nx = np.gradient(n2 * 5 * u + n3 * 1.6 * u)
    rough = {"gold": 0.5, "steel": 0.45, "stone": 1.7, "bronze": 1.3, "ember": 1.5, "flat": 0}[style]
    N = np.dstack([-gx * slope * 0.95 - nx * rough, -gy * slope * 0.95 - ny * rough, np.full(d.shape, 0.72)])
    N /= np.linalg.norm(N, axis=2)[..., None]
    L = np.array([-0.42, -0.66, 0.62]); L /= np.linalg.norm(L)
    R = np.array([0.7, 0.45, 0.35]); R /= np.linalg.norm(R)
    lit = np.clip(N @ L, 0, 1)
    rim = np.clip(N @ R, 0, 1) ** 2
    Hh = L + [0, 0, 1]; Hh /= np.linalg.norm(Hh)
    spec = np.clip(N @ Hh, 0, 1) ** 42
    y = np.clip((np.arange(H)[:, None] - (oy - scale)) / scale, -0.4, 1.4) * np.ones((1, W))
    edge = np.clip(4.2 * u - d, 0, 1) * (d > 0)
    glow = np.zeros((H, W, 3))
    if style == "gold":
        base = mix(np.broadcast_to(col("#f4d79a"), (H, W, 3)), col("#a8762f"), np.clip(y, 0, 1))
        c = base * (0.13 + 1.15 * lit[..., None] ** 1.25) + spec[..., None] * col("#fff0c8") * 0.75 + rim[..., None] * col("#7a4a20") * 0.35
        c *= (0.80 + 0.32 * n2)[..., None]
        c = mix(c, col("#2a1a0c"), smooth(0.60, 0.78, n1) * smooth(0.45, 0.7, n2) * 0.65)
    elif style == "steel":
        base = mix(np.broadcast_to(col("#c9d3d8"), (H, W, 3)), col("#5c6a74"), np.clip(y, 0, 1))
        c = base * (0.07 + 1.1 * lit[..., None] ** 1.5) + spec[..., None] * 0.7 + rim[..., None] * col("#ff9d4a") * 0.5
        streak = noise(W, H, 5 * u, 9, 2)
        c *= (0.78 + 0.35 * streak)[..., None]
        c = mix(c, col("#4a2a17") * (0.4 + lit[..., None]), smooth(0.58, 0.72, n1) * smooth(0.42, 0.62, n2) * 0.75)
        c = mix(c, col("#e6c27a"), edge * 0.35)
    elif style == "stone":
        base = mix(np.broadcast_to(col("#c2c1b6"), (H, W, 3)), col("#83867a"), smooth(0.3, 0.75, n1))
        c = base * (0.16 + 1.05 * lit[..., None]) * (0.72 + 0.5 * n3)[..., None]
        crack = np.abs(noise(W, H, 70 * u, 21, 5) - 0.5)
        c *= (0.35 + 0.65 * smooth(0.0, 0.012, crack))[..., None]
        up = smooth(0.15, 0.7, -N[..., 1]) * 0.8 + smooth(0.55, 0.15, y) * 0.35
        moss = smooth(0.56, 0.74, up * 0.55 + n1 * 0.45 + n2 * 0.22)
        c = mix(c, (mix(np.broadcast_to(col("#6c7c2c"), (H, W, 3)), col("#2c3a14"), n3)) * (0.35 + 0.9 * lit[..., None]), moss * 0.92)
    elif style == "bronze":
        base = mix(np.broadcast_to(col("#c98d4e"), (H, W, 3)), col("#6a3f20"), np.clip(y, 0, 1))
        c = base * (0.10 + 1.1 * lit[..., None] ** 1.3) + spec[..., None] * col("#ffdca0") * 0.5
        c = mix(c, col("#4f9c86") * (0.25 + 0.85 * lit[..., None]), smooth(0.44, 0.62, n1 * 0.6 + n2 * 0.45) * 0.8)
    elif style == "ember":
        c = col("#26201c") * (0.25 + 1.2 * lit[..., None]) * (0.7 + 0.5 * n3)[..., None] + rim[..., None] * col("#ff7a2a") * 0.25
        crack = np.abs(noise(W, H, 60 * u, 33, 4) - 0.5)
        heat = smooth(0.022, 0.0, crack) * smooth(0.36, 0.62, n1 + 0.25 * np.clip(y, 0, 1))
        c += heat[..., None] * col("#ff8a30") * 1.7 + (smooth(0.07, 0.0, crack) * smooth(0.4, 0.65, n1 + 0.25 * np.clip(y, 0, 1)))[..., None] * col("#c02a08") * 0.6
        c = mix(c, col("#ffb765"), edge * 0.6)
    else:
        c = mix(np.broadcast_to(col("#f7e3b2"), (H, W, 3)), col("#cda25c"), np.clip(y, 0, 1)) * (0.93 + 0.1 * n2)[..., None]
    # shadow and, for the ember, the glow behind it
    big = np.clip(d + 0.5, 0, 1)
    sh = blur(np.roll(big, int(7 * u), 0), max(1, int(9 * u))) * 0.75
    if style == "ember":
        g = blur(big, max(1, int(26 * u)))
        glow = g[..., None] * col("#ff5a14") * 0.55
        sh = np.maximum(sh, g * 0.45)
    A = a + sh * (1 - a)
    rgb = (np.clip(c, 0, 1) * a[..., None] + glow * (1 - a[..., None]) * 0.6) / np.maximum(A, 1e-4)[..., None]
    return np.dstack([np.clip(rgb, 0, 1), A])


def save(name, im):
    d = (im * 255 + 0.5).astype(np.uint8)
    h, w = d.shape[:2]
    raw = np.zeros((h, w * 4 + 1), np.uint8)
    raw[:, 1:] = d.reshape(h, -1)

    def chunk(t, b):
        return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b))
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name + ".png"), "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw.tobytes(), 6)) + chunk(b"IEND", b""))
    print(name, w, h, flush=True)


if __name__ == "__main__":
    only = ARGS["only"].split(",") if "only" in ARGS else ["gold", "steel", "stone", "bronze", "ember", "flat"]
    for st in only:
        parts, width = word()
        s = 270
        save("logo_" + st, shade(parts, int(width * s) + 120, int(1.85 * s) + 60, s, 60, int(1.42 * s) + 30, st))
        for kind, parts in (("ring", emblem_ring()), ("tree", emblem_tree()), ("wolf", emblem_wolf())):
            save("emblem_%s_%s" % (kind, st), shade(parts, 900, 900 if kind != "ring" else 1120, 440 if kind != "ring" else 420, 450, 450 if kind != "ring" else 590, st))

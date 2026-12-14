"""Procedural textures for the Wildwood forest kit (numpy, runs inside Blender).

Everything is painted from noise and simple anti-aliased shapes, seeded, so a
rerun gives the same pixels. Two groups:

* model textures  (assets/source_models/wildwood/textures): bark, wood ends,
  granite, a neutral detail map and the foliage atlas (alpha cut-outs). They
  are kept fairly neutral in hue; the models tint them with vertex colour.
* ground textures (assets/textures/ground): tileable 1024 px terrain for the
  level's ground shader – grass, dry grass, forest floor, moss, dirt, mud,
  gravel.

Light always comes from the upper left (as in the sprite studio), so the
painted relief matches the rendered props.
"""

import math
import os
import zlib

import numpy as np

F = np.float32


# ---------------------------------------------------------------- basics

def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], F)


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def lerp(a, b, t):
    t = np.asarray(t, F)
    if t.ndim == 2:
        t = t[..., None]
    return a + (b - a) * t


def tnoise(h, w, ch, cw, rng):
    """Tileable value noise, h x w pixels over a ch x cw lattice, 0..1."""
    g = rng.random((ch, cw)).astype(F)
    y = np.arange(h, dtype=F) / h * ch
    x = np.arange(w, dtype=F) / w * cw
    y0 = np.floor(y).astype(int)
    x0 = np.floor(x).astype(int)
    fy = y - y0
    fx = x - x0
    fy = (fy * fy * (3 - 2 * fy))[:, None]
    fx = (fx * fx * (3 - 2 * fx))[None, :]
    y1 = (y0 + 1) % ch
    x1 = (x0 + 1) % cw
    y0 %= ch
    x0 %= cw
    a = g[y0][:, x0]
    b = g[y0][:, x1]
    c = g[y1][:, x0]
    d = g[y1][:, x1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(h, w, cells, rng, octaves=5, gain=0.5, aspect=(1, 1)):
    """Tileable fractal noise normalised to 0..1. aspect stretches the lattice (y, x)."""
    total = np.zeros((h, w), F)
    amp = 1.0
    norm = 0.0
    c = cells
    for _ in range(octaves):
        ch = max(1, int(round(c * aspect[0])))
        cw = max(1, int(round(c * aspect[1])))
        total += tnoise(h, w, ch, cw, rng) * amp
        norm += amp
        amp *= gain
        c *= 2
    total /= norm
    lo, hi = np.percentile(total, 1), np.percentile(total, 99)
    return np.clip((total - lo) / (hi - lo + 1e-6), 0, 1)


def voronoi(h, w, n, rng, sx=1.0, sy=1.0):
    """Tileable Worley noise: (F1, F2, cell id). Distances in units of the tile
    width, the metric is scaled by (sx, sy) to stretch cells."""
    pts = rng.random((n, 2)).astype(F)
    yy = (np.arange(h, dtype=F) / h)[:, None]
    xx = (np.arange(w, dtype=F) / w)[None, :]
    f1 = np.full((h, w), 9.0, F)
    f2 = np.full((h, w), 9.0, F)
    ident = np.zeros((h, w), np.int32)
    for i, (px, py) in enumerate(pts):
        dx = np.abs(xx - px)
        dx = np.minimum(dx, 1 - dx) * sx
        dy = np.abs(yy - py)
        dy = np.minimum(dy, 1 - dy) * sy
        d = np.sqrt(dx * dx + dy * dy)
        closer = d < f1
        f2 = np.where(closer, f1, np.minimum(f2, d))
        ident = np.where(closer, i, ident)
        f1 = np.where(closer, d, f1)
    return f1, f2, ident


def relief(color, height, strength=1.6, ao=0.0):
    """Lights a height map from the upper left and multiplies it into colour."""
    dx = np.roll(height, 1, axis=1) - np.roll(height, -1, axis=1)
    dy = np.roll(height, 1, axis=0) - np.roll(height, -1, axis=0)
    shade = 1.0 + strength * (dx * 0.7 + dy * 0.7)
    shade *= 1.0 - ao * (1.0 - height)
    return np.clip(color * shade[..., None], 0, 1)


def blur(a, r):
    """Cheap separable box blur (wrapping), applied twice."""
    out = a.astype(F)
    for _ in range(2):
        for axis in (0, 1):
            acc = np.zeros_like(out)
            for k in range(-r, r + 1):
                acc += np.roll(out, k, axis=axis)
            out = acc / (2 * r + 1)
    return out


# ---------------------------------------------------------------- canvas drawing

class Canvas:
    """RGBA float canvas with anti-aliased 'over' compositing.
    wrap=True draws shapes crossing an edge on the other side too (tileable)."""

    def __init__(self, h, w, bg=None, wrap=False):
        self.h, self.w = h, w
        self.rgb = np.zeros((h, w, 3), F)
        self.a = np.zeros((h, w), F)
        self.height = np.zeros((h, w), F)
        self.wrap = wrap
        if bg is not None:
            self.rgb[:] = bg
            self.a[:] = 1.0

    def _blit(self, x0, y0, cov, col, hgt=None):
        """cov: coverage (bh, bw) placed at pixel (x0, y0); col: (bh, bw, 3) or (3,)."""
        bh, bw = cov.shape
        offsets = [(0, 0)]
        if self.wrap:
            offsets = [(ox, oy) for ox in (-self.w, 0, self.w) for oy in (-self.h, 0, self.h)]
        for ox, oy in offsets:
            xa, ya = x0 + ox, y0 + oy
            xs0, ys0 = max(xa, 0), max(ya, 0)
            xs1, ys1 = min(xa + bw, self.w), min(ya + bh, self.h)
            if xs0 >= xs1 or ys0 >= ys1:
                continue
            c = cov[ys0 - ya:ys1 - ya, xs0 - xa:xs1 - xa]
            col_part = col if np.ndim(col) == 1 else col[ys0 - ya:ys1 - ya, xs0 - xa:xs1 - xa]
            dst = self.rgb[ys0:ys1, xs0:xs1]
            self.rgb[ys0:ys1, xs0:xs1] = dst * (1 - c[..., None]) + np.asarray(col_part, F) * c[..., None]
            self.a[ys0:ys1, xs0:xs1] = self.a[ys0:ys1, xs0:xs1] * (1 - c) + c
            if hgt is not None:
                hp = hgt if np.ndim(hgt) == 0 else hgt[ys0 - ya:ys1 - ya, xs0 - xa:xs1 - xa]
                hd = self.height[ys0:ys1, xs0:xs1]
                self.height[ys0:ys1, xs0:xs1] = hd * (1 - c) + hp * c

    def _box(self, xs, ys, pad):
        x0 = int(math.floor(min(xs) - pad))
        y0 = int(math.floor(min(ys) - pad))
        x1 = int(math.ceil(max(xs) + pad)) + 1
        y1 = int(math.ceil(max(ys) + pad)) + 1
        gy, gx = np.mgrid[y0:y1, x0:x1].astype(F)
        return x0, y0, gx + 0.5, gy + 0.5

    def leaf(self, cx, cy, ang, length, width, col, rng, vein=0.35, tip=0.8, lobes=0, light=0.35,
             hgt=1.0, fold=0.25):
        """A leaf from its base (cx, cy) pointing along ang (radians, 0 = +x, screen y down)."""
        ca, sa = math.cos(ang), math.sin(ang)
        ex, ey = cx + ca * length, cy + sa * length
        x0, y0, gx, gy = self._box([cx, ex], [cy, ey], width + 2)
        dx, dy = gx - cx, gy - cy
        u = (dx * ca + dy * sa) / length
        v = (-dx * sa + dy * ca)
        uc = np.clip(u, 0, 1)
        prof = np.clip(np.sin(np.pi * uc), 0, 1) ** 0.75 * (1.0 - 0.35 * uc ** tip)
        if lobes:
            prof *= 0.82 + 0.18 * np.abs(np.sin(uc * np.pi * lobes))
        half = width * 0.5 * prof
        edge = half - np.abs(v)
        cov = np.clip(edge + 0.5, 0, 1) * ((u > 0) & (u < 1))
        if cov.max() <= 0:
            return
        rel = np.clip(np.abs(v) / (half + 1e-3), 0, 1)
        side = np.where(v * (-sa + ca) > 0, 1.0, 1.0 - fold)  # one half a bit darker (folded leaf)
        shade = (1.0 - light) + light * (1.0 - rel ** 2) + 0.12 * (1 - uc)
        shade = shade * side
        rib = 1.0 - vein * np.clip(1.0 - np.abs(v) / 1.2, 0, 1) * (uc < 0.92)
        colour = np.asarray(col, F)[None, None, :] * (shade * rib)[..., None]
        self._blit(x0, y0, cov.astype(F), np.clip(colour, 0, 1), hgt * (0.6 + 0.4 * (1 - rel)))

    def stroke(self, pts, r0, r1, col, hgt=0.5, col1=None):
        """Tapered polyline (capsules), radius r0 at start to r1 at the end."""
        n = len(pts)
        for i in range(n - 1):
            (ax, ay), (bx, by) = pts[i], pts[i + 1]
            t0, t1 = i / (n - 1), (i + 1) / (n - 1)
            ra, rb = r0 + (r1 - r0) * t0, r0 + (r1 - r0) * t1
            x0, y0, gx, gy = self._box([ax, bx], [ay, by], max(ra, rb) + 2)
            abx, aby = bx - ax, by - ay
            ll = abx * abx + aby * aby + 1e-6
            t = np.clip(((gx - ax) * abx + (gy - ay) * aby) / ll, 0, 1)
            px, py = ax + abx * t, ay + aby * t
            d = np.sqrt((gx - px) ** 2 + (gy - py) ** 2)
            r = ra + (rb - ra) * t
            cov = np.clip(r - d + 0.5, 0, 1)
            if col1 is None:
                c = col
            else:
                tt = (t0 + (t1 - t0) * t)[..., None]
                c = np.asarray(col, F) * (1 - tt) + np.asarray(col1, F) * tt
            rel = np.clip(d / (r + 1e-3), 0, 1)
            c = np.asarray(c, F) * (0.75 + 0.25 * (1 - rel ** 2))[..., None] if np.ndim(c) == 3 else \
                np.asarray(c, F)[None, None, :] * (0.75 + 0.25 * (1 - rel ** 2))[..., None]
            self._blit(x0, y0, cov.astype(F), c, hgt * (1 - rel ** 2))

    def disc(self, cx, cy, rx, ry, col, ang=0.0, hgt=1.0, soft=0.0):
        x0, y0, gx, gy = self._box([cx - rx - ry, cx + rx + ry], [cy - rx - ry, cy + rx + ry], 2)
        ca, sa = math.cos(ang), math.sin(ang)
        dx, dy = gx - cx, gy - cy
        u = (dx * ca + dy * sa) / rx
        v = (-dx * sa + dy * ca) / ry
        d = np.sqrt(u * u + v * v)
        px = min(rx, ry)
        cov = np.clip((1 - d) * px + 0.5, 0, 1)
        if soft:
            cov *= smooth(1.0, 1.0 - soft, d)
        shade = 0.72 + 0.28 * np.clip(1 - (u + 0.6) ** 2 * 0.25 - (v + 0.6) ** 2 * 0.25, 0, 1)
        c = np.asarray(col, F)[None, None, :] * shade[..., None]
        self._blit(x0, y0, cov.astype(F), c, hgt * np.sqrt(np.clip(1 - d * d, 0, 1)))

    def image(self):
        return np.dstack([self.rgb, self.a])


def bleed(img, passes=6):
    """Fills transparent pixels with nearby colours so mip-maps don't fringe dark."""
    rgb, a = img[..., :3].copy(), img[..., 3]
    mask = (a > 0.02).astype(F)
    filled = rgb * mask[..., None]
    weight = mask.copy()
    for r in (1, 2, 4, 8, 16, 32)[:passes]:
        bw = blur(weight, r)
        bc = blur(filled, r)
        fill = bc / np.maximum(bw, 1e-4)[..., None]
        empty = weight < 0.5
        filled = np.where(empty[..., None], fill * (bw > 1e-4)[..., None], filled)
        weight = np.where(empty, (bw > 1e-4).astype(F), weight)
    return np.dstack([np.where(mask[..., None] > 0, rgb, filled), a])


# ---------------------------------------------------------------- model textures

def bark_pine(rng, h=1024, w=512):
    """Scots-pine-like: reddish plates split by deep dark fissures."""
    f1, f2, ident = voronoi(h, w, 70, rng, sx=1.0, sy=0.5)
    edge = smooth(0.0, 0.035, f2 - f1)
    grain = fbm(h, w, 6, rng, octaves=5, aspect=(0.4, 2.0))
    fine = fbm(h, w, 32, rng, octaves=3)
    cell_tone = (ident * 0.6180339 % 1.0).astype(F)
    plate = lerp(rgb("#5e3b28"), rgb("#9a6a4a"), 0.35 + 0.4 * cell_tone)
    plate = lerp(plate, rgb("#7d7468"), smooth(0.55, 0.85, grain) * 0.45)  # grey flaking
    col = lerp(rgb("#1d130d"), plate, edge)
    col *= (0.85 + 0.3 * fine)[..., None]
    height = edge * (0.7 + 0.3 * cell_tone) * (0.85 + 0.15 * fine)
    return relief(col, height, 2.2, ao=0.3)


def bark_oak(rng, h=1024, w=512):
    """Grey-brown deciduous bark with long interlaced ridges."""
    ridges = fbm(h, w, 10, rng, octaves=4, aspect=(0.25, 1.6))
    r2 = np.abs(ridges - 0.5) * 2
    cracks = smooth(0.08, 0.3, r2)
    fine = fbm(h, w, 40, rng, octaves=3)
    lichen = smooth(0.66, 0.8, fbm(h, w, 5, rng, octaves=4))
    base = lerp(rgb("#4a4038"), rgb("#7c7266"), smooth(0.3, 0.9, fine))
    col = lerp(rgb("#17120e"), base, cracks)
    col = lerp(col, rgb("#8f9a72"), lichen * 0.55)
    height = cracks * (0.8 + 0.2 * fine)
    return relief(col, height, 2.0, ao=0.25)


def bark_birch(rng, h=1024, w=512):
    """White birch with dark lenticels and black fissure patches."""
    c = Canvas(h, w, bg=rgb("#d8d4c8"), wrap=True)
    tone = fbm(h, w, 6, rng, octaves=4, aspect=(0.3, 1.0))
    c.rgb *= (0.86 + 0.16 * tone)[..., None]
    for _ in range(420):  # horizontal lenticel dashes
        x, y = rng.random() * w, rng.random() * h
        ln = rng.uniform(10, 46)
        th = rng.uniform(1.0, 2.6)
        c.stroke([(x, y), (x + ln, y + rng.uniform(-1.5, 1.5))], th, th * 0.6,
                 rgb("#3a3430") * rng.uniform(0.7, 1.2), hgt=-0.3)
    for _ in range(26):  # black diamond patches
        x, y = rng.random() * w, rng.random() * h
        c.disc(x, y, rng.uniform(14, 40), rng.uniform(5, 14), rgb("#1d1a18"), hgt=-0.6, soft=0.4)
    img = c.image()
    height = 0.6 + 0.4 * tone - 0.5 * (c.rgb.mean(axis=2) < 0.4)
    return relief(img[..., :3], height.astype(F), 1.0)


def bark_dead(rng, h=1024, w=512):
    """Weathered silver-grey wood: long checks and grain."""
    f1, f2, _ = voronoi(h, w, 40, rng, sx=1.0, sy=0.18)
    checks = smooth(0.0, 0.02, f2 - f1)
    grain = fbm(h, w, 12, rng, octaves=4, aspect=(0.08, 2.5))
    col = lerp(rgb("#4e4943"), rgb("#9c968c"), grain * 0.8 + 0.1)
    col = lerp(rgb("#1c1916"), col, checks)
    height = checks * (0.7 + 0.3 * grain)
    return relief(col, height, 2.0)


def wood_end(rng, n=512):
    """Cut log face: growth rings, radial checks, dark bark rim."""
    yy, xx = np.mgrid[0:n, 0:n].astype(F)
    u, v = (xx / n - 0.5) * 2, (yy / n - 0.5) * 2
    wob = fbm(n, n, 4, rng, octaves=3) - 0.5
    r = np.sqrt(u * u + v * v) + wob * 0.06
    ang = np.arctan2(v, u)
    rings = 0.5 + 0.5 * np.sin(r * 60 + wob * 6)
    col = lerp(rgb("#8a6440"), rgb("#c9a27a"), rings * 0.7 + 0.15)
    col = lerp(col, rgb("#6b4c30"), smooth(0.2, 0.0, r) * 0.6)  # heartwood
    checks = np.zeros((n, n), F)
    for _ in range(7):
        a0 = rng.uniform(-math.pi, math.pi)
        da = np.abs(np.angle(np.exp(1j * (ang - a0))))
        checks = np.maximum(checks, smooth(0.035, 0.0, da) * smooth(0.15, 0.6, r) * rng.uniform(0.5, 1))
    col = lerp(col, rgb("#2a1c12"), checks * 0.85)
    col = lerp(col, rgb("#3a2a20"), smooth(0.84, 0.9, r))
    col = lerp(col, rgb("#22170f"), smooth(0.94, 0.99, r))
    return relief(col, (1 - checks) * 0.5 + rings * 0.1, 1.2)


def granite(rng, n=1024):
    """Grey granite with speckles, soft mottling, thin cracks and lichen."""
    big = fbm(n, n, 3, rng, octaves=5)
    mid = fbm(n, n, 12, rng, octaves=4)
    speck = tnoise(n, n, 256, 256, rng)
    speck2 = tnoise(n, n, 180, 180, rng)
    col = lerp(rgb("#5f6062"), rgb("#a3a29c"), big * 0.6 + mid * 0.4)
    col = lerp(col, rgb("#2b2c2e"), smooth(0.72, 0.85, speck) * 0.7)
    col = lerp(col, rgb("#d6d3ca"), smooth(0.78, 0.9, speck2) * 0.5)
    f1, f2, _ = voronoi(n, n, 14, rng)
    crack = smooth(0.006, 0.0, f2 - f1) * smooth(0.45, 0.6, mid)
    col = lerp(col, rgb("#1e1f20"), crack * 0.8)
    lichen = smooth(0.7, 0.78, fbm(n, n, 9, rng, octaves=4))
    col = lerp(col, rgb("#a8aa88"), lichen * 0.25)
    height = big * 0.5 + mid * 0.4 - crack * 0.6
    return relief(col, height, 2.0)


def detail(rng, n=512):
    """Neutral near-white noise: surface detail for mushrooms, stems, petals."""
    a = fbm(n, n, 8, rng, octaves=5)
    col = np.ones((n, n, 3), F) * (0.82 + 0.18 * a)[..., None]
    return relief(col, a, 0.8)


# ---------------------------------------------------------------- foliage atlas

CELL = 512
ATLAS_CELLS = 4
# name -> (column, row) in the 4x4 atlas. Cards point "up" the cell: the base
# (where the card attaches) is at the bottom centre, the tip at the top.
ATLAS = {
    "broadleaf": (0, 0), "broadleaf_round": (1, 0), "birch": (2, 0), "bushleaf": (3, 0),
    "spruce": (0, 1), "fir": (1, 1), "pine": (2, 1), "cedar": (3, 1),
    "fern": (0, 2), "fern_broad": (1, 2), "grass_tall": (2, 2), "grass_short": (3, 2),
    "twigs": (0, 3), "clover": (1, 3), "plant_leaves": (2, 3), "ivy": (3, 3),
}


def leaf_tone(rng, base="#c8dca0", var=0.28):
    c = rgb(base) * rng.uniform(1 - var, 1.0)
    c = c * np.array([rng.uniform(0.92, 1.06), 1.0, rng.uniform(0.9, 1.08)], F)
    return np.clip(c, 0, 1)


def branch_path(x0, y0, ang, length, bend, steps=6):
    pts = [(x0, y0)]
    a = ang
    seg = length / steps
    for _ in range(steps):
        a += bend / steps
        x0 += math.cos(a) * seg
        y0 += math.sin(a) * seg
        pts.append((x0, y0))
    return pts


def cell_broadleaf(rng, round_leaves=False):
    """A rounded clump of leaves filling the card, twigs showing from the base."""
    c = Canvas(CELL, CELL)
    up = -math.pi / 2
    stem = rgb("#4e4030")
    for k in range(6):  # twigs fanning from the base into the clump
        a = up + rng.uniform(-0.9, 0.9)
        pts = branch_path(256 + rng.uniform(-14, 14), 508, a, rng.uniform(200, 330), rng.uniform(-0.6, 0.6))
        c.stroke(pts, 6, 1.5, stem)
    n = 190 if round_leaves else 230
    centre = np.array([256.0, 236.0])
    spots = []
    for i in range(n * 3):
        p = centre + rng.normal(0, 1, 2) * np.array([118.0, 112.0])
        d = np.linalg.norm((p - centre) / np.array([215.0, 205.0]))
        if d < 1.0 and rng.random() < 1.15 - d * 0.6:
            spots.append((d, p))
        if len(spots) >= n:
            break
    spots.sort(key=lambda s: -s[0] + rng.normal(0, 0.25))  # outer leaves last, mostly
    for i, (d, p) in enumerate(spots):
        a = math.atan2(p[1] - 330.0, p[0] - 256.0) + rng.normal(0, 0.9)
        ln = rng.uniform(42, 70) if not round_leaves else rng.uniform(36, 58)
        wd = ln * (0.48 if not round_leaves else 0.72)
        depth = 0.45 + 0.55 * (i / len(spots)) ** 0.7
        c.leaf(float(p[0]), float(p[1]), a, ln, wd, leaf_tone(rng) * depth, rng, vein=0.3, light=0.4, fold=0.22)
    return c.image()


def cell_small_leaves(rng, birch=False):
    c = Canvas(CELL, CELL)
    up = -math.pi / 2
    twig = rgb("#4b3d30") if not birch else rgb("#3c332c")
    for k in range(7 if birch else 9):
        a = up + rng.uniform(-0.9, 0.9)
        bend = rng.uniform(0.3, 0.9) * (1 if a > up else -1) if birch else rng.uniform(-0.6, 0.6)
        pts = branch_path(256 + rng.uniform(-30, 30), 505, a, rng.uniform(230, 400), bend, steps=8)
        c.stroke(pts, 3.5, 1.0, twig)
        for j in range(1, len(pts)):
            for _ in range(5 if birch else 6):
                x, y = pts[j]
                x += rng.normal(0, 14)
                y += rng.normal(0, 14)
                a2 = rng.uniform(0, math.tau) if not birch else math.pi / 2 + rng.normal(0, 0.9)
                ln = rng.uniform(30, 48) if birch else rng.uniform(34, 54)
                depth = 0.6 + 0.4 * (k + rng.random()) / (7 if birch else 9)
                x, y = float(np.clip(x, 30, 482)), float(np.clip(y, 30, 490))
                c.leaf(x, y, a2, ln, ln * (0.62 if birch else 0.55), leaf_tone(rng, "#d4e4a4" if birch else "#c4d89c") * depth,
                       rng, vein=0.25, light=0.45, fold=0.2)
    return c.image()


def cell_conifer(rng, kind):
    """Spray of a conifer branch: main axis + side shoots + needles."""
    c = Canvas(CELL, CELL)
    stem = rgb("#5b4632")
    needle = {"spruce": "#9cc49a", "fir": "#a8cca0", "cedar": "#b4cc98"}[kind]
    base = (256, 506)
    axis = branch_path(base[0], base[1], -math.pi / 2 + rng.normal(0, 0.05), 470, rng.normal(0, 0.15), steps=10)
    c.stroke(axis, 5, 1.5, stem)
    shoots = []
    for j in range(1, len(axis) - 1):
        t = j / (len(axis) - 1)
        for side in (-1, 1):
            a = -math.pi / 2 + side * rng.uniform(0.8, 1.15) - side * 0.2 * t
            ln = (1 - t) ** 0.7 * rng.uniform(150, 210) if kind != "cedar" else (1 - t) ** 0.6 * 190
            pts = branch_path(axis[j][0], axis[j][1], a, ln, side * rng.uniform(0.1, 0.4) * (-1 if kind == "fir" else 1), 5)
            c.stroke(pts, 3, 1, stem)
            shoots.append(pts)
    shoots.append(axis)
    for pts in shoots:
        for j in range(len(pts) - 1):
            ax, ay = pts[j]
            bx, by = pts[j + 1]
            a = math.atan2(by - ay, bx - ax)
            for t in np.linspace(0, 1, 5 if kind != "cedar" else 3):
                x, y = ax + (bx - ax) * t, ay + (by - ay) * t
                if kind == "cedar":  # flat scale sprays
                    c.leaf(x, y, a + rng.normal(0, 0.3), rng.uniform(26, 38), rng.uniform(14, 18),
                           leaf_tone(rng, needle, 0.25), rng, vein=0.1, light=0.5, fold=0.1)
                    continue
                for side in (-1, 1):
                    na = a + side * rng.uniform(0.55, 1.0)
                    ln = rng.uniform(16, 26)
                    tone = leaf_tone(rng, needle, 0.35) * (0.55 + 0.45 * min(1.0, j / 3.0)) 
                    c.stroke([(x, y), (x + math.cos(na) * ln, y + math.sin(na) * ln)], 2.0, 0.8, tone, hgt=0.8)
    return c.image()


def cell_pine(rng):
    """Pine tuft: long needles fanning up from a short twig."""
    c = Canvas(CELL, CELL)
    for _ in range(6):
        bx, by = 256 + rng.normal(0, 40), 500 - rng.uniform(0, 160)
        c.stroke([(256, 508), (bx, by)], 5, 3, rgb("#6a4a32"))
        for _ in range(55):
            a = -math.pi / 2 + rng.normal(0, 0.75)
            ln = rng.uniform(120, 230)
            pts = branch_path(bx, by, a, ln, rng.normal(0, 0.25), 3)
            c.stroke(pts, 2.4, 0.8, leaf_tone(rng, "#a8c890", 0.35), hgt=0.8)
    return c.image()


def cell_fern(rng, broad=False):
    c = Canvas(CELL, CELL)
    axis = branch_path(256, 508, -math.pi / 2, 490, rng.uniform(-0.35, 0.35), steps=24)
    c.stroke(axis, 4, 1, rgb("#6f7a3a"))
    for j in range(2, len(axis) - 1):
        t = j / (len(axis) - 1)
        x, y = axis[j]
        ax, ay = axis[j + 1]
        a = math.atan2(ay - y, ax - x)
        ln = math.sin(math.pi * (0.15 + 0.85 * t)) ** 0.8 * (150 if broad else 120) + 10
        for side in (-1, 1):
            pa = a + side * (1.25 - 0.4 * t)
            # each pinna is a row of small lobes
            px, py = x, y
            steps = max(3, int(ln / 15))
            for s in range(steps):
                f = s / steps
                lx = px + math.cos(pa) * ln * f
                ly = py + math.sin(pa) * ln * f
                lw = (1 - f) * (34 if broad else 26) + 9
                c.leaf(lx, ly, pa + side * 0.9 + rng.normal(0, 0.1), lw, lw * 0.75,
                       leaf_tone(rng, "#c4dc98", 0.2), rng, vein=0.15, light=0.35, fold=0.25)
            c.stroke([(px, py), (px + math.cos(pa) * ln, py + math.sin(pa) * ln)], 1.6, 0.6, rgb("#7d8a44"))
    return c.image()


def cell_grass(rng, tall=True):
    c = Canvas(CELL, CELL)
    n = 90 if tall else 140
    for _ in range(n):
        x0 = 256 + rng.normal(0, 55 if tall else 80)
        a = -math.pi / 2 + rng.normal(0, 0.35)
        ln = rng.uniform(220, 480) if tall else rng.uniform(110, 260)
        bend = rng.normal(0, 0.55)
        pts = branch_path(x0, 510, a, ln, bend, 6)
        dry = rng.random() < 0.12
        tone = leaf_tone(rng, "#d8cc94" if dry else "#bcd890", 0.3)
        c.stroke(pts, rng.uniform(4, 7), 0.7, tone * 0.75, col1=tone, hgt=0.7)
    return c.image()


def cell_twigs(rng):
    c = Canvas(CELL, CELL)

    def grow(x, y, a, ln, r, depth):
        pts = branch_path(x, y, a, ln, rng.normal(0, 0.5), 4)
        c.stroke(pts, r, r * 0.6, rgb("#6e5a48") * rng.uniform(0.7, 1.1))
        if depth == 0:
            return
        for j in (2, 3, 4):
            if rng.random() < 0.75:
                grow(pts[j][0], pts[j][1], a + rng.choice([-1, 1]) * rng.uniform(0.35, 0.8), ln * 0.6, r * 0.6, depth - 1)

    for _ in range(3):
        grow(256 + rng.normal(0, 20), 508, -math.pi / 2 + rng.normal(0, 0.4), rng.uniform(220, 300), 7, 3)
    return c.image()


def cell_clover(rng):
    c = Canvas(CELL, CELL)
    for _ in range(26):
        x, y = rng.uniform(70, 440), rng.uniform(90, 470)
        c.stroke([(256 + rng.normal(0, 30), 510), (x, y)], 2, 1.2, rgb("#7a9a52"))
        base = rng.uniform(0, math.tau)
        tone = leaf_tone(rng, "#c0dc98", 0.25)
        for k in range(3):
            a = base + k * math.tau / 3
            c.leaf(x, y, a, rng.uniform(34, 44), 40, tone, rng, vein=0.2, light=0.4, tip=0.3)
    return c.image()


def cell_plant_leaves(rng):
    """Long lance leaves fanning from a rosette (dock, plantain, wild garlic)."""
    c = Canvas(CELL, CELL)
    for _ in range(14):
        a = -math.pi / 2 + rng.normal(0, 0.55)
        ln = rng.uniform(260, 460)
        c.leaf(256 + rng.normal(0, 8), 506, a, ln, ln * rng.uniform(0.2, 0.28), leaf_tone(rng, "#c8dc9c", 0.25),
               rng, vein=0.45, light=0.4, fold=0.3, tip=1.4)
    return c.image()


def cell_ivy(rng):
    c = Canvas(CELL, CELL)
    for _ in range(5):
        pts = branch_path(256 + rng.normal(0, 40), 508, -math.pi / 2 + rng.normal(0, 0.6), rng.uniform(300, 470),
                          rng.normal(0, 1.2), 12)
        c.stroke(pts, 2.4, 1.2, rgb("#5e5a3a"))
        for j in range(1, len(pts)):
            for side in (-1, 1):
                ax, ay = pts[j - 1]
                bx, by = pts[j]
                a = math.atan2(by - ay, bx - ax) + side * rng.uniform(0.9, 1.6)
                ln = rng.uniform(30, 48)
                c.leaf(bx, by, a, ln, ln * 0.95, leaf_tone(rng, "#a8c88c", 0.3), rng, vein=0.35, light=0.45,
                       lobes=2, tip=0.2)
    return c.image()


def foliage_atlas(rng):
    makers = {
        "broadleaf": lambda r: cell_broadleaf(r),
        "broadleaf_round": lambda r: cell_broadleaf(r, round_leaves=True),
        "birch": lambda r: cell_small_leaves(r, birch=True),
        "bushleaf": lambda r: cell_small_leaves(r),
        "spruce": lambda r: cell_conifer(r, "spruce"),
        "fir": lambda r: cell_conifer(r, "fir"),
        "pine": cell_pine,
        "cedar": lambda r: cell_conifer(r, "cedar"),
        "fern": cell_fern,
        "fern_broad": lambda r: cell_fern(r, broad=True),
        "grass_tall": cell_grass,
        "grass_short": lambda r: cell_grass(r, tall=False),
        "twigs": cell_twigs,
        "clover": cell_clover,
        "plant_leaves": cell_plant_leaves,
        "ivy": cell_ivy,
    }
    n = CELL * ATLAS_CELLS
    atlas = np.zeros((n, n, 4), F)
    for name, (cx, cy) in ATLAS.items():
        img = makers[name](np.random.default_rng(zlib.crc32(name.encode())))
        img = bleed(img)
        atlas[cy * CELL:(cy + 1) * CELL, cx * CELL:(cx + 1) * CELL] = img
        print("    atlas cell", name)
    return atlas


def atlas_uv(name, inset=4):
    """(u0, v0, u1, v1) of a cell in glTF/Blender UV space (v up)."""
    cx, cy = ATLAS[name]
    n = CELL * ATLAS_CELLS
    u0 = (cx * CELL + inset) / n
    u1 = ((cx + 1) * CELL - inset) / n
    v1 = 1.0 - (cy * CELL + inset) / n
    v0 = 1.0 - ((cy + 1) * CELL - inset) / n
    return u0, v0, u1, v1


# ---------------------------------------------------------------- ground textures

def scatter(c, count, fn, rng):
    for _ in range(count):
        fn(rng.random() * c.w, rng.random() * c.h)


def ground_grass(rng, n=1024, dry=False):
    soil = lerp(rgb("#3a3322"), rgb("#4d4a2c"), fbm(n, n, 8, rng, octaves=4))
    c = Canvas(n, n, bg=None, wrap=True)
    c.rgb[:] = soil
    c.a[:] = 1
    tone_field = fbm(n, n, 4, rng, octaves=4)
    base = "#9cb46a" if not dry else "#b8aa6a"
    low = "#56722e" if not dry else "#7e7038"

    def blade(x, y):
        t = tone_field[int(y) % n, int(x) % n]
        a = -math.pi / 2 + rng.normal(0, 0.55)
        ln = rng.uniform(14, 34)
        col = lerp(rgb(low), rgb(base), np.clip(t * 0.8 + rng.uniform(-0.2, 0.35), 0, 1))
        if rng.random() < (0.06 if not dry else 0.25):
            col = rgb("#bda874") * rng.uniform(0.8, 1.05)
        pts = branch_path(x, y, a, ln, rng.normal(0, 0.6), 3)
        c.stroke(pts, rng.uniform(1.4, 2.4), 0.5, np.asarray(col) * 0.62, col1=col, hgt=0.9)

    scatter(c, 26000, blade, rng)
    big = fbm(n, n, 3, rng, octaves=3)
    col = c.rgb * (0.82 + 0.3 * big)[..., None]
    return relief(col, c.height * 0.8 + big * 0.2, 1.4, ao=0.35)


def ground_forest_floor(rng, n=1024):
    """Needles, small leaves, twigs over dark soil."""
    c = Canvas(n, n, wrap=True)
    c.rgb[:] = lerp(rgb("#251b13"), rgb("#3b2c1e"), fbm(n, n, 10, rng, octaves=4))
    c.a[:] = 1
    browns = ["#6e5034", "#8a6a44", "#5a3e2a", "#9b7c52", "#4a3a2a", "#7d6a48"]

    def litter(x, y):
        r = rng.random()
        col = rgb(browns[rng.integers(len(browns))]) * rng.uniform(0.75, 1.1)
        if r < 0.45:  # needle
            a = rng.uniform(0, math.tau)
            ln = rng.uniform(14, 30)
            c.stroke([(x, y), (x + math.cos(a) * ln, y + math.sin(a) * ln)], 1.3, 0.8, col * 1.1, hgt=0.4)
        elif r < 0.92:  # leaf
            ln = rng.uniform(14, 30)
            c.leaf(x, y, rng.uniform(0, math.tau), ln, ln * rng.uniform(0.45, 0.7), col, rng, vein=0.3, light=0.3,
                   hgt=0.6)
        else:  # twig
            pts = branch_path(x, y, rng.uniform(0, math.tau), rng.uniform(30, 80), rng.normal(0, 0.6), 4)
            c.stroke(pts, 2.4, 1.2, rgb("#4a3826"), hgt=1.0)

    scatter(c, 16000, litter, rng)
    moss = smooth(0.58, 0.82, fbm(n, n, 6, rng, octaves=5))
    col = lerp(c.rgb, rgb("#4f6a2e") * (0.8 + 0.3 * fbm(n, n, 40, rng, 3))[..., None], moss * 0.55)
    return relief(col, c.height, 1.5, ao=0.4)


def ground_moss(rng, n=1024):
    clumps = fbm(n, n, 24, rng, octaves=4)
    fine = tnoise(n, n, 300, 300, rng)
    big = fbm(n, n, 4, rng, octaves=3)
    col = lerp(rgb("#22321a"), rgb("#5a7a30"), clumps * 0.8 + fine * 0.2)
    col = lerp(col, rgb("#8a9c46"), smooth(0.8, 0.97, clumps) * 0.45)
    col = col * (0.8 + 0.35 * big)[..., None]
    return relief(col, clumps * 0.7 + fine * 0.3, 2.0, ao=0.4)


def ground_dirt(rng, n=1024, mud=False):
    c = Canvas(n, n, wrap=True)
    soil = fbm(n, n, 6, rng, octaves=5)
    fine = fbm(n, n, 60, rng, octaves=2)
    if mud:
        c.rgb[:] = lerp(rgb("#2a2018"), rgb("#4a3a2a"), soil * 0.7 + fine * 0.3)
    else:
        c.rgb[:] = lerp(rgb("#5a4430"), rgb("#8f7050"), soil * 0.7 + fine * 0.3)
    c.a[:] = 1
    c.height[:] = soil * 0.4 + fine * 0.2

    def pebble(x, y):
        r = rng.uniform(1.5, 6) if rng.random() < 0.9 else rng.uniform(6, 12)
        g = rng.uniform(0.32, 0.55)
        col = np.array([g, g * 0.92, g * 0.82], F) if not mud else np.array([g * 0.6, g * 0.55, g * 0.48], F)
        c.disc(x, y, r * rng.uniform(1.0, 1.5), r, col, ang=rng.uniform(0, math.pi), hgt=1.0)

    scatter(c, 420 if not mud else 120, pebble, rng)
    grit = tnoise(n, n, 400, 400, rng)
    c.rgb *= (0.88 + 0.2 * grit)[..., None]
    if mud:
        wet = smooth(0.55, 0.7, fbm(n, n, 5, rng, octaves=4))
        c.rgb = lerp(c.rgb, rgb("#17120e"), wet * 0.6)
    return relief(c.rgb, c.height, 1.8, ao=0.3)


def ground_gravel(rng, n=1024):
    """Loose rounded stones of mixed size sunk in dark soil (not a paving)."""
    soil = lerp(rgb("#2b251d"), rgb("#4a4033"), fbm(n, n, 8, rng)[..., None])
    col = soil.copy()
    h = np.zeros((n, n), F)
    for count, size in ((260, 0.042), (900, 0.022), (2600, 0.011)):
        f1, f2, ident = voronoi(n, n, count, rng)
        u = (ident * 0.754877 % 1.0).astype(F)
        v = (ident * 0.569840 % 1.0).astype(F)
        rad = size * (0.45 + 0.55 * u)
        keep = v < 0.55
        d = np.clip(1 - f1 / rad, 0, 1)
        mask = (smooth(0.0, 0.18, d) * keep)
        dome = np.sqrt(d) * keep
        tone = lerp(rgb("#55524b"), rgb("#8d897e"), (u * 0.7 + v * 0.3)[..., None])
        col = lerp(col, tone, mask[..., None])
        h = np.maximum(h, dome * (0.5 + size * 12))
    col *= (0.85 + 0.3 * fbm(n, n, 24, rng))[..., None]
    return relief(col, h, 2.0, ao=0.35)


# ---------------------------------------------------------------- output

def to_image_array(rgb_or_rgba):
    a = np.asarray(rgb_or_rgba, F)
    if a.shape[2] == 3:
        a = np.dstack([a, np.ones(a.shape[:2], F)])
    return np.clip(a, 0, 1)


def generate(save, model_dir, ground_dir):
    """save(path, rgba_array) writes a PNG. Returns the model texture paths."""
    os.makedirs(model_dir, exist_ok=True)
    os.makedirs(ground_dir, exist_ok=True)
    seed = lambda s: np.random.default_rng(zlib.crc32(("wildwood-" + s).encode()))
    model = {
        "bark_pine": lambda: bark_pine(seed("bark_pine")),
        "bark_oak": lambda: bark_oak(seed("bark_oak")),
        "bark_birch": lambda: bark_birch(seed("bark_birch")),
        "bark_dead": lambda: bark_dead(seed("bark_dead")),
        "wood_end": lambda: wood_end(seed("wood_end")),
        "granite": lambda: granite(seed("granite")),
        "detail": lambda: detail(seed("detail")),
        "foliage": lambda: foliage_atlas(seed("foliage")),
    }
    ground = {
        "grass": lambda: ground_grass(seed("g_grass")),
        "grass_dry": lambda: ground_grass(seed("g_grass_dry"), dry=True),
        "forest_floor": lambda: ground_forest_floor(seed("g_floor")),
        "moss": lambda: ground_moss(seed("g_moss")),
        "dirt": lambda: ground_dirt(seed("g_dirt")),
        "mud": lambda: ground_dirt(seed("g_mud"), mud=True),
        "gravel": lambda: ground_gravel(seed("g_gravel")),
    }
    paths = {}
    for name, fn in model.items():
        print("  texture", name)
        path = os.path.join(model_dir, name + ".png")
        save(path, to_image_array(fn()))
        paths[name] = path
    for name, fn in ground.items():
        print("  ground", name)
        save(os.path.join(ground_dir, name + ".png"), to_image_array(fn()))
    return paths

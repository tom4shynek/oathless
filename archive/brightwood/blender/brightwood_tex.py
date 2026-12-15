"""Textures for the Brightwood kit: a sunny, painterly, saturated forest
(stylised-realistic, like a modern fantasy survival game; original art).

Reuses the drawing helpers of wildwood_tex (Canvas, noise, relief) and the same
foliage atlas layout, so Wildwood's generators place cards the same way. What
changes is the look:
* leaves are bigger and simpler, flat-painted with a strong light-to-shade
  gradient (top bright, underside cool) instead of veined photo leaves;
* bark is smooth and painted (long soft strokes) instead of deep fissures;
* stone is light and chiselled: broad flat planes, soft value steps, chips;
* ground is bright and clean: lush green grass, warm tan dirt, pale paving;
* new textures for built things: planks, thatch, cut stone blocks.
"""

import math
import os
import zlib

import numpy as np

import wildwood_tex as B
from wildwood_tex import (F, rgb, smooth, lerp, tnoise, fbm, voronoi, relief, blur, Canvas, bleed,
                          branch_path, scatter, to_image_array, CELL, ATLAS_CELLS, ATLAS, atlas_uv)

__all__ = ["generate", "atlas_uv", "ATLAS"]


def strokes(h, w, rng, n, length, width, angle, jitter, tone_lo, tone_hi):
    """Soft painted brush strokes (tileable) -> value map 0..1."""
    c = Canvas(h, w, wrap=True)
    c.rgb[:] = 0.5
    c.a[:] = 1
    for _ in range(n):
        x, y = rng.random() * w, rng.random() * h
        a = angle + rng.normal(0, jitter)
        ln = length * rng.uniform(0.6, 1.4)
        pts = branch_path(x, y, a, ln, rng.normal(0, 0.3), 4)
        v = rng.uniform(tone_lo, tone_hi)
        c.stroke(pts, width * rng.uniform(0.6, 1.3), width * 0.4, np.array([v, v, v], F), hgt=v)
    return blur(c.rgb[..., 0], 2)


# ---------------------------------------------------------------- bark / wood / stone

def bark_smooth(rng, h=1024, w=512):
    """Smooth grey-olive bark (the big broadleaf trees): long soft vertical strokes,
    faint horizontal rings, lighter streaks."""
    s = strokes(h, w, rng, 900, 160, 10, -math.pi / 2, 0.12, 0.25, 0.85)
    big = fbm(h, w, 4, rng, octaves=3, aspect=(0.4, 1.0))
    rings = smooth(0.82, 0.92, fbm(h, w, 6, rng, octaves=3, aspect=(3.0, 0.3)))
    col = lerp(rgb("#6c6a5c"), rgb("#b4ae98"), s * 0.6 + big * 0.4)
    col = lerp(col, rgb("#4a4a3e"), rings * 0.35)
    col = lerp(col, rgb("#8a9a5a"), smooth(0.7, 0.9, fbm(h, w, 5, rng, octaves=4)) * 0.3)
    return relief(col, s * 0.6 + big * 0.2 - rings * 0.2, 1.0, ao=0.15)


def bark_plates(rng, h=1024, w=512):
    """Warm pine bark: big soft plates, painted, gentle dark seams."""
    f1, f2, ident = voronoi(h, w, 40, rng, sx=1.0, sy=0.45)
    edge = smooth(0.0, 0.05, f2 - f1)
    tone = (ident * 0.6180339 % 1.0).astype(F)
    s = strokes(h, w, rng, 500, 90, 8, -math.pi / 2, 0.2, 0.3, 0.8)
    plate = lerp(rgb("#8a5232"), rgb("#c98a58"), 0.3 + 0.5 * tone)
    plate = plate * (0.85 + 0.3 * s)[..., None]
    col = lerp(rgb("#3e2416"), plate, edge)
    return relief(col, edge * (0.7 + 0.3 * tone), 1.4, ao=0.2)


def bark_birch(rng, h=1024, w=512):
    c = Canvas(h, w, bg=rgb("#ece6d6"), wrap=True)
    tone = fbm(h, w, 5, rng, octaves=3, aspect=(0.3, 1.0))
    c.rgb *= (0.9 + 0.12 * tone)[..., None]
    for _ in range(160):
        x, y = rng.random() * w, rng.random() * h
        ln = rng.uniform(18, 60)
        th = rng.uniform(2.0, 4.5)
        c.stroke([(x, y), (x + ln, y + rng.uniform(-2, 2))], th, th * 0.5, rgb("#4a423a") * rng.uniform(0.8, 1.1), hgt=-0.3)
    for _ in range(14):
        x, y = rng.random() * w, rng.random() * h
        c.disc(x, y, rng.uniform(20, 46), rng.uniform(7, 16), rgb("#36302a"), hgt=-0.5, soft=0.3)
    height = 0.6 + 0.4 * tone - 0.5 * (c.rgb.mean(axis=2) < 0.4)
    return relief(c.rgb, height.astype(F), 0.8)


def bark_dead(rng, h=1024, w=512):
    s = strokes(h, w, rng, 700, 220, 7, -math.pi / 2, 0.06, 0.2, 0.9)
    f1, f2, _ = voronoi(h, w, 26, rng, sx=1.0, sy=0.15)
    checks = smooth(0.0, 0.025, f2 - f1)
    col = lerp(rgb("#7a7064"), rgb("#d6cebe"), s)
    col = lerp(rgb("#3a3028"), col, checks)
    return relief(col, checks * 0.6 + s * 0.4, 1.4)


def wood_end(rng, n=512):
    yy, xx = np.mgrid[0:n, 0:n].astype(F)
    u, v = (xx / n - 0.5) * 2, (yy / n - 0.5) * 2
    wob = fbm(n, n, 3, rng, octaves=3) - 0.5
    r = np.sqrt(u * u + v * v) + wob * 0.05
    rings = 0.5 + 0.5 * np.sin(r * 34 + wob * 4)
    col = lerp(rgb("#d49e62"), rgb("#f2cf98"), rings * 0.6 + 0.3)
    col = lerp(col, rgb("#b07a46"), smooth(0.25, 0.0, r) * 0.5)
    col = lerp(col, rgb("#7a4a2a"), smooth(0.83, 0.88, r))
    col = lerp(col, rgb("#4e3020"), smooth(0.93, 0.98, r))
    return relief(col, rings * 0.2 + 0.5, 0.8)


def stone(rng, n=1024):
    """Light chiselled stone: broad planes in soft value steps, chips, few cracks."""
    f1, f2, ident = voronoi(n, n, 26, rng)
    plane = (ident * 0.754877 % 1.0).astype(F)
    edge = smooth(0.0, 0.03, f2 - f1)
    big = fbm(n, n, 3, rng, octaves=4)
    chisel = strokes(n, n, rng, 1400, 40, 6, rng.uniform(0, math.pi), 1.2, 0.3, 0.8)
    col = lerp(rgb("#8f8c84"), rgb("#d6d2c6"), plane * 0.45 + big * 0.35 + chisel * 0.2)
    col = lerp(col, rgb("#f2eee2"), (1 - edge) * 0.25)  # worn bright edges between planes
    crack = smooth(0.004, 0.0, f2 - f1) * smooth(0.55, 0.7, big)
    col = lerp(col, rgb("#4a4844"), crack * 0.7)
    lichen = smooth(0.74, 0.82, fbm(n, n, 8, rng, octaves=4))
    col = lerp(col, rgb("#c4c890"), lichen * 0.3)
    return relief(col, plane * 0.4 + big * 0.3 + chisel * 0.2 + edge * 0.1, 1.6)


def planks(rng, h=512, w=1024):
    """Horizontal boards: warm brown, painted grain, dark gaps, worn lighter edges."""
    rows = 5
    y = np.arange(h, dtype=F)[:, None] / h * rows
    board = np.floor(y).astype(int) * np.ones((1, w), int)
    fy = y - np.floor(y)
    gap = smooth(0.0, 0.05, fy) * smooth(1.0, 0.95, fy)
    tone = ((board * 0.6180339) % 1.0).astype(F)
    grain = fbm(h, w, 8, rng, octaves=4, aspect=(0.15, 3.0))
    knots = smooth(0.86, 0.95, fbm(h, w, 10, rng, octaves=3))
    col = lerp(rgb("#7a4e2e"), rgb("#c08a58"), 0.25 + 0.45 * tone + 0.3 * grain)
    col = lerp(col, rgb("#4a2c18"), knots * 0.6)
    col = lerp(col, rgb("#e0b07a"), (1 - smooth(0.0, 0.14, fy)) * 0.35 * gap)
    col = lerp(rgb("#24160c"), col, gap)
    return relief(col, gap * (0.8 + 0.2 * grain), 1.4, ao=0.2)


def thatch(rng, h=1024, w=1024):
    """Straw thatch: dense downward strands in rows, sun-bleached tips."""
    c = Canvas(h, w, wrap=True)
    c.rgb[:] = rgb("#6a5228")
    c.a[:] = 1
    for _ in range(9000):
        x, y = rng.random() * w, rng.random() * h
        ln = rng.uniform(40, 110)
        t = rng.random()
        col = lerp(rgb("#a8823e"), rgb("#e8c878"), t)
        pts = branch_path(x, y, math.pi / 2 + rng.normal(0, 0.12), ln, rng.normal(0, 0.15), 3)
        c.stroke(pts, rng.uniform(1.6, 3.0), 1.0, np.asarray(col) * 0.75, col1=col, hgt=0.6 + 0.4 * t)
    rows = 0.5 + 0.5 * np.cos(np.arange(h, dtype=F)[:, None] / h * 8 * math.tau) * np.ones((1, w), F)
    col = c.rgb * (0.8 + 0.25 * rows)[..., None]
    return relief(col, c.height * 0.8 + rows * 0.2, 1.4, ao=0.3)


def stone_blocks(rng, h=1024, w=1024):
    """Cut stone blocks in courses, bevelled chipped edges, mortar with moss."""
    courses = 6
    col = np.zeros((h, w, 3), F)
    hgt = np.zeros((h, w), F)
    yy = np.arange(h, dtype=F)[:, None] / h * courses * np.ones((1, w), F)
    xx = np.arange(w, dtype=F)[None, :] / w * np.ones((h, 1), F)
    row = np.floor(yy).astype(int)
    fy = yy - row
    offs = (row * 0.37) % 1.0
    nb = 4
    bx = (xx * nb + offs * nb)
    bi = np.floor(bx).astype(int)
    fx = bx - bi
    wob = (fbm(h, w, 12, rng, octaves=3) - 0.5) * 0.06
    ex = np.minimum(fx, 1 - fx) + wob
    ey = np.minimum(fy, 1 - fy) * (nb / courses) * 1.0 + wob
    e = np.minimum(ex, ey)
    block = smooth(0.015, 0.05, e)
    bevel = smooth(0.015, 0.11, e)
    ident = (row * 31 + bi * 17) % 97
    tone = ((ident * 0.6180339) % 1.0).astype(F)
    chisel = strokes(h, w, rng, 1600, 30, 5, 0.6, 1.0, 0.3, 0.8)
    stone_c = lerp(rgb("#8c8a82"), rgb("#cfcbbe"), tone * 0.55 + chisel * 0.25 + fbm(h, w, 6, rng) * 0.2)
    stone_c = lerp(stone_c, rgb("#ece8dc"), (1 - bevel) * block * 0.3)
    mortar = lerp(rgb("#4a4a3c"), rgb("#5f7a32"), smooth(0.5, 0.8, fbm(h, w, 14, rng)) * 0.8)
    col = lerp(mortar, stone_c, block)
    hgt = block * (0.6 + 0.4 * bevel)
    return relief(col, hgt, 1.8, ao=0.3)


def detail(rng, n=512):
    return B.detail(rng, n)


# ---------------------------------------------------------------- foliage atlas

def leaf_tone(rng, base="#e4f0b0", var=0.12):
    c = rgb(base) * rng.uniform(1 - var, 1.0)
    return np.clip(c * np.array([rng.uniform(0.96, 1.04), 1.0, rng.uniform(0.92, 1.04)], F), 0, 1)


def painted_leaf(c, x, y, a, ln, wd, col, rng):
    c.leaf(x, y, a, ln, wd, col, rng, vein=0.08, light=0.22, fold=0.12, tip=0.9)


def cell_puff(rng, round_leaves=False):
    """A puffy clump of big, simple leaves; strong top-light, cool shaded underside."""
    c = Canvas(CELL, CELL)
    up = -math.pi / 2
    for k in range(4):
        a = up + rng.uniform(-0.7, 0.7)
        c.stroke(branch_path(256 + rng.uniform(-10, 10), 508, a, rng.uniform(160, 260), rng.uniform(-0.4, 0.4)),
                 7, 2, rgb("#5a4a36"))
    centre = np.array([256.0, 240.0])
    n = 150 if round_leaves else 170
    spots = []
    while len(spots) < n:
        p = centre + rng.normal(0, 1, 2) * np.array([120.0, 112.0])
        d = np.linalg.norm((p - centre) / np.array([210.0, 200.0]))
        if d < 1.0:
            spots.append((d, p))
    spots.sort(key=lambda s: -s[0] + rng.normal(0, 0.2))
    for i, (d, p) in enumerate(spots):
        vert = (p[1] - centre[1]) / 200.0  # -1 top .. 1 bottom
        light = np.clip(0.95 - vert * 0.55 - d * 0.15, 0.35, 1.05)
        tint = lerp(rgb("#a4c8a0"), rgb("#fff8c8"), np.clip(0.5 - vert * 0.7, 0, 1))  # cool under, warm top
        a = math.atan2(p[1] - 340.0, p[0] - 256.0) + rng.normal(0, 0.7)
        ln = rng.uniform(52, 84) if not round_leaves else rng.uniform(46, 70)
        wd = ln * (0.55 if not round_leaves else 0.78)
        painted_leaf(c, float(p[0]), float(p[1]), a, ln, wd, np.clip(leaf_tone(rng) * tint * light, 0, 1), rng)
    return c.image()


def cell_small(rng, birch=False):
    c = Canvas(CELL, CELL)
    up = -math.pi / 2
    for k in range(7):
        a = up + rng.uniform(-0.9, 0.9)
        bend = rng.uniform(0.3, 0.8) * (1 if a > up else -1) if birch else rng.uniform(-0.5, 0.5)
        pts = branch_path(256 + rng.uniform(-30, 30), 505, a, rng.uniform(230, 380), bend, steps=8)
        c.stroke(pts, 4, 1.2, rgb("#5a4a36"))
        for j in range(1, len(pts)):
            for _ in range(4):
                x = float(np.clip(pts[j][0] + rng.normal(0, 14), 30, 482))
                y = float(np.clip(pts[j][1] + rng.normal(0, 14), 30, 490))
                vert = (y - 256) / 256
                light = np.clip(0.95 - vert * 0.4, 0.4, 1.05)
                a2 = rng.uniform(0, math.tau) if not birch else math.pi / 2 + rng.normal(0, 0.8)
                ln = rng.uniform(36, 56)
                painted_leaf(c, x, y, a2, ln, ln * (0.66 if birch else 0.58),
                             np.clip(leaf_tone(rng, "#f0f6c0" if birch else "#e4f0b0") * light, 0, 1), rng)
    return c.image()


def cell_grass(rng, tall=True):
    """Lush stylised grass tuft: thick tapered blades, dark base, light tips."""
    c = Canvas(CELL, CELL)
    n = 70 if tall else 55
    for k in range(n):
        x = 256 + rng.normal(0, 70 if tall else 90)
        a = -math.pi / 2 + rng.normal(0, 0.32 if tall else 0.45)
        ln = rng.uniform(260, 470) if tall else rng.uniform(140, 260)
        pts = branch_path(x, 508, a, ln, rng.normal(0, 0.5), 6)
        top = leaf_tone(rng, "#f4fac8", 0.1)
        c.stroke(pts, rng.uniform(7, 11), 0.6, top * 0.45, col1=top, hgt=1.0)
    return c.image()


def cell_broad_plant(rng):
    """Big chunky leaves fanning from the ground (dock / hosta-like)."""
    c = Canvas(CELL, CELL)
    for k in range(9):
        a = -math.pi / 2 + rng.uniform(-1.1, 1.1)
        ln = rng.uniform(220, 300)
        x = 256 + rng.normal(0, 18)
        light = 0.75 + 0.3 * rng.random()
        c.leaf(x, 500, a, ln, ln * 0.5, np.clip(leaf_tone(rng, "#e8f4b8") * light, 0, 1), rng, vein=0.3, light=0.3,
               fold=0.2)
    return c.image()


def pale(img, k=2.1):
    """Lift a dark natural cell to a pale one, so the vertex tint sets the colour."""
    out = img.copy()
    lum = out[..., :3].mean(axis=2, keepdims=True)
    out[..., :3] = np.clip(0.55 * out[..., :3] * k + 0.45 * lum * k + 0.04, 0, 1)
    return out


def foliage_atlas(rng):
    makers = {
        "broadleaf": lambda r: cell_puff(r),
        "broadleaf_round": lambda r: cell_puff(r, round_leaves=True),
        "birch": lambda r: cell_small(r, birch=True),
        "bushleaf": lambda r: cell_small(r),
        "spruce": lambda r: pale(B.cell_conifer(r, "spruce")),
        "fir": lambda r: pale(B.cell_conifer(r, "fir")),
        "pine": lambda r: pale(B.cell_pine(r), 1.7),
        "cedar": lambda r: pale(B.cell_conifer(r, "cedar")),
        "fern": lambda r: pale(B.cell_fern(r), 1.5),
        "fern_broad": lambda r: pale(B.cell_fern(r, broad=True), 1.5),
        "grass_tall": lambda r: cell_grass(r),
        "grass_short": lambda r: cell_grass(r, tall=False),
        "twigs": B.cell_twigs,
        "clover": B.cell_clover,
        "plant_leaves": cell_broad_plant,
        "ivy": B.cell_ivy,
    }
    n = CELL * ATLAS_CELLS
    atlas = np.zeros((n, n, 4), F)
    for name, (cx, cy) in ATLAS.items():
        img = makers[name](np.random.default_rng(zlib.crc32(("bright-" + name).encode())))
        atlas[cy * CELL:(cy + 1) * CELL, cx * CELL:(cx + 1) * CELL] = bleed(img)
        print("    atlas cell", name)
    return atlas


# ---------------------------------------------------------------- ground

def ground_grass(rng, n=1024, dry=False):
    """Bright painterly lawn: big soft colour patches + short thick strokes."""
    big = fbm(n, n, 3, rng, octaves=3)
    mid = fbm(n, n, 10, rng, octaves=3)
    if not dry:
        lo, mid_c, hi = rgb("#3f7a22"), rgb("#6eae34"), rgb("#b4d65c")
    else:
        lo, mid_c, hi = rgb("#8a7430"), rgb("#c0a24a"), rgb("#e6cc78")
    base = lerp(lo, mid_c, smooth(0.1, 0.7, big))
    base = lerp(base, hi, smooth(0.6, 0.95, big * 0.6 + mid * 0.4) * 0.6)
    c = Canvas(n, n, wrap=True)
    c.rgb[:] = base
    c.a[:] = 1

    def blade(x, y):
        t = big[int(y) % n, int(x) % n]
        a = -math.pi / 2 + rng.normal(0, 0.5)
        col = lerp(mid_c, hi, np.clip(t * 0.9 + rng.uniform(-0.25, 0.3), 0, 1))
        pts = branch_path(x, y, a, rng.uniform(10, 24), rng.normal(0, 0.4), 3)
        c.stroke(pts, rng.uniform(2.2, 3.4), 0.8, np.asarray(col) * 0.7, col1=col, hgt=0.9)

    scatter(c, 14000, blade, rng)
    return relief(c.rgb, c.height * 0.6 + big * 0.4, 1.0, ao=0.2)


def ground_forest_floor(rng, n=1024):
    """Shaded floor: green-brown with soft leaf shapes and moss."""
    c = Canvas(n, n, wrap=True)
    c.rgb[:] = lerp(rgb("#3e4a22"), rgb("#5e6a30"), fbm(n, n, 6, rng, octaves=4))
    c.a[:] = 1
    cols = ["#8a7040", "#a88a4e", "#6e7a36", "#5a6a2c", "#b0944e"]

    def litter(x, y):
        ln = rng.uniform(16, 32)
        c.leaf(x, y, rng.uniform(0, math.tau), ln, ln * 0.6, rgb(cols[rng.integers(len(cols))]) * rng.uniform(0.85, 1.1),
               rng, vein=0.1, light=0.25, hgt=0.6)

    scatter(c, 7000, litter, rng)
    moss = smooth(0.55, 0.8, fbm(n, n, 5, rng, octaves=4))
    col = lerp(c.rgb, rgb("#5e8e2c"), moss * 0.6)
    return relief(col, c.height, 1.2, ao=0.3)


def ground_moss(rng, n=1024):
    clumps = fbm(n, n, 20, rng, octaves=4)
    big = fbm(n, n, 4, rng, octaves=3)
    col = lerp(rgb("#3e6e20"), rgb("#7cb03a"), clumps)
    col = lerp(col, rgb("#b6d460"), smooth(0.78, 0.95, clumps) * 0.5)
    col = col * (0.85 + 0.25 * big)[..., None]
    return relief(col, clumps, 1.6, ao=0.3)


def ground_dirt(rng, n=1024, mud=False):
    """Warm packed earth, smooth and clean, a few pale pebbles."""
    c = Canvas(n, n, wrap=True)
    soil = fbm(n, n, 5, rng, octaves=4)
    fine = fbm(n, n, 40, rng, octaves=2)
    if mud:
        c.rgb[:] = lerp(rgb("#4a3424"), rgb("#7a5a3c"), soil * 0.7 + fine * 0.3)
    else:
        c.rgb[:] = lerp(rgb("#a27850"), rgb("#d2aa78"), soil * 0.7 + fine * 0.3)
    c.a[:] = 1
    c.height[:] = soil * 0.4 + fine * 0.2

    def pebble(x, y):
        r = rng.uniform(2, 6)
        g = rng.uniform(0.62, 0.82)
        col = np.array([g, g * 0.96, g * 0.9], F) * (0.7 if mud else 1.0)
        c.disc(x, y, r * rng.uniform(1.0, 1.4), r, col, ang=rng.uniform(0, math.pi), hgt=1.0)

    scatter(c, 220 if not mud else 60, pebble, rng)
    if mud:
        wet = smooth(0.55, 0.7, fbm(n, n, 5, rng, octaves=4))
        c.rgb = lerp(c.rgb, rgb("#2e2216"), wet * 0.5)
    return relief(c.rgb, c.height, 1.4, ao=0.2)


def ground_paving(rng, n=1024):
    """Pale flat path stones (flagstones) set in tan earth with grass in the joints."""
    soil = lerp(rgb("#9a7a52"), rgb("#c2a070"), fbm(n, n, 6, rng)[..., None])
    f1, f2, ident = voronoi(n, n, 70, rng)
    keep = ((ident * 0.569840) % 1.0) < 0.75
    edge = f2 - f1
    rnd = smooth(0.07, 0.05, f1)  # round the cell corners off: flagstones, not shards
    stone_m = smooth(0.014, 0.03, edge) * rnd * keep
    bevel = smooth(0.014, 0.07, edge) * smooth(0.07, 0.04, f1)
    tone = ((ident * 0.754877) % 1.0).astype(F)
    stone_c = lerp(rgb("#a8a49a"), rgb("#e2ddce"), tone * 0.6 + fbm(n, n, 20, rng, octaves=3) * 0.4)
    stone_c = stone_c * (0.85 + 0.15 * bevel)[..., None]
    grass = smooth(0.5, 0.7, fbm(n, n, 8, rng)) * (1 - stone_m)
    col = lerp(soil, stone_c, stone_m[..., None])
    col = lerp(col, rgb("#6ea632"), grass[..., None] * 0.6)
    return relief(col, stone_m * (0.5 + 0.5 * bevel), 1.8, ao=0.3)


def ground_gravel(rng, n=1024):
    """Pale rounded pebbles on warm earth (scree, campfire, plateau debris)."""
    c = Canvas(n, n, wrap=True)
    c.rgb[:] = lerp(rgb("#8a6e4c"), rgb("#b4946a"), fbm(n, n, 6, rng, octaves=3))
    c.a[:] = 1

    def pebble(x, y):
        r = rng.uniform(5, 15)
        g = rng.uniform(0.6, 0.9)
        col = np.array([g, g * 0.97, g * 0.9], F)
        c.disc(x, y, r * rng.uniform(1.0, 1.5), r, col, ang=rng.uniform(0, math.pi), hgt=1.0, soft=0.35)

    scatter(c, 2600, pebble, rng)
    return relief(c.rgb, c.height, 2.0, ao=0.35)


# ---------------------------------------------------------------- output

def generate(save, model_dir, ground_dir):
    os.makedirs(model_dir, exist_ok=True)
    os.makedirs(ground_dir, exist_ok=True)
    seed = lambda s: np.random.default_rng(zlib.crc32(("brightwood-" + s).encode()))
    model = {
        "bark_pine": lambda: bark_plates(seed("bark_pine")),
        "bark_oak": lambda: bark_smooth(seed("bark_oak")),
        "bark_birch": lambda: bark_birch(seed("bark_birch")),
        "bark_dead": lambda: bark_dead(seed("bark_dead")),
        "wood_end": lambda: wood_end(seed("wood_end")),
        "granite": lambda: stone(seed("granite")),
        "detail": lambda: detail(seed("detail")),
        "planks": lambda: planks(seed("planks")),
        "thatch": lambda: thatch(seed("thatch")),
        "stone_block": lambda: stone_blocks(seed("stone_block")),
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
        "paving": lambda: ground_paving(seed("g_paving")),
    }
    for name, fn in model.items():
        print("  texture", name)
        save(os.path.join(model_dir, name + ".png"), to_image_array(fn()))
    for name, fn in ground.items():
        print("  ground", name)
        save(os.path.join(ground_dir, name + ".png"), to_image_array(fn()))

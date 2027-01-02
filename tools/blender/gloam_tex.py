"""Textures of the Gloamfields, the foggy farmland between the forest and the lakes. The same painter as the Wildwood's.
Model textures  -> assets/source_models/gloam/textures: mossy fieldstone, farm masonry, dark barn boards, rotten thatch, daub,
                   sackcloth, homespun, slates, thorn bark, wicker, pumpkin rind, soil, wet straw and a 5 x 5 foliage atlas
                   (the forest's own leaf tones; the vertex colour decides the rest).
Ground textures -> assets/textures/ground_gloam: 12 tileable 1024 px pictures for the terrain."""
import math
import os
import zlib

import numpy as np

import wildwood_tex as T
from wildwood_tex import (CELL, F, Canvas, bleed, blur, branch_path, fbm, lerp, relief, rgb, scatter, smooth, tnoise,
                          voronoi)

seed = lambda s: np.random.default_rng(zlib.crc32(("gloam-" + s).encode()))  # noqa: E731

GRID = 5
EXTRA = {"barley": (4, 0), "hawthorn": (4, 1), "nettle": (4, 2), "pumpkinleaf": (4, 3), "cabbage": (0, 4), "willow": (1, 4),
         "deadtwig": (2, 4), "cobweb": (3, 4), "hop": (4, 4)}
tone = T.leaf_tone


def pale(rng, base="#dcdcc4", var=0.25):
    """Nearly neutral leaf tones for the cells whose colour should come from the vertex colour alone."""
    c = tone(rng, base, var)
    lum = float(c @ np.array([0.3, 0.55, 0.15], F))
    return np.clip((c * 0.45 + np.array([0.98, 1.0, 0.9], F) * lum * 0.55) * 1.1, 0, 1)


# ---------------------------------------------------------------- the nine new cells

def cell_ears(rng):
    """Barley that never ripens: green stalks, bent bearded ears, some of them broken."""
    c = Canvas(CELL, CELL)
    for _ in range(26):
        pts = branch_path(256 + rng.normal(0, 60), 510, -math.pi / 2 + rng.normal(0, 0.45), rng.uniform(140, 300), rng.normal(0, 0.8), 6)
        c.stroke(pts, rng.uniform(4, 7), 0.8, pale(rng) * 0.55, col1=pale(rng) * 0.8, hgt=0.6)
    for k in range(19):
        x0 = 256 + rng.normal(0, 62)
        pts = branch_path(x0, 510, -math.pi / 2 + rng.normal(0, 0.16), rng.uniform(280, 390), rng.normal(0.35, 0.3), 8)
        c.stroke(pts, 3.0, 2.0, pale(rng) * 0.68, col1=pale(rng) * 0.88, hgt=0.7)
        x, y = pts[-1]
        a = math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0]) + rng.uniform(0, 0.7)
        depth = 0.7 + 0.28 * k / 19
        for j in range(9):
            gx, gy = x + math.cos(a) * j * 8, y + math.sin(a) * j * 8
            for s in (-1, 1):
                c.leaf(gx, gy, a + s * 0.5, 18, 9, pale(rng, var=0.15) * depth, rng, vein=0.1, light=0.5, fold=0.2)
                b, ln = a + s * rng.uniform(0.1, 0.32), rng.uniform(45, 75)
                c.stroke([(gx, gy), (gx + math.cos(b) * ln, gy + math.sin(b) * ln)], 1.2, 0.6, pale(rng) * depth)
    return c.image()


def cell_twigged(rng, count, reach, leaf, wide, spread=0.9, hang=0.0, tones="#d4dcb8", neat=0.6, steps=9, per=2):
    """Twigs with single leaves set along them, clear of each other: leaf shapes read against the sky."""
    c = Canvas(CELL, CELL)
    for k in range(count):
        a = -math.pi / 2 + (k / max(1, count - 1) - 0.5) * 2 * spread + rng.normal(0, 0.1)
        pts = branch_path(256 + rng.normal(0, 8), 508, a, rng.uniform(0.75, 1.0) * reach, rng.normal(0, 0.4) + hang * (1 if a > -math.pi / 2 else -1), steps)
        c.stroke(pts, 4, 1.3, rgb("#6a4a3a"))
        for j in range(1, len(pts)):
            (ax, ay), (bx, by) = pts[j - 1], pts[j]
            d = math.atan2(by - ay, bx - ax)
            for q in range(per):
                s = 1 if (j + q) % 2 else -1
                f = (q + rng.random()) / per
                x, y = ax + (bx - ax) * f, ay + (by - ay) * f
                b = d + s * (neat + rng.normal(0, 0.25))
                ln = rng.uniform(*leaf)
                ex, ey = x + math.cos(b) * ln, y + math.sin(b) * ln
                if 6 < ex < CELL - 6 and 6 < ey < CELL - 6:
                    c.leaf(x, y, b, ln, ln * wide, pale(rng, tones, 0.3), rng, vein=0.3, light=0.4, fold=0.3, tip=0.5)
    return c.image()


def cell_nettle(rng):
    """Upright stems with pairs of toothed leaves, smaller to the top."""
    c = Canvas(CELL, CELL)
    for k in range(6):
        pts = branch_path(256 + (k - 2.5) * 34, 510, -math.pi / 2 + (k - 2.5) * 0.09 + rng.normal(0, 0.05), rng.uniform(330, 460), rng.normal(0, 0.25), 9)
        c.stroke(pts, 5, 2.4, rgb("#6d7a4c"), hgt=0.7)
        for j in range(1, len(pts)):
            t = j / (len(pts) - 1)
            (ax, ay), (bx, by) = pts[j - 1], pts[j]
            d = math.atan2(by - ay, bx - ax)
            ln = 96 * (1 - 0.62 * t) * rng.uniform(0.85, 1.1)
            for s in (-1, 1):
                b = d + s * (1.15 - 0.4 * t) + rng.normal(0, 0.1)
                c.leaf(bx, by, b, ln, ln * 0.5, tone(rng) * (0.72 + 0.3 * t), rng, vein=0.55, light=0.4, fold=0.3, tip=0.75, lobes=5)
    return c.image()


def cell_big_leaf(rng, kind):
    """pumpkinleaf: one wide lobed leaf on its stalk, holes and pale veins; cabbage: a wide round crinkled leaf."""
    c = Canvas(CELL, CELL)
    if kind == "pumpkinleaf":
        c.stroke([(256, 510), (250, 420), (256, 330)], 9, 6, rgb("#8a9a64"), hgt=0.8)
        for a, ln in ((-2.75, 215), (-0.39, 215), (-2.2, 235), (-0.94, 235), (-1.57, 265)):
            c.leaf(256, 325, a, ln, ln * 0.85, tone(rng, var=0.1) * 0.92, rng, vein=0.5, light=0.3, fold=0.25, tip=0.6, lobes=4)
        for a, ln in ((-2.75, 190), (-0.39, 190), (-2.2, 215), (-0.94, 215), (-1.57, 245)):
            e = (256 + math.cos(a) * ln, 325 + math.sin(a) * ln)
            c.stroke([(256, 325), e], 4.5, 1.2, rgb("#c4d0a0"), hgt=0.9)
            for k in range(1, 5):
                for s in (-1, 1):
                    p = (256 + math.cos(a) * ln * k / 5, 325 + math.sin(a) * ln * k / 5)
                    c.stroke([p, (p[0] + math.cos(a + s * 0.8) * ln * 0.2, p[1] + math.sin(a + s * 0.8) * ln * 0.2)], 2, 0.8, rgb("#aebc88"), hgt=0.85)
    else:
        for k in range(9):
            a = -math.pi / 2 + (k - 4) * 0.3
            c.leaf(256, 505, a, 330 + 130 * math.cos((k - 4) * 0.4), 260, pale(rng, "#d0dcc4", 0.1) * (0.85 + 0.03 * (k % 3)), rng, vein=0.35, light=0.35, fold=0.15, tip=0.35, lobes=6)
        for k in range(7):
            a = -math.pi / 2 + (k - 3) * 0.34
            c.stroke(branch_path(256, 508, a, 400, rng.normal(0, 0.15), 6), 8 - abs(k - 3), 1.4, rgb("#e4ead6"), hgt=0.9)
    img = c.image()
    if kind == "pumpkinleaf":  # eaten holes
        yy, xx = np.mgrid[0:CELL, 0:CELL]
        for _ in range(7):
            a, r = rng.uniform(-2.9, -0.25), rng.uniform(80, 190)
            hx, hy, hr = 256 + math.cos(a) * r, 325 + math.sin(a) * r, rng.uniform(6, 14)
            img[..., 3] *= (np.hypot(xx - hx, (yy - hy) * 1.3) > hr)
    return img


def cell_deadtwig(rng):
    """Bare thorny twigs, close and crooked."""
    c = Canvas(CELL, CELL)

    def grow(x, y, a, ln, r, depth):
        pts = [(x, y)]
        for _ in range(5):
            a += rng.normal(0, 0.34)
            x, y = x + math.cos(a) * ln / 5, y + math.sin(a) * ln / 5
            pts.append((x, y))
            if rng.random() < 0.7:
                b = a + rng.choice([-1, 1]) * 1.2
                c.stroke([(x, y), (x + math.cos(b) * 13, y + math.sin(b) * 13)], max(1.4, r * 0.5), 0.5, rgb("#9c8c7c"))
        c.stroke(pts, r, r * 0.55, rgb("#7c6e62") * rng.uniform(0.75, 1.1), col1=rgb("#a89888"), hgt=0.8)
        if depth:
            for _ in range(3):
                q = pts[rng.integers(1, 6)]
                grow(q[0], q[1], a + rng.normal(0, 0.75), ln * rng.uniform(0.5, 0.75), r * 0.6, depth - 1)
    for k in range(5):
        grow(256 + (k - 2) * 12, 510, -math.pi / 2 + (k - 2) * 0.3, rng.uniform(230, 300), 5.5, 3)
    return c.image()


def cell_cobweb(rng):
    """An old torn web, hung in a corner: threads and sagging rings."""
    c = Canvas(CELL, CELL)
    n = 11
    angs = [-math.pi + 0.06 + (math.pi - 0.12) * k / (n - 1) + rng.normal(0, 0.03) for k in range(n)]
    lens = [rng.uniform(330, 480) if 0.4 < -a < 2.7 else 245 for a in angs]
    lens = [min(l, 248 / max(0.05, abs(math.cos(a)))) for a, l in zip(angs, lens)]
    col = rgb("#e4e8e0")
    for a, l in zip(angs, lens):
        c.stroke([(256, 506), (256 + math.cos(a) * l, 506 + math.sin(a) * l)], 3.4, 2.6, col)
    for r in range(1, 9):
        for k in range(n - 1):
            if rng.random() < 0.1 + r * 0.02:
                continue
            f = r / 9 * 0.95
            p, q = [(256 + math.cos(angs[i]) * lens[i] * f, 506 + math.sin(angs[i]) * lens[i] * f) for i in (k, k + 1)]
            mid = ((p[0] + q[0]) / 2 * 0.93 + 256 * 0.07, (p[1] + q[1]) / 2 * 0.93 + 506 * 0.07)
            c.stroke([p, mid, q], 2.4, 2.4, col * 0.92)
    return c.image()


def cell_hop(rng):
    """A twisting vine hung with leaves and pale cones."""
    c = Canvas(CELL, CELL)
    for k in range(3):
        pts = [(256 + (k - 1) * 70 + math.sin(t * 9 + k * 2) * 34, 506 - 490 * t) for t in [i / 16 for i in range(17)]]
        c.stroke(pts, 5, 2.5, rgb("#7a7a54"), hgt=0.6)
        for j in range(1, 17):
            x, y = pts[j]
            s = 1 if j % 2 else -1
            ln = rng.uniform(52, 82)
            c.leaf(x, y, -math.pi / 2 + s * rng.uniform(1.0, 1.7), ln, ln * 0.8, tone(rng) * 0.85, rng, vein=0.45, light=0.4, fold=0.3, tip=0.7, lobes=3)
            if j % 2:
                for q in range(6):
                    c.leaf(x - s * 26 + rng.normal(0, 2), y + 6 + q * 7, math.pi / 2 + rng.normal(0, 0.5), 17, 14, pale(rng, "#d8e0ac", 0.12), rng, vein=0.1, light=0.5)
    return c.image()


def foliage_atlas():
    keep = dict(T.ATLAS), T.ATLAS_CELLS
    T.ATLAS_CELLS = 4
    for k in EXTRA:
        T.ATLAS.pop(k, None)
    try:
        base = T.foliage_atlas(np.random.default_rng(3))
    finally:
        T.ATLAS_CELLS = keep[1]
        T.ATLAS.update(keep[0])
    n = CELL * GRID
    out = np.zeros((n, n, 4), F)
    out[:CELL * 4, :CELL * 4] = base
    makers = {"barley": cell_ears, "hawthorn": lambda r: cell_twigged(r, 8, 420, (30, 46), 0.8, 0.9, neat=0.8, steps=10, per=3), "nettle": cell_nettle,
              "pumpkinleaf": lambda r: cell_big_leaf(r, "pumpkinleaf"), "cabbage": lambda r: cell_big_leaf(r, "cabbage"),
              "willow": lambda r: cell_twigged(r, 8, 480, (44, 66), 0.2, 0.45, neat=0.4, steps=14, per=2),
              "deadtwig": cell_deadtwig, "cobweb": cell_cobweb, "hop": cell_hop}
    for name, (cx, cy) in EXTRA.items():
        out[cy * CELL:(cy + 1) * CELL, cx * CELL:(cx + 1) * CELL] = bleed(makers[name](seed("cell-" + name)))
        print("    gloam cell", name, flush=True)
    return out


# ---------------------------------------------------------------- surfaces

def mossed(col, n, rng, amount=0.6, cells=7, lo="#3c4630", hi="#66704a", at=0.55):
    m = smooth(at, at + 0.2, fbm(n, n, cells, rng, octaves=5))
    return lerp(col, lerp(rgb(lo), rgb(hi), fbm(n, n, 40, rng, octaves=3)), m * amount)


def fieldstone(rng, n=1024):
    """Grey-brown stones ploughed out of the fields: worn, cracked, with lichen and moss."""
    big, mid, fine = fbm(n, n, 5, rng, octaves=5), fbm(n, n, 18, rng, octaves=4), tnoise(n, n, 300, 300, rng)
    col = lerp(rgb("#54544c"), rgb("#9a968a"), np.clip(big * 0.65 + mid * 0.35, 0, 1))
    f1, f2, _ = voronoi(n, n, 30, rng, sy=1.4)
    crack = smooth(0.008, 0.0, f2 - f1) * smooth(0.35, 0.6, mid)
    col = lerp(col, rgb("#302f2a"), crack * 0.65)
    col = lerp(col, rgb("#b9bca4"), smooth(0.7, 0.84, fbm(n, n, 30, rng, octaves=3)) * smooth(0.45, 0.65, big) * 0.45)
    return relief(mossed(col, n, rng, 0.5) * (0.9 + 0.16 * fine)[..., None], big * 0.55 + mid * 0.45 - crack * 0.4, 1.8, ao=0.18)


def farm_masonry(rng, n=1024):
    """Squared farm stone: chisel marks, soot, damp running down, moss."""
    big, mid = fbm(n, n, 4, rng, octaves=5), fbm(n, n, 16, rng, octaves=4)
    col = lerp(rgb("#65635a"), rgb("#a5a092"), np.clip(big * 0.6 + mid * 0.4, 0, 1))
    damp = smooth(0.5, 0.85, fbm(n, n, 6, rng, octaves=4, aspect=(0.5, 2.0)))
    col = lerp(col, rgb("#45463c"), damp * 0.5)
    marks = fbm(n, n, 24, rng, octaves=3, aspect=(1.5, 0.3))
    return relief(mossed(col, n, rng, 0.45, 8, at=0.6), big * 0.4 + marks * 0.5, 1.4, ao=0.15)


def barn_planks(rng, w=1024, h=512, boards=5):
    """Five dark, rain-black barn boards, grain running along them, nails near the joints."""
    y = np.arange(h, dtype=F)[:, None] * boards / h
    k, f = np.floor(y).astype(int)[:, 0] % boards, (y % 1.0)
    tone, shift = rng.uniform(0.84, 1.1, boards).astype(F), rng.integers(0, w, boards)
    wave = fbm(w, w, 4, rng, octaves=3)[:h]
    streak, fine = tnoise(w, w, 110, 4, rng)[:h], tnoise(w, w, 420, 9, rng)[:h]
    rows = [np.roll(a, 0, 0) for a in (wave, streak, fine)]
    for a in rows:
        for b in range(boards):
            a[k == b] = np.roll(a[k == b], shift[b], axis=1)
    wave, streak, fine = rows
    rings = 0.5 + 0.5 * np.sin((f + (wave - 0.5) * 0.5) * 24)
    v = 0.48 * streak + 0.4 * fine + 0.12 * rings
    col = lerp(rgb("#3f3a33"), rgb("#8a8071"), smooth(0.2, 0.8, v)) * tone[k][:, None, None]
    col = lerp(col, rgb("#36382c"), smooth(0.74, 0.95, 1 - streak) * 0.35)
    edge = np.minimum(f, 1 - f) * h / boards
    gap = np.repeat(1 - smooth(1.0, 3.5, edge), w, axis=1)
    col = lerp(col, rgb("#2a1c10"), gap * 0.9)
    X_, Y_ = np.meshgrid(np.arange(w), np.arange(h))
    for b in range(boards):
        for x0 in (40 + b * 9, 560 + b * 7):
            d = np.hypot(X_ - x0, Y_ - (b + 0.5) * h / boards)
            col = lerp(col, rgb("#332820"), (1 - smooth(2.5, 4.5, d)) * 0.85)
    return np.clip(col, 0, 1).astype(F).transpose(1, 0, 2)  # the kit lays boards along V


def warm(img, tint, amount, gain=1.0, sat=0.4):
    """A forest texture turned to this land: its light kept, its colour turned."""
    lum = (img @ np.array([0.3, 0.55, 0.15], F))[..., None]
    own = lum + (img - lum) * sat
    return np.clip((own * (1 - amount) + lum * rgb(tint) / float(rgb(tint) @ np.array([0.3, 0.55, 0.15], F)) * amount) * gain, 0, 1)


def calm(img, keep=0.5):
    """Less sparkle: the strongest lights and darks of a busy texture drawn towards its soft shape."""
    soft = sum(np.roll(np.roll(img, dy, 0), dx, 1) for dy in range(-6, 7, 3) for dx in range(-3, 4, 3)) / 15
    return np.clip(soft + (img - soft) * keep, 0, 1)


def weave(n, per, rng):
    y, x = np.mgrid[0:n, 0:n].astype(F)
    slack = (fbm(n, n, 24, rng, octaves=2) - 0.5) * 5
    a, b = np.sin((x + slack) * math.tau / per), np.sin((y + slack) * math.tau / per)
    return 0.5 + 0.25 * a * np.sign(np.sin(y * math.tau / (per * 2))) + 0.25 * b * np.sign(np.sin(x * math.tau / (per * 2)))


def sackcloth(rng, n=1024):
    """Coarse sacking of sacks and scarecrows: grey-brown jute, wet stains, mildew, darned holes."""
    w, big = weave(n, 16, rng), fbm(n, n, 5, rng, octaves=5)
    col = lerp(rgb("#6e6350"), rgb("#ab9d82"), np.clip(big * 0.8 + 0.1, 0, 1)) * (0.68 + 0.4 * w)[..., None]
    col = lerp(col, rgb("#3f3a2e"), smooth(0.58, 0.85, fbm(n, n, 4, rng, octaves=5)) * 0.6)
    col = lerp(col, rgb("#5e6a48"), smooth(0.66, 0.86, fbm(n, n, 8, rng, octaves=4)) * 0.4)
    c = Canvas(n, n, wrap=True)
    for _ in range(11):  # darns
        x, y, r = rng.random() * n, rng.random() * n, rng.uniform(22, 44)
        for k in range(9):
            t = (k - 4) / 4 * r
            c.stroke([(x + t, y - r), (x + t + rng.normal(0, 2), y + r)], 1.6, 1.6, rgb("#b8ab90") * rng.uniform(0.7, 1))
            c.stroke([(x - r, y + t), (x + r, y + t + rng.normal(0, 2))], 1.6, 1.6, rgb("#8a7c64") * rng.uniform(0.7, 1))
    return relief(lerp(col, c.rgb, c.a * 0.85), w * 0.6 + big * 0.3 + c.a[..., 0] * 0.15 if c.a.ndim == 3 else w * 0.6 + big * 0.3, 1.3, ao=0.12)


def homespun(rng, n=1024):
    """Peasants' cloth: near-neutral grey wool with a faint wide check, worn thin; the vertex colour dyes it."""
    y, x = np.mgrid[0:n, 0:n].astype(F) / n
    w, big = weave(n, 8, rng), fbm(n, n, 6, rng, octaves=5)
    bar = lambda t: (np.abs(((t * 4) % 1) - 0.5) < 0.16).astype(F)  # noqa: E731
    col = lerp(rgb("#aaa698"), rgb("#d2cdbd"), big)
    col = col * (1 - 0.13 * (bar(x) + bar(y)))[..., None] * (0.76 + 0.28 * w)[..., None]
    col = lerp(col, rgb("#6a6250"), smooth(0.6, 0.9, fbm(n, n, 4, rng, octaves=5)) * 0.45)
    return relief(col, w * 0.4 + big * 0.4, 0.9)


def daub(rng, n=1024):
    """Once white walls: grey lime, damp climbing in dark tongues, cracks, patches of bare clay with the straw in it."""
    big, mid = fbm(n, n, 4, rng, octaves=5), fbm(n, n, 22, rng, octaves=4)
    col = lerp(rgb("#8f8c7c"), rgb("#c2beac"), big * 0.6 + mid * 0.4)
    col = lerp(col, rgb("#5d6148"), smooth(0.5, 0.85, fbm(n, n, 5, rng, octaves=5, aspect=(0.6, 1.8))) * 0.45)
    f1, f2, _ = voronoi(n, n, 26, rng)
    crack = smooth(0.006, 0.0, f2 - f1) * smooth(0.35, 0.55, mid)
    bare = smooth(0.60, 0.66, fbm(n, n, 3, rng, octaves=6))
    c = Canvas(n, n, wrap=True)
    for _ in range(1500):
        x, y, a, ln = rng.random() * n, rng.random() * n, rng.uniform(0, math.tau), rng.uniform(8, 26)
        c.stroke([(x, y), (x + math.cos(a) * ln, y + math.sin(a) * ln)], 1.3, 0.8, rgb("#9c8c66") * rng.uniform(0.7, 1.1))
    clay = lerp(lerp(rgb("#54473a"), rgb("#7d6c58"), mid), c.rgb, c.a * 0.8)
    col = lerp(lerp(col, clay, bare), rgb("#38322a"), crack * 0.75)
    return relief(col, (1 - bare) * 0.5 + mid * 0.25 - crack * 0.4, 1.9, ao=0.14)


def slates(rng, n=1024, rows=10, cols=8):
    """Rows of grey split slates, several slipped, moss in the joints."""
    y, x = np.mgrid[0:n, 0:n].astype(F) / n
    r = np.floor(y * rows)
    xs = x * cols + (r % 2) * 0.5
    k = np.floor(xs)
    fx, fy = xs - k, y * rows - r
    kk = (k.astype(int) % cols) + r.astype(int) * cols
    t = rng.random(rows * cols).astype(F)[kk]
    fy = fy + (t - 0.5) * 0.16
    side = np.minimum(fx, 1 - fx)
    edge = smooth(0.0, 0.05, side) * smooth(1.02, 0.94, fy) * smooth(-0.02, 0.06, fy)
    mid = fbm(n, n, 26, rng, octaves=4)
    col = lerp(rgb("#4a4f50"), rgb("#83867e"), np.clip(t * 0.7 + mid * 0.4, 0, 1))
    col = lerp(rgb("#1c1e1c"), col, edge)
    col = mossed(col, n, rng, 0.65, 9, at=0.52)
    return relief(col, edge * 0.6 + fy * 0.35 + mid * 0.15, 2.0, ao=0.2)


def bark_thorn(rng, h=1024, w=512):
    """Hawthorn, old apple and yew: dark, twisted, in ropes, green with algae on one side."""
    flow, big, fine = fbm(h, w, 5, rng, octaves=4, aspect=(0.4, 2.4)), fbm(h, w, 4, rng, octaves=3), fbm(h, w, 40, rng, octaves=3)
    x = np.arange(w, dtype=F)[None, :] / w
    yy = np.arange(h, dtype=F)[:, None] / h
    fold = 0.5 + 0.5 * np.sin((x + yy * 1.0) * math.tau * 4 + flow * 11)
    col = lerp(rgb("#3a342e"), rgb("#8c8274"), np.clip(fold * 0.6 + big * 0.2 + fine * 0.25, 0, 1))
    col = lerp(col, rgb("#5a6b40"), smooth(0.55, 0.8, big) * 0.45)
    return relief(col, fold * 0.7 + fine * 0.3, 2.3, ao=0.26)


def wicker(rng, n=1024, per=16):
    """Woven willow: thick rods over and under upright stakes."""
    y, x = np.mgrid[0:n, 0:n].astype(F) / n
    r = np.floor(y * per * 2)
    fy = y * per * 2 - r
    over = np.sin(x * math.tau * per / 2 + (r % 2) * math.pi)
    rod = np.sqrt(np.clip(1 - (fy * 2 - 1) ** 2, 0, 1))
    hgt = rod * (0.55 + 0.45 * over)
    t = rng.random(per * 2).astype(F)[r.astype(int) % (per * 2)]
    grain = fbm(n, n, 30, rng, octaves=3, aspect=(0.2, 3))
    col = lerp(rgb("#4f4336"), rgb("#9a876a"), np.clip(t * 0.45 + grain * 0.6, 0, 1)) * (0.3 + 0.75 * np.clip(hgt, 0, 1))[..., None]
    return relief(mossed(col, n, rng, 0.3, 6, at=0.6), hgt, 2.0, ao=0.2)


def pumpkin_rind(rng, n=1024):
    """Neutral rind (the vertex colour decides): fine length streaks, warts, scars, mud splashes. Ribs are modelled."""
    big, streak, fine = fbm(n, n, 5, rng, octaves=5), fbm(n, n, 26, rng, octaves=3, aspect=(0.25, 2.5)), tnoise(n, n, 200, 200, rng)
    col = lerp(rgb("#a8a89c"), rgb("#f0eee0"), np.clip(big * 0.45 + streak * 0.55, 0, 1))
    spots = smooth(0.68, 0.76, fbm(n, n, 42, rng, octaves=2))
    col = lerp(col, rgb("#fbf8e4"), spots * 0.5)
    scar = smooth(0.012, 0.002, np.abs(fbm(n, n, 7, rng, octaves=4) - 0.5)) * smooth(0.5, 0.7, big)
    col = lerp(col, rgb("#8a7a5c"), scar * 0.7)
    col = lerp(col, rgb("#5a4c3a"), smooth(0.72, 0.9, fbm(n, n, 9, rng, octaves=5)) * 0.5)
    return relief(col * (0.95 + 0.07 * fine)[..., None], streak * 0.4 + spots * 0.3 - scar * 0.3, 1.0, ao=0.08)


def soil(rng, n=1024):
    """Turned wet earth: clods, roots, a few stones."""
    return ground_earth(rng, "#30281f", "#5a4c3a", n, 260, tones=(0.35, 0.6), litter="#6e6a4a", stone=(1, 0.98, 0.92))


def wet_straw(rng, n=1024):
    """Old straw matted by rain: grey-brown, a little green."""
    c = Canvas(n, n, wrap=True)
    c.rgb[:] = rgb("#3c352a")
    c.a[:] = 1
    field = fbm(n, n, 5, rng, octaves=4)

    def stalk(x, y):
        a, ln = rng.normal(math.pi / 2, 0.55), rng.uniform(40, 130)
        t = np.clip(field[int(y) % n, int(x) % n] * 0.8 + rng.uniform(-0.25, 0.35), 0, 1)
        col = lerp(rgb("#5c5240"), rgb("#a89c78"), t)
        c.stroke(branch_path(x, y, a, ln, rng.normal(0, 0.3), 3), rng.uniform(1.8, 3.4), 1.4, col * 0.8, col1=col, hgt=0.8)
    scatter(c, 7000, stalk, rng)
    return relief(c.rgb * (0.85 + 0.25 * fbm(n, n, 4, rng, octaves=3))[..., None], c.height, 1.5, ao=0.25)


# ---------------------------------------------------------------- ground

def ground_earth(rng, lo, hi, n=1024, stones=300, cracks=0.0, tones=(0.45, 0.72), litter="#9db07a", stone=(1, 1.03, 1.06)):
    c = Canvas(n, n, wrap=True)
    soil, fine = fbm(n, n, 6, rng, octaves=5), fbm(n, n, 60, rng, octaves=2)
    c.rgb[:] = lerp(rgb(lo), rgb(hi), soil * 0.7 + fine * 0.3)
    c.a[:] = 1
    c.height[:] = soil * 0.4 + fine * 0.2

    def pebble(x, y):
        r = rng.uniform(1.5, 6) if rng.random() < 0.9 else rng.uniform(6, 13)
        g = rng.uniform(*tones)
        c.disc(x, y, r * rng.uniform(1.0, 1.5), r, np.array([g * stone[0], g * stone[1], g * stone[2]], F), ang=rng.uniform(0, math.pi), hgt=1.0)

    def straw(x, y):
        a = rng.uniform(0, math.tau)
        ln = rng.uniform(10, 30)
        c.stroke([(x, y), (x + math.cos(a) * ln, y + math.sin(a) * ln)], 1.2, 0.7, rgb(litter) * rng.uniform(0.75, 1.05), hgt=0.5)
    scatter(c, stones, pebble, rng)
    scatter(c, stones * 2, straw, rng)
    h = c.height
    if cracks:
        f1, f2, _ = voronoi(n, n, 60, rng)
        gap = smooth(0.0, 0.012, f2 - f1 + (fine - 0.5) * 0.006)
        c.rgb = lerp(c.rgb * 0.42, c.rgb, 1 - cracks * (1 - gap))
        h = h * 0.5 + gap * 0.5
    return relief(c.rgb * (0.88 + 0.2 * tnoise(n, n, 400, 400, rng))[..., None], h, 1.7, ao=0.25)


def dim(img, sat=0.88, gain=0.86, tint=(0.97, 1.0, 0.95), leafy=True):
    """A forest ground under the fog: greyer, darker, no yellow in it."""
    lum = (img @ np.array([0.3, 0.55, 0.15], F))[..., None]
    out = lum + (img - lum) * sat
    out = out * np.array(tint, F)
    if not leafy:
        return np.clip(out * gain, 0, 1)
    yellow = np.clip(out[..., 0] - out[..., 1] * 0.93, 0, 1) * (out[..., 1] > out[..., 2] * 1.15)
    out[..., 0] -= yellow * 0.8
    return np.clip(out * gain, 0, 1)


def ploughed(rng, n=1024, rows=5, green=0.0):
    """Furrows running along V: wet ridges, dark troughs; green > 0 = weeds taking them back."""
    x = np.arange(n, dtype=F)[None, :] / n
    wob = (fbm(n, n, 5, rng, octaves=3) - 0.5) * 0.35
    ridge = 0.5 + 0.5 * np.cos((x * rows + wob * 0.4) * math.tau)
    base = ground_earth(rng, "#2b241c", "#5e503e", n, 180, tones=(0.35, 0.6), litter="#68684a", stone=(1, 0.98, 0.92))
    col = base * (0.55 + 0.55 * ridge)[..., None]
    if green:
        g = dim(T.ground_grass(rng))
        col = lerp(col, g, np.clip(smooth(0.35, 0.8, ridge * 0.6 + fbm(n, n, 9, rng, octaves=5) * 0.7) * green, 0, 1))
    return relief(col, ridge * 0.9, 1.4, ao=0.12)


def cobbles(rng, n=1024):
    """The farmyard: round stones sunk in mud, grass between them."""
    f1, f2, cid = voronoi(n, n, 260, rng)
    d = f2 - f1
    top = smooth(0.0, 0.03, d)
    t = ((cid.astype(F) * 0.6180339) % 1.0)
    mid = fbm(n, n, 40, rng, octaves=3)
    stone = lerp(rgb("#5a5850"), rgb("#8e8a7e"), np.clip(t * 0.7 + mid * 0.3, 0, 1))
    gap = lerp(rgb("#332c22"), rgb("#4c5a34"), smooth(0.45, 0.65, fbm(n, n, 7, rng, octaves=4)))
    mud = smooth(0.62, 0.78, fbm(n, n, 4, rng, octaves=5))
    col = lerp(lerp(gap, stone, top), rgb("#44392c") * (0.8 + 0.4 * mid)[..., None], mud * 0.85)
    return relief(col, top * (1 - mud * 0.8), 1.9, ao=0.2)


def bog(rng, n=1024):
    """Black wet peat with moss cushions and drowned grass."""
    base = ground_earth(rng, "#1f1c17", "#40382c", n, 60, tones=(0.3, 0.5), litter="#5c6440")
    moss = dim(T.ground_moss(rng), 0.75, 0.68)
    return lerp(base, moss, smooth(0.45, 0.62, fbm(n, n, 6, rng, octaves=5)))


def generate(save, model_dir, ground_dir, only=None):
    os.makedirs(model_dir, exist_ok=True)
    os.makedirs(ground_dir, exist_ok=True)
    import wildwood_build as B
    model = {
        "fieldstone": lambda: fieldstone(seed("fieldstone")), "farm_masonry": lambda: farm_masonry(seed("masonry")), "barn_planks": lambda: barn_planks(seed("planks")),
        "rotten_thatch": lambda: mossed(calm(warm(B.tex_thatch(seed("thatch")), "#8a8264", 0.7, 1.25), 0.5), 1024, seed("thatchmoss"), 0.72, 5, "#363f2a", "#616b42", 0.5),
        "sackcloth": lambda: sackcloth(seed("sack")), "homespun": lambda: homespun(seed("homespun")), "daub": lambda: daub(seed("daub")), "slates": lambda: slates(seed("slates")),
        "bark_thorn": lambda: bark_thorn(seed("thorn")), "wicker": lambda: wicker(seed("wicker")), "pumpkin_rind": lambda: pumpkin_rind(seed("rind")),
        "soil": lambda: soil(seed("soil")), "wet_straw": lambda: wet_straw(seed("straw")), "foliage_gloam": foliage_atlas}
    g = lambda s: seed("g_" + s)  # noqa: E731
    ground = {
        "fog_grass": lambda: dim(T.ground_grass(g("fog"))), "dark_grass": lambda: dim(T.ground_grass(g("dark")), 0.8, 0.66, (0.92, 1.0, 0.96)),
        "pasture": lambda: dim(T.ground_grass(g("pasture"), dry=True), 0.6, 0.86, (0.9, 1.0, 0.86)),
        "ploughed": lambda: ploughed(g("plough")), "ploughed_weeds": lambda: ploughed(g("weeds"), green=0.95), "farm_mud": lambda: dim(T.ground_dirt(g("mud"), mud=True), 0.9, 1.05, (1, 0.98, 0.94), leafy=False),
        "cart_track": lambda: dim(T.ground_dirt(g("track")), 0.8, 0.82, leafy=False), "farmyard": lambda: cobbles(g("yard")), "moss": lambda: dim(T.ground_moss(g("moss")), 0.78, 0.74),
        "hedge_litter": lambda: dim(T.ground_forest_floor(g("litter")), 0.6, 0.75), "bog": lambda: bog(g("bog")),
        "grave_earth": lambda: lerp(ground_earth(g("grave"), "#38342c", "#625a4c", stones=300, litter="#6c7050"), dim(T.ground_grass(g("graveg")), 0.7, 0.75), smooth(0.45, 0.65, fbm(1024, 1024, 6, g("gravem"), octaves=5)) * 0.8)}
    for folder, group in ((model_dir, model), (ground_dir, ground)):
        for name, fn in group.items():
            if only is None or name in only:
                save(os.path.join(folder, name + ".png"), T.to_image_array(fn()))
                print("  texture", name, flush=True)

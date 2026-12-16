"""Buttons for the title menu, made of the materials of the logo (title_logo.py). Plain Python + numpy:
  python3 tools/blender/title_buttons.py [only=steel,wood] [out=/dir]
-> <out>/btn_<kind>_<0|1>.png, 1000 x 220 for a button shown 500 x 110 (its body 440 x 74); 1 = chosen."""
import math

import numpy as np

import title_logo as T
from title_logo import ARGS, blur, col, curve, field, mix, noise, smooth

W, H, CX, CY = 1000, 220, 500, 110
BW, BH = 440.0, 74.0  # half the body, in pixels
TEAL, GOLD, FIRE = col("#3fe6c4"), col("#ffcf6e"), col("#ff7a2a")


def shape(poly):
    """Signed distance inside an outline given in pixels from the middle (y up)."""
    return field([([poly], [])], W, H, 1.0, CX, CY)[0]


def rect(hw, hh, c=0.0):
    """A rectangle with cut corners."""
    return [(-hw + c, hh), (hw - c, hh), (hw, hh - c), (hw, -hh + c), (hw - c, -hh), (-hw + c, -hh), (-hw, -hh + c), (-hw, hh - c)] if c else [(-hw, hh), (hw, hh), (hw, -hh), (-hw, -hh)]


def pointed(hw, hh, p):
    return [(-hw + p, hh), (hw - p, hh), (hw, 0), (hw - p, -hh), (-hw + p, -hh), (-hw, 0)]


def empty():
    return np.zeros((H, W, 4))


def over(base, rgb, a):
    """Lay a colour with a mask over a picture with transparency."""
    a = np.clip(a, 0, 1)
    A = a + base[..., 3] * (1 - a)
    c = (np.broadcast_to(rgb, (H, W, 3)) * a[..., None] + base[..., :3] * (base[..., 3] * (1 - a))[..., None]) / np.maximum(A, 1e-5)[..., None]
    return np.dstack([np.clip(c, 0, 1), A])


def lay(base, im):
    return over(base, im[..., :3], im[..., 3])


def part(polys, holes, style, sc=170.0):
    """A solid piece in one of the logo's materials; outlines in pixels."""
    f = lambda q: [(x / sc, y / sc) for x, y in q]
    return T.shade([([f(q) for q in polys], [f(q) for q in holes])], W, H, sc, CX, CY, style)


def relief(h, base, shine=0.3, power=30):
    gy, gx = np.gradient(h)
    N = np.dstack([-gx, -gy, np.ones_like(h)])
    N /= np.linalg.norm(N, axis=2)[..., None]
    L = np.array([-0.42, -0.66, 0.62]); L /= np.linalg.norm(L)
    Hh = L + [0, 0, 1]; Hh /= np.linalg.norm(Hh)
    return base * (0.18 + 1.25 * np.clip(N @ L, 0, 1)[..., None]) + (np.clip(N @ Hh, 0, 1) ** power * shine)[..., None]


def shadow(im, d, r=12, dy=8, k=0.7):
    return over(im, np.zeros(3), blur(np.roll(np.clip(d + 0.5, 0, 1), dy, 0), r) * k)


def halo(im, d, c, r=16, k=0.8):
    g = blur(np.clip(d + 0.5, 0, 1), r)
    return over(im, c, g * k * smooth(4, -2, d))


def grain(seed, cell, stretch=14):
    n = noise(W // stretch + 4, H, cell, seed, 4)
    x = np.arange(W) / stretch
    i = x.astype(int)
    f = x - i
    return n[:, i] * (1 - f) + n[:, i + 1] * f


def gem(im, x, y, r, c, lit):
    X, Y = np.meshgrid(np.arange(W) - CX - x, CY - np.arange(H) - y)
    d = r - (np.abs(X) + np.abs(Y))
    if lit:
        im = over(im, c, np.exp(-(X * X + Y * Y) / (r * 2.6) ** 2) * 0.75)
    facet = np.where(X + Y > 0, 0.55, 0.9) * np.where(Y - X > 0, 1.15, 0.7)
    im = over(im, col("#0c0c0b"), np.clip((d + 4) / 1.5, 0, 1))
    return over(im, c * ((0.75 + 0.6 * facet) if lit else 0.36 * facet)[..., None] + (0.25 if lit else 0), np.clip(d / 1.5, 0, 1))


def inner(im, d, lit, dark, glow):
    """The sunk middle of a framed button."""
    n = noise(W, H, 60, 5)
    X = np.abs(np.arange(W) - CX) / BW
    Y = (np.arange(H)[:, None] - CY) / BH
    c = np.broadcast_to(dark, (H, W, 3)) * (0.75 + 0.5 * n)[..., None]
    if lit:
        c = c + (glow * 0.46)[None, None] * (np.exp(-(X * 1.25) ** 2)[None, :] * (0.55 + 0.45 * Y) * (0.7 + 0.6 * n))[..., None]
    c = c * (0.35 + 0.65 * smooth(0, 22, d))[..., None]
    return over(im, c, np.clip(d + 0.5, 0, 1) * 0.94)


# ---------------------------------------------------------------- the buttons

def steel(lit):
    out, hole = rect(BW, BH, 26), rect(BW - 13, BH - 13, 21)
    d, di = shape(out), shape(hole)
    im = shadow(empty(), d)
    if lit:
        im = halo(im, d, TEAL, 14, 0.75)
    im = inner(im, di, lit, col("#10171a"), TEAL)
    if lit:
        im = over(im, TEAL, smooth(5, 0, di) * (di > 0) * 0.55)
    clasp = [[(s * x, y) for x, y in [(BW + 16, 0), (BW - 14, 30), (BW - 40, 0), (BW - 14, -30)]] for s in (1, -1)]
    im = lay(im, part([out] + clasp, [hole], "steel"))
    for s in (1, -1):
        im = gem(im, s * (BW - 13), 0, 13, TEAL, lit)
    return im


def stone(lit):
    rng = np.random.default_rng(4)
    q = T.resample(rect(BW, BH, 12), 34) + 0
    q = q + rng.normal(0, 2.6, q.shape)
    im = empty()
    if lit:
        im = halo(im, shape(q), TEAL, 14, 0.7)
    s = part([list(map(tuple, q))], [], "stone", 260.0)
    s[..., :3] *= 0.62 if lit else 0.42
    im = lay(im, s)
    d = shape(rect(BW - 24, BH - 20, 10))
    line = smooth(3.4, 1.0, np.abs(d))
    im = over(im, TEAL * 1.05 if lit else np.zeros(3), line * (0.95 if lit else 0.6))
    if lit:
        im = over(im, TEAL, blur(line, 7) * 0.8 * (s[..., 3] > 0.5))
    return im


def wood(lit):
    d = shape(rect(BW - 8, BH - 5, 5) )
    n, f = grain(3, 22), grain(8, 5)
    lines = np.abs(np.sin((n * 7 + f * 0.8) * math.pi * 2))
    base = mix(np.broadcast_to(col("#8a5a32"), (H, W, 3)), col("#3a2213"), smooth(0.55, 0.0, lines))
    base = base * (0.75 + 0.5 * noise(W, H, 90, 2))[..., None] * (1.12 if lit else 0.58)
    h = np.minimum(d, 10) * 0.5 + lines * 1.4 + f * 5
    gap = np.abs(np.arange(H)[:, None] - CY - 3 - 3 * n)  # two boards
    h = h - smooth(4, 0, gap) * 5
    c = relief(h, base, 0.10, 18) * (0.4 + 0.6 * smooth(0, 4, gap))[..., None]
    im = shadow(empty(), d)
    if lit:
        im = halo(im, d, GOLD, 15, 0.75)
    im = over(im, c, np.clip(d + 0.5, 0, 1))
    for s in (1, -1):
        band = [(s * x, y) for x, y in [(BW + 6, BH + 4), (BW - 62, BH + 4)] + curve((BW - 62, BH + 4), (BW - 84, 34), (BW - 112, 0)) + curve((BW - 112, 0), (BW - 84, -34), (BW - 62, -BH - 4)) + [(BW + 6, -BH - 4)]]
        p = part([band], [], "steel", 120.0)
        p[..., :3] *= 0.72 if lit else 0.5
        im = lay(im, p)
        for y in (46, -46):
            X, Y = np.meshgrid(np.arange(W) - CX - s * (BW - 30), CY - np.arange(H) - y)
            r = np.hypot(X, Y)
            im = over(im, relief(np.sqrt(np.maximum(121 - r * r, 0)) * 1.2, np.broadcast_to(col("#8d8f8c"), (H, W, 3)), 0.6) * (1 if lit else 0.65), smooth(12, 10.5, r))
    return im


def sword(lit):
    """The sword of the logo lies under the chosen word; the others have a hair line."""
    im = empty()
    if not lit:
        X = np.abs(np.arange(W) - CX)[None, :]
        Y = np.abs(np.arange(H) - CY - 62)[:, None]
        return over(im, col("#c9a267"), smooth(1.6, 0.6, Y) * smooth(300, 40, X) * 0.4)
    sc, pieces = 480.0, []
    for q in T.glyph_t()[0]:
        pieces.append([((0.56 - y) * sc, math.copysign(min(abs(x - 0.42) * 0.8, 0.05 + abs(x - 0.42) * 0.14), x - 0.42) * sc - 62) for x, y in q])
    d = field([(pieces, [])], W, H, 1.0, CX, CY)[0]
    X = (np.arange(W) - CX) / 380.0
    Y = (np.arange(H)[:, None] - CY - 62) / 95.0
    im = over(im, GOLD, np.exp(-X * X * 1.6)[None, :] * np.exp(-Y * Y * 1.4) * (Y < 0) * 0.28)
    im = halo(im, d, GOLD, 7, 0.6)
    return lay(im, part(pieces, [], "steel", 230.0))


def ring(lit):
    """A broken ring with a mark on the left, a strip that fades away behind the word."""
    im = empty()
    X = np.arange(W) - CX + BW
    Y = np.abs(np.arange(H) - CY)[:, None]
    n = noise(W, H, 30, 6)
    a = smooth(56, 50, Y + n * 8) * (smooth(900, 250, X) * (X > 56))[None, :]
    im = over(im, mix(np.broadcast_to(col("#15120d"), (H, W, 3)), col("#6a4716"), np.full((H, W), 0.85 if lit else 0.0)) * (0.7 + 0.6 * n)[..., None], a * (0.95 if lit else 0.72))
    edge = smooth(2.2, 0.8, np.abs(Y - 51)) * (smooth(820, 200, X) * (X > 56))[None, :]
    im = over(im, GOLD, edge * (0.9 if lit else 0.28))
    ox, r = -BW + 62, 72.0
    Xg, Yg = np.meshgrid(np.arange(W) - CX - ox, np.arange(H) - CY)
    im = over(im, col("#0e0d0b"), smooth(r - 4, r - 8, np.hypot(Xg, Yg)))
    if lit:
        im = over(im, GOLD, np.exp(-(np.hypot(Xg, Yg) / 80) ** 2) * 0.5)
    solid, holes, _ = T.glyph_o(True)
    g = lambda q: [((x - 0.5) * 2 * r + ox, (y - 0.5) * 1.9 * r) for x, y in q]
    inside = [T.ring((ox, 0), r * 0.80, r * 0.80)]
    p = part([g(q) for q in solid], inside + [g(q) for q in holes[1:]], "gold", 120.0)
    p[..., :3] *= 1.15 if lit else 0.6
    return lay(im, p)


def ember(lit):
    out = pointed(BW + 8, BH, 46)
    d = shape(out)
    im = shadow(empty(), d)
    n1, n2 = noise(W, H, 44, 11), noise(W, H, 5, 12, 2)
    crack = np.abs(noise(W, H, 70, 41, 5) - 0.5)
    h = np.minimum(d, 16) * 0.75 + n1 * 16 + n2 * 3 - smooth(0.03, 0, crack) * 5
    c = relief(h, np.broadcast_to(col("#3a322d"), (H, W, 3)) * (0.7 + 0.5 * n1)[..., None], 0.18, 20) * 0.8
    if lit:
        im = halo(im, d, FIRE, 16, 0.85)
        near = smooth(0.38, 1.0, np.abs(np.arange(W) - CX) / BW)[None, :] + smooth(26, 0, d) * 0.5
        c = c + (smooth(0.075, 0, crack) * near)[..., None] * col("#c83208") * 0.9 + (smooth(0.02, 0, crack) * np.clip(near + 0.06, 0, 1))[..., None] * col("#ffb050") * 1.6
        c = c + smooth(5, 0, d)[..., None] * col("#ff8a30")
    else:
        c = c + (smooth(0.012, 0, crack) * 0.35)[..., None] * col("#b03a10")
    return over(im, c, np.clip(d + 0.5, 0, 1))


def brush(lit):
    """One stroke of a wide brush, the colour of the runes."""
    im = empty()
    if not lit:
        return im
    x = np.arange(W)
    n, f = grain(21, 9, 40), grain(22, 3, 30)
    mid = CY + 5 * np.sin(x / 190.0)
    Y = (np.arange(H)[:, None] - mid) / 62.0
    body = smooth(1.0, 0.9, np.abs(Y) + (n - 0.5) * 0.5)
    start = smooth(20, 62, x[None, :] + (f - 0.5) * 120)
    end = smooth(975, 690, x[None, :] + (f - 0.5) * 420)
    dry = smooth(0.30, 0.62, f + smooth(950, 300, x)[None, :] * 0.5)
    a = body * start * end * dry
    c = mix(np.broadcast_to(col("#0d5a4d"), (H, W, 3)), col("#2fb99c"), np.clip(f * 1.5 - 0.35 + (np.abs(Y) > 0.75) * 0.15, 0, 1))
    im = over(im, TEAL, blur(a, 14) * 0.3)
    return over(im, c, a * 0.9)


def leather(lit):
    rng = np.random.default_rng(9)
    q = T.resample(rect(BW - 2, BH - 4, 18), 60)
    q = list(map(tuple, q + rng.normal(0, 2.4, q.shape)))
    d = shape(q)
    n1, n2 = noise(W, H, 60, 31), noise(W, H, 6, 32, 3)
    pores = np.abs(noise(W, H, 13, 33, 2) - 0.5)
    base = mix(np.broadcast_to(col("#8c5a34"), (H, W, 3)), col("#4a2c19"), smooth(0.3, 0.7, n1)) * (1.1 if lit else 0.55)
    h = np.minimum(d, 18) * 0.7 + n1 * 14 + n2 * 4 - smooth(0.05, 0, pores) * 1.6
    im = shadow(empty(), d)
    if lit:
        im = halo(im, d, GOLD, 15, 0.7)
    c = relief(h, base, 0.16, 14) * (0.55 + 0.45 * smooth(0, 16, d))[..., None]
    groove = smooth(6, 1, np.abs(d - 19))
    im = over(im, c * (1 - 0.45 * groove)[..., None], np.clip(d + 0.5, 0, 1))
    X, Y = np.meshgrid(np.arange(W) - CX, np.arange(H) - CY)
    side = np.abs(X) > BW - 40
    phase = np.where(side, Y + 0.0, X + 0.0) % 26
    st = smooth(3.8, 2.2, np.abs(d - 19)) * smooth(0, 3, phase) * smooth(18, 15, phase)
    im = over(im, (GOLD if lit else col("#8f7a55")) * (0.75 + 0.4 * n2)[..., None], st)
    return im


KINDS = dict(steel=steel, stone=stone, wood=wood, sword=sword, ring=ring, ember=ember, brush=brush, leather=leather)


def corner():
    """A forged corner for the menu (top left; the others are turned)."""
    n, sc = 360, 170.0
    out = [(0, 0), (310, 0), (342, -20), (300, -40), (66, -40), (40, -66), (40, -300), (20, -342), (0, -310)]
    f = lambda q: [((x + 40) / sc, (y - 40) / sc) for x, y in q]
    return T.shade([([f(out), f([(20, 34), (74, -20), (20, -74), (-34, -20)])], [])], n + 60, n + 60, sc, 0, 0, "steel")


if __name__ == "__main__":
    if "only" not in ARGS or "corner" in ARGS["only"]:
        T.save("corner_steel", corner())
    for k in ARGS.get("only", ",".join(KINDS)).replace("corner", "").split(","):
        for lit in (0, 1) if k else ():
            T.save("btn_%s_%d" % (k, lit), KINDS[k](bool(lit)))

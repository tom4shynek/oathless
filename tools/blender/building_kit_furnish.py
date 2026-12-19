"""Furniture, lights and decorations of the building kit (see building_kit.py, which builds them).

Everything stands on z 0, fronts face -Y; wall things (shelf, torch, banner, trophies) hang with their back on y 0."""
import math

import forest_finds as F
import forest_finds2 as F2
import locations as L
import resources3d as R
import stations3d as S3
from forest_finds import barrel, billet, crate, fur, into, sack
from goblin_camp import rope, sheet, stake
from items3d import lathe
from locations import rot
from mathutils import Vector, noise
from stations3d import IRON, beam, iron
from wildwood import C, M, UP, card, facing, leafc, mixc, mulc, path, rand_unit, tube
from wildwood import petal_flower
from wildwood_build import _bm_box, _bm_cyl, log_between, place, weathered

V = Vector
X, Y = V((1, 0, 0)), V((0, 1, 0))
OAK, GREY, DARK, PALE = "#b8aa98", "#a69a8a", "#82746a", "#c8bca8"
WALNUT = "#6e5a4a"
RED, GREEN, BLUE, OCHRE = "#7a2e24", "#3e5a3a", "#34485a", "#a07a3a"


def ironwork(*a):
    """Colour of wrought iron, for strips (co, n) and tubes (f, th, co)."""
    co, nz = (a[2], 0.5) if len(a) == 3 else (a[0], a[1].z)
    return mulc(IRON, 0.7 + 0.35 * max(0.0, nz) + 0.3 * noise.noise(co * 14))


def nail(m, at, n, r=0.018):
    R.ball(m, V(at) + V(n) * 0.004, r, C("#2e2c2a"), "metal_iron", 0.5, 1)


def legs(m, rng, w, d, h, r=0.045, tint=DARK, splay=0.03, square=True):
    for sx in (-1, 1):
        for sy in (-1, 1):
            top = V((sx * (w / 2 - r * 1.4), sy * (d / 2 - r * 1.4), h))
            foot = top + V((sx * splay, sy * splay, 0)) - UP * h
            if square:
                beam(m, rng, foot, top, r * 2, r * 2, Y, tint)
            else:
                S3.post(m, rng, foot, top, r, tint="#a89880")


def boards(m, rng, w, d, z, t=0.05, n=None, along=X, tints=(OAK, GREY, "#a8947c")):
    """A top of boards running along x (or y), centred."""
    if along == X:
        n = n or max(2, round(d / 0.2))
        for k in range(n):
            y = (k + 0.5) * d / n - d / 2
            beam(m, rng, (-w / 2, y, z - t / 2), (w / 2, y, z - t / 2), d / n - 0.006, t, UP, tints[k % len(tints)], wear=0.7)
    else:
        n = n or max(2, round(w / 0.2))
        for k in range(n):
            x = (k + 0.5) * w / n - w / 2
            beam(m, rng, (x, -d / 2, z - t / 2), (x, d / 2, z - t / 2), w / n - 0.006, t, UP, tints[k % len(tints)], wear=0.7)


def jug(m, rng, at, s=1.0, tint="#8a5a3a"):
    c = weathered(rng, tint, 0.05)
    lathe(m, at, [(0, 0), (0.06 * s, 0), (0.085 * s, 0.06 * s), (0.08 * s, 0.13 * s), (0.04 * s, 0.19 * s), (0.035 * s, 0.24 * s), (0.045 * s, 0.25 * s), (0.03 * s, 0.245 * s)], c, "detail", n=12)


def mug(m, rng, at, s=1.0):
    lathe(m, at, [(0, 0), (0.04 * s, 0), (0.042 * s, 0.09 * s), (0.036 * s, 0.09 * s), (0.034 * s, 0.01 * s)], weathered(rng, "#8c7058", 0.0), "planks", n=10)
    S3.hoop(m, V(at) + UP * 0.025 * s, 0.043 * s, 0.01, 10, IRON, UP, 0.003)


def bowl(m, rng, at, r=0.09, fill=None):
    lathe(m, at, [(0, 0), (r * 0.5, 0), (r, r * 0.45), (r * 0.93, r * 0.5), (r * 0.45, r * 0.08)], weathered(rng, "#9a7a5a", 0.0), "planks", n=12)
    if fill:
        R.ball(m, V(at) + UP * r * 0.35, r * 0.75, C(fill), "detail", 0.35, 2)


def candle_on(m, rng, at, h=0.12, r=0.022):
    L.candle(m, rng, at, h, r)


def apples(m, rng, at, n=5, col="#9a3a22"):
    for _ in range(n):
        R.ball(m, V(at) + V((rng.gauss(0, 0.05), rng.gauss(0, 0.05), 0.035 + rng.random() * 0.02)), 0.035, mulc(C(col), rng.uniform(0.8, 1.15)), "detail", 0.95, 2)


def bread(m, rng, at):
    R.ball(m, at, 0.09, mulc(C("#b07a42"), rng.uniform(0.85, 1.05)), "detail", 0.55, 2)


def jar(m, rng, at, s=1.0, tint="#7c6450", lid=True):
    lathe(m, at, [(0, 0), (0.05 * s, 0), (0.065 * s, 0.05 * s), (0.06 * s, 0.13 * s), (0.04 * s, 0.16 * s), (0.045 * s, 0.18 * s), (0, 0.18 * s)], weathered(rng, tint, 0.03), "detail", n=10)
    if lid:
        R.ball(m, V(at) + UP * 0.185 * s, 0.035 * s, C("#d4c4a0"), "canvas", 0.5, 1)


def flame_bowl(m, rng, at, r):
    for k in range(5):
        R.ball(m, V(at) + V((rng.gauss(0, r * 0.25), rng.gauss(0, r * 0.25), r * (0.3 + k * 0.28))), r * (0.55 - k * 0.09), C("#ffb860"), "glow_flame", 1.6, 2)


# ================================================================ furniture

def gen_table(rng, v):
    """v0 a square kitchen table with a meal on it, v1 a long trestle table."""
    m = M()
    if v == 0:
        w, d, h = 1.3, 0.9, 0.78
        legs(m, rng, w, d, h - 0.05, 0.045, WALNUT, 0.0)
        for sy in (-1, 1):
            beam(m, rng, (-w / 2 + 0.08, sy * (d / 2 - 0.08), h - 0.12), (w / 2 - 0.08, sy * (d / 2 - 0.08), h - 0.12), 0.08, 0.04, Y, WALNUT)
        beam(m, rng, (-w / 2 + 0.08, 0, 0.18), (w / 2 - 0.08, 0, 0.18), 0.07, 0.05, UP, WALNUT)
        boards(m, rng, w + 0.08, d + 0.06, h, 0.05)
        bread(m, rng, V((-0.25, 0.05, h + 0.03)))
        bowl(m, rng, V((0.1, -0.1, h)), 0.11, "#a0442c")
        mug(m, rng, V((0.38, 0.15, h)))
        jug(m, rng, V((0.3, -0.25, h)))
        candle_on(m, rng, V((-0.4, -0.25, h)), 0.11)
        S3.knife(m, V((-0.05, 0.25, h + 0.01)), V((1, 0.2, 0)), 0.22)
    else:
        w, d, h = 2.6, 0.95, 0.8
        for sx in (-1, 1):
            x = sx * (w / 2 - 0.3)
            for sy in (-1, 1):
                beam(m, rng, (x + sx * 0.0, sy * 0.38, 0.0), (x, sy * 0.12, h - 0.1), 0.1, 0.08, X, WALNUT)
            beam(m, rng, (x, -0.42, h - 0.08), (x, 0.42, h - 0.08), 0.1, 0.08, UP, WALNUT)
            beam(m, rng, (x, -0.33, 0.06), (x, 0.33, 0.06), 0.1, 0.1, UP, WALNUT)
        beam(m, rng, (-w / 2 + 0.2, 0, 0.42), (w / 2 - 0.2, 0, 0.42), 0.12, 0.06, Y, WALNUT)
        boards(m, rng, w, d, h, 0.06, 4)
        for x in (-0.9, 0.0, 0.9):
            mug(m, rng, V((x + 0.2, -0.25, h)))
            bowl(m, rng, V((x - 0.15, -0.2, h)), 0.09, "#8c6a3a")
        jug(m, rng, V((-0.45, 0.2, h)), 1.2)
        bread(m, rng, V((0.45, 0.18, h + 0.03)))
        apples(m, rng, V((1.05, 0.2, h)), 6)
        for x in (-1.1, 0.25):
            candle_on(m, rng, V((x, 0.15, h)), 0.14)
    return m


def gen_chair(rng, v):
    """v0 a plain chair, v1 a high carved armchair with a fur over it."""
    m = M()
    w, d, h = (0.46, 0.44, 0.46) if v == 0 else (0.66, 0.6, 0.48)
    tint = WALNUT if v == 0 else "#5a4638"
    for sx in (-1, 1):
        beam(m, rng, (sx * (w / 2 - 0.04), -d / 2 + 0.04, 0), (sx * (w / 2 - 0.04), -d / 2 + 0.04, h + (0.28 if v else 0)), 0.06, 0.06, Y, tint)
        top = 1.0 if v == 0 else 1.45
        beam(m, rng, (sx * (w / 2 - 0.04), d / 2 - 0.04, 0), (sx * (w / 2 - 0.04), d / 2 + 0.06, top), 0.065, 0.06, Y, tint)
        beam(m, rng, (sx * (w / 2 - 0.04), -d / 2 + 0.06, 0.14), (sx * (w / 2 - 0.04), d / 2 - 0.06, 0.14), 0.04, 0.04, X, tint)
        if v:
            beam(m, rng, (sx * (w / 2 - 0.03), -d / 2, h + 0.27), (sx * (w / 2 - 0.03), d / 2, h + 0.27), 0.08, 0.05, UP, tint)
            R.ball(m, V((sx * (w / 2 - 0.04), d / 2 + 0.06, top + 0.04)), 0.05, mulc(C(tint), 1.1), "planks", 1.0, 2)
    boards(m, rng, w, d, h, 0.04, 3, X, (OAK, GREY, OAK))
    if v == 0:
        for z in (0.68, 0.9):
            beam(m, rng, (-w / 2 + 0.06, d / 2 - 0.03, z), (w / 2 - 0.06, d / 2 - 0.02, z), 0.08, 0.03, Y, tint)
    else:
        for k in range(4):
            x = (k - 1.5) * (w - 0.1) / 4
            beam(m, rng, (x, d / 2 - 0.0, h + 0.05), (x, d / 2 + 0.07, 1.38), (w - 0.1) / 4 - 0.01, 0.035, Y, [tint, "#6a5444"][k % 2])
        beam(m, rng, (-w / 2, d / 2 + 0.07, 1.4), (w / 2, d / 2 + 0.07, 1.4), 0.1, 0.06, Y, tint)
        # The fur: draped over the seat and up the back.
        n = 6
        grid = []
        for j in range(9):
            row = []
            for i in range(n + 1):
                x = (i / n - 0.5) * (w - 0.02)
                t = j / 8
                if t < 0.45:
                    p = V((x, -d / 2 - 0.03 + t / 0.45 * (d - 0.02), h + 0.03 + 0.02 * math.sin(math.pi * i / n)))
                else:
                    p = V((x, d / 2 - 0.02 + (t - 0.45) * 0.1, h + 0.03 + (t - 0.45) / 0.55 * 0.8))
                if j == 0:
                    p.z -= 0.12
                row.append(p + V((0, 0, 0.01 * noise.noise(p * 7))))
            grid.append(row)
        c = C("#7a6650")
        sheet(m, grid, "hide", lambda co, t: mulc(c, 0.85 + 0.4 * noise.noise(co * 5)), 0.8, outward=lambda q: (UP - Y).normalized())
    return m


def gen_bench(rng, v):
    """A long split-log bench on stake legs."""
    m = M()
    w = 1.8
    for sx in (-1, 1):
        for sy in (-1, 1):
            S3.post(m, rng, (sx * (w / 2 - 0.15) + sx * 0.06, sy * 0.15, 0.0), (sx * (w / 2 - 0.15), sy * 0.07, 0.42), 0.035)
    log_between(m, rng, (-w / 2, 0, 0.44), (w / 2, 0, 0.44), 0.16, "bark_dead", segs=3, sag=0.0, sides=10)
    beam(m, rng, (-w / 2 + 0.02, 0, 0.6), (w / 2 - 0.02, 0, 0.6), 0.3, 0.04, UP, "#c4b49c", wear=0.9)
    return m


def gen_stool(rng, v):
    m = M()
    for k in range(3):
        a = k * math.tau / 3 + 0.3
        d = V((math.cos(a), math.sin(a), 0))
        S3.post(m, rng, d * 0.2, d * 0.1 + UP * 0.44, 0.025)
    lathe(m, (0, 0, 0.42), [(0, 0), (0.19, 0), (0.2, 0.05), (0, 0.055)], weathered(rng, OAK, 0.0), "planks", n=14)
    return m


def gen_bed(rng, v):
    """v0 a plank bed with a straw mattress, pillow and woollen blanket, v1 a low pallet of furs."""
    m = M()
    w, d = 1.1, 2.1
    if v == 0:
        tint = WALNUT
        for sx in (-1, 1):
            for sy, h in ((-1, 0.55), (1, 1.05)):
                beam(m, rng, (sx * (w / 2), sy * (d / 2), 0), (sx * (w / 2), sy * (d / 2), h), 0.09, 0.09, Y, tint)
                R.ball(m, V((sx * w / 2, sy * d / 2, h + 0.03)), 0.05, C(tint), "planks", 1.0, 1)
            beam(m, rng, (sx * w / 2, -d / 2, 0.32), (sx * w / 2, d / 2, 0.32), 0.18, 0.06, X, tint)
        for sy, top in ((-1, 0.5), (1, 0.98)):
            for k in range(3):
                z = 0.2 + k * (top - 0.2) / 2.5
                beam(m, rng, (-w / 2, sy * d / 2, z), (w / 2, sy * d / 2, z), 0.12 if k < 2 else 0.16, 0.05, Y, tint)
        boards(m, rng, w, d, 0.3, 0.03, 6, Y)
        # Mattress: a stuffed sack.
        n = 8
        grid = [[V(((i / n - 0.5) * (w - 0.1), -d / 2 + 0.06 + j / 10 * (d - 0.12), 0.33 + 0.12 * math.sin(math.pi * i / n) ** 0.5 + 0.015 * noise.noise(V((i, j, 3))))) for i in range(n + 1)] for j in range(11)]
        sheet(m, grid, "canvas", lambda co, t: mulc(C("#c4b088"), 0.8 + 0.25 * noise.noise(co * 3)), 0.6, outward=lambda q: UP)
        # Pillow.
        lathe(m, (-0.3, d / 2 - 0.3, 0.5), [(0, 0), (0.08, 0.02), (0.11, 0.15), (0.11, 0.45), (0.08, 0.58), (0, 0.6)], weathered(rng, "#d4c8ac", 0), "canvas", n=9, axis=X, bump=0.12, seed=rng.uniform(0, 9))
        # Blanket: woollen, striped, its end hanging over the foot.
        F.cloth(m, rng, [[V(((i / 6 - 0.5) * (w + 0.12), -d / 2 - 0.04 + j / 7 * 1.45, (0.47 + 0.04 * math.sin(math.pi * i / 6) if 0.1 < i / 6 < 0.9 else 0.3) if j > 0 else 0.22)) for i in range(7)] for j in range(8)], "#7a3a2c", out=lambda c: UP)
    else:
        for k in range(3):
            log_between(m, rng, (-w / 2 - 0.1, -d / 2 + 0.2 + k * (d - 0.4) / 2, 0.08), (w / 2 + 0.1, -d / 2 + 0.2 + k * (d - 0.4) / 2, 0.08), 0.08, "bark_dead", segs=2, sag=0.0, sides=7)
        boards(m, rng, w, d, 0.2, 0.03, 5, Y, (GREY, PALE))
        fur(m, rng, (0, 0, 0.2), 0.05, w / 2 + 0.12, d / 2 + 0.1, "#6c5a48", 0.08)
        fur(m, rng, (0.08, -0.2, 0.28), -0.15, w / 2 - 0.05, d / 2 - 0.35, "#9a8a74", 0.06)
        lathe(m, (-0.3, d / 2 - 0.3, 0.3), [(0, 0), (0.07, 0.02), (0.1, 0.15), (0.1, 0.45), (0.07, 0.58), (0, 0.6)], weathered(rng, "#a49478", 0), "canvas", n=9, axis=X, bump=0.12, seed=rng.uniform(0, 9))
    return m


def gen_shelf(rng, v):
    """A wall shelf on brackets with jars, pots and a bundle of herbs: its back on y 0, at z 1.3."""
    m = M()
    w = 1.4
    z = 1.35
    for zz in (z, z + 0.45):
        beam(m, rng, (-w / 2, -0.14, zz), (w / 2, -0.14, zz), 0.26, 0.04, UP, OAK)
        for sx in (-1, 1):
            beam(m, rng, (sx * (w / 2 - 0.15), -0.02, zz - 0.25), (sx * (w / 2 - 0.15), -0.02, zz - 0.02), 0.04, 0.04, Y, DARK)
            beam(m, rng, (sx * (w / 2 - 0.15), -0.02, zz - 0.22), (sx * (w / 2 - 0.15), -0.22, zz - 0.03), 0.04, 0.035, X, DARK)
    for k, x in enumerate((-0.55, -0.38, -0.2, 0.05, 0.3, 0.5)):
        jar(m, rng, V((x, -0.14, z + 0.02)), rng.uniform(0.8, 1.2), rng.choice(["#7c6450", "#8a5a3a", "#5a5a4a", "#9a8a6a"]))
    for x in (-0.5, -0.1):
        jug(m, rng, V((x, -0.14, z + 0.47)), 0.9)
    bowl(m, rng, V((0.2, -0.14, z + 0.47)), 0.1, "#8c3a2a")
    S3.book(m, rng, V((0.5, -0.14, z + 0.47)), 0.3, 0.8)
    for x in (-0.3, 0.1, 0.45):
        S3.herb_bundle(m, rng, V((x, -0.2, z - 0.04)), 0.22)
    return m


def books_row(m, rng, x0, x1, y, z, depth=0.22):
    x = x0
    while x < x1 - 0.03:
        t = rng.uniform(0.03, 0.07)
        h = rng.uniform(0.2, 0.3)
        lean = rng.uniform(-0.05, 0.05) if rng.random() < 0.2 else 0.0
        if rng.random() < 0.08:
            x += 0.05
            continue
        place(m, _bm_box((t / 2 - 0.002, depth / 2 * rng.uniform(0.8, 1.0), h / 2), 0.004, 1), "detail", V((x + t / 2, y, z + h / 2)), (0, lean, 0),
              S3.wooden(rng.choice(["#5a2c20", "#3a3a2a", "#2e3a4a", "#5a4a2a", "#4a2a2a", "#6a5a3a"])))
        x += t
    if rng.random() < 0.6:
        S3.book(m, rng, V((x1 - 0.12, y, z + 0.005)), 0.0, 0.7)


def gen_bookcase(rng, v):
    m = M()
    w, d, h = 1.2, 0.36, 2.1
    for sx in (-1, 1):
        beam(m, rng, (sx * w / 2, 0, 0), (sx * w / 2, 0, h), 0.06, d, X, WALNUT)
    beam(m, rng, (-w / 2 - 0.04, 0, h), (w / 2 + 0.04, 0, h), d + 0.05, 0.06, UP, WALNUT)
    place(m, _bm_box((w / 2, 0.01, h / 2), 0), "planks", V((0, d / 2 - 0.01, h / 2)), col=C("#5a4a3c"), uv=1.0)
    for k, z in enumerate((0.06, 0.55, 1.05, 1.55)):
        beam(m, rng, (-w / 2, 0, z), (w / 2, 0, z), d, 0.035, UP, WALNUT)
        if k < 4:
            books_row(m, rng, -w / 2 + 0.04, w / 2 - 0.04, 0.02, z + 0.018)
    jar(m, rng, V((0.4, 0.0, 1.57)), 0.8)
    candle_on(m, rng, V((-0.4, -0.05, h + 0.03)), 0.1)
    return m


def gen_cupboard(rng, v):
    """A dresser: closed doors below, open shelves with plates above."""
    m = M()
    w, d, h = 1.3, 0.48, 1.9
    tint = "#6a5848"
    for sx in (-1, 1):
        beam(m, rng, (sx * w / 2, 0, 0), (sx * w / 2, 0, 0.9), 0.06, d, X, tint)
        beam(m, rng, (sx * w / 2, 0.1, 0.9), (sx * w / 2, 0.1, h), 0.05, d - 0.2, X, tint)
    place(m, _bm_box((w / 2, 0.01, h / 2), 0), "planks", V((0, d / 2 - 0.01, h / 2)), col=C("#5a4a3c"), uv=1.0)
    beam(m, rng, (-w / 2 - 0.04, 0, 0.92), (w / 2 + 0.04, 0, 0.92), d + 0.06, 0.05, UP, tint)
    beam(m, rng, (-w / 2 - 0.03, 0.1, h), (w / 2 + 0.03, 0.1, h), d - 0.15, 0.05, UP, tint)
    for sx in (-1, 1):  # the doors
        for k in range(3):
            x = sx * (0.04 + (k + 0.5) * (w / 2 - 0.08) / 3)
            beam(m, rng, (x, -d / 2 + 0.01, 0.08), (x, -d / 2 + 0.01, 0.86), (w / 2 - 0.08) / 3 - 0.006, 0.03, -Y, [tint, "#7a6654", tint][k])
        for z in (0.2, 0.74):
            S3.strip(m, [(sx * 0.06, -d / 2 - 0.006, z), (sx * 0.4, -d / 2 - 0.006, z)], 0.02, "metal_iron", ironwork, 0.004, side=UP)
        R.ball(m, V((sx * 0.08, -d / 2 - 0.02, 0.5)), 0.022, IRON, "metal_iron", 1.0, 1)
    beam(m, rng, (-w / 2, -d / 2 + 0.01, 0.04), (w / 2, -d / 2 + 0.01, 0.04), 0.08, 0.035, -Y, tint)
    for z in (1.25, 1.6):
        beam(m, rng, (-w / 2, 0.1, z), (w / 2, 0.1, z), d - 0.2, 0.03, UP, tint)
    for k in range(4):  # plates stood on edge
        x = -0.45 + k * 0.3
        lathe(m, (x, 0.15, 1.39), [(0, 0), (0.12, 0.0), (0.13, 0.02), (0.06, 0.012)], lambda co, n: C("#b4a48a"), "detail", n=14, axis=(-Y + UP * 0.25).normalized())
    for x in (-0.4, 0.0, 0.4):
        jug(m, rng, V((x, 0.08, 1.615)), 0.8, rng.choice(["#8a5a3a", "#6a6a5a"]))
    bowl(m, rng, V((-0.35, -0.05, 0.945)), 0.12, "#b08a3a")
    bread(m, rng, V((0.1, -0.05, 0.975)))
    mug(m, rng, V((0.4, -0.08, 0.945)))
    return m


def gen_chest(rng, v):
    """An iron-bound storage chest."""
    m = M()
    w, d, h = 1.0, 0.56, 0.5
    for k in range(4):
        z = (k + 0.5) * h / 4
        for sy in (-1, 1):
            beam(m, rng, (-w / 2, sy * d / 2, z), (w / 2, sy * d / 2, z), h / 4 - 0.008, 0.04, V((0, sy, 0)), ["#6c5644", "#7a6450"][k % 2])
    for sx in (-1, 1):
        place(m, _bm_box((0.02, d / 2, h / 2), 0.005), "planks", V((sx * w / 2, 0, h / 2)), col=C("#6c5644"))
    lathe(m, (-w / 2 - 0.01, 0, h), [(d / 2, 0), (d / 2 + 0.005, w * 0.0), (d / 2 + 0.005, w + 0.02), (d / 2, w + 0.02)], lambda co, n: mulc(C("#7a6450"), 0.8 + 0.3 * noise.noise(co * 5)), "planks", n=10, axis=X)
    for x in (-w / 2 + 0.12, 0.0, w / 2 - 0.12):
        for sy in (-1, 1):
            S3.strip(m, [(x, sy * (d / 2 + 0.01), 0.0), (x, sy * (d / 2 + 0.01), h)], 0.03, "metal_iron", ironwork, 0.006, side=V((0, sy, 0)))
        S3.strip(m, [(x, -d / 2 - 0.012, h) if a == 0 else (x, -math.cos(a) * (d / 2 + 0.012), h + math.sin(a) * (d / 2 + 0.012)) for a in [k * math.pi / 8 for k in range(9)]], 0.03, "metal_iron", ironwork, 0.006, side=X)
    place(m, _bm_box((0.06, 0.02, 0.07), 0.006), "metal_iron", V((0, -d / 2 - 0.03, h - 0.02)), col=C("#3a3634"))
    for sx in (-1, 1):
        ring = [V((sx * (w / 2 + 0.03), math.cos(a) * 0.06, h * 0.65 - math.sin(a) * 0.06)) for a in [j * math.pi / 6 for j in range(7)]]
        tube(m, ring, [0.009] * 7, "metal_iron", sides=5, colfn=ironwork)
    return m


def gen_wardrobe(rng, v):
    m = M()
    w, d, h = 1.2, 0.6, 2.1
    tint = "#5e4c3e"
    for sx in (-1, 1):
        beam(m, rng, (sx * w / 2, 0, 0), (sx * w / 2, 0, h), 0.08, d, X, tint)
    place(m, _bm_box((w / 2, 0.01, h / 2), 0), "planks", V((0, d / 2 - 0.01, h / 2)), col=C("#4a3c30"), uv=1.0)
    beam(m, rng, (-w / 2 - 0.06, 0, h + 0.03), (w / 2 + 0.06, 0, h + 0.03), d + 0.1, 0.08, UP, tint)
    beam(m, rng, (-w / 2 - 0.02, 0, 0.06), (w / 2 + 0.02, 0, 0.06), d + 0.04, 0.12, UP, tint)
    for sx in (-1, 1):
        for k in range(3):
            x = sx * (0.02 + (k + 0.5) * (w / 2 - 0.06) / 3)
            beam(m, rng, (x, -d / 2 + 0.01, 0.13), (x, -d / 2 + 0.01, h - 0.03), (w / 2 - 0.06) / 3 - 0.006, 0.03, -Y, [tint, "#6e5a48", tint][k])
        for z in (0.45, 1.05, 1.7):
            beam(m, rng, (sx * 0.05, -d / 2 - 0.015, z), (sx * (w / 2 - 0.04), -d / 2 - 0.015, z), 0.08, 0.025, -Y, "#4e3e32")
        R.ball(m, V((sx * 0.07, -d / 2 - 0.04, 1.1)), 0.025, IRON, "metal_iron", 1.0, 1)
        for z in (0.35, 1.8):
            S3.strip(m, [(sx * (w / 2 - 0.02), -d / 2 - 0.02, z), (sx * (w / 2 - 0.3), -d / 2 - 0.02, z)], 0.025, "metal_iron", ironwork, 0.004, side=UP)
    # A carved crest: a stag's antlers on top.
    L.antlers(m, rng, (0, -0.05, h + 0.08), 0.0, 0.45)
    return m


def gen_desk(rng, v):
    """A writing desk: an open book, ink, quill, candles, a map pinned, a stack of books."""
    m = M()
    w, d, h = 1.3, 0.7, 0.78
    legs(m, rng, w, d, h - 0.04, 0.04, WALNUT, 0.0)
    boards(m, rng, w + 0.06, d + 0.04, h, 0.045, 3)
    for k in range(2):  # drawers under the right
        z = h - 0.14 - k * 0.0
        place(m, _bm_box((0.24, d / 2 - 0.04, 0.09), 0.01), "planks", V((0.35, 0, h - 0.13)), col=C("#6a5444"))
        R.ball(m, V((0.35, -d / 2 + 0.02, h - 0.13)), 0.02, C("#3a3028"), "metal_iron", 1.0, 1)
    S3.book(m, rng, V((-0.1, -0.08, h + 0.003)), 0.1, 1.2)
    place(m, _bm_cyl(0.03, 0.05, 8, 0.025, 0.004), "gloss_glass", V((0.22, 0.12, h + 0.025)), col=C("#1a1a22"))
    tube(m, [V((0.22, 0.12, h + 0.04)), V((0.28, 0.2, h + 0.28))], [0.004, 0.002], "detail", sides=4, colfn=lambda f, th, co: C("#d8d0c0"))
    for k in range(4):
        card(m, V((0.22, 0.12, h + 0.08)) + V((0.06, 0.08, 0.24)) * (k / 4), V((0.06, 0.08, 0.24)).normalized(), X, 0.07, 0.05, "twigs", C("#e0d8c8"), segs=1)
    for k in range(4):
        place(m, _bm_box((0.11 - k * 0.005, 0.15, 0.025), 0.004, 1), "detail", V((-0.48, 0.16, h + 0.027 + k * 0.05)), (0, 0, rng.uniform(-0.2, 0.2)),
              S3.wooden(rng.choice(["#5a2c20", "#2e3a4a", "#4a2a2a", "#5a4a2a"])))
    for x, hh in ((0.45, 0.16), (0.52, 0.1)):
        place(m, _bm_cyl(0.05, 0.012, 10, 0.05, 0.003), "metal_iron", V((x, 0.15, h + 0.006)), col=C("#6a5a40"))
        candle_on(m, rng, V((x, 0.15, h + 0.012)), hh)
    # Paper and a rolled map.
    sheet(m, [[V((0.1 + i * 0.12, -0.3 + j * 0.15, h + 0.003)) for i in range(3)] for j in range(2)], "detail", lambda co, t: C("#d4c8a4"), outward=lambda q: UP)
    tube(m, [V((-0.55, -0.2, h + 0.03)), V((-0.2, -0.28, h + 0.03))], [0.028, 0.028], "canvas", sides=8, colfn=lambda f, th, co: C("#c8b890"), cap0="flat", cap1="flat")
    return m


# ================================================================ lights

def gen_candelabra(rng, v):
    """A standing iron candlestand with five candles."""
    m = M()
    for k in range(3):
        a = k * math.tau / 3
        d = V((math.cos(a), math.sin(a), 0))
        tube(m, [d * 0.22, d * 0.12 + UP * 0.08, UP * 0.18], [0.014, 0.014, 0.016], "metal_iron", sides=5, colfn=ironwork)
    tube(m, [UP * 0.15, UP * 0.8, UP * 1.45], [0.02, 0.017, 0.015], "metal_iron", sides=6, colfn=ironwork)
    for k in range(5):
        if k == 4:
            top = UP * 1.5
        else:
            a = k * math.tau / 4 + 0.4
            d = V((math.cos(a), math.sin(a), 0))
            top = d * 0.22 + UP * 1.38
            tube(m, [UP * 1.3, d * 0.12 + UP * 1.28, top - UP * 0.04], [0.01] * 3, "metal_iron", sides=5, colfn=ironwork)
        place(m, _bm_cyl(0.035, 0.015, 8, 0.04, 0.003), "metal_iron", top, col=IRON)
        candle_on(m, rng, top + UP * 0.007, rng.uniform(0.1, 0.18), 0.02)
    return m


def gen_candles(rng, v):
    """A cluster of candles melted onto a flat stone."""
    m = M()
    S3.stone(m, rng, (0, 0, 0.05), (0.26, 0.2, 0.05), 0.3, None, 0.3, 0.04, 0.03)
    for k in range(9):
        a = rng.uniform(0, math.tau)
        r = rng.uniform(0, 0.17)
        candle_on(m, rng, V((math.cos(a) * r, math.sin(a) * r * 0.8, 0.1)), rng.uniform(0.05, 0.28), rng.uniform(0.018, 0.034))
    for k in range(10):
        R.ball(m, V((rng.uniform(-0.22, 0.22), rng.uniform(-0.17, 0.17), 0.1)), 0.025, C("#d8ccaa"), "detail", 0.3, 1)
    return m


def gen_torch(rng, v):
    """A wall torch in an iron bracket: its back on y 0, the flame at about 2 m."""
    m = M()
    place(m, _bm_box((0.06, 0.012, 0.14), 0.004), "metal_iron", V((0, -0.012, 1.6)), col=IRON)
    nail(m, (0, -0.026, 1.7), -Y)
    nail(m, (0, -0.026, 1.5), -Y)
    tube(m, [V((0, -0.02, 1.58)), V((0, -0.16, 1.62)), V((0, -0.2, 1.72))], [0.012] * 3, "metal_iron", sides=5, colfn=ironwork)
    S3.hoop(m, V((0, -0.22, 1.74)), 0.045, 0.03, 10, IRON, (UP - Y * 0.4).normalized(), 0.005)
    tube(m, [V((0, -0.18, 1.55)), V((0, -0.25, 1.82))], [0.025, 0.035], "bark_dead", sides=7, colfn=lambda f, th, co: C("#5a4a3a"), cap1="flat")
    S3.cord(m, V((0, -0.245, 1.8)), (UP - Y * 0.25).normalized(), 0.04, 4, 0.012, "#3a2c20")
    flame_bowl(m, rng, V((0, -0.26, 1.86)), 0.07)
    return m


def gen_lantern_post(rng, v):
    """A post with an arm and a lantern hanging from it."""
    m = M()
    S3.stone(m, rng, (0, 0, 0.12), (0.22, 0.22, 0.12), 0.2, None, 0.4, 0.04, 0.02)
    beam(m, rng, (0, 0, 0.2), (0, 0, 2.5), 0.14, 0.14, Y, "#6a584a")
    beam(m, rng, (0, 0, 2.38), (0, -0.7, 2.38), 0.1, 0.1, UP, "#6a584a")
    beam(m, rng, (0, -0.05, 1.95), (0, -0.45, 2.34), 0.07, 0.07, X, "#6a584a")
    tube(m, [V((0, -0.62, 2.33)), V((0, -0.62, 2.08))], [0.008, 0.008], "metal_iron", sides=4, colfn=ironwork)
    L.lantern(m, rng, (0, -0.62, 1.93), 1.1)
    return m


def gen_brazier(rng, v):
    """An iron bowl of coals on three legs."""
    m = M()
    for k in range(3):
        a = k * math.tau / 3
        d = V((math.cos(a), math.sin(a), 0))
        tube(m, [d * 0.34, d * 0.3 + UP * 0.35, d * 0.22 + UP * 0.72], [0.022, 0.02, 0.022], "metal_iron", sides=6, colfn=ironwork)
        R.ball(m, d * 0.34 + UP * 0.02, 0.035, IRON, "metal_iron", 0.7, 1)
    lathe(m, (0, 0, 0.62), [(0, 0), (0.15, 0.0), (0.3, 0.1), (0.36, 0.22), (0.34, 0.23), (0.28, 0.13)], iron(C("#2a2a2c")), "metal_iron", n=16)
    S3.coals(m, rng, V((0, 0, 0.76)), (0.24, 0.24, 0.06), 14, 0.06, 0.7)
    flame_bowl(m, rng, V((0, 0, 0.8)), 0.14)
    return m


def gen_chandelier(rng, v):
    """A hanging wheel of candles on chains: hangs from z 3 (under the roof) down to about 2.2."""
    m = M()
    z = 2.3
    tube(m, [V((math.cos(a) * 0.55, math.sin(a) * 0.55, z)) for a in [k * math.tau / 16 for k in range(17)]], [0.04] * 17, "planks", sides=6, colfn=lambda f, th, co: C("#5a4838"))
    S3.hoop(m, V((0, 0, z - 0.03)), 0.57, 0.05, 16, IRON, UP, 0.006)
    for k in range(3):
        a = k * math.tau / 3
        d = V((math.cos(a), math.sin(a), 0))
        tube(m, [d * 0.55 + UP * z, UP * 3.0], [0.008, 0.008], "metal_iron", sides=4, colfn=ironwork)
        tube(m, [d * 0.55 + UP * z, -d * 0.55 + UP * z], [0.02, 0.02], "planks", sides=5, colfn=lambda f, th, co: C("#5a4838"))
    for k in range(8):
        a = k * math.tau / 8 + 0.2
        candle_on(m, rng, V((math.cos(a) * 0.55, math.sin(a) * 0.55, z + 0.035)), rng.uniform(0.08, 0.16), 0.022)
    return m


def gen_fireplace(rng, v):
    """A stone fireplace with its chimney (its back on y 0.4), a fire, a pot on a hook, logs beside."""
    m = M()
    F.hearth(m, rng, (0, 0.3, 0), 0.0, 3.6, 1.0)
    flame_bowl(m, rng, V((0, -0.1, 0.1)), 0.2)
    S3.coals(m, rng, V((0, -0.1, 0.05)), (0.3, 0.3, 0.06), 12, 0.06, 0.8)
    tube(m, [V((-0.35, -0.1, 0.95)), V((0.0, -0.1, 0.95)), V((0.0, -0.1, 0.75))], [0.012] * 3, "metal_iron", sides=5, colfn=ironwork)
    S3.pot(m, V((0.0, -0.1, 0.4)), 0.16, C("#5a4a2a"))
    for k in range(5):
        billet(m, rng, V((0.75 + (k % 2) * 0.08, -0.2 + (k // 2) * 0.0 + k * 0.03, 0.08 + (k // 2) * 0.15)), 0.1 + k * 0.2, 0.07, 0.38)
    return m


def gen_firepit(rng, v):
    """A ring of stones round a fire."""
    m = M()
    for k in range(11):
        a = k * math.tau / 11
        S3.stone(m, rng, (math.cos(a) * 0.62, math.sin(a) * 0.62, 0.08), (0.13, 0.1, 0.09), a, None, 0.3, 0.05, 0.1)
    for k in range(4):
        a = k * math.tau / 4 + 0.3
        S3.char_log(m, rng, V((math.cos(a) * 0.4, math.sin(a) * 0.4, 0.06)), V((math.cos(a) * 0.05, math.sin(a) * 0.05, 0.22)), 0.05)
    S3.coals(m, rng, V((0, 0, 0.04)), (0.35, 0.35, 0.06), 16, 0.06, 0.8)
    flame_bowl(m, rng, V((0, 0, 0.12)), 0.18)
    return m


# ================================================================ decoration

RUGS = [("rug", None), ("rug", "#8a6a52"), ("hide", "#7a6650")]


def gen_rug(rng, v):
    """v0 a woven rug, v1 a long runner, v2 a bear skin."""
    m = M()
    if v < 2:
        w, d = (1.3, 2.0) if v == 0 else (0.85, 2.8)
        n = 8
        grid = [[V(((i / n - 0.5) * w, (j / n - 0.5) * d, 0.012 + 0.006 * noise.noise(V((i * 0.7, j * 0.7, v))))) for i in range(n + 1)] for j in range(n + 1)]
        tint = C("#e8e0d4") if v == 0 else C("#c8b4a0")
        sheet(m, grid, "rug", lambda co, t: mulc(tint, 0.9 + 0.12 * noise.noise(co * 3)), 1.0, outward=lambda q: UP)
        # UVs of the sheet are in metres; the rug texture wants 0..1 across: fix them on the faces just added.
        for k, f in enumerate(m.faces):
            ids, uvs = f[0], f[1]
            m.faces[k] = (ids, [((m.verts[i].x / w + 0.5), (m.verts[i].y / d + 0.5)) for i in ids], f[2], f[3], f[4])
        for sy in (-1, 1):  # fringes
            for k in range(int(w / 0.03)):
                x = -w / 2 + (k + 0.5) * 0.03
                tube(m, [V((x, sy * d / 2, 0.01)), V((x + rng.gauss(0, 0.01), sy * (d / 2 + 0.06), 0.004))], [0.004, 0.003], "detail", sides=3, colfn=lambda f, th, co: C("#c8bca0"))
    else:
        s = rng.uniform(0, 30)
        n = 10
        grid = []
        for j in range(n + 1):
            row = []
            for i in range(n + 1):
                u, t = i / n * 2 - 1, j / n
                body = 0.42 * (1 - 0.35 * (2 * t - 1) ** 2)
                limb = 0.6 * max(math.exp(-((t - 0.22) / 0.07) ** 2), math.exp(-((t - 0.72) / 0.07) ** 2))
                hw = body + limb * abs(u) ** 2
                head = math.exp(-((t - 1.0) / 0.12) ** 2) * 0.12
                row.append(V((u * (hw - head), (t - 0.5) * 2.1, 0.02 + 0.04 * (1 - abs(u) ** 3) + 0.01 * noise.noise(V((u * 3, t * 5, s))))))
            grid.append(row)
        sheet(m, grid, "hide", lambda co, t: mulc(C("#8a7058"), 0.8 + 0.4 * noise.noise(co * 5)), 0.8, outward=lambda q: UP)
        R.ball(m, V((0, 1.12, 0.1)), 0.19, C("#6a5440"), "hide", 0.7, 2)
        R.ball(m, V((0, 1.32, 0.07)), 0.09, C("#3e3026"), "hide", 0.7, 2)
        R.ball(m, V((0, 1.41, 0.08)), 0.03, C("#141010"), "detail", 0.8, 1)
        for sx in (-1, 1):
            R.ball(m, V((sx * 0.14, 1.03, 0.2)), 0.05, C("#3e3026"), "hide", 0.8, 1)
            R.ball(m, V((sx * 0.07, 1.22, 0.16)), 0.016, C("#0a0808"), "gloss_glass", 1.0, 1)
    return m


def gen_banner(rng, v):
    """A hanging banner on a pole: its back on y 0, the top at 2.7 m. v0 red, v1 green."""
    m = M()
    tint = [RED, GREEN][v]
    tube(m, [V((-0.55, -0.06, 2.7)), V((0.55, -0.06, 2.7))], [0.025, 0.025], "bark_dead", sides=6, colfn=lambda f, th, co: C("#5a4838"), cap0="flat", cap1="flat")
    for sx in (-1, 1):
        R.ball(m, V((sx * 0.58, -0.06, 2.7)), 0.035, C("#8a6a3a"), "metal_iron", 1.0, 1)
        tube(m, [V((sx * 0.45, -0.06, 2.7)), V((0, -0.02, 2.95))], [0.005] * 2, "bark_dead", sides=3, colfn=lambda f, th, co: C("#8a7248"))
    nail(m, (0, -0.02, 2.95), -Y, 0.02)
    F2.standard(m, rng, (-0.48, -0.08, 2.68), 0.96, 1.7, tint, torn=0.05, sway=0.03, device=True)
    return m


def gen_barrels(rng, v):
    m = M()
    barrel(m, rng, (-0.35, 0, 0), 0.3, 0.85)
    barrel(m, rng, (0.3, 0.15, 0), 0.28, 0.75, tint="#94806a")
    barrel(m, rng, (0.0, -0.32, 0.27), 0.25, 0.7, axis=X, tint="#8a7a66")
    barrel(m, rng, (-0.35, 0, 0.86), 0.2, 0.45, lid=False, tint="#a89480")
    return m


def gen_crates(rng, v):
    m = M()
    crate(m, rng, (-0.3, 0, 0), 0.32, 0.1)
    crate(m, rng, (0.38, 0.1, 0), 0.28, -0.25)
    crate(m, rng, (-0.25, 0.05, 0.66), 0.25, 0.5, lid=False)
    apples(m, rng, V((-0.25, 0.05, 0.85)), 9)
    sack(m, rng, (0.35, -0.45, 0), 0.8, True)
    return m


def gen_sacks(rng, v):
    m = M()
    for k, (x, y) in enumerate(((-0.3, 0.1), (0.15, 0.2), (0.0, -0.2), (0.45, -0.1))):
        sack(m, rng, (x, y, 0), rng.uniform(0.85, 1.1), k == 3, rng.choice(["#b4a284", "#a49274", "#c0ae90"]))
    sack(m, rng, (-0.1, 0.12, 0.55), 0.8, True)
    return m


def gen_firewood(rng, v):
    """Split wood stacked between two posts under a little roof of boards."""
    m = M()
    w = 1.5
    for sx in (-1, 1):
        for sy in (-1, 1):
            S3.post(m, rng, (sx * w / 2, sy * 0.25, 0.0), (sx * w / 2, sy * 0.25, 1.3 + sy * 0.1), 0.04)
    for k in range(3):
        beam(m, rng, (-w / 2 - 0.15, -0.35 + k * 0.32, 1.25 + k * 0.1 + 0.05), (w / 2 + 0.15, -0.35 + k * 0.32, 1.25 + k * 0.1 + 0.05), 0.3, 0.03, (UP - Y * 0.3).normalized(), GREY)
    for row in range(7):
        n = 9
        for k in range(n):
            x = -w / 2 + 0.1 + (k + 0.5 * (row % 2)) * (w - 0.2) / n
            if x > w / 2 - 0.08:
                continue
            billet(m, rng, V((x, -0.2, 0.08 + row * 0.15)), math.pi / 2 + rng.uniform(-0.1, 0.1), 0.075, 0.48)
    return m


def plaque(m, rng, z, w=0.36, h=0.46):
    lathe(m, (0, -0.01, z), [(0, 0), (w / 2, 0), (w / 2 + 0.01, 0.03), (0, 0.035)], lambda co, n: mulc(C("#5a4636"), 0.8 + 0.3 * noise.noise(co * 6)), "planks", n=10, axis=-Y)
    nail(m, (0, -0.05, z + h * 0.3), -Y)


def gen_trophy(rng, v):
    """Wall trophies (back on y 0, at about 2 m): v0 stag antlers on a skull, v1 a wolf skull."""
    m = M()
    plaque(m, rng, 2.0, 0.42 if v == 0 else 0.34)
    if v == 0:
        L.beast(m, rng, (0, -0.14, 1.98), 0.8, V((0, -1, -0.6)).normalized(), -0.3, fangs=False)
        L.antlers(m, rng, (0, -0.1, 2.08), 0.0, 1.05)
    else:
        L.beast(m, rng, (0, -0.15, 1.98), 0.95, V((0, -1, -0.3)).normalized(), -0.2)
        for sx in (-1, 1):
            tube(m, [V((sx * 0.1, -0.06, 2.12)), V((sx * 0.13, -0.07, 1.8)), V((sx * 0.1, -0.09, 1.65))], [0.012] * 3, "detail", sides=4, colfn=lambda f, th, co: C("#7a6448"))
        for k in range(3):
            R.ball(m, V(((k - 1) * 0.07, -0.08, 1.66 - abs(k - 1) * 0.03)), 0.022, C("#d8ccb0"), "bone", 1.3, 1)
    return m


def gen_weapon_rack(rng, v):
    """A rack with spears, swords and a bow leaning in it."""
    m = M()
    w = 1.4
    for sx in (-1, 1):
        beam(m, rng, (sx * w / 2, 0.1, 0), (sx * w / 2, 0.1, 1.5), 0.08, 0.08, Y, DARK)
        beam(m, rng, (sx * w / 2, -0.2, 0), (sx * w / 2, 0.1, 0.0), 0.08, 0.06, X, DARK)
    beam(m, rng, (-w / 2, 0.1, 1.35), (w / 2, 0.1, 1.35), 0.08, 0.06, Y, DARK)
    beam(m, rng, (-w / 2, -0.05, 0.3), (w / 2, -0.05, 0.3), 0.18, 0.05, UP, DARK)
    for k in range(5):
        x = -0.5 + k * 0.25
        if k % 2 == 0:
            F2.spear(m, rng, (x, -0.06, 0.32), (x + 0.02, 0.06, 2.1), 0.018)
        else:
            F2.sword(m, rng, (x, 0.02, 1.22), (0.01, -0.08, -1), up=(0, -1, 0), ln=0.85)
    F2.shield(m, rng, (0.0, -0.18, 0.55), V((0, -1, 0.15)).normalized(), 0.36, "#5a3a2c")
    return m


def gen_shields(rng, v):
    """Two shields crossed with a sword on a wall (back on y 0, about 2 m)."""
    m = M()
    F2.sword(m, rng, (0, -0.05, 2.45), (0.0, 0.0, -1), up=(0, -1, 0), ln=1.0)
    for sx, tint in ((-1, RED), (1, BLUE)):
        F2.shield(m, rng, (sx * 0.32, -0.08, 2.0), V((sx * 0.25, -1, 0)).normalized(), 0.38, tint)
    nail(m, (0, -0.02, 2.2), -Y, 0.02)
    return m


def gen_pots(rng, v):
    """Clay pots and jars on the floor."""
    m = M()
    for k, (x, y, s) in enumerate(((-0.25, 0.05, 2.2), (0.15, 0.15, 1.6), (0.05, -0.22, 1.2), (0.38, -0.12, 1.0), (-0.42, -0.25, 0.9))):
        c = weathered(rng, rng.choice(["#9a6a4a", "#8a5a3a", "#a07a5a"]), 0.08)
        r = 0.08 * s
        lathe(m, (x, y, 0), [(0, 0), (r * 0.7, 0), (r * 1.1, r * 0.8), (r, r * 1.8), (r * 0.55, r * 2.3), (r * 0.62, r * 2.5), (r * 0.5, r * 2.45)], c, "detail", n=14)
    tube(m, [V((-0.32, 0.12, 0.33)), V((-0.2, -0.0, 0.34))], [0.004, 0.004], "detail", sides=3, colfn=lambda f, th, co: C("#8a7248"))
    return m


def gen_herb_rack(rng, v):
    """A frame of poles with herbs, garlic and mushrooms hanging to dry."""
    m = M()
    w = 1.6
    for sx in (-1, 1):
        for sy in (-1, 1):
            S3.post(m, rng, (sx * w / 2 + sx * 0.05, sy * 0.3, 0.0), (sx * w / 2, 0, 1.75), 0.035)
    for z in (1.7, 1.3):
        log_between(m, rng, (-w / 2 - 0.1, 0, z), (w / 2 + 0.1, 0, z), 0.025, "bark_dead", segs=2, sag=0.01, sides=6)
    for z in (1.7, 1.3):
        for k in range(6):
            x = -w / 2 + 0.15 + k * (w - 0.3) / 5 + rng.uniform(-0.04, 0.04)
            kind = rng.random()
            if kind < 0.6:
                S3.herb_bundle(m, rng, V((x, 0, z - 0.03)), rng.uniform(0.2, 0.3), tones=rng.choice([("#6f8a46", "#58743c"), ("#8a7a46", "#9a8a5a"), ("#7a6a8a", "#6a7a46")]))
            else:
                tube(m, [V((x, 0, z)), V((x, 0, z - 0.35))], [0.004, 0.004], "detail", sides=3, colfn=lambda f, th, co: C("#a89470"))
                for j in range(5):
                    R.ball(m, V((x + rng.gauss(0, 0.02), rng.gauss(0, 0.02), z - 0.1 - j * 0.055)), 0.03, C("#e0d8c4") if kind < 0.8 else C("#8a5a3a"), "detail", 0.9, 1)
    return m


def gen_cauldron(rng, v):
    """A cauldron hung from a tripod over a small fire."""
    m = M()
    for k in range(3):
        a = k * math.tau / 3 + 0.5
        d = V((math.cos(a), math.sin(a), 0))
        S3.post(m, rng, d * 0.75, UP * 1.55 + d * 0.04, 0.035)
    S3.cord(m, UP * 1.5, UP, 0.06, 5, 0.012)
    tube(m, [UP * 1.48, UP * 0.82], [0.008, 0.008], "metal_iron", sides=4, colfn=ironwork)
    S3.pot(m, V((0, 0, 0.35)), 0.3, C("#3a5a2a"), "glow_brew")
    for k in range(5):
        a = k * math.tau / 5
        S3.char_log(m, rng, V((math.cos(a) * 0.35, math.sin(a) * 0.35, 0.04)), V((math.cos(a) * 0.08, math.sin(a) * 0.08, 0.1)), 0.04)
    S3.coals(m, rng, V((0, 0, 0.04)), (0.25, 0.25, 0.06), 10, 0.05, 0.8)
    flame_bowl(m, rng, V((0, 0, 0.08)), 0.12)
    return m


def flowers_in(m, rng, at, spread, n, kinds=(("#f2f0e6", "#e8c030", 8, 0.05), ("#c83a2a", "#2a2020", 5, 0.05), ("#8a5ab4", "#e8d04a", 5, 0.03))):
    at = V(at)
    for k in range(n):
        base = at + V((rng.gauss(0, spread), rng.gauss(0, spread * 0.5), 0))
        hgt = rng.uniform(0.18, 0.4)
        sp = path(base, (rng.gauss(0, 0.2), rng.gauss(0, 0.2), 1), hgt, 3, rng, wobble=0.1)
        tube(m, sp, [0.007, 0.006, 0.005, 0.004], "detail", sides=3, colfn=lambda f, th, co: C("#5a7a34"))
        petal, centre, np_, r = kinds[k % len(kinds)]
        petal_flower(m, rng, sp[-1], ((sp[-1] - sp[-2]).normalized() + UP * 1.5).normalized(), r, C(petal), C(centre), n=np_, cup=0.3)
    for k in range(n):
        out = V((math.cos(k * 2.4), math.sin(k * 2.4), 0))
        card(m, at + out * spread * 0.6, (out + UP * 0.9).normalized(), out.cross(UP), 0.28, 0.28, "plant_leaves", leafc("plant", rng), normal=UP, segs=1)


def gen_plant(rng, v):
    """v0 a big clay pot with a fern, v1 a flower box (for under a window or the floor)."""
    m = M()
    if v == 0:
        lathe(m, (0, 0, 0), [(0, 0), (0.16, 0), (0.22, 0.25), (0.25, 0.42), (0.27, 0.45), (0.22, 0.44)], weathered(rng, "#9a6a4a", 0.1), "detail", n=16)
        R.ball(m, V((0, 0, 0.36)), 0.22, C("#2a2018"), "detail", 0.25, 2)
        for k in range(14):
            a = k * math.tau / 14 + rng.uniform(-0.2, 0.2)
            o = V((math.cos(a), math.sin(a), rng.uniform(0.7, 1.6))).normalized()
            card(m, V((0, 0, 0.4)), o, rand_unit(rng), rng.uniform(0.55, 0.85), 0.36, "fern", leafc("fern", rng), normal=(UP + o).normalized(), sag=(0, 0, -0.3), segs=2, face=facing(UP, rng))
    else:
        w = 1.0
        for sy in (-1, 1):
            beam(m, rng, (-w / 2, sy * 0.13, 0.12), (w / 2, sy * 0.13, 0.12), 0.24, 0.03, V((0, sy, 0)), GREY)
        for sx in (-1, 1):
            beam(m, rng, (sx * w / 2, -0.15, 0.12), (sx * w / 2, 0.15, 0.12), 0.24, 0.03, X, GREY)
        place(m, _bm_box((w / 2 - 0.02, 0.12, 0.01), 0), "detail", V((0, 0, 0.22)), col=C("#2a2018"))
        flowers_in(m, rng, (0, 0, 0.22), 0.25, 12)
    return m


def gen_statue(rng, v):
    """A hooded stone figure on a plinth, mossy."""
    m = M()
    S3.stone(m, rng, (0, 0, 0.22), (0.45, 0.45, 0.22), 0.0, None, 0.5, 0.04, 0.0)
    S3.stone(m, rng, (0, 0, 0.5), (0.36, 0.36, 0.06), 0.0, None, 0.4, 0.03, 0.0)
    L.figure(m, rng, (0, 0, 0.56), 1.2)
    return m


def gen_garden(rng, v):
    """A raised vegetable bed: cabbages, carrot tops, a hoe left in it."""
    m = M()
    w, d = 2.4, 1.1
    for sy in (-1, 1):
        log_between(m, rng, (-w / 2 - 0.05, sy * d / 2, 0.1), (w / 2 + 0.05, sy * d / 2, 0.1), 0.1, "bark_dead", segs=2, sag=0.0, sides=7)
    for sx in (-1, 1):
        log_between(m, rng, (sx * w / 2, -d / 2 - 0.05, 0.1), (sx * w / 2, d / 2 + 0.05, 0.1), 0.1, "bark_dead", segs=2, sag=0.0, sides=7)
    n = 8
    sheet(m, [[V(((i / n - 0.5) * w, (j / 4 - 0.5) * d, 0.17 + 0.03 * math.sin(j * math.pi) + 0.02 * noise.noise(V((i, j, 2))))) for i in range(n + 1)] for j in range(5)], "detail", lambda co, t: mulc(C("#3a2c20"), 0.8 + 0.3 * noise.noise(co * 4)), 0.5, outward=lambda q: UP)
    for k in range(5):  # cabbages
        c = V((-0.9 + k * 0.45, -0.25, 0.2))
        R.ball(m, c + UP * 0.08, 0.1, C("#7a9a5a"), "detail", 0.85, 2)
        for j in range(6):
            a = j * math.tau / 6 + rng.uniform(0, 0.5)
            o = V((math.cos(a), math.sin(a), 0.5)).normalized()
            card(m, c, o, o.cross(UP), 0.2, 0.22, "plant_leaves", mulc(C("#6a8a4a"), rng.uniform(0.8, 1.1)), normal=UP, segs=1)
    for k in range(10):  # carrot tops
        c = V((-1.0 + k * 0.22, 0.25, 0.19))
        R.ball(m, c, 0.022, C("#c06a2a"), "detail", 1.0, 1)
        for j in range(4):
            o = (UP + rand_unit(rng) * 0.4).normalized()
            card(m, c, o, rand_unit(rng), 0.2, 0.1, "fern", leafc("fern", rng), segs=1)
    S3.post(m, rng, (0.6, 0.15, 0.2), (1.3, 0.75, 1.0), 0.018, tint="#a08a68")
    place(m, _bm_box((0.1, 0.01, 0.06), 0.004), "metal_iron", V((0.58, 0.13, 0.24)), (0.4, 0, 0.7), col=IRON)
    return m


def gen_scarecrow(rng, v):
    m = M()
    S3.post(m, rng, (0, 0, -0.1), (0, 0, 2.0), 0.04)
    S3.post(m, rng, (-0.65, 0, 1.5), (0.65, 0, 1.55), 0.03)
    s = M()
    F.cloth(s, rng, [[V(((i / 5 - 0.5) * 0.65, -0.08 * math.sin(math.pi * i / 5), 1.58 - j * 0.24)) for i in range(6)] for j in range(4)], "#6a5a48", out=lambda c: -Y)
    into(m, s)
    for sx in (-1, 1):
        for k in range(5):
            card(m, V((sx * 0.62, 0, 1.52)), (V((sx * 0.3, 0, -1)) + rand_unit(rng) * 0.4).normalized(), X, 0.25, 0.2, "grass_tall", mulc(C("#b4a26a"), rng.uniform(0.7, 1.0)), segs=1)
    sack(m, rng, (0, 0, 1.62), 0.65, False, "#c0ae88")
    lathe(m, (0, 0, 2.02), [(0, 0), (0.28, 0.0), (0.27, 0.02), (0.12, 0.05), (0.1, 0.2), (0, 0.22)], weathered(rng, "#7a6a4a", 0.1), "thatch", n=14)
    return m


def gen_trough(rng, v):
    """A water trough of thick planks on two stones, full to the brim."""
    m = M()
    for x in (-0.6, 0.6):
        S3.stone(m, rng, (x, 0, 0.12), (0.18, 0.3, 0.12), 0.0, None, 0.4, 0.04, 0.02)
    w, d, h = 1.7, 0.55, 0.36
    z0 = 0.25
    for sy in (-1, 1):
        beam(m, rng, (-w / 2, sy * (d / 2 - 0.03), z0 + h / 2), (w / 2, sy * (d / 2 - 0.03), z0 + h / 2), h, 0.06, V((0, sy, 0)), "#8a7a66", wear=0.9)
    for sx in (-1, 1):
        beam(m, rng, (sx * (w / 2 - 0.04), -d / 2 + 0.02, z0 + h / 2), (sx * (w / 2 - 0.04), d / 2 - 0.02, z0 + h / 2), h, 0.08, X, "#7a6a58")
    beam(m, rng, (-w / 2, 0, z0 + 0.03), (w / 2, 0, z0 + 0.03), d - 0.04, 0.06, UP, "#6a5a4a")
    place(m, _bm_box((w / 2 - 0.09, d / 2 - 0.07, 0.005), 0), "gloss_water", V((0, 0, z0 + h - 0.06)), col=C("#22383a"))
    S3.moss_tufts(m, rng, [(-0.6, 0.3, 0), (0.6, -0.3, 0)], 4)
    return m


def gen_dummy(rng, v):
    """A training dummy of straw on a post, a sword cut and an arrow in it."""
    m = M()
    S3.post(m, rng, (0, 0, -0.1), (0, 0, 1.9), 0.05)
    for sx in (-1, 1):
        beam(m, rng, (0, -0.0, 0.0), (sx * 0.4, 0, -0.02), 0.08, 0.06, Y, DARK)
    S3.post(m, rng, (-0.45, 0, 1.4), (0.45, 0, 1.4), 0.035)
    lathe(m, (0, 0, 0.85), [(0, 0), (0.17, 0.0), (0.22, 0.25), (0.2, 0.55), (0.14, 0.62), (0, 0.63)], lambda co, n: mulc(C("#b4a06a"), 0.8 + 0.3 * noise.noise(co * 9)), "thatch", n=12, bump=0.06)
    for z in (0.95, 1.2, 1.4):
        S3.cord(m, V((0, 0, z)), UP, 0.21, 2, 0.01, "#7a6448")
    R.ball(m, V((0, 0, 1.65)), 0.13, C("#c0ae88"), "canvas", 1.05, 2)
    S3.cord(m, V((0, 0, 1.52)), UP, 0.06, 3, 0.01)
    for k in range(2):
        tube(m, [V((0.05 + k * 0.08, -0.3, 1.1 + k * 0.1)), V((0.0 + k * 0.08, -0.15, 1.1 + k * 0.1))], [0.007] * 2, "bark_dead", sides=4, colfn=lambda f, th, co: C("#b8a07c"))
    return m


FURNISH = [
    ("furn_table", gen_table, 2), ("furn_chair", gen_chair, 2), ("furn_bench", gen_bench, 1), ("furn_stool", gen_stool, 1),
    ("furn_bed", gen_bed, 2), ("furn_shelf", gen_shelf, 1), ("furn_bookcase", gen_bookcase, 1), ("furn_cupboard", gen_cupboard, 1),
    ("furn_chest", gen_chest, 1), ("furn_wardrobe", gen_wardrobe, 1), ("furn_desk", gen_desk, 1),
    ("lamp_candelabra", gen_candelabra, 1), ("lamp_candles", gen_candles, 1), ("lamp_torch", gen_torch, 1), ("lamp_post", gen_lantern_post, 1),
    ("lamp_brazier", gen_brazier, 1), ("lamp_chandelier", gen_chandelier, 1), ("lamp_fireplace", gen_fireplace, 1), ("lamp_firepit", gen_firepit, 1),
    ("deco_rug", gen_rug, 3), ("deco_banner", gen_banner, 2), ("deco_barrels", gen_barrels, 1), ("deco_crates", gen_crates, 1),
    ("deco_sacks", gen_sacks, 1), ("deco_firewood", gen_firewood, 1), ("deco_trophy", gen_trophy, 2), ("deco_weapon_rack", gen_weapon_rack, 1),
    ("deco_shields", gen_shields, 1), ("deco_pots", gen_pots, 1), ("deco_herb_rack", gen_herb_rack, 1), ("deco_cauldron", gen_cauldron, 1),
    ("deco_plant", gen_plant, 2), ("deco_statue", gen_statue, 1), ("deco_garden", gen_garden, 1), ("deco_scarecrow", gen_scarecrow, 1),
    ("deco_trough", gen_trough, 1), ("deco_dummy", gen_dummy, 1),
]

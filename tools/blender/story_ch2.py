"""Things of the main story's Chapter II, The Broken Oath (Content Bible ch. 19):

  story_oathstone  the three stones the Oath was sworn at: a low standing stone, on its worked face the mark of the Oath
                   (a stag's antlers round a leaf) still faintly alight; 1 whole, 2 leaning, 3 split down the middle, the leaf is gone
  story_page       a page of Brother Cuthbert's chronicle: 1 caught under a stone on a fallen block, 2 in an open book on a stump of pillar
  story_scroll     the Oath itself: a field chest with the Company's cloth in it, the scroll unrolled on top

Same materials and rules as the finds in the woods. Fronts face -Y (= Godot +Z).

  Blender -b --factory-startup --python tools/blender/story_ch2.py -- [only=story_page]
-> assets/source_models/wildwood/<family>_<nn>.gltf (+ catalog.json)"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import forest_finds as F  # noqa: E402  (first: it sets the kit's folders)
import stations3d as S3  # noqa: E402
from forest_finds import fern_spots, into, menhir  # noqa: E402
from forest_finds2 import on  # noqa: E402
from goblin_camp import grass_foot, sheet  # noqa: E402
from items3d import lathe  # noqa: E402
from locations import rock, rot  # noqa: E402
from mathutils import Vector, noise  # noqa: E402
from stations3d import beam  # noqa: E402
from wildwood import C, M, UP, mixc, mulc  # noqa: E402

V = Vector
PAPER, INK, RED, BRASS = "#cbb88e", "#3a2618", "#7a261c", "#a8813c"


def oath_mark(m, at, k, n=V((0, -1, 0)), leaf=True, gap=0.0):
    """Antlers round a leaf on a face with normal n, cut deep and still shining; k = half its height, m."""
    right = UP.cross(n).normalized() * -1
    up = n.cross(right).normalized()
    if up.z < 0:
        up = -up
    p = lambda x, y: V(at) + right * x * k + up * y * k + n * 0.008  # noqa: E731
    lines = [[(0, -1.0), (0, -0.3), (0, 0.42)],                                                    # the stalk
             [(0, -0.25), (0.2, 0.05), (0.17, 0.42), (0, 0.8)], [(0, -0.25), (-0.2, 0.05), (-0.17, 0.42), (0, 0.8)]]  # the leaf
    if not leaf:
        lines = []
    for s in (-1, 1):
        lines += [[(s * 0.06, -0.75), (s * 0.4, -0.55), (s * 0.62, -0.1), (s * 0.6, 0.45), (s * 0.42, 0.95)],
                  [(s * 0.5, -0.38), (s * 0.85, -0.2)], [(s * 0.62, 0.0), (s * 0.98, 0.3)], [(s * 0.6, 0.45), (s * 0.86, 0.8)]]
    for ln in lines:
        pts = [p(x + math.copysign(gap, x), y) if gap else p(x, y) for x, y in ln]
        side = (pts[-1] - pts[0]).cross(n).normalized()
        S3.strip(m, [q - n * 0.006 for q in pts], 0.085 * k, "detail", lambda c, q: C("#1c1a16"), 0.004, side=side)
        S3.strip(m, pts, 0.034 * k, "glow_rune", lambda c, q: C("#ffd890"), 0.004, side=side)


def gen_oathstone(rng, v):
    m = M()
    if v == 0:
        menhir(m, rng, (0, 0, 0), 0.62, 0.3, 1.75, rot(x=-0.03), 0.45, 0, tip=0.2)
        oath_mark(m, (0, -0.302, 1.05), 0.3)
    elif v == 1:
        s = M()
        menhir(s, rng, (0, 0, 0), 0.66, 0.32, 1.6, rot(), 0.6, 0, tip=0.25)
        oath_mark(s, (0, -0.322, 0.92), 0.3)
        into(m, s, (0, 0, 0), rot(x=0.12, y=0.13))
        rock(m, rng, (0.5, 0.4, 0.34), (0.7, 0.3, 0), 0.7)
    else:
        for sx in (-1, 1):  # split: a hand's breadth between the halves, an antler on each, the leaf between them is gone
            menhir(m, rng, (sx * 0.4, 0, 0), 0.33, 0.3, 1.7 if sx < 0 else 1.45, rot(y=sx * 0.06), 0.55, 0, tip=0.15)
        oath_mark(m, (0, -0.302, 0.95), 0.36, leaf=False, gap=0.55)
    for k in range(6):
        rock(m, rng, (0.22, 0.18, 0.15), on(k * 1.05 + rng.uniform(0, 0.4), rng.uniform(0.75, 0.95)), 0.6, subdiv=2)
    S3.stone(m, rng, (0, -0.78, 0.05), (0.42, 0.2, 0.06), 0.05, moss=0.4)  # where one knelt
    grass_foot(m, rng, fern_spots(rng, 6, 0.6, 1.1), 12, 0.2)
    return m


def _page(m, rng, at, w, h, r, curl=0.03, red=True):
    """A written page lying at `at`, turned by r: lines of ink, a red first letter, one corner curling up."""
    nu, nv = 14, 20
    grid = [[V(at) + r @ V((w * (i / nu - 0.5), h * (0.5 - j / nv), 0.012 + curl * (i / nu) ** 3 * (j / nv) ** 2 + 0.004 * math.sin(i * 0.8 + j * 0.5))) for i in range(nu + 1)] for j in range(nv + 1)]
    back = r.inverted() if hasattr(r, "inverted") else r

    def col(co, t):
        q = back @ (co - V(at))
        x, y = q.x / w + 0.5, 0.5 - q.y / h
        base = mulc(C(PAPER), 0.85 + 0.25 * noise.noise(co * 14))
        if min(x, 1 - x, y, 1 - y) < 0.06:
            base = mixc(base, C("#7a6440"), 0.6)
        if red and x < 0.3 and 0.1 < y < 0.24:
            return mixc(base, C(RED), 0.85)
        line = int(y * nv)
        if 0.1 < x < 0.9 and 0.08 < y < 0.92 and line % 2 == 0 and not (line > nv * 0.8 and x > 0.55):
            return mixc(base, C(INK), 0.75)
        return base
    sheet(m, grid, "canvas", col, 1.0, outward=lambda c: r @ UP, back=C("#9c8a62"))


def gen_page(rng, v):
    m = M()
    if v == 0:  # on a fallen block, held by a stone
        S3.stone(m, rng, (0, 0, 0.2), (0.5, 0.36, 0.24), 0.15, moss=0.5)
        S3.stone(m, rng, (0.62, 0.28, 0.1), (0.24, 0.2, 0.14), 0.7, moss=0.6)
        _page(m, rng, (0, -0.02, 0.45), 0.42, 0.56, rot(z=0.25), 0.07)
        rock(m, rng, (0.09, 0.08, 0.06), (-0.12, 0.2, 0.45), 0.2, subdiv=2)
    else:  # an old book left open on the stump of a pillar
        lathe(m, (0, 0, -0.1), [(0, 0), (0.4, 0), (0.42, 0.14), (0.33, 0.2), (0.31, 0.6), (0.34, 0.72), (0.27, 0.8), (0, 0.78)], lambda co, n: mixc(mulc(C("#94928a"), 0.75 + 0.4 * noise.noise(co * 5)), C("#4c5a2c"), max(0, n.z) * 0.4), "granite", n=14, bump=0.06, seed=rng.uniform(0, 9))
        S3.stone(m, rng, (0, 0, 0.715), (0.33, 0.24, 0.015), 0.0, C("#3c2416"), 0.0, 0.006, 0.0)
        for sx in (-1, 1):
            S3.stone(m, rng, (sx * 0.15, 0, 0.745), (0.145, 0.21, 0.02), 0.0, C("#b8a67c"), 0.0, 0.01, 0.0)
            _page(m, rng, (sx * 0.15, 0, 0.765), 0.28, 0.4, rot(y=-sx * 0.05), 0.03 if sx > 0 else 0.0, sx < 0)
    for k in range(4):
        rock(m, rng, (0.14, 0.12, 0.09), on(k * 1.6 + 0.5, rng.uniform(0.6, 0.8)), 0.6, subdiv=2)
    grass_foot(m, rng, fern_spots(rng, 5, 0.5, 0.9), 9, 0.2)
    return m


def gen_scroll(rng, v):
    m = M()
    oak, iron = "#6c543c", lambda co, n: mulc(C("#5a5048"), 0.75 + 0.35 * noise.noise(co * 9))
    for z in (0.09, 0.26):  # the chest
        for sy in (-1, 1):
            beam(m, rng, (-0.52, sy * 0.3, z), (0.52, sy * 0.3, z), 0.045, 0.165, UP, oak)
        for sx in (-1, 1):
            beam(m, rng, (sx * 0.5, -0.28, z), (sx * 0.5, 0.28, z), 0.045, 0.165, UP, oak)
    for sx in (-0.34, 0.34):
        for sy in (-1, 1):
            S3.strip(m, [V((sx, sy * 0.33, 0.0)), V((sx, sy * 0.33, 0.36))], 0.05, "metal_rust", iron, 0.008, side=V((1, 0, 0)))
    r = rot(x=-1.25)
    for k in range(3):  # the lid, thrown open
        a, b = r @ V((-0.54, 0.1 + 0.2 * k, 0)), r @ V((0.54, 0.1 + 0.2 * k, 0))
        beam(m, rng, V((0, 0.33, 0.34)) + V((a.x, -a.y * 0.3, abs(a.z))), V((0, 0.33, 0.34)) + V((b.x, -b.y * 0.3, abs(b.z))), 0.2, 0.04, V((0, 0.95, 0.3)), oak)
    nu, nv = 14, 10  # the Company's red cloth over its rim
    grid = [[V((-0.46 + 0.92 * i / nu, 0.28 - 0.6 * j / nv, 0.33 + 0.03 * math.sin(i * 0.9 + j) + 0.03 * math.sin(j * 1.4) - (0.16 * (j - 8) if j > 8 else 0))) for i in range(nu + 1)] for j in range(nv + 1)]
    for row in grid[9:]:
        for p in row:
            p.y = -0.35 - 0.012 * math.sin(p.x * 22)
    sheet(m, grid, "canvas", lambda co, t: mulc(C("#6a2c22"), 0.75 + 0.4 * noise.noise(co * 6)), 1.0, outward=lambda c: V((0, -0.4, 1)), back=C("#3a1812"))
    tilt = rot(x=0.35)
    _page(m, rng, (0, -0.02, 0.5), 0.5, 0.34, tilt, 0.0)
    for sx in (-1, 1):  # its two rods, brass knobs
        at = V((sx * 0.27, -0.02, 0.52))
        ax = tilt @ V((0, 1, 0))
        lathe(m, at - ax * 0.24, [(0, 0), (0.02, 0.0), (0.026, 0.02), (0.02, 0.04), (0.03, 0.045), (0.03, 0.435), (0.02, 0.44), (0.026, 0.46), (0.02, 0.48), (0, 0.48)],
              lambda co, n, at=at, ax=ax: C(BRASS) if abs((co - at).dot(ax)) > 0.19 else mulc(C(PAPER), 0.85 + 0.2 * noise.noise(co * 12)), "detail", n=10, axis=ax)
    lathe(m, (0.1, -0.13, 0.49), [(0, 0), (0.035, 0), (0.04, 0.012), (0.02, 0.018), (0, 0.016)], lambda co, n: C(RED), "detail", n=10)  # the seal, broken off it
    return m


F.SETS = [("story_oathstone", gen_oathstone, 3), ("story_page", gen_page, 2), ("story_scroll", gen_scroll, 1)]

if __name__ == "__main__":
    F.main()

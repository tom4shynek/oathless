"""The third set of things to come across in the woods, for the bigger world (the others: forest_finds.py,
forest_finds2.py). Larger pieces that make a place on their own and stand round the great places:

  lost_tower     a round watchtower, its top broken off, the stair inside showing
  lost_knight    a fallen giant of stone: helmeted head, shield and broken sword in the moss
  lost_aqueduct  two arches of an old water bridge, the third fallen
  lost_burnt     a cottage that burnt: blackened walls, the roof beams down inside
  lost_lookout   a hunters' lookout on four legs, ladder and plank roof
  lost_leanto    a woodcutter's lean-to with the stacked wood, the block and the axe
  lost_cistern   a stone cistern sunk in the ground, steps down to dark water
  lost_tomb      a tomb dug into a hill, its stone front and iron door
  lost_wayside   a wayside shrine: a little roofed post with a figure and a light
  lost_wall      a run of dry-stone wall with its stile, half fallen (2)

Same materials and rules as the first two sets. Fronts face -Y (= Godot +Z).

  Blender -b --factory-startup --python tools/blender/forest_finds3.py -- [only=lost_tower]
-> assets/source_models/wildwood/<family>_<nn>.gltf (+ catalog.json)"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import forest_finds as F  # noqa: E402  (first: it sets the kit's folders)
import forest_finds2 as F2  # noqa: E402
import resources3d as R  # noqa: E402
import sculpt as S  # noqa: E402
import stations3d as S3  # noqa: E402
import wildwood as W  # noqa: E402
from forest_finds import GREYWOOD, barrel, billet, charred, crate, fern_spots, fieldwall, into, ragged, rubble  # noqa: E402
from forest_finds2 import EARTH, RUST, blob, carve, ladder, on, steel, thatched, tufts, turf, twig, water  # noqa: E402
from goblin_camp import grass_foot, rope, stake  # noqa: E402
from locations import OLD, block, candle, drum, greens, lantern, rock, rot, sign  # noqa: E402
from mathutils import Vector  # noqa: E402
from stations3d import beam  # noqa: E402
from wildwood import C, M, UP, mixc, mulc, tube  # noqa: E402
from wildwood_build import _bm_box, ivy, log_between, log_col, place  # noqa: E402

V = Vector


def ring_wall(m, rng, c, r, top, thick=0.32, course=0.3, gap=None, moss=0.5):
    """Round wall of blocks round c; top(a) its height by angle, gap(a, z) leaves openings."""
    c = V(c)
    j = 0
    while j < 40:
        z = (j + 0.5) * course
        a = rng.uniform(0, 0.4)
        any_ = False
        while a < math.tau + 0.01:
            w = rng.uniform(0.45, 0.75)
            da = w / r
            mid = a + da / 2
            if z < top(mid) and not (gap and gap(mid, z)):
                S3.stone(m, rng, c + on(mid, r, z - 0.06), (w / 2 - 0.01, thick, course / 2 - 0.004), mid + math.pi / 2, None, moss + 0.3 * (z > top(mid) - course), 0.05, 0.04)
                any_ = True
            a += da
        if not any_:
            break
        j += 1


# ================================================================ the pieces

def gen_wild_tower(rng, v):
    m = M()
    r = 2.3
    lo = rng.uniform(0, math.tau)
    top = lambda a: 2.4 + 3.6 * W.smooth01(0.5 + 0.5 * math.cos(a - lo)) + 0.5 * math.sin(a * 5)  # noqa: E731
    door = -math.pi / 2
    ring_wall(m, rng, (0, 0, 0), r, top, gap=lambda a, z: (abs(math.remainder(a - door, math.tau)) < 0.24 and z < 2.0)
              or (abs(math.remainder(a - lo, math.tau)) < 0.12 and 3.4 < z < 4.2))
    for k in range(9):  # the stair round the inside
        a = door + math.pi * 0.7 + k * 0.36
        z = 0.2 + k * 0.38
        if z > top(a) - 0.4:
            break
        S3.stone(m, rng, on(a, r - 0.62, z), (0.42, 0.26, 0.09), a + math.pi / 2, None, 0.35, 0.03)
    for sx in (-1, 1):
        block(m, rng, on(door + sx * 0.26, r + 0.05, 1.0), (0.16, 0.36, 1.0), 0.5, door)
    block(m, rng, on(door, r + 0.05, 2.08), (0.62, 0.36, 0.12), 0.5, door + math.pi / 2)
    for k in range(4):
        a = lo + math.pi + rng.uniform(-0.5, 0.5)
        beam(m, rng, on(a, 0.2, 0.25), on(a + 0.3, r - 0.3, rng.uniform(1.2, 2.4)), 0.2, 0.16, UP, "#3c3430" if k % 2 else GREYWOOD)
    rubble(m, rng, 22, 0, 0, 1.4, 1.4, 0.22)
    for k in range(16):
        a = lo + math.pi + rng.uniform(-1.3, 1.3)
        S3.stone(m, rng, on(a, rng.uniform(r + 0.5, r + 2.4), 0.14), (0.3, 0.2, 0.15), rng.uniform(0, 3), None, 0.7, 0.04, 0.35)
    for k in range(4):
        ivy(m, rng, on(lo + rng.uniform(-1, 1), r + 0.3, rng.uniform(2.6, 4.6)), 0.6, 10)
    greens(m, rng, [on(a, r + 0.7) for a in (0.4, 1.9, 3.3, 5.2)])
    grass_foot(m, rng, fern_spots(rng, 14, r + 0.2, r + 1.4), 26, 0.4)
    return m


def gen_wild_knight(rng, v):
    """Lies on its back, as long as a house: helm, shoulder, a hand on a broken sword, a round shield."""
    m = M()
    s = S.Sdf()
    s.ell((0, 0, 0.45), (0.95, 1.0, 0.95), k=0.1)                     # helm
    s.box((0, -0.62, 0.55), (0.62, 0.2, 0.28), k=0.08, round=0.1)     # visor
    s.box((0, -0.82, 0.55), (0.52, 0.06, 0.035), k=0.0, round=0.02, mode="-")
    s.chain([(0, 0.15, 1.25), (0, 0.4, 1.55)], [0.18, 0.08], k=0.05)  # crest
    s.ell((0, 1.6, 0.4), (2.0, 1.0, 0.7), k=0.35)                     # shoulders and chest
    s.ell((1.9, 1.5, 0.45), (0.7, 0.75, 0.6), k=0.2)                  # pauldron
    s.chain([(1.9, 1.7, 0.35), (2.2, 3.0, 0.3), (1.2, 3.8, 0.45)], [0.42, 0.36, 0.33], k=0.1)  # arm, hand
    s.ell((1.05, 3.9, 0.55), (0.45, 0.4, 0.38), k=0.1)
    carve(m, rng, s, 6400, (0, 0, -0.1), rot(z=0.05), 1.35, 0.05, 0.35, rough=0.07,
          paint=lambda co: 0.7 * (co.y < -0.6) * (abs(co.z - 0.55) < 0.07))
    sw = S.Sdf()
    sw.box((0, 0, 0), (0.18, 1.5, 0.05), k=0.0, round=0.03)
    sw.box((0, -1.55, 0), (0.62, 0.12, 0.1), k=0.0, round=0.04)
    sw.chain([(0, -1.7, 0), (0, -2.2, 0)], [0.09, 0.09], k=0.0)
    sw.ell((0, -2.3, 0), (0.15, 0.15, 0.15), k=0.0)
    carve(m, rng, sw, 1600, (1.3, 6.4, 0.5), rot(z=0.12, y=0.08), 1.3, 0.035, 0.3, rough=0.05)
    for k in range(5):
        S3.stone(m, rng, (1.3 + rng.uniform(-0.4, 0.5), 8.8 + k * 0.4, 0.06), (0.17, 0.3, 0.05), rng.uniform(-0.3, 0.3), None, 0.7, 0.02, 0.2)
    sh = S.Sdf()
    sh.ell((0, 0, 0), (1.3, 1.3, 0.22), k=0.0)
    sh.ell((0, 0, 0.2), (0.32, 0.32, 0.14), k=0.1)
    carve(m, rng, sh, 1800, (-3.1, 2.6, 0.7), rot(y=-0.95, x=0.15), 1.3, 0.04, 0.4, rough=0.05)
    sign(m, rng, V((-2.65, 2.3, 1.75)), V((0.6, -0.7, 0.35)).normalized(), 0.32)
    for k in range(10):
        rock(m, rng, (0.32, 0.28, 0.2), (rng.uniform(-3, 3.5), rng.uniform(-1.5, 7.5), 0.0), 0.7, subdiv=2)
    for p in ((0.6, -0.5, 1.2), (1.8, 1.4, 1.0), (-0.6, 1.8, 1.1), (1.3, 3.6, 0.9)):
        ivy(m, rng, p, 0.6, 9)
    greens(m, rng, [(-2.8, 0, 0), (2.8, -0.4, 0), (-1.8, 4.5, 0), (2.9, 5.5, 0), (0, 7.8, 0), (-1, -1.6, 0)])
    grass_foot(m, rng, [(x, y, 0) for x in (-2.8, -1.2, 0.6, 2.4) for y in (-1.6, 1, 3.5, 6, 8)], 40, 0.5)
    return m


def gen_wild_aqueduct(rng, v):
    """Piers and arches along x; the right-hand arch has fallen into a heap."""
    m = M()
    span, w, pier = 3.4, 0.62, 0.55
    xs = [-span * 1.5, -span * 0.5, span * 0.5, span * 1.5]
    hs = [6.4, 6.6, 5.1, 2.6]
    for x, h in zip(xs, hs):
        j = 0
        while j * 0.34 < h:
            z = j * 0.34 + 0.17
            S3.stone(m, rng, (x + rng.uniform(-0.02, 0.02), 0, z - 0.06), (pier, w, 0.165), rng.uniform(-0.02, 0.02), None, 0.45 + 0.4 * (z > h - 0.5), 0.05, 0.02)
            j += 1
    for i in range(2):
        cx = (xs[i] + xs[i + 1]) / 2
        r0 = (xs[i + 1] - xs[i]) / 2 - pier
        n = 11
        for k in range(n):
            a0, a1 = math.pi * k / n, math.pi * (k + 1) / n
            a = (a0 + a1) / 2
            p = V((cx + math.cos(a) * (r0 + 0.25), 0, 4.0 + math.sin(a) * (r0 + 0.25)))
            S3.stone(m, rng, p, (0.26, w, (r0 + 0.25) * (a1 - a0) / 2 - 0.01), 0.0, None, 0.4, 0.04, 0.0)
            m_last = len(m.faces)
        for k in range(int((xs[i + 1] - xs[i]) / 0.55)):
            x = xs[i] - pier + k * 0.55 + 0.27
            z0 = 4.0 + math.sqrt(max(0.0, (r0 + 0.5) ** 2 - (x - cx) ** 2)) if abs(x - cx) < r0 + 0.5 else 4.0
            z = z0
            while z < 6.4:
                S3.stone(m, rng, (x, 0, z + 0.1), (0.27, w - 0.02, 0.16), 0.0, None, 0.5, 0.04, 0.02)
                z += 0.34
    for i in range(2):  # the channel on top
        for k in range(14):
            x = xs[i] + k * span / 14
            for sy in (-1, 1):
                S3.stone(m, rng, (x, sy * (w - 0.1), 6.7), (span / 28 - 0.01, 0.1, 0.18), 0.0, None, 0.7, 0.03, 0.02)
    rubble(m, rng, 26, span, 0.4, 1.8, 1.4, 0.3)
    for k in range(7):
        block(m, rng, (span + rng.uniform(-1.5, 1.8), rng.uniform(-1.6, 1.6), 0.18), (0.32, 0.6, 0.2), 0.7, rng.uniform(0, 3), rng.uniform(-0.3, 0.3))
    for p in ((xs[0], -0.6, 5.5), (xs[1], 0.6, 6.2), (xs[2], -0.6, 4.6), (-0.4, -0.6, 6.0)):
        ivy(m, rng, p, 0.7, 11)
    greens(m, rng, [(x + rng.uniform(-0.8, 0.8), rng.choice((-1.3, 1.3)), 0) for x in xs + xs])
    grass_foot(m, rng, [(x, y, 0) for x in range(-6, 7, 2) for y in (-1.2, 1.2)], 40, 0.5)
    return m


def gen_wild_burnt(rng, v):
    m = M()
    sx, sy = 2.6, 2.0
    soot = lambda: C(rng.choice(["#3a3430", "#4a4440", "#5c5650"]))  # noqa: E731
    fieldwall(m, rng, (-sx, -sy, 0), (sx, -sy, 0), ragged(rng, 1.4, 2.4), 0.26, 0.3, lambda x, z: (2.1 < x < 2.95 and z < 1.75) or (0.7 < x < 1.4 and 0.8 < z < 1.5) or (3.7 < x < 4.4 and 0.8 < z < 1.5), 0.2, soot())
    fieldwall(m, rng, (sx, -sy, 0), (sx, sy, 0), ragged(rng, 0.8, 2.2), 0.26, 0.3, lambda x, z: 1.6 < x < 2.3 and 0.8 < z < 1.5, 0.2, soot())
    fieldwall(m, rng, (sx, sy, 0), (-sx, sy, 0), ragged(rng, 1.6, 2.4), 0.26, 0.3, None, 0.2, soot())
    fieldwall(m, rng, (-sx, sy, 0), (-sx, -sy, 0), lambda x: 2.3 + 1.6 * max(0, 1 - abs(x - 2.0) / 1.9), 0.26, 0.3, None, 0.2, soot())  # gable end
    ch = V((-sx + 0.1, 0.4, 0))
    j = 0
    while j < 14:
        S3.stone(m, rng, ch + UP * (j * 0.3 + 0.1), (0.4, 0.45, 0.145), 0.0, C("#3a3430"), 0.2, 0.04, 0.02)
        j += 1
    for k in range(5):  # roof timbers fallen in
        a = V((rng.uniform(-sx, sx) * 0.8, -sy + 0.3, rng.uniform(1.0, 1.8)))
        b = V((a.x + rng.uniform(-0.8, 0.8), sy - 0.3, 0.12))
        if k % 2:
            a, b = V((a.x, sy - 0.3, a.z)), V((b.x, -sy + 0.3, b.z))
        log_between(m, rng, a, b, rng.uniform(0.08, 0.12), "bark_dead", charred(rng), 3, 0.02, ("broken", "broken"), 7)
    beam(m, rng, (-sx - 0.1, 0, 3.2), (-sx + 1.4, 0.2, 2.2), 0.18, 0.16, UP, "#201a16", wear=1.6)
    for k in range(30):
        S3.stone(m, rng, (rng.uniform(-sx + 0.4, sx - 0.4), rng.uniform(-sy + 0.4, sy - 0.4), 0.03), (rng.uniform(0.1, 0.3), rng.uniform(0.08, 0.2), 0.03), rng.uniform(0, 3), C(rng.choice(["#1c1816", "#3c3430", "#6c6058"])), 0.0, 0.01, 0.2)
    S3.coals(m, rng, (0.4, 0.2, 0.05), (1.2, 0.9, 0.03), 24, 0.06, 0.15)
    barrel(m, rng, (1.6, 1.3, 0), 0.28, 0.7, tint="#3c3430")
    S3.stone(m, rng, (2.95, -2.35, 0.08), (0.5, 0.25, 0.08), 0.0, None, 0.5)
    for k in range(3):
        ivy(m, rng, (rng.uniform(-sx, sx), sy + 0.3, 1.6), 0.5, 8)
    greens(m, rng, [(-0.5, 0.6, 0), (1.0, -0.8, 0), (-3.4, -1.2, 0), (3.3, 1.5, 0), (0.2, 2.8, 0)])
    grass_foot(m, rng, [(x, y, 0) for x in (-3.3, -1, 1, 3.3) for y in (-2.7, 0, 2.7)], 30, 0.4)
    return m


def gen_wild_lookout(rng, v):
    m = M()
    h, s = 4.2, 1.1
    legs = [V((x * s, y * s, 0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for p in legs:
        stake(m, rng, p * 1.08 - UP * 0.2, p * 0.82 + UP * (h + 1.6), 0.1, 0.25, False)
    for z in (1.3, 2.8):
        for i in range(4):
            a, b = legs[i], legs[(i + 1) % 4]
            k = 1.08 - 0.26 * z / (h + 1.6)
            log_between(m, rng, a * k + UP * z, b * k + UP * (z + 0.9), 0.05, sides=6)
    k = 1.08 - 0.26 * h / (h + 1.6)
    for y in range(9):
        yy = (-1 + y / 4) * s * k * 1.15
        beam(m, rng, (-s * k * 1.15, yy, h), (s * k * 1.15, yy, h), 0.26, 0.05, UP, GREYWOOD)
    for i in range(4):
        a, b = legs[i] * k * 1.1 + UP * (h + 0.9), legs[(i + 1) % 4] * k * 1.1 + UP * (h + 0.9)
        if i != 0:
            log_between(m, rng, a, b, 0.045, sides=6)
            for t in (0.33, 0.66):
                stake(m, rng, a.lerp(b, t) - UP * 0.9, a.lerp(b, t) + UP * 0.02, 0.03, 0.1, False)
    for sy in (-1, 1):
        thatched(m, rng, (0, 0, h + 2.3), (0, sy * 1.45, h + 1.55), 2.7, 0.1, "#9c8c76", 0.4)
    ladder(m, rng, (0.0, -s * 1.9, 0), (0.0, -s * 0.95, h + 0.05), 0.55, 11)
    S3.hide(m, rng, (0.7, 0.9, h + 0.9), (0.5, 0.0, 0.0)) if hasattr(S3, "hide") else None
    lantern(m, rng, (-s * 0.8, -s * 0.8, h + 1.4), 0.7)
    for k in range(3):
        stake(m, rng, (1.9 + k * 0.25, -1.0, -0.1), (1.6 + k * 0.3, -0.7, 1.4), 0.025, 0.1, True)
    greens(m, rng, fern_spots(rng, 5, 1.6, 2.4))
    grass_foot(m, rng, fern_spots(rng, 12, 0.4, 2.2), 26, 0.4)
    return m


def gen_wild_leanto(rng, v):
    m = M()
    for x in (-1.6, 1.6):
        stake(m, rng, (x, -1.0, -0.2), (x, -1.0, 2.2), 0.09, 0.2, False)
        stake(m, rng, (x, 0.9, -0.2), (x, 0.9, 1.0), 0.08, 0.2, False)
    log_between(m, rng, (-1.9, -1.0, 2.15), (1.9, -1.0, 2.15), 0.07, sides=7)
    for k in range(9):
        x = -1.7 + k * 0.42
        log_between(m, rng, (x, -1.15, 2.2), (x + rng.uniform(-0.05, 0.05), 1.15, 0.9), 0.045, sides=6)
    thatched(m, rng, (0, -1.2, 2.3), (0, 1.25, 0.95), 4.0, 0.12, "#7c7458", 0.8)
    for row in range(4):  # the stacked wood under it
        for k in range(10):
            billet(m, rng, (-1.4 + k * 0.29 + (row % 2) * 0.14, 0.35, 0.14 + row * 0.26), math.pi / 2 + rng.uniform(-0.06, 0.06), 0.13, 0.85)
    tube(m, [V((0.6, -1.9, 0)), V((0.6, -1.9, 0.55))], [0.34, 0.33], "bark_oak", sides=12, colfn=lambda f, th, co: C("#a09484"), cap1="flat", cap_mat="detail")
    beam(m, rng, (0.55, -1.95, 0.53), (0.9, -1.55, 1.1), 0.05, 0.04, V((0, -1, 0)), "#8c7c64")
    F2.plate(m, [V((0.36, -2.13, 0.5)), V((0.62, -2.06, 0.58)), V((0.6, -2.0, 0.44)), V((0.38, -2.06, 0.4))], (0.6, -0.8, 0), 0.012, "metal_rust", steel)
    for k in range(7):
        billet(m, rng, (rng.uniform(-0.4, 1.6), rng.uniform(-2.6, -1.6), 0.08), rng.uniform(0, 3), 0.1, 0.4)
    for k in range(3):
        log_between(m, rng, (-2.8, -2.0 + k * 0.42, 0.18 + (k == 1) * 0.3), (-0.8, -2.2 + k * 0.42, 0.18 + (k == 1) * 0.3), 0.17, "bark_oak", log_col(rng, "#a89880", 0.4), 3, 0.0, ("flat", "flat"), 10)
    crate(m, rng, (1.4, -1.6, 0), 0.24, 0.4)
    greens(m, rng, [(-2.4, 1.2, 0), (2.3, 1.0, 0), (2.4, -2.0, 0)])
    grass_foot(m, rng, fern_spots(rng, 12, 1.2, 2.8), 26, 0.4)
    return m


def gen_wild_cistern(rng, v):
    m = M()
    r = 2.0
    ring_wall(m, rng, (0, 0, -0.4), r, lambda a: 0.75 + 0.25 * math.sin(a * 3), 0.28, 0.25,
              lambda a, z: abs(math.remainder(a + math.pi / 2, math.tau)) < 0.32, 0.65)
    water(m, (0, 0, -0.25), r - 0.25, "#1c2c2a", 28)
    for k in range(5):
        S3.stone(m, rng, (0, -r - 0.55 + k * 0.42, 0.25 - k * 0.12), (0.55, 0.22, 0.1), 0.0, None, 0.5, 0.03, 0.02)
    for sx in (-1, 1):
        block(m, rng, (sx * 0.72, -r - 0.2, 0.45), (0.16, 0.5, 0.5), 0.6)
        stake(m, rng, (sx * 1.3, -r - 0.1, 0.0), (sx * 1.25, -r - 0.05, 1.8), 0.05, 0.3, False)
    log_between(m, rng, (-1.5, -r - 0.05, 1.75), (1.5, -r - 0.05, 1.75), 0.05, sides=6)
    rope(m, (0.2, -r - 0.05, 1.72), (0.2, -r + 0.3, 0.1), 0.012, 0.02)
    for k in range(10):
        a = rng.uniform(0, math.tau)
        S3.stone(m, rng, on(a, r + rng.uniform(0.3, 1.0), 0.06), (0.3, 0.22, 0.07), a, None, 0.7, 0.04, 0.2)
    for k in range(4):
        ivy(m, rng, on(rng.uniform(0, math.tau), r + 0.1, 0.8), 0.4, 7)
    greens(m, rng, [on(a, r + 1.0) for a in (0.3, 1.6, 2.8, 4.1, 5.4)])
    grass_foot(m, rng, fern_spots(rng, 14, r + 0.1, r + 1.3), 26, 0.4)
    return m


def gen_wild_tomb(rng, v):
    m = M()
    blob(m, rng, (0, 2.4, 0), (3.3, 3.2, 2.4), turf(rng, 1.0), wob=0.07, power=0.7, door=lambda p: abs(p.x) < 1.0 and p.z < 1.9 and p.y < 0.5)
    for sx in (-1, 1):
        block(m, rng, (sx * 1.1, -0.35, 1.05), (0.28, 0.32, 1.05), 0.5)
        fieldwall(m, rng, (sx * 1.38, -0.4, 0), (sx * 3.0, 0.2, 0), lambda x: 1.5 - x * 0.5, 0.3, 0.3, moss=0.7)
        drum(m, rng, (sx * 1.1, -0.35, 2.15), 0.3, 0.18, 0.5)
    block(m, rng, (0, -0.35, 2.3), (1.5, 0.36, 0.22), 0.55)
    block(m, rng, (0, -0.4, 2.72), (0.7, 0.3, 0.2), 0.55)
    sign(m, rng, V((0, -0.72, 2.3)), V((0, -1, 0)), 0.3)
    place(m, _bm_box((0.82, 0.03, 1.0), 0), "detail", (0, 0.2, 1.0), (0, 0, 0), C("#060504"))
    s = M()
    for k in range(5):
        beam(s, rng, (0.08 + k * 0.16, 0, 0.02), (0.08 + k * 0.16, 0, 1.9), 0.06, 0.05, V((0, -1, 0)), "#3c3430", wear=0.5)
    for z in (0.3, 1.0, 1.7):
        beam(s, rng, (0.0, -0.02, z), (0.75, -0.02, z), 0.07, 0.04, V((0, -1, 0)), "#4c3a30", wear=0.5)
    into(m, s, (-0.8, -0.1, 0.05), rot(z=-0.55))
    for k in range(4):
        block(m, rng, (0, -0.9 - k * 0.45, 0.08 - k * 0.02), (1.0 - k * 0.05, 0.22, 0.08), 0.6, 0.0, rng.uniform(-0.04, 0.04))
    for sx in (-1, 1):
        candle(m, rng, (sx * 0.75, -0.95, 0.16), 0.2)
        candle(m, rng, (sx * 0.62, -1.05, 0.16), 0.13)
    skull_at = V((0.4, -1.4, 0.12))
    R.ball(m, skull_at, 0.1, C("#c8bca4"), "detail", 0.9, 2)
    top = [h[0] for h in (F2.strike(m, (rng.uniform(-2.5, 2.5), rng.uniform(0.5, 4.5), 7), (0, 0, -1)) for _ in range(40)) if h]
    tufts(m, rng, top, 0.45)
    for p in ((-1.1, -0.7, 2.0), (1.4, -0.6, 2.2), (0, -0.7, 2.6)):
        ivy(m, rng, p, 0.5, 8)
    greens(m, rng, [(-3.0, -1.0, 0), (3.1, -0.8, 0), (-1.6, -1.8, 0), (2.0, -2.0, 0)])
    grass_foot(m, rng, fern_spots(rng, 12, 1.4, 3.2), 26, 0.4)
    return m


def gen_wild_wayside(rng, v):
    m = M()
    beam(m, rng, (0, 0, -0.2), (0, 0, 1.7), 0.2, 0.2, V((0, -1, 0)), GREYWOOD)
    for sy in (-1, 1):
        beam(m, rng, (-0.22, sy * 0.05, 1.75), (0.22, sy * 0.05, 1.75), 0.26, 0.05, V((0, -1, 0)) if sy < 0 else V((0, 1, 0)), GREYWOOD)
    beam(m, rng, (-0.3, -0.05, 1.68), (0.3, -0.05, 1.68), 0.34, 0.05, UP, GREYWOOD)
    for sx in (-1, 1):
        beam(m, rng, (sx * 0.27, -0.3, 1.72), (sx * 0.27, 0.2, 1.72), 0.05, 0.05, UP, GREYWOOD)
        beam(m, rng, (0, -0.42, 2.55), (sx * 0.5, -0.42, 2.0), 0.1, 0.03, V((0, -1, 0)), "#5c5048")
    thatched(m, rng, (0, -0.42, 2.55), (0.55, -0.42, 2.02), 0.95, 0.06, "#6c5c48", 0.6)
    thatched(m, rng, (0, -0.42, 2.55), (-0.55, -0.42, 2.02), 0.95, 0.06, "#6c5c48", 0.6)
    s = S.Sdf()
    s.chain([(0, 0, 0), (0, 0, 0.32)], [0.075, 0.05], k=0.03)
    s.ell((0, 0, 0.42), (0.055, 0.05, 0.065), k=0.03)
    carve(m, rng, s, 500, (0, -0.1, 1.79), rot(), 1.0, 0.012, 0.3, rough=0.02)
    candle(m, rng, (0.17, -0.2, 1.75), 0.1)
    lantern(m, rng, (-0.17, -0.22, 1.86), 0.45)
    for k in range(3):
        R.ball(m, V((-0.08 + k * 0.08, -0.3, 1.74)), 0.025, C(rng.choice(["#8c2424", "#c8a040", "#5c7c34"])), "detail", 0.8, 1)
    for k in range(6):
        S3.stone(m, rng, on(k * 1.05, 0.45, 0.06), (0.16, 0.12, 0.07), k, None, 0.6, 0.03, 0.2)
    rope(m, (0.11, -0.11, 1.5), (0.14, -0.15, 1.2), 0.008, 0.01)
    greens(m, rng, [(0.8, 0.4, 0), (-0.7, 0.5, 0)])
    grass_foot(m, rng, fern_spots(rng, 8, 0.4, 1.1), 18, 0.3)
    return m


def gen_wild_wall(rng, v):
    m = M()
    ln = 5.5 if v == 0 else 4.5
    fieldwall(m, rng, (-ln, 0, 0), (-0.5, 0, 0), ragged(rng, 0.5, 1.15), 0.3, 0.27, None, 0.75)
    fieldwall(m, rng, (0.5, 0, 0), (ln, rng.uniform(-0.6, 0.6), 0), ragged(rng, 0.2, 1.1), 0.3, 0.27, None, 0.75)
    if v == 0:
        for sx in (-1, 1):
            block(m, rng, (sx * 0.55, 0, 0.65), (0.14, 0.32, 0.65), 0.6)
        for k in range(3):
            S3.stone(m, rng, (0, (-1 if k % 2 else 1) * 0.15, 0.2 + k * 0.28), (0.4, 0.2, 0.06), 0.0, None, 0.5, 0.03, 0.02)
    else:
        for k in range(2):
            stake(m, rng, (-0.45 + k * 0.9, 0, -0.1), (-0.45 + k * 0.9, 0, 1.2), 0.06, 0.3, False)
        log_between(m, rng, (-0.6, 0, 1.0), (0.55, -0.2, 0.45), 0.045, sides=6)
    rubble(m, rng, 14, ln * 0.5, -0.6, ln * 0.4, 0.4, 0.18)
    rubble(m, rng, 8, -ln * 0.6, 0.6, ln * 0.3, 0.3, 0.17)
    for k in range(3):
        ivy(m, rng, (rng.uniform(-ln, ln) * 0.8, 0.3, 0.9), 0.5, 8)
    greens(m, rng, [(rng.uniform(-ln, ln), rng.choice((-0.9, 0.9)), 0) for _ in range(5)])
    grass_foot(m, rng, [(x, y, 0) for x in range(-int(ln), int(ln) + 1) for y in (-0.5, 0.5)], 30, 0.35)
    return m


F.SETS = [
    ("lost_tower", gen_wild_tower, 1), ("lost_knight", gen_wild_knight, 1), ("lost_aqueduct", gen_wild_aqueduct, 1), ("lost_burnt", gen_wild_burnt, 1),
    ("lost_lookout", gen_wild_lookout, 1), ("lost_leanto", gen_wild_leanto, 1), ("lost_cistern", gen_wild_cistern, 1), ("lost_tomb", gen_wild_tomb, 1),
    ("lost_wayside", gen_wild_wayside, 1), ("lost_wall", gen_wild_wall, 2),
]

if __name__ == "__main__":
    F.main()

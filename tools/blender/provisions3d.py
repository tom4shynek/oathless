"""What the fires, the alchemy table and the well give (Content Bible, chapter 4): flasks, meals, the bandage, spirit
essence, and the bear's claw. Headless:
  Blender -b --factory-startup --python tools/blender/provisions3d.py -- [only=health_potion,herb_stew]
-> assets/source_models/items/<item id>.gltf, at the size they are dropped in."""
import math
import os
import random
import sys
import zlib

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import items3d as I  # noqa: E402
import resources3d as R  # noqa: E402
import wildwood as W  # noqa: E402
from items3d import NB, X, Y, cord, lathe, long_bone  # noqa: E402
from resources3d import ball, blade  # noqa: E402
from stations3d import lump, rand_unit, strip  # noqa: E402
from treasure3d import GOLD, gold, ribbon, vine  # noqa: E402
from wildwood import M, C, UP, mixc, mulc, tube, smooth01  # noqa: E402

R.OWN.update({
    "glow_minor": ("detail", False, 0.0, 0.1, "#c0281c", 0.1),
    "glow_health": ("detail", False, 0.0, 0.08, "#c00408", 0.16),
    "glow_elixir": ("detail", False, 0.0, 0.1, "#ff7a08", 0.3),
    "glow_wisp": ("detail", False, 0.0, 0.2, "#1c8cf0", 0.9),
    "glow_soup": ("detail", False, 0.0, 0.3, "#18a890", 0.22),
})


def bottle(m, prof, level, mat, hue, glass="#7c948c", n=18):
    """Glass of revolution, filled up to the height `level`, with a cork."""
    lathe(m, (0, 0, 0), prof, lambda co, nn: C(glass), "gloss_glass", n=n)
    body, last = [(0, 0.007)], prof[1]
    for r, z in prof[1:]:
        if z > level:
            f = (level - last[1]) / max(1e-5, z - last[1])
            body.append(((last[0] + (r - last[0]) * f) * 0.9, level))
            break
        body.append((r * 0.9, max(z, 0.007)))
        last = (r, z)
    body.append((0, level))
    tall = level or 1
    lathe(m, (0, 0, 0), body, lambda co, nn: mulc(hue, 0.55 + 0.65 * co.z / tall), mat, n=n)
    r, z = prof[-1]
    lathe(m, (0, 0, z - 0.012), [(0, 0), (r * 0.82, 0), (r * 0.98, 0.034), (r * 0.9, 0.04), (0, 0.04)], lambda co, nn: mulc(C("#a88458"), 0.8 + 0.5 * NB(co, 60)), "detail", n=10)


def tag(m, z, r, a, col, mark):
    """A parchment label hanging from the neck."""
    o = Vector((math.sin(a), -math.cos(a), 0))
    s = Vector((math.cos(a), math.sin(a), 0))
    c = o * r + UP * z
    tube(m, [UP * (z + 0.035) + o * 0.03, c + UP * 0.026], [0.0022] * 2, "detail", sides=4, colfn=lambda f, th, co: C("#7a6440"))
    strip(m, [c + UP * 0.026, c - UP * 0.022], 0.019, "detail", lambda p, n: mulc(C(col), 0.85 + 0.3 * NB(p, 40)), 0.002)
    strip(m, [c + UP * 0.01 + o * 0.0022, c - UP * 0.01 + o * 0.0022], 0.004, "detail", lambda p, n: C(mark), 0.0008)
    strip(m, [c + s * 0.01 + o * 0.0022, c - s * 0.01 + o * 0.0022], 0.004, "detail", lambda p, n: C(mark), 0.0008)


def water(m, rng):
    """A squat bottle of clear water in a netting of cord."""
    bottle(m, [(0, 0), (0.055, 0), (0.078, 0.016), (0.086, 0.06), (0.078, 0.104), (0.045, 0.134), (0.03, 0.15), (0.03, 0.185), (0.036, 0.19)], 0.112, "gloss_water", C("#1c5478"), "#7ca4b4")
    for k in range(6):
        for s in (-1, 1):
            pts = []
            for j in range(9):
                f = j / 8
                r = [0.081, 0.089, 0.0895, 0.0895, 0.088, 0.083, 0.07, 0.05, 0.034][j]
                a = k * math.tau / 6 + s * f * 1.25
                pts.append(Vector((math.cos(a) * r, math.sin(a) * r, 0.012 + f * 0.14)))
            tube(m, pts, [0.0026] * 9, "detail", sides=4, colfn=lambda f, th, co: C("#a08a5c"))
    cord(m, Vector((0, 0, 0.154)), UP, 0.033, 4, 0.0046, "#a08a5c")


def minor_health_potion(m, rng):
    """A little round flask of rosy brew, a greenleaf tied to its neck."""
    bottle(m, [(0, 0), (0.04, 0), (0.062, 0.02), (0.07, 0.056), (0.058, 0.092), (0.026, 0.118), (0.021, 0.15), (0.026, 0.156)], 0.078, "glow_minor", C("#7c1c14"))
    cord(m, Vector((0, 0, 0.128)), UP, 0.026, 3, 0.004, "#8a7248")
    for a, L in ((-1.3, 0.085), (-0.5, 0.07), (-2.1, 0.06)):
        d = Vector((math.cos(a), math.sin(a), -0.5)).normalized()
        blade(m, Vector((0, 0, 0.13)) + d * 0.02, d, UP, L, L * 0.5, "broad", C("#3c5c20"), C("#7c9c40"), bend=0.3)


def health_potion(m, rng):
    """A tall-shouldered bottle of deep red, sealed with wax and labelled."""
    bottle(m, [(0, 0), (0.06, 0), (0.07, 0.012), (0.083, 0.05), (0.09, 0.1), (0.078, 0.138), (0.034, 0.165), (0.027, 0.21), (0.035, 0.217)], 0.126, "glow_health", C("#580408"))
    wax = lambda co, n: mulc(C("#7c1418"), 0.8 + 0.4 * n.z)  # noqa: E731
    lathe(m, (0, 0, 0.2), [(0.032, 0), (0.037, 0.012), (0.034, 0.048), (0.02, 0.054), (0, 0.054)], wax, "gloss_wax", n=12, bump=0.12)
    for a, L in ((0.4, 0.035), (-1.2, 0.05), (2.4, 0.03), (-2.4, 0.026)):
        o = Vector((math.cos(a), math.sin(a), 0))
        tube(m, [o * 0.034 + UP * 0.21, o * 0.034 + UP * (0.21 - L * 0.6), o * 0.036 + UP * (0.21 - L)], [0.007, 0.006, 0.0075], "gloss_wax", sides=6, colfn=lambda f, th, co: C("#7c1418"))
    cord(m, Vector((0, 0, 0.176)), UP, 0.032, 3, 0.0042, "#8a7248")
    tag(m, 0.1, 0.099, -0.35, "#d8c8a0", "#8c1c18")


def ancient_elixir(m, rng):
    """Liquid amber light in a faceted flask held by golden vines."""
    bottle(m, [(0, 0.02), (0.035, 0.022), (0.08, 0.07), (0.09, 0.105), (0.066, 0.15), (0.026, 0.178), (0.021, 0.23), (0.03, 0.238)], 0.132, "glow_elixir", C("#a04c04"), "#a89c78", n=8)
    lathe(m, (0, 0, 0), [(0, 0), (0.062, 0), (0.064, 0.008), (0.048, 0.014), (0.036, 0.024), (0.046, 0.036), (0.04, 0.036), (0, 0.026)], gold(), "metal_gold", n=20)
    for k in range(4):
        a0 = k * math.tau / 4 + 0.39
        pts = []
        for j in range(11):
            f = j / 10
            r = 0.04 + 0.054 * math.sin(math.pi * min(1, f * 1.18) ** 0.9) if f < 0.84 else 0.028
            a = a0 + 0.8 * f
            pts.append(Vector((math.cos(a) * r, math.sin(a) * r, 0.03 + f * 0.165)))
        tube(m, pts, [0.006 - 0.0025 * j / 10 for j in range(11)], "metal_gold", sides=6, colfn=lambda f, th, co: mulc(GOLD, 0.9))
        p = pts[5]
        ball(m, p + p.normalized() * 0.003, 0.009, C("#ffb040"), "glow_elixir", squash=0.8)
    lathe(m, (0, 0, 0.222), [(0.026, 0), (0.034, 0.006), (0.032, 0.016), (0.018, 0.026), (0.02, 0.034), (0.012, 0.05), (0, 0.062)], gold(), "metal_gold", n=14)


def spirit_essence(m, rng):
    """A wisp of blue light caught in crystal, between dead twigs."""
    c = Vector((0, 0, 0.125))
    lathe(m, c, [(0, -0.07), (0.035, -0.058), (0.055, -0.02), (0.05, 0.02), (0.03, 0.062), (0.012, 0.1), (0, 0.135)], lambda co, n: mixc(C("#0c50a0"), C("#90e0ff"), smooth01(0.5 + (co.z - c.z) * 5)), "glow_wisp", n=14, bump=0.16, seed=4)
    for k in range(3):  # swirls of light
        a0, pts = k * math.tau / 3, []
        for j in range(15):
            f = j / 14
            r = 0.078 * math.sin(math.pi * (0.12 + 0.86 * f)) + 0.006
            a = a0 + f * 4.4
            pts.append(c + Vector((math.cos(a) * r, math.sin(a) * r, -0.075 + f * 0.2)))
        tube(m, pts, [0.001 + 0.006 * math.sin(math.pi * j / 14) for j in range(15)], "glow_wisp", sides=5, colfn=lambda f, th, co: C("#58b8f0"))
    I.root_cage(m, rng, Vector((0, 0, 0.085)), 0.085, 5, 0.009, C("#3c3428"), C("#8a7c64"), twist=1.0)
    for k in range(6):
        ball(m, c + Vector((rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), rng.uniform(-0.03, 0.14))), rng.uniform(0.003, 0.0065), C("#d0f8ff"), "glow_wisp")


def healing_bandage(m, rng):
    """A roll of clean linen with its end loose, white blossoms tucked under the string."""
    turns, n, spiral = 4.2, 60, []
    for k in range(n + 1):
        a, q = k / n * turns * math.tau - 0.35, 0.008 + 0.05 * k / n
        spiral.append((math.cos(a) * q, 0.06 + math.sin(a) * q))
    y, z = spiral[-1]
    spiral += [(y + 0.012, z - 0.028), (y + 0.034, 0.012), (y + 0.075, 0.006), (y + 0.12, 0.005)]
    ribbon(m, spiral, 0.15, 0.005, "suede", C("#e4dcc8"), C("#cfc5ac"), 0.015, 6, yaw=1.35)
    ax = Matrix.Rotation(1.35, 3, "Z") @ X
    cord(m, Vector((0, 0, 0.06)) + ax * 0.012, ax, 0.061, 3, 0.0046, "#8c4030")
    top = Vector((0, 0, 0.122)) + ax * 0.012
    for k, (d, s) in enumerate((((-0.2, -0.6), 1.0), ((0.5, -0.2), 0.8), ((0.1, 0.5), 0.75))):
        c = top + Vector((d[0], d[1], 0)) * 0.05 * s + UP * 0.008
        for j in range(6):
            a = j * math.tau / 6 + k
            o = Vector((math.cos(a), math.sin(a), 0.35)).normalized()
            blade(m, c, o, UP, 0.036 * s, 0.026 * s, "broad", C("#d8d8cc"), C("#f4f4ec"), bend=0.25)
        ball(m, c + UP * 0.006, 0.008 * s, C("#d8a838"), "detail")
    for a in (-2.6, -0.4, 0.9):
        d = Vector((math.cos(a), math.sin(a), 0.1)).normalized()
        blade(m, top, d, UP, 0.075, 0.032, "broad", C("#38541e"), C("#6c8c3c"), bend=0.35)


def roasted_meat(m, rng):
    """A crisp haunch on the bone, scored and shining with fat, on a piece of bark."""
    ax = Vector((0.94, 0.28, 0.12)).normalized()
    at = Vector((-0.13, -0.035, 0.068))
    rot = ax.to_track_quat("Z", "Y").to_matrix()

    def crust(co, n):
        f = (co - at).dot(ax)
        stripe = smooth01((0.16 - abs(math.sin(f * 62 + NB(co, 8) * 2))) * 8)
        c = mixc(C("#a0501c"), C("#5c2410"), smooth01(0.4 - n.z * 0.3 + 1.2 * NB(co, 15)))
        return mulc(mixc(c, C("#241008"), stripe * 0.8), 0.8 + 0.3 * n.z)
    lathe(m, at, [(0, 0), (0.045, 0.006), (0.077, 0.04), (0.086, 0.09), (0.077, 0.145), (0.05, 0.195), (0.028, 0.222), (0.0215, 0.235), (0.0, 0.236)], crust, "gloss_meat", n=24, axis=ax, bump=0.1, seed=2)
    long_bone(m, rng, at + ax * 0.2, at + ax * 0.335, 0.0155)
    ball(m, at + ax * 0.02 + rot @ Vector((0, 0, -0.016)), 0.034, C("#e0cfa8"), "detail", squash=0.5)
    I.bark_piece(m, rng, (0.0, 0.0, 0.004), 0.25, 0.36, 0.2, 1.1, "bark_oak", C("#6c5a44"), C("#a8845c"))
    for a, L in ((2.3, 0.1), (2.9, 0.085), (-0.9, 0.09)):
        d = Vector((math.cos(a), math.sin(a), 0.3)).normalized()
        blade(m, Vector((0.02, 0.03 if a > 0 else -0.06, 0.02)), d, UP, L, 0.03, "lance", C("#38541e"), C("#7c9c40"), bend=0.3)


def bowl(m, r, h, outer, inner, bump=0.02):
    tone = lambda co, n: mulc(outer if n.dot(Vector((co.x, co.y, 0))) >= 0 else inner, 0.78 + 0.5 * NB(Vector((co.x, co.y, co.z * 5)), 16) + 0.2 * n.z)  # noqa: E731
    lathe(m, (0, 0, 0), [(0, 0), (r * 0.5, 0), (r * 0.54, h * 0.1), (r * 0.86, h * 0.42), (r, h * 0.92), (r, h), (r * 0.93, h), (r * 0.86, h * 0.72), (r * 0.6, h * 0.3), (0, h * 0.2)], tone, "detail", n=26, bump=bump)


def spoon(m, a, b, col="#b08c5c"):
    a, b = Vector(a), Vector(b)
    tube(m, [a, (a + b) / 2 + UP * 0.006, b], [0.0075, 0.006, 0.0085], "bark_dead", sides=7, colfn=lambda f, th, co: mulc(C(col), 0.8 + 0.3 * f), cap1="flat")


def berry_snack(m, rng):
    """A heap of wild berries in a shallow wooden dish."""
    bowl(m, 0.12, 0.05, C("#8c6840"), C("#6c4c2c"))
    ball(m, Vector((0, 0, 0.03)), 0.08, C("#5c0c10"), "gloss_berry", squash=0.55)
    for k in range(60):
        a, q = rng.uniform(0, math.tau), math.sqrt(rng.random()) * 0.088
        z = 0.034 + 0.048 * (1 - (q / 0.092) ** 2)
        r = rng.uniform(0.0125, 0.0175)
        c = mulc(C(rng.choice(("#b81c20", "#9c1218", "#c8342c", "#7c1030"))), rng.uniform(0.8, 1.15))
        p = Vector((math.cos(a) * q, math.sin(a) * q, z))
        ball(m, p, r, c, "gloss_berry")
        ball(m, p + (p - Vector((0, 0, 0.0))).normalized() * r * 0.92, r * 0.22, C("#2c1408"), "detail", sub=1)
    for a in (-1.0, 0.2, 2.5, 3.6):
        d = Vector((math.cos(a), math.sin(a), 0.25)).normalized()
        blade(m, d * 0.055 + UP * 0.07, d, UP, 0.085, 0.05, "broad", C("#38541e"), C("#7c9c40"), bend=0.4)


def soup(m, r, z, col, top, mat="gloss_resin"):
    lathe(m, (0, 0, z), [(r, 0.0), (r * 0.96, 0.004), (r * 0.5, 0.006), (0, 0.006)], lambda co, n: mixc(col, top, smooth01(0.4 + 1.6 * NB(co, 26))), mat, n=24)


def mushroom_soup(m, rng):
    """Dark earthenware with a pale broth, glowcaps afloat in it."""
    bowl(m, 0.128, 0.085, C("#4c3a30"), C("#33261f"))
    soup(m, 0.113, 0.062, C("#a8845c"), C("#d8c090"))
    for x, y, s, t in ((-0.035, -0.04, 1.15, 0.3), (0.045, -0.015, 0.95, -0.35), (-0.02, 0.05, 0.85, 0.2), (0.045, 0.055, 0.65, 0.5)):
        ax = Vector((t, -0.3, 1)).normalized()
        p = Vector((x, y, 0.066))
        lathe(m, p - ax * 0.014, [(0, 0), (0.009 * s, 0.0), (0.008 * s, 0.03 * s), (0, 0.03 * s)], lambda co, n: C("#e0d4b8"), "detail", n=8, axis=ax)
        lathe(m, p, [(0, 0.012 * s), (0.03 * s, 0.006 * s), (0.034 * s, 0.014 * s), (0.025 * s, 0.031 * s), (0.009 * s, 0.04 * s), (0, 0.041 * s)], lambda co, n: mixc(C("#0c5c54"), C("#38b8a0"), smooth01(0.5 + NB(co, 50))), "glow_soup", n=14, axis=ax)
    for k in range(9):
        a, q = rng.uniform(0, math.tau), rng.uniform(0.03, 0.1)
        blade(m, Vector((math.cos(a) * q, math.sin(a) * q, 0.0695)), rand_unit(rng) * Vector((1, 1, 0)), UP, 0.02, 0.01, "broad", C("#4c6c24"), C("#7c9c40"), bend=0.1)
    spoon(m, (0.05, 0.02, 0.06), (0.15, 0.1, 0.145))


def herb_stew(m, rng):
    """A deep wooden bowl, thick and green, with chunks of meat and roots."""
    bowl(m, 0.125, 0.1, C("#9c7848"), C("#6c4c2c"))
    soup(m, 0.111, 0.076, C("#4c5818"), C("#8c8c34"))
    for x, y, s, c in ((-0.04, -0.035, 0.027, "#7c3c1c"), (0.035, -0.05, 0.023, "#8c4824"), (0.0, 0.02, 0.028, "#6c3018"), (-0.06, 0.035, 0.02, "#d08028"), (0.06, 0.015, 0.021, "#d88c30"), (0.02, 0.07, 0.02, "#7c3c1c"), (-0.005, -0.08, 0.016, "#d08028")):
        lump(m, rng, Vector((x, y, 0.082)), UP + rand_unit(rng) * 0.4, s, "gloss_meat", lambda co, n, c=c: mulc(C(c), 0.8 + 0.35 * n.z + 0.5 * NB(co, 40)), cuts=5, sub=1)
    for k in range(12):
        a, q = rng.uniform(0, math.tau), rng.uniform(0.0, 0.085)
        d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0.25)).normalized()
        blade(m, Vector((math.cos(a) * q, math.sin(a) * q, 0.088)), d, UP, rng.uniform(0.03, 0.05), 0.018, "broad", C("#38541e"), C("#84a844"), bend=0.3)
    spoon(m, (-0.05, 0.03, 0.075), (-0.145, 0.1, 0.165))


def bear_claw(m, rng):
    """A long black claw torn out with its root and a tuft of fur."""
    pts, rad = [], []
    for j in range(13):
        f = j / 12
        a = 0.35 + f * 1.75
        pts.append(Vector((-math.cos(a) * 0.15 + 0.02, 0, 0.004 + 0.03 * (1 - f) + math.sin(a) * 0.0)) + Y * (math.sin(a) * 0.135 - 0.09))
        rad.append(0.032 * (1 - f) ** 0.62 + 0.0012)
    tube(m, pts, rad, "gloss_flint", sides=12, colfn=lambda f, th, co: mixc(mixc(C("#5c4a38"), C("#1c1612"), smooth01(f * 2.2)), C("#8c7858"), 0.5 * smooth01((math.sin(th) - 0.55) * 3) + 0.35 * smooth01(f * 4 - 3)))
    d = (pts[0] - pts[1]).normalized()
    ball(m, pts[0] + d * 0.004, 0.033, C("#3c261a"), "detail", squash=0.9)
    for k in range(110):  # fur round the root
        n = (rand_unit(rng) - d * 0.0)
        n = (n - d * n.dot(d)).normalized()
        o = pts[0] - d * rng.uniform(-0.004, 0.018) + n * 0.029
        I.lock(m, o, (d * 1.0 + n * 0.55 + UP * 0.1 + rand_unit(rng) * 0.25).normalized(), n, rng.uniform(0.05, 0.085), 0.02, C("#1c120c"), C("#4c3424"), C("#7c5c40"))


ALL = [water, minor_health_potion, health_potion, ancient_elixir, spirit_essence, healing_bandage, roasted_meat, berry_snack, mushroom_soup, herb_stew, bear_claw]


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = next((a[5:].split(",") for a in argv if a.startswith("only=")), None)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.data.images.load(os.path.join(W.PROJECT, "assets", "source_models", "creatures", "textures", "cr_fur.png"))
    W.OUT = I.OUT
    for fn in ALL:
        name = fn.__name__
        if only and name not in only:
            continue
        m = M()
        fn(m, random.Random(zlib.crc32(("provision-" + name).encode())))
        for k, v in enumerate(m.verts):  # nothing under the ground
            if v.z < 0.001:
                m.verts[k] = Vector((v.x, v.y, 0.001))
        ob = m.object(name, bpy.context.scene.collection)
        W.export(ob)
        R.refresh(name)
        print("ITEM  %-20s %6d tris" % (name, sum(len(f[0]) - 2 for f in m.faces)), [round(x, 2) for x in ob.dimensions])


if __name__ == "__main__":
    main()

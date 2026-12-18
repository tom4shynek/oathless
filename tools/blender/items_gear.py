"""The four materials the better gear asks for (Content Bible v2, chapter 6): hardwood, mooncap, forest bloom and primal
essence, as they lie on the ground; and the enchanting stone of the White Stag. Same parts and folder as items3d.py. Run headless:
  Blender -b --factory-startup --python tools/blender/items_gear.py -- [only=mooncap]"""
import math
import os
import sys

from mathutils import Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import items3d as I  # noqa: E402
from items3d import R, M, C, UP, X, mixc, mulc, tube, smooth01, lathe, cord, ball, blade, around  # noqa: E402
from wildwood_build import log_between  # noqa: E402

R.OWN.update({
    "glow_moonlit": ("detail", False, 0.0, 0.4, "#8ea6f0", 0.28),
    "glow_primal": ("detail", False, 0.0, 0.35, "#5cae1c", 0.5),
    "glow_heart": ("detail", False, 0.0, 0.4, "#f0a030", 1.0),
    "glow_petal": ("herbs", True, 0.0, 0.6, "#d88a20", 0.22),
    "glow_stag": ("detail", False, 0.0, 0.3, "#9cf8e8", 1.2),
    "glow_stone": ("detail", False, 0.0, 0.35, "#20e8c8", 0.35),
    "glow_crystal": ("detail", False, 0.0, 0.1, "#e8fffb", 3.0),
})


def hardwood(m, rng):
    """Three split billets of old dark oak, dense and heavy, bound with bark."""
    for a, b, r, c in (((-0.3, -0.075, 0.07), (0.3, -0.065, 0.072), 0.07, "#a08068"), ((-0.28, 0.078, 0.068), (0.32, 0.07, 0.07), 0.068, "#8c6c54"), ((-0.31, 0.0, 0.185), (0.27, 0.01, 0.19), 0.066, "#98785e")):
        log_between(m, rng, Vector(a), Vector(b), r, "bark_oak", lambda f, th, co, c=c: mulc(C(c), 0.8 + 0.3 * noise.noise(co * 9)), segs=3, sag=0.0, caps=("flat", "flat"), sides=12)
    for x in (-0.16, 0.15):
        ring = [(math.cos(t) * 0.152, 0.105 + math.sin(t) * 0.16) for t in [k * math.tau / 20 for k in range(21)]]
        tube(m, [Vector((x + 0.006 * math.sin(k), y * (0.75 if z > 0.16 else 1.0), max(0.004, z))) for k, (y, z) in enumerate(ring)], [0.011] * 21, "detail", sides=6, colfn=lambda f, th, co: mulc(C("#6c4a30"), 0.8 + 0.3 * math.sin(f * 120)))


def mooncap(m, rng):
    """A silver mushroom whose cap is lit like the moon, with two young ones."""
    for base, h, r, lean in ((Vector((0, 0, 0)), 0.2, 0.125, X * 0.12), (Vector((0.1, -0.05, 0)), 0.12, 0.066, X * 0.5), (Vector((-0.09, -0.06, 0)), 0.09, 0.052, -X * 0.5)):
        top = base + (UP + lean).normalized() * h
        tube(m, [base, base.lerp(top, 0.35) - lean * 0.02, base.lerp(top, 0.7), top], [r * 0.3, r * 0.2, r * 0.17, r * 0.2], "detail", sides=10, colfn=lambda f, th, co: mixc(C("#6c7488"), C("#d8e0f0"), f), cap0="flat")
        ax = (UP + lean * 0.8).normalized()
        c = top - ax * r * 0.1
        spot = lambda co, n, c=c, r=r: mixc(mixc(C("#f4f6ff"), C("#7c8cc4"), smooth01(((co - c).length / r - 0.55) * 1.6)), C("#5868a8"), smooth01((noise.noise(co * 34 / (r * 8)) - 0.25) * 5) * 0.7)  # noqa: E731
        lathe(m, c, [(r * 1.0, -0.02 * r), (r * 0.98, r * 0.12), (r * 0.82, r * 0.42), (r * 0.5, r * 0.68), (r * 0.2, r * 0.78), (0, r * 0.8)], spot, "glow_moonlit", n=24, axis=ax, bump=0.04, seed=r * 40)
        lathe(m, c, [(r * 0.17, r * 0.12), (r * 0.6, r * 0.1), (r * 0.94, r * 0.0), (r, -0.02 * r)], lambda co, n: mulc(C("#a8b6dc"), 0.8 + 0.35 * math.sin(math.atan2(co.y, co.x) * 30)), "glow_moonlit", n=30, axis=ax)
        hoop = [c - ax * r * 0.5 + (UP.cross(ax) * 0 + Vector((math.cos(t), math.sin(t), 0)) * r * 0.27) for t in [k * math.tau / 14 for k in range(15)]]
        tube(m, hoop, [r * 0.05] * 15, "detail", sides=5, colfn=lambda f, th, co: C("#c4cce0"))
    for k in range(6):
        R.ring(m, rng, around(rng, 1, 0) * rng.uniform(0.02, 0.09), UP, 4, 0.06, 0.028, 0.5, "lance", C("#42602e"), C("#68883e"), segs=1, start=k)


def forest_bloom(m, rng):
    """A great amber blossom of the old forest, its heart alight, on a cut stem with two leaves."""
    stem = [Vector((0.03, 0.16, 0.012)), Vector((0.0, 0.07, 0.03)), Vector((0, 0, 0.055))]
    tube(m, stem, [0.011, 0.012, 0.016], "bark_oak", sides=8, colfn=lambda f, th, co: C("#7c8a58"), cap0="flat")
    for s in (-1, 1):
        blade(m, stem[1], Vector((s, 0.5, 0.12)), UP, 0.2, 0.12, "broad", C("#42602c"), C("#7c9c48"), bend=0.35, fold=0.3, segs=4)
    c = Vector((0, -0.01, 0.06))
    ax = (UP - Vector((0, 0.35, 0))).normalized()
    for n, ln, rise, a, b, mat in ((8, 0.2, 0.12, "#7c3a14", "#e09a3c", "foliage_herbs"), (7, 0.165, 0.5, "#a4501c", "#f0b858", "glow_petal"), (6, 0.12, 0.9, "#c06c20", "#ffd888", "glow_petal")):
        R.ring(m, rng, c, ax, n, ln, ln * 0.62, rise, "petal", C(a), C(b), bend=-0.2, fold=0.28, mat=mat, start=ln * 20, segs=4)
    ball(m, c + ax * 0.035, 0.026, C("#ffdc90"), "glow_heart", sub=2)
    for k in range(12):
        o = (ax * 1.5 + around(rng, 1, 0)).normalized()
        e = c + ax * 0.035 + o * 0.085
        tube(m, [c + ax * 0.04, e], [0.0022, 0.0022], "detail", sides=3, colfn=lambda f, th, co: C("#d8a860"))
        ball(m, e, 0.0075, C("#ffdc90"), "glow_heart", sub=1)


def primal_essence(m, rng):
    """The first green fire of the forest: a seed of light in a whirl of living shoots."""
    c = Vector((0, 0, 0.14))
    lathe(m, c, [(0, -0.075), (0.04, -0.055), (0.062, -0.01), (0.054, 0.035), (0.03, 0.078), (0.011, 0.115), (0, 0.14)],
          lambda co, n: mixc(C("#f4ffb0"), C("#2c7c18"), smooth01((co.z - 0.09) * 5)), "glow_primal", n=18, bump=0.14, seed=5)
    for k in range(7):
        a0 = k * math.tau / 7
        h = rng.uniform(0.2, 0.3)
        pts = []
        for i in range(10):
            t = i / 9
            a = a0 + t * 2.9
            r = 0.03 + 0.075 * math.sin(math.pi * min(1, t * 1.05 + 0.1))
            pts.append(Vector((math.cos(a) * r, math.sin(a) * r, 0.02 + h * t)))
        gold = k % 2 == 0
        tube(m, pts, [0.012 * math.sin(math.pi * (0.14 + 0.84 * i / 9)) + 0.0008 for i in range(10)], "bark_oak" if gold else "glow_primal", sides=6, colfn=lambda f, th, co, g=gold: mixc(C("#8a7450" if g else "#1c4c10"), C("#c8b070" if g else "#a8e048"), f))
        for j in (5, 8):
            blade(m, pts[j], around(rng, 1, 0.5), UP, 0.05, 0.034, "broad", C("#4c7c28"), C("#a8d058"), bend=0.4, segs=2)
    for k in range(8):
        ball(m, c + around(rng, 1, rng.uniform(-0.2, 2.0)) * rng.uniform(0.1, 0.16), rng.uniform(0.004, 0.009), C("#f0ffa8"), "glow_heart", sub=1)


def enchanting_stone(m, rng):
    """What the White Stag leaves: a little river pebble that shines all through, a few flakes of dark crust left on it
    and three small crystals breaking out of its top."""
    r = 0.032
    prof = [(0, 0.0), (r * 0.7, r * 0.04), (r * 1.0, r * 0.3), (r * 1.02, r * 0.55), (r * 0.82, r * 0.86), (r * 0.42, r * 1.02), (0, r * 1.06)]
    lathe(m, Vector((0, 0, 0)), prof, lambda co, n: mixc(C("#3c8a82"), C("#12302e"), smooth01(0.45 + 0.8 * noise.noise(co * 45) - (co.z / r - 0.5) * 0.6)), "glow_stone", n=18, bump=0.06, seed=7)
    def surf(a, z):
        rr = next((r0 + (r1 - r0) * (z - z0) / max(1e-6, z1 - z0)) for (r0, z0), (r1, z1) in zip(prof, prof[1:]) if z0 <= z <= z1)
        return Vector((math.cos(a) * (rr + 0.0006), math.sin(a) * (rr + 0.0006), z))
    for k in range(5):  # cracks with the light coming through
        a = k * math.tau / 5 + rng.uniform(-0.25, 0.25)
        pts = []
        for i in range(6):
            z = r * (0.1 + 0.16 * i)
            a += rng.uniform(-0.22, 0.22)
            pts.append(surf(a, min(z, r * 0.98)))
        tube(m, pts, [0.0016, 0.003, 0.0036, 0.0034, 0.0026, 0.0012], "glow_crystal", sides=4, colfn=lambda f, th, co: C("#f0fffc"))
    top = Vector((0, 0, r * 0.96))
    for k, (tilt, ln, w) in enumerate(((0.12, 0.034, 0.008), (0.6, 0.022, 0.006), (-0.65, 0.019, 0.005))):
        a = k * 2.2
        ax = (UP + Vector((math.cos(a), math.sin(a), 0)) * tilt).normalized()
        lathe(m, top + Vector((math.cos(a), math.sin(a), 0)) * (0.006 if k else 0.0), [(0.0, 0.0), (w, ln * 0.1), (w * 0.95, ln * 0.7), (0.0, ln)], lambda co, n: C("#ffffff"), "glow_crystal", n=6, axis=ax)

if __name__ == "__main__":
    I.ITEMS = [(f.__name__, R.drop(f)) for f in (hardwood, mooncap, forest_bloom, primal_essence, enchanting_stone)]
    I.main()

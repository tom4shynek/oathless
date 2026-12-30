"""The oaths of the camp's people: round wooden tokens on a cord, each with its owner's sign inlaid (docs: the quest rework).
As they lie on the ground; tools/render/item_icons.gd photographs them for the backpack.

  Blender -b --factory-startup --python tools/blender/oath_tokens.py -- [only=oath_tor]
-> assets/source_models/items/oath_<person>.gltf"""
import math
import os
import random
import sys
import zlib

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import items3d as I  # noqa: E402
import resources3d as R  # noqa: E402
import wildwood as W  # noqa: E402
from mathutils import Matrix, Vector, noise  # noqa: E402
from wildwood import C, M, UP, mixc, mulc, tube  # noqa: E402

V = Vector


def arc(cx, cy, r, a, b, n=12, ry=None):
    return [(cx + r * math.cos(math.radians(a + (b - a) * k / n)), cy + (ry or r) * math.sin(math.radians(a + (b - a) * k / n))) for k in range(n + 1)]


# person -> (wood, inlay, cord, inlay's material, [strokes in -1..1, width])
SIGNS = {
    "bram": ("#6e4c2c", "#e0a848", "#8a6a3c", "metal_gold", [([(-0.62, 0.0), (0, 0.62), (0.62, 0.0)], 1.3), ([(-0.44, 0.1), (-0.44, -0.55), (0.44, -0.55), (0.44, 0.1)], 1.0), ([(-0.13, -0.5), (-0.13, -0.1), (0.13, -0.1), (0.13, -0.5)], 0.8)]),
    "joan": ("#8a5c34", "#d8643c", "#5a4630", "detail", [([(-0.7, -0.62), (-0.7, 0.05), (0, 0.66), (0.7, 0.05), (0.7, -0.62)], 1.2), ([(-0.7, 0.05), (0.7, 0.05)], 0.9), ([(-0.24, -0.62), (-0.24, 0.05)], 0.8), ([(0.24, -0.62), (0.24, 0.05)], 0.8), ([(0, 0.05), (0, 0.6)], 0.7)]),
    "edric": ("#4c3826", "#e6dcc0", "#6a5038", "detail", [(arc(-0.3, 0, 0.72, -75, 75, 14), 1.2), ([(-0.12, 0.69), (-0.12, -0.69)], 0.5), ([(-0.66, 0), (0.7, 0)], 0.9), ([(0.48, 0.2), (0.72, 0), (0.48, -0.2)], 0.9)]),
    "tor": ("#3a2e28", "#c8ccd0", "#2e2622", "metal_gold", [([(0, 0.2), (0, -0.72)], 1.3), ([(-0.52, 0.42), (0.52, 0.42)], 3.0), ([(-0.52, 0.2), (0.4, 0.2)], 1.6)]),
    "maud": ("#7a5a34", "#f0c850", "#6a8a48", "metal_gold", [([(0, -0.75), (0, 0.45)], 0.8)] + [([(0, y), (s * 0.3, y + 0.28)], 1.7) for y in (-0.2, 0.04, 0.28) for s in (-1, 1)] + [([(0, 0.45), (0, 0.72)], 1.7)]),
    "grimble": ("#58563a", "#94c050", "#c8b890", "detail", [(arc(0, -0.08, 0.36, 0, 360, 18, 0.42), 1.1), ([(-0.33, 0.12), (-0.8, 0.42), (-0.36, -0.14)], 1.0), ([(0.33, 0.12), (0.58, 0.28), (0.5, 0.08), (0.36, -0.14)], 1.0),
                                                            ([(-0.16, 0.05), (-0.1, 0.05)], 1.7), ([(0.1, 0.05), (0.16, 0.05)], 1.7), ([(-0.16, -0.26), (0.0, -0.32), (0.16, -0.26)], 0.7)]),
    "aldous": ("#5a2a22", "#e4c070", "#7a2820", "metal_gold", [([(-0.5, 0.5), (0.5, 0.5), (0.5, -0.05), (0.0, -0.68), (-0.5, -0.05), (-0.5, 0.5)], 1.1), ([(0, 0.3), (0, -0.42)], 1.3), ([(-0.2, 0.12), (0.2, 0.12)], 0.9)]),
    "wren": ("#6a5636", "#6cc858", "#4a8048", "detail", [([(0, -0.75), (0, 0.6)], 0.7), ([(0, -0.45), (0.4, -0.1), (0.36, 0.3), (0, 0.72), (-0.36, 0.3), (-0.4, -0.1), (0, -0.45)], 1.1), ([(0, -0.1), (0.24, 0.14)], 0.6), ([(0, -0.1), (-0.24, 0.14)], 0.6), ([(0, 0.18), (0.18, 0.36)], 0.6), ([(0, 0.18), (-0.18, 0.36)], 0.6)]),
    "ingrith": ("#46464e", "#78b4ff", "#50607c", "detail", [([(0, -0.7), (0, 0.7)], 1.1), ([(0, 0.62), (0.42, 0.24), (0, -0.1)], 1.0), ([(0, 0.1), (-0.42, -0.2), (0, -0.52)], 1.0), (arc(0.4, -0.44, 0.09, 0, 360, 8), 0.7), (arc(-0.4, 0.44, 0.09, 0, 360, 8), 0.7)]),
    "cuthbert": ("#7c6446", "#f0e4c4", "#54402c", "detail", [([(0, -0.42), (0, 0.36)], 0.8), ([(0, 0.36), (-0.3, 0.48), (-0.66, 0.38), (-0.66, -0.4), (-0.3, -0.3), (0, -0.42)], 1.0), ([(0, 0.36), (0.3, 0.48), (0.66, 0.38), (0.66, -0.4), (0.3, -0.3), (0, -0.42)], 1.0),
                                                             ([(-0.5, 0.14), (-0.16, 0.12)], 0.5), ([(0.16, 0.12), (0.5, 0.14)], 0.5), ([(-0.5, -0.1), (-0.16, -0.12)], 0.5), ([(0.16, -0.12), (0.5, -0.1)], 0.5)]),
    "rook": ("#2c2a30", "#b83a34", "#58262a", "detail", [([(0, 0.02), (0, -0.74)], 1.9), ([(-0.34, 0.06), (0.34, 0.06)], 1.3), ([(0, 0.06), (0, 0.5)], 1.3), (arc(0, 0.6, 0.1, 0, 360, 8), 0.9)]),
}


def token(nid):
    wood, inlay, cord, mat, strokes = SIGNS[nid]
    rng = random.Random(zlib.crc32(nid.encode()))
    m = M()
    r, sd = 0.2, rng.uniform(0, 40)
    edge = [V((math.cos(k * math.tau / 32), math.sin(k * math.tau / 32), 0)) * r * (1 + 0.03 * noise.noise(V((math.cos(k * math.tau / 32) * 2, math.sin(k * math.tau / 32) * 2, sd)))) for k in range(32)]
    top = lambda p, rho: 0.05 + (0.012 if 0.8 < rho < 0.95 else -0.006 if rho >= 0.99 else 0.0)  # noqa: E731  a raised rim

    def col(co, rho, n):
        rings = 0.5 + 0.5 * math.sin((co.xy - V((0.03, 0.02))).length * 210 + 3 * noise.noise(co * 9))
        c = mixc(mulc(C(wood), 0.75), mulc(C(wood), 1.35), rings * 0.7)
        return mulc(c, 0.55 if rho > 0.97 or 0.74 < rho < 0.8 else 1.15 if rho > 0.8 else 1.0)
    I.slab(m, edge, top, lambda p, rho: 0.0, col, "detail", rings=14)
    k = r * 0.76
    for pts, w in strokes:
        rad = 0.0078 * w
        tube(m, [V((x * k, y * k, 0.05)) for x, y in pts], [rad] * len(pts), mat, sides=6, colfn=lambda f, th, co: mulc(C(inlay), 0.85 + 0.3 * noise.noise(co * 40)), cap0="flat", cap1="flat", cap_mat=mat)
    # the cord through the hole at its top
    loop = [V((0, r * 0.88, 0.075)), V((0.03, r * 1.12, 0.05)), V((0.1, r * 1.5, 0.014)), V((0.06, r * 1.85, 0.012)), V((-0.05, r * 1.88, 0.012)), V((-0.1, r * 1.5, 0.014)), V((-0.03, r * 1.12, 0.05)), V((0, r * 0.88, 0.075))]
    tube(m, loop, [0.011] * len(loop), "detail", sides=6, colfn=lambda f, th, co: mulc(C(cord), 0.75 + 0.35 * math.sin(f * 300)))
    I.lathe(m, (0, r * 0.88, 0.055), [(0.0, 0.0), (0.02, 0.0), (0.024, 0.012), (0.014, 0.018), (0, 0.018)], lambda co, n: C(cord), "detail", n=10)
    return m


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = next((a[5:].split(",") for a in argv if a.startswith("only=")), None)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    W.OUT = I.OUT
    for nid in SIGNS:
        name = "oath_" + nid
        if only and name not in only:
            continue
        m = token(nid)
        W.export(m.object(name, bpy.context.scene.collection))
        R.refresh(name)
        print("ITEM %-18s %6d tris" % (name, sum(len(f[0]) - 2 for f in m.faces)))


if __name__ == "__main__":
    main()

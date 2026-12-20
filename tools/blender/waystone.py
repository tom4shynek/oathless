"""The Waystone by the homestead: the old people's stone that takes the player home from anywhere.
Weathered granite and moss like the rest of the kit, its signs glowing a soft blue (not the teal of
the other rune stones), so that it reads as the one stone that still works. Four proposals:

  waystone_01  a tall menhir on a two-step round dais with a blue ring inlaid round it
  waystone_02  an upright stone ring on two footings, a ring of blue signs inside it
  waystone_03  a carved pillar with a cup, a blue crystal floating over it, three small stones round
  waystone_04  three leaning stones round a flat disc with a blue spiral cut in it

  waystone_01 was chosen and is the only one built by default; `proposals` builds the other three too.

  Blender -b --factory-startup --python tools/blender/waystone.py -- [proposals] [only=waystone_02]
-> assets/source_models/wildwood/waystone_NN.gltf (+ catalog.json); the game lights it (StationYard).
"""
import math
import os
import sys

from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forest_finds as F  # noqa: E402  (sets W up for the 3D kit)
import resources3d as R  # noqa: E402
import wildwood as W  # noqa: E402
from forest_finds import fern_spots, menhir  # noqa: E402
from goblin_camp import grass_foot  # noqa: E402
from locations import block, drum, greens, rock, rot  # noqa: E402
from wildwood import C, M, UP, tube  # noqa: E402

V = Vector
BLUE = C("#3a8cd8")  # the vertex colour of the lit signs (the material adds its glow)
R.OWN["glow_way"] = ("detail", False, 0.0, 0.5, "#6cbcff", 0.9)


def blue(m, k0=0):
    """The signs made since face k0 glow blue instead of teal."""
    for i in range(k0, len(m.faces)):
        f = m.faces[i]
        if f[3] == "glow_rune":
            m.faces[i] = (f[0], f[1], (BLUE,) * len(f[2]), "glow_way", f[4])


def ring(m, c, r, w, z, n=40, lift=0.0, axis="z"):
    """A thin blue ring: lying (axis z) or standing facing -Y (axis y)."""
    pts = []
    for k in range(n + 1):
        a = k * math.tau / n
        if axis == "z":
            pts.append(V(c) + V((math.cos(a) * r, math.sin(a) * r, z + lift)))
        else:
            pts.append(V(c) + V((math.cos(a) * r, 0, z + math.sin(a) * r)))
    tube(m, pts, [w] * len(pts), "glow_way", sides=5, colfn=lambda f, th, co: BLUE)


def dais(m, rng, r=1.55, steps=2):
    h = 0.0
    for s in range(steps):
        rr = r * (1.0 - 0.28 * s)
        drum(m, rng, (0, 0, h), rr, 0.2, 0.55 - 0.15 * s)
        h += 0.2
    return h


def foot(m, rng, r=1.7, n=7):
    """Loose stones, ferns and grass round the foot."""
    for k in range(n):
        a = k * math.tau / n + rng.uniform(-0.3, 0.3)
        rock(m, rng, (0.22, 0.18, 0.14), (math.cos(a) * r, math.sin(a) * r * 0.9, 0), 0.75, subdiv=2)
    greens(m, rng, fern_spots(rng, 4, r * 0.9, r * 1.2))
    grass_foot(m, rng, fern_spots(rng, 8, r * 0.8, r * 1.25), 10, 0.22)


def gen_waystone(rng, v):
    m = M()
    if v == 0:  # the menhir on its dais
        top = dais(m, rng)
        k0 = len(m.faces)
        menhir(m, rng, (0, 0, top - 0.05), 0.52, 0.32, 2.7, rot(x=-0.03), 0.4, 5)
        blue(m, k0)
        ring(m, (0, 0, 0), 0.92, 0.016, top + 0.005)
        foot(m, rng)
    elif v == 1:  # the standing ring
        top = dais(m, rng, 1.6, 1)
        for x in (-1.08, 1.08):
            block(m, rng, (x, 0, top + 0.3), (0.34, 0.3, 0.3), 0.6)
        c = V((0, 0, top + 1.55))
        pts = [c + V((math.cos(a) * 1.2, 0, math.sin(a) * 1.2)) for a in [k * math.tau / 36 for k in range(37)]]
        col = W.rock_colour(rng, 0.45, "#b4bcc4")
        tube(m, pts, [0.2 + 0.03 * math.sin(k * 1.7) for k in range(37)], "granite", sides=10, colfn=lambda f, th, co: col(co, UP) if callable(col) else col)
        ring(m, c, 1.0, 0.018, 0, n=36, axis="y")
        k0 = len(m.faces)
        for a in range(8):  # signs on the ring's face
            ang = a * math.tau / 8 + 0.2
            p = c + V((math.cos(ang) * 1.2, -0.2, math.sin(ang) * 1.2))
            F.sign(m, rng, p, (0, -1, 0), 0.16)
        for x in (-1.08, 1.08):
            F.sign(m, rng, (x, -0.31, top + 0.3), (0, -1, 0), 0.2)
        blue(m, k0)
        foot(m, rng, 1.8)
    elif v == 2:  # the pillar and the floating crystal
        top = dais(m, rng, 1.25, 1)
        block(m, rng, (0, 0, top + 0.65), (0.3, 0.3, 0.65), 0.45)
        k0 = len(m.faces)
        for n, s in (((0, -1, 0), 1), ((1, 0, 0), -1), ((-1, 0, 0), 1)):
            for z in (0.4, 0.85):
                F.sign(m, rng, V(n) * 0.31 + V((0, 0, top + z)), n, 0.2)
        blue(m, k0)
        drum(m, rng, (0, 0, top + 1.3), 0.42, 0.16, 0.3, r2=0.3)
        c = V((0, 0, top + 1.95))
        pts = [c + V((0, 0, -0.42)), c + V((0, 0, 0.05)), c + V((0, 0, 0.42))]
        tube(m, pts, [0.0, 0.17, 0.0], "glow_way", sides=6, colfn=lambda f, th, co: C("#a8dcff"))
        ring(m, (0, 0, 0), 0.75, 0.014, top + 1.465)
        for k in range(3):
            a = k * math.tau / 3 + 0.5
            rock(m, rng, (0.32, 0.26, 0.5), (math.cos(a) * 1.0, math.sin(a) * 1.0, top), 0.6, tilt=rot(x=0.15 * math.sin(a), y=0.15 * math.cos(a)), subdiv=2)
        foot(m, rng, 1.5)
    else:  # three stones round a disc with a spiral
        drum(m, rng, (0, 0, 0), 1.0, 0.14, 0.5)
        pts = []
        for k in range(70):
            t = k / 69
            a = t * 2.6 * math.tau
            r = 0.1 + 0.75 * t
            pts.append(V((math.cos(a) * r, math.sin(a) * r, 0.147)))
        tube(m, pts, [0.02] * len(pts), "glow_way", sides=4, colfn=lambda f, th, co: BLUE)
        for k in range(3):
            a = k * math.tau / 3 - math.pi / 2
            at = V((math.cos(a) * 1.45, math.sin(a) * 1.45, 0))
            k0 = len(m.faces)
            s = F.M()
            menhir(s, rng, (0, 0, 0), 0.4, 0.26, 1.9, rot(x=-0.12), 0.55, 3)
            blue(s, 0)
            F.into(m, s, at, Matrix.Rotation(a + math.pi / 2, 3, "Z"))
        foot(m, rng, 2.0, 8)
    return m


SETS = [("waystone", gen_waystone, 4)]


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = next((a[5:].split(",") for a in argv if a.startswith("only=")), None)
    if only is None and "proposals" not in argv:
        only = ["waystone_01"]  # the chosen one (2026-12-20); `proposals` builds all four again
    names = ["waystone_%02d" % (v + 1) for v in range(4)]
    W.catalogue = lambda: [("waystone_%02d" % (v + 1), "structure", lambda r, vv: gen_waystone(r, vv), v) for v in range(4)
                           if only is None or "waystone_%02d" % (v + 1) in only]
    W.build(None)
    for n in names:
        if only is None or n in only:
            R.refresh(n)


if __name__ == "__main__":
    main()

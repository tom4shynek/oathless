"""Hand tools for the 3D hero – stone axe and stone pickaxe – and the dropped
wood / stone pieces (Blender 5.x, headless).

Primitive tools in the Wildwood look, from the kit's own textures: a greyed,
slightly crooked wooden haft, a knapped granite head, rawhide lashing.

Convention (Godot axes after export): the grip – where the hand closes – is the
origin, the haft runs up +Y, the striking edge / point faces +Z.

Output: assets/source_models/tools/<tool>.gltf (+ .bin, textures/)
Usage:  Blender -b --factory-startup --python tools/blender/tools3d.py
"""

import math
import os
import random
import sys
import zlib

import bmesh
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wildwood as W  # noqa: E402
from wildwood import M, C, UP, tube, box_uv  # noqa: E402

W.MODE3D = True
W.TEX_DIR = os.path.join(W.PROJECT, "assets", "source_models", "wildwood_3d", "textures")
W.OUT = os.path.join(W.PROJECT, "assets", "source_models", "tools")

FWD = Vector((0, -1, 0))  # Blender -Y = Godot +Z: where the edge faces


def haft(m, rng, length=0.78):
    pts = []
    for k in range(6):
        t = k / 5
        bend = math.sin(t * math.pi) * 0.015
        pts.append(Vector((bend * 0.5, -bend, -0.14 + t * length)))
    radii = [0.019, 0.02, 0.019, 0.018, 0.019, 0.021]
    tube(m, pts, radii, "bark_dead", sides=8, colfn=lambda f, th, co: C("#cfc6b8", 0.95 - 0.15 * f),
         cap0="flat", cap1="flat", rng=rng)
    return pts[-1]


def lashing(m, centre, r, n=5, h=0.05, col="#6b4a32"):
    for k in range(n):
        z = centre.z - h / 2 + h * k / max(1, n - 1)
        a = Vector((centre.x, centre.y, z - 0.006))
        b = Vector((centre.x, centre.y, z + 0.006))
        tube(m, [a, b], [r, r], "bark_dead", sides=8, colfn=lambda f, th, co, c=C(col): c)


def stone_head(m, rng, size, at, rot=Matrix.Identity(4)):
    bm = W.rock_bm(rng, size, cuts=7, roughness=0.04, subdiv=3)
    zmid = (max(v.co.z for v in bm.verts) + min(v.co.z for v in bm.verts)) / 2
    for v in bm.verts:
        v.co.z -= zmid
    bmesh.ops.transform(bm, matrix=Matrix.Translation(at) @ rot, verts=bm.verts)
    bm.normal_update()
    m.add_bm(bm, "granite", box_uv(0.5), lambda co, n: C("#b8b6b0"), sharp=math.radians(30))
    bm.free()


def gen_axe(rng):
    m = M()
    top = haft(m, rng)
    hz = top.z - 0.08
    # A flat wedge blade through the haft, edge forward; a short butt behind.
    stone_head(m, rng, (0.11, 0.035, 0.085), Vector((0, -0.085, hz)), Matrix.Rotation(math.pi / 2, 4, "Z"))
    stone_head(m, rng, (0.035, 0.03, 0.04), Vector((0, 0.035, hz)))
    lashing(m, Vector((0, 0, hz)), 0.027, 6, 0.07)
    lashing(m, Vector((0, 0, 0.02)), 0.023, 7, 0.12, "#4e3626")  # grip wrap
    return m


def gen_pickaxe(rng):
    m = M()
    top = haft(m, rng)
    hz = top.z - 0.05
    # Long two-ended head across the haft: a point forward (down-curved), a chisel behind.
    for side, ln in ((-1, 0.2), (1, 0.13)):
        stone_head(m, rng, (0.03, ln * 0.5, 0.03), Vector((0, side * ln * 0.45, hz - 0.015 * (1 if side < 0 else 0))),
                   Matrix.Rotation(-side * 0.12, 4, "X"))
    lashing(m, Vector((0, 0, hz)), 0.03, 7, 0.08)
    lashing(m, Vector((0, 0, 0.02)), 0.023, 7, 0.12, "#4e3626")
    return m


def gen_drop_wood(rng):
    """A chopped length of log lying on its side: bark, pale sawn ends (reads from above)."""
    m = M()
    L, r = 0.55, 0.12
    pts = [Vector((-L / 2 + L * k / 3, 0, r)) for k in range(4)]
    tube(m, pts, [r, r * 1.02, r * 0.98, r], "bark_pine", sides=10,
         colfn=lambda f, th, co: C("#e0d6c8"), cap0="flat", cap1="flat", rng=rng)
    return m


def gen_drop_stone(rng):
    """A fist-sized lump of granite with a fresh, pale broken face."""
    m = M()
    bm = W.rock_bm(rng, (0.16, 0.13, 0.11), cuts=6, roughness=0.05, subdiv=3)
    bm.normal_update()
    m.add_bm(bm, "granite", box_uv(0.6), lambda co, n: C("#d8d6d0") if n.z > 0.3 else C("#a8a8a4"),
             sharp=math.radians(30))
    bm.free()
    return m


TOOLS = [("stone_axe", gen_axe), ("stone_pickaxe", gen_pickaxe), ("drop_wood", gen_drop_wood),
         ("drop_stone", gen_drop_stone)]


def main():
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(W.OUT, exist_ok=True)
    coll = bpy.data.collections.new("Tools")
    bpy.context.scene.collection.children.link(coll)
    for name, fn in TOOLS:
        rng = random.Random(zlib.crc32(("tool-" + name).encode()))
        m = fn(rng)
        ob = m.object(name, coll)
        W.export(ob)
        print("  %-16s %5d tris" % (name, sum(len(f[0]) - 2 for f in m.faces)))


if __name__ == "__main__":
    main()

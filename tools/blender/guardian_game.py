"""The light game version of the Corrupted Forest Guardian (guardian.py): body, spikes, teeth, eyes and heart become one
thinned mesh with baked textures (the sap veins are painted on), the moss keeps its tufts as three triangles each, and the
crown, ivy and stones stay kit meshes. Then creatures_rig.py gives it bones and movements. About 10 minutes.

  Blender -b --factory-startup --python tools/blender/guardian_game.py
    -> assets/source_models/creatures/corrupted_guardian.gltf + textures/"""
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import guardian as B  # noqa: E402
import creatures as C  # noqa: E402
import creatures_game as G  # noqa: E402
import sculpt as S  # noqa: E402

FID, TRIS, SIZE, REACH = "corrupted_guardian", 24000, 4096, 0.026
MOSS = 0.45  # share of the tufts that stay


def thin(ob, share):
    """Fewer tufts, each a little wider."""
    st = ob["stations"] * 3
    P = S.verts(ob)
    n = len(P) // st
    keep = np.random.default_rng(3).random(n) < share
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep[v.index // st]], context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()


def main():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.MATS["root_bark"] = ("none", 0.9, 0.0, 0.0, False)
    parts = []
    join = S.join

    def keep(name, obs):
        if name == "guardian_body":
            parts.extend(obs)
            return obs[0].copy()
        return join(name, obs)
    S.join = keep
    _, growth = B.guardian()
    S.join = join
    names = [p.name.split(".")[0] for p in parts]
    print("PARTS", list(zip(names, [G.tris(p) for p in parts])), flush=True)
    by = dict(zip(names, parts))
    # guardian() scaled a copy that shares the body's mesh
    by["body"].data.transform(Matrix.Scale(1 / B.SIZE, 4))
    moss, veins = by.pop("moss"), by.pop("veins")
    solid = list(by.values())
    lows = G.unwrap([G.decimated(p, t) for p, t in zip(solid, G.budget(solid, TRIS))], SIZE)
    im = G.bake(FID, [(lo, [hi] + ([veins] if i == 0 else [])) for i, (lo, hi) in enumerate(zip(lows, solid))], SIZE, REACH)
    m = G.baked_material(FID, im)
    for lo in lows:
        lo.data.materials.clear()
        lo.data.materials.append(m)
        S.set_colour(lo.data, np.ones((len(lo.data.vertices), 3), np.float32))
    thin(moss, MOSS)
    tufts = G.light_locks(moss)
    for p in lows + [tufts]:
        p.data.transform(Matrix.Scale(B.SIZE, 4))
    for p in parts:
        bpy.data.objects.remove(p)
    ob = S.join(FID, lows + [tufts, growth])
    print("GAME", FID, G.tris(ob), "tris", len(ob.data.materials), "surfaces %.0f s" % (time.time() - t0), [round(x, 2) for x in ob.dimensions], flush=True)
    G.select([ob], ob)
    bpy.ops.export_scene.gltf(filepath=os.path.join(C.OUT, FID + ".gltf"), export_format="GLTF_SEPARATE", export_texture_dir="textures", use_selection=True,
                              export_apply=True, export_vertex_color="MATERIAL", export_normals=True, export_yup=True, export_extras=False, export_cameras=False, export_lights=False)


if __name__ == "__main__":
    main()

"""The hero of the game without armour (Blender, headless): the Wanderer of hero_body.py made light.

  clothes   what is hidden under another layer is cut away, the rest is decimated; colour, normals (with every
            stitch) and roughness of the detailed model are baked into one 4096 texture set
  fur       every lock stays, as three triangles; the head comes ready from hero_faces.py
Same skeleton, pieces (Head, Torso, Belt, Arms, Hands, Legs, Boots, Cloak) and clips as ever, so armour and code fit.

Run (then hero_moves.py, always, and a re-import):
  Blender -b --factory-startup --python tools/blender/hero_game.py -- [look=/dir] [out=/dir]
    -> assets/source_models/hero/wanderer.gltf + wanderer_textures/; look = pictures of the light model
"""
import os
import sys
import time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import creatures_game as G  # noqa: E402
import hero as H  # noqa: E402
import hero_body as HB  # noqa: E402
import hero_faces as F  # noqa: E402
import hero_sculpt as HS  # noqa: E402
import lighten as L  # noqa: E402
import sculpt as S  # noqa: E402

LOOK, FACE = "a_wanderer", "a_wanderer"
TRIS, SIZE, REACH = 32000, 4096, 0.007  # without the head and the fur
# Little things that are only painted, and on what.
PAINTED = {"arm_st": "trim", "neck_st": "trim", "front_st": "trim", "bracer_st": "bracer", "belt_st": "straps", "baldric_st": "straps_b", "boot_st": "boot_trim"}
ROUND = {"hands": 2.0, "gloves": 1.4, "sleeves": 1.9, "trousers": 1.6}  # they need more: their outline is seen


def light(made):
    """Pieces of the detailed clothes -> {piece: [(bone name, light part)]}."""
    items = []
    for piece, parts in made.items():
        names = {L.plain(o.name): o.name for o in parts}
        for o in parts:
            n = L.plain(o.name)
            if n in PAINTED:
                o["on"] = names[PAINTED[n]]
            items.append((piece, HB.bone_name(piece, n), o))
    return L.lighten(items, "wanderer", TRIS, SIZE, REACH, ROUND)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = dict(a.split("=", 1) for a in argv if "=" in a)
    out = opt.get("out", HS.OUT)
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = H.FPS
    pieces, heavy = light(HB.dress(LOOK))
    print("  clothes %.0f s" % (time.time() - t0))
    F.Local.REACH = 0.035
    pieces["Head"] = F.light(F.head({**F.BASE, **F.VARIANTS[FACE], "rough": 1.0}), "wanderer")
    arm = H.make_armature()
    total = 0
    for piece, parts in pieces.items():
        counts = [(n, len(o.data.vertices)) for n, o in parts]
        ob = S.join(piece, [o for _, o in parts])
        HS.bind(ob, piece, counts)
        ob.parent = arm
        ob.modifiers.new("rig", "ARMATURE").object = arm
        total += G.tris(ob)
        print("  %-6s %6d tris" % (piece, G.tris(ob)))
    for name, fn, frames, loop in (("idle", HB.ease, 75, True), ("walk", HS.stance(H.walk_pose, False), 18, True), ("chop", H.chop_pose, 20, False),
                                   ("slash", H.slash_pose, 15, False), ("zap", H.zap_pose, 15, False), ("hurt", H.hurt_pose, 9, False), ("die", H.die_pose, 35, False)):
        act = H.make_action(arm, name, fn, frames, loop)
        if name != "die":
            arm.animation_data.action = act
            for tr in arm.animation_data.nla_tracks:
                tr.mute = True
            HS.ground(arm, 0.95 if name == "walk" else 1.0)
            arm.animation_data.action = None
    print("HERO: %d -> %d tris, %.0f s" % (heavy, total, time.time() - t0))
    os.makedirs(out, exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, "wanderer.gltf"), export_format="GLTF_SEPARATE", export_texture_dir="wanderer_textures", export_apply=False, export_yup=True,
                              export_vertex_color="MATERIAL", export_animations=True, export_animation_mode="ACTIONS", export_skins=True, export_cameras=False, export_lights=False, export_extras=False)
    if "look" in opt:
        os.makedirs(opt["look"], exist_ok=True)
        for tr in arm.animation_data.nla_tracks:
            tr.mute = True
        arm.animation_data.action = bpy.data.actions["idle"]
        bpy.context.scene.frame_set(10)
        HB.shoot(opt["look"], "game", ["front", "back", "close", "low"], arm)


if __name__ == "__main__":
    main()

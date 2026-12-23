"""The omen crow, companion of the Raven Omen looks: a small crow with two pairs of wings, one folded at its sides and one
spread, which the clips swap by scaling their bones (so it opens them when it rises). Seen only as a spirit (fx/spirit.gdshader).
Clips: idle, graze (pecks), walk (hops), fly (a metre and more above the ground).

Run (then re-import, tools/render/cosmetic_icons.gd -- --only=friend_crow):
  Blender -b --factory-startup --python tools/blender/crow.py        -> assets/source_models/creatures/crow.gltf"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arms3d as A  # noqa: E402
import creatures as C  # noqa: E402
import sculpt as S  # noqa: E402
from arms3d import feather  # noqa: E402
from creatures import mat  # noqa: E402
from sculpt import Sdf, V, lerp, rgb  # noqa: E402

OUT = os.path.join(C.ROOT, "assets", "source_models", "creatures")
FPS = 30
INK, TIP = rgb("#15131a"), rgb("#3a3150")
CLIPS = {"idle": 132, "graze": 96, "walk": 13, "fly": 15}  # frames
BONES = {"root": ((0, 0, 0), None), "body": ((0, 0.02, 0.27), "root"), "head": ((0, -0.115, 0.36), "body"), "tail": ((0, 0.15, 0.26), "body")}
for s_, sx_ in (("L", 1), ("R", -1)):
    BONES |= {"fold_" + s_: ((sx_ * 0.07, -0.05, 0.31), "body"), "wing_" + s_: ((sx_ * 0.05, -0.04, 0.32), "body"),
              "tip_" + s_: ((sx_ * 0.26, -0.07, 0.335), "wing_" + s_), "leg_" + s_: ((sx_ * 0.042, 0.03, 0.2), "body")}


def solid(name, s, vox, tris):
    return S.body(name, s, mat("skin"), vox, tris, None, uv=5, ao=0)


def plume(a, d, face, L, w, bend, seed):
    f, few = feather(a, d, face, L, w, INK, TIP, V(*bend), seed), [0, 2, 5, 9, 11, 12]  # light: a few points of each are enough
    return ([f[0][i] for i in few], f[1][few], *f[2:])


def parts():
    """[(bone, object)]"""
    g = np.random.default_rng(4)
    out = []
    b = Sdf()
    b.ell((0, 0.02, 0.27), (0.083, 0.15, 0.085), k=0.04, col=INK)
    b.ell((0, -0.07, 0.295), (0.07, 0.075, 0.078), k=0.05, col=INK)
    b.cone((0, 0.1, 0.265), (0, 0.2, 0.25), 0.058, 0.02, k=0.04, col=INK)
    b.cone((0, -0.09, 0.32), (0, -0.13, 0.385), 0.056, 0.046, k=0.04, col=INK)
    for sx in (-1, 1):
        b.ell((sx * 0.042, 0.03, 0.205), (0.028, 0.038, 0.045), k=0.03, col=INK)
    out.append(("body", solid("trunk", b, 0.005, 1700)))
    h = Sdf()
    h.ell((0, -0.145, 0.405), (0.05, 0.058, 0.048), k=0.02, col=INK)
    h.chain([(0, -0.185, 0.405), (0, -0.235, 0.402), (0, -0.285, 0.378)], [0.026, 0.018, 0.003], k=0.012, col=INK)
    h.ell((0, -0.1, 0.375), (0.045, 0.045, 0.045), k=0.03, col=INK)
    out.append(("head", solid("head", h, 0.0038, 1000)))
    out.append(("head", S.eyes("eyes", [((sx * 0.043, -0.165, 0.415), 0.0095, TIP) for sx in (-1, 1)], mat("skin"), 8)))
    out.append(("tail", A.lenses("tail", [plume((0.008 * k, 0.15, 0.262), (0.13 * k, 1, -0.16), (0, 0, 1), 0.23 - 0.012 * abs(k), 0.021, (0, 0, -0.012), k + 9) for k in range(-3, 4)], "skin")))
    for s, sx in (("L", 1), ("R", -1)):
        fold = Sdf()
        fold.ell((sx * 0.076, 0.0, 0.295), (0.022, 0.1, 0.055), k=0.02, col=INK)
        out.append(("fold_" + s, solid("shoulder", fold, 0.005, 300)))
        long = []
        for r, (n, y0, z0, L, w) in enumerate(((6, 0.045, 0.315, 0.21, 0.02), (6, 0.0, 0.31, 0.15, 0.019), (5, -0.05, 0.315, 0.1, 0.018))):
            for k in range(n):
                f = k / (n - 1)
                long.append(plume((sx * (0.094 + 0.002 * r), y0 + 0.01 * k, z0 - f * 0.075 + 0.015), (sx * -0.1, 1, -0.16 + 0.1 * f), (sx, 0, 0.35), L * g.uniform(0.9, 1.08), w, (sx * -0.012, 0, -0.01), r * 9 + k))
        out.append(("fold_" + s, A.lenses("folded", long, "skin")))
        for bone, a, e, n, r0, r1 in (("wing", V(sx * 0.05, -0.04, 0.32), V(sx * 0.26, -0.07, 0.335), 7, 0.021, 0.014), ("tip", V(sx * 0.26, -0.07, 0.335), V(sx * 0.42, -0.03, 0.33), 8, 0.015, 0.006)):
            arm = Sdf()
            arm.cone(tuple(a), tuple(e), r0, r1, k=0.01, col=INK)
            out.append((bone + "_" + s, solid("arm", arm, 0.004, 260)))
            fe = []
            for k in range(n):
                f = k / (n - 1)
                wide = 0.12 + 0.1 * f if bone == "wing" else 0.25 + 1.75 * f ** 1.3
                long_ = lerp(0.17, 0.2, f) if bone == "wing" else lerp(0.21, 0.27, math.sin(f * 2.0))
                p = lerp(a, e, f)
                fe.append(plume(p, (sx * wide, 1, -0.02), (0, 0, 1), long_, 0.021, (0, 0, -0.014), k))
                if k % 2 == 0:
                    fe.append(plume(p + V(0, 0, 0.007), (sx * wide * 0.8, 1, 0), (0, 0, 1), 0.09, 0.02, (0, 0, -0.004), k + 20))
            out.append((bone + "_" + s, A.lenses("spread", fe, "skin")))
        leg = Sdf()
        foot = (sx * 0.045, 0.015, 0.012)
        leg.cone((sx * 0.042, 0.03, 0.18), foot, 0.011, 0.0065, k=0.004, col=INK)
        for ax, ay in ((0.0, -0.062), (0.03, -0.05), (-0.03, -0.05), (0.0, 0.04)):
            leg.cone(foot, (foot[0] + ax, foot[1] + ay, 0.004), 0.007, 0.003, k=0.004, col=INK)
        out.append(("leg_" + s, solid("leg", leg, 0.0034, 260)))
    return out


def rig(ps):
    arm = bpy.data.objects.new("rig", bpy.data.armatures.new("rig"))
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (at, up) in BONES.items():
        e = arm.data.edit_bones.new(n)
        e.head, e.tail = Vector(at), Vector(at) + Vector((0, 0.05, 0))  # all along +Y without roll: their axes are the world's
        e.roll = 0
        if up:
            e.parent = arm.data.edit_bones[up]
    bpy.ops.object.mode_set(mode="OBJECT")
    counts = [(b, len(o.data.vertices)) for b, o in ps]
    for _, o in ps:
        o.data.materials.clear()
    ob = S.join("crow", [o for _, o in ps])
    ob.data.materials.append(bpy.data.materials.new("crow"))
    at = 0
    for b, n in counts:
        (ob.vertex_groups.get(b) or ob.vertex_groups.new(name=b)).add(list(range(at, at + n)), 1.0, "REPLACE")
        at += n
    ob.parent = arm
    ob.modifiers.new("rig", "ARMATURE").object = arm
    return arm, ob


def bump(t, a, b):
    """0 .. 1 .. 0 between a and b, softly."""
    return math.sin(max(0.0, min(1.0, (t - a) / (b - a))) * math.pi) ** 2


def step(t, a, b):
    x = max(0.0, min(1.0, (t - a) / (b - a)))
    return x * x * (3 - 2 * x)


def pose(clip, t):
    """bone -> (move, turn in degrees about x, y, z, scale). About x: + = what lies before the bone goes down, behind it up."""
    p = {"wing_L": (None, None, 0.001), "wing_R": (None, None, 0.001)}
    w = 2 * math.pi * t
    sides = (("L", 1), ("R", -1))
    if clip == "idle":
        look = 38 * (step(t, 0.12, 0.16) - step(t, 0.36, 0.4)) - 42 * (step(t, 0.55, 0.59) - step(t, 0.82, 0.86))
        tilt = 16 * (step(t, 0.2, 0.23) - step(t, 0.36, 0.4)) - 12 * (step(t, 0.66, 0.69) - step(t, 0.82, 0.86))
        p["body"] = ((0, 0, 0.003 * math.sin(w * 2)), (-1.5 * math.sin(w * 2), 0, 0), 1)
        p["head"] = (None, (4 * math.sin(w * 2), tilt, look), 1)
        p["tail"] = (None, (10 * (bump(t, 0.42, 0.47) + bump(t, 0.47, 0.52)), 0, 0), 1)
        for s, sx in sides:
            p["fold_" + s] = (None, (0, -sx * 14 * bump(t, 0.88, 0.98), 0), 1)
    elif clip == "graze":
        down = step(t, 0.05, 0.2) - step(t, 0.75, 0.92)
        peck = sum(bump(t, a, a + 0.08) for a in (0.24, 0.36, 0.56, 0.66))
        p["body"] = (None, (34 * down, 0, 0), 1)
        p["head"] = (None, (34 * down + 22 * peck, 0, 22 * (step(t, 0.46, 0.5) - step(t, 0.52, 0.55))), 1)
        p["tail"] = (None, (-12 * down - 6 * peck, 0, 0), 1)
        for s, _ in sides:
            p["leg_" + s] = (None, (-34 * down, 0, 0), 1)
    elif clip == "walk":  # it hops
        up, land = max(0.0, math.sin(w)) ** 0.8, bump(t, 0.5, 1.0)
        p["root"] = ((0, 0, 0.075 * up), None, 1)
        p["body"] = (None, (-9 * up + 9 * land, 0, 0), 1)
        p["head"] = (None, (10 * up - 6 * land, 0, 0), 1)
        p["tail"] = (None, (-14 * up, 0, 0), 1)
        for s, sx in sides:
            p["leg_" + s] = (None, (42 * up, 0, 0), 1)
            p["fold_" + s] = (None, (0, -sx * 18 * up, 0), 1)
    else:  # fly
        beat, late = math.sin(w), math.sin(w - 0.95)
        p["root"] = ((0, 0, 1.05 - 0.035 * math.cos(w)), None, 1)
        p["body"] = (None, (6 + 3 * math.cos(w), 0, 0), 1)
        p["head"] = (None, (-4 - 3 * math.cos(w), 0, 0), 1)
        p["tail"] = (None, (-6 + 5 * math.cos(w), 0, 0), 1)
        for s, sx in sides:
            p["fold_" + s] = (None, None, 0.001)
            p["wing_" + s] = (None, (0, -sx * (12 + 40 * beat), sx * 4 * math.cos(w)), 1)
            p["tip_" + s] = (None, (0, -sx * (2 + 30 * late), 0), 1)
            p["leg_" + s] = (None, (72, 0, 0), 1)
    return p


def animate(arm):
    arm.animation_data_create()
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
    for clip, n in CLIPS.items():
        act = bpy.data.actions.new(clip)
        arm.animation_data.action = act
        for i in range(n + 1):
            now = pose(clip, i / n)
            for pb in arm.pose.bones:
                move, turn, scale = now.get(pb.name, (None, None, 1))
                q = Euler([math.radians(a) for a in (turn or (0, 0, 0))]).to_quaternion()
                if i and q.dot(pb.rotation_quaternion) < 0:
                    q.negate()
                pb.location, pb.rotation_quaternion, pb.scale = Vector(move or (0, 0, 0)), q, (scale,) * 3
                for what in ("location", "rotation_quaternion", "scale"):
                    pb.keyframe_insert(what, frame=i)
        track = arm.animation_data.nla_tracks.new()
        track.name = clip
        track.strips.new(clip, 0, act).name = clip
        arm.animation_data.action = None


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = FPS
    arm, ob = rig(parts())
    animate(arm)
    ob.data.calc_loop_triangles()
    print("CROW %d triangles" % len(ob.data.loop_triangles))
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "crow.gltf"), export_format="GLTF_SEPARATE", export_yup=True, export_skins=True, export_animations=True,
                              export_animation_mode="NLA_TRACKS", export_force_sampling=True, export_cameras=False, export_lights=False, export_extras=False)


if __name__ == "__main__":
    main()

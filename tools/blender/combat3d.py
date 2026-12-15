"""Combat models for the 3D world (Blender 5.x, headless): two goblins and the
hero's gear.

  goblin_warrior   hunched, big-eared, olive skin, rust-red tunic, a spiked
                   leather pauldron, a round plank shield and a crude iron cleaver
  goblin_shaman    the same kin under a ragged moss-brown hooded cape, a bone
                   necklace, a gnarled staff with a glowing ember stone
  sword            the hero's short sword (held: grip at the origin, blade up +Y,
                   edges towards ±Z in Godot)
  coins            a few gold coins – one coin drop, and the item icon
  wand             the hero's storm wand: dark ash, silver bands, a glowing crystal
                   in three prongs (held like the sword), and its icon

Same way of building as the hero (tools/blender/hero.py, whose helpers it
reuses): lofted rings, painted numpy textures with normal maps, skinned by
distance to a humanoid rig with the hero's bone names, keyframed actions.
The goblins' weapons are part of their mesh, bound to the hand / forearm.

Goblin actions: idle, walk (0.48 s stride), attack (warrior, blow at 0.5),
cast (shaman, release at 0.55), hurt, die (non-looping, holds the last pose).

Run:
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/combat3d.py -- preview
Output: assets/source_models/goblins/goblin_*.glb, assets/source_models/gear/{sword,coins,wand}.glb,
        assets/icons/{coin,wand}.png, check renders → docs/goblins/
Facing: Blender -Y (= Godot +Z). Feet at the origin.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hero as H  # noqa: E402

ROOT = H.ROOT
GOB_DIR = os.path.join(ROOT, "assets", "source_models", "goblins")
GEAR_DIR = os.path.join(ROOT, "assets", "source_models", "gear")
DOC_DIR = os.path.join(ROOT, "docs", "goblins")
ICON_DIR = os.path.join(ROOT, "assets", "icons")
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)


# ------------------------------------------------------------------ textures / materials

def spots(n=H.TEX, count=140, rmin=3, rmax=10):
    """Dark mottling / warts for the skin."""
    out = np.zeros((n, n))
    yy, xx = np.mgrid[0:n, 0:n]
    for _ in range(count):
        cx, cy = H.RNG.integers(0, n, 2)
        r = H.RNG.uniform(rmin, rmax)
        dx = np.minimum(np.abs(xx - cx), n - np.abs(xx - cx))
        dy = np.minimum(np.abs(yy - cy), n - np.abs(yy - cy))
        out = np.maximum(out, np.clip(1 - np.sqrt(dx * dx + dy * dy) / r, 0, 1))
    return out


def make_textures():
    """name -> (albedo, height, normal strength, roughness, metallic, emission)."""
    t = {}
    v = np.linspace(0, 1, H.TEX)[:, None] * np.ones((1, H.TEX))
    # Olive goblin skin: mottled, warty, darker in blotches.
    blot = H.fbm(base=5)
    pores = H.fbm(base=70, octaves=3)
    wart = spots()
    h = pores * 0.5 + wart * 0.6
    c = H.colorize(blot * 0.75 + pores * 0.25, (0.24, 0.27, 0.11), (0.5, 0.52, 0.24))
    c = c * (1 - wart[..., None] * 0.25)
    t["skin"] = (c, h, 3.0, 0.62, 0.0, None)
    # The shaman's paler, greyer skin.
    c = H.colorize(blot * 0.75 + pores * 0.25, (0.25, 0.27, 0.17), (0.48, 0.5, 0.36))
    t["skin_pale"] = (c * (1 - wart[..., None] * 0.25), h, 3.0, 0.65, 0.0, None)
    # Rust-red wool: faded, dirty towards the hem (v = 0).
    nap = H.streaks(freq=80)
    blot = H.fbm(base=6)
    h = nap * 0.45 + H.weave(freq=90) * 0.2 + H.fbm(base=28, octaves=4) * 0.35
    c = H.colorize(blot * 0.65 + nap * 0.35, (0.26, 0.07, 0.035), (0.55, 0.2, 0.09))
    dirt = np.clip((0.5 - v) * 1.4, 0, 1) * (0.5 + blot)
    c = c * (1 - dirt[..., None] * 0.4) + np.array((0.2, 0.15, 0.09)) * dirt[..., None] * 0.4
    t["cloth"] = (c, h, 6.0, 0.95, 0.0, None)
    # Moss-brown hooded cape.
    nap = H.streaks(freq=100)
    h = nap * 0.5 + H.fbm(base=30, octaves=4) * 0.5
    c = H.colorize(H.fbm(base=5) * 0.7 + nap * 0.3, (0.08, 0.075, 0.05), (0.27, 0.24, 0.15))
    t["cape"] = (c, h, 6.0, 0.96, 0.0, None)
    # Dark worn leather.
    crease = np.abs(H.fbm(base=10, octaves=5) - 0.5) * 2
    h = 1 - crease ** 0.5 * 0.6 + H.fbm(base=64, octaves=3) * 0.3
    c = H.colorize(H.fbm(base=14) * 0.6 + h * 0.4, (0.1, 0.06, 0.035), (0.34, 0.22, 0.13))
    t["leather"] = (c * (0.75 + 0.25 * np.clip(crease * 3, 0, 1))[..., None], h, 7.0, 0.66, 0.0, None)
    # Dark trousers cloth.
    h = H.weave(freq=130) * 0.3 + H.fbm(base=20, octaves=4) * 0.7
    t["trousers"] = (H.colorize(H.fbm(base=6) * 0.6 + h * 0.4, (0.08, 0.065, 0.045), (0.22, 0.17, 0.11)), h, 4.0, 0.9, 0.0, None)
    # Rusty iron.
    rust = np.clip((H.fbm(base=7) - 0.45) * 3, 0, 1)
    h = H.fbm(base=40, octaves=4) * 0.6 + rust * 0.4
    c = H.colorize(H.fbm(base=9), (0.1, 0.095, 0.09), (0.3, 0.29, 0.27))
    c = c * (1 - rust[..., None]) + H.colorize(H.fbm(base=30), (0.22, 0.1, 0.04), (0.45, 0.24, 0.1)) * rust[..., None]
    t["iron"] = (c, h, 3.0, 0.6, 0.55, None)
    # Weathered planks / staff wood (grain along v).
    grain = H.streaks(freq=50)
    h = grain * 0.7 + H.fbm(base=12, octaves=4) * 0.3
    t["wood"] = (H.colorize(grain * 0.6 + H.fbm(base=4) * 0.4, (0.16, 0.1, 0.055), (0.42, 0.3, 0.18)), h, 6.0, 0.85, 0.0, None)
    # Bone / teeth.
    h = H.fbm(base=30, octaves=4)
    t["bone"] = (H.colorize(h, (0.55, 0.5, 0.38), (0.84, 0.78, 0.64)), h, 2.0, 0.55, 0.0, None)
    # Eyes: yellow, a little wet; pupils / mouth: near black.
    t["eye"] = (np.ones((8, 8, 3)) * np.array((0.78, 0.58, 0.1)), np.zeros((8, 8)), 0.0, 0.15, 0.0, None)
    t["dark"] = (np.ones((8, 8, 3)) * np.array((0.03, 0.02, 0.015)), np.zeros((8, 8)), 0.0, 0.5, 0.0, None)
    # The shaman's ember stone: glowing.
    em = H.fbm(base=6)
    t["ember"] = (H.colorize(em, (0.9, 0.3, 0.05), (1.0, 0.75, 0.3)), em, 2.0, 0.3, 0.0, 4.0)
    # Hero gear: polished steel, gold.
    scratch = H.streaks(freq=160)
    h = scratch * 0.3 + H.fbm(base=50, octaves=3) * 0.7
    t["steel"] = (H.colorize(H.fbm(base=6) * 0.6 + scratch * 0.4, (0.5, 0.51, 0.52), (0.78, 0.79, 0.8)), h, 1.5, 0.3, 0.95, None)
    h = H.fbm(base=24, octaves=4)
    t["gold"] = (H.colorize(h, (0.62, 0.42, 0.12), (0.95, 0.75, 0.35)), h, 2.0, 0.32, 1.0, None)
    # The wand's storm crystal: pale blue, glowing from inside.
    h = H.fbm(base=8)
    t["crystal"] = (H.colorize(h, (0.45, 0.7, 1.0), (0.85, 0.95, 1.0)), h, 1.5, 0.12, 0.0, 2.5)
    # Dark ash wood with fine grain for the wand.
    grain = H.streaks(freq=120)
    t["ash"] = (H.colorize(grain * 0.7 + H.fbm(base=6) * 0.3, (0.1, 0.065, 0.04), (0.3, 0.2, 0.12)), grain, 4.0, 0.55, 0.0, None)
    return t


_TEX = {}


def material(name):
    """One Principled material per texture set (shared by everything built in this run)."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    if not _TEX:
        _TEX.update(make_textures())
    rgb, h, strength, rough, metal, emit = _TEX[name]
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    img = nt.nodes.new("ShaderNodeTexImage")
    img.image = H.save_image("gob_%s_albedo" % name, rgb)
    nt.links.new(img.outputs["Color"], bsdf.inputs["Base Color"])
    if emit:
        nt.links.new(img.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit
    if strength > 0:
        nimg = nt.nodes.new("ShaderNodeTexImage")
        nimg.image = H.save_image("gob_%s_normal" % name, H.normal_from_height(h, strength), "Non-Color")
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(nimg.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    m.use_backface_culling = name not in ("cape", "cloth")
    return m


# ------------------------------------------------------------------ geometry helpers

def sweep(part, pts, ws, ts=None, up=(0, 0, 1), seg=10, cap0=True, cap1=True, uv_scale=3.0):
    """Rings along a path; ws = half-widths along `up`, ts = half-thickness across it."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    ws = [ws] * n if isinstance(ws, (int, float)) else ws
    ts = ws if ts is None else ([ts] * n if isinstance(ts, (int, float)) else ts)
    up = Vector(up)
    bm, rows = part.bm, []
    for i, c in enumerate(pts):
        ax = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        u = up - ax * up.dot(ax)
        if u.length < 1e-5:
            u = Vector((1, 0, 0)) - ax * ax.x
        u.normalize()
        v = ax.cross(u)
        rows.append([bm.verts.new(c + u * (math.cos(2 * math.pi * k / seg) * ws[i])
                                  + v * (math.sin(2 * math.pi * k / seg) * ts[i])) for k in range(seg)])
    acc = [0.0]
    for i in range(1, n):
        acc.append(acc[-1] + (pts[i] - pts[i - 1]).length)
    for i in range(n - 1):
        for k in range(seg):
            k2 = (k + 1) % seg
            f = bm.faces.new((rows[i][k], rows[i][k2], rows[i + 1][k2], rows[i + 1][k]))
            for loop, (kk, ii) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))):
                loop[part.uv].uv = (kk / seg, acc[ii] * uv_scale)
    for cap, idx in ((cap0, 0), (cap1, n - 1)):
        if cap and max(ws[idx], ts[idx]) > 1e-4:
            ring = rows[idx]
            cv = bm.verts.new(pts[idx])
            for k in range(seg):
                vs = (ring[k], ring[(k + 1) % seg], cv)
                f = bm.faces.new(vs if idx == n - 1 else vs[::-1])
                for loop in f.loops:
                    loop[part.uv].uv = (0.5 + (loop.vert.co - pts[idx]).x * 4, 0.5 + (loop.vert.co - pts[idx]).y * 4)
    return rows


def ell(part, c, r, seg=10, rot=None):
    m = Matrix.Diagonal((r[0], r[1], r[2], 1.0))
    if rot is not None:
        m = rot.to_4x4() @ m
    m.translation = Vector(c)
    import bmesh
    res = bmesh.ops.create_uvsphere(part.bm, u_segments=seg, v_segments=max(4, seg // 2 + 1), radius=1.0, matrix=m)
    for f in {f for v in res["verts"] for f in v.link_faces}:
        for loop in f.loops:
            co = loop.vert.co - Vector(c)
            loop[part.uv].uv = (0.5 + math.atan2(co.y, co.x) / (2 * math.pi), co.z * 3)
    return res


def cone(part, base, tip, r, seg=8):
    sweep(part, [base, Vector(base).lerp(Vector(tip), 0.6), tip], [r, r * 0.45, 0.0005], seg=seg, cap1=False)


def disc_frame(normal):
    """Rotation taking +Z to `normal` (for shields)."""
    return Vector((0, 0, 1)).rotation_difference(Vector(normal).normalized()).to_matrix()


# ------------------------------------------------------------------ goblin rig

GOB_BONES = [
    ("hips", (0, 0.015, 0.56), (0, 0.0, 0.66), None),
    ("spine", (0, 0.0, 0.66), (0, -0.03, 0.8), "hips"),
    ("chest", (0, -0.03, 0.8), (0, -0.07, 0.93), "spine"),
    ("neck", (0, -0.07, 0.93), (0, -0.11, 1.01), "chest"),
    ("head", (0, -0.11, 1.01), (0, -0.12, 1.28), "neck"),
]
for _s, _n in ((1, "L"), (-1, "R")):
    GOB_BONES += [
        ("shoulder." + _n, (_s * 0.03, -0.06, 0.9), (_s * 0.155, -0.06, 0.9), "chest"),
        ("upper_arm." + _n, (_s * 0.165, -0.06, 0.9), (_s * 0.2, -0.07, 0.68), "shoulder." + _n),
        ("forearm." + _n, (_s * 0.2, -0.07, 0.68), (_s * 0.22, -0.1, 0.47), "upper_arm." + _n),
        ("hand." + _n, (_s * 0.22, -0.1, 0.47), (_s * 0.225, -0.115, 0.36), "forearm." + _n),
        ("thigh." + _n, (_s * 0.08, 0.015, 0.56), (_s * 0.1, -0.03, 0.32), "hips"),
        ("shin." + _n, (_s * 0.1, -0.03, 0.32), (_s * 0.1, 0.02, 0.07), "thigh." + _n),
        ("foot." + _n, (_s * 0.1, 0.02, 0.07), (_s * 0.105, -0.13, 0.02), "shin." + _n),
    ]


def goblin_parts(kind):
    """kind: warrior | shaman. Returns {name: H.Part}."""
    P = {}
    shaman = kind == "shaman"
    skin = "skin_pale" if shaman else "skin"

    def part(name, mat, bones, power=4.0):
        P[name] = H.Part(name, mat, bones, power)
        return P[name]

    # --- torso (pot belly, hunched) under a ragged sleeveless tunic, belt, strap
    body = ["hips", "spine", "chest", "neck"]
    torso = [(0.5, 0.0, 0.12, 0.105), (0.58, -0.005, 0.135, 0.12), (0.66, -0.012, 0.15, 0.135),
             (0.74, -0.022, 0.15, 0.13), (0.82, -0.038, 0.145, 0.115), (0.89, -0.056, 0.15, 0.1),
             (0.935, -0.072, 0.12, 0.085), (0.97, -0.088, 0.065, 0.062)]
    H.loft(part("torso", skin, body, 2.5), [{"c": (0, y, z), "rx": rx, "ry": ry} for z, y, rx, ry in torso], seg=18)
    tun = part("tunic", "cloth", body + ["thigh.L", "thigh.R"], 2.5)
    rings = [{"c": (0, 0.0, 0.4), "rx": 0.165, "ry": 0.15,
              "dz": lambda a: 0.03 * math.sin(a * 5 + 0.5) + 0.018 * math.sin(a * 13)}]
    rings += [{"c": (0, y, z), "rx": rx + 0.016, "ry": ry + 0.016} for z, y, rx, ry in torso[1:-1]]
    H.loft(tun, rings, seg=24, shape=lambda i, a, rx, ry: (rx * (1 + 0.04 * math.sin(a * 7) * max(0, 3 - i) / 3), ry))
    H.loft(part("belt", "leather", ["hips", "spine"]),
           [{"c": (0, -0.006, z), "rx": 0.158, "ry": 0.143} for z in (0.6, 0.625, 0.65)], seg=24)
    ell(part("buckle", "iron", ["hips", "spine"]), (0, -0.15, 0.625), (0.026, 0.008, 0.02), 8)
    pts = [Vector((0.15 - 0.3 * k / 8, -(0.15 + 0.012 * math.sin(math.pi * k / 8)) - 0.02 * k / 8, 0.64 + 0.29 * k / 8))
           for k in range(9)]
    sweep(part("strap", "leather", ["spine", "chest", "shoulder.R"], 3.0), pts, 0.022, 0.006, up=(1, 0, 0.6), seg=6)
    pouch = part("pouch", "leather", ["hips", "thigh.R"])
    ell(pouch, (-0.15, -0.04, 0.57), (0.035, 0.03, 0.045), 8)

    # --- legs: short dark trousers, bare shins, wrapped leather feet
    for s, side in ((1, "L"), (-1, "R")):
        lb = ["hips", "thigh." + side, "shin." + side]
        H.loft(part("trousers_" + side, "trousers", lb), [
            {"c": (s * 0.075, 0.01, 0.56), "rx": 0.085, "ry": 0.085},
            {"c": (s * 0.09, -0.01, 0.44), "rx": 0.07, "ry": 0.072},
            {"c": (s * 0.1, -0.03, 0.32), "rx": 0.058, "ry": 0.06},
            {"c": (s * 0.1, -0.02, 0.27), "rx": 0.06, "ry": 0.062, "dz": lambda a: 0.01 * math.sin(a * 6)},
        ], seg=14)
        H.loft(part("shin_" + side, skin, ["shin." + side, "foot." + side]), [
            {"c": (s * 0.1, -0.025, 0.3), "rx": 0.045, "ry": 0.05},
            {"c": (s * 0.1, -0.005, 0.18), "rx": 0.04, "ry": 0.045},
            {"c": (s * 0.1, 0.015, 0.09), "rx": 0.032, "ry": 0.036},
        ], seg=12)
        H.loft(part("wrap_" + side, "leather", ["shin." + side, "foot." + side]), [
            {"c": (s * 0.1, 0.012, 0.15), "rx": 0.044, "ry": 0.048},
            {"c": (s * 0.1, 0.018, 0.08), "rx": 0.042, "ry": 0.046},
        ], seg=12)
        H.loft(part("foot_" + side, "leather", ["shin." + side, "foot." + side]), [
            {"c": (s * 0.1, 0.06, 0.05), "rx": 0.042, "ry": 0.045, "axis": (0, -1, 0)},
            {"c": (s * 0.1, 0.02, 0.055), "rx": 0.05, "ry": 0.05, "axis": (0, -1, 0)},
            {"c": (s * 0.103, -0.06, 0.035), "rx": 0.05, "ry": 0.035, "axis": (0, -1, 0)},
            {"c": (s * 0.106, -0.13, 0.026), "rx": 0.045, "ry": 0.026, "axis": (0, -1, 0)},
            {"c": (s * 0.107, -0.16, 0.022), "rx": 0.03, "ry": 0.018, "axis": (0, -1, 0)},
        ], seg=12, cap0=True, cap1=True)

    # --- arms: long, sinewy, leather bracers, big three-fingered hands
    for s, side in ((1, "L"), (-1, "R")):
        ab = ["chest", "shoulder." + side, "upper_arm." + side, "forearm." + side, "hand." + side]
        sh, el, wr = Vector((s * 0.165, -0.06, 0.9)), Vector((s * 0.2, -0.07, 0.68)), Vector((s * 0.22, -0.1, 0.47))
        H.loft(part("arm_" + side, skin, ab), [
            {"c": sh + Vector((-s * 0.02, 0, 0.025)), "rx": 0.055, "ry": 0.055},
            {"c": sh.lerp(el, 0.4), "rx": 0.045, "ry": 0.046},
            {"c": el, "rx": 0.038, "ry": 0.04},
            {"c": el.lerp(wr, 0.35), "rx": 0.043, "ry": 0.042},
            {"c": wr, "rx": 0.03, "ry": 0.028},
        ], seg=12)
        H.loft(part("bracer_" + side, "leather", ab), [
            {"c": el.lerp(wr, 0.3), "rx": 0.05, "ry": 0.049},
            {"c": el.lerp(wr, 0.65), "rx": 0.045, "ry": 0.043},
            {"c": wr + (wr - el).normalized() * 0.004, "rx": 0.037, "ry": 0.035},
        ], seg=12)
        for k in range(3):
            ell(part("stud_%s_%d" % (side, k), "iron", ab), el.lerp(wr, 0.38 + 0.12 * k) + Vector((s * 0.045, -0.01, 0)),
                (0.008, 0.008, 0.008), 6)
        hb = ["forearm." + side, "hand." + side]
        d = Vector((s * 0.02, -0.06, -1)).normalized()
        H.loft(part("hand_" + side, skin, hb), [
            {"c": wr, "rx": 0.032, "ry": 0.024},
            {"c": wr + d * 0.045, "rx": 0.042, "ry": 0.022},
            {"c": wr + d * 0.075, "rx": 0.04, "ry": 0.02},
        ], seg=10, cap1=True)
        for k in range(3):  # three long, knobbly fingers curled round a grip
            off = Vector((s * (-0.022 + 0.022 * k), 0, 0))
            a = wr + d * 0.075 + off
            sweep(part("finger_%s_%d" % (side, k), skin, ["hand." + side]),
                  [a, a + d * 0.035 + Vector((0, -0.012, 0)), a + d * 0.05 + Vector((0, -0.04, 0)),
                   a + d * 0.035 + Vector((0, -0.058, 0))], [0.011, 0.01, 0.009, 0.006], seg=6)
        a = wr + d * 0.03 + Vector((0, -0.03, 0))
        sweep(part("thumb_" + side, skin, ["hand." + side]),
              [a, a + Vector((0, -0.03, -0.02)), a + Vector((0, -0.045, -0.035))], [0.012, 0.011, 0.007], seg=6)

    # --- head: big bald skull, heavy brow, long hooked nose, underbite with tusks, huge ears
    hb = ["neck", "head"]
    H.loft(part("neck", skin, ["chest", "neck", "head"]),
           [{"c": (0, -0.08, 0.93), "rx": 0.06, "ry": 0.058}, {"c": (0, -0.115, 1.03), "rx": 0.055, "ry": 0.055}], seg=12)
    head = [(1.0, -0.15, 0.06, 0.06), (1.035, -0.15, 0.095, 0.095), (1.085, -0.135, 0.112, 0.108),
            (1.14, -0.125, 0.118, 0.115), (1.19, -0.12, 0.117, 0.118), (1.235, -0.115, 0.104, 0.11),
            (1.268, -0.11, 0.074, 0.08), (1.284, -0.108, 0.03, 0.034)]
    H.loft(part("head", skin, hb), [{"c": (0, y, z), "rx": rx, "ry": ry} for z, y, rx, ry in head], seg=20, cap1=True)
    ell(part("jaw", skin, hb), (0, -0.205, 1.035), (0.075, 0.05, 0.035), 12)
    ell(part("mouth", "dark", hb), (0, -0.238, 1.066), (0.05, 0.012, 0.007), 10)
    for s in (1, -1):
        cone(part("tusk_%d" % s, "bone", hb), (s * 0.034, -0.243, 1.055), (s * 0.04, -0.258, 1.098), 0.01, 6)
        ell(part("cheek_%d" % s, skin, hb), (s * 0.068, -0.198, 1.1), (0.045, 0.04, 0.034), 10)
        ell(part("eye_%d" % s, "eye", hb), (s * 0.045, -0.222, 1.152), (0.022, 0.013, 0.014), 10)
        ell(part("pupil_%d" % s, "dark", hb), (s * 0.045, -0.234, 1.152), (0.007, 0.004, 0.01), 6)
        ell(part("lid_%d" % s, skin, hb), (s * 0.046, -0.222, 1.163), (0.026, 0.017, 0.009), 10)
        # Ears: long leaves out to the side, tips up and back.
        ear = part("ear_%d" % s, skin, hb, 3.0)
        e0 = Vector((s * 0.105, -0.12, 1.16))
        pts = [e0, e0 + Vector((s * 0.09, 0.01, 0.025)), e0 + Vector((s * 0.18, 0.03, 0.06)),
               e0 + Vector((s * 0.26, 0.05, 0.1)), e0 + Vector((s * 0.31, 0.065, 0.13))]
        sweep(ear, pts, [0.045, 0.055, 0.045, 0.025, 0.003], [0.014, 0.012, 0.01, 0.008, 0.003],
              up=(0, -0.25, 1), seg=10)
    ell(part("brow", skin, hb), (0, -0.215, 1.178), (0.098, 0.035, 0.024), 12)
    sweep(part("nose", skin, hb), [(0, -0.232, 1.17), (0, -0.282, 1.14), (0, -0.318, 1.1), (0, -0.322, 1.072),
                                   (0, -0.305, 1.062)], [0.024, 0.03, 0.028, 0.02, 0.01], [0.02, 0.026, 0.026, 0.02, 0.01],
          up=(1, 0, 0), seg=10)

    if not shaman:
        # Spiked leather pauldron on the right shoulder.
        pb = ["chest", "shoulder.R", "upper_arm.R"]
        ell(part("pauldron", "leather", pb), (-0.175, -0.06, 0.92), (0.085, 0.085, 0.055), 12)
        ell(part("pauldron_rim", "iron", pb), (-0.175, -0.06, 0.905), (0.088, 0.088, 0.02), 12)
        for k, (dx, dy) in enumerate(((0, 0), (0.035, -0.04), (0.035, 0.04))):
            cone(part("spike_%d" % k, "iron", pb), (-0.2 + dx * 0.5, -0.06 + dy, 0.955), (-0.26 + dx * 0.3, -0.06 + dy * 1.4, 1.02), 0.016)
        # Round plank shield on the left forearm, an iron rim, a spiked boss.
        sb = ["forearm.L", "hand.L"]
        rot = disc_frame((0.75, -0.6, 0.1))
        centre = Vector((0.285, -0.12, 0.6))
        sh = part("shield", "wood", sb, 6.0)
        R = 0.2
        sweep(sh, [centre - rot @ Vector((0, 0, 0.012)), centre + rot @ Vector((0, 0, 0.012))], R, seg=24, up=rot @ Vector((1, 0, 0)))
        rim = part("shield_rim", "iron", sb, 6.0)
        ring = [centre + rot @ Vector((math.cos(a) * R, math.sin(a) * R, 0)) for a in np.linspace(0, 2 * math.pi, 25)]
        sweep(rim, ring, 0.014, 0.018, up=rot @ Vector((0, 0, 1)), seg=6, cap0=False, cap1=False)
        boss = part("shield_boss", "iron", sb, 6.0)
        ell(boss, centre + rot @ Vector((0, 0, 0.02)), (0.05, 0.05, 0.03), 12, rot=rot)
        cone(boss, centre + rot @ Vector((0, 0, 0.04)), centre + rot @ Vector((0, 0, 0.12)), 0.018)
        for a in np.linspace(0, 2 * math.pi, 9)[:-1]:
            ell(part("rivet_%d" % int(a * 10), "iron", sb, 6.0), centre + rot @ Vector((math.cos(a) * R * 0.82, math.sin(a) * R * 0.82, 0.014)),
                (0.008, 0.008, 0.006), 6)
        for k in (-1, 1):  # plank seams as dark leather bands
            band = [centre + rot @ Vector((k * 0.065, (j / 6 - 0.5) * 2 * R * 0.94, 0.013)) for j in range(7)]
            sweep(part("band_%d" % k, "leather", sb, 6.0), band, 0.012, 0.003, up=rot @ Vector((1, 0, 0)), seg=4)
        # Crude iron cleaver in the right hand: a wrapped grip, a broad curved blade forward.
        cb = ["hand.R"]
        g = Vector((-0.226, -0.15, 0.395))
        sweep(part("cleaver_grip", "leather", cb), [g + Vector((0, 0.06, 0.0)), g + Vector((0, -0.07, 0.0))], 0.017, seg=8)
        ell(part("cleaver_pommel", "iron", cb), g + Vector((0, 0.07, 0)), (0.022, 0.022, 0.022), 8)
        sweep(part("cleaver_guard", "iron", cb), [g + Vector((0, -0.075, -0.045)), g + Vector((0, -0.075, 0.045))], 0.012, 0.012, seg=6)
        blade = part("cleaver_blade", "iron", cb)
        bp, bw = [], []
        for k in range(8):
            t = k / 7
            bp.append(g + Vector((0, -0.08 - 0.42 * t, 0.012 + 0.06 * t * t)))
            bw.append(0.028 + 0.03 * math.sin(t * math.pi * 0.85) - (0.03 if k == 7 else 0))
        sweep(blade, bp, bw, 0.005, up=(0, 0.25, 1), seg=8)
    else:
        # Ragged hooded cape (open front, frayed hem) and a bone necklace.
        cb = ["hips", "spine", "chest", "neck", "shoulder.L", "shoulder.R", "upper_arm.L", "upper_arm.R"]
        cape = [(0.36, 0.02, 0.25, 0.21, 60), (0.5, 0.0, 0.24, 0.2, 56), (0.64, -0.01, 0.23, 0.19, 50),
                (0.78, -0.03, 0.225, 0.17, 44), (0.88, -0.05, 0.215, 0.14, 38), (0.94, -0.065, 0.16, 0.12, 30),
                (0.98, -0.08, 0.1, 0.09, 26)]
        rings = []
        for z, y, rx, ry, op in cape:
            r = {"c": (0, y, z), "rx": rx, "ry": ry, "open": op}
            if z < 0.4:
                r["dz"] = lambda a: 0.035 * math.sin(a * 6) + 0.02 * math.sin(a * 15)
            rings.append(r)
        H.loft(part("cape", "cape", cb, 2.2), rings, seg=30,
               shape=lambda i, a, rx, ry: (rx * (1 + 0.05 * math.sin(a * 6 + 1) * max(0, 4 - i) / 4), ry))
        hood = [(0.98, -0.1, 0.11, 0.1, 20), (1.04, -0.12, 0.13, 0.135, 40), (1.11, -0.115, 0.135, 0.14, 52),
                (1.18, -0.11, 0.135, 0.14, 56), (1.24, -0.105, 0.125, 0.13, 52), (1.29, -0.095, 0.095, 0.1, 44),
                (1.325, -0.08, 0.055, 0.06, 30), (1.345, -0.06, 0.02, 0.025, 10)]
        H.loft(part("hood", "cape", ["chest", "neck", "head"], 2.5),
               [{"c": (0, y + 0.01, z), "rx": rx, "ry": ry, "open": op} for z, y, rx, ry, op in hood], seg=26)
        for k in range(11):
            a = math.radians(-75 + 150 * k / 10)
            p = Vector((math.sin(a) * 0.095, -0.075 - math.cos(a) * 0.085, 0.935 - 0.03 * math.cos(a)))
            if k % 2:
                cone(part("fang_%d" % k, "bone", ["chest", "neck"]), p, p + Vector((0, -0.01, -0.045)), 0.009, 6)
            else:
                ell(part("bead_%d" % k, "bone", ["chest", "neck"]), p, (0.014, 0.012, 0.018), 6)
        # Gnarled staff in the right hand, an ember stone in a forked crook, feathers.
        sb = ["hand.R"]
        g = Vector((-0.227, -0.16, 0.395))
        pts = [g + Vector((0.01 * math.sin(k * 1.7), 0.012 * math.cos(k * 2.3), -0.34 + 0.19 * k)) for k in range(9)]
        sweep(part("staff", "wood", sb), pts, [0.019, 0.021, 0.02, 0.022, 0.02, 0.019, 0.021, 0.024, 0.027], seg=8)
        top = pts[-1]
        for s in (1, -1):
            sweep(part("crook_%d" % s, "wood", sb), [top, top + Vector((s * 0.04, -0.01, 0.06)), top + Vector((s * 0.025, -0.01, 0.14))],
                  [0.02, 0.014, 0.006], seg=6)
        ell(part("ember", "ember", sb), top + Vector((0, -0.01, 0.085)), (0.055, 0.052, 0.065), 12)
        sweep(part("staff_wrap", "leather", sb), [top + Vector((0, 0, -0.07)), top + Vector((0, 0, -0.01))], 0.03, seg=8)
        for k, s in enumerate((1, -1, 1)):
            a = top + Vector((s * 0.03, 0.0, -0.04 - 0.02 * k))
            sweep(part("cord_%d" % k, "leather", sb), [a, a + Vector((s * 0.02, 0.01, -0.12))], 0.004, seg=4)
            sweep(part("feather_%d" % k, "cape", sb), [a + Vector((s * 0.02, 0.01, -0.12)), a + Vector((s * 0.03, 0.015, -0.2)),
                                                    a + Vector((s * 0.03, 0.02, -0.27))], [0.02, 0.024, 0.002], 0.003,
                  up=(1, 0, 0), seg=6)
    return P


# ------------------------------------------------------------------ goblin animation

def gob_walk(t):
    r, up = H.walk_pose(t)
    r["spine"] = r["spine"] + [(X, 6)]  # scurrying, leaning in
    r["head"] = r["head"] + [(X, -8)]
    for side in ("L", "R"):
        r["upper_arm." + side] = [(X, r["upper_arm." + side][0][1] * 1.4), (Y, 8 if side == "L" else -8)]
    return r, up * 0.6


def gob_idle(t):
    w = 2 * math.pi * t
    b = math.sin(w)
    r = {
        "spine": [(X, 4 + 1.5 * b)],
        "chest": [(X, 2 - 1.5 * b), (Z, 3 * math.sin(w + 0.6))],
        "head": [(X, -6 + 2 * b), (Z, 8 * math.sin(w * 0.5))],
        "upper_arm.L": [(X, -10 + 2 * b), (Y, 6)],
        "upper_arm.R": [(X, -12 + 2 * b), (Y, -6)],
        "forearm.L": [(X, -25 - 3 * b)],
        "forearm.R": [(X, -30 - 3 * b)],
        "thigh.L": [(X, -12)], "thigh.R": [(X, -10)],
        "shin.L": [(X, 18)], "shin.R": [(X, 16)],
        "foot.L": [(X, -6)], "foot.R": [(X, -6)],
    }
    return r, -0.02 + 0.006 * b


def keyed(keys, names, t):
    """Smooth interpolation between rows of keys (t, values…)."""
    for k in range(len(keys) - 1):
        a, b = keys[k], keys[k + 1]
        if a[0] <= t <= b[0]:
            u = (t - a[0]) / max(1e-6, b[0] - a[0])
            u = u * u * (3 - 2 * u)
            return dict(zip(names, [a[i] + (b[i] - a[i]) * u for i in range(1, len(a))]))
    return dict(zip(names, keys[-1][1:]))


ATTACK_KEYS = [
    # t, arm.R X, arm.R Y, fore.R, arm.L X, fore.L, spine X, chest Z, thigh.L, thigh.R, up
    (0.00, -12, -6, -30, -10, -25, 4, 0, -12, -10, -0.02),
    (0.38, -160, -30, -60, -45, -70, -8, 25, -20, 6, -0.01),  # cleaver raised high behind, shield up
    (0.50, -40, -8, -10, -60, -75, 28, -25, -40, 14, -0.07),  # hacking down in front
    (0.62, -30, -6, -15, -55, -70, 24, -20, -38, 12, -0.07),
    (1.00, -12, -6, -30, -10, -25, 4, 0, -12, -10, -0.02),
]


def gob_attack(t):
    v = keyed(ATTACK_KEYS, ["aRx", "aRy", "fR", "aLx", "fL", "sp", "ch", "tL", "tR", "up"], t)
    return {
        "upper_arm.R": [(X, v["aRx"]), (Y, v["aRy"])], "forearm.R": [(X, v["fR"])],
        "upper_arm.L": [(X, v["aLx"]), (Y, 15)], "forearm.L": [(X, v["fL"])],
        "spine": [(X, v["sp"])], "chest": [(Z, v["ch"]), (X, v["sp"] * 0.3)],
        "head": [(X, -v["sp"] * 0.5)],
        "thigh.L": [(X, v["tL"])], "thigh.R": [(X, v["tR"])],
        "shin.L": [(X, -v["tL"] * 0.9)], "shin.R": [(X, 14)],
    }, v["up"]


CAST_KEYS = [
    # t, arm.L X, arm.L Y, fore.L, arm.R X, fore.R, spine X, chest Z, head X, up
    (0.00, -10, 6, -25, -12, -30, 4, 0, -6, -0.02),
    (0.40, 35, 25, -80, -8, -12, -10, 30, 4, -0.0),  # draws the flame back by the ear, staff raised
    (0.55, -95, 5, -5, -12, -12, 22, -25, -14, -0.05),  # flings it forward
    (0.70, -85, 5, -10, -12, -15, 18, -18, -10, -0.04),
    (1.00, -10, 6, -25, -12, -30, 4, 0, -6, -0.02),
]


def gob_cast(t):
    v = keyed(CAST_KEYS, ["aLx", "aLy", "fL", "aRx", "fR", "sp", "ch", "hd", "up"], t)
    return {
        "upper_arm.L": [(X, v["aLx"]), (Y, -v["aLy"])], "forearm.L": [(X, v["fL"])],
        "upper_arm.R": [(X, v["aRx"]), (Y, -6)], "forearm.R": [(X, v["fR"])],
        "spine": [(X, v["sp"])], "chest": [(Z, v["ch"])], "head": [(X, v["hd"])],
        "thigh.L": [(X, -22)], "thigh.R": [(X, 4)], "shin.L": [(X, 20)], "shin.R": [(X, 10)],
    }, v["up"]


def gob_hurt(t):
    k = math.sin(math.pi * min(1.0, t * 1.6)) * (1 - t * 0.3)
    return {
        "spine": [(X, 4 - 22 * k)], "chest": [(X, -10 * k), (Z, 8 * k)], "head": [(X, -6 - 18 * k)],
        "upper_arm.L": [(X, -10 - 30 * k), (Y, 6 + 25 * k)], "upper_arm.R": [(X, -12 - 30 * k), (Y, -6 - 25 * k)],
        "forearm.L": [(X, -25)], "forearm.R": [(X, -30)],
        "thigh.L": [(X, -12 + 8 * k)], "thigh.R": [(X, -10 - 10 * k)], "shin.R": [(X, 16 + 15 * k)],
    }, -0.02 - 0.03 * k


def gob_die(t):
    """Staggers, then topples onto its back (and stays)."""
    a = min(1.0, t / 0.25)
    b = max(0.0, min(1.0, (t - 0.2) / 0.55))
    b = b * b
    c = max(0.0, min(1.0, (t - 0.72) / 0.28))
    bounce = math.sin(math.pi * c) * 0.04
    return {
        "hips": [(X, -84 * b)],
        "spine": [(X, -14 * a + 4 * b)], "chest": [(X, -8 * a), (Z, 10 * a)], "head": [(X, -20 * a + 30 * b)],
        "upper_arm.L": [(X, -30 * a + 20 * b), (Y, 40 * b)], "upper_arm.R": [(X, -40 * a + 30 * b), (Y, -50 * b)],
        "forearm.L": [(X, -30 - 20 * b)], "forearm.R": [(X, -20)],
        "thigh.L": [(X, -20 * a + 30 * b)], "thigh.R": [(X, -10 * a + 60 * b)],
        "shin.L": [(X, 30 * a + 40 * b)], "shin.R": [(X, 10 + 20 * b)],
    }, -0.02 * a - 0.44 * b + bounce


# ------------------------------------------------------------------ hero gear

def gear_parts(kind):
    P = {}

    def part(name, mat):
        P[name] = H.Part(name, mat, [])
        return P[name]

    if kind == "sword":
        # Godot: grip at origin, blade up +Y, edges ±Z  ->  Blender: blade up +Z, edges ±Y, flats ±X.
        sweep(part("grip", "leather"), [(0, 0, -0.085), (0, 0, 0.065)], [0.017, 0.018], seg=10)
        for k in range(6):
            z = -0.075 + k * 0.027
            sweep(part("wrap_%d" % k, "leather"), [(0, 0, z - 0.004), (0, 0, z + 0.004)], 0.02, seg=10)
        ell(part("pommel", "steel"), (0, 0, -0.1), (0.026, 0.026, 0.022), 12)
        sweep(part("guard", "steel"), [(0, -0.1, 0.075), (0, -0.05, 0.068), (0, 0, 0.07), (0, 0.05, 0.068), (0, 0.1, 0.075)],
              [0.008, 0.012, 0.014, 0.012, 0.008], [0.012, 0.015, 0.018, 0.015, 0.012], up=(0, 0, 1), seg=8)
        blade, ws = [], []
        for k in range(9):
            t = k / 8
            blade.append(Vector((0, 0, 0.085 + 0.6 * t)))
            ws.append(0.026 * (1 - t ** 3) + (0.0015 if k < 8 else 0.0))
        sweep(part("blade", "steel"), blade, ws, [0.0055 * (1 - t / 9) + 0.0008 for t in range(9)], up=(0, 1, 0), seg=4)
        sweep(part("fuller", "steel"), [(0, 0, 0.09), (0, 0, 0.45)], 0.006, 0.0062, up=(0, 1, 0), seg=4)
    elif kind == "wand":
        # Godot: grip at origin, shaft up +Y (Blender +Z), crystal at the tip.
        pts, ws = [], []
        for k in range(9):
            t = k / 8
            pts.append(Vector((0.004 * math.sin(t * 7.0), 0.004 * math.cos(t * 5.0), -0.08 + 0.4 * t)))
            ws.append(0.016 - 0.008 * t + 0.0025 * math.sin(t * 19.0) ** 2)
        sweep(part("shaft", "ash"), pts, ws, seg=8)
        sweep(part("grip", "leather"), [(0, 0, -0.075), (0, 0, 0.06)], 0.0185, seg=8)
        for z in (0.07, 0.2):
            sweep(part("band_%d" % int(z * 100), "steel"), [(0, 0, z - 0.006), (0, 0, z + 0.006)], 0.016 - 0.02 * z, seg=10)
        ell(part("pommel", "steel"), (0, 0, -0.085), (0.02, 0.02, 0.018), 10)
        tip = pts[-1]
        for k in range(3):  # three carved prongs holding the crystal
            a = k * 2 * math.pi / 3
            d = Vector((math.cos(a), math.sin(a), 0))
            sweep(part("prong_%d" % k, "steel"), [tip, tip + d * 0.014 + Vector((0, 0, 0.03)), tip + d * 0.008 + Vector((0, 0, 0.055))],
                  [0.004, 0.0035, 0.0015], seg=5)
        sweep(part("crystal", "crystal"), [tip + Vector((0, 0, 0.005)), tip + Vector((0, 0, 0.035)), tip + Vector((0, 0, 0.075))],
              [0.004, 0.014, 0.0005], seg=6)
    elif kind == "coins":
        rng = np.random.default_rng(7)
        spots_ = [(0, 0, 0, 0), (0.035, 0.01, 0.012, 0.3), (-0.02, 0.03, 0.006, -0.2), (0.0, -0.03, 0.02, 0.5),
                  (0.012, 0.004, 0.034, 0.1)]
        for k, (x, y, z, tilt) in enumerate(spots_):
            rot = Matrix.Rotation(tilt, 3, "X") @ Matrix.Rotation(float(rng.uniform(-0.3, 0.3)), 3, "Y")
            c = Vector((x, y, z + 0.006))
            sweep(part("coin_%d" % k, "gold"), [c - rot @ Vector((0, 0, 0.0055)), c + rot @ Vector((0, 0, 0.0055))],
                  0.03, seg=18, up=rot @ Vector((1, 0, 0)))
            ell(part("face_%d" % k, "gold"), c + rot @ Vector((0, 0, 0.0055)), (0.016, 0.016, 0.0018), 10, rot=rot)
    return P


# ------------------------------------------------------------------ build / export

def parts_to_object(parts, name, arm=None):
    objs = []
    for pname, part in parts.items():
        me = bpy.data.meshes.new(pname)
        part.bm.normal_update()
        part.bm.to_mesh(me)
        part.bm.free()
        ob = bpy.data.objects.new(pname, me)
        bpy.context.scene.collection.objects.link(ob)
        me.materials.append(material(part.mat))
        for poly in me.polygons:
            poly.use_smooth = part.mat not in ("iron", "steel") or pname.startswith(("cleaver_grip", "grip", "wrap"))
        bpy.context.view_layer.objects.active = ob
        if pname in ("tunic", "cape", "hood"):
            sol = ob.modifiers.new("solid", "SOLIDIFY")
            sol.thickness = 0.008
            sol.offset = 1.0
            bpy.ops.object.modifier_apply(modifier="solid")
        if pname in ("tunic", "cape", "hood", "head", "torso", "nose"):
            sub = ob.modifiers.new("sub", "SUBSURF")
            sub.levels = 1
            bpy.ops.object.modifier_apply(modifier="sub")
        if arm is not None:
            H.skin(ob, part, arm)
        objs.append(ob)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = ob.data.name = name
    return ob


def build_goblin(kind):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = H.FPS
    H.BONES = GOB_BONES
    H.OUT_DIR = GOB_DIR
    _TEX.clear()
    parts = goblin_parts(kind)
    arm = H.make_armature()
    arm.name = arm.data.name = "GoblinRig"
    gob = parts_to_object(parts, "Goblin_" + kind, arm)
    gob.parent = arm
    gob.modifiers.new("rig", "ARMATURE").object = arm
    H.make_action(arm, "idle", gob_idle, 60)
    H.make_action(arm, "walk", gob_walk, 12)
    if kind == "warrior":
        H.make_action(arm, "attack", gob_attack, 22, loop=False)  # 0.88 s, blow at 0.5
    else:
        H.make_action(arm, "cast", gob_cast, 25, loop=False)  # 1.0 s, release at 0.55
    H.make_action(arm, "hurt", gob_hurt, 9, loop=False)
    H.make_action(arm, "die", gob_die, 30, loop=False)
    os.makedirs(GOB_DIR, exist_ok=True)
    path = os.path.join(GOB_DIR, "goblin_%s.glb" % kind)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=False, export_apply=False,
                              export_yup=True, export_animations=True, export_animation_mode="ACTIONS",
                              export_skins=True, export_cameras=False, export_lights=False, export_extras=False)
    print("GOBLIN %s: %d tris -> %s" % (kind, sum(len(p.vertices) - 2 for p in gob.data.polygons), path))
    return gob, arm


def build_gear(kind):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    H.OUT_DIR = GEAR_DIR
    _TEX.clear()
    ob = parts_to_object(gear_parts(kind), kind)
    os.makedirs(GEAR_DIR, exist_ok=True)
    path = os.path.join(GEAR_DIR, kind + ".glb")
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=False, export_yup=True,
                              export_cameras=False, export_lights=False, export_extras=False)
    print("GEAR %s: %d tris -> %s" % (kind, sum(len(p.vertices) - 2 for p in ob.data.polygons), path))
    return ob


# ------------------------------------------------------------------ check renders

def studio(size=(640, 800), transparent=False):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.film_transparent = transparent
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.6, 0.58, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.7
    scene.world = world
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
    scene.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = 70
    scene.collection.objects.link(cam)
    scene.camera = cam
    return scene, cam


def shot(scene, cam, path, target, yaw, pitch, dist, arm=None, action=None, frame=0):
    d = Vector((math.sin(math.radians(yaw)) * math.cos(math.radians(pitch)),
                -math.cos(math.radians(yaw)) * math.cos(math.radians(pitch)), math.sin(math.radians(pitch))))
    cam.location = Vector(target) + d * dist
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    if arm is not None:
        for tr in arm.animation_data.nla_tracks:
            tr.mute = True
        arm.animation_data.action = bpy.data.actions[action] if action else None
        if not action:
            for pb in arm.pose.bones:
                pb.rotation_quaternion = Quaternion()
                pb.location = Vector()
    scene.frame_set(frame)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def preview_goblin(kind, arm):
    os.makedirs(DOC_DIR, exist_ok=True)
    scene, cam = studio()
    t = (0, 0, 0.68)
    p = lambda n: os.path.join(DOC_DIR, "%s_%s.png" % (kind, n))  # noqa: E731
    shot(scene, cam, p("front"), t, 0, 8, 3.6, arm)
    shot(scene, cam, p("three_quarter"), t, 35, 10, 3.6, arm, "idle", 10)
    shot(scene, cam, p("back"), t, 160, 12, 3.6, arm)
    scene.render.resolution_x, scene.render.resolution_y = 480, 480
    shot(scene, cam, p("face"), (0, -0.15, 1.13), 25, 6, 1.4, arm)
    scene.render.resolution_x, scene.render.resolution_y = 640, 800
    shot(scene, cam, p("walk"), t, 90, 8, 3.6, arm, "walk", 3)
    act = "attack" if kind == "warrior" else "cast"
    n = 22 if kind == "warrior" else 25
    shot(scene, cam, p(act + "_windup"), t, 60, 8, 3.6, arm, act, int(n * 0.4))
    shot(scene, cam, p(act + "_hit"), t, 60, 8, 3.6, arm, act, int(n * 0.52))
    shot(scene, cam, p("hurt"), t, 60, 8, 3.6, arm, "hurt", 4)
    shot(scene, cam, p("dead"), (0, 0.3, 0.3), 70, 25, 3.6, arm, "die", 30)


def coin_icon():
    scene, cam = studio((128, 128), transparent=True)
    cam.data.lens = 85
    shot(scene, cam, os.path.join(ICON_DIR, "coin.png"), (0, 0, 0.02), 20, 50, 0.55)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = [a[5:].split(",") for a in argv if a.startswith("only=")]
    only = only[0] if only else ["sword", "coins", "wand"]  # the goblins made here are retired: creatures.py has the new ones
    for kind in ("warrior", "shaman"):
        if kind in only:
            g, a = build_goblin(kind)
            if "preview" in argv:
                preview_goblin(kind, a)
    for kind in ("sword", "coins", "wand"):
        if kind in only:
            ob = build_gear(kind)
            if kind == "coins" and ("preview" in argv or "icon" in argv):
                coin_icon()
            if kind == "wand" and ("preview" in argv or "icon" in argv):
                scene, cam = studio((128, 128), transparent=True)
                ob.rotation_euler = (0, math.radians(-45), 0)
                cam.data.lens = 85
                shot(scene, cam, os.path.join(ICON_DIR, "wand.png"), (-0.092, 0, 0.092), 0, 5, 0.82)
            if kind == "sword" and "preview" in argv:
                scene, cam = studio((480, 640))
                shot(scene, cam, os.path.join(DOC_DIR, "sword.png"), (0, 0, 0.3), 70, 10, 1.6)

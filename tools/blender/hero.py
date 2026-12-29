"""OATHLESS hero – procedural realistic-style wanderer (Blender, headless).

A man of about 1.8 m in a worn linen tunic over a dark undershirt, dark
trousers, tall leather boots, a belt with a pouch and a chest strap, and a
heavy hooded wool cloak. Everything is lofted from rings (no sculpting), given
painted numpy textures with normal maps, skinned to a small humanoid rig by
distance to the bones, and animated (idle, walk) by keyframes.

Run:
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python tools/blender/hero.py
  ... -- preview      also render check pictures to docs/hero/
Output: assets/source_models/hero/hero.glb (textures embedded).
Facing: Blender -Y (= glTF/Godot +Z). Feet at the origin.
"""
import math
import os
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Quaternion, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_DIR = os.path.join(ROOT, "assets", "source_models", "hero")
DOC_DIR = os.path.join(ROOT, "docs", "hero")
TEX = 512
RNG = np.random.default_rng(1847)
FPS = 25


# ------------------------------------------------------------------ textures

def _resize(a, n):
    """Bilinear, wrapping resize of a square array to n × n."""
    m = a.shape[0]
    x = np.arange(n) * m / n
    i0 = np.floor(x).astype(int) % m
    i1 = (i0 + 1) % m
    f = x - np.floor(x)
    rows = a[i0] * (1 - f)[:, None] + a[i1] * f[:, None]
    return rows[:, i0] * (1 - f)[None, :] + rows[:, i1] * f[None, :]


def fbm(n=TEX, base=4, octaves=6, gain=0.55):
    out = np.zeros((n, n))
    amp, tot, cells = 1.0, 0.0, base
    for _ in range(octaves):
        g = RNG.random((cells, cells))
        out += _resize(g, n) * amp
        tot += amp
        amp *= gain
        cells *= 2
        if cells > n:
            break
    return out / tot


def weave(n=TEX, freq=96, depth=1.0):
    y, x = np.mgrid[0:n, 0:n] / n
    a = np.sin(x * freq * 2 * math.pi) * np.sin(y * freq * 2 * math.pi * 0.5 + np.sin(x * freq * math.pi) * 0.5)
    return 0.5 + 0.5 * a * depth


def streaks(n=TEX, freq=60):
    """Fibres along v (hair, wool nap)."""
    g = RNG.random((1, freq))
    s = _resize(np.repeat(g, freq, axis=0), n)
    return s * 0.6 + fbm(n, 16, 4) * 0.4


def colorize(h, dark, light):
    h = np.clip(h, 0, 1)[..., None]
    return np.array(dark) * (1 - h) + np.array(light) * h


def normal_from_height(h, strength):
    gy, gx = np.gradient(h)
    nx, ny, nz = -gx * strength, -gy * strength, np.ones_like(h)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.stack([nx / ln * 0.5 + 0.5, ny / ln * 0.5 + 0.5, nz / ln * 0.5 + 0.5], -1)


def save_image(name, rgb, colorspace="sRGB"):
    n = rgb.shape[0]
    img = bpy.data.images.new(name, n, n, alpha=False)
    rgba = np.concatenate([np.clip(rgb, 0, 1), np.ones((n, n, 1))], -1)
    img.pixels.foreach_set(rgba[::-1].astype(np.float32).ravel())  # Blender rows go bottom-up
    img.update()
    path = os.path.join(OUT_DIR, "textures", name + ".png")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    img = bpy.data.images.load(path)
    img.colorspace_settings.name = colorspace
    return img


def make_textures():
    """name -> (albedo rgb, height for the normal map, normal strength, roughness)."""
    t = {}
    # Worn linen: weave, blotches, dirt towards the hem (v = 0).
    v = np.linspace(0, 1, TEX)[:, None] * np.ones((1, TEX))
    blot = fbm(base=6)
    h = weave(freq=110) * 0.35 + fbm(base=24, octaves=4) * 0.65
    dirt = np.clip((0.45 - v) * 1.6, 0, 1) * (0.5 + blot * 0.8)
    c = colorize(h * 0.5 + blot * 0.5, (0.42, 0.39, 0.34), (0.66, 0.62, 0.55))
    c = c * (1 - dirt[..., None] * 0.45) + np.array((0.28, 0.21, 0.14)) * dirt[..., None] * 0.45
    t["linen"] = (c, h, 5.0, 0.92)
    # Heavy wool cloak: oxblood, felted nap, faded patches, dark hem.
    nap = streaks(freq=90)
    blot = fbm(base=5)
    h = nap * 0.5 + fbm(base=32, octaves=4) * 0.5
    c = colorize(blot * 0.7 + nap * 0.3, (0.21, 0.07, 0.055), (0.42, 0.16, 0.11))
    t["wool"] = (c, h, 6.0, 0.95)
    # Dark trousers.
    h = weave(freq=140) * 0.3 + fbm(base=20, octaves=4) * 0.7
    c = colorize(fbm(base=6) * 0.6 + h * 0.4, (0.07, 0.055, 0.045), (0.2, 0.15, 0.11))
    t["trousers"] = (c, h, 4.0, 0.9)
    # Undershirt (sleeves).
    h = weave(freq=150) * 0.4 + fbm(base=20, octaves=4) * 0.6
    c = colorize(h, (0.05, 0.05, 0.055), (0.14, 0.13, 0.13))
    t["undershirt"] = (c, h, 4.0, 0.9)
    # Leather: creases, scuffs, darker oil stains.
    crease = np.abs(fbm(base=10, octaves=5) - 0.5) * 2
    scuff = fbm(base=14)
    h = 1 - crease ** 0.5 * 0.6 + fbm(base=64, octaves=3) * 0.3
    c = colorize(scuff * 0.6 + h * 0.4, (0.16, 0.09, 0.05), (0.46, 0.3, 0.18))
    c = c * (0.75 + 0.25 * np.clip(crease * 3, 0, 1))[..., None]
    t["leather"] = (c, h, 7.0, 0.62)
    # Skin: fair, light redness, pores.
    h = fbm(base=60, octaves=3)
    red = fbm(base=4)
    c = colorize(h * 0.3 + 0.5, (0.74, 0.55, 0.45), (0.9, 0.72, 0.62))
    c = c + np.array((0.05, -0.02, -0.02)) * red[..., None]
    t["skin"] = (c, h, 1.5, 0.55)
    # Beard / hair.
    s = streaks(freq=140)
    t["hair"] = (colorize(s, (0.08, 0.05, 0.035), (0.3, 0.2, 0.13)), s, 6.0, 0.7)
    t["eye"] = (np.ones((8, 8, 3)) * np.array((0.04, 0.035, 0.03)), np.zeros((8, 8)), 0.0, 0.2)
    t["metal"] = (colorize(fbm(base=8), (0.22, 0.21, 0.2), (0.42, 0.4, 0.37)), fbm(base=40, octaves=3), 2.0, 0.45)
    return t


MATS = ["linen", "wool", "trousers", "undershirt", "leather", "skin", "hair", "eye", "metal"]


def make_materials():
    tex = make_textures()
    mats = {}
    for name in MATS:
        rgb, h, strength, rough = tex[name]
        m = bpy.data.materials.new("hero_" + name)
        m.use_backface_culling = name not in ("wool", "linen")
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        bsdf.inputs["Roughness"].default_value = rough
        img = nt.nodes.new("ShaderNodeTexImage")
        img.image = save_image("hero_%s_albedo" % name, rgb)
        nt.links.new(img.outputs["Color"], bsdf.inputs["Base Color"])
        if strength > 0:
            nimg = nt.nodes.new("ShaderNodeTexImage")
            nimg.image = save_image("hero_%s_normal" % name, normal_from_height(h, strength), "Non-Color")
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nt.links.new(nimg.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
        if name == "metal":
            bsdf.inputs["Metallic"].default_value = 0.85
        mats[name] = m
    return mats


# ------------------------------------------------------------------ geometry

class Part:
    """Geometry of one material, skinned to a set of bones."""

    def __init__(self, name, mat, bones, power=4.0):
        self.name, self.mat, self.bones, self.power = name, mat, bones, power
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")


def _frame(axis):
    axis = axis.normalized()
    ref = Vector((0, 0, 1)) if abs(axis.z) < 0.9 else Vector((0, -1, 0))
    x = ref.cross(axis).normalized() if abs(axis.z) < 0.9 else Vector((1, 0, 0))
    y = axis.cross(x).normalized()
    return x, y


def loft(part, rings, seg=20, arc=None, cap0=False, cap1=False, uv_scale=2.0, shape=None):
    """rings: list of dicts c (centre), rx, ry, optional axis, ryb (back radius), open (deg).
    Ring angle a = 0 at the front (-Y for vertical rings), increasing towards +X.
    open = half-width in degrees of a gap at the front (cloak, hood); arc rings are open strips."""
    bm = part.bm
    rows = []
    n_axis = len(rings)
    for i, r in enumerate(rings):
        c = Vector(r["c"])
        if "axis" in r:
            axis = Vector(r["axis"])
        else:
            a0 = Vector(rings[max(i - 1, 0)]["c"])
            a1 = Vector(rings[min(i + 1, n_axis - 1)]["c"])
            axis = (a1 - a0) if (a1 - a0).length > 1e-6 else Vector((0, 0, 1))
        if abs(axis.normalized().z) > 0.7:
            fx, fy = Vector((1, 0, 0)), Vector((0, -1, 0))  # vertical: x right, "y" = front (-Y)
        else:
            fx, fy = _frame(axis)
            fy = -fy if fy.y > 0 else fy
        gap = math.radians(r.get("open", 0.0))
        row = []
        cols = seg + (1 if gap > 0 else 0)
        for k in range(cols):
            if gap > 0:
                a = gap + (2 * math.pi - 2 * gap) * k / seg
            else:
                a = 2 * math.pi * k / seg
            ry = r["ry"] if math.cos(a) >= 0 else r.get("ryb", r["ry"])
            rx = r["rx"]
            if shape:
                rx, ry = shape(i, a, rx, ry)
            p = c + fx * (math.sin(a) * rx) + fy * (math.cos(a) * ry)
            if "dz" in r:
                p.z += r["dz"](a)
            row.append(bm.verts.new(p))
        rows.append((row, gap > 0))
    # UVs: u along the ring (by arc length), v along the loft.
    vacc = [0.0]
    for i in range(1, len(rings)):
        vacc.append(vacc[-1] + (Vector(rings[i]["c"]) - Vector(rings[i - 1]["c"])).length)
    for i in range(len(rows) - 1):
        r0, open0 = rows[i]
        r1, _ = rows[i + 1]
        cols = len(r0)
        span = cols - 1 if open0 else cols
        circ = 2 * math.pi * max(rings[i]["rx"], rings[i]["ry"])
        for k in range(span):
            k2 = (k + 1) % cols
            f = bm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
            for loop, (kk, ii) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))):
                loop[part.uv].uv = (kk / seg * circ * uv_scale, vacc[ii] * uv_scale)
    for cap, idx in ((cap0, 0), (cap1, len(rows) - 1)):
        if cap:
            ring = rows[idx][0]
            centre = sum((v.co for v in ring), Vector()) / len(ring)
            cv = bm.verts.new(centre)
            for k in range(len(ring)):
                vs = (ring[k], ring[(k + 1) % len(ring)], cv)
                f = bm.faces.new(vs if idx == len(rows) - 1 else vs[::-1])
                for loop in f.loops:
                    loop[part.uv].uv = (0.5 + (loop.vert.co - centre).x * 3, 0.5 + (loop.vert.co - centre).y * 3)
    return rows


def ellipsoid(part, c, r, seg=10):
    bm = part.bm
    m = Matrix.Diagonal((r[0], r[1], r[2], 1.0))
    m.translation = Vector(c)
    res = bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(4, seg // 2 + 1), radius=1.0, matrix=m)
    return res


def tube_path(part, pts, radius, seg=8):
    rings = [{"c": p, "rx": radius, "ry": radius * 0.6} for p in pts]
    loft(part, rings, seg=seg, cap0=True, cap1=True)


# ------------------------------------------------------------------ the hero

def build_parts():
    P = {}

    def part(name, mat, bones, power=4.0):
        P[name] = Part(name, mat, bones, power)
        return P[name]

    for s, side in ((1, "L"), (-1, "R")):
        legb = ["hips", "thigh." + side, "shin." + side]
        # Trousers, tucked into the boots.
        p = part("trousers_" + side, "trousers", legb)
        loft(p, [
            {"c": (s * 0.088, 0.0, 0.97), "rx": 0.09, "ry": 0.092},
            {"c": (s * 0.094, 0.0, 0.86), "rx": 0.083, "ry": 0.088},
            {"c": (s * 0.1, -0.004, 0.72), "rx": 0.07, "ry": 0.074},
            {"c": (s * 0.104, -0.008, 0.56), "rx": 0.058, "ry": 0.062},
            {"c": (s * 0.106, 0.0, 0.47), "rx": 0.06, "ry": 0.064},
            {"c": (s * 0.107, 0.008, 0.39), "rx": 0.062, "ry": 0.066},
        ], seg=16)
        # Tall boots with a turned-down cuff and two straps.
        p = part("boot_" + side, "leather", ["shin." + side, "foot." + side])
        loft(p, [
            {"c": (s * 0.107, 0.008, 0.47), "rx": 0.072, "ry": 0.076},
            {"c": (s * 0.107, 0.008, 0.44), "rx": 0.07, "ry": 0.074},
            {"c": (s * 0.107, 0.01, 0.41), "rx": 0.064, "ry": 0.068},
            {"c": (s * 0.108, 0.012, 0.3), "rx": 0.062, "ry": 0.066},
            {"c": (s * 0.108, 0.01, 0.19), "rx": 0.05, "ry": 0.054},
            {"c": (s * 0.108, 0.008, 0.11), "rx": 0.048, "ry": 0.055},
        ], seg=16)
        for z in (0.36, 0.25):
            p2 = part("strap_%s_%d" % (side, int(z * 100)), "hair", ["shin." + side])
            loft(p2, [
                {"c": (s * 0.108, 0.011, z - 0.012), "rx": 0.0655, "ry": 0.0695},
                {"c": (s * 0.108, 0.011, z + 0.012), "rx": 0.0655, "ry": 0.0695},
            ], seg=16)
        p = part("foot_" + side, "leather", ["shin." + side, "foot." + side])
        loft(p, [
            {"c": (s * 0.108, 0.06, 0.055), "rx": 0.044, "ry": 0.05, "axis": (0, -1, 0)},
            {"c": (s * 0.108, 0.02, 0.055), "rx": 0.05, "ry": 0.055, "axis": (0, -1, 0)},
            {"c": (s * 0.11, -0.06, 0.045), "rx": 0.052, "ry": 0.045, "axis": (0, -1, 0)},
            {"c": (s * 0.112, -0.13, 0.036), "rx": 0.048, "ry": 0.036, "axis": (0, -1, 0)},
            {"c": (s * 0.112, -0.175, 0.032), "rx": 0.034, "ry": 0.03, "axis": (0, -1, 0)},
        ], seg=14, cap0=True, cap1=True)
        # Arms: dark sleeves, short linen oversleeve, leather bracers, hands.
        armb = ["chest", "shoulder." + side, "upper_arm." + side, "forearm." + side, "hand." + side]
        sh, el, wr = Vector((s * 0.2, 0.01, 1.43)), Vector((s * 0.235, 0.0, 1.15)), Vector((s * 0.255, -0.035, 0.89))
        p = part("sleeve_" + side, "undershirt", armb)
        loft(p, [
            {"c": sh + Vector((-s * 0.02, 0, 0.02)), "rx": 0.062, "ry": 0.06},
            {"c": sh.lerp(el, 0.35), "rx": 0.056, "ry": 0.055},
            {"c": el, "rx": 0.046, "ry": 0.048},
            {"c": el.lerp(wr, 0.45), "rx": 0.045, "ry": 0.042},
            {"c": wr, "rx": 0.035, "ry": 0.033},
        ], seg=14)
        p = part("oversleeve_" + side, "linen", armb)
        loft(p, [
            {"c": sh + Vector((-s * 0.015, 0, 0.03)), "rx": 0.078, "ry": 0.074},
            {"c": sh.lerp(el, 0.3), "rx": 0.074, "ry": 0.07},
            {"c": sh.lerp(el, 0.55), "rx": 0.07, "ry": 0.068},
        ], seg=14)
        p = part("bracer_" + side, "leather", armb)
        loft(p, [
            {"c": el.lerp(wr, 0.45), "rx": 0.05, "ry": 0.047},
            {"c": el.lerp(wr, 0.75), "rx": 0.044, "ry": 0.042},
            {"c": wr + (wr - el).normalized() * 0.005, "rx": 0.04, "ry": 0.038},
        ], seg=14)
        p = part("hand_" + side, "skin", ["forearm." + side, "hand." + side])
        d = Vector((s * 0.01, -0.015, -1)).normalized()
        loft(p, [
            {"c": wr, "rx": 0.03, "ry": 0.024},
            {"c": wr + d * 0.05, "rx": 0.04, "ry": 0.02},
            {"c": wr + d * 0.1, "rx": 0.038, "ry": 0.017},
            {"c": wr + d * 0.155, "rx": 0.026, "ry": 0.013},
        ], seg=12, cap1=True)
        tube_path(part("thumb_" + side, "skin", ["hand." + side]),
                  [wr + d * 0.03 + Vector((0, -0.022, 0)), wr + d * 0.07 + Vector((0, -0.035, 0)),
                   wr + d * 0.1 + Vector((0, -0.033, 0))], 0.011)

    body = ["hips", "spine", "chest", "neck", "thigh.L", "thigh.R"]
    # Linen tunic, belted, with gentle folds and a ragged hem.
    p = part("tunic", "linen", body, 2.5)

    def tunic_shape(i, a, rx, ry):
        k = max(0.0, (4 - i) / 4)  # folds fade upwards
        f = 1 + 0.035 * k * math.sin(a * 7 + 0.6) + 0.02 * k * math.sin(a * 13)
        return rx * f, ry * f

    loft(p, [
        {"c": (0, 0.005, 0.66), "rx": 0.215, "ry": 0.165, "dz": lambda a: 0.018 * math.sin(a * 5) + 0.01 * math.sin(a * 11)},
        {"c": (0, 0.005, 0.76), "rx": 0.2, "ry": 0.15},
        {"c": (0, 0.005, 0.88), "rx": 0.182, "ry": 0.135},
        {"c": (0, 0.005, 0.98), "rx": 0.165, "ry": 0.122},
        {"c": (0, 0.008, 1.06), "rx": 0.158, "ry": 0.118},
        {"c": (0, 0.01, 1.18), "rx": 0.168, "ry": 0.122},
        {"c": (0, 0.012, 1.3), "rx": 0.185, "ry": 0.13, "ryb": 0.122},
        {"c": (0, 0.014, 1.39), "rx": 0.2, "ry": 0.118, "ryb": 0.11},
        {"c": (0, 0.016, 1.45), "rx": 0.17, "ry": 0.095},
        {"c": (0, 0.018, 1.5), "rx": 0.09, "ry": 0.075},
        {"c": (0, 0.02, 1.53), "rx": 0.062, "ry": 0.06},
    ], seg=28, shape=tunic_shape)
    # Belt, buckle, pouch, chest strap.
    p = part("belt", "leather", ["hips", "spine"])
    loft(p, [{"c": (0, 0.008, z), "rx": 0.168, "ry": 0.128} for z in (1.0, 1.025, 1.05)], seg=28)
    ellipsoid(part("buckle", "metal", ["hips", "spine"]), (0.0, -0.13, 1.025), (0.025, 0.008, 0.022), 8)
    p = part("pouch", "leather", ["hips", "thigh.L"])
    loft(p, [
        {"c": (0.17, 0.0, 1.0), "rx": 0.03, "ry": 0.05, "axis": (0, 0, 1)},
        {"c": (0.178, 0.0, 0.95), "rx": 0.036, "ry": 0.056, "axis": (0, 0, 1)},
        {"c": (0.178, 0.0, 0.9), "rx": 0.032, "ry": 0.05, "axis": (0, 0, 1)},
    ], seg=12, cap0=True, cap1=True)
    pts = []
    for k in range(9):  # from the right hip, across the chest, over the left shoulder
        t = k / 8
        z = 1.06 + t * 0.42
        x = -0.15 + t * 0.27
        y = -(0.126 + 0.012 * math.sin(t * math.pi)) if t < 0.92 else -0.06
        pts.append(Vector((x, y, z)))
    tube_path(part("strap", "leather", ["spine", "chest", "shoulder.L"], 3.0), pts, 0.017, 6)

    # Head: neck, skull, nose, brows, eyes, ears, short beard and moustache.
    hb = ["neck", "head"]
    p = part("neck", "skin", ["chest", "neck", "head"])
    loft(p, [{"c": (0, 0.02, 1.5), "rx": 0.06, "ry": 0.06}, {"c": (0, 0.018, 1.6), "rx": 0.055, "ry": 0.057}], seg=14)
    p = part("head", "skin", hb)
    loft(p, [
        {"c": (0, 0.015, 1.585), "rx": 0.052, "ry": 0.055},
        {"c": (0, 0.005, 1.61), "rx": 0.064, "ry": 0.078, "ryb": 0.06},
        {"c": (0, 0.0, 1.645), "rx": 0.072, "ry": 0.09, "ryb": 0.075},
        {"c": (0, 0.0, 1.685), "rx": 0.076, "ry": 0.095, "ryb": 0.088},
        {"c": (0, 0.0, 1.725), "rx": 0.079, "ry": 0.096, "ryb": 0.098},
        {"c": (0, 0.0, 1.765), "rx": 0.079, "ry": 0.094, "ryb": 0.1},
        {"c": (0, 0.002, 1.8), "rx": 0.07, "ry": 0.084, "ryb": 0.09},
        {"c": (0, 0.005, 1.83), "rx": 0.046, "ry": 0.056, "ryb": 0.062},
    ], seg=20, cap0=False, cap1=True)
    p = part("nose", "skin", hb)
    loft(p, [
        {"c": (0, -0.094, 1.735), "rx": 0.012, "ry": 0.01, "axis": (0, -0.4, -1)},
        {"c": (0, -0.108, 1.71), "rx": 0.014, "ry": 0.013, "axis": (0, -0.4, -1)},
        {"c": (0, -0.112, 1.688), "rx": 0.017, "ry": 0.014, "axis": (0, -0.2, -1)},
        {"c": (0, -0.1, 1.68), "rx": 0.014, "ry": 0.01, "axis": (0, 0.4, -1)},
    ], seg=10, cap1=True)
    for s in (1, -1):
        ellipsoid(part("eye_%d" % s, "eye", hb), (s * 0.032, -0.083, 1.728), (0.012, 0.008, 0.008), 8)
        ellipsoid(part("brow_%d" % s, "hair", hb), (s * 0.033, -0.09, 1.747), (0.022, 0.009, 0.006), 8)
        ellipsoid(part("ear_%d" % s, "skin", hb), (s * 0.08, 0.005, 1.71), (0.012, 0.02, 0.03), 8)
    p = part("beard", "hair", hb, 3.0)
    loft(p, [
        {"c": (0, 0.012, 1.588), "rx": 0.035, "ry": 0.055},
        {"c": (0, 0.0, 1.605), "rx": 0.058, "ry": 0.084, "ryb": 0.05},
        {"c": (0, 0.0, 1.635), "rx": 0.072, "ry": 0.094, "ryb": 0.06},
        {"c": (0, 0.0, 1.67), "rx": 0.079, "ry": 0.096, "ryb": 0.07},
        {"c": (0, 0.0, 1.7), "rx": 0.08, "ry": 0.09, "ryb": 0.075},
    ], seg=20, cap0=True, shape=lambda i, a, rx, ry: (rx, ry) if math.cos(a) > 0.2 else (rx * 0.85, ry * 0.7))
    ellipsoid(part("moustache", "hair", hb), (0, -0.1, 1.668), (0.034, 0.012, 0.008), 10)

    # Hooded cloak (one part: shoulders to hem; hood on top).
    cb = ["hips", "spine", "chest", "neck", "shoulder.L", "shoulder.R", "upper_arm.L", "upper_arm.R", "thigh.L", "thigh.R"]
    p = part("cloak", "wool", cb, 2.2)

    def drape(i, a, rx, ry):
        k = i / 5.0  # deeper folds lower down
        f = 1 + k * (0.05 * math.sin(a * 6 + 1.0) + 0.025 * math.sin(a * 11 + 0.3))
        return rx * f, ry * f

    loft(p, [
        {"c": (0, 0.03, 0.6), "rx": 0.36, "ry": 0.3, "open": 62, "dz": lambda a: 0.02 * math.sin(a * 4)},
        {"c": (0, 0.03, 0.8), "rx": 0.34, "ry": 0.28, "open": 56},
        {"c": (0, 0.03, 1.0), "rx": 0.33, "ry": 0.255, "open": 50},
        {"c": (0, 0.03, 1.18), "rx": 0.325, "ry": 0.23, "open": 44},
        {"c": (0, 0.03, 1.34), "rx": 0.33, "ry": 0.2, "open": 36},
        {"c": (0, 0.03, 1.44), "rx": 0.3, "ry": 0.175, "open": 28},
        {"c": (0, 0.03, 1.5), "rx": 0.2, "ry": 0.15, "open": 20},
        {"c": (0, 0.03, 1.53), "rx": 0.14, "ry": 0.135, "open": 18},
    ][::-1][::-1], seg=36, shape=lambda i, a, rx, ry: drape(6 - i, a, rx, ry))
    p = part("hood", "wool", ["chest", "neck", "head"], 2.5)
    hood = [
        (1.5, 0.17, 0.15, 0.03, 18),
        (1.56, 0.125, 0.14, 0.03, 28),
        (1.62, 0.112, 0.135, 0.025, 48),
        (1.68, 0.11, 0.135, 0.02, 56),
        (1.74, 0.11, 0.134, 0.02, 58),
        (1.8, 0.104, 0.128, 0.025, 54),
        (1.86, 0.088, 0.114, 0.035, 44),
        (1.91, 0.06, 0.088, 0.05, 30),
        (1.945, 0.03, 0.06, 0.07, 14),
        (1.96, 0.008, 0.03, 0.1, 6),
    ]
    loft(p, [{"c": (0, cy, z), "rx": rx, "ry": ry, "open": op} for z, rx, ry, cy, op in hood], seg=30,
         shape=lambda i, a, rx, ry: (rx * (1 + 0.03 * math.sin(a * 5)), ry))
    return P


# ------------------------------------------------------------------ rig

BONES = [
    # name, head, tail, parent
    ("hips", (0, 0.01, 0.95), (0, 0.01, 1.06), None),
    ("spine", (0, 0.01, 1.06), (0, 0.012, 1.25), "hips"),
    ("chest", (0, 0.012, 1.25), (0, 0.016, 1.46), "spine"),
    ("neck", (0, 0.016, 1.46), (0, 0.016, 1.6), "chest"),
    ("head", (0, 0.016, 1.6), (0, 0.016, 1.85), "neck"),
]
for _s, _n in ((1, "L"), (-1, "R")):
    BONES += [
        ("shoulder." + _n, (_s * 0.03, 0.016, 1.43), (_s * 0.19, 0.012, 1.43), "chest"),
        ("upper_arm." + _n, (_s * 0.2, 0.01, 1.43), (_s * 0.235, 0.0, 1.15), "shoulder." + _n),
        ("forearm." + _n, (_s * 0.235, 0.0, 1.15), (_s * 0.255, -0.035, 0.89), "upper_arm." + _n),
        ("hand." + _n, (_s * 0.255, -0.035, 0.89), (_s * 0.26, -0.05, 0.74), "forearm." + _n),
        ("thigh." + _n, (_s * 0.095, 0.0, 0.95), (_s * 0.105, -0.008, 0.53), "hips"),
        ("shin." + _n, (_s * 0.105, -0.008, 0.53), (_s * 0.108, 0.01, 0.07), "thigh." + _n),
        ("foot." + _n, (_s * 0.108, 0.01, 0.07), (_s * 0.112, -0.15, 0.03), "shin." + _n),
    ]


# The cloth of every cloak hangs on a net of bones (rows from the shoulder blades to the hem, five in a row); CapeCloth moves them
# in the game. Row 0 is the chest itself.
CAPE_Z, CAPE_COLS = (1.30, 1.05, 0.80, 0.55, 0.30), 5
CAPE_TURN = math.radians(40)  # between two columns, round the back


def cape_shape(z):
    """Middle (y), half width and depth of a hanging cloak at a height."""
    return (np.interp(z, [0.30, 0.80, 1.10, 1.30], [0.095, 0.075, 0.058, 0.050]), np.interp(z, [0.30, 0.80, 1.10, 1.30], [0.298, 0.242, 0.215, 0.205]),
            np.interp(z, [0.30, 0.80, 1.10, 1.30], [0.191, 0.155, 0.138, 0.131]))


def cape_bones():
    out = []
    for r, z in enumerate(CAPE_Z[1:], 1):
        y, w, d = cape_shape(z)
        for c in range(CAPE_COLS):
            a = (c - 2) * CAPE_TURN
            h = (float(w * math.sin(a)), float(y + d * math.cos(a)), z)
            out.append(("cape_%d_%d" % (r, c), h, (h[0], h[1], z - 0.08), "chest"))
    return out


def cape_weights(P, old):
    """Weights of a cloak's points: `old` above the shoulder blades, the net below."""
    z = P[:, 2]
    y, w, d = cape_shape(z)
    u = np.clip(np.arctan2(P[:, 0] / w, (P[:, 1] - y) / d) / CAPE_TURN + 2, 0, CAPE_COLS - 1)
    r = np.clip((CAPE_Z[0] - z) / (CAPE_Z[0] - CAPE_Z[1]), 0, len(CAPE_Z) - 1)
    top = np.clip((z - CAPE_Z[0]) / 0.11, 0, 1)
    top = top * top * (3 - 2 * top)
    out = {b: q * top for b, q in old.items()}
    out["chest"] = out.get("chest", 0) + (1 - top) * np.clip(1 - r, 0, 1)
    for i in range(1, len(CAPE_Z)):
        for c in range(CAPE_COLS):
            out["cape_%d_%d" % (i, c)] = np.clip(1 - np.abs(r - i), 0, 1) * np.clip(1 - np.abs(u - c), 0, 1)
    return out


HERO_BONES = BONES


def make_armature():
    arm_data = bpy.data.armatures.new("HeroRig")
    arm = bpy.data.objects.new("HeroRig", arm_data)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for name, h, t, parent in BONES + (cape_bones() if BONES is HERO_BONES else []):
        b = arm_data.edit_bones.new(name)
        b.head, b.tail = Vector(h), Vector(t)
        b.roll = 0.0
        if parent:
            b.parent = arm_data.edit_bones[parent]
            b.use_connect = (Vector(arm_data.edit_bones[parent].tail) - b.head).length < 1e-4
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm


def _seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
    return (p - (a + ab * t)).length


def skin(ob, part, arm):
    segs = {n: (Vector(h), Vector(t)) for n, h, t, _ in BONES}
    groups = {b: ob.vertex_groups.get(b) or ob.vertex_groups.new(name=b) for b in segs}
    for v in ob.data.vertices:
        p = v.co
        ws = []
        for b in part.bones:
            d = _seg_dist(p, *segs[b])
            ws.append((1.0 / (d ** part.power + 1e-6), b))
        ws.sort(reverse=True)
        ws = ws[:3]
        tot = sum(w for w, _ in ws)
        for w, b in ws:
            if w / tot > 0.02:
                groups[b].add([v.index], w / tot, "REPLACE")


# ------------------------------------------------------------------ animation

def _local_axis(arm, bone, world_axis):
    m = arm.data.bones[bone].matrix_local.to_3x3()
    return (m.inverted() @ Vector(world_axis)).normalized()


def pose(arm, frame, rots, hips_up=0.0):
    """rots: bone -> list of (world axis, degrees). Rest-pose axes (good enough for small swings)."""
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        q = Quaternion()
        for axis, deg in rots.get(pb.name, []):
            q = q @ Quaternion(_local_axis(arm, pb.name, axis), math.radians(deg))
        pb.rotation_quaternion = q
        pb.keyframe_insert("rotation_quaternion", frame=frame)
    hips = arm.pose.bones["hips"]
    hips.location = Vector((0, hips_up, 0))  # bone Y = world up for the hips
    hips.keyframe_insert("location", frame=frame)


X, Z = (1, 0, 0), (0, 0, 1)


def walk_pose(t):
    """t in [0, 1): one full stride (left foot forward at t = 0.25)."""
    w = 2 * math.pi * t
    r = {}
    for side, ph in (("L", 0.0), ("R", math.pi)):
        sw = math.sin(w + ph)  # +1: leg forward
        cw = math.cos(w + ph)  # +: leg swinging forward
        r["thigh." + side] = [(X, -32 * sw - 4)]
        r["shin." + side] = [(X, 8 + 50 * max(0.0, cw) ** 1.5)]
        r["foot." + side] = [(X, -10 * sw + 8 * max(0.0, -cw))]
        r["upper_arm." + side] = [(X, 20 * sw)]  # + = back: each arm swings against its own leg
        r["forearm." + side] = [(X, -14 - 10 * max(0.0, -sw))]
    r["hips"] = [(Z, 5 * math.sin(w)), (X, -3)]
    r["spine"] = [(Z, -4 * math.sin(w)), (X, 3)]
    r["chest"] = [(Z, -3 * math.sin(w)), (X, 2)]
    r["head"] = [(Z, 2 * math.sin(w)), (X, -3)]
    return r, -0.028 * math.cos(2 * w) - 0.01


def idle_pose(t):
    w = 2 * math.pi * t
    b = math.sin(w)
    r = {
        "chest": [(X, -1.2 * b)],
        "spine": [(X, -0.5 * b), (Z, 1.0 * math.sin(w + 0.7))],
        "head": [(X, 0.8 * b), (Z, 3.0 * math.sin(w * 0.5))],
        "upper_arm.L": [(X, 1.5 * b), (Z, -2)],
        "upper_arm.R": [(X, 1.5 * b), (Z, 2)],
        "forearm.L": [(X, -8 - 1.5 * b)],
        "forearm.R": [(X, -8 - 1.5 * b)],
        "thigh.L": [(X, 1.0)],
        "thigh.R": [(X, -1.0)],
    }
    return r, 0.004 * b


CHOP_KEYS = [
    # (t, upper_arm.R, forearm.R, upper_arm.L, forearm.L, spine, chest, thigh.L, thigh.R)
    (0.00, 0, -10, 0, -10, 0, 0, 0, 0),
    (0.40, -165, -55, -40, -50, -10, -8, -14, 10),  # wind up: tool raised over the right shoulder
    (0.50, -55, -8, -20, -30, 16, 10, -18, 12),  # the blow lands in front, at about knee height
    (0.62, -45, -12, -15, -30, 14, 8, -16, 10),
    (1.00, 0, -10, 0, -10, 0, 0, 0, 0),
]


def chop_pose(t):
    """One swing of an axe / pickaxe with the right hand (t in [0, 1])."""
    for k in range(len(CHOP_KEYS) - 1):
        a, b = CHOP_KEYS[k], CHOP_KEYS[k + 1]
        if a[0] <= t <= b[0]:
            u = (t - a[0]) / (b[0] - a[0])
            u = u * u * (3 - 2 * u) if k != 1 else u * u  # the blow accelerates
            v = [a[i] + (b[i] - a[i]) * u for i in range(1, 9)]
            break
    else:
        v = list(CHOP_KEYS[-1][1:])
    r = {
        "upper_arm.R": [(X, v[0]), (Z, -6)],
        "forearm.R": [(X, v[1])],
        "upper_arm.L": [(X, v[2]), (Z, 8)],
        "forearm.L": [(X, v[3])],
        "spine": [(X, v[4]), (Z, 6 * math.sin(math.pi * t))],
        "chest": [(X, v[5]), (Z, 10 * math.sin(math.pi * t))],
        "thigh.L": [(X, v[6])],
        "thigh.R": [(X, v[7])],
        "shin.L": [(X, -v[6] * 0.8)],
        "shin.R": [(X, v[7] * 0.4)],
        "head": [(X, -v[4] * 0.4)],
    }
    return r, -0.03 * max(0.0, math.sin(math.pi * t))


SLASH_KEYS = [
    # (t, upper_arm.R X, upper_arm.R Y (out), forearm.R, chest Z (twist), spine X, upper_arm.L X, hips up)
    (0.00, 0, 0, -10, 0, 0, 0, 0.0),
    (0.35, -115, 55, -75, -32, -4, -25, -0.01),  # sword drawn up and out over the right shoulder
    (0.50, -78, -28, -6, 34, 12, 12, -0.04),  # cut across to the left, arm straight
    (0.62, -62, -32, -12, 38, 10, 10, -0.04),
    (1.00, 0, 0, -10, 0, 0, 0, 0.0),
]


def slash_pose(t):
    """A forehand diagonal sword cut, right hand (t in [0, 1], the cut at 0.5)."""
    for k in range(len(SLASH_KEYS) - 1):
        a, b = SLASH_KEYS[k], SLASH_KEYS[k + 1]
        if a[0] <= t <= b[0]:
            u = (t - a[0]) / (b[0] - a[0])
            u = u * u if k == 1 else u * u * (3 - 2 * u)
            v = [a[i] + (b[i] - a[i]) * u for i in range(1, 8)]
            break
    else:
        v = list(SLASH_KEYS[-1][1:])
    Y = (0, 1, 0)
    return {
        "upper_arm.R": [(X, v[0]), (Y, v[1])],
        "forearm.R": [(X, v[2])],
        "chest": [(Z, v[3])],
        "spine": [(X, v[4]), (Z, v[3] * 0.4)],
        "upper_arm.L": [(X, v[5]), (Y, -10)],
        "forearm.L": [(X, -30)],
        "thigh.L": [(X, -18 * max(0.0, v[4]) / 12)],
        "thigh.R": [(X, 10 * max(0.0, v[4]) / 12)],
        "shin.L": [(X, 14 * max(0.0, v[4]) / 12)],
        "head": [(Z, -v[3] * 0.5)],
    }, v[6]


ZAP_KEYS = [
    # (t, upper_arm.R X, forearm.R, chest Z, spine X, upper_arm.L X, hand.R X (wrist: tool points ahead))
    (0.00, 0, -10, 0, 0, 0, 0),
    (0.30, -55, -75, -8, -4, -10, 30),  # wand drawn up by the shoulder
    (0.45, -88, -2, 14, 6, 8, 80),  # thrust: the arm and the wand point at the target, the bolt leaves
    (0.62, -78, -14, 10, 4, 6, 75),
    (1.00, 0, -10, 0, 0, 0, 0),
]


def zap_pose(t):
    """Points the wand and lets a bolt go (t in [0, 1], release at 0.45)."""
    for k in range(len(ZAP_KEYS) - 1):
        a, b = ZAP_KEYS[k], ZAP_KEYS[k + 1]
        if a[0] <= t <= b[0]:
            u = (t - a[0]) / (b[0] - a[0])
            u = u * u * (3 - 2 * u)
            v = [a[i] + (b[i] - a[i]) * u for i in range(1, 7)]
            break
    else:
        v = list(ZAP_KEYS[-1][1:])
    Y = (0, 1, 0)
    return {
        "upper_arm.R": [(X, v[0]), (Y, 6)], "forearm.R": [(X, v[1])], "hand.R": [(X, v[5])],
        "chest": [(Z, v[2])], "spine": [(X, v[3])],
        "upper_arm.L": [(X, v[4]), (Y, -12)], "forearm.L": [(X, -25)],
        "thigh.L": [(X, -10 * max(0.0, v[3]) / 6)], "shin.L": [(X, 8 * max(0.0, v[3]) / 6)],
        "head": [(Z, -v[2] * 0.4)],
    }, -0.01 * max(0.0, v[3]) / 6


def hurt_pose(t):
    k = math.sin(math.pi * min(1.0, t * 1.6)) * (1 - t * 0.3)
    Y = (0, 1, 0)
    return {
        "spine": [(X, -16 * k)], "chest": [(X, -8 * k), (Z, 6 * k)], "head": [(X, -14 * k)],
        "upper_arm.L": [(X, -20 * k), (Y, -18 * k)], "upper_arm.R": [(X, -20 * k), (Y, 18 * k)],
        "forearm.L": [(X, -20 * k)], "forearm.R": [(X, -20 * k)],
        "thigh.R": [(X, -10 * k)], "shin.R": [(X, 14 * k)],
    }, -0.02 * k


def die_pose(t):
    """Sinks to the knees, then falls on the back (and stays)."""
    a = min(1.0, t / 0.3)
    b = max(0.0, min(1.0, (t - 0.25) / 0.5))
    b = b * b
    c = max(0.0, min(1.0, (t - 0.72) / 0.28))
    Y = (0, 1, 0)
    return {
        "hips": [(X, -82 * b)],
        "spine": [(X, 14 * a - 10 * b)], "chest": [(X, 6 * a)], "head": [(X, 16 * a - 10 * b)],
        "upper_arm.L": [(X, -10 * a + 10 * b), (Y, -45 * b)], "upper_arm.R": [(X, -15 * a + 20 * b), (Y, 50 * b)],
        "forearm.L": [(X, -30)], "forearm.R": [(X, -25)],
        "thigh.L": [(X, -60 * a + 70 * b)], "thigh.R": [(X, -40 * a + 75 * b)],
        "shin.L": [(X, 100 * a - 50 * b)], "shin.R": [(X, 70 * a - 30 * b)],
        "foot.L": [(X, -20 * a)], "foot.R": [(X, -20 * a)],
    }, -0.3 * a - 0.5 * b + math.sin(math.pi * c) * 0.04


def make_action(arm, name, fn, frames, loop=True):
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    arm.animation_data_create()
    arm.animation_data.action = act
    for f in range(frames + 1):
        rots, up = fn((f % frames) / frames if loop else f / frames)
        pose(arm, f, rots, up)
    track = arm.animation_data.nla_tracks.new()
    track.name = name
    track.strips.new(name, 0, act)
    arm.animation_data.action = None
    return act


# ------------------------------------------------------------------ build

def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = FPS
    mats = make_materials()
    parts = build_parts()
    arm = make_armature()
    objs = []
    for name, part in parts.items():
        me = bpy.data.meshes.new(name)
        part.bm.normal_update()
        part.bm.to_mesh(me)
        part.bm.free()
        ob = bpy.data.objects.new(name, me)
        scene.collection.objects.link(ob)
        me.materials.append(mats[part.mat])
        for poly in me.polygons:
            poly.use_smooth = True
        bpy.context.view_layer.objects.active = ob
        if part.mat in ("wool", "linen") and name in ("cloak", "hood", "tunic"):
            sol = ob.modifiers.new("solid", "SOLIDIFY")
            sol.thickness = 0.012 if name != "tunic" else 0.006
            sol.offset = 1.0
            bpy.ops.object.modifier_apply(modifier="solid")
        if name in ("cloak", "hood", "tunic", "head", "beard"):
            sub = ob.modifiers.new("sub", "SUBSURF")
            sub.levels = 1
            bpy.ops.object.modifier_apply(modifier="sub")
        skin(ob, part, arm)
        objs.append(ob)
    # One skinned mesh.
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    hero = bpy.context.view_layer.objects.active
    hero.name = "Hero"
    hero.data.name = "Hero"
    hero.parent = arm
    mod = hero.modifiers.new("rig", "ARMATURE")
    mod.object = arm
    make_action(arm, "idle", idle_pose, 75)
    make_action(arm, "walk", walk_pose, 18)  # 0.72 s per stride, ~2.7 m/s at speed 1
    make_action(arm, "chop", chop_pose, 20, loop=False)  # 0.8 s; the game scales it to the tool's swing time
    make_action(arm, "slash", slash_pose, 15, loop=False)  # 0.6 s, the cut at 0.5
    make_action(arm, "zap", zap_pose, 15, loop=False)  # 0.6 s, the bolt at 0.45
    make_action(arm, "hurt", hurt_pose, 9, loop=False)
    make_action(arm, "die", die_pose, 35, loop=False)
    tris = sum(len(p.vertices) - 2 for p in hero.data.polygons)
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT_DIR, "hero.glb"), export_format="GLB",
                              use_selection=False, export_apply=False, export_yup=True,
                              export_animations=True, export_animation_mode="ACTIONS",
                              export_skins=True, export_cameras=False, export_lights=False,
                              export_extras=False)
    print("HERO built: %d tris, %d bones -> %s" % (tris, len(BONES), os.path.join(OUT_DIR, "hero.glb")))
    return hero, arm


def preview(hero, arm):
    """Check renders: front, three-quarter, back, game view, walk frames."""
    os.makedirs(DOC_DIR, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 640, 800
    scene.render.film_transparent = False
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.6, 0.58, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    scene.world = world
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
    scene.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = 70
    scene.collection.objects.link(cam)
    scene.camera = cam
    target = Vector((0, 0, 1.0))

    def shot(name, yaw, pitch, dist, action=None, frame=0, size=(640, 800)):
        scene.render.resolution_x, scene.render.resolution_y = size
        d = Vector((math.sin(math.radians(yaw)) * math.cos(math.radians(pitch)),
                    -math.cos(math.radians(yaw)) * math.cos(math.radians(pitch)),
                    math.sin(math.radians(pitch))))
        cam.location = target + d * dist
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        arm.animation_data.action = bpy.data.actions[action] if action else None
        for tr in arm.animation_data.nla_tracks:
            tr.mute = True
        if not action:
            for pb in arm.pose.bones:
                pb.rotation_quaternion = Quaternion()
                pb.location = Vector()
        scene.frame_set(frame)
        scene.render.filepath = os.path.join(DOC_DIR, name + ".png")
        bpy.ops.render.render(write_still=True)

    shot("front", 0, 8, 5.2)
    shot("three_quarter", 35, 10, 5.2)
    shot("back", 180, 12, 5.2)
    target = Vector((0, 0, 1.6))
    shot("face", 20, 4, 1.4, size=(480, 480))
    target = Vector((0, 0, 0.95))
    shot("walk_a", 90, 8, 5.2, "walk", 5)
    shot("walk_b", 90, 8, 5.2, "walk", 15)
    shot("game_view", 0, 55, 9.0, "walk", 3, (640, 640))
    shot("chop_windup", 90, 8, 5.2, "chop", 8)
    shot("chop_hit", 90, 8, 5.2, "chop", 10)
    shot("slash_windup", 30, 10, 5.2, "slash", 5)
    shot("slash_hit", 30, 10, 5.2, "slash", 8)
    shot("zap", 60, 10, 5.2, "zap", 7)
    target = Vector((0, 0.5, 0.4))
    shot("dead", 70, 25, 5.2, "die", 35)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    h, a = build()
    if "preview" in argv:
        preview(h, a)

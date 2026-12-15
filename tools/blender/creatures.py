"""OATHLESS wildlife and enemies (Blender, headless): models only, no rig yet.

  deer, boar, wolf, rabbit, bear            wildlife
  goblin, skeleton, bandit                  humanoids
  spider, treant, slime                     monsters

Look: dark fantasy, realistic materials on strong, slightly exaggerated shapes
that read from a high camera: heavy forequarters, sculpted fur locks, muted
colours with one accent, glowing eyes on what is hostile. All designs are ours.

Run:
  Blender -b --factory-startup --python tools/blender/creatures.py -- [only=wolf,bear] [blend] [portraits] [lineup] [export]
    blend      builds all creatures into tools/blender/creatures.blend (about 5 minutes)
    portraits  from that file: docs/creatures/<name>.png and the labelled sheet docs/creatures/creatures.png
    lineup     from that file: docs/creatures/lineup.png (all together, true relative sizes)
    export     assets/source_models/creatures/<name>.glb
    preview    quick check renders (out=/dir, default docs/creatures)
Facing: Blender -Y (= glTF/Godot +Z). Feet on z = 0. Metres.
"""
import math
import os
import sys
import tempfile
import time

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hero as H  # noqa: E402  (tileable noise, normal maps, image saving)
import sculpt as S  # noqa: E402
from sculpt import Sdf, V, fbm, lerp, nrm, noise, rgb, rot, smoothstep  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(ROOT, "assets", "source_models", "creatures")
DOC = os.path.join(ROOT, "docs", "creatures")
TMP = tempfile.mkdtemp()
BLEND = os.path.join(HERE, "creatures.blend")
KIT = os.path.join(ROOT, "assets", "source_models", "wildwood")


# ------------------------------------------------------------------ materials

def aniso(cu, cv, n=512):
    """Smooth wrapping noise with cu cells across and cv along v."""
    g = H.RNG.random((cv, cu))

    def up(a, m):
        k = a.shape[0]
        x = np.arange(m) * k / m
        i = np.floor(x).astype(int) % k
        f = (x - np.floor(x))[:, None]
        f = f * f * (3 - 2 * f)
        return a[i] * (1 - f) + a[(i + 1) % k] * f
    return up(up(g, n).T, n).T


def detail(kind):
    """(grey 0..1 near white, height, normal strength)."""
    if kind == "fur":
        h = aniso(150, 14) * 0.45 + aniso(80, 8) * 0.35 + aniso(220, 26) * 0.2
        return 0.62 + 0.5 * h, h, 9.0
    if kind == "skin":
        h = H.fbm(base=40, octaves=4) * 0.6 + H.fbm(base=8, octaves=4) * 0.4
        return 0.76 + 0.3 * h, h, 4.0
    if kind == "leather":
        c = np.abs(H.fbm(base=9, octaves=5) - 0.5) * 2
        h = 1 - c ** 0.5 * 0.6 + H.fbm(base=64, octaves=3) * 0.3
        return 0.6 + 0.35 * h, h, 8.0
    if kind == "cloth":
        h = H.weave(freq=64) * 0.4 + H.fbm(base=24, octaves=4) * 0.6
        return 0.66 + 0.38 * h, h, 7.0
    if kind == "bone":
        h = aniso(40, 8) * 0.4 + H.fbm(base=14, octaves=5) * 0.6
        return 0.66 + 0.4 * h, h, 5.0
    if kind == "wood":
        h = aniso(44, 5) * 0.6 + aniso(120, 12) * 0.4
        return 0.5 + 0.55 * h, h, 10.0
    if kind == "bark":
        a = 1 - np.abs(aniso(26, 7) - 0.5) * 2
        h = np.clip(a * 1.2 - 0.25, 0, 1) * 0.3 + (1 - a) * 0.5 + H.fbm(base=30, octaves=4) * 0.35
        return 0.42 + 0.6 * h, h, 16.0
    if kind == "chitin":
        h = H.fbm(base=26, octaves=5)
        return 0.7 + 0.35 * h, h, 6.0
    if kind == "metal":
        h = aniso(130, 10) * 0.3 + H.fbm(base=20, octaves=5) * 0.7
        return 0.6 + 0.45 * h, h, 4.0
    return np.ones((8, 8)), np.zeros((8, 8)), 0.0


#       kind: texture, roughness, metallic, emission, two-sided
MATS = {
    "fur": ("fur", 0.86, 0.0, 0.0, True), "skin": ("skin", 0.6, 0.0, 0.0, False),
    "leather": ("leather", 0.62, 0.0, 0.0, False), "cloth": ("cloth", 0.93, 0.0, 0.0, True),
    "bone": ("bone", 0.58, 0.0, 0.0, False), "wood": ("wood", 0.82, 0.0, 0.0, False),
    "bark": ("bark", 0.92, 0.0, 0.0, False), "chitin": ("chitin", 0.34, 0.0, 0.0, False),
    "metal": ("metal", 0.42, 0.9, 0.0, False), "wet": ("none", 0.18, 0.0, 0.0, False),
    "glow": ("none", 0.4, 0.0, 0.8, False), "slime": ("none", 0.1, 0.0, 0.0, False), "leaf": ("skin", 0.75, 0.0, 0.0, True),
}


def mat(kind):
    if kind in bpy.data.materials:
        return bpy.data.materials[kind]
    tex, rough, metal, emit, two = MATS[kind]
    m = bpy.data.materials.new(kind)
    m.use_backface_culling = not two
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Color"
    if tex == "none":
        nt.links.new(vc.outputs[0], b.inputs["Base Color"])
    else:
        H.RNG = np.random.default_rng(sum(map(ord, tex)))  # the same shared texture for every creature
        grey, h, st = detail(tex)
        H.OUT_DIR = TMP
        img = nt.nodes.new("ShaderNodeTexImage")
        img.image = H.save_image("cr_" + tex, np.repeat(np.clip(grey, 0, 1)[..., None], 3, 2))
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs[0].default_value = 1.0
        nt.links.new(img.outputs[0], mix.inputs[6])
        nt.links.new(vc.outputs[0], mix.inputs[7])
        nt.links.new(mix.outputs[2], b.inputs["Base Color"])
        ni = nt.nodes.new("ShaderNodeTexImage")
        ni.image = H.save_image("cr_" + tex + "_n", H.normal_from_height(h, st), "Non-Color")
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(ni.outputs[0], nm.inputs["Color"])
        nt.links.new(nm.outputs[0], b.inputs["Normal"])
    if kind == "slime":
        b.inputs["Transmission Weight"].default_value = 0.93
        b.inputs["IOR"].default_value = 1.22
    if emit:
        nt.links.new(vc.outputs[0], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit
    return m


BONE0, BONE1 = rgb("#5a4a34"), rgb("#cfc0a0")
CLAW0, CLAW1 = rgb("#3a3128"), rgb("#14110f")
DARK = rgb("#120d0b")


def mix(a, b, t):
    return lerp(a, b, np.asarray(t)[..., None])


# ------------------------------------------------------------------ quadruped parts

def paw(s, claws, x, y, size, col, fwd=1.0, claw=1.0):
    """Big foot with four toes; claws collects spikes."""
    sx = 1 if x > 0 else -1
    s.ell((x, y, size * 0.55), (size * 0.78, size * 1.0, size * 0.58), k=size * 0.5, col=col)
    for i, o in enumerate((-0.6, -0.21, 0.21, 0.6)):
        ty = y - size * (0.92 if i in (1, 2) else 0.7)
        c = (x + o * size * 1.05, ty, size * 0.36)
        s.ell(c, (size * 0.25, size * 0.42, size * 0.35), k=size * 0.1, col=col)
        a = V(*c) + V(0, -size * 0.3, size * 0.06)
        claws.append(([a, a + V(0, -size * 0.28 * claw, 0.0), a + V(0, -size * 0.5 * claw, -size * 0.28)],
                      [size * 0.11, size * 0.085, 0.001], CLAW0, CLAW1))
    s.ell((x, y + size * 0.1, -size * 0.45), (size * 2, size * 2, size * 0.45), k=0.01, mode="-")


def hoof(s, x, y, size, col):
    for o in (-1, 1):
        s.cone((x + o * size * 0.42, y - size * 0.45, size * 0.4), (x + o * size * 0.32, y + size * 0.15, size * 1.1),
               size * 0.46, size * 0.36, k=size * 0.12, col=col)
    s.box((x, y, -0.05), (0.2, 0.2, 0.05), mode="-", k=0.004, round=0.001)


def backflow(down=0.35, out=0.0):
    def f(P, N):
        d = np.zeros_like(P)
        d[:, 1], d[:, 2] = 1.0, -down
        d[:, 0] = np.sign(P[:, 0]) * out
        return d
    return f


# ------------------------------------------------------------------ wildlife

def wolf():
    rng = np.random.default_rng(5)
    back, side, pale = rgb("#2f2b29"), rgb("#62574a"), rgb("#94836a")
    s, claws = Sdf(), []
    s.ell((0, -0.26, 0.74), (0.165, 0.33, 0.215), k=0.08, col=side)
    s.chain([(0, -0.1, 0.75), (0, 0.18, 0.775), (0, 0.46, 0.78)], [0.17, 0.135, 0.14], k=0.08, col=side)
    s.ell((0, -0.4, 0.9), (0.13, 0.23, 0.15), k=0.08, col=back)
    s.ell((0.085, 0.42, 0.7), (0.08, 0.17, 0.18), k=0.06, col=side, sym=True)
    s.chain([(0, -0.46, 0.84), (0, -0.66, 0.9), (0, -0.82, 0.93)], [0.185, 0.15, 0.105], k=0.06, col=side)
    # Head, low and forward.
    h = V(0, -0.9, 0.94)
    s.ell(h, (0.094, 0.115, 0.083), k=0.04, col=side)
    s.ell(h + V(0.062, 0.015, -0.035), (0.042, 0.075, 0.05), k=0.04, col=pale, sym=True)
    s.cone(h + V(0, -0.07, 0.0), h + V(0, -0.245, -0.028), 0.06, 0.04, k=0.03, col=side)
    s.cone(h + V(0, -0.09, -0.012), h + V(0, -0.245, -0.048), 0.05, 0.033, k=0.02, col=pale)
    s.cone(h + V(0.018, -0.1, 0.048), h + V(0.07, -0.03, 0.062), 0.017, 0.02, k=0.02, col=back, sym=True)
    s.ell(h + V(0, -0.28, -0.008), (0.029, 0.022, 0.022), k=0.008, col=DARK)
    s.ell(h + V(0.05, -0.1, 0.022), (0.02, 0.022, 0.016), k=0.012, mode="-", sym=True)
    # Open, snarling mouth: wedge cut, then the jaw.
    s.box(h + V(0, -0.2, -0.088), (0.06, 0.115, 0.02), rot(x=9), k=0.008, mode="-")
    s.cone(h + V(0, -0.03, -0.07), h + V(0, -0.215, -0.125), 0.042, 0.022, k=0.02, col=pale)
    # Ears.
    s.cone(h + V(0.056, 0.02, 0.06), h + V(0.088, 0.04, 0.2), 0.044, 0.006, k=0.02, col=back, sym=True, squash=((0, 1, 0), 0.45))
    s.cone(h + V(0.06, -0.008, 0.075), h + V(0.085, 0.018, 0.175), 0.025, 0.003, k=0.008, sym=True, mode="-")
    # Legs: a walking stance.
    for sx, fy, hy in ((1, -0.1, 0.06), (-1, 0.08, -0.1)):
        x = sx * 0.125
        s.ell((x, -0.36, 0.68), (0.06, 0.11, 0.18), k=0.06, col=side)
        s.chain([(x, -0.34, 0.6), (x, -0.31 + fy * 0.3, 0.45), (x, -0.36 + fy, 0.25), (x, -0.36 + fy * 1.1, 0.09)],
                [0.084, 0.064, 0.044, 0.037], k=0.03, col=pale)
        paw(s, claws, x, -0.4 + fy * 1.1, 0.074, pale)
        s.chain([(x, 0.4, 0.66), (x * 1.05, 0.32 + hy * 0.4, 0.46), (x, 0.52 + hy, 0.28), (x, 0.49 + hy * 1.1, 0.08)],
                [0.12, 0.076, 0.042, 0.037], k=0.03, col=pale)
        paw(s, claws, x, 0.45 + hy * 1.1, 0.068, pale)
    tail = [(0, 0.56, 0.8), (0.01, 0.74, 0.74), (0.03, 0.92, 0.6), (0.05, 1.06, 0.5)]
    s.chain(tail, [0.045, 0.06, 0.06, 0.02], k=0.04, col=side)
    s.disp(lambda P: (fbm(P, 22, 3) - 0.5) * 0.008)

    def paint(P, N, C):
        n = fbm(P, 9, 3)
        up = smoothstep(0.64, 0.86, P[:, 2] + (n - 0.5) * 0.14) * (P[:, 1] > -0.82)
        C = mix(C, side, smoothstep(0.36, 0.6, P[:, 2] + (n - 0.5) * 0.1) * (P[:, 1] > -0.75) * 0.9)
        C = mix(C, back, up * 0.85)
        C = mix(C, pale, smoothstep(0.1, -0.8, N[:, 2]) * (P[:, 2] > 0.45) * 0.5)
        f = P - h
        face = (f[:, 1] < -0.02) & (f[:, 2] > -0.06)
        C = mix(C, back, face * smoothstep(0.075, 0.025, np.abs(f[:, 0])) * smoothstep(-0.03, 0.015, f[:, 2]) * 0.9)
        mouth = (f[:, 1] < -0.09) & (f[:, 2] < -0.068) & (f[:, 2] > -0.103)
        C = mix(C, rgb("#3c1411"), mouth * (np.abs(N[:, 2]) > 0.55))
        C = mix(C, DARK, smoothstep(0.03, 0.018, np.linalg.norm(np.stack([np.abs(f[:, 0]) - 0.05, f[:, 1] + 0.1, f[:, 2] - 0.022], 1), axis=1)))
        C = mix(C, DARK, smoothstep(-0.268, -0.276, f[:, 1]))
        return C * (0.8 + 0.4 * n)[:, None]

    ob = S.body("wolf", s, mat("fur"), 0.011, 15000, paint, uv=4.0, along=lambda c: c[:, 2] > 0.55)

    def region(P, N):
        y, z = P[:, 1], P[:, 2]
        mane = smoothstep(-0.12, -0.38, y) * smoothstep(-0.9, -0.82, y) * smoothstep(0.5, 0.7, z)
        ridge = smoothstep(0.3, 0.8, N[:, 2])
        L = 0.09 + 0.15 * mane + 0.03 * ridge * (1 - mane)
        W = 0.036 + 0.028 * mane
        tl = y > 0.62
        L, W = np.where(tl, 0.15, L), np.where(tl, 0.045, W)
        low = z < np.where(y > 0.2, 0.36, 0.4)
        hd = y < -0.86
        ck = hd & (y > -0.95) & (np.abs(P[:, 0]) > 0.055) & (z < 0.97)
        top = hd & (y > -0.93) & (z > 0.965) & (z < 1.02) & (np.abs(P[:, 0]) < 0.035)
        L = np.where(hd, np.where(ck, 0.1, np.where(top, 0.06, 0)), L)
        W = np.where(ck, 0.03, np.where(top, 0.02, W))
        return np.where(low & ~tl, 0, L), W

    def flow(P, N):
        d = backflow(0.45, 0.15)(P, N)
        tl = P[:, 1] > 0.6
        d[tl] = (0.1, 0.8, -0.65)
        d[(P[:, 2] < 0.62) & ~tl] = (0, 0.35, -1)
        return d
    fr = S.fur("wolf_fur", ob, s, mat("fur"), flow, region, rng, split=3, stations=4, lift=0.2)
    teeth = []
    for sx in (-1, 1):
        for y, l, zz, up in ((-0.235, 0.036, -0.066, -1), (-0.205, 0.016, -0.068, -1), (-0.18, 0.015, -0.068, -1), (-0.155, 0.017, -0.068, -1),
                             (-0.2, 0.03, -0.112, 1), (-0.175, 0.014, -0.1, 1), (-0.15, 0.014, -0.094, 1)):
            a = h + V(sx * (0.023 if abs(y) > 0.19 else 0.029), y, zz)
            teeth.append(([a, a + V(0, -0.004, up * l * 0.6), a + V(0, 0.003, up * l)], [0.0065, 0.005, 0.0007], BONE1, BONE1))
    return [ob, fr, S.spikes("claws", claws + teeth, mat("bone"), 6, 2),
            S.eyes("eyes", [(h + V(sx * 0.048, -0.098, 0.021), 0.0125, rgb("#ff9a10")) for sx in (-1, 1)], mat("glow"))]


def fangs(h, rows, scale=1.0):
    """rows: (x, y, z, length, direction) mirrored."""
    out = []
    for x, y, z, l, up in rows:
        for sx in (-1, 1):
            a = h + V(sx * x, y, z)
            out.append(([a, a + V(0, -l * 0.1, up * l * 0.6), a + V(0, l * 0.08, up * l)], [l * 0.2, l * 0.15, 0.0007], BONE1, BONE1))
    return out


def eye_mask(f, e, r0, r1):
    return smoothstep(r1, r0, np.linalg.norm(np.stack([np.abs(f[:, 0]) - e[0], f[:, 1] - e[1], f[:, 2] - e[2]], 1), axis=1))


def bear():
    rng = np.random.default_rng(8)
    back, side, pale = rgb("#2a211c"), rgb("#4d3c2f"), rgb("#8d7558")
    s, claws = Sdf(), []
    s.ell((0, -0.34, 0.93), (0.35, 0.5, 0.4), k=0.12, col=side)
    s.ell((0, -0.46, 1.22), (0.25, 0.34, 0.24), k=0.14, col=back)
    s.chain([(0, -0.1, 0.94), (0, 0.3, 0.92), (0, 0.6, 0.9)], [0.37, 0.35, 0.33], k=0.12, col=side)
    s.ell((0.14, 0.62, 0.82), (0.2, 0.3, 0.32), k=0.1, col=side, sym=True)
    s.chain([(0, -0.72, 1.1), (0, -0.98, 1.04), (0, -1.12, 1.0)], [0.3, 0.24, 0.19], k=0.1, col=side)
    h = V(0, -1.22, 0.96)
    s.ell(h, (0.165, 0.18, 0.15), k=0.06, col=side)
    s.ell(h + V(0.1, 0.0, -0.055), (0.07, 0.12, 0.085), k=0.06, col=side, sym=True)
    s.cone(h + V(0, -0.12, -0.02), h + V(0, -0.3, -0.05), 0.092, 0.066, k=0.05, col=pale)
    s.cone(h + V(0.035, -0.15, 0.085), h + V(0.11, -0.06, 0.085), 0.032, 0.034, k=0.03, col=back, sym=True)
    s.ell(h + V(0, -0.365, -0.022), (0.045, 0.03, 0.034), k=0.012, col=DARK)
    s.ell(h + V(0.018, -0.392, -0.024), 0.0105, k=0.006, mode="-", sym=True)
    s.ell(h + V(0.078, -0.158, 0.032), (0.028, 0.03, 0.022), k=0.015, mode="-", sym=True)
    s.box(h + V(0, -0.28, -0.137), (0.1, 0.15, 0.026), rot(x=10), k=0.01, mode="-")
    s.cone(h + V(0, -0.04, -0.115), h + V(0, -0.275, -0.2), 0.082, 0.044, k=0.03, col=pale)
    s.ell(h + V(0.135, 0.06, 0.13), (0.062, 0.03, 0.06), k=0.025, col=back, sym=True)
    s.ell(h + V(0.138, 0.032, 0.135), (0.036, 0.02, 0.036), k=0.01, sym=True, mode="-")
    for sx, fy, hy in ((1, -0.14, 0.08), (-1, 0.1, -0.12)):
        x = sx * 0.25
        s.ell((x * 0.95, -0.46, 0.84), (0.13, 0.2, 0.28), k=0.1, col=side)
        s.chain([(x, -0.46, 0.74), (x * 1.05, -0.44 + fy * 0.4, 0.5), (x, -0.5 + fy, 0.27), (x, -0.52 + fy, 0.13)], [0.165, 0.135, 0.108, 0.1], k=0.06, col=back)
        paw(s, claws, x, -0.58 + fy, 0.13, back, claw=1.75)
        s.chain([(x * 0.9, 0.58, 0.7), (x, 0.48 + hy * 0.5, 0.46), (x, 0.64 + hy, 0.27), (x, 0.62 + hy, 0.13)], [0.21, 0.155, 0.11, 0.1], k=0.06, col=back)
        paw(s, claws, x, 0.55 + hy, 0.122, back, claw=1.4)
    s.ell((0, 0.97, 0.98), (0.06, 0.07, 0.06), k=0.04, col=side)
    s.disp(lambda P: (fbm(P, 13, 3) - 0.5) * 0.02)

    def paint(P, N, C):
        n = fbm(P, 6, 3)
        f = P - h
        C = mix(C, back, smoothstep(1.0, 1.25, P[:, 2] + (n - 0.5) * 0.3) * (P[:, 1] > -1.0) * 0.6)
        C = mix(C, back, smoothstep(0.55, 0.2, P[:, 2]) * 0.6)
        mouth = (f[:, 1] < -0.12) & (f[:, 2] < -0.09) & (f[:, 2] > -0.185)
        C = mix(C, rgb("#45150f"), mouth * (np.abs(N[:, 2]) > 0.5))
        C = mix(C, DARK, eye_mask(f, (0.078, -0.15, 0.032), 0.026, 0.048))
        C = mix(C, DARK, smoothstep(-0.335, -0.35, f[:, 1]))
        return C * (0.75 + 0.5 * n)[:, None]
    ob = S.body("bear", s, mat("fur"), 0.02, 16000, paint, uv=2.6, along=lambda c: c[:, 2] > 0.6)

    def region(P, N):
        y, z = P[:, 1], P[:, 2]
        mane = smoothstep(0.0, -0.45, y) * smoothstep(0.55, 0.85, z)
        L, W = 0.17 + 0.17 * mane, 0.056 + 0.026 * mane
        leg = z < 0.55
        L, W = np.where(leg, 0.12, L), np.where(leg, 0.05, W)
        f = P - h
        hd = f[:, 1] < -0.02
        ck = hd & (f[:, 1] > -0.09) & (np.abs(f[:, 0]) > 0.1) & (f[:, 2] < 0.05)
        top = hd & (f[:, 1] > -0.1) & (f[:, 2] > 0.1)
        L = np.where(hd, np.where(ck, 0.14, np.where(top, 0.08, 0)), L)
        W = np.where(ck, 0.05, np.where(top, 0.035, W))
        return np.where(z < 0.22, 0, L), W

    def flow(P, N):
        d = backflow(0.5, 0.12)(P, N)
        d[P[:, 2] < 0.6] = (0, 0.3, -1)
        return d
    fr = S.fur("bf", ob, s, mat("fur"), flow, region, rng, split=3, stations=4, lift=0.17, uv=4, tip=1.75, root=0.55)
    t = fangs(h, ((0.042, -0.3, -0.1, 0.06, -1), (0.015, -0.325, -0.1, 0.022, -1), (0.052, -0.24, -0.1, 0.024, -1), (0.055, -0.2, -0.1, 0.024, -1),
                  (0.036, -0.275, -0.175, 0.052, 1), (0.046, -0.23, -0.16, 0.022, 1), (0.05, -0.19, -0.148, 0.022, 1)))
    return [ob, fr, S.spikes("claws", claws + t, mat("bone"), 6, 2),
            S.eyes("eyes", [(h + V(sx * 0.076, -0.15, 0.032), 0.019, rgb("#ff5a08")) for sx in (-1, 1)], mat("glow"))]


def boar():
    rng = np.random.default_rng(21)
    back, side, pale = rgb("#1f1916"), rgb("#4b3a2c"), rgb("#7c6148")
    s = Sdf()
    s.ell((0, -0.24, 0.62), (0.225, 0.36, 0.29), k=0.1, col=side)
    s.ell((0, -0.28, 0.83), (0.13, 0.3, 0.15), k=0.1, col=back)
    s.chain([(0, -0.05, 0.63), (0, 0.2, 0.61), (0, 0.45, 0.6)], [0.25, 0.215, 0.19], k=0.08, col=side)
    s.ell((0.09, 0.44, 0.55), (0.1, 0.17, 0.19), k=0.06, col=side, sym=True)
    s.chain([(0, -0.44, 0.66), (0, -0.62, 0.62), (0, -0.74, 0.58)], [0.23, 0.19, 0.145], k=0.07, col=side)
    h = V(0, -0.74, 0.57)
    s.cone(h, h + V(0, -0.33, -0.15), 0.125, 0.056, k=0.04, col=side)
    s.ell(h + V(0.085, 0.0, -0.07), (0.06, 0.12, 0.08), k=0.05, col=side, sym=True)
    s.cone(h + V(0.03, -0.1, 0.07), h + V(0.1, -0.0, 0.1), 0.026, 0.032, k=0.03, col=back, sym=True)
    s.cone(h + V(0, -0.03, -0.12), h + V(0, -0.275, -0.205), 0.08, 0.038, k=0.02, col=pale)
    s.ell(h + V(0, -0.375, -0.165), (0.062, 0.024, 0.052), rot(x=-18), k=0.02, col=rgb("#6b4236"))
    s.ell(h + V(0.023, -0.4, -0.168), (0.012, 0.014, 0.017), k=0.006, mode="-", sym=True)
    be = S.hit(s, h + V(0, -0.13, 0.015), (1, 0, 0.25)) - h
    s.ell(h + be, (0.02, 0.028, 0.02), k=0.012, mode="-", sym=True)
    s.ell(h + V(0.055, -0.25, -0.155), (0.035, 0.045, 0.026), k=0.03, col=pale, sym=True)
    s.cone(h + V(0.1, 0.03, 0.1), h + V(0.2, 0.05, 0.29), 0.066, 0.007, k=0.02, col=back, sym=True, squash=((0.2, 1, 0), 0.4))
    s.cone(h + V(0.115, -0.005, 0.125), h + V(0.19, 0.022, 0.26), 0.04, 0.003, k=0.008, sym=True, mode="-")
    for sx, fy, hy in ((1, -0.07, 0.05), (-1, 0.06, -0.07)):
        x = sx * 0.135
        s.ell((x, -0.3, 0.55), (0.08, 0.14, 0.2), k=0.07, col=side)
        s.chain([(x, -0.3, 0.45), (x, -0.27 + fy * 0.5, 0.3), (x, -0.3 + fy, 0.17), (x, -0.3 + fy, 0.07)], [0.095, 0.06, 0.04, 0.036], k=0.03, col=back)
        hoof(s, x, -0.32 + fy, 0.052, rgb("#6a5a45"))
        s.chain([(x, 0.43, 0.48), (x, 0.36 + hy * 0.5, 0.33), (x, 0.48 + hy, 0.2), (x, 0.45 + hy, 0.07)], [0.125, 0.07, 0.04, 0.035], k=0.03, col=back)
        hoof(s, x, 0.43 + hy, 0.05, rgb("#6a5a45"))
    s.chain([(0, 0.62, 0.66), (0.03, 0.72, 0.6), (0.05, 0.75, 0.47)], [0.026, 0.016, 0.012], k=0.02, col=back)
    s.disp(lambda P: (fbm(P, 20, 3) - 0.5) * 0.014)

    def paint(P, N, C):
        n = fbm(P, 8, 3)
        f = P - h
        C = mix(C, back, smoothstep(0.7, 0.9, P[:, 2] + (n - 0.5) * 0.2) * 0.8)
        C = mix(C, pale, smoothstep(-0.1, -0.22, f[:, 1]) * (P[:, 2] > 0.3) * 0.45)
        C = mix(C, DARK, eye_mask(f, be, 0.022, 0.045))
        C = mix(C, DARK, smoothstep(0.016, 0.006, np.abs(f[:, 2] + 0.118 - (f[:, 1] + 0.1) * 0.42)) * (f[:, 1] < -0.1) * 0.7)
        return C * (0.75 + 0.5 * n)[:, None]
    ob = S.body("boar", s, mat("fur"), 0.013, 14000, paint, uv=4, along=lambda c: c[:, 2] > 0.42)

    def region(P, N):
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        f = P - h
        crest = (x < 0.055) & (N[:, 2] > 0.4) & (y > -0.78) & (y < 0.35)
        mane = smoothstep(0.05, -0.35, y)
        L, W = 0.1 + 0.06 * mane, 0.034 + 0.01 * mane
        L, W = np.where(crest, 0.2 - 0.12 * smoothstep(-0.2, 0.35, y), L), np.where(crest, 0.036, W)
        L = np.where(z < 0.34, 0, L)
        hd = f[:, 1] < -0.05
        ck = hd & (f[:, 1] > -0.16) & (x > 0.08) & (f[:, 2] < 0)
        L = np.where(hd & ~(crest & (f[:, 1] > -0.12)), np.where(ck, 0.1, 0), L)
        L = np.where((x > 0.075) & (f[:, 1] > -0.1) & (f[:, 1] < 0.1) & (f[:, 2] > 0.05), 0, L)
        L = np.where(y > 0.66, np.where(z < 0.5, 0.1, 0), L)
        return L, np.where(y > 0.66, 0.02, W)

    def flow(P, N):
        d = backflow(0.5, 0.1)(P, N)
        d[P[:, 2] < 0.48] = (0, 0.4, -1)
        d[P[:, 1] > 0.66] = (0, 0, -1)
        return d
    crest_fur = S.fur("cr", ob, s, mat("fur"), flow, lambda P, N: (lambda L, W: (np.where((np.abs(P[:, 0]) < 0.055) & (N[:, 2] > 0.4), L, 0), W))(*region(P, N)),
                      rng, lift=0.95, spacing=0.22, tip=2.2, uv=6)
    fr = S.fur("bo", ob, s, mat("fur"), flow, region, rng, split=3, stations=4, lift=0.2, uv=6, tip=1.6, root=0.6)
    tusks = []
    for sx in (-1, 1):
        a = h + V(sx * 0.052, -0.25, -0.17)
        tusks.append(([a, a + V(sx * 0.055, -0.045, 0.02), a + V(sx * 0.085, -0.05, 0.09), a + V(sx * 0.07, -0.02, 0.165)], [0.018, 0.0165, 0.012, 0.001], BONE0, BONE1))
        a = h + V(sx * 0.055, -0.2, -0.125)
        tusks.append(([a, a + V(sx * 0.04, -0.02, 0.01), a + V(sx * 0.06, -0.015, 0.06)], [0.013, 0.011, 0.001], BONE0, BONE1))
    return [ob, crest_fur, fr, S.spikes("tusks", tusks, mat("bone"), 8, 4),
            S.eyes("eyes", [(h + be * V(sx, 1, 1) - V(sx * 0.007, 0, 0), 0.016, rgb("#f04408")) for sx in (-1, 1)], mat("glow"))]


def deer():
    rng = np.random.default_rng(33)
    back, side, pale = rgb("#3f291c"), rgb("#70492f"), rgb("#b39a78")
    dark = rgb("#2c1a12")
    s = Sdf()
    s.ell((0, -0.28, 0.98), (0.165, 0.28, 0.225), k=0.08, col=side)
    s.chain([(0, -0.15, 0.97), (0, 0.15, 0.96), (0, 0.42, 1.0)], [0.185, 0.165, 0.165], k=0.07, col=side)
    s.ell((0, -0.3, 1.14), (0.085, 0.22, 0.09), k=0.07, col=back)
    s.ell((0.085, 0.44, 0.93), (0.085, 0.17, 0.2), k=0.05, col=side, sym=True)
    s.chain([(0, -0.4, 1.08), (0, -0.54, 1.27), (0, -0.62, 1.46), (0, -0.66, 1.58)], [0.165, 0.125, 0.092, 0.072], k=0.05, col=side)
    h = V(0, -0.71, 1.62)
    s.ell(h, (0.066, 0.095, 0.07), k=0.03, col=side)
    s.ell(h + V(0.04, 0.0, -0.035), (0.03, 0.065, 0.038), k=0.03, col=side, sym=True)
    s.cone(h + V(0, -0.06, -0.012), h + V(0, -0.18, -0.06), 0.053, 0.036, k=0.03, col=side)
    s.cone(h + V(0, -0.05, -0.04), h + V(0, -0.168, -0.088), 0.038, 0.025, k=0.015, col=pale)
    s.ell(h + V(0, -0.21, -0.052), (0.029, 0.018, 0.023), k=0.01, col=DARK)
    s.ell(h + V(0.013, -0.226, -0.052), (0.006, 0.007, 0.005), k=0.003, mode="-", sym=True)
    s.cone(h + V(0.03, -0.07, 0.042), h + V(0.062, -0.0, 0.045), 0.012, 0.015, k=0.015, col=back, sym=True)
    s.ell(h + V(0.054, -0.048, 0.014), (0.018, 0.024, 0.017), k=0.01, mode="-", sym=True)
    s.chain([tuple(h + V(0.05, 0.05, 0.03)), tuple(h + V(0.125, 0.07, 0.065)), tuple(h + V(0.21, 0.07, 0.075))], [0.02, 0.042, 0.006], k=0.012, col=side, sym=True,
            squash=((0.15, 1, 0.1), 0.35))
    s.chain([tuple(h + V(0.07, 0.04, 0.04)), tuple(h + V(0.13, 0.05, 0.066)), tuple(h + V(0.19, 0.055, 0.073))], [0.008, 0.026, 0.003], k=0.006, sym=True, mode="-",
            squash=((0.15, 1, 0.1), 0.45))
    for sx, fy, hy in ((1, -0.05, 0.05), (-1, 0.04, -0.06)):
        x = sx * 0.095
        s.ell((x, -0.34, 0.9), (0.055, 0.1, 0.18), k=0.05, col=side)
        s.chain([(x, -0.35, 0.82), (x, -0.335 + fy * 0.5, 0.62), (x, -0.35 + fy, 0.4), (x, -0.35 + fy, 0.2), (x, -0.37 + fy, 0.075)], [0.078, 0.042, 0.034, 0.022, 0.027], k=0.02, col=side)
        hoof(s, x, -0.385 + fy, 0.042, rgb("#171210"))
        s.chain([(x, 0.43, 0.86), (x * 1.05, 0.36 + hy * 0.4, 0.68), (x, 0.55 + hy, 0.47), (x, 0.52 + hy, 0.24), (x, 0.5 + hy, 0.075)], [0.125, 0.072, 0.04, 0.027, 0.028], k=0.025, col=side)
        hoof(s, x, 0.485 + hy, 0.04, rgb("#171210"))
    s.chain([(0, 0.59, 1.08), (0, 0.68, 1.06), (0, 0.72, 0.98)], [0.03, 0.035, 0.01], k=0.02, col=pale)
    s.disp(lambda P: (fbm(P, 16, 3) - 0.5) * 0.006)

    def paint(P, N, C):
        n = fbm(P, 8, 3)
        f = P - h
        C = mix(C, back, smoothstep(1.06, 1.18, P[:, 2] + (n - 0.5) * 0.1) * (P[:, 2] < 1.3) * 0.9)
        C = mix(C, pale, smoothstep(-0.25, -0.8, N[:, 2]) * (P[:, 2] > 0.7) * (P[:, 2] < 1.2) * 0.9)
        C = mix(C, pale, smoothstep(-0.2, -0.75, N[:, 1] + 0.2 * np.abs(P[:, 0]) * 10) * (P[:, 1] < -0.35) * (P[:, 2] > 1.15) * (f[:, 1] > -0.04) * 0.7)
        C = mix(C, pale, smoothstep(0.52, 0.6, P[:, 1]) * (P[:, 2] > 0.82) * 0.8)
        C = mix(C, dark, smoothstep(0.66, 0.3, P[:, 2]) * 0.85)
        sp = smoothstep(0.71, 0.77, noise(P, 26, 9)) * (P[:, 1] > -0.2) * (P[:, 2] > 0.98) * (np.abs(N[:, 0]) > 0.3) * (P[:, 1] < 0.55)
        C = mix(C, pale, sp * 0.6)
        C = mix(C, back, smoothstep(0.03, 0.0, np.abs(f[:, 0])) * (f[:, 1] < 0.02) * (f[:, 2] > -0.07) * 0.8)
        C = mix(C, DARK, smoothstep(-0.185, -0.198, f[:, 1]))
        C = mix(C, DARK, eye_mask(f, (0.054, -0.048, 0.014), 0.02, 0.03))
        return C * (0.8 + 0.4 * n)[:, None]
    ob = S.body("deer", s, mat("fur"), 0.0105, 15000, paint, uv=4, along=lambda c: (c[:, 2] > 0.8) & (c[:, 2] < 1.2))

    def region(P, N):
        y, z = P[:, 1], P[:, 2]
        ruff = smoothstep(1.5, 1.36, z) * smoothstep(0.88, 1.02, z) * smoothstep(-0.3, -0.42, y)
        fr = smoothstep(0.3, -0.5, N[:, 1])
        L = 0.06 + 0.1 * ruff * (0.5 + 0.5 * fr)
        W = 0.026 + 0.018 * ruff
        bodym = (z > 0.78) & (z < 1.5)
        tail = (y > 0.6) & (z > 0.9)
        L = np.where(tail, 0.1, np.where(bodym, np.where((ruff > 0.2) | (y > 0.5) | (N[:, 2] > 0.75), L, 0), 0))
        return L, np.where(tail, 0.03, W)

    def flow(P, N):
        d = backflow(0.3)(P, N)
        d[(P[:, 1] < -0.4) & (P[:, 2] > 0.95)] = (0, 0.25, -1)
        d[P[:, 1] > 0.5] = (0, 0.4, -1)
        return d
    fr = S.fur("df", ob, s, mat("fur"), flow, region, rng, split=3, stations=4, lift=0.14, uv=6, tip=1.45, root=0.75)
    antl, c0, c1 = [], rgb("#3d2b1e"), rgb("#b79f7c")
    for sx in (-1, 1):
        b = h + V(sx * 0.034, 0.015, 0.06)
        beam = [b, b + V(sx * 0.09, 0.07, 0.12), b + V(sx * 0.21, 0.1, 0.3), b + V(sx * 0.24, 0.03, 0.49), b + V(sx * 0.18, -0.06, 0.66)]
        antl.append((beam, [0.021, 0.018, 0.016, 0.012, 0.002], c0, c1))
        for at, d, l in ((0.12, (0.15, -1, 0.35), 0.17), (0.32, (0.25, -1, 0.5), 0.15), (0.55, (0.5, -0.8, 0.8), 0.19), (0.74, (0.6, 0.35, 0.9), 0.18), (0.84, (-0.1, 0.4, 1), 0.12)):
            sp = S.spline(beam, 12)
            p = sp[int(at * (len(sp) - 1))]
            dd = nrm(V(d[0] * sx, d[1], d[2]))
            antl.append(([p, p + dd * l * 0.55, p + dd * l * 0.9 + V(0, 0, l * 0.3)], [0.0135, 0.0105, 0.001], lerp(c0, c1, at * 0.5), c1))
    return [ob, fr, S.spikes("antlers", antl, mat("bone"), 8, 5),
            S.eyes("eyes", [(h + V(sx * 0.05, -0.048, 0.014), 0.0175, rgb("#1a0d07")) for sx in (-1, 1)], mat("wet"))]


def rabbit():
    rng = np.random.default_rng(44)
    back, side, pale = rgb("#4c3b2b"), rgb("#7f6a50"), rgb("#c9b797")
    s = Sdf()
    s.ell((0, 0.09, 0.135), (0.088, 0.135, 0.12), k=0.05, col=side)
    s.ell((0, -0.06, 0.15), (0.066, 0.095, 0.085), k=0.05, col=side)
    s.ell((0.066, 0.1, 0.1), (0.04, 0.085, 0.08), k=0.02, col=side, sym=True)
    s.ell((0.068, 0.05, 0.017), (0.022, 0.07, 0.018), k=0.015, col=pale, sym=True)
    s.chain([(0, -0.1, 0.18), (0, -0.14, 0.225)], [0.055, 0.045], k=0.03, col=side)
    h = V(0, -0.175, 0.25)
    s.ell(h, (0.045, 0.062, 0.046), k=0.02, col=side)
    s.ell(h + V(0.018, -0.045, -0.014), (0.022, 0.03, 0.022), k=0.012, col=pale, sym=True)
    s.ell(h + V(0, -0.052, 0.0), (0.02, 0.032, 0.021), k=0.015, col=side)
    s.ell(h + V(0, -0.081, 0.0), (0.0075, 0.006, 0.005), k=0.004, col=rgb("#5d352c"))
    s.ell(h + V(0.04, -0.018, 0.01), (0.012, 0.014, 0.012), k=0.006, mode="-", sym=True)
    s.chain([tuple(h + V(0.018, 0.03, 0.035)), tuple(h + V(0.032, 0.06, 0.095)), tuple(h + V(0.042, 0.08, 0.155))], [0.013, 0.024, 0.005], k=0.008, col=side, sym=True,
            squash=((0.3, 1, -0.2), 0.4))
    s.chain([tuple(h + V(0.021, 0.018, 0.05)), tuple(h + V(0.035, 0.048, 0.095)), tuple(h + V(0.043, 0.07, 0.142))], [0.005, 0.015, 0.002], k=0.004, sym=True, mode="-",
            squash=((0.3, 1, -0.2), 0.6))
    for sx in (-1, 1):
        y = 0.012 * sx
        s.chain([(sx * 0.036, -0.1, 0.12), (sx * 0.036, -0.115 + y, 0.065), (sx * 0.034, -0.125 + y, 0.022)], [0.027, 0.018, 0.015], k=0.012, col=side)
        s.ell((sx * 0.034, -0.14 + y, 0.014), (0.016, 0.027, 0.014), k=0.01, col=pale)
    s.ell((0, 0.235, 0.14), 0.035, k=0.01, col=rgb("#e6dcc8"))
    s.disp(lambda P: (fbm(P, 60, 3) - 0.5) * 0.004)

    def paint(P, N, C):
        n = fbm(P, 30, 3)
        f = P - h
        C = mix(C, back, smoothstep(0.17, 0.25, P[:, 2] + (n - 0.5) * 0.08) * (P[:, 1] > -0.1) * (P[:, 1] < 0.2) * 0.85)
        C = mix(C, pale, smoothstep(0.0, -0.8, N[:, 2]) * 0.7)
        C = mix(C, back, smoothstep(0.1, 0.17, f[:, 2]) * 0.8)
        C = mix(C, back, smoothstep(0.02, 0.0, np.abs(f[:, 0])) * (f[:, 2] > 0.012) * (f[:, 1] < 0.02) * 0.6)
        inn = (f[:, 2] > 0.05) & (N[:, 1] < -0.3) & (P[:, 1] < -0.06)
        C = mix(C, rgb("#6d4b3c"), inn * 0.55)
        C = mix(C, pale, eye_mask(f, (0.04, -0.018, 0.01), 0.016, 0.024) * 0.8)
        C = mix(C, DARK, eye_mask(f, (0.04, -0.018, 0.01), 0.011, 0.015))
        return C * (0.8 + 0.4 * n)[:, None]
    ob = S.body("rabbit", s, mat("fur"), 0.0045, 9000, paint, uv=9, along=lambda c: (c[:, 2] > 0.06) & (c[:, 2] < 0.3))

    def region(P, N):
        f = P - h
        y, z = P[:, 1], P[:, 2]
        L, W = np.full(len(P), 0.042, np.float32), np.full(len(P), 0.0155, np.float32)
        chest = (y < -0.06) & (N[:, 1] < 0) & (z < 0.23)
        L = np.where(chest, 0.05, L)
        hd = (f[:, 1] < 0.03) & (f[:, 2] > -0.04)
        ck = hd & (np.abs(f[:, 0]) > 0.03) & (f[:, 2] < -0.005) & (f[:, 1] > -0.04)
        L = np.where(hd, np.where(ck | ((f[:, 2] > 0.02) & (f[:, 1] > -0.03)), 0.026, 0), L)
        return np.where((z < 0.045) | (f[:, 2] > 0.045), 0, L), np.where(y > 0.205, 0.014, W)

    def flow(P, N):
        d = backflow(0.4)(P, N)
        d[(P[:, 1] < -0.08)] = (0, 0.3, -1)
        t = P[:, 1] > 0.21
        d[t] = P[t] - V(0, 0.2, 0.1)
        return d
    fr = S.fur("rf", ob, s, mat("fur"), flow, region, rng, split=3, stations=4, lift=0.16, uv=14, tip=1.45, root=0.72)
    whisk = []
    for sx in (-1, 1):
        for i in range(3):
            a = h + V(sx * 0.03, -0.062, -0.012 + i * 0.005)
            whisk.append(([a, a + V(sx * 0.035, -0.004, 0.004 * i), a + V(sx * 0.065, 0.006, -0.006 + 0.006 * i)], [0.0007, 0.0006, 0.0003], pale, pale))
    return [ob, fr, S.spikes("whiskers", whisk, mat("bone"), 4, 2),
            S.eyes("eyes", [(h + V(sx * 0.0375, -0.018, 0.01), 0.0115, rgb("#120905")) for sx in (-1, 1)], mat("wet"))]


# ------------------------------------------------------------------ humanoid parts

def hand(s, c, axis, back, r, t, col, side=1, arc=(25, 215), n=4, claws=None, bone=False, claw=0.03):
    """Hand closed round a shaft: c centre, axis along it, back = towards the palm, r shaft radius, t finger radius."""
    a, f = nrm(V(*axis)), V(*back)
    f = nrm(f - a * float(f @ a))
    g = np.cross(a, f) * side
    c = V(*c)
    pt = lambda th, o, R: c + a * o + (f * math.cos(th) + g * math.sin(th)) * R  # noqa: E731
    R = r + t * 0.8
    palm = c + f * (R + t * 0.7)
    if not bone:
        s.ell(palm + g * t * 0.3, (t * 1.35, t * 2.4, t * (n * 0.95)), np.stack([f, g, a], 1), k=t, col=col)
    for i in range(n):
        o = (i - (n - 1) / 2) * t * 2.05
        ths = [math.radians(lerp(arc[0], arc[1], k / 3)) for k in range(4)]
        pts = [pt(th, o * (1 - 0.08 * k), R) for k, th in enumerate(ths)]
        if bone:
            s.cone(palm + f * t * 2.5 + a * o * 0.5, pts[0], t * 0.6, t * 0.75, k=t * 0.5, col=col)
        for k in range(3):
            s.cone(pts[k], pts[k + 1], t * (1.0 - 0.1 * k), t * (0.92 - 0.1 * k), k=t * 0.45, col=col)
        if claws is not None:
            d = nrm(pts[3] - pts[2])
            claws.append(([pts[3], pts[3] + d * claw * 0.5, pts[3] + d * claw - (pts[3] - c) * 0.25], [t * 0.62, t * 0.45, 0.0008], CLAW0, CLAW1))
    th = [math.radians(x) for x in (-25, -75, -130)]
    o = -(n - 1) / 2 * t * 1.3
    p = [pt(x, o * (1 - 0.15 * k), R * 1.05) for k, x in enumerate(th)]
    s.cone(p[0], p[1], t * 1.15, t, k=t * 0.6, col=col).cone(p[1], p[2], t, t * 0.8, k=t * 0.4, col=col)
    return palm + f * t * 1.5


def angle(P, c=(0, 0)):
    return np.arctan2(P[..., 0] - c[0], -(P[..., 1] - c[1]))


def band(s, base, n, o, w, t, lo, hi, col, k=0.006, sym=False):
    """Strap of width 2w, thickness t round the field `base`, on the plane n.P = o."""
    n = nrm(V(*n))

    def f(P):
        return np.maximum(np.abs(base.eval(P)) - t, np.abs(P @ n - o) - w) * 0.8
    s.fn(f, lo, hi, k=k, col=col, sym=sym)


def rag(z0, amp, freq=7, seed=0, c=(0, 0)):
    """Torn lower edge."""
    def f(P):
        a = angle(P, c)
        q = np.stack([np.cos(a) * 1.2, np.sin(a) * 1.2, P[..., 2] * 0], -1).astype(np.float32)
        return z0 + (noise(q, freq, seed) - 0.5) * 2 * amp + np.abs(np.sin(a * freq * 1.7)) * amp * 0.5 - P[..., 2]
    return f


def folds(n, amp, top, bot, seed=0, c=(0, 0)):
    """Vertical cloth folds growing from z=top down to z=bot."""
    def f(P):
        a = angle(P, c)
        return np.sin(a * n + noise(P, 5, seed) * 5) * amp * smoothstep(top, bot, P[..., 2])
    return f


def grime(P, C, z=0.35, seed=0, lo=0.65, col="#1c1510"):
    n = fbm(P, 7, 4, seed)
    C = C * (lo + (1.35 - lo) * n)[:, None]
    return mix(C, rgb(col), smoothstep(z, 0, P[:, 2] + (n - 0.5) * 0.2) * 0.6)


def blade(name, pts, widths, thick, normal, col0, col1, m):
    """Flat double-tapered blade along pts; normal = flat side."""
    sp = S.spline([list(p) + [w] for p, w in zip(pts, widths)], 6)
    p, w = sp[:, :3], sp[:, 3]
    t = nrm(np.gradient(p, axis=0))
    nn = nrm(V(*normal))
    Vt, Fc, Ct = [], [], []
    for i in range(len(p)):
        sd = nrm(np.cross(t[i], nn))
        th = thick * min(1, w[i] / max(widths) * 1.5)
        Vt += [p[i] - sd * w[i], p[i] + nn * th, p[i] + sd * w[i], p[i] - nn * th]
        e = lerp(np.array(col0), np.array(col1), 0.35 + 0.3 * math.sin(i * 2.1))
        Ct += [col1, e, col1, e]
        if i:
            for k in range(4):
                a, b = (i - 1) * 4 + k, (i - 1) * 4 + (k + 1) % 4
                Fc.append((a, b, b + 4, a + 4))
    Vt = np.array(Vt, np.float32)
    Fc += [(3, 2, 1, 0), tuple(len(Vt) - 4 + k for k in range(4))]
    return S.to_object(name, Vt, np.array(Fc), m, np.array(Ct, np.float32), np.stack([Vt[:, 0] + Vt[:, 1], Vt[:, 2]], 1) * 4, smooth=False)


# ------------------------------------------------------------------ humanoids

def ember_staff(grip, ax):
    """A crooked branch whose curled tips hold a glowing ember; a cloth wrap and two feather-like rags below it."""
    q = lambda t, x=0.0, y=0.0: grip + ax * t + V(x, y, 0)  # noqa: E731
    st, w0, w1 = Sdf(), rgb("#3b2817"), rgb("#6a4c2c")
    st.chain([tuple(q(-0.6)), tuple(q(-0.4, 0.01)), tuple(q(-0.15, -0.005)), tuple(q(0)), tuple(q(0.2, -0.008)), tuple(q(0.42, 0.012)), tuple(q(0.55))], [0.011, 0.015, 0.0145, 0.0135, 0.016, 0.018, 0.027], k=0.012, col=w0)
    for a0 in (0.5, 2.6, 4.7):
        pts = [q(0.54)]
        for t, r in ((0.6, 0.05), (0.67, 0.066), (0.74, 0.05), (0.79, 0.016)):
            a = a0 + (t - 0.54) * 3
            pts.append(q(t, math.cos(a) * r, math.sin(a) * r))
        st.chain([tuple(p) for p in pts], [0.018, 0.0135, 0.011, 0.008, 0.003], k=0.01, col=w1)
    st.cone(tuple(q(0.36, 0.01)), tuple(q(0.43, 0.075)), 0.009, 0.004, k=0.01, col=w1)
    st.disp(lambda P: np.sin(P @ ax * 46 + noise(P, 30, 2) * 9) * 0.0018 + (fbm(P, 40, 3) - 0.5) * 0.004)
    wr = Sdf()
    for i in range(6):
        wr.ell(q(0.44 + i * 0.015, 0.01), (0.027, 0.027, 0.009), rot(x=19 + 12 * (i % 2)), k=0.003, col=rgb("#7a2c1a"))
    for x, y, l in ((0.034, -0.012, 0.17), (-0.016, -0.03, 0.13)):
        a = q(0.44, x, y)
        wr.chain([tuple(a), tuple(a + V(x * 0.4, -0.012, -l * 0.5)), tuple(a + V(x * 0.2, 0.004, -l))], [0.011, 0.013, 0.006], k=0.004, squash=((0.3, 1, 0), 0.4), col=rgb("#7a2c1a"))
    return [S.body("staff", st, mat("wood"), 0.0055, 7000, lambda P, N, c: grime(P, c, 0.1, 2, 0.6), uv=4), S.body("rags", wr, mat("cloth"), 0.0045, 2500, None, uv=6),
            S.eyes("ember", [(q(0.665), 0.043, rgb("#ff7a18")), (q(0.655, 0.02, -0.03), 0.02, rgb("#ffc060"))], mat("glow"), 12)]


def goblin(mage=False):
    """Woodland scavenger: crouched, leaf mantle, twig crown, bone sickle. The mage: autumn leaves and an ember staff."""
    rng = np.random.default_rng(61)
    skin, dk, pale = rgb("#4b4f34"), rgb("#24281a"), rgb("#7d7650")
    s, claws, ext = Sdf(), [], []
    s.ell((0, 0.03, 0.52), (0.125, 0.1, 0.1), k=0.05, col=skin)
    s.chain([(0, 0.03, 0.54), (0, 0.0, 0.66), (0, -0.03, 0.78)], [0.105, 0.108, 0.125], k=0.05, col=skin)
    s.ell((0.07, -0.085, 0.8), (0.07, 0.05, 0.055), k=0.03, col=skin, sym=True)
    s.ell((0, -0.075, 0.62), (0.095, 0.065, 0.09), k=0.04, col=pale)
    s.ell((0.14, -0.02, 0.86), (0.066, 0.07, 0.066), k=0.04, col=skin, sym=True)
    s.chain([(0, -0.02, 0.86), (0, -0.1, 0.95)], [0.07, 0.06], k=0.04, col=skin)
    h = V(0, -0.17, 1.03)
    s.ell(h + V(0, 0.02, 0.025), (0.118, 0.125, 0.108), k=0.04, col=skin)
    s.ell(h + V(0.062, -0.07, -0.03), (0.046, 0.04, 0.036), k=0.025, col=skin, sym=True)
    s.cone(h + V(0.012, -0.112, 0.03), h + V(0.088, -0.075, 0.062), 0.021, 0.02, k=0.022, col=dk, sym=True)
    s.chain([tuple(h + V(0, -0.1, 0.02)), tuple(h + V(0, -0.168, -0.018)), tuple(h + V(0.004, -0.2, -0.066))], [0.023, 0.028, 0.019], k=0.02, col=pale)
    s.ell(h + V(0.023, -0.15, -0.036), (0.018, 0.02, 0.015), k=0.012, col=pale, sym=True)
    s.ell(h + V(0.013, -0.163, -0.053), (0.008, 0.01, 0.008), k=0.004, mode="-", sym=True)
    s.ell(h + V(0.047, -0.112, 0.014), (0.026, 0.025, 0.017), rot(y=14), k=0.012, mode="-", sym=True)
    s.cone(h + V(0.018, -0.118, 0.024), h + V(0.08, -0.088, 0.044), 0.0125, 0.013, k=0.01, col=dk, sym=True)
    s.cone(h + V(0.024, -0.112, -0.006), h + V(0.074, -0.09, 0.0), 0.0085, 0.009, k=0.01, col=skin, sym=True)
    s.ell(h + V(0, -0.07, -0.088), (0.082, 0.072, 0.04), k=0.03, col=skin)
    s.ell(h + V(0, -0.108, -0.112), (0.04, 0.032, 0.026), k=0.02, col=skin)
    s.ell(h + V(0, -0.135, -0.072), (0.066, 0.05, 0.012), k=0.008, mode="-")
    for pts, r, kw in (([(0.1, 0.02, 0.02), (0.19, 0.05, 0.05), (0.3, 0.09, 0.1)], [0.034, 0.046, 0.004], dict(col=skin, k=0.025)),
                       ([(0.112, -0.01, 0.022), (0.19, 0.025, 0.05), (0.275, 0.07, 0.088)], [0.014, 0.028, 0.003], dict(mode="-", k=0.01))):
        s.chain([tuple(h + V(*p)) for p in pts], r, sym=True, squash=((0.25, 1, -0.2), 0.36), **kw)
    # Arms: right one raised with the sickle, left reaching forward.
    for sx, el, wr, ax, bk in ((-1, (-0.27, 0.05, 0.7), (-0.3, -0.16, 0.66), (0.15, -0.35, 1), (0.05, 1, 0.2)),
                               (1, (0.3, 0.0, 0.69), (0.31, -0.22, 0.61), (0.9, 0.1, 0.35), (0.1, 0.9, 0.55))):
        s.chain([(sx * 0.15, -0.02, 0.85), (sx * 0.21, 0.02, 0.78), el], [0.058, 0.05, 0.036], k=0.025, col=skin)
        s.chain([el, tuple(lerp(V(*el), V(*wr), 0.4)), wr], [0.038, 0.045, 0.028], k=0.02, col=skin)
        c = V(*wr) + nrm(V(*wr) - V(*el)) * 0.062
        if sx < 0:
            hand(s, c, ax, bk, 0.014, 0.0145, skin, side=-1, claws=claws, claw=0.022)
            grip = c
        else:
            hand(s, c, ax, bk, 0.035, 0.0145, skin, side=-1, arc=(15, 125), claws=claws, claw=0.042)
    for sx, kn, an in ((1, (0.2, -0.14, 0.31), (0.17, -0.0, 0.085)), (-1, (-0.2, -0.06, 0.3), (-0.185, 0.1, 0.085))):
        s.chain([(sx * 0.085, 0.03, 0.5), (sx * 0.15, -0.04 if sx > 0 else 0, 0.42), kn], [0.088, 0.078, 0.046], k=0.03, col=skin)
        s.chain([kn, tuple(lerp(V(*kn), V(*an), 0.45) + V(0, 0.015, 0)), an], [0.046, 0.05, 0.029], k=0.02, col=skin)
        f = V(an[0], an[1], 0)
        s.cone(f + V(0, 0.015, 0.045), f + V(sx * 0.012, -0.09, 0.034), 0.036, 0.034, k=0.03, col=skin)
        for o in (-1, 0, 1):
            a, b = f + V(sx * 0.012 + o * 0.028, -0.095, 0.03), f + V(sx * 0.014 + o * 0.043, -0.155 + abs(o) * 0.012, 0.019)
            s.cone(a, b, 0.021, 0.0165, k=0.01, col=skin)
            claws.append(([b, b + V(o * 0.006, -0.02, 0.002), b + V(o * 0.01, -0.037, -0.013)], [0.011, 0.008, 0.001], CLAW0, CLAW1))
    s.disp(lambda P: (fbm(P, 30, 3) - 0.5) * 0.006)

    def paint(P, N, C):
        n = fbm(P, 11, 4)
        f = P - h
        C = mix(C, dk, smoothstep(0.1, 0.9, N[:, 1] * 0.6 + N[:, 2] * 0.5) * 0.45)
        C = mix(C, pale, smoothstep(0.12, 0.3, np.abs(f[:, 0])) * (f[:, 2] > -0.05) * (P[:, 2] > 0.98) * 0.4)
        C = mix(C, rgb("#7a4436"), (np.abs(f[:, 0]) < 0.06) * smoothstep(-0.15, -0.185, f[:, 1]) * 0.5)
        C = mix(C, rgb("#2a0f0c"), eye_mask(f, (0, -0.12, -0.072), 0.05, 0.06) * smoothstep(0.013, 0.007, np.abs(f[:, 2] + 0.072)))
        C = mix(C, DARK, eye_mask(f, (0.047, -0.1, 0.014), 0.024, 0.04) * 0.9)
        C = mix(C, dk, smoothstep(0.62, 0.72, noise(P, 34, 4)) * 0.45)
        C = mix(C, rgb("#2a1f14"), smoothstep(0.5, 0.72, fbm(P, 6, 4, 12)) * 0.6)
        C = mix(C, rgb("#2a1f14"), smoothstep(0.3, 0.02, P[:, 2] + (n - 0.5) * 0.2) * 0.7)
        return C * (0.55 + 0.75 * n)[:, None]
    ob = S.body("gob", s, mat("skin"), 0.0085, 18000, paint, uv=4)
    ext.append(ob)
    for sx in (-1, 1):
        for x, l in ((0.05, 0.032), (0.03, 0.017), (0.013, 0.02)):
            a = h + V(sx * x, -0.128 + x * 0.35, -0.083)
            claws.append(([a, a + V(0, -0.004, l * 0.6), a + V(0, 0.002, l)], [0.006, 0.005, 0.0007], BONE0, BONE1))
    # Tunic, belt, pouches, wraps.
    body_s = Sdf()
    body_s.chain([(0, 0.03, 0.42), (0, 0.03, 0.54), (0, 0.0, 0.67), (0, -0.03, 0.8)], [0.155, 0.135, 0.128, 0.138], k=0.05)
    body_s.ell((0, -0.07, 0.62), (0.11, 0.085, 0.1), k=0.04)
    le = Sdf()
    le.ops += body_s.ops
    le.cone((-0.12, -0.03, 0.86), (0.14, 0.0, 0.84), 0.07, 0.03, k=0.03)
    le.ops = [(m, f, a, b, k, rgb("#4a3320")) for m, f, a, b, k, _ in le.ops]
    le.disp(folds(9, 0.008, 0.62, 0.35, 3))
    le.clip(rag(0.37, 0.07, 5, 2))
    le.clip(lambda P: P[..., 2] - 0.8 + P[..., 0] * 0.55)
    belt = Sdf()
    band(belt, body_s, (0.06, 0.1, 1), 0.53, 0.02, 0.02, (-0.25, -0.25, 0.4), (0.25, 0.3, 0.64), rgb("#23170f"))
    band(belt, body_s, (0.75, 0.1, 0.8), 0.53, 0.014, 0.016, (-0.25, -0.25, 0.5), (0.3, 0.25, 0.95), rgb("#2b1c12"))
    belt.ell((0.15, -0.07, 0.46), (0.05, 0.045, 0.06), k=0.01, col=rgb("#5a3d24"))
    belt.ell((-0.14, -0.06, 0.47), (0.036, 0.032, 0.045), k=0.01, col=rgb("#463020"))
    for a, b in (((0.3, 0.0 - 0.08, 0.66), (0.307, -0.19, 0.622)), ((-0.278, -0.03, 0.688), (-0.295, -0.13, 0.666))):
        for i in range(5):
            q = lerp(V(*a), V(*b), i / 4)
            belt.ell(q, (0.047 - i * 0.002, 0.016, 0.047 - i * 0.002), rot(x=-14 + 9 * (i % 2)), k=0.004, col=rgb("#6e5f48"))
    for sx, kn, an in ((1, (0.2, -0.14, 0.31), (0.17, 0.0, 0.085)), (-1, (-0.2, -0.06, 0.3), (-0.185, 0.1, 0.085))):
        for i in range(6):
            q = lerp(V(*kn), V(*an), 0.45 + i * 0.1) + V(0, 0.008, 0)
            belt.ell(q, (0.053 - i * 0.003, 0.053 - i * 0.003, 0.015), rot(x=35 + 8 * (i % 2)), k=0.004, col=rgb("#6e5f48"))
    gr = lambda P, N, C: grime(P, C)  # noqa: E731
    ext += [S.body("le", le, mat("leather"), 0.0085, 5000, gr, uv=4), S.body("be", belt, mat("leather"), 0.0075, 9000, gr, uv=5)]
    # Mantle of leaves on a hidden hide.
    m = Sdf()
    hide = rgb("#2a2a18")
    m.ell((0, 0.02, 0.87), (0.2, 0.13, 0.085), k=0.05, col=hide)
    m.ell((0.14, 0.0, 0.85), (0.095, 0.1, 0.08), k=0.04, col=hide, sym=True)
    m.chain([(0, 0.08, 0.88), (0, 0.15, 0.72), (0, 0.2, 0.54)], [0.11, 0.085, 0.055], k=0.05, col=hide)
    m.ell((0, -0.14, 0.93), (0.1, 0.1, 0.09), k=0.03, mode="-")
    mo = S.body("ma", m, mat("leather"), 0.012, 3000, None, uv=4)
    pal = [rgb(c) for c in ("#4d5a26", "#3a4a20", "#6b6a2c", "#7a5524", "#5d3b1c", "#2f3d1e", "#8a6a2e")]
    if mage:
        pal = [rgb(c) for c in ("#7c2a16", "#96421a", "#5a1e14", "#a8641e", "#4a2a18", "#6c3418", "#3c3a1e")]
    lv = S.fur("lv", mo, m, mat("leaf"), lambda P, N: np.stack([P[:, 0] * 2.2, np.where(P[:, 1] > 0.04, 0.5, -0.5), P[:, 2] * 0 - 0.8], 1),
               lambda P, N: (np.where((P[:, 2] > 0.5), 0.105, 0.0), 0.05 + 0 * P[:, 0]), rng, spacing=0.5, lift=0.3, tip=1.2, root=0.7, curl=0.45, thick=0.1, uv=5, pal=pal)
    ext += [mo, lv]
    # Twig crown on a leather band.
    hd = Sdf().ell(h + V(0, 0.02, 0.025), (0.118, 0.125, 0.108), k=0.02)
    cb = Sdf()
    band(cb, hd, (0, 0.28, 1), float((h + V(0, 0.02, 0.085)) @ nrm(V(0, 0.28, 1))), 0.014, 0.011, h - 0.2, h + 0.2, rgb("#33200f"))
    ext.append(S.body("cb", cb, mat("leather"), 0.006, 2500, None, uv=6))
    tw = []
    for i, a in enumerate((-105, -70, -38, 36, 66, 100)):
        r = math.radians(a)
        b = h + V(math.sin(r) * 0.105, 0.02 - math.cos(r) * 0.108, 0.085)
        l = (0.17, 0.25, 0.15, 0.13, 0.27, 0.16)[i]
        o = V(math.sin(r) * 0.45, -math.cos(r) * 0.15 + 0.25, 1)
        pts = [b - V(0, 0, 0.03), b + o * l * 0.5 + V(0, 0, 0), b + o * l + V(math.sin(r) * -0.05, 0.03, 0)]
        tw.append((pts, [0.01, 0.008, 0.001], rgb("#33251a"), rgb("#6a5238")))
        sp = S.spline(pts, 6)
        tw.append(([sp[6], sp[6] + o * l * 0.2 + V(math.sin(r) * 0.07, 0, 0)], [0.006, 0.001], rgb("#33251a"), rgb("#6a5238")))
    ax = nrm(V(0.15, -0.35, 1))
    if mage:
        ext += [S.spikes("tw", tw, mat("wood"), 7, 4)] + ember_staff(grip, ax)
    else:
        # Sickle: branch handle, jagged bone blade.
        a, b = grip - ax * 0.12, grip + ax * 0.26
        tw.append(([a, grip, b], [0.013, 0.014, 0.016], rgb("#3b2817"), rgb("#4e3722")))
        ext.append(S.spikes("tw", tw, mat("wood"), 7, 4))
        fw = nrm(V(0.05, -1, -0.3))
        ext.append(blade("sick", [b - ax * 0.05 + fw * 0.005, b + fw * 0.07 + ax * 0.035, b + fw * 0.17 + ax * 0.03, b + fw * 0.25 - ax * 0.06], [0.034, 0.033, 0.026, 0.002], 0.009,
                         np.cross(ax, fw), rgb("#8a7a5a"), rgb("#d4c7a6"), mat("bone")))
        wr = Sdf()
        for i in range(5):
            wr.ell(b - ax * (0.055 - i * 0.017), (0.024, 0.024, 0.009), rot(x=19 + 12 * (i % 2)), k=0.003, col=rgb("#7c6a4c"))
        ext.append(S.body("wr", wr, mat("cloth"), 0.0045, 1500, None, uv=6))
    ext += [S.spikes("cl", claws, mat("bone"), 6, 2),
            S.eyes("ey", [(h + V(sx * 0.045, -0.097, 0.013), 0.0165, rgb("#ffa808")) for sx in (-1, 1)], mat("glow")),
            S.eyes("pu", [(h + V(sx * 0.047, -0.1125, 0.0125), 0.0042, DARK) for sx in (-1, 1)], mat("wet"))]
    return ext


def skeleton():
    """Risen forester: root-bound bones, mossy shoulders, torn hood, rusted blade and broken shield."""
    rng = np.random.default_rng(71)
    b0 = rgb("#a58f68")
    moss = rgb("#4a5524")
    s, teeth, ext = Sdf(), [], []
    z0 = 0.98
    # Spine, slightly bent.
    sp = S.spline([(0, 0.05, z0), (0, 0.02, 1.12), (0, 0.06, 1.3), (0, 0.05, 1.45), (0, -0.01, 1.56)], 5)
    for i, p in enumerate(sp):
        r = 0.026 - 0.007 * i / len(sp)
        s.ell(p, (r * 1.15, r, r * 0.62), k=0.006, col=b0)
        s.cone(p, p + V(0, 0.05, -0.015), 0.009, 0.005, k=0.01, col=b0)
        s.cone(p, p + V(0.036, 0.015, 0), 0.008, 0.005, k=0.01, col=b0, sym=True)
        s.cone(p, sp[min(i + 1, len(sp) - 1)], 0.013, k=0.004, col=b0)
    # Pelvis.
    s.chain([(0.02, 0.06, z0 + 0.01), (0.085, 0.05, z0 + 0.06), (0.13, 0.0, z0 + 0.045)], [0.024, 0.024, 0.016], k=0.015, col=b0, sym=True)
    s.ell((0.075, 0.035, z0 + 0.01), (0.05, 0.022, 0.06), rot(y=-22, z=-25), k=0.02, col=b0, sym=True)
    s.chain([(0.09, 0.01, z0 - 0.05), (0.05, -0.04, z0 - 0.06), (0, -0.05, z0 - 0.05)], [0.023, 0.015, 0.014], k=0.015, col=b0, sym=True)
    # Ribs, sternum, shoulders.
    for i in range(7):
        z = 1.46 - i * 0.047
        w = (0.095, 0.125, 0.142, 0.148, 0.146, 0.135, 0.115)[i]
        y0 = 0.055
        fr = [(0.022, y0, z), (w * 0.75, y0 + 0.028, z - 0.01), (w, -0.015, z - 0.045), (w * 0.72, -0.085, z - 0.078)]
        if i < 5:
            fr.append((0.016, -0.104 + i * 0.002, z - 0.07 + i * 0.006))
        if i == 3:
            s.chain(fr, [0.011, 0.0115, 0.0105, 0.009, 0.008][:len(fr)], n=4, k=0.006, col=b0)
            s.chain([(-x, y, zz) for x, y, zz in fr[:3]], [0.011, 0.011, 0.006], n=4, k=0.006, col=b0)  # a broken rib
        else:
            s.chain(fr, [0.011, 0.0115, 0.0105, 0.009, 0.008][:len(fr)], n=4, k=0.006, col=b0, sym=True)
    s.chain([(0, -0.098, 1.42), (0, -0.112, 1.33), (0, -0.108, 1.23)], [0.018, 0.015, 0.009], k=0.01, col=b0)
    s.chain([(0.01, -0.095, 1.43), (0.09, -0.07, 1.465), (0.175, 0.005, 1.46)], [0.012, 0.01, 0.014], k=0.01, col=b0, sym=True)
    s.ell((0.1, 0.085, 1.37), (0.05, 0.011, 0.075), rot(z=18, y=8), k=0.012, col=b0, sym=True)

    def bone_(a, b, r, e0=1.9, e1=1.8):
        a, b = V(*a), V(*b)
        d = nrm(b - a)
        sd = nrm(np.cross(d, V(0, 1, 0.01)))
        s.chain([tuple(a), tuple(lerp(a, b, 0.5) + V(0, 0.006, 0)), tuple(b)], [r * 1.15, r * 0.88, r * 1.1], n=3, k=0.008, col=b0)
        for c, e in ((a, e0), (b, e1)):
            for q in (-1, 1):
                s.ell(c + sd * q * r * 0.85, r * e * 0.72, k=r * 0.8, col=b0)

    def pair(a, b, r):
        a, b = V(*a), V(*b)
        sd = nrm(np.cross(b - a, V(0, 1, 0.2))) * r * 1.5
        s.chain([tuple(a - sd), tuple(lerp(a, b, 0.5) - sd * 1.7), tuple(b - sd)], [r * 1.2, r * 0.85, r], n=3, k=0.006, col=b0)
        s.chain([tuple(a + sd), tuple(lerp(a, b, 0.5) + sd * 1.7), tuple(b + sd)], [r, r * 0.8, r * 1.2], n=3, k=0.006, col=b0)
    # Arms.
    shr, elr, wrr = (-0.195, 0.01, 1.43), (-0.3, 0.07, 1.17), (-0.31, -0.15, 1.04)
    shl, ell, wrl = (0.195, 0.01, 1.43), (0.29, 0.02, 1.16), (0.22, -0.21, 1.15)
    for a, b, c in ((shr, elr, wrr), (shl, ell, wrl)):
        bone_(a, b, 0.018)
        pair(b, c, 0.0115)
    gax = nrm(V(-0.1, -0.75, 0.35))
    grip = V(*wrr) + V(-0.003, -0.07, -0.035)
    hand(s, grip, gax, (0.1, 0.35, 0.9), 0.014, 0.0115, b0, side=1, bone=True)
    gl = V(*wrl) + V(-0.03, -0.055, 0.0)
    hand(s, gl, (0.1, 0.1, 1), (0.4, 1, 0), 0.015, 0.0115, b0, side=-1, bone=True)
    # Legs.
    for sx, kn, an in ((1, (0.13, -0.09, 0.53), (0.14, -0.06, 0.1)), (-1, (-0.14, 0.01, 0.53), (-0.17, 0.12, 0.1))):
        bone_((sx * 0.115, 0.02, z0 - 0.03), kn, 0.023)
        s.ell(V(*kn) + V(0, -0.033, 0), (0.023, 0.014, 0.025), k=0.008, col=b0)
        pair(V(*kn) - V(0, 0, 0.035), an, 0.0145)
        f = V(an[0], an[1], 0)
        s.cone(f + V(0, 0.05, 0.028), f + V(0, -0.01, 0.07), 0.026, 0.022, k=0.015, col=b0)
        for i in range(4):
            o = (i - 1.5) * 0.02
            s.cone(f + V(o * 0.5, -0.02, 0.06), f + V(o * 1.2 + sx * 0.005, -0.105, 0.022), 0.012, 0.0095, k=0.005, col=b0)
            s.cone(f + V(o * 1.2 + sx * 0.005, -0.112, 0.021), f + V(o * 1.4 + sx * 0.007, -0.155, 0.012), 0.0095, 0.007, k=0.002, col=b0)
    s.disp(lambda P: (fbm(P, 45, 3) - 0.5) * 0.005)

    def bonepaint(P, N, C):
        n = fbm(P, 14, 4)
        C = mix(C, rgb("#4a3820"), smoothstep(0.5, 0.75, fbm(P, 22, 3, 5)) * 0.75)
        C = mix(C, moss, smoothstep(0.1, 0.7, N[:, 2]) * smoothstep(0.48, 0.62, fbm(P, 9, 3, 8)) * 0.85)
        return grime(P, C, 0.4, lo=0.6)
    ext.append(S.body("bones", s, mat("bone"), 0.0065, 34000, bonepaint, uv=4, ao=0.75))
    # Skull, own finer field.
    h = V(0, -0.07, 1.68)
    k = Sdf()
    k.ell(h + V(0, 0.03, 0.035), (0.078, 0.098, 0.082), k=0.02, col=b0)
    k.ell(h + V(0, -0.045, -0.02), (0.056, 0.045, 0.05), k=0.03, col=b0)
    k.cone(h + V(0.015, -0.074, 0.025), h + V(0.062, -0.045, 0.03), 0.013, 0.012, k=0.014, col=b0, sym=True)
    k.cone(h + V(0.045, -0.06, -0.018), h + V(0.07, 0.01, -0.01), 0.013, 0.008, k=0.012, col=b0, sym=True)
    k.ell(h + V(0, -0.062, -0.055), (0.036, 0.03, 0.025), k=0.02, col=b0)
    k.ell(h + V(0.031, -0.085, 0.001), (0.0215, 0.034, 0.02), rot(y=12), k=0.006, mode="-", sym=True)
    k.cone(h + V(0.004, -0.1, -0.035), h + V(0.001, -0.095, -0.015), 0.011, 0.005, k=0.004, mode="-", sym=True)
    k.ell(h + V(0.066, -0.01, -0.03), (0.018, 0.03, 0.022), k=0.012, mode="-", sym=True)
    j = V(0, 0.004, -0.018)
    k.chain([tuple(h + V(0.058, 0.012, -0.03)), tuple(h + j + V(0.055, 0.0, -0.065)), tuple(h + j + V(0.032, -0.066, -0.088)), tuple(h + j + V(0, -0.085, -0.088))], [0.01, 0.014, 0.013, 0.015], k=0.008, col=b0, sym=True)
    k.disp(lambda P: (fbm(P, 60, 3) - 0.5) * 0.004)
    ext.append(S.body("skull", k, mat("bone"), 0.0042, 14000, lambda P, N, C: mix(bonepaint(P, N, C), DARK, eye_mask(P - h, (0.031, -0.07, 0.001), 0.015, 0.025) * 0.9), uv=5, ao=0.8))
    for sx in (-1, 1):
        for i in range(5):
            a = 0.16 + i * 0.3
            x, y = math.sin(a) * 0.034, -0.058 - math.cos(a) * 0.033
            if not (sx > 0 and i == 1):
                p = h + V(sx * x, y, -0.066)
                teeth.append(([p, p + V(0, -0.001, -0.02)], [0.0058, 0.0045], BONE1, BONE0))
            p = h + j + V(sx * x, y - 0.002, -0.078)
            teeth.append(([p, p + V(0, 0, 0.02)], [0.0054, 0.0042], BONE1, BONE0))
    ext.append(S.spikes("teeth", teeth, mat("bone"), 6, 1))
    ext.append(S.eyes("ey", [(h + V(sx * 0.03, -0.062, 0.001), 0.009, rgb("#5cff20")) for sx in (-1, 1)], mat("glow")))
    # Torn hood and shawl (hollow), skirt rags, belt.
    cl = Sdf()
    cc, cd = rgb("#3b3d2a"), rgb("#2c2a20")
    cl.ell(h + V(0, 0.045, 0.045), (0.118, 0.128, 0.118), k=0.04, col=cc)
    cl.cone(h + V(0, 0.1, 0.08), h + V(0.01, 0.21, 0.07), 0.07, 0.012, k=0.05, col=cc)
    cl.chain([tuple(h + V(0, 0.06, -0.06)), (0, 0.03, 1.5), (0, 0.02, 1.42)], [0.11, 0.135, 0.17], k=0.05, col=cc)
    cl.ell((0.155, 0.015, 1.41), (0.085, 0.1, 0.09), k=0.06, col=cc, sym=True)
    cl.ell(h + V(0, 0.02, 0.025), (0.1, 0.12, 0.1), k=0.02, mode="-")
    cl.cone(h + V(0, -0.2, -0.005), h + V(0, 0.0, 0.0), 0.095, 0.095, k=0.02, mode="-")
    cl.chain([tuple(h + V(0, 0.02, -0.06)), (0, 0.0, 1.5), (0, 0.01, 1.38), (0, 0.01, 1.1)], [0.085, 0.11, 0.148, 0.17], k=0.04, mode="-")
    cl.ell((0.15, 0.01, 1.385), (0.07, 0.085, 0.085), k=0.04, mode="-", sym=True)
    cl.disp(folds(8, 0.007, 1.56, 1.35, 4))
    cl.clip(rag(1.33, 0.085, 6, 1, (0, 0.02)))
    sk = Sdf()
    sk.chain([(0, 0.01, 1.07), (0, 0.01, 0.95), (0, 0.02, 0.6)], [0.145, 0.165, 0.2], k=0.02, col=cd)
    sk.chain([(0, 0.01, 1.15), (0, 0.01, 0.95), (0, 0.02, 0.5)], [0.132, 0.152, 0.188], k=0.01, mode="-")
    sk.disp(folds(11, 0.011, 1.02, 0.7, 6))
    sk.clip(lambda P: P[..., 2] - 1.06)
    sk.clip(rag(0.74, 0.14, 5, 9))
    sk.clip(lambda P: 0.028 - np.abs(np.abs(P[..., 0]) - 0.125) + np.clip(0.97 - P[..., 2], -1, 0) * 2)
    gr = lambda P, N, C: mix(grime(P, C, 0.3, 3), moss, smoothstep(0.2, 0.9, N[:, 2]) * smoothstep(0.45, 0.6, fbm(P, 8, 3)) * 0.5)  # noqa: E731
    ext += [S.body("hood", cl, mat("cloth"), 0.0085, 9000, gr, uv=4), S.body("skirt", sk, mat("cloth"), 0.0085, 7000, gr, uv=4)]
    hip = Sdf().chain([(0, 0.01, 1.07), (0, 0.01, 0.9)], [0.15, 0.17], k=0.02)
    be = Sdf()
    band(be, hip, (0.08, 0, 1), 1.04, 0.019, 0.012, (-0.25, -0.25, 0.95), (0.25, 0.25, 1.15), rgb("#3a2415"))
    be.ell((0.15, -0.09, 0.99), (0.04, 0.035, 0.05), k=0.01, col=rgb("#4a301c"))
    ext.append(S.body("belt", be, mat("leather"), 0.0075, 3000, lambda P, N, C: grime(P, C), uv=5))
    # Rusted sword.
    up = nrm(V(0.35, 0.2, 1))
    side = nrm(np.cross(gax, up))
    tip = grip + gax * 0.82
    ext.append(blade("sw", [grip + gax * 0.07, grip + gax * 0.4, grip + gax * 0.7, tip], [0.034, 0.029, 0.026, 0.002], 0.007, side, rgb("#59412d"), rgb("#8b7f70"), mat("metal")))
    flat = nrm(np.cross(gax, side))
    ext.append(S.spikes("hilt", [([grip - gax * 0.07, grip + gax * 0.07], [0.0135, 0.0135], rgb("#2f1d11"), rgb("#2f1d11"))], mat("leather"), 8, 2))
    ext.append(S.spikes("guard", [([grip + gax * 0.07 - flat * 0.085 + gax * 0.018, grip + gax * 0.065, grip + gax * 0.07 + flat * 0.085 + gax * 0.018], [0.011, 0.014, 0.011], rgb("#4d3626"), rgb("#6b5540")),
                                  ([grip - gax * 0.095, grip - gax * 0.07], [0.02, 0.021], rgb("#4d3626"), rgb("#5d4836"))], mat("metal"), 8, 3))
    # Broken round shield on the left arm, facing forward.
    sc = gl + V(0.02, -0.04, 0.0)
    M = rot(x=0, y=0, z=10)
    q = lambda P: (P - sc) @ M  # noqa: E731
    sh = Sdf()
    crack = lambda P: (0.16 - (q(P)[..., 0] * 0.75 + q(P)[..., 2] * -0.7) + (noise(P, 22, 3) - 0.5) * 0.09) * -1  # noqa: E731

    def planks(P):
        a = q(P)
        r = np.sqrt(a[..., 0] ** 2 + a[..., 2] ** 2)
        y = a[..., 1] - (r * r) * 0.45
        g = np.abs(((a[..., 0] + 0.5) / 0.085) % 1 - 0.5)
        return np.maximum(np.maximum(r - 0.27, np.abs(y) - 0.011 + smoothstep(0.44, 0.5, g) * 0.008), crack(P)) * 0.8

    def rim(P):
        a = q(P)
        r = np.sqrt(a[..., 0] ** 2 + a[..., 2] ** 2)
        y = a[..., 1] - (r * r) * 0.45
        return np.maximum(np.maximum(np.abs(r - 0.268) - 0.014, np.abs(y) - 0.017), crack(P) - 0.004) * 0.8
    sh.fn(planks, sc - 0.31, sc + 0.31, col=rgb("#5a4226"), k=0.002)
    ir = Sdf().fn(rim, sc - 0.31, sc + 0.31, col=rgb("#4b3a2d"), k=0.002)
    ir.ell(sc + V(0.005, -0.012, 0), (0.062, 0.045, 0.062), M, k=0.004, col=rgb("#5c4c3e"))
    for i in range(10):
        a = math.radians(i * 36 + 10)
        v = V(math.cos(a) * 0.268, -0.018 + 0.032, math.sin(a) * 0.268)
        p = M @ v + sc
        if float(crack(p[None])[0]) < -0.01:
            ir.ell(p, 0.012, k=0.004, col=rgb("#6d5a48"))
    gr2 = lambda P, N, C: mix(grime(P, C, 0.3, 5, 0.5), rgb("#7a3b17"), smoothstep(0.5, 0.7, fbm(P, 16, 3, 2)) * 0.5)  # noqa: E731
    ext += [S.body("sh", sh, mat("wood"), 0.0065, 4000, lambda P, N, C: grime(P, C, 0.3, 5, 0.5), uv=3), S.body("ir", ir, mat("metal"), 0.0065, 5000, gr2, uv=4)]
    # Roots that hold it together.
    rt = []
    for p, d, l in (((0.1, -0.1, 1.2), (-0.3, 0, 1), 0.5), ((-0.1, -0.1, 1.35), (0.3, 0, -1), 0.5), ((0.14, 0, 0.75), (0.4, -1, -1), 0.35), ((-0.15, 0, 0.35), (-0.5, 1, 1), 0.4), ((-0.22, 0.02, 1.35), (0.5, 1, -1), 0.4)):
        pts = S.creep(s, p, d, l, rng, 14, 0.3, 0.004)
        rt.append((pts, [0.009 * (1 - i / 14) + 0.0015 for i in range(14)], rgb("#33251a"), rgb("#5b4a2c")))
    ext.append(S.spikes("roots", rt, mat("wood"), 6, 3))
    # Moss clumps on the shoulders.
    ms = Sdf()
    for x, y, z, r in ((0.14, 0.02, 1.5, 0.05), (0.2, 0.03, 1.465, 0.04), (0.17, 0.08, 1.47, 0.05), (-0.16, 0.05, 1.49, 0.045), (-0.2, 0.0, 1.46, 0.03)):
        ms.ell((x, y, z), (r, r, r * 0.45), k=0.03, col=moss)
    mo = S.body("moss", ms, mat("cloth"), 0.009, 1500, None, uv=6)
    ext += [mo, S.fur("mf", mo, ms, mat("leaf"), lambda P, N: V(0, 0, 1) + N * 0, lambda P, N: (0.028, 0.0075), rng, tries=9000, spacing=0.75, lift=0.9, tip=1.7, root=0.6, stations=3)]
    return ext


def bandit():
    """Hooded forest robber: fur mantle, rust-red scarf over the face, axe and long knife."""
    rng = np.random.default_rng(81)
    skin = rgb("#9a6b4e")
    le0, le1, le2 = rgb("#4a3120"), rgb("#2b1c13"), rgb("#6b4a2d")
    cl0, cl1, red = rgb("#3d4030"), rgb("#33291f"), rgb("#6e2217")
    ext = []
    gr = lambda P, N, C: grime(P, C, 0.45, 2)  # noqa: E731
    h = V(0, -0.05, 1.66)
    # Head: only the strip between hood and scarf shows.
    f = Sdf()
    f.ell(h + V(0, 0.01, 0.02), (0.082, 0.1, 0.11), k=0.03, col=skin)
    f.ell(h + V(0.035, -0.07, -0.015), (0.033, 0.026, 0.026), k=0.02, col=skin, sym=True)
    f.cone(h + V(0.01, -0.092, 0.042), h + V(0.058, -0.068, 0.045), 0.0125, 0.011, k=0.014, col=skin, sym=True)
    f.chain([tuple(h + V(0, -0.09, 0.03)), tuple(h + V(0, -0.118, -0.012))], [0.012, 0.017], k=0.014, col=skin)
    f.ell(h + V(0.033, -0.096, 0.02), (0.021, 0.018, 0.0125), k=0.008, mode="-", sym=True)

    f.cone(h + V(0.013, -0.104, 0.0235), h + V(0.058, -0.083, 0.0335), 0.0095, 0.009, k=0.006, col=skin * 0.6, sym=True)
    f.cone(h + V(0.014, -0.099, 0.006), h + V(0.054, -0.083, 0.011), 0.0075, 0.0075, k=0.008, col=skin * 0.7, sym=True)

    def facep(P, N, C):
        q = P - h
        C = mix(C, rgb("#2b1a12"), eye_mask(q, (0.034, -0.095, 0.046), 0.013, 0.024) * 0.9)
        C = mix(C, rgb("#3c2118"), eye_mask(q, (0.033, -0.085, 0.018), 0.018, 0.034) * 0.7)
        return C * (0.75 + 0.5 * fbm(P, 24, 3))[:, None]
    ext.append(S.body("face", f, mat("skin"), 0.0055, 7000, facep, uv=6))
    ext.append(S.eyes("ew", [(h + V(sx * 0.032, -0.083, 0.0165), 0.014, rgb("#9a8b76")) for sx in (-1, 1)], mat("wet")))
    ext.append(S.eyes("ep", [(h + V(sx * 0.031, -0.0932, 0.0155), 0.0065, rgb("#1d140c")) for sx in (-1, 1)], mat("wet")))
    # Scarf: wrapped, with a tail.
    sc = Sdf()
    sc.ell(h + V(0, -0.015, -0.055), (0.094, 0.108, 0.066), k=0.02, col=red)
    sc.cone(h + V(0, -0.105, -0.018), h + V(0, -0.1, -0.06), 0.02, 0.026, k=0.03, col=red)
    for i, (z, r) in enumerate(((-0.125, 0.118), (-0.16, 0.135), (-0.19, 0.142))):
        for a in range(12):
            t0, t1 = math.radians(a * 30), math.radians(a * 30 + 30)
            q = [h + V(math.sin(t) * r * 0.82, 0.02 - math.cos(t) * r * 0.82, z + 0.016 * math.sin(t * 2 + i * 2)) for t in (t0, t1)]
            sc.cone(q[0], q[1], 0.032, k=0.012, col=red * (0.85 + 0.15 * (i % 2)))
    sc.disp(lambda P: np.sin(P[..., 2] * 210 + noise(P, 14, 2) * 9) * 0.0022)
    sc.chain([(0.07, -0.13, 1.47), (0.1, -0.17, 1.36), (0.09, -0.175, 1.22)], [0.026, 0.032, 0.038], k=0.02, col=red, squash=((0.2, 1, 0.1), 0.3))
    sc.clip(rag(1.21, 0.0, 5, 1))
    ext.append(S.body("scarf", sc, mat("cloth"), 0.0075, 9000, gr, uv=6))
    # Hood.
    hd = Sdf()
    hd.ell(h + V(0, 0.03, 0.04), (0.123, 0.14, 0.132), k=0.03, col=cl0)
    hd.cone(h + V(0, 0.08, 0.1), h + V(0, 0.18, 0.07), 0.07, 0.02, k=0.06, col=cl0)
    hd.chain([tuple(h + V(0, 0.07, -0.05)), (0, 0.06, 1.5)], [0.115, 0.15], k=0.05, col=cl0)
    hd.cone(h + V(0, -0.095, 0.135), h + V(0, -0.02, 0.15), 0.03, 0.03, k=0.05, col=cl0)
    hd.ell(h + V(0, 0.005, 0.015), (0.103, 0.125, 0.115), k=0.015, mode="-")
    hd.ell(h + V(0, -0.13, -0.005), (0.092, 0.12, 0.105), k=0.02, mode="-")
    hd.disp(lambda P: np.sin((P[..., 1] - P[..., 2] * 0.6) * 95 + noise(P, 9, 2) * 7) * 0.0028)
    ext.append(S.body("hood", hd, mat("cloth"), 0.0075, 7000, gr, uv=5))
    # Torso shapes shared by the jerkin and its straps.
    t = Sdf()
    t.chain([(0, 0.02, 0.98), (0, 0.0, 1.12), (0, 0.0, 1.28), (0, 0.01, 1.4)], [0.15, 0.142, 0.165, 0.155], k=0.05, squash=((0, 1, 0), 0.84))
    t.ell((0.075, -0.045, 1.33), (0.095, 0.09, 0.085), k=0.06, sym=True)
    t.ell((0.17, 0.01, 1.43), (0.085, 0.085, 0.075), k=0.06, sym=True)
    je = Sdf()
    je.ops += [(m, fn, a, b, k, le0) for m, fn, a, b, k, _ in t.ops]
    je.chain([(0, 0.02, 1.02), (0, 0.02, 0.9), (0, 0.02, 0.74)], [0.16, 0.185, 0.205], k=0.04, col=le0, squash=((0, 1, 0), 0.88))
    je.chain([(0, 0.02, 0.9), (0, 0.02, 0.8), (0, 0.02, 0.6)], [0.11, 0.165, 0.19], k=0.01, mode="-", squash=((0, 1, 0), 0.88))
    je.disp(folds(8, 0.008, 1.0, 0.75, 3))
    je.disp(lambda P: smoothstep(0.012, 0.0, np.abs(P[..., 0] - 0.0)) * (P[..., 1] < 0) * 0.008)
    je.clip(rag(0.77, 0.03, 6, 4))
    je.clip(lambda P: 0.018 - np.abs(P[..., 0]) + np.where(P[..., 1] < 0, 0, 1) * -1 + np.clip(0.96 - P[..., 2], -1, 0) * 3)
    ext.append(S.body("jerkin", je, mat("leather"), 0.0095, 12000, gr, uv=3))
    st = Sdf()
    lo, hi = (-0.3, -0.3, 0.85), (0.3, 0.3, 1.6)
    band(st, je, (0.03, 0, 1), 1.0, 0.026, 0.014, (-0.3, -0.3, 0.9), (0.3, 0.3, 1.08), le1)
    band(st, t, (0.8, 0, 0.65), 0.84, 0.022, 0.013, lo, hi, le1)
    for c, r, col in (((0.15, -0.14, 0.95), (0.05, 0.036, 0.06), le2), ((-0.06, -0.165, 0.945), (0.036, 0.026, 0.044), le0), ((-0.185, -0.04, 0.93), (0.032, 0.05, 0.06), le2)):
        st.box(c, r, round=0.02, k=0.01, col=col)
        st.box(V(*c) + V(0, -0.005, r[2] * 0.5), (r[0] * 1.06, r[1] * 1.08, r[2] * 0.55), round=0.015, k=0.003, col=col * 0.8)
    # Lacing on the chest.
    for i in range(5):
        z = 1.1 + i * 0.048
        y = float(S.hit(je, (0.03, 0, z), (0, -1, 0))[1]) - 0.002
        st.cone((-0.032, y, z), (0.032, y, z + 0.03), 0.0045, k=0.002, col=rgb("#8c7350")).cone((0.032, y - 0.004, z), (-0.032, y - 0.004, z + 0.03), 0.0045, k=0.002, col=rgb("#8c7350"))
    ext.append(S.body("straps", st, mat("leather"), 0.007, 13000, gr, uv=5))
    me = Sdf()
    by = float(S.hit(je, (0, 0, 1.0), (0, -1, 0))[1]) - 0.016
    me.box((0, by, 1.0), (0.034, 0.008, 0.034), round=0.006, k=0.003, col=rgb("#8a7a5c")).box((0, by, 1.0), (0.02, 0.03, 0.02), round=0.004, k=0.003, mode="-")
    me.cone((0, by, 0.975), (0, by - 0.003, 1.022), 0.005, k=0.002, col=rgb("#8a7a5c"))
    # Arms.
    ar, ha = Sdf(), Sdf()
    shr, elr, wrr = V(-0.215, 0.01, 1.41), V(-0.33, 0.07, 1.16), V(-0.33, -0.15, 1.03)
    shl, ell, wrl = V(0.215, 0.01, 1.41), V(0.335, 0.06, 1.17), V(0.33, -0.13, 1.0)
    for a, b, c in ((shr, elr, wrr), (shl, ell, wrl)):
        ar.chain([a, lerp(a, b, 0.5), b], [0.08, 0.07, 0.056], k=0.03, col=cl1)
        ar.chain([b, lerp(b, c, 0.4), c], [0.056, 0.054, 0.042], k=0.02, col=cl1)
        d = nrm(c - b)
        ha.chain([lerp(b, c, 0.28), lerp(b, c, 0.6), lerp(b, c, 0.98)], [0.063, 0.059, 0.049], k=0.01, col=le0)
        for q in (0.4, 0.66, 0.9):
            m = np.array(Vector(d).to_track_quat("Z", "Y").to_matrix(), np.float32)
            ha.ell(lerp(b, c, q), (0.07 - q * 0.012, 0.07 - q * 0.012, 0.011), m, k=0.004, col=le1)
    ar.disp(lambda P: np.sin(P[..., 2] * 130 + noise(P, 12, 1) * 9) * 0.0035)
    ext.append(S.body("sleeves", ar, mat("cloth"), 0.009, 7000, gr, uv=5))
    axr = nrm(V(0.06, -0.75, 0.75))
    axl = nrm(V(0.05, -1, 0.15))
    gr_r, gr_l = wrr + V(0.0, -0.06, -0.04), wrl + V(0, -0.045, -0.06)
    hand(ha, gr_r, axr, (0, 0.6, 0.6), 0.017, 0.0165, le2, side=1)
    hand(ha, gr_l, axl, (0, 0.2, 1), 0.015, 0.0165, le2, side=-1)
    ext.append(S.body("gloves", ha, mat("leather"), 0.0068, 14000, gr, uv=5))
    # Legs and boots, a wide ready stance.
    lg, bo = Sdf(), Sdf()
    for sx, kn, an in ((1, V(0.17, -0.12, 0.5), V(0.19, -0.1, 0.1)), (-1, V(-0.16, -0.0, 0.5), V(-0.21, 0.14, 0.1))):
        hp = V(sx * 0.095, 0.02, 0.92)
        lg.chain([hp, lerp(hp, kn, 0.5), kn], [0.11, 0.098, 0.072], k=0.03, col=cl1)
        lg.cone(kn, lerp(kn, an, 0.5), 0.074, 0.066, k=0.02, col=cl1)
        bo.chain([lerp(kn, an, 0.22), lerp(kn, an, 0.55) + V(0, 0.012, 0), an], [0.079, 0.073, 0.056], k=0.02, col=le0)
        bo.cone(lerp(kn, an, 0.16), lerp(kn, an, 0.27), 0.088, 0.085, k=0.004, col=le2)
        g = V(an[0], an[1], 0)
        bo.ell(g + V(0, 0.0, 0.065), (0.053, 0.075, 0.062), k=0.03, col=le0)
        bo.ell(g + V(sx * 0.012, -0.095, 0.045), (0.054, 0.092, 0.046), k=0.04, col=le0)
        bo.ell(g + V(sx * 0.01, -0.06, 0.012), (0.062, 0.135, 0.018), k=0.004, col=le1)
        for q in (0.42, 0.62, 0.82):
            bo.ell(lerp(kn, an, q) + V(0, 0.008, 0), (0.084 - q * 0.02, 0.084 - q * 0.02, 0.011), rot(x=12 * (1 if q != 0.62 else -1)), k=0.004, col=le1)
        me.ell(kn + V(sx * 0.005, -0.05, 0.01), (0.058, 0.036, 0.07), k=0.01, col=rgb("#57504a"))
        for q in (-0.03, 0.035):
            bo.ell(kn + V(0, 0, q), (0.082, 0.082, 0.009), k=0.003, col=le1)
    lg.disp(lambda P: np.sin(P[..., 2] * 100 + noise(P, 10, 1) * 9) * 0.004)
    bo.box((0, 0, -0.05), (1, 1, 0.05), mode="-", k=0.002, round=0.001)
    ext += [S.body("legs", lg, mat("cloth"), 0.0095, 6000, gr, uv=5), S.body("boots", bo, mat("leather"), 0.0078, 12000, gr, uv=4)]
    # Fur mantle.
    m = Sdf()
    fc = rgb("#4f4236")
    m.ell((0, 0.04, 1.46), (0.23, 0.15, 0.07), k=0.05, col=fc)
    m.ell((0.19, 0.02, 1.44), (0.1, 0.11, 0.075), k=0.05, col=fc, sym=True)
    m.chain([(0, 0.1, 1.45), (0, 0.15, 1.33)], [0.1, 0.07], k=0.06, col=fc)
    m.ell((0, -0.12, 1.5), (0.1, 0.12, 0.12), k=0.04, mode="-")
    mo = S.body("mantle", m, mat("fur"), 0.013, 3000, None, uv=4)
    ext += [mo, S.fur("mf", mo, m, mat("fur"), lambda P, N: np.stack([P[:, 0] * 2.5, np.where(P[:, 1] > 0.02, 0.8, -0.8), P[:, 2] * 0 - 0.7], 1),
                      lambda P, N: (0.14, 0.04), rng, split=3, stations=4, lift=0.25, spacing=0.42, tip=1.7, root=0.5)]
    # Axe and knife.
    hb, ht = gr_r - axr * 0.2, gr_r + axr * 0.5
    ext.append(S.spikes("haft", [([hb, gr_r, lerp(gr_r, ht, 0.5) + V(0, 0, 0.008), ht], [0.02, 0.0155, 0.016, 0.018], rgb("#3d2817"), rgb("#5d4128"))], mat("wood"), 8, 5))
    ax_f = nrm(np.cross(np.cross(axr, V(0, -1, -0.9)), axr))
    ax_n = nrm(np.cross(axr, ax_f))
    c = ht - axr * 0.055
    B = np.stack([ax_n, ax_f, axr], 1)

    def axe(P):
        q = (P - c) @ B
        y, z = q[..., 1], q[..., 2]
        w = 0.026 + np.clip(y, 0, 1) ** 1.5 * 1.25
        th = 0.021 * np.clip(1 - y / 0.185, 0.0, 1) + 0.0012
        dz = np.maximum(z - w * 0.7, -z - w * 1.25)
        return np.maximum.reduce([np.abs(q[..., 0]) - th, dz, np.sqrt(y * y + (z + 0.01) ** 2) - 0.178, -y - 0.045]) * 0.75
    me.fn(axe, c - 0.22, c + 0.22, k=0.003, col=rgb("#6a6661"))
    ku, kn_ = nrm(V(0, -0.15, -1)), V(1, 0, 0)
    me.box(gr_l + axl * 0.062, (0.012, 0.01, 0.038), k=0.003, round=0.005, col=rgb("#5c5248"))

    def mp(P, N, C):
        q = (P - c) @ B
        e = (np.abs(q[:, 0]) < 0.03) & (q[:, 1] > 0.06) & (np.abs(q[:, 2]) < 0.2)
        C = mix(C, rgb("#c2beb4"), e * smoothstep(0.145, 0.168, np.sqrt(q[:, 1] ** 2 + q[:, 2] ** 2)) * 0.9)
        return mix(C, rgb("#4a2c1a"), smoothstep(0.52, 0.72, fbm(P, 20, 3)) * 0.5) * (0.7 + 0.6 * fbm(P, 12, 3))[:, None]
    ext.append(S.body("metal", me, mat("metal"), 0.0055, 9000, mp, uv=4))
    ext.append(blade("knife", [gr_l + axl * 0.065, gr_l + axl * 0.2, gr_l + axl * 0.31 + V(0, 0, 0.008), gr_l + axl * 0.38 + V(0, 0, 0.028)], [0.021, 0.021, 0.018, 0.001], 0.005, kn_, rgb("#6a6661"), rgb("#b0aca2"), mat("metal")))
    ext.append(S.spikes("kh", [([gr_l - axl * 0.075, gr_l + axl * 0.06], [0.016, 0.0135], le1, le1)], mat("leather"), 8, 2))
    return ext


# ------------------------------------------------------------------ monsters

def spider():
    rng = np.random.default_rng(91)
    blk, brn, ash, rust = rgb("#1d1714"), rgb("#3d2d22"), rgb("#8f8064"), rgb("#7a3216")
    s, sp = Sdf(), []
    s.ell((0, -0.1, 0.56), (0.2, 0.27, 0.145), k=0.05, col=brn)
    s.ell((0, -0.31, 0.57), (0.125, 0.12, 0.115), k=0.05, col=blk)
    s.cone((0, 0.12, 0.6), (0, 0.24, 0.65), 0.075, 0.09, k=0.05, col=blk)
    s.ell((0, 0.58, 0.8), (0.34, 0.43, 0.32), rot(x=14), k=0.04, col=blk)
    s.ell((0, 0.5, 1.03), (0.17, 0.24, 0.12), rot(x=10), k=0.1, col=blk)
    s.cone((0, 0.95, 0.68), (0, 1.08, 0.6), 0.075, 0.035, k=0.08, col=brn)
    s.cone((0.05, -0.02, 0.69), (0.14, -0.2, 0.655), 0.02, 0.016, k=0.03, col=blk, sym=True)
    # Chelicerae, fangs, palps.
    s.chain([(0.06, -0.38, 0.555), (0.068, -0.45, 0.5), (0.062, -0.46, 0.41)], [0.058, 0.06, 0.042], k=0.02, col=brn, sym=True)
    for sx in (-1, 1):
        a = V(sx * 0.062, -0.46, 0.405)
        sp.append(([a, a + V(sx * 0.012, -0.05, -0.06), a + V(sx * -0.004, -0.04, -0.14), a + V(sx * -0.022, 0.015, -0.2)], [0.031, 0.026, 0.016, 0.001], rgb("#3a1a0e"), rgb("#15100d")))
        pp = [(sx * 0.13, -0.33, 0.53), (sx * 0.19, -0.47, 0.6), (sx * 0.17, -0.6, 0.5), (sx * 0.14, -0.62, 0.36)]
        s.chain(pp, [0.034, 0.03, 0.028, 0.016], k=0.015, col=brn)
    legs = [((-0.2, 0.16), (0.48, -0.5), (0.62, -0.98), 1.0), ((-0.13, 0.19), (0.66, -0.2), (1.06, -0.42), 1.02), ((-0.04, 0.19), (0.64, 0.17), (1.06, 0.36), 0.98), ((0.05, 0.16), (0.5, 0.52), (0.74, 1.04), 1.06)]
    tipcol = rgb("#0f0c0b")
    for sx in (-1, 1):
        for i, ((y, x), (kx, ky), (fx, fy), kz) in enumerate(legs):
            j = (0.06 if i % 2 else -0.05) * sx
            a, b = V(sx * x, y, 0.55), V(sx * (x + 0.1), y + (ky - y) * 0.15, 0.6)
            c = V(sx * kx, ky + j, kz)
            d = lerp(c, V(sx * fx, fy + j, 0), 0.28) + V(sx * 0.07, 0, 0.1)
            e = lerp(d, V(sx * fx, fy + j, 0), 0.62) + V(sx * 0.03, 0, 0)
            f = V(sx * fx, fy + j, 0.0)
            s.cone(a, b, 0.07, 0.056, k=0.03, col=blk)
            s.chain([b, lerp(b, c, 0.5) + V(0, 0, 0.05), c], [0.048, 0.064, 0.044], k=0.02, col=brn)
            s.ell(c, 0.05, k=0.015, col=ash)
            s.cone(c, d, 0.042, 0.05, k=0.012, col=blk)
            s.ell(d, 0.044, k=0.01, col=ash)
            s.chain([d, lerp(d, e, 0.5) + V(sx * 0.015, 0, 0.01), e], [0.038, 0.046, 0.026], k=0.012, col=brn)
            s.ell(e, 0.029, k=0.01, col=ash)
            sp.append(([e, lerp(e, f, 0.5) + V(sx * 0.018, 0, 0), f], [0.026, 0.02, 0.001], blk, tipcol))
            for q, l in ((0.35, 0.085), (0.75, 0.11)):
                p = lerp(b, c, q) + V(0, 0, 0.09 if q < 0.5 else 0.06)
                sp.append(([p, p + V(sx * 0.02, 0, l * 0.5), p + V(sx * 0.055, 0.01, l)], [0.018, 0.012, 0.001], blk, ash))
    s.disp(lambda P: (fbm(P, 17, 3) - 0.5) * 0.016)

    def abd(P):
        """Pale ribs and a rust saddle on the back."""
        y = P[:, 1]
        x = np.abs(P[:, 0])
        ch = np.abs((((y - x * 0.8) / 0.135) % 1) - 0.5) * 2
        on = (y > 0.22) * (P[:, 2] > 0.72)
        return on * smoothstep(0.66, 0.84, ch) * smoothstep(0.27, 0.16, x) * smoothstep(0.92, 0.8, y), on * smoothstep(0.1, 0.03, x)

    def paint(P, N, C):
        n = fbm(P, 9, 4)
        a, b = abd(P)
        C = mix(C, rust, b * 0.85)
        C = mix(C, ash, a * 0.85)
        C = mix(C, ash, smoothstep(0.03, 0.0, np.abs(np.abs(P[:, 0]) - 0.085)) * (P[:, 1] < 0.1) * (P[:, 1] > -0.28) * (N[:, 2] > 0.4) * 0.5)
        return C * (0.6 + 0.8 * n)[:, None]
    ob = S.body("spider", s, mat("chitin"), 0.0125, 30000, paint, uv=3)

    def region(P, N):
        ab = (P[:, 1] > 0.2) & (np.abs(P[:, 0]) < 0.4) & (P[:, 2] > 0.4) & ((P[:, 0] / 0.36) ** 2 + ((P[:, 1] - 0.58) / 0.48) ** 2 < 1.1)
        th = (np.abs(P[:, 0]) < 0.2) & (P[:, 1] < 0.15) & (P[:, 1] > -0.3) & (P[:, 2] > 0.55)
        leg = ~ab & ~th & (P[:, 2] > 0.3) & (np.abs(P[:, 0]) > 0.25)
        L = np.where(ab, 0.115, np.where(th, 0.06, np.where(leg, 0.06, 0)))
        return L, np.where(ab, 0.026, 0.013)

    def flow(P, N):
        d = np.zeros_like(P)
        ab = (P[:, 1] > 0.2) & (np.abs(P[:, 0]) < 0.4)
        d[:, 1], d[:, 2] = 1, -0.35
        leg = np.abs(P[:, 0]) > 0.25
        d[leg & ~ab] = np.stack([np.sign(P[:, 0]), P[:, 0] * 0, P[:, 0] * 0 - 0.8], 1)[leg & ~ab]
        return d
    fr = S.fur("sf", ob, s, mat("fur"), flow, region, rng, tries=26000, lift=0.5, spacing=0.62, tip=1.8, root=0.8, stations=4)
    for i, y in enumerate((0.3, 0.42, 0.55, 0.68, 0.8)):
        for sx in ((-1, 1) if i in (1, 2, 3) else (0,)):
            p = S.hit(s, (sx * 0.085, y, 0.8), (sx * 0.15, 0.1, 1)) - V(0, 0, 0.02)
            l = (0.11, 0.17, 0.2, 0.17, 0.12)[i]
            sp.append(([p, p + V(sx * 0.02, 0.02, l * 0.5), p + V(sx * 0.04, 0.09, l)], [0.032, 0.022, 0.001], blk, ash))
    ey = []
    for x, z, r, y in ((0.032, 0.6, 0.027, -0.2), (0.083, 0.612, 0.019, -0.2), (0.058, 0.648, 0.0165, -0.2), (0.098, 0.572, 0.013, -0.2)):
        for sx in (-1, 1):
            p = S.hit(s, (sx * x, y, z), (0, -1, 0))
            ey.append((p + V(0, r * 0.25, 0), r, rgb("#ff1c05")))
    return [ob, fr, S.spikes("sp", sp, mat("chitin"), 8, 4), S.eyes("ey", ey, mat("glow"))]


def treant():
    """Walking dead tree, rotten hollow face, violet sap."""
    rng = np.random.default_rng(101)
    bk, dk, inner, moss = rgb("#4b3e33"), rgb("#1f1815"), rgb("#8a6a4a"), rgb("#4c5326")
    vio = rgb("#7a1cff")
    s, tw = Sdf(), []
    s.chain([(0, 0.06, 0.95), (0.03, 0.04, 1.3), (-0.02, -0.02, 1.75), (0.0, -0.08, 2.2), (0.03, -0.02, 2.6)], [0.3, 0.27, 0.31, 0.27, 0.16], k=0.1, col=bk)
    s.ell((0.26, 0.0, 2.1), (0.2, 0.19, 0.2), k=0.12, col=bk)
    s.ell((-0.27, 0.02, 2.02), (0.2, 0.2, 0.21), k=0.12, col=bk)
    # Splintered, broken crown.
    for x, y, zz, l, r in ((0.12, -0.02, 2.5, 0.5, 0.1), (-0.12, 0.02, 2.45, 0.62, 0.095), (0.0, 0.08, 2.5, 0.42, 0.1)):
        s.chain([(x * 0.5, y, zz - 0.25), (x, y, zz), (x * 1.7, y + 0.04, zz + l)], [r * 1.3, r, 0.012], k=0.07, col=bk)
    # Root legs.
    for sx, kn, ft in ((1, V(0.36, -0.2, 0.58), V(0.36, -0.16, 0.12)), (-1, V(-0.36, 0.02, 0.58), V(-0.42, 0.2, 0.12))):
        s.chain([(sx * 0.12, 0.05, 1.0), kn, ft], [0.22, 0.155, 0.14], k=0.08, col=bk)
        s.chain([(sx * 0.2, 0.12, 0.95), kn + V(-sx * 0.14, 0.12, -0.05), ft + V(-sx * 0.1, 0.1, 0.0)], [0.1, 0.06, 0.06], k=0.04, col=bk)
        for a in (-155, -100, -62, -25, 25, 75, 140):
            r = math.radians(a + (8 if sx > 0 else -10))
            d = V(math.cos(r), math.sin(r), 0)
            l = rng.uniform(0.24, 0.4)
            s.chain([ft + V(0, 0, 0.06), ft * V(1, 1, 0) + d * l * 0.5 + V(0, 0, 0.085), ft * V(1, 1, 0) + d * l + V(d[1] * 0.06, 0, 0.02), ft * V(1, 1, 0) + d * l * 1.35 + V(d[1] * 0.12, 0, -0.03)],
                    [0.1, 0.058, 0.035, 0.008], k=0.05, col=bk)
    # Arms, long, knotted.
    hands = []
    for sx, pts in ((1, [(0.3, 0, 2.1), (0.62, 0.06, 1.95), (0.86, 0.02, 1.5), (0.88, -0.36, 1.1)]), (-1, [(-0.3, 0, 2.05), (-0.64, 0.1, 2.0), (-0.95, -0.05, 1.72), (-1.0, -0.5, 1.72)])):
        s.chain(pts, [0.17, 0.115, 0.1, 0.085], k=0.06, col=bk)
        s.ell(pts[2], 0.13, k=0.06, col=bk)
        s.chain([V(*pts[1]) + V(0, -0.08, 0), V(*pts[2]) + V(sx * 0.07, 0.06, 0.1), V(*pts[3]) + V(0, 0.06, 0.05)], [0.05, 0.04, 0.03], k=0.02, col=bk)
        d = nrm(V(*pts[3]) - V(*pts[2]))
        c = V(*pts[3])
        s.ell(c, 0.115, k=0.05, col=bk)
        sd = nrm(np.cross(d, V(0, 0, 1)))
        u = np.cross(sd, d)
        for a, b, l in ((-0.75, 0.15, 0.5), (-0.25, 0.4, 0.58), (0.25, 0.4, 0.56), (0.75, 0.15, 0.48), (0.5 * sx, -0.8, 0.36)):
            g = nrm(d + sd * a + u * b * 0.8)
            p1 = c + g * l * 0.45 + u * 0.02
            p2 = p1 + nrm(d * 1.1 - u * 0.35 + sd * a * 0.5) * l * 0.35
            p3 = p2 + nrm(d * 0.6 - u * 1.0 + sd * a * 0.2) * l * 0.34
            s.chain([c, p1, p2], [0.062, 0.04, 0.03], k=0.02, col=bk)
            s.ell(p1, 0.046, k=0.02, col=bk)
            tw.append(([p2 - (p2 - p1) * 0.2, p2, lerp(p2, p3, 0.55), p3], [0.026, 0.03, 0.018, 0.001], bk, dk))
        hands.append(c)
    # Face hollowed into the trunk.
    f = V(0, float(S.hit(s, (0, 0, 2.05), (0, -1, 0), 0.8)[1]) + 0.05, 2.08)
    s.cone(f + V(0.03, -0.03, 0.12), f + V(0.25, 0.03, 0.26), 0.066, 0.05, k=0.04, col=bk, sym=True)
    s.chain([tuple(f + V(0, 0.03, 0.12)), tuple(f + V(0.01, -0.1, 0.03)), tuple(f + V(0.0, -0.11, -0.06))], [0.05, 0.05, 0.045], k=0.04, col=bk)
    s.ell(f + V(0.125, 0.0, 0.075), (0.085, 0.15, 0.05), rot(y=-26), k=0.018, mode="-", sym=True)
    mouth = f + V(0, 0.04, -0.25)

    def maw(P):
        q = P - mouth
        x = q[..., 0]
        z = q[..., 2] + np.abs(x) * 0.32 - 0.05
        teeth = np.abs(((x / 0.075) % 1) - 0.5) * 0.13
        return np.maximum(np.maximum(np.abs(z) - 0.125 + teeth + np.abs(x) * 0.2, np.abs(x) - 0.25), np.abs(q[..., 1]) - 0.22) * 0.7
    s.fn(maw, mouth - V(0.28, 0.25, 0.3), mouth + V(0.28, 0.25, 0.3), k=0.015, mode="-")
    s.ell((-0.1, -0.2, 1.4), (0.07, 0.15, 0.13), rot(y=12), k=0.04, mode="-")

    def ridges(P):
        a = np.arctan2(P[..., 0], P[..., 1])
        r = np.abs(np.sin(a * 5 + P[..., 2] * 2.6 + fbm(P, 3, 3) * 7))
        arm = np.abs(P[..., 0]) > 0.42
        r2 = np.abs(np.sin(P[..., 2] * 26 + P[..., 1] * 34 + fbm(P, 5, 2, 4) * 9))
        return np.where(arm & (P[..., 2] > 0.9), (0.5 - r2) * 0.018, ((0.5 - r) * 0.05 + (0.4 - np.abs(np.sin(a * 13 + P[..., 2] * 4 + fbm(P, 6, 3, 2) * 9))) * 0.018) * smoothstep(0.12, 0.34, np.linalg.norm((P - f) * V(1, 0.6, 0.75), axis=-1) )) + (fbm(P, 14, 3) - 0.5) * 0.03
    s.disp(ridges)

    def paint(P, N, C):
        n = fbm(P, 6, 4)
        r = ridges(P)
        C = mix(C, dk, smoothstep(0.0, 0.028, r) * 0.85)
        C = mix(C, rgb("#6f6152"), smoothstep(-0.005, -0.028, r) * 0.6)
        C = mix(C, moss, smoothstep(0.15, 0.75, N[:, 2] + N[:, 1] * 0.3) * smoothstep(0.45, 0.58, fbm(P, 4, 3, 7)) * 0.9)
        C = mix(C, inner, smoothstep(2.62, 2.85, P[:, 2] + (n - 0.5) * 0.4) * 0.55)
        fr = (P[:, 1] < -0.02) & (np.abs(P[:, 0]) < 0.3) & (P[:, 2] > 1.7)
        C = mix(C, DARK, fr * smoothstep(0.0, 0.07, P[:, 1] - f[1] - P[:, 0] ** 2 * 0.8) * (np.linalg.norm(P - f, axis=1) < 0.45) * 0.85)
        C = mix(C, rgb("#3a1560"), eye_mask(P - f, (0.125, 0.06, 0.075), 0.07, 0.14) * 0.6)
        return C * (0.6 + 0.8 * n)[:, None]
    ob = S.body("treant", s, mat("bark"), 0.02, 60000, paint, uv=1.1, ao=0.75)
    ext = [ob]
    # Dead branches, recursive.
    def branch(p, d, l, r, depth):
        q = [p]
        for _ in range(3):
            d = nrm(d + rng.normal(0, 0.28, 3) + V(0, 0, 0.1))
            q.append(q[-1] + d * l / 3)
        tw.append((q, [r, r * 0.78, r * 0.55, 0.002 if depth == 0 else r * 0.35], bk, dk if depth else rgb("#6a5848")))
        ends.append((q[-1], d))
        if depth:
            for k in (1, 2, 3):
                for _ in range(1 if k < 3 else 2):
                    branch(q[k], nrm(d + rng.normal(0, 0.75, 3)), l * rng.uniform(0.45, 0.65), r * (0.55 if k < 3 else 0.34), depth - 1)
    ends = []
    for p, d, l, r, dp in (((0.2, 0.02, 2.75), (0.6, 0.1, 1), 0.62, 0.05, 2), ((-0.2, 0.03, 2.7), (-0.7, 0.15, 1), 0.66, 0.052, 2), ((0.0, 0.1, 2.75), (0.1, 0.7, 1), 0.5, 0.045, 2),
                           ((0.38, 0.06, 2.2), (0.6, 0.6, 1), 0.46, 0.04, 1), ((-0.4, 0.08, 2.15), (-0.5, 0.7, 1), 0.5, 0.042, 1), ((0.1, 0.28, 1.8), (0.3, 1, 0.7), 0.35, 0.035, 1), ((0.9, 0.05, 1.55), (0.7, 0.6, 0.4), 0.28, 0.026, 1)):
        branch(V(*p), nrm(V(*d)), l, r, dp)
    ext.append(S.spikes("tw", tw, mat("bark"), 7, 4))
    # Sick leaves in clusters at the branch ends.
    lv = Sdf()
    for p, d in ends[::2]:
        lv.ell(p, (0.075, 0.075, 0.05), k=0.02, col=rgb("#3b1f3f"))
    lo = S.body("lv", lv, mat("leaf"), 0.02, 4000, None, uv=3)
    pal = [rgb(c) for c in ("#4a1f4d", "#6b2a5c", "#35183f", "#7d3350", "#2b2030", "#5c3a2c")]
    leaves = S.fur("lf", lo, lv, mat("leaf"), lambda P, N: N * 0.3 + V(0, 0, -1), lambda P, N: (0.13, 0.05), rng, spacing=0.62, lift=0.5, tip=1.25, root=0.7, curl=0.7, thick=0.1, pal=pal, uv=4)
    bpy.data.objects.remove(lo)
    ext.append(leaves)
    # Violet sap: veins, eyes, the glow in maw and wound.
    vn = []
    for p, d, l in (((0.24, -0.3, 1.45), (0.25, 0, -1), 0.6), ((-0.24, -0.3, 1.35), (-0.3, 0, -1), 0.7), ((0.25, -0.2, 2.1), (1, 0, 0.1), 0.6), ((-0.25, -0.2, 2.05), (-1, 0, 0.1), 0.7), ((0.1, -0.3, 2.42), (0.3, 0, 1), 0.4), ((0.2, -0.35, 2.12), (1, 0, -0.5), 0.5),
                    ((0.3, -0.25, 0.8), (0.1, 0, -1), 0.7), ((-0.3, -0.15, 0.8), (0, 0, -1), 0.6), ((-0.05, 0.35, 1.9), (0.1, 0, -1), 0.9), ((0.85, -0.1, 1.5), (0.1, -0.6, -0.6), 0.5), ((-0.95, -0.2, 1.8), (0, -1, 0), 0.4)):
        pts = S.creep(s, p, d, l, rng, 22, 0.3, 0.003)
        vn.append((pts, [0.0105 * (1 - i / 22) ** 0.7 + 0.0015 for i in range(22)], vio, vio))
        for i in (6, 11, 15):
            q = S.creep(s, pts[i], V(*d) + rng.normal(0, 0.9, 3), l * 0.28, rng, 9, 0.4, 0.003)
            vn.append((q, [0.006 * (1 - k / 9) + 0.001 for k in range(9)], vio, vio))
    ext.append(S.spikes("veins", vn, mat("glow"), 5, 2))
    ext.append(S.eyes("ey", [(f + V(sx * 0.12, 0.075, 0.07), 0.05, rgb("#b84dff")) for sx in (-1, 1)] + [(mouth + V(x, 0.2, -0.0), 0.1, rgb("#5a1a99") * 0.5) for x in (-0.12, 0, 0.12)]
                      + [(V(-0.1, -0.1, 1.4), 0.06, rgb("#5a1a99") * 0.6)], mat("glow")))
    # Bracket fungi.
    fu = Sdf()
    for a, z, r in ((40, 1.15, 0.11), (52, 1.3, 0.085), (33, 1.42, 0.065), (-75, 1.6, 0.1), (-62, 1.72, 0.075), (-80, 1.83, 0.06), (150, 1.5, 0.12), (165, 1.7, 0.09)):
        d = V(math.sin(math.radians(a)), -math.cos(math.radians(a)), 0)
        p = S.hit(s, V(0, 0.02, z), d, 0.7)
        fu.ell(p + d * r * 0.25, (r, r, r * 0.3), rot(x=0), k=0.01, col=rgb("#9a7f86"))
        fu.ell(p + d * r * 0.25 - V(0, 0, r * 0.28), (r * 0.95, r * 0.95, r * 0.25), k=0.01, mode="-")
    ext.append(S.body("fu", fu, mat("skin"), 0.011, 5000, lambda P, N, C: mix(C, rgb("#4b2c46"), smoothstep(0.35, 0.7, np.abs(np.sin(np.linalg.norm(P[:, :2], axis=1) * 110))) * 0.6), uv=3))
    return ext


def slime():
    """Bog slime: clear green jelly full of what it swallowed, a lid of moss and toadstools."""
    rng = np.random.default_rng(111)
    g0, g1 = rgb("#a3c455"), rgb("#d3e690")
    s = Sdf()
    s.ell((0, 0.04, 0.36), (0.43, 0.42, 0.4), k=0.1, col=g0)
    s.ell((0, 0.06, 0.62), (0.29, 0.28, 0.24), k=0.16, col=g1)
    s.ell((0, 0.02, 0.06), (0.6, 0.57, 0.085), k=0.16, col=g0)
    for i in range(11):  # spreading feet
        a = math.radians(i * 33 + rng.uniform(-8, 8))
        r, l = rng.uniform(0.055, 0.1), rng.uniform(0.54, 0.74)
        d = V(math.sin(a), -math.cos(a), 0)
        s.cone(d * 0.36 + V(0, 0, 0.07), d * l + V(0, 0, 0.028), r, r * 0.62, k=0.09, col=g0)
        s.ell(d * (l + 0.02) + V(0, 0, 0.03), (r * 0.85, r * 0.85, r * 0.55), k=0.05, col=g1)
    for a, z0, l, r in ((72, 0.62, 0.26, 0.036), (-62, 0.6, 0.34, 0.042), (95, 0.58, 0.3, 0.04), (-110, 0.55, 0.24, 0.035), (125, 0.5, 0.22, 0.03), (170, 0.6, 0.3, 0.04)):  # drips
        d = V(math.sin(math.radians(a)), -math.cos(math.radians(a)), 0)
        p0, p1 = S.hit(s, V(0, 0.04, z0), d, 0.8), S.hit(s, V(0, 0.04, z0 - l), d, 0.8)
        s.cone(p0, p1 + d * 0.012, r * 0.6, r, k=0.05, col=g1)
        s.ell(p1 + d * 0.02, r * 1.2, k=0.03, col=g1)
    # Two arms of goo reaching out.
    s.chain([(0.3, 0.0, 0.42), (0.56, -0.06, 0.46), (0.72, -0.22, 0.28), (0.74, -0.3, 0.07)], [0.13, 0.085, 0.07, 0.08], k=0.1, col=g0, sym=False)
    s.chain([(-0.3, 0.0, 0.48), (-0.58, -0.04, 0.64), (-0.74, -0.2, 0.6)], [0.12, 0.085, 0.09], k=0.1, col=g0)
    s.chain([(-0.74, -0.2, 0.58), (-0.75, -0.23, 0.48), (-0.75, -0.24, 0.41)], [0.05, 0.02, 0.028], k=0.04, col=g1)
    f = V(0, -0.2, 0.6)
    s.ell(f + V(0.105, -0.06, 0.05), (0.075, 0.09, 0.042), rot(y=-24), k=0.025, mode="-", sym=True)
    s.chain([(-0.19, -0.37, 0.4), (0, -0.43, 0.46), (0.19, -0.37, 0.4)], [0.02, 0.06, 0.02], k=0.025, mode="-")
    s.box((0, 0, -0.1), (2, 2, 0.1), mode="-", k=0.004, round=0.001)
    s.disp(lambda P: (fbm(P, 5, 2) - 0.5) * 0.035)
    ob = S.body("slime", s, mat("slime"), 0.0135, 26000, lambda P, N, C: C * (0.8 + 0.4 * fbm(P, 4, 2))[:, None], uv=2, ao=0.25)
    ext = [ob, S.eyes("ey", [(f + V(sx * 0.1, -0.005, 0.04), 0.036, rgb("#ffc414")) for sx in (-1, 1)], mat("glow"))]
    # Swallowed: a skull, bones, twigs, bubbles and a dark core.
    b = Sdf()
    c = V(0.16, -0.23, 0.33)
    M = rot(x=-8, y=20, z=-18)
    k_ = lambda x, y, z: c + M @ V(x, y, z)  # noqa: E731
    bc = rgb("#d8c9a2")
    b.ell(k_(0, 0.03, 0.03), (0.078, 0.095, 0.08), M, k=0.02, col=bc)
    b.ell(k_(0, -0.05, -0.045), (0.05, 0.045, 0.05), M, k=0.03, col=bc)
    for q in (-1, 1):
        b.ell(k_(q * 0.032, -0.075, 0.0), (0.022, 0.04, 0.021), M, k=0.005, mode="-")
    b.ell(k_(0, -0.1, -0.035), (0.011, 0.03, 0.016), M, k=0.004, mode="-")
    for a, e, r in (((-0.28, -0.2, 0.2), (-0.1, -0.28, 0.34), 0.017), ((-0.12, -0.2, 0.12), (0.06, -0.34, 0.13), 0.015), ((-0.3, 0.05, 0.3), (-0.22, -0.1, 0.5), 0.014), ((0.3, 0.1, 0.2), (0.25, 0.0, 0.48), 0.016)):
        a, e = V(*a), V(*e)
        b.cone(a, e, r, k=0.01, col=bc)
        for q in (a, e):
            b.ell(q + V(0.012, 0, 0.008), r * 1.35, k=0.012, col=bc).ell(q - V(0.012, 0, 0.008), r * 1.35, k=0.012, col=bc)
    ext.append(S.body("bones", b, mat("bone"), 0.0065, 8000, lambda P, N, C: grime(P, C, 0, 2), uv=4))
    co = Sdf().ell((0, 0.1, 0.36), (0.12, 0.11, 0.13), k=0.05, col=rgb("#26380c")).ell((0.06, 0.08, 0.5), (0.07, 0.07, 0.07), k=0.1, col=rgb("#304a0c"))
    ext.append(S.body("core", co, mat("wet"), 0.02, 2000, None))
    bb = []
    while len(bb) < 34:
        p = V(*(rng.uniform(-1, 1, 3) * (0.4, 0.4, 0.4) + (0, -0.05, 0.42)))
        r = rng.uniform(0.006, 0.018)
        if -0.2 < s.eval(p[None])[0] < -0.03:
            bb.append((p, r, rgb("#e8ff9a")))
    ext.append(S.eyes("bub", bb, mat("wet")))
    # Lid of moss, twigs, leaves and toadstools.
    m = Sdf()
    mc = rgb("#3f4c1c")
    for x, y, r in ((0, 0.1, 0.17), (0.12, 0.14, 0.12), (-0.13, 0.12, 0.12), (0.02, 0.24, 0.13), (-0.04, 0.0, 0.08)):
        p = S.hit(s, (x, y, 0.4), (0, 0, 1), 0.8)
        m.ell(p, (r, r, r * 0.32), k=0.06, col=mc)
    mo = S.body("moss", m, mat("cloth"), 0.014, 3000, lambda P, N, C: C * (0.6 + 0.8 * fbm(P, 14, 3))[:, None], uv=5)
    mf = S.fur("mf", mo, m, mat("leaf"), lambda P, N: V(0, 0, 1) + N * 0, lambda P, N: (0.04, 0.011), rng, tries=14000, spacing=0.85, lift=0.9, tip=1.8, root=0.6, stations=3)
    lf = S.fur("lf", mo, m, mat("leaf"), lambda P, N: N * 0 + rng.normal(0, 1, P.shape).astype(np.float32), lambda P, N: (0.11, 0.05), rng, tries=2000, spacing=1.5, lift=0.45, tip=1.2, root=0.8, thick=0.1,
               pal=[rgb(q) for q in ("#7a5524", "#8a6a2e", "#5d3b1c", "#6b6a2c")])
    ext += [mo, mf, lf]
    t, tw = Sdf(), []
    for x, y, hh, r, lean in ((0.06, 0.1, 0.17, 0.078, 0.03), (-0.05, 0.14, 0.12, 0.056, -0.03), (0.13, 0.17, 0.09, 0.044, 0.04), (-0.13, 0.08, 0.075, 0.036, -0.03), (0.01, 0.02, 0.07, 0.032, 0.0)):
        p = S.hit(m, (x, y, 0.5), (0, 0, 1), 0.8) - V(0, 0, 0.02)
        q = p + V(lean, -0.01, hh)
        t.cone(p, q, r * 0.22, r * 0.17, k=0.01, col=rgb("#b7a684"))
        t.ell(q, (r, r, r * 0.62), k=0.004, col=rgb("#8c3a1c"))
        t.ell(q - V(0, 0, r * 0.5), (r * 0.88, r * 0.88, r * 0.42), k=0.004, mode="-")
        t.cone(p, q + V(0, 0, r * 0.2), r * 0.2, r * 0.15, k=0.004, col=rgb("#b7a684"))
    def shroom(P, N, C):
        sp_ = smoothstep(0.7, 0.78, noise(P, 48, 3)) * (N[:, 2] > 0.2) * (C[:, 0] > C[:, 1] * 2)
        return mix(C * (0.75 + 0.5 * fbm(P, 20, 3))[:, None], rgb("#d8c8a0"), sp_ * 0.9)
    ext.append(S.body("shrooms", t, mat("skin"), 0.0062, 9000, shroom, uv=5))
    for a, e in (((-0.2, 0.15, 0.74), (-0.36, 0.2, 1.02)), ((0.16, 0.2, 0.78), (0.34, 0.26, 0.98)), ((-0.1, 0.2, 0.76), (-0.08, 0.36, 1.08))):
        a, e = V(*a), V(*e)
        tw.append(([a, lerp(a, e, 0.5) + V(0.02, 0, 0.02), e], [0.014, 0.011, 0.002], rgb("#33251a"), rgb("#5d4a35")))
        g = lerp(a, e, 0.55)
        tw.append(([g, g + V(0.05, 0.02, 0.09)], [0.008, 0.001], rgb("#33251a"), rgb("#5d4a35")))
    ext.append(S.spikes("tw", tw, mat("wood"), 6, 4))
    return ext


CREATURES = {"wolf": (wolf, 1.1), "bear": (bear, 1), "boar": (boar, 1), "deer": (deer, 1), "rabbit": (rabbit, 1),
             "goblin": (goblin, 1), "goblin_mage": (lambda: goblin(True), 1), "skeleton": (skeleton, 1), "bandit": (bandit, 1),
             "spider": (spider, 1), "treant": (treant, 1), "slime": (slime, 1)}



# ------------------------------------------------------------------ studio

def gpu(scene, samples):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 8
    scene.cycles.transmission_bounces = 8


def area(name, loc, target, size, power, col):
    l = bpy.data.lights.new(name, "AREA")
    l.size, l.energy, l.color = size, power, col
    o = bpy.data.objects.new(name, l)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o)
    return o


def studio(size, samples=48, ground=True, extent=1.5, centre=(0, 0, 0)):
    sc = bpy.context.scene
    gpu(sc, samples)
    m = bpy.data.materials.get("slime")
    if m:  # render only: let light through to what is inside
        nt = m.node_tree
        lp, mx, tr = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent")
        tr.inputs[0].default_value = (0.62, 0.8, 0.3, 1)
        nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs[0])
        nt.links.new(nt.nodes["Principled BSDF"].outputs[0], mx.inputs[1])
        nt.links.new(tr.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], nt.nodes["Material Output"].inputs[0])
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = 0.35
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.2, 0.26, 0.32, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.55
    sc.world = w
    nt = w.node_tree  # the camera sees darkness, the light stays
    lp, mx, bg = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value = (0.012, 0.015, 0.018, 1)
    nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0])
    nt.links.new(nt.nodes["Background"].outputs[0], mx.inputs[1])
    nt.links.new(bg.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes["World Output"].inputs[0])
    c, e = Vector(centre), extent
    area("key", c + Vector((-2.4, -2.6, 3.2)) * e, centre, 1.4 * e, 330 * e * e, (1, 0.86, 0.68))
    area("rim", c + Vector((2.2, 2.6, 2.4)) * e, centre, 1.6 * e, 300 * e * e, (0.55, 0.75, 1))
    area("fill", c + Vector((2.8, -2.2, 1.2)) * e, centre, 2.5 * e, 70 * e * e, (0.75, 0.85, 1))
    if ground:
        bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, 0))
        g = bpy.context.object
        g.name = "ground"
        m = bpy.data.materials.new("ground")
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        b.inputs["Roughness"].default_value = 0.95
        img = nt.nodes.new("ShaderNodeTexImage")
        img.image = bpy.data.images.load(os.path.join(ROOT, "assets/textures/ground/forest_floor.png"))
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (32, 32, 32)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nt.links.new(tc.outputs["UV"], mp.inputs[0])
        nt.links.new(mp.outputs[0], img.inputs[0])
        hs = nt.nodes.new("ShaderNodeHueSaturation")
        hs.inputs["Saturation"].default_value = 0.6
        hs.inputs["Value"].default_value = 0.55
        nt.links.new(img.outputs[0], hs.inputs["Color"])
        nt.links.new(hs.outputs[0], b.inputs["Base Color"])
        g.data.materials.append(m)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    return sc, cam


def shoot(sc, cam, path, target, yaw, pitch, dist, lens=70):
    a, p = math.radians(yaw), math.radians(pitch)
    cam.data.lens = lens
    cam.location = Vector(target) + Vector((math.sin(a) * math.cos(p), -math.cos(a) * math.cos(p), math.sin(p))) * dist
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def build(name):
    t = time.time()
    ob = S.join(name, CREATURES[name][0]())
    P = S.verts(ob)
    ob.data.calc_loop_triangles()
    print("CREATURE %s: %d tris, %.2f x %.2f x %.2f m, %.1f s" % (name, len(ob.data.loop_triangles), *(P.max(0) - P.min(0)), time.time() - t))
    return ob


# yaw = turn on the spot in the line-up, degrees
LINEUP = {"deer": (-5.3, 1.7, 38), "bear": (-2.9, 1.9, 34), "treant": (-0.1, 2.3, 0), "spider": (2.7, 2.0, 18), "bandit": (5.5, 1.5, 12),
          "wolf": (-4.6, -0.9, 42), "boar": (-2.2, -1.0, 38), "rabbit": (-0.7, -2.0, 35), "slime": (0.55, -0.7, 4), "goblin": (2.45, -1.2, 24), "skeleton": (4.15, -0.5, 14)}


def build_blend(names):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for n in names:
        ob = build(n)
        x, y, a = LINEUP[n]
        ob.location, ob.rotation_euler = (x, y, 0), (0, 0, math.radians(a))
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)


def fit(sc, cam, P, yaw, pitch, margin=1.1, lens=70):
    """Camera that frames the points."""
    a, p = math.radians(yaw), math.radians(pitch)
    d = V(math.sin(a) * math.cos(p), -math.cos(a) * math.cos(p), math.sin(p))
    r = nrm(np.cross(V(0, 0, 1), d))
    u = np.cross(d, r)
    asp = sc.render.resolution_y / sc.render.resolution_x
    k = 36 / lens / 2
    c, dist = (P.min(0) + P.max(0)) / 2, 5.0
    for _ in range(8):
        q = P - c
        z = dist - q @ d
        x, y = (q @ r) / z, (q @ u) / z
        c = c + r * (x.max() + x.min()) / 2 * dist + u * (y.max() + y.min()) / 2 * dist
        dist *= max(np.ptp(x) / 2 / k, np.ptp(y) / 2 / (k * asp)) * margin
    cam.data.lens = lens
    cam.location = Vector((c + d * dist).tolist())
    cam.rotation_euler = (Vector(c.tolist()) - cam.location).to_track_quat("-Z", "Y").to_euler()
    return c


NAMES = {"deer": "Deer", "boar": "Wild Boar", "wolf": "Wolf", "rabbit": "Rabbit", "bear": "Bear", "goblin": "Forest Goblin", "goblin_mage": "Goblin Mage", "skeleton": "Forest Skeleton",
         "spider": "Giant Spider", "treant": "Corrupted Treant", "slime": "Forest Slime", "bandit": "Forest Bandit"}


def label(cam, text):
    c = bpy.data.curves.new("label", "FONT")
    c.body, c.align_x, c.size = text, "CENTER", 0.032
    m = bpy.data.materials.new("label")
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0, 0, 0, 1)
    b.inputs["Emission Color"].default_value = (0.9, 0.8, 0.6, 1)
    b.inputs["Emission Strength"].default_value = 0.7
    c.materials.append(m)
    o = bpy.data.objects.new("label", c)
    o.parent = cam
    h = 36 / cam.data.lens / 2 * bpy.context.scene.render.resolution_y / bpy.context.scene.render.resolution_x
    o.location = (0, -h * 0.91, -1)
    bpy.context.scene.collection.objects.link(o)
    cam.data.clip_start = 0.05


# portrait camera: yaw, pitch
VIEWS = {"treant": (-18, 7), "spider": (-30, 24), "slime": (-14, 16), "bandit": (-26, 8), "skeleton": (-22, 8), "goblin": (-30, 9), "goblin_mage": (-30, 9)}


def portraits(names):
    size = (960, 900)
    for n in names:
        bpy.ops.wm.open_mainfile(filepath=BLEND)
        for o in list(bpy.data.objects):
            if o.name != n:
                bpy.data.objects.remove(o)
        ob = bpy.data.objects[n]
        ob.location, ob.rotation_euler = (0, 0, 0), (0, 0, 0)
        P = S.verts(ob)
        lo, hi = P.min(0), P.max(0)
        c = (lo + hi) / 2
        sc, cam = studio(size, 96, extent=float(np.linalg.norm(hi - lo)) / 2 * 1.1, centre=c)
        fit(sc, cam, P, *VIEWS.get(n, (-40, 12)), margin=1.2)
        label(cam, NAMES[n])
        sc.render.filepath = os.path.join(DOC, n + ".png")
        bpy.ops.render.render(write_still=True)
    ims = []
    for n in NAMES:
        i = bpy.data.images.load(os.path.join(DOC, n + ".png"))
        a = np.empty(size[0] * size[1] * 4, np.float32)
        i.pixels.foreach_get(a)
        ims.append(a.reshape(size[1], size[0], 4)[::-1])
    w, h = size
    sheet = np.zeros((h * 3, w * 4, 4), np.float32)
    sheet[...] = (0.045, 0.055, 0.065, 1)
    for k, a in enumerate(ims):
        r, q = divmod(k, 4)
        x = q * w + (w // 2 if r == 2 else 0)
        sheet[r * h + 4:(r + 1) * h - 4, x + 4:x + w - 4] = a[4:-4, 4:-4]
    o = bpy.data.images.new("sheet", w * 4, h * 3)
    o.pixels.foreach_set(sheet[::-1].ravel())
    o.filepath_raw, o.file_format = os.path.join(DOC, "creatures.png"), "PNG"
    o.save()


def lineup():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    sc, cam = studio((2880, 1500), 72, extent=4.0, centre=(0, 0, 1.2))
    for n, (x, y, a) in LINEUP.items():
        bpy.data.objects[n].location, bpy.data.objects[n].rotation_euler = (x, y, 0), (0, 0, math.radians(a))
    bpy.context.view_layer.update()
    area("right", (7, -9, 7), (3.5, 0, 0.8), 4, 1900, (1, 0.88, 0.72))
    area("left", (-7, -9, 7), (-3.5, 0, 0.8), 4, 1000, (1, 0.88, 0.72))
    rng = np.random.default_rng(3)
    files = sorted(f[:-5] for f in os.listdir(KIT) if f.endswith(".gltf"))

    def kit(fam, x, y, scale=1.0):
        fs = [f for f in files if f.rsplit("_", 1)[0] == fam]
        if not fs:
            return
        bpy.ops.object.select_all(action="DESELECT")
        bpy.ops.import_scene.gltf(filepath=os.path.join(KIT, fs[rng.integers(len(fs))] + ".gltf"))
        for o in bpy.context.selected_objects:
            if o.parent is None:
                o.rotation_mode = "XYZ"
                o.location = (x, y, 0)
                o.rotation_euler[2] += rng.uniform(0, 6.28)
                o.scale = [v * scale for v in o.scale]
    for x, y, f in ((-9, 9, "beech"), (-5.6, 7.5, "pine"), (-2.6, 10, "beech"), (2.6, 8.5, "pine"), (5.8, 7.5, "beech"), (9.2, 9.5, "pine"), (0.2, 13, "pine"), (-7.5, 14, "pine"), (7, 14, "beech")):
        kit(f, x, y)
    for x, y, f in ((-6.4, 2.6, "fern"), (-5.4, 4.2, "bush"), (-1.1, 4.6, "fern"), (1.9, 4.6, "bush"), (4.2, 4.0, "fern"), (6.4, 3.0, "bush"), (-5.6, -1.8, "fern"), (5.5, -1.5, "fern")):
        kit(f, x, y)
    P = np.concatenate([np.array([o.matrix_world @ Vector(v) for v in o.bound_box], np.float32) for o in (bpy.data.objects[n] for n in LINEUP)])
    fit(sc, cam, P, 0, 13, 1.03, 55)
    cam.data.dof.use_dof = False
    sc.render.filepath = os.path.join(DOC, "lineup.png")
    bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    names = list(CREATURES)
    for a in argv:
        if a.startswith("only="):
            names = a[5:].split(",")
    os.makedirs(DOC, exist_ok=True)
    if "blend" in argv:
        build_blend(names)
    if "lineup" in argv:
        lineup()
    if "portraits" in argv:
        portraits(names)
    if not {"export", "preview"} & set(argv):
        return
    out = next((a[4:] for a in argv if a.startswith("out=")), DOC)
    for n in names:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        ob = build(n)
        if "export" in argv:
            os.makedirs(OUT, exist_ok=True)
            bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, n + ".glb"), export_format="GLB", use_selection=True,
                                      export_yup=True, export_cameras=False, export_lights=False)
        if "preview" in argv:
            P = S.verts(ob)
            lo, hi = P.min(0), P.max(0)
            c = (lo + hi) / 2
            r = float(np.linalg.norm(hi - lo)) / 2
            sc, cam = studio((660, 560), 24, extent=r * 1.1, centre=c)
            for v, (yaw, pitch) in {"a": (-38, 22), "b": (75, 12)}.items():
                shoot(sc, cam, os.path.join(out, "%s_%s.png" % (n, v)), c, yaw, pitch, r * 3.7)
            f = V(0, lo[1], lerp(lo[2], hi[2], 0.72))
            if "face" in argv:
                shoot(sc, cam, os.path.join(out, "%s_f.png" % n), f, -32, 12, r * 1.9)


if __name__ == "__main__":
    main()

"""Wildwood – procedural forest kit for OATHLESS (Blender 5.x, run headless).

A dark, moody, semi-realistic temperate forest: tall spruces and firs, pines,
gnarled broadleaf trees, birches, dead snags and twisted trees, saplings,
bushes, ferns, grass, ground plants, wildflowers, mushrooms, granite boulders
and slabs, fallen logs, stumps, surface roots and branches.

How it looks good with no hand modelling:
* every surface has a texture (wildwood_tex.py: bark, granite, wood ends,
  foliage atlas with alpha cut-outs) multiplied by vertex colour, which
  carries tint, moss and ambient occlusion;
* foliage is built from many textured cards whose normals point out of the
  crown, so crowns shade as soft volumes instead of flat paper;
* everything is seeded by asset name, so reruns are stable.

Output:
  assets/source_models/wildwood/<asset>.gltf (+ .bin, shared textures/)
  assets/textures/ground/*.png              (tileable terrain textures)
  tools/blender/wildwood.blend              (all assets laid out, to look at)

Usage:
  Blender -b --factory-startup --python tools/blender/wildwood.py -- [textures] [models] [only=name,name]
"""

import json
import math
import os
import random
import sys
import time
import zlib

import bmesh
import bpy
import numpy as np
from mathutils import Vector, Matrix, noise

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wildwood_tex as T  # noqa: E402

PROJECT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(PROJECT, "assets", "source_models", "wildwood")
TEX_DIR = os.path.join(OUT, "textures")
GROUND_DIR = os.path.join(PROJECT, "assets", "textures", "ground")
BLEND = os.path.join(HERE, "wildwood.blend")

UP = Vector((0, 0, 1))
# Direction towards the sprite camera (Godot looks down 48 deg from +Z = Blender -Y).
CAM = Vector((0, -math.cos(math.radians(48)), math.sin(math.radians(48))))
# "3d" build: models for a real 3D world seen from any yaw, cards not turned to one camera.
MODE3D = False


# ================================================================ colour

def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def C(h, k=1.0):
    """Hex sRGB -> linear RGB tuple, optionally scaled (in sRGB)."""
    h = h.lstrip("#")
    return tuple(srgb_to_lin(min(1.0, int(h[i:i + 2], 16) / 255.0 * k)) for i in (0, 2, 4))


def mixc(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def mulc(a, k):
    return tuple(x * k for x in a)


WHITE = (1.0, 1.0, 1.0)


# ================================================================ materials

MATERIALS = {
    # name: (texture, foliage?)
    "bark_pine": ("bark_pine", False),
    "bark_oak": ("bark_oak", False),
    "bark_birch": ("bark_birch", False),
    "bark_dead": ("bark_dead", False),
    "wood_end": ("wood_end", False),
    "granite": ("granite", False),
    "detail": ("detail", False),
    "foliage": ("foliage", True),
}
_mats = {}


def material(name):
    if name in _mats:
        return _mats[name]
    tex_name, foliage = MATERIALS[name]
    mat = bpy.data.materials.new("WW_" + name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    img = bpy.data.images.get(tex_name + ".png") or bpy.data.images.load(os.path.join(TEX_DIR, tex_name + ".png"))
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Color"
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    nt.links.new(tex.outputs["Color"], mix.inputs[6])
    nt.links.new(vc.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Metallic"].default_value = 0.0
    if foliage:
        rnd = nt.nodes.new("ShaderNodeMath")
        rnd.operation = "ROUND"
        nt.links.new(tex.outputs["Alpha"], rnd.inputs[0])
        nt.links.new(rnd.outputs[0], bsdf.inputs["Alpha"])
        mat.use_backface_culling = False
    else:
        mat.use_backface_culling = True
    _mats[name] = mat
    return mat


# ================================================================ mesh builder

class M:
    """Collects quads/tris with per-corner UV, colour and (optional) normal."""

    def __init__(self):
        self.verts = []
        self.faces = []  # (indices, uvs, cols, mat, normals|None)

    def v(self, co):
        self.verts.append(Vector(co))
        return len(self.verts) - 1

    def face(self, idx, uvs, cols, mat, nrm=None):
        self.faces.append((tuple(idx), tuple(uvs), tuple(cols), mat, None if nrm is None else tuple(nrm)))

    def add_bm(self, bm, mat, uvfn, colfn, sharp=None):
        """Adds a bmesh: uvfn(face, loop) -> (u, v), colfn(vert_co, vert_normal) -> rgb. Smooth normals;
        with sharp (radians) a corner whose face turns further than that from the smooth normal keeps
        the face's own normal (crisp edges between facets)."""
        base = len(self.verts)
        bm.verts.index_update()
        for v in bm.verts:
            self.verts.append(v.co.copy())
        cols = {v.index: colfn(v.co, v.normal) for v in bm.verts}
        for f in bm.faces:
            idx = [base + l.vert.index for l in f.loops]
            nrm = None
            if sharp is not None:
                nrm = [f.normal.copy() if l.vert.normal.angle(f.normal, 0.0) > sharp
                       else (l.vert.normal * 0.6 + f.normal * 0.4).normalized() for l in f.loops]
            self.face(idx, [uvfn(f, l) for l in f.loops], [cols[l.vert.index] for l in f.loops], mat, nrm)

    def object(self, name, coll):
        mats = []
        for f in self.faces:
            if f[3] not in mats:
                mats.append(f[3])
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in self.verts], [], [f[0] for f in self.faces])
        for m in mats:
            me.materials.append(material(m))
        me.polygons.foreach_set("material_index", [mats.index(f[3]) for f in self.faces])
        me.polygons.foreach_set("use_smooth", [True] * len(self.faces))
        uv = me.uv_layers.new(name="UVMap")
        flat_uv = [c for f in self.faces for uvc in f[1] for c in uvc]
        uv.data.foreach_set("uv", flat_uv)
        col = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        flat_col = [c for f in self.faces for rgb in f[2] for c in (rgb[0], rgb[1], rgb[2], 1.0)]
        col.data.foreach_set("color", flat_col)
        me.color_attributes.active_color = col
        me.update()
        # Custom normals where given, Blender's smooth normals elsewhere.
        auto = [tuple(n.vector) for n in me.corner_normals]
        normals = []
        k = 0
        for f in self.faces:
            for j in range(len(f[0])):
                normals.append(tuple(Vector(f[4][j]).normalized()) if f[4] is not None else auto[k])
                k += 1
        me.normals_split_custom_set(normals)
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        return ob


# ================================================================ geometry helpers

def frames(pts):
    """Parallel-transport frames (tangent, normal, binormal) along a polyline."""
    out = []
    t0 = (pts[1] - pts[0]).normalized()
    ref = Vector((0, 0, 1)) if abs(t0.z) < 0.9 else Vector((1, 0, 0))
    n = (ref - t0 * ref.dot(t0)).normalized()
    for i in range(len(pts)):
        if i == 0:
            t = t0
        elif i == len(pts) - 1:
            t = (pts[i] - pts[i - 1]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
        n = (n - t * n.dot(t))
        if n.length < 1e-5:
            n = t.orthogonal()
        n.normalize()
        out.append((t, n, t.cross(n).normalized()))
    return out


def path(start, direction, length, segs, rng, wobble=0.12, up=0.0, gravity=0.0, twist=0.0):
    """Wandering polyline: bends randomly, optionally towards up / down along its length."""
    pts = [Vector(start)]
    d = Vector(direction).normalized()
    step = length / segs
    side = d.orthogonal().normalized()
    for i in range(segs):
        t = (i + 1) / segs
        jitter = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))) * wobble
        d = (d + jitter + UP * up * step - UP * gravity * t * step + side * twist * step).normalized()
        pts.append(pts[-1] + d * step)
    return pts


def tube(m, pts, radii, mat, sides=8, tex_w=0.9, tex_h=1.8, colfn=None, cap0=None, cap1=None, rfn=None,
         cap_mat="wood_end", rng=None, v0=0.0):
    """Swept tube with bark UVs and radial normals.
    colfn(i_frac, theta, co) -> rgb. cap: None | 'flat' | 'broken' | 'point'."""
    fr = frames(pts)
    lens = [0.0]
    for i in range(1, len(pts)):
        lens.append(lens[-1] + (pts[i] - pts[i - 1]).length)
    urep = max(1, round(2 * math.pi * max(radii) / tex_w))
    rings = []
    for i, (p, (t, n, b)) in enumerate(zip(pts, fr)):
        ring = []
        f = i / (len(pts) - 1)
        for j in range(sides + 1):
            th = 2 * math.pi * (j % sides) / sides
            r = radii[i] * (rfn(i, th) if rfn else 1.0)
            dv = n * math.cos(th) + b * math.sin(th)
            co = p + dv * r
            col = colfn(f, th, co) if colfn else WHITE
            ring.append((m.v(co), dv, (j / sides * urep, v0 + lens[i] / tex_h), col))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for j in range(sides):
            q = (rings[i][j], rings[i][j + 1], rings[i + 1][j + 1], rings[i + 1][j])
            m.face([c[0] for c in q], [c[2] for c in q], [c[3] for c in q], mat, [c[1] for c in q])
    for end, cap in ((0, cap0), (len(pts) - 1, cap1)):
        if cap is None:
            continue
        ring = rings[end][:sides]
        t = fr[end][0] * (1 if end else -1)
        centre = pts[end]
        rad = radii[end]
        if cap == "flat":
            ci = m.v(centre + t * 0.01)
            for j in range(sides):
                a, bb = ring[j], ring[(j + 1) % sides]
                th_a, th_b = 2 * math.pi * j / sides, 2 * math.pi * (j + 1) / sides
                uvs = [(0.5, 0.5), (0.5 + 0.48 * math.cos(th_a), 0.5 + 0.48 * math.sin(th_a)),
                       (0.5 + 0.48 * math.cos(th_b), 0.5 + 0.48 * math.sin(th_b))]
                idx = [ci, a[0], bb[0]] if end else [ci, bb[0], a[0]]
                if not end:
                    uvs = [uvs[0], uvs[2], uvs[1]]
                m.face(idx, uvs, [a[3]] * 3, cap_mat, [t] * 3)
        elif cap in ("broken", "point"):
            rng = rng or random.Random(1)
            inner = []
            big = rng.randrange(sides)
            for j in range(sides):
                if cap == "broken":  # splintered teeth round the rim, one tall shard
                    spike = rad * (rng.uniform(0.15, 0.9) if j % 2 else rng.uniform(0.6, 2.0))
                    if j == big:
                        spike = rad * rng.uniform(2.2, 3.6)
                    co = centre + ring[j][1] * rad * rng.uniform(0.7, 0.9) + t * spike
                else:
                    co = centre + ring[j][1] * rad * 0.45 + t * rad * 0.5
                inner.append(m.v(co))
            tip = m.v(centre + t * (rng.uniform(0.1, 0.4) * rad if cap == "broken" else rad * 2.5))
            for j in range(sides):
                a, bb = ring[j], ring[(j + 1) % sides]
                ia, ib = inner[j], inner[(j + 1) % sides]
                u0, u1 = j / sides * urep, (j + 1) / sides * urep
                vv = v0 + lens[end] / tex_h
                cols = [mulc(a[3], 0.9)] * 4
                if end:
                    m.face([a[0], bb[0], ib, ia], [(u0, vv), (u1, vv), (u1, vv + 0.2), (u0, vv + 0.2)], cols, "bark_dead")
                    m.face([ia, ib, tip], [(u0, vv + 0.2), (u1, vv + 0.2), ((u0 + u1) / 2, vv + 0.35)], cols[:3],
                           "bark_dead")
                else:
                    m.face([ia, ib, bb[0], a[0]], [(u0, vv + 0.2), (u1, vv + 0.2), (u1, vv), (u0, vv)], cols, "bark_dead")
                    m.face([tip, ib, ia], [((u0 + u1) / 2, vv + 0.35), (u1, vv + 0.2), (u0, vv + 0.2)], cols[:3],
                           "bark_dead")
    return rings


def card(m, base, d, side, length, width, cell, col, normal=None, sag=None, segs=2, curl=0.0, ao_tip=1.0, face=None):
    """A textured foliage card from base along d. side = across direction.
    normal: custom normal for all its corners (crown-outward), else the card's own.
    sag: vector added * t^2 * length (droop). curl bends the card about its axis."""
    d = Vector(d).normalized()
    if face is not None:  # turn the card's face towards `face` (e.g. the camera)
        s2 = d.cross(Vector(face))
        if s2.length > 0.05:
            side = s2
    side = (Vector(side) - d * Vector(side).dot(d)).normalized()
    own = side.cross(d).normalized()
    u0, v0, u1, v1 = T.atlas_uv(cell)
    rows = []
    for i in range(segs + 1):
        t = i / segs
        c = Vector(base) + d * length * t
        if sag is not None:
            c += Vector(sag) * length * t * t
        half = width * 0.5
        lift = own * curl * width * 0.5
        a = m.v(c - side * half + lift)
        b = m.v(c + side * half + lift)
        rows.append((a, b, v0 + (v1 - v0) * t, t))
    nrm = Vector(normal).normalized() if normal is not None else own
    for i in range(segs):
        a0, b0, va, ta = rows[i]
        a1, b1, vb, tb = rows[i + 1]
        ca = mixc(mulc(col, 0.85), col, ta) if ao_tip == 1.0 else mixc(mulc(col, ao_tip), col, ta)
        cb = mixc(mulc(col, 0.85), col, tb) if ao_tip == 1.0 else mixc(mulc(col, ao_tip), col, tb)
        m.face([a0, b0, b1, a1], [(u0, va), (u1, va), (u1, vb), (u0, vb)], [ca, ca, cb, cb], "foliage", [nrm] * 4)


def rand_unit(rng):
    while True:
        v = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
        if 0.05 < v.length <= 1:
            return v.normalized()


def rotate_towards(v, axis_hint, angle, rng):
    """v rotated by angle about a random axis perpendicular to v."""
    axis = v.cross(rand_unit(rng)).normalized()
    return (Matrix.Rotation(angle, 3, axis) @ v).normalized()


# ================================================================ bark colouring

def bark_col(rng, tint="#ffffff", moss=0.35, moss_col="#7d9a4c", base_dark=0.55, height=10.0):
    """Vertex colour for trunks: tint, darker at the foot, moss on one side low down."""
    tint_c = C(tint)
    moss_c = C(moss_col)
    phase = rng.uniform(0, math.tau)
    seed = Vector((rng.uniform(0, 50), rng.uniform(0, 50), rng.uniform(0, 50)))

    def f(frac, th, co):
        z = co.z
        foot = min(1.0, max(0.0, z / 1.2))
        c = mulc(tint_c, base_dark + (1 - base_dark) * foot)
        side = 0.5 + 0.5 * math.cos(th - phase)
        n = noise.noise(co * 1.7 + seed)
        m = moss * side * max(0.0, 1.0 - z / (height * 0.35)) * (0.6 + 0.8 * n)
        return mixc(c, moss_c, max(0.0, min(0.85, m)))
    return f


def flare(lobes, amount, rng, rings=2):
    ph = rng.uniform(0, math.tau)
    amps = [rng.uniform(0.6, 1.0) for _ in range(lobes)]

    def f(i, th):
        if i >= rings:
            return 1.0
        k = (1 - i / rings) ** 1.6
        lobe = max(0.0, math.cos(lobes * (th + ph))) ** 2 * amps[int((th + ph) / math.tau * lobes) % lobes]
        return 1.0 + amount * k * (0.35 + lobe)
    return f


def trunk_path(rng, h, lean=0.05, segs=9, sink=0.25):
    pts = []
    lean_dir = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)).normalized() * lean
    bend = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)) * 0.03
    for i in range(segs + 1):
        t = i / segs
        off = lean_dir * t * h + bend * math.sin(t * math.pi * rng.uniform(1, 2)) * h
        pts.append(Vector((off.x, off.y, -sink + (h + sink) * t)))
    return pts


def taper(n, r0, r1, power=1.0, flare_k=0.0):
    out = []
    for i in range(n):
        t = i / (n - 1)
        out.append(r1 + (r0 - r1) * (1 - t) ** power + (r0 * flare_k * max(0, 1 - t * 6)))
    return out


def point_on(pts, t):
    """Point and direction at fraction t of a polyline."""
    n = len(pts) - 1
    x = t * n
    i = min(int(x), n - 1)
    f = x - i
    p = pts[i].lerp(pts[i + 1], f)
    return p, (pts[i + 1] - pts[i]).normalized()


# ================================================================ foliage tints

LEAF = {
    "spruce": "#6a8c7c", "spruce_dark": "#587a6e", "fir": "#7a9c7a", "pine": "#90ac78",
    "green": "#8eac62", "deep": "#6e8e56", "yellow": "#b8b462", "olive": "#9a9c5c",
    "autumn": "#c48a44", "rust": "#a85a36", "birch": "#a4b464", "bush": "#78945a",
    "fern": "#86a25a", "grass": "#90a660", "grass_dry": "#b4a26a", "plant": "#7e9e58", "twig": "#b0a090",
}


def leafc(name, rng, var=0.12):
    c = C(LEAF[name])
    k = rng.uniform(1 - var, 1 + var * 0.5)
    return tuple(min(1.0, x * k * rng.uniform(0.95, 1.05)) for x in c)


def crown_ao(p, centre, radius, floor=0.5):
    """0..1 light: dark deep inside and under the crown, bright at the rim and top."""
    rel = (p - centre)
    out = min(1.0, rel.length / max(radius, 0.01))
    top = max(-1.0, min(1.0, rel.z / max(radius, 0.01)))
    return floor + (1 - floor) * (0.55 * out ** 1.2 + 0.45 * (0.5 + 0.5 * top))


def facing(out, rng, k=0.75):
    """Card facing: mostly towards the camera, partly out of the crown, a bit random.
    3D build: out of the crown and up (the game camera looks down from any side)."""
    if MODE3D:
        return (out * 0.55 + UP * 0.45 + rand_unit(rng) * 0.35).normalized()
    return (CAM * k + out * (1 - k) + rand_unit(rng) * 0.3).normalized()


def foliage_normal(p, centre, own_hint=None, squash=1.0):
    n = p - centre
    n.z *= squash
    n = n.normalized() if n.length > 1e-4 else UP.copy()
    return (n * 0.8 + UP * 0.2).normalized()


# ================================================================ trees

def gen_spruce(rng, v, kind="spruce"):
    """Tall dark conifer, drooping branches in whorls, fronds hanging from them."""
    m = M()
    h = rng.uniform(9.0, 13.0) * (1.0 if kind != "sapling" else 0.25)
    r0 = h * 0.026
    pts = trunk_path(rng, h, lean=0.02, segs=12, sink=0.25)
    tube(m, pts, taper(len(pts), r0, r0 * 0.08, 1.2), "bark_pine" if kind == "spruce" else "bark_oak", sides=10,
         colfn=bark_col(rng, "#b8a89a", moss=0.3, height=h), rfn=flare(5, 0.9, rng, 3), cap1="point", rng=rng)
    z0 = h * rng.uniform(0.08, 0.16)
    rmax = h * rng.uniform(0.27, 0.33)
    centre = Vector((0, 0, h * 0.42))
    tone = "spruce" if kind == "spruce" else ("fir" if kind == "fir" else "spruce_dark")
    cell = "spruce" if kind != "fir" else "fir"
    z = z0
    whorl = 0
    while z < h * 0.97:
        t = (z - z0) / (h - z0)
        R = rmax * (1 - t) ** 0.95 + 0.25
        nb = rng.randint(5, 7)
        ph = rng.uniform(0, math.tau)
        for k in range(nb):
            az = ph + k * math.tau / nb + rng.uniform(-0.3, 0.3)
            out = Vector((math.cos(az), math.sin(az), 0))
            p0, _ = point_on(pts, z / h)
            droop = 0.25 + 0.5 * (1 - t) if kind != "fir" else 0.1
            d0 = (out + UP * rng.uniform(0.0, 0.25)).normalized()
            L = R * rng.uniform(0.8, 1.08)
            bp = path(p0, d0, L, 4, rng, wobble=0.05, gravity=droop * 1.3)
            br = max(0.018, r0 * 0.35 * (1 - t))
            if L > 0.6:
                tube(m, bp, taper(len(bp), br, br * 0.25), "bark_oak", sides=3 if MODE3D else 5,
                     colfn=lambda f, th, co: C("#8a7a6a"))
            # fronds along the branch: hanging sprays, tips outwards
            nf = max(2, int(L / (0.42 if MODE3D else 0.32)))
            for j in range(nf):
                f = 0.25 + 0.75 * (j + rng.random() * 0.5) / nf
                p, d = point_on(bp, min(f, 0.999))
                size = rng.uniform(0.9, 1.35) * (0.65 + 0.35 * (1 - t)) * (0.75 + 0.25 * f)
                if MODE3D:
                    size *= 1.15
                fd = (d + out * 0.4 - UP * rng.uniform(0.15, 0.55)).normalized()
                side = out.cross(UP).normalized()
                side = (side + UP * rng.uniform(-0.6, 0.6)).normalized()
                ao = crown_ao(p, centre, rmax * 1.2, 0.5) * (0.72 + 0.28 * t)
                col = mulc(leafc(tone, rng), ao)
                card(m, p - fd * size * 0.15, fd, side, size, size * 0.95, cell, col,
                     normal=foliage_normal(p, Vector((0, 0, p.z - 0.6)), squash=0.6),
                     sag=Vector((0, 0, -0.25)), segs=2)
                if rng.random() < 0.45:  # a second, flatter spray on top
                    side2 = Matrix.Rotation(rng.uniform(-0.5, 0.5), 3, fd) @ side
                    card(m, p, (fd + UP * 0.35).normalized(), side2, size * 0.8, size * 0.8, cell,
                         mulc(col, 1.08), normal=foliage_normal(p, Vector((0, 0, p.z - 0.8)), squash=0.6), segs=1)
        whorl += 1
        z += rng.uniform(0.32, 0.48) * (h / 11.0)
    # leader: a few upright sprays round the top
    for k in range(4):
        az = k * math.tau / 4 + rng.uniform(-0.3, 0.3)
        side = Vector((math.cos(az), math.sin(az), 0))
        top = Vector((pts[-1].x, pts[-1].y, h * 0.9))
        card(m, top, (UP + side.cross(UP) * 0.15).normalized(), side, h * 0.14, h * 0.1, cell,
             leafc(tone, rng), normal=(UP + side.cross(UP) * 0.5).normalized(), segs=1)
    # dead twigs low on the trunk
    for k in range(rng.randint(3, 7)):
        zz = rng.uniform(0.8, z0 + 0.4)
        p0, _ = point_on(pts, zz / h)
        az = rng.uniform(0, math.tau)
        bp = path(p0, (math.cos(az), math.sin(az), -0.1), rng.uniform(0.3, 0.9), 3, rng, wobble=0.15)
        tube(m, bp, [0.025, 0.012, 0.006, 0.003], "bark_dead", sides=4, colfn=lambda f, th, co: C("#8a8478"))
    return m


def gen_sapling_conifer(rng, v):
    m = M()
    h = rng.uniform(1.4, 3.2)
    pts = trunk_path(rng, h, lean=0.04, segs=5, sink=0.1)
    tube(m, pts, taper(len(pts), 0.05, 0.008), "bark_oak", sides=6, colfn=lambda f, th, co: C("#9a8a7a"))
    z = 0.25
    while z < h:
        t = z / h
        R = (1 - t) * h * 0.32 + 0.12
        for k in range(rng.randint(3, 5)):
            az = rng.uniform(0, math.tau)
            out = Vector((math.cos(az), math.sin(az), 0))
            p, _ = point_on(pts, min(t, 0.99))
            size = R * rng.uniform(0.9, 1.2)
            fd = (out - UP * rng.uniform(0.1, 0.4)).normalized()
            card(m, p, fd, out.cross(UP), size, size * 0.9, rng.choice(["spruce", "fir"]),
                 mulc(leafc("spruce", rng), 0.7 + 0.35 * t), normal=(out + UP * 0.6).normalized(),
                 sag=Vector((0, 0, -0.2)))
        z += rng.uniform(0.18, 0.3)
    card(m, Vector((pts[-1].x, pts[-1].y, h * 0.85)), UP, Vector((1, 0, 0)), h * 0.2, h * 0.14, "spruce",
         leafc("spruce", rng), normal=UP)
    return m


def gen_pine(rng, v):
    """Scots-pine-like: long bare orange-brown trunk, flat irregular crown of tufts."""
    m = M()
    h = rng.uniform(10.5, 14.0)
    r0 = h * 0.024
    pts = trunk_path(rng, h, lean=rng.uniform(0.03, 0.09), segs=12, sink=0.25)
    tube(m, pts, taper(len(pts), r0, r0 * 0.25, 0.8), "bark_pine", sides=10,
         colfn=bark_col(rng, "#ffffff", moss=0.25, height=h), rfn=flare(4, 0.7, rng, 2))
    crown_base = h * rng.uniform(0.55, 0.68)
    centre = Vector((pts[-1].x * 0.8, pts[-1].y * 0.8, (crown_base + h) * 0.5))
    tips = []
    n_limbs = rng.randint(8, 11)
    for k in range(n_limbs):
        f = crown_base / h + (1 - crown_base / h) * (k + rng.random()) / n_limbs * 0.95
        p0, _ = point_on(pts, min(f, 0.98))
        az = rng.uniform(0, math.tau)
        d0 = Vector((math.cos(az), math.sin(az), rng.uniform(0.3, 0.9))).normalized()
        L = rng.uniform(1.5, 3.2) * (1.1 - 0.5 * (f - crown_base / h) / (1 - crown_base / h))
        bp = path(p0, d0, L, 5, rng, wobble=0.18, up=0.25)
        tube(m, bp, taper(len(bp), r0 * 0.4, r0 * 0.08), "bark_pine", sides=6, colfn=lambda f_, th, co: C("#c8b4a0"))
        tips.append(bp[-1])
        for j in (2, 3, 4):
            if rng.random() < 0.6:
                sp = path(bp[j], rotate_towards((bp[-1] - bp[0]).normalized(), None, rng.uniform(0.4, 0.9), rng),
                          L * 0.45, 3, rng, wobble=0.2, up=0.3)
                tube(m, sp, taper(len(sp), r0 * 0.15, r0 * 0.04), "bark_pine", sides=5,
                     colfn=lambda f_, th, co: C("#c8b4a0"))
                tips.append(sp[-1])
    tips.append(Vector((pts[-1].x, pts[-1].y, h)))
    for tip in tips:  # each tip carries a flat-topped cloud of tufts
        for k in range(rng.randint(16, 24)):
            p = tip + Vector((rng.gauss(0, 0.6), rng.gauss(0, 0.6), rng.gauss(-0.05, 0.22)))
            d = (UP * rng.uniform(0.5, 1.0) + rand_unit(rng) * 0.7).normalized()
            size = rng.uniform(0.85, 1.25)
            col = mulc(leafc("pine", rng), crown_ao(p, centre, 3.2, 0.55))
            nrm = foliage_normal(p, tip - UP * 0.8, squash=0.7)
            card(m, p - d * size * 0.3, d, rand_unit(rng), size, size, "pine", col,
                 normal=nrm, segs=1, face=facing(nrm, rng, 0.6))
    return m


def gen_broadleaf(rng, v, tone="green", cell="broadleaf"):
    """Gnarled deciduous tree: short thick trunk, limbs forking 3 times, clumps of leaf cards."""
    m = M()
    h = rng.uniform(7.0, 10.0)
    r0 = h * rng.uniform(0.035, 0.045)
    split = h * rng.uniform(0.28, 0.42)
    pts = trunk_path(rng, split, lean=0.06, segs=6, sink=0.3)
    tube(m, pts, taper(len(pts), r0, r0 * 0.8), "bark_oak", sides=12,
         colfn=bark_col(rng, "#d8d0c4", moss=0.5, height=h), rfn=flare(5, 1.1, rng, 3))
    crown_c = Vector((pts[-1].x, pts[-1].y, split + (h - split) * 0.5))
    crown_r = h * rng.uniform(0.36, 0.44)
    clusters = []

    def grow(start, d, length, r, depth):
        bp = path(start, d, length, 5, rng, wobble=0.16, up=0.08 if depth > 1 else 0.0, gravity=0.05 * (3 - depth))
        tube(m, bp, taper(len(bp), r, r * 0.6), "bark_oak", sides=max(5, 4 + depth * 2),
             colfn=bark_col(rng, "#d0c8bc", moss=0.3 * depth / 3, height=h))
        if depth == 0:
            clusters.append((bp[-1], (bp[-1] - bp[0]).normalized()))
            clusters.append((bp[2], (bp[-1] - bp[0]).normalized()))
            return
        n = rng.randint(2, 3)
        for k in range(n):
            f = rng.uniform(0.55, 1.0)
            p, dd = point_on(bp, min(f, 0.999))
            out = (p - Vector((0, 0, p.z))).normalized() if (p.xy.length > 0.05) else rand_unit(rng)
            nd = (rotate_towards(dd, None, rng.uniform(0.35, 0.75), rng) + out * 0.25 + UP * 0.35).normalized()
            grow(p, nd, length * rng.uniform(0.55, 0.75), r * 0.62, depth - 1)

    n_limbs = rng.randint(2, 4)
    ph = rng.uniform(0, math.tau)
    for k in range(n_limbs):
        az = ph + k * math.tau / n_limbs + rng.uniform(-0.4, 0.4)
        d = Vector((math.cos(az) * 0.65, math.sin(az) * 0.65, 1.0)).normalized()
        d = Vector((math.cos(az) * 0.5, math.sin(az) * 0.5, 1.0)).normalized()
        grow(pts[-1] - UP * 0.1, d, (h - split) * rng.uniform(0.38, 0.5), r0 * 0.7, 3)
    # leaf clumps: cards around each branch end, normals out of the crown
    for (c, d) in clusters:
        if c.z < split + 0.6:
            continue  # no leaf clumps hanging down by the trunk
        for k in range(rng.randint(6, 9)):
            p = c + rand_unit(rng) * rng.uniform(0.2, 0.8)
            out = foliage_normal(p, crown_c, squash=0.8)
            dd = (out * 0.6 + UP * 0.5 + rand_unit(rng) * 0.5).normalized()
            size = rng.uniform(1.3, 1.9)
            col = mulc(leafc(tone, rng), crown_ao(p, crown_c, crown_r, 0.5))
            card(m, p - dd * size * 0.45, dd, rand_unit(rng), size, size, cell, col, normal=out, segs=1,
                 face=facing(out, rng))
    # fill the inside so the crown has no holes
    for k in range(int(len(clusters) * 1.2)):
        p = crown_c + Vector((rng.gauss(0, 0.42), rng.gauss(0, 0.42), rng.gauss(0, 0.36))) * crown_r
        p.z = max(p.z, split + 1.0)
        out = foliage_normal(p, crown_c, squash=0.8)
        size = rng.uniform(1.4, 2.0)
        col = mulc(leafc(tone, rng), crown_ao(p, crown_c, crown_r, 0.45))
        card(m, p, (UP * 0.6 + out * 0.4 + rand_unit(rng) * 0.5).normalized(), rand_unit(rng), size, size, cell, col,
             normal=out, segs=1, face=facing(out, rng))
    return m


def gen_birch(rng, v):
    m = M()
    h = rng.uniform(8.0, 11.0)
    r0 = h * 0.018
    pts = trunk_path(rng, h, lean=rng.uniform(0.04, 0.12), segs=12, sink=0.2)
    tube(m, pts, taper(len(pts), r0, r0 * 0.2, 0.9), "bark_birch", sides=9, tex_w=0.6, tex_h=1.2,
         colfn=bark_col(rng, "#ffffff", moss=0.15, base_dark=0.45, height=h), rfn=flare(3, 0.6, rng, 2))
    crown_c = Vector((pts[-1].x, pts[-1].y, h * 0.68))
    cr = h * 0.22
    for k in range(rng.randint(16, 22)):
        f = rng.uniform(0.45, 0.95)
        p0, _ = point_on(pts, f)
        az = rng.uniform(0, math.tau)
        out = Vector((math.cos(az), math.sin(az), 0))
        L = rng.uniform(1.4, 2.8) * (1.25 - f * 0.6)
        bp = path(p0, (out + UP * 0.9).normalized(), L, 4, rng, wobble=0.12, gravity=0.6)
        tube(m, bp, taper(len(bp), r0 * 0.22, r0 * 0.05), "bark_birch", sides=5, tex_w=0.6, tex_h=1.2,
             colfn=lambda f_, th, co: C("#c8c4bc"))
        for j in range(1, len(bp)):
            for q in range(3):
                p = bp[j] + rand_unit(rng) * 0.3
                size = rng.uniform(0.9, 1.3)
                d = (out * 0.4 - UP * 0.8 + rand_unit(rng) * 0.3).normalized()  # hanging
                col = mulc(leafc("birch", rng), crown_ao(p, crown_c, cr * 1.4, 0.62))
                nrm = foliage_normal(p, crown_c, squash=0.9)
                card(m, p - d * 0.1, d, out.cross(UP), size, size * 0.9, "birch", col,
                     normal=nrm, segs=2, sag=Vector((0, 0, -0.1)), face=facing(nrm, rng, 0.6))
    for k in range(10):
        p = crown_c + Vector((rng.gauss(0, 0.4), rng.gauss(0, 0.4), rng.gauss(0, 0.4))) * cr
        p.z = max(p.z, h * 0.5)
        card(m, p, rand_unit(rng), rand_unit(rng), 1.3, 1.2, "birch", mulc(leafc("birch", rng), 0.6),
             normal=foliage_normal(p, crown_c), segs=1)
    return m


def gen_snag(rng, v):
    """Dead standing tree with a jagged broken top and a few broken limbs."""
    m = M()
    h = rng.uniform(4.5, 9.0)
    r0 = rng.uniform(0.3, 0.5)
    pts = trunk_path(rng, h, lean=rng.uniform(0.02, 0.1), segs=8, sink=0.25)
    bark = rng.choice(["bark_dead", "bark_oak"])
    tube(m, pts, taper(len(pts), r0, r0 * 0.6), bark, sides=10,
         colfn=bark_col(rng, "#9a948c" if bark == "bark_oak" else "#d8d4cc", moss=0.55, base_dark=0.5, height=h),
         rfn=flare(5, 1.0, rng, 2), cap1="broken", rng=rng)
    for k in range(rng.randint(1, 4)):
        f = rng.uniform(0.35, 0.85)
        p0, _ = point_on(pts, f)
        az = rng.uniform(0, math.tau)
        d = Vector((math.cos(az), math.sin(az), rng.uniform(0.1, 0.8))).normalized()
        bp = path(p0, d, rng.uniform(0.6, 2.0), 4, rng, wobble=0.2)
        rr = r0 * rng.uniform(0.25, 0.4)
        tube(m, bp, taper(len(bp), rr, rr * 0.5), "bark_dead", sides=6, colfn=lambda f_, th, co: C("#b0aaa0"),
             cap1="broken", rng=rng)
    return m


def gen_twisted(rng, v):
    """Gnarled, leafless or nearly leafless tree – the cursed-wood look."""
    m = M()
    h = rng.uniform(5.0, 8.0)
    r0 = rng.uniform(0.22, 0.32)
    pts = path(Vector((0, 0, -0.25)), (rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), 1), h * 0.5, 7, rng,
               wobble=0.22, up=0.35)
    tube(m, pts, taper(len(pts), r0, r0 * 0.65), "bark_dead", sides=10,
         colfn=bark_col(rng, "#7a7068", moss=0.4, base_dark=0.6, height=h), rfn=flare(4, 1.3, rng, 2))
    tips = []

    def grow(start, d, length, r, depth):
        bp = path(start, d, length, 6, rng, wobble=0.3, up=0.22, gravity=0.04)
        tube(m, bp, taper(len(bp), r, r * 0.45), "bark_dead", sides=max(4, 3 + depth * 2),
             colfn=lambda f_, th, co: C("#7a7068", 0.9 + 0.2 * f_))
        if depth == 0:
            tips.append((bp[-1], (bp[-1] - bp[-2]).normalized()))
            return
        for k in range(rng.randint(2, 3)):
            p, dd = point_on(bp, rng.uniform(0.5, 0.95))
            grow(p, rotate_towards(dd, None, rng.uniform(0.5, 1.1), rng), length * 0.65, r * 0.55, depth - 1)

    for k in range(rng.randint(2, 3)):
        grow(pts[-1], rotate_towards(UP, None, rng.uniform(0.3, 0.7), rng), h * 0.4, r0 * 0.55, 3)
    sparse = v % 2 == 0
    for (p, d) in tips:
        cell = "twigs"
        card(m, p - d * 0.1, d, rand_unit(rng), rng.uniform(0.8, 1.2), 0.9, cell, C("#8a7c6e"), normal=d, segs=1)
        if sparse and rng.random() < 0.5:
            card(m, p, (d + rand_unit(rng) * 0.5).normalized(), rand_unit(rng), 0.9, 0.9, "bushleaf",
                 mulc(leafc("olive", rng), 0.7), normal=(d + UP).normalized(), segs=1)
    return m


def gen_sapling_broad(rng, v):
    m = M()
    h = rng.uniform(1.6, 3.0)
    pts = trunk_path(rng, h * 0.7, lean=0.06, segs=5, sink=0.1)
    tube(m, pts, taper(len(pts), 0.045, 0.01), "bark_oak", sides=6, colfn=lambda f, th, co: C("#a89888"))
    c = Vector((pts[-1].x, pts[-1].y, h * 0.65))
    tone = rng.choice(["green", "deep", "yellow"])
    for k in range(rng.randint(20, 28)):
        p = c + Vector((rng.gauss(0, 0.35), rng.gauss(0, 0.35), rng.gauss(0, 0.3))) * h * 0.4
        out = foliage_normal(p, c)
        card(m, p, (out + rand_unit(rng) * 0.6 + UP * 0.4).normalized(), rand_unit(rng), h * 0.3, h * 0.3,
             "broadleaf_round", mulc(leafc(tone, rng), crown_ao(p, c, h * 0.4, 0.5)), normal=out, segs=1)
    return m


# ================================================================ bushes and plants

def bush(m, rng, centre, radius, height, cell, tone, n=None, stems=True, card_size=None):
    if stems:
        for k in range(rng.randint(3, 6)):
            az = rng.uniform(0, math.tau)
            bp = path(centre - UP * 0.1, (math.cos(az) * 0.5, math.sin(az) * 0.5, 1), height * 0.8, 3, rng, wobble=0.2)
            tube(m, bp, [0.03, 0.02, 0.012, 0.006], "bark_oak", sides=4, colfn=lambda f, th, co: C("#8a7a68"))
    n = n or int(14 + radius * 30)
    c = centre + UP * height * 0.5
    for k in range(n):
        dirv = rand_unit(rng)
        dirv.z = abs(dirv.z) * 0.8 + 0.05
        p = c + Vector((dirv.x * radius, dirv.y * radius, dirv.z * height * 0.5)) * rng.uniform(0.35, 0.95)
        out = foliage_normal(p, c - UP * height * 0.2)
        size = card_size or rng.uniform(0.55, 0.85) * max(radius, 0.5) * 1.3
        col = mulc(leafc(tone, rng), crown_ao(p, c, radius, 0.45))
        card(m, p - out * size * 0.2, (out + rand_unit(rng) * 0.6 + UP * 0.3).normalized(), rand_unit(rng),
             size, size, cell, col, normal=out, segs=1, face=facing(out, rng, 0.6))


def gen_bush(rng, v):
    m = M()
    r = rng.uniform(0.6, 1.3)
    tone = rng.choice(["bush", "deep", "green", "olive"])
    bush(m, rng, Vector((0, 0, 0)), r, r * rng.uniform(0.9, 1.4), rng.choice(["bushleaf", "broadleaf_round"]), tone)
    return m


def gen_berry_bush(rng, v):
    m = M()
    r = rng.uniform(0.6, 1.0)
    bush(m, rng, Vector((0, 0, 0)), r, r * 1.1, "bushleaf", "deep")
    berry = C(rng.choice(["#b02a2a", "#2a2a6a", "#c03a2a"]))
    for k in range(rng.randint(25, 45)):
        p = Vector((rng.gauss(0, 0.5), rng.gauss(0, 0.5), 0)) * r + UP * rng.uniform(0.3, 1.1) * r
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rng.uniform(0.025, 0.04))
        bmesh.ops.translate(bm, verts=bm.verts, vec=p)
        m.add_bm(bm, "detail", lambda f, l: (l.vert.co.x * 3, l.vert.co.y * 3),
                 lambda co, n: mulc(berry, 0.6 + 0.4 * max(0, n.z)))
        bm.free()
    return m


def gen_dead_bush(rng, v):
    m = M()
    r = rng.uniform(0.5, 1.0)
    for k in range(rng.randint(10, 16)):
        az = rng.uniform(0, math.tau)
        d = (Vector((math.cos(az), math.sin(az), 0)) * rng.uniform(0.3, 1) + UP).normalized()
        card(m, Vector((0, 0, -0.05)), d, rand_unit(rng), r * rng.uniform(1.0, 1.6), r * 1.2, "twigs",
             C("#9c8c7c", rng.uniform(0.8, 1.1)), normal=(d + UP).normalized(), segs=1)
    return m


def gen_juniper(rng, v):
    m = M()
    r = rng.uniform(0.6, 1.1)
    hgt = r * rng.uniform(1.0, 1.8)
    for k in range(int(30 + r * 20)):
        t = rng.random()
        az = rng.uniform(0, math.tau)
        rr = r * (1 - t) ** 0.8 * rng.uniform(0.4, 1.0)
        p = Vector((math.cos(az) * rr, math.sin(az) * rr, t * hgt))
        out = Vector((math.cos(az), math.sin(az), 0.4)).normalized()
        size = rng.uniform(0.5, 0.8) * (1.2 - t * 0.5)
        card(m, p - out * size * 0.3, (out + UP * 0.6).normalized(), out.cross(UP), size, size * 0.8, "cedar",
             mulc(leafc("spruce", rng), 0.55 + 0.45 * t), normal=out, segs=1)
    return m


def gen_fern(rng, v):
    m = M()
    n = rng.randint(7, 14)
    L = rng.uniform(0.7, 1.3)
    cell = "fern" if v % 2 else "fern_broad"
    for k in range(n):
        az = k * math.tau / n + rng.uniform(-0.25, 0.25)
        out = Vector((math.cos(az), math.sin(az), 0))
        rise = rng.uniform(0.5, 1.3)
        d = (out + UP * rise).normalized()
        ln = L * rng.uniform(0.75, 1.1)
        col = mulc(leafc("fern", rng), rng.uniform(0.75, 1.0))
        card(m, Vector((0, 0, 0)), d, out.cross(UP), ln, ln * 0.55, cell, col, normal=(out * 0.5 + UP).normalized(),
             sag=Vector((out.x * 0.3, out.y * 0.3, -0.9 * rise)), segs=4, ao_tip=0.55)
    return m


def gen_grass(rng, v, tall=True, dry=False):
    m = M()
    n = rng.randint(5, 9)
    hgt = rng.uniform(0.55, 1.0) if tall else rng.uniform(0.3, 0.5)
    for k in range(n):
        az = rng.uniform(0, math.pi)
        side = Vector((math.cos(az), math.sin(az), 0))
        off = Vector((rng.gauss(0, 0.12), rng.gauss(0, 0.12), -0.03))
        d = (UP + side.cross(UP) * rng.uniform(-0.3, 0.3)).normalized()
        col = mulc(leafc("grass_dry" if dry else "grass", rng), rng.uniform(0.8, 1.05))
        card(m, off, d, side, hgt * rng.uniform(0.8, 1.1), hgt * 1.1, "grass_tall" if tall else "grass_short", col,
             normal=(UP * 0.7 + side.cross(UP) * 0.3).normalized(), segs=2, ao_tip=0.5,
             sag=side.cross(UP) * rng.uniform(-0.15, 0.15))
    return m


def gen_ground_plant(rng, v, cell, tone, size=(0.5, 0.8), n=(3, 6), rise=(0.2, 0.6)):
    m = M()
    for k in range(rng.randint(*n)):
        az = rng.uniform(0, math.tau)
        out = Vector((math.cos(az), math.sin(az), 0))
        d = (out + UP * rng.uniform(*rise)).normalized()
        s = rng.uniform(*size)
        card(m, out * rng.uniform(0, 0.2), d, out.cross(UP), s, s, cell, mulc(leafc(tone, rng), rng.uniform(0.8, 1)),
             normal=(UP + out * 0.3).normalized(), segs=2, sag=Vector((0, 0, -0.15)), ao_tip=0.6)
    return m


def petal_flower(m, rng, c, up, r, petal, centre, n=5, cup=0.3):
    side = up.orthogonal().normalized()
    for k in range(n):
        a = k * math.tau / n
        dv = (Matrix.Rotation(a, 3, up) @ side)
        tip = c + (dv + up * cup).normalized() * r
        l1 = c + (Matrix.Rotation(a - 0.5, 3, up) @ side) * r * 0.45 + up * r * cup * 0.4
        l2 = c + (Matrix.Rotation(a + 0.5, 3, up) @ side) * r * 0.45 + up * r * cup * 0.4
        i0, i1, i2, i3 = m.v(c), m.v(l1), m.v(tip), m.v(l2)
        cols = [mulc(petal, 0.7), petal, mulc(petal, 1.05), petal]
        m.face([i0, i1, i2, i3], [(0, 0), (0.3, 0.5), (0.5, 1), (0.7, 0.5)], cols, "detail", [up] * 4)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r * 0.28)
    bmesh.ops.scale(bm, verts=bm.verts, vec=(1, 1, 0.6))
    bmesh.ops.translate(bm, verts=bm.verts, vec=c + up * r * 0.08)
    m.add_bm(bm, "detail", lambda f, l: (l.vert.co.x * 5, l.vert.co.y * 5), lambda co, nn: centre)
    bm.free()


FLOWER_KINDS = [
    ("daisy", "#f2f0e6", "#e8c030", 8, 0.06, 0.15),
    ("buttercup", "#f0c828", "#c89a10", 5, 0.035, 0.45),
    ("bluebell", "#6a74c8", "#4a4a9a", 6, 0.035, 0.8),
    ("poppy", "#c83a2a", "#2a2020", 5, 0.06, 0.35),
    ("violet", "#8a5ab4", "#e8d04a", 5, 0.03, 0.25),
    ("white_star", "#e8eef0", "#c8d070", 6, 0.035, 0.1),
    ("pink", "#d888b0", "#e0c050", 5, 0.04, 0.3),
    ("yarrow", "#ece6d4", "#d8d0b0", 12, 0.022, 0.05),
]


def gen_flowers(rng, v):
    m = M()
    name, petal, centre, n_p, r, cup = FLOWER_KINDS[v % len(FLOWER_KINDS)]
    for k in range(rng.randint(2, 4)):  # some leaves at the base
        az = rng.uniform(0, math.tau)
        out = Vector((math.cos(az), math.sin(az), 0))
        card(m, out * 0.05, (out + UP * 0.8).normalized(), out.cross(UP), 0.3, 0.3, "grass_short",
             leafc("plant", rng), normal=UP, segs=1)
    for k in range(rng.randint(6, 14)):
        base = Vector((rng.gauss(0, 0.18), rng.gauss(0, 0.18), -0.02))
        hgt = rng.uniform(0.2, 0.5)
        sp = path(base, (rng.gauss(0, 0.2), rng.gauss(0, 0.2), 1), hgt, 3, rng, wobble=0.1)
        tube(m, sp, [0.008, 0.007, 0.006, 0.005], "detail", sides=3, colfn=lambda f, th, co: C("#5a7a34"))
        up = (sp[-1] - sp[-2]).normalized()
        up = (up + UP * 1.5).normalized()
        petal_flower(m, rng, sp[-1], up, r * rng.uniform(0.85, 1.15), C(petal, rng.uniform(0.9, 1.05)), C(centre),
                     n=n_p, cup=cup)
    return m


def mushroom(m, rng, base, s, cap_col, stem_col, kind):
    sp = [base, base + Vector((rng.gauss(0, 0.03), rng.gauss(0, 0.03), s * 0.5)),
          base + Vector((rng.gauss(0, 0.05), rng.gauss(0, 0.05), s))]
    tube(m, sp, [s * 0.13, s * 0.1, s * 0.09], "detail", sides=6, colfn=lambda f, th, co: stem_col)
    top = sp[-1]
    up = (sp[-1] - sp[-2]).normalized()
    up = (up + UP).normalized()
    # cap: lathe profile
    prof = {"cap": [(0.0, 0.32), (0.35, 0.3), (0.65, 0.18), (0.9, 0.02), (1.0, -0.08)],
            "flat": [(0.0, 0.12), (0.5, 0.1), (0.85, 0.04), (1.0, -0.02)],
            "funnel": [(0.0, -0.02), (0.4, 0.06), (0.8, 0.14), (1.0, 0.12)]}[kind]
    R = s * (0.45 if kind != "funnel" else 0.38)
    side = up.orthogonal().normalized()
    sides = 10
    rings = []
    for (rr, zz) in prof:
        ring = []
        for j in range(sides):
            a = j * math.tau / sides
            dv = Matrix.Rotation(a, 3, up) @ side
            co = top + dv * rr * R + up * zz * s
            n = (dv * rr + up * (1.2 - rr)).normalized()
            ring.append((m.v(co), n))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for j in range(sides):
            a, b, c, d = rings[i][j], rings[i][(j + 1) % sides], rings[i + 1][(j + 1) % sides], rings[i + 1][j]
            cols = [mulc(cap_col, 1.0 - 0.25 * i / len(rings))] * 4
            m.face([d[0], c[0], b[0], a[0]], [(0, 0), (1, 0), (1, 1), (0, 1)], cols, "detail", [d[1], c[1], b[1], a[1]])
    # underside (gills)
    under = [r[0] for r in rings[-1]]
    ci = m.v(top - up * s * 0.04)
    for j in range(sides):
        m.face([ci, under[j], under[(j + 1) % sides]], [(0.5, 0.5), (0, 0), (1, 0)], [mulc(stem_col, 0.7)] * 3,
               "detail", [-up] * 3)


MUSHROOMS = [
    ("chanterelle", "#e08a2a", "#e8a040", "funnel"),
    ("bolete", "#7a4a2a", "#d8c8a8", "cap"),
    ("amanita", "#c8281e", "#ece6d8", "cap"),
    ("teal", "#3ab4b0", "#bce0dc", "cap"),
    ("honey", "#c8903a", "#d8c098", "flat"),
    ("pale", "#e0d8c4", "#ece6d8", "cap"),
    ("orange_cluster", "#e87a2a", "#f0c890", "flat"),
    ("brown_cluster", "#8a6a4a", "#d0c0a0", "cap"),
]


def gen_mushrooms(rng, v):
    m = M()
    name, cap, stem, kind = MUSHROOMS[v % len(MUSHROOMS)]
    n = rng.randint(3, 9) if "cluster" in name or kind == "funnel" else rng.randint(1, 4)
    for k in range(n):
        base = Vector((rng.gauss(0, 0.12), rng.gauss(0, 0.12), -0.01))
        s = rng.uniform(0.08, 0.2) * (1.4 if n < 3 else 1.0)
        mushroom(m, rng, base, s, C(cap, rng.uniform(0.85, 1.1)), C(stem), kind)
    if name == "amanita":  # white warts
        pass
    return m


# ================================================================ rocks

def box_uv(scale):
    def f(face, loop):
        n = face.normal
        co = loop.vert.co
        ax = max(range(3), key=lambda i: abs(n[i]))
        if ax == 0:
            return (co.y / scale, co.z / scale)
        if ax == 1:
            return (co.x / scale, co.z / scale)
        return (co.x / scale, co.y / scale)
    return f


def rock_bm(rng, size, cuts=6, roughness=0.12, flat_top=0.0, subdiv=4):
    """3D build: more fracture planes cut fully flat, rough horizontal ledges
    (granite splits in layers) and finer cracks, for sharp broken rock."""
    if MODE3D:
        cuts += 6
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    sx, sy, sz = size
    planes = []
    for k in range(cuts):
        n = rand_unit(rng)
        if k == 0 and flat_top:
            n = Vector((rng.gauss(0, 0.15), rng.gauss(0, 0.15), 1)).normalized()
        elif k < 2:  # broad, gently sloping top facets
            n = Vector((rng.gauss(0, 0.5), rng.gauss(0, 0.5), 1)).normalized()
        d = rng.uniform(0.5, 0.8) if not (k == 0 and flat_top) else 1.0 - flat_top
        if MODE3D and k >= 2:
            d = rng.uniform(0.45, 0.78)
        planes.append((n, d))
    seed = Vector((rng.uniform(0, 99), rng.uniform(0, 99), rng.uniform(0, 99)))
    ledge = rng.uniform(0.26, 0.4)
    for v in bm.verts:
        co = v.co.copy()
        for n, d in planes:
            dist = co.dot(n) - d
            if dist > 0:
                co -= n * dist * (1.0 if MODE3D else 0.94)
        if MODE3D:
            q = round((co.z + noise.noise(co * 0.7 + seed) * 0.08) / ledge) * ledge
            co.z += (q - co.z) * 0.5
            co += co.normalized() * (noise.noise(co * 1.6 + seed) * roughness * 0.7
                                     + noise.noise(co * 9 + seed) * roughness * 0.25)
        else:
            co += co.normalized() * (noise.noise(co * 1.6 + seed) * roughness + noise.noise(co * 5 + seed) * roughness * 0.3)
        v.co = Vector((co.x * sx, co.y * sy, co.z * sz))
    zmin = min(v.co.z for v in bm.verts)
    for v in bm.verts:
        v.co.z -= zmin + sz * 0.18  # sink into the ground
    bm.normal_update()
    return bm


def rock_colour(rng, moss=0.5, tint="#b4bcc4", moss_col="#587a30", top_z=1.0):
    seed = Vector((rng.uniform(0, 99), rng.uniform(0, 99), rng.uniform(0, 99)))
    tint_c = C(tint)
    moss_c = C(moss_col)

    def f(co, n):
        ground = min(1.0, max(0.0, (co.z + 0.1) / 0.6))
        c = mulc(tint_c, 0.55 + 0.45 * ground)
        mm = moss * smooth01((n.z - 0.3) * 2.6 + noise.noise(co * 0.9 + seed) * 1.0) * 1.15
        mm = max(mm, moss * 0.8 * (1 - ground) * (0.5 + 0.5 * noise.noise(co * 2 + seed)))
        return mixc(c, moss_c, min(0.9, mm))
    return f


def smooth01(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def add_rock(m, rng, size, offset=Vector(), moss=0.5, **kw):
    bm = rock_bm(rng, size, **kw)
    rot = Matrix.Rotation(rng.uniform(0, math.tau), 4, "Z")
    bmesh.ops.transform(bm, matrix=Matrix.Translation(offset) @ rot, verts=bm.verts)
    bm.normal_update()
    m.add_bm(bm, "granite", box_uv(2.2), rock_colour(rng, moss), sharp=math.radians(28) if MODE3D else None)
    bm.free()


def gen_boulder(rng, v):
    m = M()
    s = rng.uniform(0.7, 1.4)
    add_rock(m, rng, (s * rng.uniform(1.0, 1.4), s * rng.uniform(0.8, 1.1), s * rng.uniform(0.65, 0.95)),
             moss=rng.uniform(0.3, 0.9), cuts=rng.randint(7, 11))
    return m


def gen_boulder_large(rng, v):
    m = M()
    s = rng.uniform(1.6, 2.4)
    add_rock(m, rng, (s * rng.uniform(1.0, 1.3), s * rng.uniform(0.8, 1.0), s * rng.uniform(0.7, 0.95)),
             moss=rng.uniform(0.4, 0.95), cuts=rng.randint(8, 12), roughness=0.1)
    return m


def gen_slab(rng, v):
    m = M()
    s = rng.uniform(0.8, 1.6)
    add_rock(m, rng, (s * 1.3, s, s * rng.uniform(0.25, 0.4)), moss=rng.uniform(0.3, 0.9), cuts=5,
             flat_top=0.25, roughness=0.08)
    return m


def gen_rock_tall(rng, v):
    m = M()
    s = rng.uniform(0.6, 1.0)
    add_rock(m, rng, (s, s * 0.85, s * rng.uniform(1.8, 2.8)), moss=rng.uniform(0.2, 0.6), cuts=7, roughness=0.1)
    return m


def gen_rock_cluster(rng, v):
    m = M()
    big = rng.uniform(1.0, 1.6)
    add_rock(m, rng, (big * 1.2, big, big * 0.85), moss=0.6, cuts=7)
    for k in range(rng.randint(2, 5)):
        az = rng.uniform(0, math.tau)
        s = big * rng.uniform(0.3, 0.65)
        off = Vector((math.cos(az), math.sin(az), 0)) * big * rng.uniform(0.9, 1.5)
        add_rock(m, rng, (s * 1.2, s, s * 0.8), offset=off, moss=0.5, cuts=6, subdiv=3)
    return m


def gen_stones(rng, v):
    """Small scatter of stones for paths and shores."""
    m = M()
    for k in range(rng.randint(4, 9)):
        s = rng.uniform(0.08, 0.28)
        off = Vector((rng.gauss(0, 0.45), rng.gauss(0, 0.35), 0))
        add_rock(m, rng, (s * 1.3, s, s * 0.6), offset=off, moss=0.2, cuts=4, subdiv=2, roughness=0.06)
    return m


def gen_mossy_stone(rng, v):
    m = M()
    s = rng.uniform(0.35, 0.6)
    add_rock(m, rng, (s * 1.3, s, s * 0.7), moss=1.0, cuts=5, subdiv=3)
    return m


# ================================================================ wood on the ground

def gen_log(rng, v):
    m = M()
    L = rng.uniform(2.5, 5.5)
    r = rng.uniform(0.22, 0.42)
    az = rng.uniform(-0.6, 0.6) + rng.choice([0.0, math.pi])
    d = Vector((math.cos(az), math.sin(az), 0))
    start = -d * L * 0.5 + UP * (r * 0.75)
    pts = path(start, d, L, 8, rng, wobble=0.04)
    for p in pts:
        p.z = r * 0.75
    bark = rng.choice(["bark_oak", "bark_pine", "bark_dead"])
    seed = Vector((rng.uniform(0, 50), 0, 0))

    def col(f, th, co):
        top = max(0.0, math.sin(th))  # radial direction: frames' binormal ~ up for horizontal tubes
        z = (co.z) / (r * 1.6)
        base = mulc(C("#d8d0c4"), 0.55 + 0.45 * min(1, z))
        mm = smooth01((z - 0.55) * 3 + noise.noise(co * 1.2 + seed) * 0.8) * 0.85
        return mixc(base, C("#6c8a3a"), mm)
    tube(m, pts, taper(len(pts), r, r * 0.8), bark, sides=10, colfn=col,
         cap0="flat" if rng.random() < 0.6 else "broken", cap1="broken" if rng.random() < 0.5 else "flat", rng=rng)
    for k in range(rng.randint(1, 4)):  # branch stubs
        p, dd = point_on(pts, rng.uniform(0.2, 0.9))
        sd = (dd.cross(UP) * rng.choice([-1, 1]) + UP * rng.uniform(0, 1)).normalized()
        bp = path(p, sd, rng.uniform(0.3, 1.1), 3, rng, wobble=0.15)
        tube(m, bp, [r * 0.28, r * 0.2, r * 0.14, r * 0.1], "bark_dead", sides=5,
             colfn=lambda f_, th, co: C("#a8a094"), cap1="broken", rng=rng)
    return m


def gen_stump(rng, v, broken=False):
    m = M()
    r = rng.uniform(0.28, 0.5)
    hgt = rng.uniform(0.35, 0.7) if not broken else rng.uniform(0.8, 2.0)
    pts = [Vector((0, 0, -0.2)), Vector((0, 0, hgt * 0.3)), Vector((0, 0, hgt * 0.7)), Vector((0, 0, hgt))]
    bark = rng.choice(["bark_oak", "bark_pine"]) if not broken else rng.choice(["bark_dead", "bark_oak"])
    tube(m, pts, [r * 1.15, r, r * 0.97, r * 0.95], bark, sides=12,
         colfn=bark_col(rng, "#d8d0c4", moss=0.7, base_dark=0.5, height=hgt * 3), rfn=flare(5, 1.3, rng, 2),
         cap1="broken" if broken else "flat", rng=rng)
    add_roots(m, rng, Vector((0, 0, 0.05)), r, rng.randint(3, 6), reach=r * 4)
    return m


def add_roots(m, rng, centre, r, count, reach=1.5, bark="bark_oak"):
    for k in range(count):
        az = k * math.tau / count + rng.uniform(-0.3, 0.3)
        d = Vector((math.cos(az), math.sin(az), -0.25))
        bp = path(centre, d, reach * rng.uniform(0.6, 1.1), 6, rng, wobble=0.18)
        for i, p in enumerate(bp):
            p.z = min(p.z, 0.08 * (1 - i / len(bp))) - 0.02 * i
        rr = r * rng.uniform(0.25, 0.4)
        tube(m, bp, taper(len(bp), rr, rr * 0.15), bark, sides=6, colfn=lambda f, th, co: C("#a89888", 0.8 + 0.2 * f))


def gen_roots(rng, v):
    """Exposed surface roots, mostly flat on the ground – for paths and tree feet."""
    m = M()
    count = rng.randint(3, 6)
    for k in range(count):
        start = Vector((rng.gauss(0, 0.6), rng.gauss(0, 0.6), 0.0))
        az = rng.uniform(0, math.tau)
        bp = path(start, (math.cos(az), math.sin(az), 0), rng.uniform(1.5, 3.2), 9, rng, wobble=0.22)
        for i, p in enumerate(bp):
            p.z = 0.02 + 0.04 * math.sin(i * 1.3 + k)
        rr = rng.uniform(0.07, 0.15)
        tube(m, bp, taper(len(bp), rr, rr * 0.25), "bark_oak", sides=6,
             colfn=lambda f, th, co: C("#9a8a78", 0.7 + 0.3 * f))
        for j in (3, 5, 7):
            if rng.random() < 0.5:
                sd = rotate_towards((bp[j + 1] - bp[j]).normalized(), None, 0.8, rng)
                sd.z = 0
                sp = path(bp[j], sd, rng.uniform(0.4, 1.0), 4, rng, wobble=0.3)
                for p in sp:
                    p.z = 0.02
                tube(m, sp, taper(len(sp), rr * 0.5, rr * 0.1), "bark_oak", sides=4,
                     colfn=lambda f, th, co: C("#9a8a78", 0.8))
    return m


def gen_branch(rng, v):
    m = M()
    az = rng.uniform(0, math.tau)
    L = rng.uniform(1.2, 2.6)
    bp = path(Vector((0, 0, 0.05)), (math.cos(az), math.sin(az), 0), L, 6, rng, wobble=0.15)
    for p in bp:
        p.z = 0.05
    r = rng.uniform(0.04, 0.08)
    tube(m, bp, taper(len(bp), r, r * 0.2), "bark_dead", sides=6, colfn=lambda f, th, co: C("#b0a898"),
         cap0="broken", rng=rng)
    for j in (2, 3, 4, 5):
        if rng.random() < 0.7:
            sd = rotate_towards((bp[j + 1] - bp[j]).normalized(), None, rng.uniform(0.5, 1.0), rng)
            sd.z = abs(sd.z) * 0.5
            sp = path(bp[j], sd, L * rng.uniform(0.2, 0.4), 3, rng, wobble=0.2)
            tube(m, sp, [r * 0.45, r * 0.3, r * 0.2, r * 0.1], "bark_dead", sides=4, colfn=lambda f, th, co: C("#b0a898"))
    return m


# ================================================================ catalogue

def catalogue():
    """(name, category, generator, variant count). Categories map to the game's
    prop categories in tools/render/render_assets.gd."""
    cat = [
        ("spruce", "tree", lambda r, v: gen_spruce(r, v, "spruce"), 7),
        ("fir", "tree", lambda r, v: gen_spruce(r, v, "fir"), 5),
        ("pine", "tree", gen_pine, 6),
        ("oak", "tree", lambda r, v: gen_broadleaf(r, v, ["green", "deep", "green", "olive", "deep", "green"][v % 6]), 6),
        ("beech", "tree", lambda r, v: gen_broadleaf(r, v, ["yellow", "green", "olive", "green"][v % 4], "broadleaf_round"), 4),
        ("autumn", "tree", lambda r, v: gen_broadleaf(r, v, ["autumn", "rust", "autumn", "yellow"][v % 4]), 4),
        ("birch", "tree", gen_birch, 5),
        ("snag", "tree", gen_snag, 6),
        ("twisted", "tree", gen_twisted, 5),
        ("sapling_conifer", "bush", gen_sapling_conifer, 4),
        ("sapling", "bush", gen_sapling_broad, 4),
        ("bush", "bush", gen_bush, 7),
        ("berry_bush", "bush", gen_berry_bush, 3),
        ("dead_bush", "bush", gen_dead_bush, 3),
        ("juniper", "bush", gen_juniper, 3),
        ("fern", "bush", gen_fern, 7),
        ("grass_tall", "plant", lambda r, v: gen_grass(r, v, True), 5),
        ("grass", "plant", lambda r, v: gen_grass(r, v, False), 4),
        ("grass_dry", "plant", lambda r, v: gen_grass(r, v, True, dry=True), 3),
        ("dock", "plant", lambda r, v: gen_ground_plant(r, v, "plant_leaves", "plant", (0.35, 0.6), (4, 7), (0.3, 0.8)), 3),
        ("clover", "plant", lambda r, v: gen_ground_plant(r, v, "clover", "plant", (0.25, 0.4), (4, 7), (0.0, 0.2)), 3),
        ("ivy", "plant", lambda r, v: gen_ground_plant(r, v, "ivy", "deep", (0.5, 0.9), (3, 5), (-0.1, 0.1)), 3),
        ("flowers", "plant", gen_flowers, 8),
        ("mushrooms", "decor", gen_mushrooms, 8),
        ("boulder", "rock", gen_boulder, 8),
        ("boulder_large", "rock", gen_boulder_large, 5),
        ("rock_tall", "rock", gen_rock_tall, 4),
        ("rock_cluster", "rock", gen_rock_cluster, 5),
        ("slab", "ground", gen_slab, 5),
        ("stones", "ground", gen_stones, 5),
        ("mossy_stone", "decor", gen_mossy_stone, 4),
        ("log", "structure", gen_log, 6),
        ("stump", "structure", lambda r, v: gen_stump(r, v), 4),
        ("stump_broken", "structure", lambda r, v: gen_stump(r, v, broken=True), 5),
        ("roots", "ground", gen_roots, 6),
        ("branch", "ground", gen_branch, 5),
    ]
    out = []
    for name, category, fn, count in cat:
        for v in range(count):
            out.append(("%s_%02d" % (name, v + 1), category, fn, v))
    return out


# ================================================================ build + export

def save_png(path, arr):
    h, w = arr.shape[:2]
    img = bpy.data.images.new("tmp_save", w, h, alpha=True)
    img.pixels.foreach_set(np.ascontiguousarray(arr[::-1], dtype=np.float32).ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def export(ob):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, ob.name + ".gltf"), export_format="GLTF_SEPARATE",
                              export_texture_dir="textures", use_selection=True, export_apply=True,
                              export_vertex_color="MATERIAL", export_normals=True, export_yup=True,
                              export_extras=False, export_cameras=False, export_lights=False)


def build(only=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(OUT, exist_ok=True)
    coll = bpy.data.collections.new("Wildwood")
    bpy.context.scene.collection.children.link(coll)
    layout_x = {}
    rows = {}
    stats = []
    t0 = time.time()
    for name, category, fn, v in catalogue():
        if only and not any(name.startswith(o) for o in only):
            continue
        rng = random.Random(zlib.crc32(("wildwood-" + name).encode()))
        m = fn(rng, v)
        ob = m.object(name, coll)
        export(ob)
        tris = sum(len(f[0]) - 2 for f in m.faces)
        stats.append((name, tris))
        # lay out in rows by family for the .blend
        family = name.rsplit("_", 1)[0]
        if family not in rows:
            rows[family] = len(rows)
        x = layout_x.get(family, 0.0)
        ob.location = (x, rows[family] * -14.0, 0)
        layout_x[family] = x + 12.0
        print("  %-22s %6d tris" % (name, tris))
    print("Built %d assets, %d tris, %.1fs" % (len(stats), sum(s[1] for s in stats), time.time() - t0))
    # name -> game prop category, read by the render tool (merged, so only= builds keep the rest)
    cat_path = os.path.join(OUT, "catalog.json")
    cat = json.load(open(cat_path)) if os.path.exists(cat_path) else {}
    for name, category, fn, v in catalogue():
        if os.path.exists(os.path.join(OUT, name + ".gltf")):
            cat[name] = category
    with open(cat_path, "w") as fh:
        json.dump(dict(sorted(cat.items())), fh, indent=1)
    if not MODE3D:
        bpy.ops.wm.save_as_mainfile(filepath=BLEND)


def run_cli():
    global MODE3D, OUT, TEX_DIR
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "3d" in argv:  # -> assets/source_models/wildwood_3d (own copy of the model textures)
        MODE3D = True
        OUT = os.path.join(PROJECT, "assets", "source_models", "wildwood_3d")
        TEX_DIR = os.path.join(OUT, "textures")
        argv = [a for a in argv if a != "3d"]
    only = None
    for a in argv:
        if a.startswith("only="):
            only = a[5:].split(",")
    if "textures" in argv or not os.path.exists(os.path.join(TEX_DIR, "foliage.png")):
        print("Textures ...")
        T.generate(save_png, TEX_DIR, GROUND_DIR)
    if "models" in argv or not argv or only:
        build(only)


if __name__ == "__main__":
    run_cli()

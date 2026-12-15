"""Object sets for the forest's small locations (Content Bible chapter 13), next to the goblin camp's gob_* set:

  wolf_*    Wolf Territory         den, howling rock, kills, bones, clawed tree, warning post, traps, lair
  anc_*     Ancient Ruins          gate, colonnade, statues, obelisks, altar, stairs, tombs, braziers, paving, rubble
  cave_*    Forest Cave            entrance, rock walls, arch, stalagmites, mine timbers, rails, cart, webs, eggs
  shrine_*  Ancient Forest Shrine  heart tree, gate, altar, monoliths, dais, thorn roots, blight pods, lanterns, offerings

Built from the Wildwood kit's own granite, cut stone, bark, hide and foliage, so they sit in the same forest. Own signs
glow teal (the old people), crimson marks the corruption of the shrine. Fronts face -Y (= Godot +Z).

  Blender -b --factory-startup --python tools/blender/locations.py -- [only=wolf_,anc_gate]
-> assets/source_models/wildwood/<family>_<nn>.gltf (+ catalog.json)"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import goblin_camp as G  # noqa: E402  (sets W up for the 3D kit: hide, cloth, bone)
import resources3d as R  # noqa: E402
import wildwood as W  # noqa: E402
from goblin_camp import bone_stick, grass_foot, hide_col, rope, sheet, skull, stake  # noqa: E402
from wildwood import C, M, UP, card, facing, leafc, mixc, mulc, path, rand_unit, smooth01, taper, tube  # noqa: E402
from wildwood_build import _bm_box, _bm_cyl, ivy, log_between, log_col, place, stone_course_block, weathered  # noqa: E402

R.OWN.update({
    "glow_blight": ("detail", False, 0.0, 0.5, "#c00c1c", 0.75),
    "glow_flame": ("detail", False, 0.0, 0.5, "#ff9a30", 2.2),
    "glow_ancient": ("detail", False, 0.0, 0.2, "#1cb89c", 0.6),
    "metal_rust": ("detail", False, 0.55, 0.6, None, 0),
})
X, Y = Vector((1, 0, 0)), Vector((0, 1, 0))
OLD = "#c4c6c8"
BLIGHT, BLIGHT_D = C("#94101c"), C("#3a0c14")
DEAD = "#6c625a"


# ================================================================ building blocks

def rot(x=0.0, y=0.0, z=0.0):
    return Matrix.Rotation(z, 3, "Z") @ Matrix.Rotation(y, 3, "Y") @ Matrix.Rotation(x, 3, "X")


def rock(m, rng, size, at=(0, 0, 0), moss=0.5, tilt=None, subdiv=3, tint="#b4bcc4", cuts=6, dark=None):
    """The kit's broken granite, tilted as wanted; dark(co) -> 0..1 takes the light away (inside a cave)."""
    bm = W.rock_bm(rng, size, cuts=cuts, subdiv=subdiv)
    t = (tilt or Matrix.Identity(3)) @ Matrix.Rotation(rng.uniform(-0.25, 0.25) + rng.choice([0, math.pi]), 3, "Z")
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(at)) @ t.to_4x4(), verts=bm.verts)
    bm.normal_update()
    col = W.rock_colour(rng, moss, tint)
    m.add_bm(bm, "granite", W.box_uv(2.2), (lambda co, n: mulc(col(co, n), 1 - dark(co))) if dark else col, sharp=math.radians(28))
    bm.free()


def block(m, rng, c, half, moss=0.5, rz=0.0, tilt=0.0):
    """One big cut stone with worn corners."""
    place(m, _bm_box(half, min(0.07, min(half) * 0.4), 2, 0.02, rng), "stone_block", c, (tilt, rng.uniform(-0.015, 0.015), rz), W.rock_colour(rng, moss, tint=OLD), uv=1.1, sharp=math.radians(40))


def drum(m, rng, at, r, h, moss=0.5, r2=None, tilt=(0, 0, 0), sides=14):
    """Round cut stone (steps, basins, dais)."""
    bm = _bm_cyl(r, h, sides, r if r2 is None else r2, min(0.05, h * 0.25))
    seed = Vector((rng.uniform(0, 50), 0, 0))
    for v in bm.verts:
        v.co += Vector((v.co.x, v.co.y, 0)).normalized() * noise.noise(v.co * 2.5 + seed) * 0.05
    place(m, bm, "stone_block", at, tilt, W.rock_colour(rng, moss, tint=OLD), uv=1.3, sharp=math.radians(40))


def sign(m, rng, at, n, size, up=UP, blight=False):
    """One glowing sign of the old people on a face with normal n."""
    n = Vector(n).normalized()
    right = Vector(up).cross(n).normalized()
    k = len(m.faces)
    R.glyph(m, rng, Vector(at) + n * 0.02, right, n.cross(right), n, size * 0.78, size * 0.1)
    if blight:
        infect(m, k)


def infect(m, start=0):
    for i in range(start, len(m.faces)):
        f = m.faces[i]
        if f[3] == "glow_rune":
            m.faces[i] = (f[0], f[1], (BLIGHT,) * len(f[2]), "glow_blight", f[4])


def mound(m, rng, w, h, depth, thick, closed=True, deep=None, seg=26, rows=14, moss=0.65):
    """A hill of broken rock with a real hollow inside: mouth at -Y, walkable; closed = it ends in the dark."""
    seed = Vector((rng.uniform(0, 99), rng.uniform(0, 99), 0))

    def rough(co, out, k):
        co = co + out * (noise.noise(co * 0.55 + seed) * 0.8 + abs(noise.noise(co * 1.2 + seed)) * 0.75 - 0.2) * k
        q = round((co.z + noise.noise(co * 0.5 + seed) * 0.2) / 0.42) * 0.42
        co.z += (q - co.z) * 0.45
        return co + rand_unit(rng) * 0.045 * k
    deep = deep or depth * 0.85
    inner, outer = [], []
    for j in range(rows + 1):
        t = j / rows
        ki = (1 - 0.45 * t ** 2) if closed else 1 + 0.12 * math.sin(t * math.pi)
        ko = math.sqrt(max(0.0, 1 - (t * 0.97) ** 3)) if closed else 1 - 0.25 * abs(2 * t - 1) ** 3
        a_, b_ = [], []
        for i in range(seg + 1):
            a = math.pi * i / seg
            o = Vector((math.cos(a), 0, math.sin(a)))
            flat = abs(math.cos(a)) ** 0.75 * (1 if math.cos(a) > 0 else -1)
            p = Vector((flat * w * ki, -depth / 2 + deep * t, max(0.0, math.sin(a)) ** 0.8 * h * ki - 0.15))
            a_.append(rough(p, o, 0.3 * min(1, thick)))
            q = Vector((math.cos(a) * (w + thick * 1.25) * max(ko, 0.12), -depth / 2 + 0.35 * thick * math.sin(a) + (depth - 0.2) * t, math.sin(a) * (h + thick) * ko - 0.25))
            b_.append(rough(q, o, min(1.0, thick) * 1.1))
        inner.append(a_)
        outer.append(b_)
    bm = bmesh.new()
    grid = lambda g: [[bm.verts.new(p) for p in row] for row in g]  # noqa: E731
    gi, go = grid(inner), grid(outer)
    inside = set()
    for j in range(rows):
        for i in range(seg):
            inside.add(bm.faces.new((gi[j][i], gi[j][i + 1], gi[j + 1][i + 1], gi[j + 1][i])))
            bm.faces.new((go[j][i], go[j + 1][i], go[j + 1][i + 1], go[j][i + 1]))
    for i in range(seg):
        bm.faces.new((gi[0][i], go[0][i], go[0][i + 1], gi[0][i + 1]))
        if closed:
            continue
        bm.faces.new((gi[rows][i], gi[rows][i + 1], go[rows][i + 1], go[rows][i]))
    if closed:
        bm.faces.new(gi[rows])
        bm.faces.new(go[rows][::-1])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
    for v in bm.verts:
        v.co += Vector((noise.noise(v.co * 2.6 + seed), noise.noise(v.co * 2.6 - seed), noise.noise(v.co * 2.6 + seed * 2))) * 0.09 * min(1, thick)
    bm.normal_update()
    rockc = W.rock_colour(rng, moss)

    def col(co, n):
        c = rockc(co, n)
        rel = (co.x / (w * 1.12)) ** 2 + ((co.z + 0.15) / (h * 1.12)) ** 2
        t = (co.y + depth / 2) / deep
        if rel < 1 and t > 0.02:
            wet = mulc(mixc(c, C("#4c5258"), 0.5), 0.75)
            c = mulc(wet, (1 - 0.97 * smooth01(t * 1.5)) if closed else 0.6)
        return c
    m.add_bm(bm, "granite", W.box_uv(2.2), col, sharp=math.radians(24))
    bm.free()
    return outer


def hit(m, p, d):
    """Where a ray meets what is already built, and the surface there: plants and roots must sit on the rock."""
    tree = BVHTree.FromPolygons(m.verts, [f[0] for f in m.faces])
    at, n, _, _ = tree.ray_cast(Vector(p), Vector(d).normalized())
    return (at, n) if at else (Vector(p), UP)


def beast(m, rng, at, s=1.0, look=Vector((0, -1, 0)), tilt=0.0, fangs=True):
    """Skull of a wolf or a deer: narrow, with a long muzzle, eye holes on the sides and fangs."""
    at, look = Vector(at), Vector(look)
    r3 = Matrix.Rotation(math.atan2(look.x, -look.y), 3, "Z") @ Matrix.Rotation(tilt, 3, "X")
    tr = lambda p: at + r3 @ (Vector(p) * s)  # noqa: E731
    prof = ((0.15, 0.02, 0.04, 0.05), (0.12, 0.02, 0.075, 0.075), (0.05, 0.025, 0.1, 0.092), (-0.03, 0.015, 0.112, 0.085), (-0.09, 0.0, 0.085, 0.07), (-0.16, -0.015, 0.052, 0.05), (-0.25, -0.025, 0.042, 0.042), (-0.32, -0.032, 0.036, 0.034), (-0.345, -0.034, 0.02, 0.02))
    rings = []
    for y, z, w, h in prof:
        ring_ = []
        for k in range(13):
            a = k * math.tau / 12
            p = Vector((math.cos(a) * w, y, z + math.sin(a) * h))
            eye = math.exp(-(((abs(p.x) - 0.095) / 0.035) ** 2 + ((y + 0.055) / 0.045) ** 2 + ((p.z - 0.03) / 0.032) ** 2))
            nose = math.exp(-((p.x / 0.02) ** 2 + ((y + 0.33) / 0.03) ** 2 + ((p.z + 0.005) / 0.03) ** 2))
            p.x *= 1 - 0.3 * eye
            c = mixc(mulc(C(G.BONE), 0.62 + 0.3 * smooth01((p.z + 0.07) / 0.12) + 0.12 * noise.noise(p * 14)), C("#140e0a"), min(1, 1.25 * eye + nose))
            ring_.append((m.v(tr(p)), (r3 @ Vector((math.cos(a) * h, 0, math.sin(a) * w))).normalized(), (k / 12, y * 2), c))
        rings.append(ring_)
    for a, b in zip(rings, rings[1:]):
        for k in range(12):
            q = (a[k], a[k + 1], b[k + 1], b[k])
            m.face([x[0] for x in q], [x[2] for x in q], [x[3] for x in q], "bone", [x[1] for x in q])
    bone = lambda f, th, co: mulc(C(G.BONE), 0.75)  # noqa: E731
    for sx in (-1, 1):
        tube(m, [tr((sx * 0.085, 0.05, -0.035)), tr((sx * 0.125, -0.03, -0.02)), tr((sx * 0.07, -0.12, -0.025))], [0.015 * s] * 3, "bone", sides=5, colfn=bone)  # cheek bone
        tube(m, [tr((sx * 0.075, 0.06, -0.06)), tr((sx * 0.06, -0.06, -0.105)), tr((sx * 0.03, -0.29, -0.095))], [0.022 * s, 0.018 * s, 0.013 * s], "bone", sides=5, colfn=bone, cap1="flat", cap_mat="bone")  # jaw
        if fangs:
            tube(m, [tr((sx * 0.027, -0.3, -0.05)), tr((sx * 0.03, -0.315, -0.08)), tr((sx * 0.028, -0.3, -0.11))], [0.011 * s, 0.009 * s, 0.001], "bone", sides=5, colfn=lambda f, th, co: C("#e8dcc0"))
            tube(m, [tr((sx * 0.026, -0.28, -0.09)), tr((sx * 0.032, -0.29, -0.045))], [0.009 * s, 0.001], "bone", sides=5, colfn=lambda f, th, co: C("#e8dcc0"))


def greens(m, rng, spots, ivies=0):
    """Ferns and grass in the cracks of something big."""
    for p in spots:
        p = Vector(p)
        for k in range(6):
            a = k * math.tau / 6 + rng.uniform(-0.3, 0.3)
            o = Vector((math.cos(a), math.sin(a), 0.9)).normalized()
            card(m, p, o, rand_unit(rng), rng.uniform(0.45, 0.75), 0.34, "fern", leafc("fern", rng), normal=(UP + o).normalized(), sag=(0, 0, -0.35), segs=2, face=facing(UP, rng))
    for p in spots[:ivies]:
        ivy(m, rng, p, 0.5, 5)


def claws(m, at, right, up, n, size, col=C("#b8a488")):
    """Four long parallel gashes."""
    at, right, up, n = Vector(at), Vector(right).normalized(), Vector(up).normalized(), Vector(n).normalized()
    for k in range(4):
        o = at + right * (k - 1.5) * size * 0.24
        L = size * (1.0 - 0.16 * abs(k - 1.3))
        pts = [o + up * L * (0.5 - t) + right * math.sin(t * 2.4) * size * 0.16 + n * 0.02 for t in (0, 0.25, 0.5, 0.75, 1)]
        tube(m, pts, [0.004, size * 0.04, size * 0.05, size * 0.035, 0.003], "detail", sides=5, colfn=lambda f, th, co: mixc(C("#2a1c12"), col, smooth01(math.cos(th) * 0.9 + 0.3)))


def ribs(m, rng, at, yaw, s, n=7, red=0.4):
    """A picked carcass lying on its belly: spine, arched ribs, hip."""
    tr = lambda p: Vector(at) + Matrix.Rotation(yaw, 3, "Z") @ (Vector(p) * s)  # noqa: E731
    col = lambda f, th, co: mixc(mulc(C(G.BONE), 0.85), C("#6c1c14"), red * smooth01(noise.noise(co * 5) * 1.5 + 0.35))  # noqa: E731
    tube(m, [tr((0, y, 0.62 + 0.06 * math.sin(y * 3))) for y in (-0.85, -0.5, -0.1, 0.3, 0.7, 1.0)], [0.03 * s, 0.045 * s, 0.05 * s, 0.05 * s, 0.045 * s, 0.02 * s], "bone", sides=6, colfn=col, cap0="flat", cap1="flat", cap_mat="bone")
    for k in range(n):
        y = -0.45 + k * 0.17
        w = 0.36 * math.sin(math.pi * (0.28 + 0.55 * k / n)) + 0.04
        for sx in (-1, 1):
            end = 1.0 if rng.random() > 0.25 else 0.55
            tube(m, [tr((sx * w * math.sin(math.pi * 0.92 * t * end), y - 0.08 * t, 0.62 - 0.56 * (1 - math.cos(math.pi * 0.5 * t * end)) - 0.04 * t)) for t in (0, 0.25, 0.5, 0.75, 1)],
                 [0.024 * s, 0.026 * s, 0.024 * s, 0.018 * s, 0.008 * s], "bone", sides=5, colfn=col, cap1="flat", cap_mat="bone")
    for sx in (-1, 1):
        bone_stick(m, rng, tr((sx * 0.1, 0.85, 0.5)), tr((sx * 0.4, 1.15, 0.06)), 0.03 * s)


def antlers(m, rng, at, yaw, s):
    r3 = Matrix.Rotation(yaw, 3, "Z")
    for sx in (-1, 1):
        pts = [Vector(at) + r3 @ (Vector(p) * s) for p in ((sx * 0.06, 0, 0.08), (sx * 0.2, 0.1, 0.24), (sx * 0.36, 0.08, 0.46), (sx * 0.34, -0.06, 0.7))]
        col = lambda f, th, co: mixc(C("#5a4632"), C("#c0ac88"), f)  # noqa: E731
        tube(m, pts, [0.032 * s, 0.026 * s, 0.02 * s, 0.005 * s], "bone", sides=6, colfn=col)
        for i, d in ((1, (sx * 0.05, -0.22, 0.14)), (2, (sx * 0.08, -0.18, 0.18)), (2, (sx * 0.2, 0.06, 0.14))):
            tube(m, [pts[i], pts[i] + r3 @ (Vector(d) * s)], [0.018 * s, 0.003], "bone", sides=5, colfn=col)


def gnarl(m, rng, pts, r0, r1, col=DEAD, sides=10, moss=0.35, lobes=0.16, cap=None):
    """Thick twisted dead wood along a path, fluted like an old trunk."""
    ph = rng.uniform(0, 6)
    bark = W.bark_col(rng, col, moss=moss, base_dark=0.6, height=8)
    tube(m, pts, taper(len(pts), r0, r1), "bark_dead", sides=sides, colfn=bark, cap1=cap, rng=rng, rfn=lambda i, th: 1 + lobes * math.sin(th * 3 + i * 0.35 + ph) + lobes * 0.5 * math.sin(th * 5 - i * 0.5))


def creep(m, rng, pts, r, off):
    """A glowing vein of the blight winding on a trunk."""
    q = [p + o for p, o in zip(pts, off)]
    fine = []
    for a, b, c, d in zip([q[0]] + q, q, q[1:], q[2:] + [q[-1]]):  # smooth, and swelling and fading as it goes
        for t in (0, 0.25, 0.5, 0.75):
            fine.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    q = fine + [q[-1]]
    n = len(q) - 1
    tube(m, q, [r * max(0.06, 0.45 + 0.9 * noise.noise(p * 1.9)) * min(1, 6 * i / n + 0.1, 6 * (n - i) / n + 0.1) for i, p in enumerate(q)], "glow_blight", sides=5, colfn=lambda f, th, co: mixc(BLIGHT_D, BLIGHT, 0.5 + 0.5 * noise.noise(co * 3)))


def thorn_root(m, rng, start, yaw, length, height, r, vein=True, thorns=8):
    """A root that breaks out of the ground, arches and dives back, set with thorns."""
    d = Vector((math.cos(yaw), math.sin(yaw), 0))
    side = Vector((-d.y, d.x, 0))
    n = 12
    w = rng.uniform(-0.5, 0.5)
    pts = [Vector(start) + d * length * t / n + side * math.sin(t / n * 5) * w * length * 0.18 + UP * (height * math.sin(math.pi * t / n) ** 0.8 - 0.18) for t in range(n + 1)]
    gnarl(m, rng, pts, r, r * 0.45, "#54493f", 8, 0.15)
    for k in range(thorns):
        i = rng.randint(2, n - 2)
        o = (rand_unit(rng) + UP * 0.7).normalized()
        a = pts[i] + o * r * 0.5
        tube(m, [a, a + o * r * 1.5 + d * r * 0.3, a + o * r * 2.6 + d * r * 1.0], [r * 0.32, r * 0.18, 0.004], "bark_dead", sides=5, colfn=lambda f, th, co: mixc(C("#3c332c"), C("#a08c70"), f))
    if vein:
        creep(m, rng, pts[1:-1], r * 0.2, [side * math.sin(i * 0.9) * r * 0.8 + UP * r * 0.75 for i in range(n - 1)])


def lantern(m, rng, at, s=1.0, mat="glow_flame", col="#ffcf80"):
    """Small hanging iron lantern."""
    at = Vector(at)
    R.ball(m, at, 0.07 * s, C(col), mat, 1.4, 2)
    for k in range(4):
        a = k * math.tau / 4 + 0.4
        o = Vector((math.cos(a), math.sin(a), 0)) * 0.1 * s
        tube(m, [at + o - UP * 0.13 * s, at + o * 1.1, at + o + UP * 0.13 * s], [0.011 * s] * 3, "metal_rust", sides=4, colfn=lambda f, th, co: C("#4a3428"))
    for z, r, h in ((-0.15, 0.125, 0.035), (0.15, 0.135, 0.035), (0.2, 0.07, 0.07)):
        place(m, _bm_cyl(r * s, h * s, 8, r * s * 0.7, 0.004), "metal_rust", at + UP * z * s, col=C("#4c382c"))


def candle(m, rng, at, h, r=0.035):
    at = Vector(at)
    place(m, _bm_cyl(r, h, 8, r * 0.85, 0.006), "detail", at + UP * h / 2, (rng.uniform(-0.05, 0.05), 0, 0), lambda co, n: mixc(C("#8c7a58"), C("#d8ccaa"), smooth01((co.z - at.z) / h)))
    R.ball(m, at + UP * (h + 0.035), 0.016, C("#ffd890"), "glow_flame", 2.0, 1)


# ================================================================ Wolf Territory

def gen_wolf_den(rng, v):
    """Low hollow under broken rock, an uprooted tree lying across it, bones before the mouth."""
    m = M()
    mound(m, rng, 1.3, 1.45, 4.6, 1.15, moss=0.7)
    for x, y, s, t in ((-2.6, -1.5, 1.0, 0.3), (2.5, -1.7, 1.15, -0.2), (-1.9, -2.5, 0.5, 0), (2.0, -2.8, 0.42, 0.2), (0.2, 1.0, 1.1, 0.1), (-2.9, 0.8, 0.9, -0.1)):
        rock(m, rng, (s * 1.25, s, s * 0.9), (x, y, 1.6 if x == 0.2 else 0), 0.7, rot(y=t))
    trunk = [Vector(p) for p in ((-3.6, 0.2, 2.05), (-2.0, -0.35, 2.55), (-0.3, -0.75, 2.85), (1.4, -1.0, 2.75), (2.6, -1.15, 2.45))]
    gnarl(m, rng, trunk, 0.24, 0.36, "#8c8276", 10, 0.6, 0.1)
    for k in range(9):  # its roots claw down round the mouth
        a = k * math.tau / 9
        d = Vector((1.0, -0.3 + math.cos(a) * 0.9, math.sin(a) * 0.9 - 0.2))
        bp = path(trunk[-1], d, rng.uniform(1.0, 2.1), 7, rng, 0.2, gravity=0.35)
        tube(m, bp, taper(8, 0.14, 0.015), "bark_dead", sides=6, colfn=lambda f, th, co: C("#8a7c6c", 0.75 + 0.25 * f))
    for x, long, thick in ((-1.15, 6, 0.04), (-0.62, 9, 0.06), (-0.3, 5, 0.035), (0.25, 8, 0.05), (0.55, 6, 0.03), (1.05, 9, 0.065)):
        bp = []
        for i in range(long):
            z = 2.75 - i * 0.16
            p, n = hit(m, (x + 0.09 * math.sin(i * 1.1 + x * 7) + 0.07 * noise.noise(Vector((x * 5, i * 0.7, 0))) * i, -6, z), Y)
            bp.append(p - Y * 0.03 if p.y > -5 and (not bp or abs(p.y - bp[-1].y) < 0.6) else bp[-1] - UP * 0.15 - Y * 0.02)
        tube(m, bp, taper(long, thick, 0.008), "bark_dead", sides=5, colfn=lambda f, th, co: C("#7a6c5c"))
    beast(m, rng, (-0.9, -2.75, 0.08), 1.3, Vector((-0.3, -1, 0)).normalized(), tilt=0.15)
    for k in range(7):
        p = Vector((rng.uniform(-1.3, 1.3), rng.uniform(-3.4, -2.3), 0.03))
        bone_stick(m, rng, p, p + Vector((rng.uniform(-0.4, 0.4), rng.uniform(-0.3, 0.3), 0.02)), rng.uniform(0.016, 0.026))
    p, n = hit(m, (1.75, -6, 0.95), Y)
    claws(m, p, X, UP + X * 0.3, n, 0.55)
    greens(m, rng, [hit(m, (x, y, 6), -UP)[0] for x, y in ((-1.7, -1.5), (1.6, -1.3), (0.5, -1.2), (-0.6, -1.9), (-3.0, 0.1), (2.6, -0.4))] + [Vector((-2.7, -2.7, 0)), Vector((2.9, -2.9, 0))], 4)
    grass_foot(m, rng, [(-2.2, -2.8, 0), (2.4, -3.0, 0), (3.2, -1.0, 0), (-3.4, -0.6, 0)], 26, 0.5)
    return m


def gen_wolf_howl(rng, v):
    """Howling rock: a long slab jutting out over the clearing, the pack's mark clawed into it."""
    m = M()
    rock(m, rng, (2.9, 1.25, 0.62), (0.55, 0, 1.0), 0.55, rot(y=-0.36), 4, cuts=3)
    rock(m, rng, (1.7, 1.5, 1.25), (-1.4, 0.1, 0), 0.75)
    rock(m, rng, (1.0, 1.2, 1.35), (0.5, 0.25, 0), 0.6)
    rock(m, rng, (0.8, 0.7, 0.55), (0.6, -1.35, 0), 0.8)
    rock(m, rng, (0.55, 0.5, 0.4), (-2.6, -0.95, 0), 0.8)
    rock(m, rng, (0.4, 0.35, 0.25), (1.7, -0.9, 0), 0.6)
    beast(m, rng, (-0.35, -1.55, 0.1), 1.2, Vector((0.3, -1, 0)).normalized(), tilt=0.2)
    bone_stick(m, rng, (-0.9, -1.75, 0.03), (-0.5, -1.95, 0.05), 0.024)
    greens(m, rng, [(-2.3, -0.8, 0.5), (-0.4, -1.2, 0.35), (-1.9, 0.7, 1.1), (1.4, 0.7, 0.2)], 2)
    grass_foot(m, rng, [(-1.4, -1.4, 0), (1.3, -1.2, 0), (-2.9, 0, 0), (0.6, 1.4, 0)], 22, 0.5)
    return m


def gen_wolf_kill(rng, v):
    """What the pack left: a stag's ribs, or two smaller ones torn apart."""
    m = M()
    if v == 0:
        ribs(m, rng, (0, 0.1, 0), 0.5, 1.25, 8)
        beast(m, rng, (0.95, -1.15, 0.14), 1.5, Vector((0.6, -1, 0)).normalized(), tilt=0.15, fangs=False)
        antlers(m, rng, (0.95, -1.12, 0.17), 0.55, 1.15)
    else:
        ribs(m, rng, (-0.5, 0.2, -0.05), -0.7, 0.9, 6, 0.6)
        ribs(m, rng, (0.8, -0.3, -0.1), 1.5, 0.7, 5, 0.3)
        beast(m, rng, (-0.3, -0.95, 0.08), 1.0, Vector((-0.5, -1, 0)).normalized(), tilt=0.4)
    # a rag of the hide
    cx = Vector((-0.75, -0.6, 0.0)) if v == 0 else Vector((0.1, 0.6, 0))
    grid = [[cx + Vector(((i - 2) * 0.24 + rng.uniform(-0.05, 0.05), (j - 2) * 0.2 + rng.uniform(-0.05, 0.05), 0.05 + 0.07 * noise.noise(Vector((i, j, v)) * 0.7) + 0.05 * math.sin(i * 1.7))) for i in range(5)] for j in range(5)]
    sheet(m, grid, "hide", hide_col(rng, "#b09070", dirt=0.2), 0.8, outward=lambda c: UP, back=C("#5c2c20"), skip=lambda i, j: (i, j) in ((0, 0), (3, 3), (0, 3)))
    for k in range(6):
        p = Vector((rng.gauss(0, 0.8), rng.gauss(-0.1, 0.8), 0.03))
        bone_stick(m, rng, p, p + Vector((rng.uniform(-0.35, 0.35), rng.uniform(-0.3, 0.3), 0.03)), 0.02)
    grass_foot(m, rng, [(0, 0, 0), (0.8, 0.6, 0), (-0.9, 0.5, 0)], 14, 0.5)
    return m


def gen_wolf_bones(rng, v):
    m = M()
    for k in range(9 + v * 4):
        p = Vector((rng.gauss(0, 0.5), rng.gauss(0, 0.45), 0.03 + 0.02 * rng.random()))
        d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0.06)).normalized()
        bone_stick(m, rng, p, p + d * rng.uniform(0.22, 0.48), rng.uniform(0.014, 0.026))
    for k in range(1 + v):
        beast(m, rng, (rng.gauss(0, 0.35), rng.gauss(0, 0.3), 0.07), rng.uniform(0.85, 1.25), Vector((rng.uniform(-1, 1), -1, 0)).normalized(), tilt=rng.uniform(-0.2, 0.4))
    if v == 2:
        ribs(m, rng, (0.2, 0.3, -0.12), 1.0, 0.75, 6, 0.1)
    grass_foot(m, rng, [(0, 0, 0)], 8, 0.7)
    return m


def gen_wolf_tree(rng, v):
    """Marking tree: a broken dead trunk scratched bare as high as a wolf can reach."""
    m = M()
    h = 3.4 + v * 1.2
    pts = W.trunk_path(rng, h, lean=0.06, segs=8, sink=0.25)
    tube(m, pts, taper(9, 0.4, 0.27), "bark_oak", sides=12, colfn=W.bark_col(rng, "#9a9086", moss=0.6, base_dark=0.5, height=h), rfn=W.flare(5, 1.1, rng, 2), cap1="broken", rng=rng)
    W.add_roots(m, rng, Vector((0, 0, 0.08)), 0.42, 6, 1.5, "bark_dead")
    for a, z, s in ((-1.5, 1.35, 0.62), (-1.05, 0.85, 0.5), (-2.1, 0.95, 0.55), (-1.75, 1.95, 0.45), (0.4, 1.25, 0.55)):
        n = Vector((math.cos(a), math.sin(a), 0))
        p, _ = W.point_on(pts, (z + 0.25) / (h + 0.25))
        claws(m, p + n * 0.375, UP.cross(n), UP, n, s, C("#c8b08c"))
    for k in range(2 + v):
        p, _ = W.point_on(pts, rng.uniform(0.6, 0.85))
        a = rng.uniform(0, math.tau)
        tube(m, path(p, (math.cos(a), math.sin(a), 0.5), rng.uniform(0.7, 1.4), 4, rng, 0.2), taper(5, 0.1, 0.05), "bark_dead", sides=6, colfn=lambda f, th, co: C("#a09484"), cap1="broken", rng=rng)
    beast(m, rng, (0.55, -0.75, 0.08), 1.0, Vector((0.3, -1, 0)).normalized(), tilt=0.25)
    grass_foot(m, rng, [(0, -0.5, 0), (0.5, 0.3, 0), (-0.5, 0.2, 0)], 14, 0.4)
    return m


def gen_wolf_post(rng, v):
    """Hunters' warning at the edge of the territory: crossed stakes, wolf skulls, pelts on a line."""
    m = M()
    hgt = 2.7
    stake(m, rng, (0, 0, -0.35), (0.08, 0, hgt), 0.095, 0.3)
    log_between(m, rng, (-0.85, -0.1, 1.95), (0.9, -0.08, 2.12), 0.055, segs=3, sides=7)
    for k in range(5):
        rope(m, (-0.07, -0.16, 1.93 + k * 0.045), (0.15, -0.16, 2.08 - k * 0.035), 0.016, -0.02)
    beast(m, rng, (0.06, -0.2, 2.42), 1.7, Vector((0, -1, 0)), tilt=0.1)
    for x, z in ((-0.68, 1.62), (0.74, 1.74)):
        rope(m, (x, -0.1, 2.02), (x, -0.1, z + 0.1), 0.01, 0)
        beast(m, rng, (x, -0.12, z), 1.05, Vector((x * 0.4, -1, 0)).normalized(), tilt=0.15)
    tl = Vector((-0.5, -0.17, 1.95))  # pelt
    grid = [[tl + Vector((u * 0.8 * (1 - 0.35 * math.sin(t * math.pi) * 0.6), -0.03 * math.sin(u * 6 + t * 3), -1.05 * t - 0.1 * abs(u - 0.5) * (t > 0.6))) for u in (0, 0.25, 0.5, 0.75, 1)] for t in (0, 0.2, 0.4, 0.6, 0.8, 1)]
    sheet(m, grid, "hide", lambda co, t: mulc(C("#8c8880"), 0.75 + 0.3 * noise.noise(co * 4)), 0.8, outward=lambda c: Vector((0, -1, 0)), back=C("#7a6450"), skip=lambda i, j: j == 4 and i in (1, 2))
    for k in range(6):
        a = k * math.tau / 6
        rock(m, rng, (0.22, 0.18, 0.16), (math.cos(a) * 0.32, math.sin(a) * 0.32, 0), 0.6, subdiv=2)
    grass_foot(m, rng, [(0, 0, 0)], 10, 0.5)
    return m


def gen_wolf_trap(rng, v):
    """Iron jaws on a chain; v2 has sprung."""
    m = M()
    rust = lambda f, th, co: mixc(C("#4c443e"), C("#7a4426"), 0.5 + 0.5 * noise.noise(co * 14))  # noqa: E731
    R0, lift = 0.36, 0.12 if v == 0 else 1.25
    for s in (-1, 1):
        pts = []
        for k in range(13):
            a = math.pi * k / 12
            pts.append(Vector((math.cos(a) * R0, s * math.sin(a) * R0 * math.cos(lift), 0.06 + math.sin(a) * R0 * math.sin(lift))))
        tube(m, pts, [0.017] * 13, "metal_rust", sides=6, colfn=rust)
        for k in range(1, 12):
            up = (UP * math.cos(lift) - Y * s * math.sin(lift)) if v == 0 else (-Y * s * 0.6 + UP * 0.35)
            tube(m, [pts[k], pts[k] + up * 0.085], [0.016, 0.002], "metal_rust", sides=4, colfn=rust)
        tube(m, [Vector((s * R0, 0, 0.05)), Vector((s * (R0 + 0.22), 0, 0.08)), Vector((s * (R0 + 0.3), 0, 0.03))], [0.03, 0.026, 0.02], "metal_rust", sides=6, colfn=rust)
    tube(m, [Vector((-R0, 0, 0.045)), Vector((R0, 0, 0.045))], [0.022] * 2, "metal_rust", sides=5, colfn=rust)
    place(m, _bm_cyl(0.11, 0.02, 12), "metal_rust", (0, 0, 0.075), col=C("#5c4634"))
    for k in range(9):  # chain to a peg
        c = Vector((R0 + 0.3 + k * 0.075, -0.1 * math.sin(k * 0.6), 0.03))
        w = Vector((0, 0.022, 0)) if k % 2 else Vector((0, 0, 0.022))
        ring_ = [c + X * 0.05 * math.cos(a) + w * math.sin(a) for a in (0, 1.05, 2.1, 3.14, 4.19, 5.24, 6.283)]
        tube(m, ring_, [0.008] * 7, "metal_rust", sides=4, colfn=rust)
    stake(m, rng, (1.36, 0.08, -0.2), (1.34, 0.08, 0.3), 0.04, 0.1, point=False)
    if v:
        bone_stick(m, rng, (0.02, 0.0, 0.2), (0.12, -0.12, 0.62), 0.022)
    grass_foot(m, rng, [(0.2, 0.3, 0), (1.3, 0, 0), (-0.5, 0, 0)], 7, 0.25)
    return m


def gen_wolf_lair(rng, v):
    """Sleeping hollow: pressed dry grass and shed fur inside a ring of stones and brushwood."""
    m = M()
    for k in range(75):
        a = rng.uniform(0, math.tau)
        r = rng.uniform(0.35, 1.0)
        o = Vector((math.cos(a), math.sin(a), 0))
        t = Vector((-o.y, o.x, 0)) * rng.choice([-1, 1])
        card(m, o * r + UP * (0.02 + 0.2 * r * r), (t + o * 0.25 + UP * rng.uniform(0.0, 0.35)).normalized(), rand_unit(rng), rng.uniform(0.5, 0.8), 0.42, "grass_tall", mulc(leafc("grass_dry", rng), 0.8), normal=UP, segs=2, sag=(0, 0, -0.1), face=facing(UP, rng))
    grid = [[Vector((math.cos(a) * r, math.sin(a) * r, 0.05 + 0.13 * r * r + 0.03 * noise.noise(Vector((a * 3, r * 4, 0))))) for a in [i * math.tau / 14 for i in range(15)]] for r in (0.02, 0.35, 0.7, 0.95)]
    sheet(m, grid, "hide", lambda co, t: mulc(C("#7a7468"), 0.65 + 0.35 * noise.noise(co * 5)), 0.8, outward=lambda c: UP)
    for k in range(9):
        a = k * math.tau / 10 + 2.1
        s = rng.uniform(0.25, 0.45)
        rock(m, rng, (s * 1.2, s, s * 0.8), (math.cos(a) * 1.45, math.sin(a) * 1.45, 0), 0.7, subdiv=2)
    for k in range(7):
        a = rng.uniform(1.8, 7.4)
        p = Vector((math.cos(a) * 1.15, math.sin(a) * 1.15, 0.16))
        tube(m, path(p, (-math.sin(a), math.cos(a), 0.15), rng.uniform(0.7, 1.2), 5, rng, 0.2), taper(6, 0.035, 0.01), "bark_dead", sides=5, colfn=lambda f, th, co: C("#8c8070"))
    bone_stick(m, rng, (0.2, -0.35, 0.14), (0.5, -0.2, 0.16), 0.022)
    return m


# ================================================================ Ancient Ruins

def column(m, rng, at, r, h, broken=False, moss=0.45):
    """Fluted column on a base; whole ones carry a capital."""
    x, y, z0 = at
    block(m, rng, (x, y, z0 + 0.1), (r * 1.5, r * 1.5, 0.16), moss)
    drum(m, rng, (x, y, z0 + 0.34), r * 1.3, 0.18, moss, r * 1.12)
    n = max(3, int(h / 0.3))
    seed = Vector((rng.uniform(0, 50), 0, 0))
    top = z0 + 0.4 + h
    pts = [Vector((x, y, z0 + 0.4 + h * i / n)) for i in range(n + 1)]
    rc = W.rock_colour(rng, moss, "#bcbeba")

    def col(f, th, co):
        c = rc(co, Vector((math.cos(th), math.sin(th), 0.0)))
        return mulc(c, (0.72 if round((th / math.tau) * 24) % 2 else 1.05) * (0.8 if abs((co.z * 0.9) % 1.0 - 0.5) > 0.475 else 1))
    worn = lambda i, th: (1 - 0.075 * (round(th / math.tau * 24) % 2)) * (1 + 0.06 * noise.noise(Vector((math.cos(th) * 1.5, math.sin(th) * 1.5, i * 0.5)) + seed) - 0.14 * max(0, noise.noise(Vector((math.cos(th) * 2, math.sin(th) * 2, i * 0.8)) + seed) - 0.25))  # noqa: E731
    tube(m, pts, [r * (1 - 0.12 * i / n) for i in range(n + 1)], "granite", sides=24, colfn=col, rfn=worn, tex_w=1.6, tex_h=1.6)
    if broken:
        rock(m, rng, (r * 0.98, r * 0.95, r * 0.8), (x, y, top - r * 0.1), moss + 0.2, subdiv=2)
    else:
        drum(m, rng, (x, y, top + 0.09), r * 0.98, 0.2, moss, r * 1.35)
        block(m, rng, (x, y, top + 0.3), (r * 1.5, r * 1.5, 0.12), moss + 0.1)
    return top + 0.42


def tumbled(m, rng, n, cx, cy, spread, s=0.3):
    for _ in range(n):
        k = rng.uniform(0.6, 1.2) * s
        block(m, rng, (cx + rng.uniform(-spread, spread), cy + rng.uniform(-spread, spread) * 0.7, k * 0.45), (k * 1.3, k * 0.85, k * 0.7), 0.75, rng.uniform(0, math.pi), rng.uniform(-0.25, 0.25))


def gen_anc_gate(rng, v):
    """Gate of the old city: two carved piers, a cracked lintel with the sign of the sun, worn steps."""
    m = M()
    for sx in (-1, 1):
        z = -0.2
        for k, hh in enumerate((0.62, 0.55, 0.6, 0.5)):
            w = 0.72 - k * 0.035
            block(m, rng, (sx * 2.05 + rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), z + hh), (w, w * 0.9, hh), 0.5, rng.uniform(-0.02, 0.02))
            if k:
                sign(m, rng, (sx * 2.05, -w * 0.9 - 0.02, z + hh), (0, -1, 0), 0.34)
            z += hh * 2
        block(m, rng, (sx * 2.05, 0, z + 0.15), (0.92, 0.82, 0.18), 0.7)
    top = z + 0.33
    block(m, rng, (-1.18, 0, top + 0.42), (1.82, 0.66, 0.42), 0.75, 0.0)
    block(m, rng, (1.72, 0.02, top + 0.36), (1.1, 0.64, 0.4), 0.75, 0.03)
    block(m, rng, (-0.7, 0.02, top + 1.02), (1.1, 0.56, 0.2), 0.85, 0.02)
    ring_ = [Vector((-0.3 + math.cos(a) * 0.27, -0.7, top + 0.42 + math.sin(a) * 0.27)) for a in [k * math.tau / 16 for k in range(17)]]
    tube(m, ring_, [0.028] * 17, "glow_rune", sides=5, colfn=lambda f, th, co: C("#1c6c60"))
    for k in range(8):
        a = k * math.tau / 8
        d = Vector((math.cos(a), 0, math.sin(a)))
        c = Vector((-0.3, -0.7, top + 0.42))
        tube(m, [c + d * (0.1 if k % 2 else 0.32), c + d * (0.2 if k % 2 else 0.4)], [0.022, 0.012], "glow_rune", sides=4, colfn=lambda f, th, co: C("#1c6c60"))
    for x in (-2.1, -1.3, 1.2, 2.0):
        sign(m, rng, (x, -0.68, top + 0.38), (0, -1, 0), 0.2)
    for k in range(3):
        for i in range(4):
            block(m, rng, (-1.2 + i * 0.8, -1.35 - k * 0.42, 0.22 - k * 0.14), (0.39, 0.24, 0.16), 0.6, 0, rng.uniform(-0.04, 0.04))
    for i in range(3):
        block(m, rng, (-0.85 + i * 0.85, -0.2, 0.2), (0.41, 0.9, 0.16), 0.5)
    tumbled(m, rng, 4, 3.4, -1.0, 0.7)
    greens(m, rng, [(-2.6, -0.8, 0.0), (2.8, -0.7, 0), (-1.9, 0.2, top + 0.9), (0.9, 0.1, top + 0.85), (-2.8, 0.6, 0)], 0)
    for p in ((-1.5, -0.6, top + 0.85), (1.9, -0.6, top + 0.75), (-2.6, -0.4, top)):
        ivy(m, rng, p, 0.6, 7)
    return m


def gen_anc_colonnade(rng, v):
    """Row of fluted columns; two still carry their beam, the rest has come down."""
    m = M()
    xs = (-3.6, -1.2, 1.2, 3.6)
    hs = (3.1, 3.1, 1.7 if v == 0 else 3.1, 0.7)
    broken = (False, False, v == 0, True)
    tops = [column(m, rng, (x, 0, 0), 0.36, h, b) for x, h, b in zip(xs, hs, broken)]
    for x0, x1 in ((-4.3, -1.15), (-1.12, 1.75)) if v else ((-4.3, -0.5),):
        n = 2
        for k in range(n):
            w = (x1 - x0) / n
            block(m, rng, (x0 + w * (k + 0.5), 0, tops[0] + 0.28), (w / 2 - 0.012, 0.42, 0.28), 0.7)
            sign(m, rng, (x0 + w * (k + 0.5), -0.44, tops[0] + 0.28), (0, -1, 0), 0.16)
        for k in range(3):
            w = (x1 - x0) / 3
            if rng.random() < 0.75:
                block(m, rng, (x0 + w * (k + 0.5), 0.02, tops[0] + 0.68), (w / 2 - 0.03, 0.52, 0.12), 0.85)
    for k in range(10):  # the floor they stand on
        block(m, rng, (-4.2 + k * 0.94, rng.uniform(-0.04, 0.04), -0.06), (0.46, 0.72, 0.1), 0.6, 0, rng.uniform(-0.02, 0.02))
    for x, y, a in ((2.6, -1.3, 0.5), (1.5, -1.75, 0.2)):  # fallen drums
        bm = _bm_cyl(0.34, 0.9, 16, 0.33, 0.04)
        place(m, bm, "granite", (x, y, 0.26), (math.pi / 2, 0, a), W.rock_colour(rng, 0.8, "#bcbeba"), uv=1.6)
    tumbled(m, rng, 4, 3.0, -1.0, 1.1, 0.26)
    greens(m, rng, [(-3.1, -0.5, 0), (0.8, 0.6, 0), (3.1, 0.5, 0), (-1.8, 0, tops[0] + 0.75)])
    for p in ((-3.7, -0.4, tops[0] + 0.5), (-1.0, -0.35, tops[0] + 0.4), (xs[2], 0.1, tops[2])):
        ivy(m, rng, p, 0.45, 6)
    return m


def figure(m, rng, at, k, cut=None, yaw=0.0, head=True, lie=None, only_head=False):
    """Hooded guardian of stone resting on a sword, carved as one field and cut where it broke."""
    import sculpt as S
    s = S.Sdf()
    if not only_head:
        s.chain([(0, 0, 0.0), (0, 0.01, 0.45), (0, 0.02, 0.95), (0, 0.02, 1.32)], [0.36, 0.29, 0.22, 0.24], k=0.06)
        s.ell((0, 0.03, 1.42), (0.33, 0.2, 0.17), k=0.08)
        s.cone((0.27, 0.0, 1.43), (0.3, -0.12, 1.08), 0.115, 0.1, k=0.05, sym=True)
        s.cone((0.3, -0.12, 1.08), (0.05, -0.34, 1.02), 0.11, 0.065, k=0.04, sym=True)
        s.ell((0, -0.36, 1.02), (0.09, 0.07, 0.1), k=0.02)
        s.chain([(0.17, 0.12, 1.5), (0.26, 0.16, 0.9), (0.3, 0.2, 0.02)], [0.1, 0.12, 0.15], k=0.08, sym=True)
        s.disp(lambda P: S.np.sin(S.np.arctan2(P[..., 0], -P[..., 1]) * 13) * 0.016 * S.smoothstep(1.0, 0.5, P[..., 2]))
        s.box((0, -0.37, 0.5), (0.055, 0.016, 0.5), k=0.004, round=0.008)
        s.box((0, -0.37, 1.16), (0.16, 0.025, 0.022), k=0.006, round=0.01)
        s.cone((0, -0.37, 1.12), (0, -0.37, 1.3), 0.02, k=0.005)
        s.ell((0, -0.37, 1.33), 0.04, k=0.005)
    if head:
        s.ell((0, 0.0, 1.73), (0.155, 0.18, 0.2), k=0.06)
        s.cone((0, 0.08, 1.8), (0, 0.16, 1.6), 0.12, 0.16, k=0.06)
        s.ell((0, -0.16, 1.71), (0.095, 0.11, 0.14), k=0.015, mode="-")
        s.ell((0, -0.06, 1.7), (0.075, 0.09, 0.115), k=0.01)
        s.cone((0, -0.14, 1.735), (0, -0.16, 1.69), 0.014, 0.02, k=0.012)
        s.box((0, -0.15, 1.755), (0.06, 0.02, 0.01), k=0.015)
    s.disp(lambda P: (S.fbm(P, 9, 3, 4) - 0.5) * 0.03 + 0.03 * S.smoothstep(0.62, 0.75, S.noise(P, 5, 8)))
    if cut:
        s.clip(lambda P: P[..., 2] - cut - 0.25 * P[..., 0] + 0.12 * (S.noise(P, 7, 2) - 0.5))
    P, q = s.mesh(0.02)
    ob = S.to_object("statue", P, q, None)
    mod = ob.modifiers.new("d", "DECIMATE")
    tris = sum(len(f.vertices) - 2 for f in ob.data.polygons)
    mod.ratio = min(1.0, (1400 if only_head else 6000) / tris)
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    bm.from_mesh(ob.evaluated_get(dg).to_mesh())
    bpy.data.objects.remove(ob)
    r3 = lie or Matrix.Rotation(yaw, 3, "Z")
    if only_head:
        bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, -1.7))
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(at)) @ (r3 * k).to_4x4(), verts=bm.verts)
    bm.normal_update()
    rc = W.rock_colour(rng, 0.5, "#b8bab4")
    m.add_bm(bm, "granite", W.box_uv(1.8), lambda co, n: mulc(rc(co, n), 0.8 + 0.5 * noise.noise(co * 1.3)), sharp=math.radians(45))
    bm.free()


def gen_anc_statue(rng, v):
    """Guardian of stone on a plinth; v2 has lost its upper half, the head lies beside."""
    m = M()
    block(m, rng, (0, 0, 0.1), (1.15, 1.1, 0.22), 0.7)
    block(m, rng, (0, 0, 0.72), (0.86, 0.82, 0.42), 0.45)
    block(m, rng, (0, 0, 1.2), (0.96, 0.92, 0.09), 0.6)
    for x in (-0.42, 0.0, 0.42):
        sign(m, rng, (x, -0.84, 0.72), (0, -1, 0), 0.2)
    if v == 0:
        figure(m, rng, (0, 0, 1.26), 1.75)
        for sx in (-1, 1):
            R.ball(m, Vector((sx * 0.062, -0.262, 1.26 + 1.728 * 1.75)), 0.02, C("#a8fff0"), "glow_cap", sub=1)
        ivy(m, rng, (0.5, 0.1, 3.6), 0.2, 5)
        ivy(m, rng, (-0.7, -0.3, 1.3), 0.3, 5)
    else:
        figure(m, rng, (0, 0, 1.26), 1.75, cut=0.98, head=False)
        figure(m, rng, (1.5, -1.05, 0.28), 1.75, lie=rot(x=-0.5, y=0.9, z=0.35), only_head=True)
        tumbled(m, rng, 5, 1.2, -0.4, 1.0, 0.24)
        ivy(m, rng, (0, 0, 2.95), 0.3, 8)
    greens(m, rng, [(-1.2, -0.9, 0), (1.1, 0.9, 0), (-0.7, 0.6, 1.3)])
    return m


def gen_anc_obelisk(rng, v):
    """Tall signpost of the old people; the signs still glow. v2 snapped in half."""
    m = M()
    block(m, rng, (0, 0, 0.08), (0.95, 0.95, 0.2), 0.7)
    block(m, rng, (0, 0, 0.38), (0.7, 0.7, 0.14), 0.6)
    if v == 0:
        R.carved(m, rng, (0.46, 0.46, 2.3), Vector((0, 0, 0.45)), rot(x=0.02), 5, 0.4, 0.06)
    else:
        R.carved(m, rng, (0.46, 0.46, 1.1), Vector((0, 0, 0.45)), rot(x=0.05, y=0.03), 2, 0.5, 0.28)
        R.carved(m, rng, (0.4, 0.4, 0.95), Vector((0.75, -0.65, 0.34)), rot(x=1.5, z=0.9), 2, 0.7, 0.2)
        tumbled(m, rng, 3, 0.9, 0.6, 0.6, 0.2)
    greens(m, rng, [(-0.9, -0.6, 0), (0.9, 0.5, 0)])
    grass_foot(m, rng, [(1, 0, 0), (-1, 0.4, 0)], 10, 0.4)
    return m


def gen_anc_altar(rng, v):
    """Altar of the ruins: two steps, a carved block, a bowl of crystal shards that still burn."""
    m = M()
    block(m, rng, (0, 0, 0.04), (1.9, 1.35, 0.16), 0.7)
    block(m, rng, (0, 0.1, 0.28), (1.5, 1.0, 0.12), 0.5)
    for sx in (-1, 1):
        block(m, rng, (sx * 0.72, 0.15, 0.78), (0.27, 0.45, 0.38), 0.4)
        sign(m, rng, (sx * 0.72, -0.32, 0.8), (0, -1, 0), 0.22)
    block(m, rng, (0, 0.2, 0.75), (0.5, 0.34, 0.36), 0.35)
    block(m, rng, (0, 0.12, 1.27), (1.2, 0.6, 0.12), 0.45)
    for x in (-0.85, -0.5, 0.5, 0.85):
        sign(m, rng, (x, -0.49, 1.27), (0, -1, 0), 0.075)
    drum(m, rng, (0, 0.1, 1.47), 0.24, 0.18, 0.3, 0.38, sides=12)
    place(m, _bm_cyl(0.31, 0.02, 12, bevel=0), "detail", (0, 0.1, 1.56), col=C("#1c2a2a"))
    for k in range(7):
        o = R.around(rng, 1, 0)
        shard(m, rng, Vector((0, 0.1, 1.5)) + o * 0.13 * (k > 0), UP + o * 0.5 * (k > 0), rng.uniform(0.22, 0.34) if k else 0.52, 0.05 if k else 0.085)
    for x, h in ((-0.95, 0.16), (-0.82, 0.1), (0.92, 0.13)):
        candle(m, rng, (x, 0.1 + h, 1.39), h)
    skull(m, rng, (0.62, 0.15, 1.46), 0.8, Vector((0.2, -1, 0)).normalized())
    greens(m, rng, [(-1.8, 0.7, 0.1), (1.8, -0.6, 0.1)])
    ivy(m, rng, (-1.0, -0.4, 1.4), 0.25, 5)
    return m


def shard(m, rng, at, d, length, r, col="#2cc0a4"):
    """A crystal in the old people's teal."""
    k = len(m.faces)
    R.crystal(m, rng, at, d, length, r, C(col))
    for i in range(k, len(m.faces)):
        f = m.faces[i]
        m.faces[i] = (f[0], f[1], f[2], "glow_ancient", f[4])


def gen_anc_brazier(rng, v):
    """Stone basin on a foot with a fire of crystal."""
    m = M()
    block(m, rng, (0, 0, 0.06), (0.42, 0.42, 0.12), 0.6)
    drum(m, rng, (0, 0, 0.55), 0.24, 0.8, 0.4, 0.18, sides=10)
    drum(m, rng, (0, 0, 1.06), 0.24, 0.28, 0.3, 0.5)
    drum(m, rng, (0, 0, 1.24), 0.52, 0.1, 0.3, 0.5)
    place(m, _bm_cyl(0.4, 0.02, 12, bevel=0), "detail", (0, 0, 1.29), col=C("#14201f"))
    for k in range(9):
        o = R.around(rng, 1, 0)
        shard(m, rng, Vector((0, 0, 1.22)) + o * 0.2 * (k > 1), UP + o * 0.45 * (k > 1), 0.62 - 0.04 * k, 0.085 - 0.005 * k)
    for a in range(4):
        n = rot(z=a * math.pi / 2) @ Vector((0, -1, 0))
        sign(m, rng, n * 0.225 + UP * 0.6, n, 0.11)
    grass_foot(m, rng, [(0, 0, 0)], 7, 0.55)
    return m


def gen_anc_floor(rng, v):
    """Paving of the old square, lifted by roots; v1 with the round sign in its middle."""
    m = M()
    if v == 0:
        drum(m, rng, (0, 0, 0.0), 0.85, 0.16, 0.35, sides=18)
        for ring_, r0, r1, n in ((0, 0.9, 1.65, 9), (1, 1.7, 2.5, 14)):
            for k in range(n):
                if rng.random() < 0.1 * ring_:
                    continue
                a = (k + 0.5 * ring_) * math.tau / n
                r = (r0 + r1) / 2
                block(m, rng, (math.cos(a) * r, math.sin(a) * r, rng.uniform(-0.04, 0.02)), ((r1 - r0) / 2, r * math.pi / n * 0.93, 0.09), 0.6, a, rng.uniform(-0.03, 0.03))
        for k in range(9):
            a = k * math.tau / 9
            o = Vector((math.cos(a), math.sin(a), 0))
            sign(m, rng, o * 1.27 + UP * 0.1, UP, 0.2, up=o)
        pts = [Vector((math.cos(a) * 0.62, math.sin(a) * 0.62, 0.085)) for a in [k * math.tau / 24 for k in range(25)]]
        tube(m, pts, [0.022] * 25, "glow_rune", sides=5, colfn=lambda f, th, co: C("#1c6c60"))
        sign(m, rng, (0, 0, 0.085), UP, 0.42, up=Y)
    else:
        for i in range(5):
            for j in range(4):
                if rng.random() < 0.16:
                    continue
                block(m, rng, ((i - 2) * 0.96 + (j % 2) * 0.3 + rng.uniform(-0.03, 0.03), (j - 1.5) * 0.8, rng.uniform(-0.05, 0.03)), (0.46, 0.38, 0.09), 0.65, rng.uniform(-0.04, 0.04), rng.uniform(-0.05, 0.05))
    grass_foot(m, rng, [(rng.uniform(-2, 2), rng.uniform(-1.7, 1.7), 0.02) for _ in range(9)], 26, 0.15)
    return m


def gen_anc_tomb(rng, v):
    """Stone coffin with a shifted lid; v2 broken open, its bones on the ground."""
    m = M()
    block(m, rng, (0, 0, 0.03), (1.0, 1.5, 0.12), 0.7)
    for sx in (-1, 1):
        if not (v and sx > 0):
            block(m, rng, (sx * 0.55, 0, 0.5), (0.11, 1.12, 0.36), 0.45)
            for y in (-0.7, 0, 0.7):
                sign(m, rng, (sx * 0.665, y, 0.52), (sx, 0, 0), 0.15)
    for sy in (-1, 1):
        block(m, rng, (0, sy * 1.03, 0.5), (0.46, 0.1, 0.36), 0.45)
    sign(m, rng, (0, -1.14, 0.52), (0, -1, 0), 0.2)
    place(m, _bm_box((0.45, 0.95, 0.02), 0), "detail", (0, 0, 0.2), col=C("#14110f"))
    if v == 0:
        block(m, rng, (0.2, 0.08, 0.96), (0.68, 1.2, 0.1), 0.6, 0.16)
        block(m, rng, (0.2, 0.08, 1.1), (0.4, 0.92, 0.06), 0.6, 0.16)
        for k in range(4):  # somebody was curious about the gap
            bone_stick(m, rng, (-0.5 + 0.05 * k, -0.72 + 0.045 * k, 0.9), (-0.64 + 0.03 * k, -0.8 + 0.05 * k, 0.72), 0.012)
    else:
        block(m, rng, (1.05, -0.35, 0.4), (0.66, 0.6, 0.09), 0.7, 0.4, 0.0)
        block(m, rng, (-0.1, 0.55, 0.96), (0.66, 0.58, 0.1), 0.6, -0.1)
        tumbled(m, rng, 4, 1.1, 0.4, 0.5, 0.2)
        skull(m, rng, (0.55, -0.95, 0.2), 0.95, Vector((0.6, -1, 0)).normalized(), tilt=0.2)
        ribs(m, rng, (0.1, -0.35, 0.05), 0.1, 0.6, 6, 0)
    greens(m, rng, [(-0.95, -1.2, 0), (0.95, 1.2, 0)])
    return m


def gen_anc_stairs(rng, v):
    """Broad steps to a raised terrace with a low parapet."""
    m = M()
    n = 5
    for k in range(n):
        z = 0.11 + k * 0.22
        for i in range(5):
            if k == 1 and i == 3:
                continue
            block(m, rng, (-1.8 + i * 0.9, -2.2 + k * 0.42, z - 0.04), (0.44, 0.26, 0.15), 0.6, 0, rng.uniform(-0.03, 0.03))
    for i in range(5):
        for j in range(3):
            block(m, rng, (-1.8 + i * 0.9, 0.3 + j * 0.85, 1.0), (0.44, 0.42, 0.14), 0.6, 0, rng.uniform(-0.02, 0.02))
    for sx in (-1, 1):
        for k in range(4):
            block(m, rng, (sx * 2.6, -1.9 + k * 1.2, 0.5), (0.36, 0.59, 0.62 - (0.3 if k == 0 else 0)), 0.6)
        for k in range(3):
            if not (sx > 0 and k == 1):
                block(m, rng, (sx * 2.6, -0.6 + k * 1.15, 1.35), (0.28, 0.5, 0.26), 0.7, rng.uniform(-0.03, 0.03))
        block(m, rng, (sx * 2.6, -1.95, 0.98), (0.42, 0.42, 0.14), 0.6)
        R.carved(m, rng, (0.26, 0.26, 0.5), Vector((sx * 2.6, -1.95, 1.08)), rot(y=0.03 * sx), 1, 0.4, 0.15)
    for i in range(6):
        block(m, rng, (-2.25 + i * 0.9, 2.55, 0.5), (0.44, 0.22, 0.6), 0.6)
    greens(m, rng, [(-2.0, -1.0, 0.75), (1.0, -1.75, 0.45), (3.1, 0.4, 0), (-3.1, -1.4, 0)])
    ivy(m, rng, (2.6, 0.2, 1.4), 0.4, 6)
    grass_foot(m, rng, [(-0.5, 1.2, 1.12), (1.3, 0.6, 1.12), (-1.6, 1.9, 1.12)], 14, 0.25)
    return m


def gen_anc_rubble(rng, v):
    m = M()
    tumbled(m, rng, 9, 0, 0, 1.0, 0.36)
    for k in range(3):
        block(m, rng, (rng.uniform(-0.4, 0.4), rng.uniform(-0.3, 0.3), 0.48), (0.4, 0.28, 0.2), 0.7, rng.uniform(0, 3), rng.uniform(-0.4, 0.4))
    if v == 0:
        R.carved(m, rng, (0.3, 0.26, 0.55), Vector((-0.2, 0.1, 0.35)), rot(y=0.5, z=0.4), 2, 0.6)
    else:
        place(m, _bm_cyl(0.34, 0.8, 16, 0.33, 0.04), "granite", (0.3, -0.2, 0.62), (math.pi / 2 - 0.3, 0, 0.8), W.rock_colour(rng, 0.7, "#bcbeba"), uv=1.6)
    greens(m, rng, [(0.6, -0.7, 0.1), (-0.8, 0.5, 0.1)])
    grass_foot(m, rng, [(0, -1, 0), (1, 0.4, 0), (-1, 0, 0)], 12, 0.3)
    return m


# ================================================================ Forest Cave

def spike(m, rng, at, h, r, d=1, lean=0.05, tint="#a8a298"):
    """Dripstone: ringed, wet, ivory towards the tip. d = -1 hangs."""
    n = 9
    at = Vector(at)
    k = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0)) * lean
    seed = Vector((rng.uniform(0, 50), 0, 0))
    pts = [at + UP * d * h * (i / n) + k * h * (i / n) ** 2 for i in range(n + 1)]
    radii = [r * ((1 - i / n) ** 0.75 * (1 + 0.13 * math.sin(i * 2.6 + seed.x)) + 0.02) for i in range(n + 1)]
    tube(m, pts, radii, "granite", sides=9, tex_w=1.4, tex_h=1.4, rfn=lambda i, th: 1 + 0.2 * noise.noise(Vector((math.cos(th), math.sin(th), i * 0.4)) * 1.3 + seed),
         colfn=lambda f, th, co: mulc(mixc(C("#5c6064"), C(tint), smooth01(f * 1.2)), 0.85 + 0.25 * noise.noise(co * 4 + seed)), cap1="flat", cap_mat="granite")


def timber(m, rng, a, b, r=0.12):
    log_between(m, rng, a, b, r, col=log_col(rng, "#9c8c78", 0.25), segs=3, sag=0.03, sides=8)


def gen_cave_entrance(rng, v):
    """The way in: a hill of rock with a tall mouth one can walk into, old mine timbers and a lamp."""
    m = M()
    mound(m, rng, 2.0, 2.9, 9.0, 2.3, deep=8.0, seg=30, rows=18, moss=0.7)
    for x, y, z, s, t in ((-4.2, -3.6, 0, 1.5, 0.15), (4.3, -3.4, 0, 1.7, -0.2), (-3.2, -4.9, 0, 0.8, 0), (3.1, -5.0, 0, 0.65, 0.2), (-2.6, -2.6, 2.9, 1.2, 0.3), (2.3, -2.4, 3.2, 1.3, -0.25), (0.1, -2.5, 4.0, 1.4, 0.05),
                          (5.0, 0.2, 0, 1.6, 0.1), (-5.0, 0.4, 0, 1.8, 0), (0.6, 3.6, 0.4, 1.9, 0.1)):
        rock(m, rng, (s * 1.3, s, s * 1.05), (x, y, z), 0.7, rot(y=t))
    for y in (-4.1, -2.2):
        for sx in (-1, 1):
            timber(m, rng, (sx * 1.62, y, -0.2), (sx * 1.36, y, 2.35), 0.13)
        timber(m, rng, (-1.75, y, 2.42), (1.75, y, 2.46), 0.14)
        for sx in (-1, 1):
            timber(m, rng, (sx * 1.42, y - 0.02, 1.8), (sx * 0.85, y - 0.02, 2.36), 0.07)
    for x in (-1.05, -0.35, 0.35, 1.05):
        timber(m, rng, (x, -4.35, 2.62), (x + rng.uniform(-0.1, 0.1), -2.0, 2.64), 0.09)
    rope(m, (1.05, -4.26, 2.35), (1.05, -4.26, 2.0), 0.012, 0)
    lantern(m, rng, (1.05, -4.26, 1.78), 1.15)
    for x, y, h in ((-1.25, -3.2, 0.5), (1.3, -2.9, 0.65), (-1.1, -1.4, 0.9)):
        spike(m, rng, (x, y, -0.1), h, 0.16)
    greens(m, rng, [hit(m, (x, y, 9), -UP)[0] for x, y in ((-2.6, -4.6), (2.6, -4.4), (-1.5, -3.6), (1.4, -3.5), (0.2, -3.2), (-4.4, -3.4), (4.4, -3.2), (-2.9, -2.2), (2.8, -1.8))] + [Vector((3.9, -5.0, 0)), Vector((-3.0, -5.7, 0))])
    for x, z in ((-2.3, 3.6), (-1.6, 4.1), (-0.9, 3.7), (-0.2, 4.2), (0.5, 3.75), (1.2, 4.1), (2.0, 3.7), (-3.2, 2.4), (3.1, 2.6)):
        p, n = hit(m, (x, -12, z), Y)
        ivy(m, rng, p + n * 0.06, 0.3, 6)
    grass_foot(m, rng, [(-2.6, -5.3, 0), (2.7, -5.5, 0), (4.9, -3.8, 0), (-4.9, -4.2, 0)], 30, 0.6)
    return m


def gen_cave_wall(rng, v):
    """Broken cliff to close a rocky hollow; pieces overlap in a row."""
    m = M()
    for k in range(4):
        x = -2.4 + k * 1.6
        rock(m, rng, (1.25, rng.uniform(0.85, 1.15), rng.uniform(1.7, 2.6)), (x, rng.uniform(-0.15, 0.25), 0), 0.45, rot(x=rng.uniform(-0.08, 0.1), y=rng.uniform(-0.12, 0.12)))
    for k in range(3):
        s = rng.uniform(0.35, 0.65)
        rock(m, rng, (s * 1.3, s, s * 0.8), (rng.uniform(-2.4, 2.4), -1.15, 0), 0.6, subdiv=2)
    if v == 1:
        for x in (-1.5, -0.9, 0.2, 1.6):
            spike(m, rng, (x, -1.25, -0.08), rng.uniform(0.4, 1.1), rng.uniform(0.13, 0.22))
    if v == 2:
        for x in (-1.1, 0.7):
            k = rng.uniform(1.0, 1.5)
            for j in range(4):
                R.glowcap(m, rng, Vector((x + rng.uniform(-0.3, 0.3), -1.15 + rng.uniform(-0.15, 0.1), -0.02)), 0.3 * rng.uniform(0.7, 1.3), 0.11, UP + rand_unit(rng) * 0.3 - Y * 0.3)
    greens(m, rng, [(-2.2, -0.9, 0.2), (1.4, -0.8, 0.9), (0.2, -0.4, 2.2)], 1 + v)
    return m


def gen_cave_arch(rng, v):
    """Natural arch with dripstone hanging from it."""
    m = M()
    mound(m, rng, 1.9, 2.6, 2.4, 1.15, closed=False, deep=2.2, seg=24, rows=6, moss=0.55)
    for k in range(9):
        a = rng.uniform(0.75, 2.4)
        spike(m, rng, (math.cos(a) * 1.75, rng.uniform(-0.8, 0.8), math.sin(a) ** 0.8 * 2.6 + 0.05), rng.uniform(0.35, 1.05), rng.uniform(0.09, 0.17), -1)
    for x, y, h in ((-1.4, -0.5, 0.8), (1.45, 0.3, 1.1), (1.2, -0.7, 0.45)):
        spike(m, rng, (x, y, -0.1), h, 0.2)
    rock(m, rng, (0.9, 0.8, 0.7), (-2.9, -1.0, 0), 0.7)
    rock(m, rng, (0.7, 0.8, 0.5), (2.9, -1.1, 0), 0.7)
    greens(m, rng, [hit(m, (x, y, 9), -UP)[0] for x, y in ((-1.9, -0.9), (1.1, -0.9), (2.4, 0.5), (-0.4, 0.2), (0.3, -1.0))], 3)
    return m


def gen_cave_spikes(rng, v):
    """Dripstones growing from the floor; v3 has met the ceiling and became a pillar."""
    m = M()
    if v == 2:
        spike(m, rng, (0, 0, -0.1), 2.6, 0.5, 1, 0)
        spike(m, rng, (0, 0, 3.5), 2.6, 0.55, -1, 0)
        rock(m, rng, (1.0, 0.9, 0.5), (0, 0, 3.2), 0.7)
        for k in range(5):
            a = k * 1.3
            spike(m, rng, (math.cos(a) * 0.55, math.sin(a) * 0.5, -0.1), rng.uniform(0.4, 1.1), 0.19)
    else:
        for k in range(8 - v * 2):
            a = rng.uniform(0, math.tau)
            r = 0.85 * (k / 8) ** 0.6
            spike(m, rng, (math.cos(a) * r, math.sin(a) * r, -0.1), (1.9 - 0.21 * k) * rng.uniform(0.75, 1.1), (0.34 - 0.025 * k), 1)
    for k in range(4):
        a = rng.uniform(0, math.tau)
        rock(m, rng, (0.3, 0.25, 0.18), (math.cos(a) * 0.8, math.sin(a) * 0.8, 0), 0.3, subdiv=2)
    return m


def gen_cave_frame(rng, v):
    """Mine timbers; v2 has given way."""
    m = M()
    timber(m, rng, (-1.35, 0, -0.25), (-1.2, 0, 2.45), 0.14)
    if v == 0:
        timber(m, rng, (1.35, 0, -0.25), (1.2, 0, 2.45), 0.14)
        timber(m, rng, (-1.6, 0, 2.56), (1.6, 0, 2.58), 0.15)
        for sx in (-1, 1):
            timber(m, rng, (sx * 1.25, 0, 1.8), (sx * 0.65, 0, 2.48), 0.075)
        rope(m, (0.4, -0.12, 2.5), (0.4, -0.14, 2.12), 0.012, 0)
        lantern(m, rng, (0.4, -0.14, 1.9), 1.1)
    else:
        timber(m, rng, (1.3, 0, -0.25), (1.26, 0.05, 1.1), 0.14)
        timber(m, rng, (-1.5, -0.05, 2.6), (1.15, -0.35, 0.2), 0.15)
        for k in range(5):
            s = rng.uniform(0.2, 0.42)
            rock(m, rng, (s * 1.2, s, s * 0.8), (rng.uniform(0.2, 1.6), rng.uniform(-0.6, 0.5), 0), 0.2, subdiv=2)
        bp = _bm_box((0.75, 0.1, 0.02), 0.006)
        place(m, bp, "planks", (0.1, -0.6, 0.12), (0.1, 0.12, 0.5), weathered(rng, "#a09080"), uv=0.9)
    for x in (-1.35, 1.35):
        rock(m, rng, (0.28, 0.24, 0.2), (x, -0.25, 0), 0.3, subdiv=2)
    return m


def gen_cave_rails(rng, v):
    """Mine rails, 3 m to a piece (they join); v2 ends bent in rubble."""
    m = M()
    rust = lambda co, n: mixc(C("#4a4440"), C("#7c4628"), 0.5 + 0.5 * noise.noise(co * 6))  # noqa: E731
    for k in range(5):
        x = -1.2 + k * 0.6
        timber(m, rng, (x, -0.62, 0.02), (x + rng.uniform(-0.05, 0.05), 0.62, 0.02), 0.075)
    for sy in (-1, 1):
        end = 1.5 if v == 0 or sy < 0 else 0.7
        place(m, _bm_box(((end + 1.5) / 2, 0.02, 0.045), 0.006), "metal_rust", ((end - 1.5) / 2, sy * 0.4, 0.135), col=rust)
        place(m, _bm_box(((end + 1.5) / 2, 0.035, 0.012), 0.004), "metal_rust", ((end - 1.5) / 2, sy * 0.4, 0.18), col=rust)
        if end < 1.5:
            tube(m, [Vector((0.68, 0.4, 0.15)), Vector((1.0, 0.42, 0.2)), Vector((1.3, 0.55, 0.42))], [0.035] * 3, "metal_rust", sides=5, colfn=lambda f, th, co: rust(co, None), cap1="flat", cap_mat="metal_rust")
    if v:
        for k in range(6):
            s = rng.uniform(0.15, 0.4)
            rock(m, rng, (s * 1.2, s, s * 0.8), (rng.uniform(0.9, 1.7), rng.uniform(-0.6, 0.6), 0), 0.2, subdiv=2)
    return m


def gen_cave_cart(rng, v):
    """Ore cart: plank sides, iron bands, heaped with ore; v2 tipped over and spilled."""
    m = M()
    t = rot(x=1.25, z=0.3) if v else Matrix.Identity(3)
    o = Vector((0, 0.1, 0.44)) if v else Vector()
    start = len(m.verts)
    for sy in (-1, 1):
        for k in range(3):
            place(m, _bm_box((0.72 + k * 0.05, 0.028, 0.108), 0.01, jitter=0.004, rng=rng), "planks", (0, sy * (0.4 + k * 0.035), 0.5 + k * 0.22), (sy * -0.16, 0, 0), weathered(rng, "#a89480", 0.05), uv=0.9)
    for sx in (-1, 1):
        for k in range(3):
            place(m, _bm_box((0.028, 0.42 + k * 0.035, 0.108), 0.01, jitter=0.004, rng=rng), "planks", (sx * (0.72 + k * 0.05), 0, 0.5 + k * 0.22), (0, sx * 0.2, 0), weathered(rng, "#a89480", 0.05), uv=0.9)
    place(m, _bm_box((0.72, 0.42, 0.03), 0.01), "planks", (0, 0, 0.39), col=weathered(rng, "#8c7c6c", 0), uv=0.9)
    rust = lambda co, n: mixc(C("#4a4440"), C("#7c4628"), 0.5 + 0.5 * noise.noise(co * 7))  # noqa: E731
    for x in (-0.5, 0.5):
        for sy in (-1, 1):
            place(m, _bm_box((0.035, 0.012, 0.36), 0.004), "metal_rust", (x, sy * 0.475, 0.72), (sy * -0.16, 0, 0), rust)
            place(m, _bm_cyl(0.2, 0.07, 14, bevel=0.012), "metal_rust", (x * 0.8, sy * 0.4, 0.2), (math.pi / 2, 0, 0), rust)
            place(m, _bm_cyl(0.06, 0.11, 8, bevel=0.01), "metal_rust", (x * 0.8, sy * 0.4, 0.2), (math.pi / 2, 0, 0), rust)
        tube(m, [Vector((x * 0.8, -0.42, 0.2)), Vector((x * 0.8, 0.42, 0.2))], [0.028] * 2, "metal_rust", sides=6, colfn=lambda f, th, co: C("#4a3c34"))
    for i in range(start, len(m.verts)):
        m.verts[i] = o + t @ (m.verts[i] - Vector((0, 0, 0.55))) if v else m.verts[i]
    if v:
        for i, f in enumerate(m.faces):
            if f[4]:
                m.faces[i] = (f[0], f[1], f[2], f[3], tuple(t @ Vector(n) for n in f[4]))
    ores = [("metal_iron", "#5c5e64"), ("metal_copper", "#b0683e"), ("gloss_coal", "#1c1c20"), ("granite", "#8c8c8c")]
    for k in range(24 if v == 0 else 20):
        mat, c = ores[rng.choice([0, 0, 1, 2, 3, 3])]
        s = rng.uniform(0.09, 0.17)
        at = Vector((rng.uniform(-0.6, 0.6), rng.uniform(-0.34, 0.34), 0.98 + rng.uniform(0, 0.12))) if v == 0 else Vector((rng.gauss(0.1, 0.5), rng.uniform(-1.4, -0.5), 0.03))
        R.lump(m, rng, at, UP, s, mat, (lambda c: lambda *a: mulc(C(c), rng.uniform(0.8, 1.15)))(c), cuts=8, sink=0.1)
    return m


def silk(m, pts, r=0.008):
    tube(m, [Vector(p) for p in pts], [r] * len(pts), "detail", sides=3, colfn=lambda f, th, co: C("#b8bcbc"))


def gen_cave_web(rng, v):
    """Giant spider's web: stretched between two rocks, or across a corner with its catch."""
    m = M()
    w = 1.55
    for sx in (-1, 1):
        rock(m, rng, (0.62, 0.6, 1.75 if sx < 0 else 1.45), (sx * (w + 0.35), 0, 0), 0.35, rot(y=-0.08 * sx))
        spike(m, rng, (sx * (w - 0.1), -0.45, -0.1), 0.7, 0.16)
    c = Vector((0.05, 0, 1.45))
    n = 14
    ends = []
    for k in range(n):
        a = k * math.tau / n + rng.uniform(-0.08, 0.08)
        r = min(w * 1.05 / max(abs(math.cos(a)), 0.01), 1.35 / max(abs(math.sin(a)), 0.01), 1.75)
        ends.append(c + Vector((math.cos(a) * r, rng.uniform(-0.08, 0.08), math.sin(a) * r)))
        silk(m, [c, c.lerp(ends[-1], 0.5) - UP * 0.03, ends[-1]], 0.009)
    for j in range(1, 9):
        f = j / 9.2
        for k in range(n):
            if rng.random() < 0.1:
                continue
            a, b = c.lerp(ends[k], f), c.lerp(ends[(k + 1) % n], f)
            silk(m, [a, (a + b) / 2 * 0.94 + c * 0.06, b], 0.0055)
    cocoon(m, rng, c + Vector((0.55, -0.08, -0.35)) if v == 0 else c + Vector((-0.4, -0.1, -0.15)), 0.17 if v == 0 else 0.26, (0.25, 0, 1))
    if v:
        cocoon(m, rng, c + Vector((0.5, -0.08, 0.35)), 0.13, (-0.3, 0, 1))
        skull(m, rng, (0.3, -0.5, 0.08), 1.0, Vector((0.2, -1, 0)).normalized(), tilt=0.3)
    return m


def cocoon(m, rng, at, r, axis, n=9):
    """Something wrapped in silk."""
    ax = Vector(axis).normalized()
    at = Vector(at)
    tube(m, [at + ax * r * 2.6 * (i / 8 - 0.5) for i in range(9)], [r * max(0.12, math.sin(math.pi * (0.06 + 0.88 * i / 8)) ** 0.7) * (1 + 0.1 * math.sin(i * 2.2)) for i in range(9)], "detail", sides=10,
         colfn=lambda f, th, co: mixc(C("#6c6a62"), C("#c8c8c0"), 0.5 + 0.5 * math.sin(f * 40 + th * 2)), cap0="flat", cap1="flat", cap_mat="detail")
    s = ax.orthogonal().normalized()
    b = ax.cross(s)
    for k in range(n):
        f = (k + 0.5) / n
        rr = r * max(0.2, math.sin(math.pi * (0.06 + 0.88 * f)) ** 0.7) * 1.08
        tl = rng.uniform(-0.5, 0.5)
        silk(m, [at + ax * (r * 2.6 * (f - 0.5) + math.sin(a) * tl * r * 0.6) + (s * math.cos(a) + b * math.sin(a)) * rr for a in [i * math.tau / 8 for i in range(9)]], r * 0.045)


def gen_cave_eggs(rng, v):
    """Clutch of the giant spider; v2 with wrapped prey."""
    m = M()
    k = 0
    for i in range(9 - v * 3):
        a = i * 2.4
        r = 0.16 * math.sqrt(i)
        s = rng.uniform(0.16, 0.25) * (1.25 - 0.06 * i)
        p = Vector((math.cos(a) * r * 1.5, math.sin(a) * r * 1.4, s * 0.8))
        lit = i % 3 == 0
        R.ball(m, p, s, C("#6c5840") if lit else C("#5c5648"), "detail", 1.25, 2, C("#a89470") if lit else C("#8c8672"))
        for j in range(5):
            b = j * math.pi / 5 + rng.uniform(0, 0.4)
            silk(m, [p + Vector((math.cos(b) * math.sin(t), math.sin(b) * math.sin(t), math.cos(t) * 1.25)) * s * 1.03 for t in (-1.9, -1.2, -0.6, 0, 0.6, 1.2, 1.9)], 0.0065)
    if v:
        cocoon(m, rng, (0.95, -0.2, 0.24), 0.26, (0.3, 1, 0.1), 11)
        bone_stick(m, rng, (0.4, -0.75, 0.03), (0.8, -0.85, 0.04), 0.022)
    for i in range(16):
        a = rng.uniform(0, math.tau)
        o = Vector((math.cos(a), math.sin(a), 0))
        silk(m, [o * 0.3 + UP * 0.3, o * 0.75 + UP * 0.08, o * rng.uniform(1.0, 1.4) + UP * 0.01], 0.009)
    for i in range(4):
        a = i * 1.7 + 0.5
        rock(m, rng, (0.3, 0.26, 0.2), (math.cos(a) * 1.0, math.sin(a) * 1.0, 0), 0.3, subdiv=2)
    return m


def gen_cave_dig(rng, v):
    """Abandoned dig: a barrel, a bucket, a pick left in the ore, a lamp."""
    m = M()
    rock(m, rng, (0.85, 0.7, 0.75), (0.2, 0.35, 0), 0.25)
    rust = lambda co, n: mixc(C("#4c4844"), C("#7c4628"), 0.4 + 0.4 * noise.noise(co * 9))  # noqa: E731
    for k in range(12):
        mat, c = (("metal_iron", "#5c5e64"), ("metal_copper", "#b0683e"), ("gloss_coal", "#1c1c20"))[k % 3]
        R.lump(m, rng, Vector((rng.gauss(0.2, 0.45), rng.uniform(-0.75, -0.25), 0.02)), UP, rng.uniform(0.07, 0.14), mat, (lambda c: lambda *a: mulc(C(c), rng.uniform(0.8, 1.15)))(c), cuts=8, sink=0.1)
    a, b = Vector((0.75, -0.95, 0.35)), Vector((0.32, -0.2, 0.92))
    tube(m, [a, (a + b) / 2, b], [0.026, 0.023, 0.026], "bark_dead", sides=7, colfn=lambda f, th, co: C("#a08864"), cap0="flat", cap1="flat")
    d = (b - a).normalized()
    s = d.cross(X).normalized()
    tube(m, [b - s * 0.34 - d * 0.1, b - s * 0.16, b, b + s * 0.16, b + s * 0.34 - d * 0.1], [0.004, 0.024, 0.036, 0.024, 0.004], "metal_rust", sides=6, colfn=lambda f, th, co: rust(co, None))
    for i in range(12):  # barrel
        an = i * math.tau / 12
        o = Vector((math.cos(an), math.sin(an), 0))
        pts = [Vector((-0.95, 0.1, 0)) + o * r + UP * z for r, z in ((0.25, 0), (0.3, 0.25), (0.31, 0.4), (0.3, 0.55), (0.25, 0.8))]
        cc = C("#a08c74", rng.uniform(0.8, 1.05))
        tang = Vector((-o.y, o.x, 0))
        for j in range(4):
            hw = [0.267 * (p - Vector((-0.95, 0.1, p.z))).length for p in (pts[j], pts[j + 1])]
            q = [pts[j] - tang * hw[0], pts[j] + tang * hw[0], pts[j + 1] + tang * hw[1], pts[j + 1] - tang * hw[1]]
            m.face([m.v(p) for p in q], [(0, q[0].z), (0.15, q[1].z), (0.15, q[2].z), (0, q[3].z)], [mulc(cc, 0.6), mulc(cc, 0.95), mulc(cc, 0.95), mulc(cc, 0.6)], "planks", [o] * 4)
    for z, r in ((0.12, 0.285), (0.4, 0.32), (0.68, 0.285)):
        place(m, _bm_cyl(r, 0.045, 18, bevel=0), "metal_rust", (-0.95, 0.1, z), col=rust)
    place(m, _bm_cyl(0.235, 0.03, 12, bevel=0), "planks", (-0.95, 0.1, 0.76), col=C("#7c6a56"))
    lantern(m, rng, (-0.95, 0.1, 0.98), 1.0)
    place(m, _bm_cyl(0.15, 0.3, 12, 0.19, 0.01), "planks", (-0.4, -0.65, 0.15), (0.05, 0, 0), weathered(rng, "#a08c74", 0.1), uv=0.6)
    place(m, _bm_cyl(0.165, 0.01, 12, bevel=0), "detail", (-0.4, -0.65, 0.303), col=C("#1c1814"))
    tube(m, [Vector((-0.4 + math.cos(t) * 0.18, -0.65, 0.3 + math.sin(t) * 0.17)) for t in [i * math.pi / 8 for i in range(9)]], [0.009] * 9, "metal_rust", sides=4, colfn=lambda f, th, co: C("#4c382c"))
    return m


# ================================================================ Ancient Forest Shrine

def gen_shrine_tree(rng, v):
    """The heart tree: a giant dead trunk split open, the blight burning inside, crown of bare claws."""
    m = M()
    n = 12
    H = 6.2
    pts = [Vector((0.25 * math.sin(i * 0.5), 0.15 * math.sin(i * 0.8 + 1), -0.3 + (H + 0.3) * i / n)) for i in range(n + 1)]
    prof = [1.75, 1.35, 1.1, 0.98, 0.92, 0.88, 0.86, 0.84, 0.82, 0.78, 0.72, 0.62, 0.5]
    sides = 36
    split = lambda th: math.exp(-(((th + math.pi / 2 + math.pi) % math.tau - math.pi) / 0.3) ** 2)  # noqa: E731  front
    fr = W.frames(pts)

    def ang(i, th):  # the tube's own angle -> angle in the world
        t, a, b = fr[i]
        d = a * math.cos(th) + b * math.sin(th)
        return math.atan2(d.y, d.x)

    def lobe(i, th):
        w = ang(i, th)
        f = i / n
        ridge = 1 + 0.13 * math.sin(w * 7 + i * 0.28) + 0.07 * math.sin(w * 13 - i * 0.5)
        ridge += (0.35 * max(0, 1 - f * 5)) * math.sin(w * 5 + 1)
        return ridge * (1 - 0.72 * split(w) * smooth01((f - 0.05) * 12) * smooth01((0.62 - f) * 7))
    bark = W.bark_col(rng, "#5c524a", moss=0.35, base_dark=0.55, height=H)

    def col(f, th, co):
        w = math.atan2(co.y, co.x)
        k = split(w) * smooth01((f - 0.05) * 12) * smooth01((0.62 - f) * 7)
        return mixc(bark(f, th, co), C("#1c0a0c"), smooth01((k - 0.35) * 2.2))
    tube(m, pts, prof, "bark_dead", sides=sides, colfn=col, rfn=lobe, tex_w=1.2)
    heart = Vector((0.14, -0.42, 1.95))
    R.ball(m, heart, 0.27, BLIGHT, "glow_blight", 1.35, 3, C("#ff5848"))
    for k in range(11):  # roots and strings that hold the heart
        a = k * math.tau / 11
        e = heart + Vector((math.cos(a) * 0.5, 0.0, math.sin(a) * 1.05))
        tube(m, [heart + Vector((math.cos(a) * 0.2, -0.03, math.sin(a) * 0.25)), heart.lerp(e, 0.55) - Y * 0.07, e], [0.05, 0.03, 0.045], "glow_blight" if k % 3 == 0 else "bark_dead", sides=5, colfn=lambda f, th, co: BLIGHT_D if k % 3 else BLIGHT)

    def grow(start, d, L, r, depth):
        bp = path(start, d, L, 6, rng, 0.26, up=0.1)
        gnarl(m, rng, bp, r, r * 0.45, "#5c524a", max(5, 4 + depth * 2), 0.2, 0.1)
        if depth == 0:
            card(m, bp[-1] - (bp[-1] - bp[-2]), (bp[-1] - bp[-2]).normalized(), rand_unit(rng), 1.1, 0.9, "twigs", C("#6c5c54"), normal=UP, segs=1)
            return
        for k in range(3 if depth > 1 else 2):
            p, dd = W.point_on(bp, rng.uniform(0.5, 0.98))
            grow(p, W.rotate_towards(dd, None, rng.uniform(0.5, 1.0), rng), L * 0.66, r * 0.5, depth - 1)
    for k in range(6):
        a = k * math.tau / 6 + 0.4
        grow(pts[-1 - (k % 3)], (math.cos(a) * 1.1, math.sin(a) * 1.1, 0.75 + 0.3 * (k % 2)), 2.7, 0.36, 2)
    for k in range(11):  # roots
        a = k * math.tau / 11 + 0.28
        d = Vector((math.cos(a), math.sin(a), 0))
        L = rng.uniform(2.2, 3.6)
        rp = [d * (0.9 + L * t) + Vector((-d.y, d.x, 0)) * math.sin(t * 4 + k) * 0.35 + UP * (0.95 * (1 - t) ** 2.4 + 0.22 * math.sin(t * 7 + k) * (1 - t) - 0.1 - 0.15 * t) for t in [i / 9 for i in range(10)]]
        gnarl(m, rng, rp, 0.42, 0.05, "#5c524a", 9, 0.4, 0.12)
        if k % 3 == 0:
            creep(m, rng, rp[:8], 0.05, [UP * 0.4 * (1 - i / 10) for i in range(8)])
    for k in range(5):  # veins up the trunk
        a = (-1.0, -2.2, 0.5, 2.2, -3.0)[k]
        q = []
        for i in range(2, 11):
            aa = a + math.sin(i * 0.9 + k) * 0.16
            d = Vector((math.cos(aa), math.sin(aa), 0))
            j = min(range(sides), key=lambda j: abs((ang(i, j * math.tau / sides) - aa + math.pi) % math.tau - math.pi))
            q.append(pts[i] + d * prof[i] * lobe(i, j * math.tau / sides) * 1.01)
        creep(m, rng, q, 0.05, [Vector()] * len(q))
    for a, z, s in ((-0.7, 1.1, 0.2), (-2.4, 2.6, 0.24), (-0.5, 3.1, 0.18), (1.9, 1.6, 0.25), (3.0, 0.9, 0.2)):  # fungus shelves
        d = Vector((math.cos(a), math.sin(a), 0))
        for j in range(3):
            R.ball(m, d * (1.02 - 0.03 * z) + UP * (z + j * 0.2) + Vector((-d.y, d.x, 0)) * 0.12 * (j - 1), s * (1 - 0.2 * j), C("#6c3c38"), "detail", 0.3, 2, C("#a87c6c"))
    return m


def gen_shrine_gate(rng, v):
    """Two dead trunks grown together into a thorned arch, talismans hanging in it."""
    m = M()
    for sx in (-1, 1):
        for j, (dx, r) in enumerate(((0, 0.34), (0.42, 0.2), (-0.3, 0.16))):
            e = Vector((-sx * (0.35 + 0.5 * j), 0.1 * j, 4.1 + 0.28 * j))
            pts = [Vector((sx * (2.05 + dx), 0.15 * j, -0.3)), Vector((sx * (2.25 + dx * 0.6), -0.1, 0.9)), Vector((sx * (2.05 + dx * 0.3), 0.1 * j, 2.1)), Vector((sx * 1.6, 0.1, 3.2 + 0.1 * j)), Vector((sx * 0.75, -0.08, 3.95 + 0.12 * j)), e]
            fine = [pts[0]]
            for a, b in zip(pts, pts[1:]):
                fine += [a.lerp(b, 0.5) + rand_unit(rng) * 0.05, b]
            gnarl(m, rng, fine, r, r * 0.55, "#5c5046", 10, 0.4)
            if j == 0:
                creep(m, rng, fine[1:-1], 0.04, [Vector((-sx * 0.16, -0.27 + 0.01 * i, 0.05)) for i in range(len(fine) - 2)])
            for k in range(6):
                p = rng.choice(fine[2:-1])
                o = (rand_unit(rng) + UP * 0.4).normalized()
                tube(m, [p + o * r * 0.6, p + o * (r + 0.16), p + o * (r + 0.3) + UP * 0.1], [0.06, 0.035, 0.004], "bark_dead", sides=5, colfn=lambda f, th, co: mixc(C("#3c332c"), C("#a08c70"), f))
        W.add_roots(m, rng, Vector((sx * 2.1, 0, 0.15)), 0.42, 6, 1.5, "bark_dead")
        for k in range(4):
            a = k * 1.5
            rock(m, rng, (0.3, 0.26, 0.22), (sx * 2.1 + math.cos(a) * 0.7, math.sin(a) * 0.7, 0), 0.7, subdiv=2)
    for x, L, what in ((-0.95, 0.9, 0), (-0.45, 0.5, 1), (0.05, 1.05, 2), (0.55, 0.6, 1), (1.0, 0.85, 0)):
        top = Vector((x, -0.05, 3.75 - abs(x) * 0.25))
        rope(m, top + UP * 0.15, top - UP * L, 0.012, 0)
        p = top - UP * (L + 0.1)
        if what == 0:
            beast(m, rng, p, 1.2, Vector((0, -1, 0)), 0.35, fangs=False)
            antlers(m, rng, p, 0, 0.7)
        elif what == 1:
            tube(m, [p + Vector((math.cos(t) * 0.13, 0, math.sin(t) * 0.13)) for t in [i * math.tau / 10 for i in range(11)]], [0.014] * 11, "bark_dead", sides=5, colfn=lambda f, th, co: C("#8c7a64"))
            sign(m, rng, p - Y * 0.01, (0, -1, 0), 0.09, blight=True)
        else:
            lantern(m, rng, p, 1.0, "glow_blight", "#ff5040")
    return m


def gen_shrine_altar(rng, v):
    """Round altar of the Guardian: three steps, a basin with its seed, roots that have taken hold of it."""
    m = M()
    for r, z in ((2.1, 0.06), (1.6, 0.28), (1.12, 0.5)):
        n = int(r * 7)
        for k in range(n):
            a = k * math.tau / n + r
            block(m, rng, (math.cos(a) * (r - 0.22), math.sin(a) * (r - 0.22), z), (0.28, math.pi * (r - 0.1) / n * 0.97, 0.14), 0.65, a, rng.uniform(-0.02, 0.02))
    drum(m, rng, (0, 0, 0.5), 0.92, 0.28, 0.4)
    drum(m, rng, (0, 0, 0.95), 0.5, 0.75, 0.35, 0.42)
    drum(m, rng, (0, 0, 1.42), 0.45, 0.26, 0.3, 0.74)
    drum(m, rng, (0, 0, 1.6), 0.76, 0.1, 0.35)
    place(m, _bm_cyl(0.6, 0.02, 16, bevel=0), "detail", (0, 0, 1.655), col=C("#1c0c0e"))
    for k in range(6):
        a = k * math.tau / 6 - math.pi / 2
        d = Vector((math.cos(a), math.sin(a), 0))
        sign(m, rng, d * 0.49 + UP * 0.98, d, 0.2, blight=k % 2 == 1)
    seed = Vector((0, 0, 1.95))
    R.ball(m, seed, 0.2, BLIGHT, "glow_blight", 1.45, 3, C("#ff6a50"))
    for k in range(7):  # the husk round the seed
        a = k * math.tau / 7
        d = Vector((math.cos(a), math.sin(a), 0))
        tube(m, [seed + d * 0.16 - UP * 0.32, seed + d * 0.27 - UP * 0.08, seed + d * 0.25 + UP * 0.16, seed + d * 0.36 + UP * 0.4], [0.07, 0.055, 0.035, 0.004], "bark_dead", sides=6, colfn=lambda f, th, co: mixc(C("#3c2c26"), C("#8c7460"), f))
    for k in range(6):  # roots over the steps
        a = k * math.tau / 6 + 0.5
        d = Vector((math.cos(a), math.sin(a), 0))
        s = Vector((-d.y, d.x, 0))
        pts = [d * r + s * math.sin(i * 1.1 + k) * 0.16 + UP * z for i, (r, z) in enumerate(((2.9, -0.1), (2.3, 0.16), (1.95, 0.3), (1.5, 0.52), (1.1, 0.74), (0.72, 0.8), (0.52, 1.05), (0.6, 1.4), (0.76, 1.66), (0.5, 1.74)))]
        gnarl(m, rng, pts, 0.13, 0.05, "#5c5046", 7, 0.25, 0.1)
        if k % 2 == 0:
            creep(m, rng, pts, 0.025, [(d + UP).normalized() * (0.125 - 0.007 * i) for i in range(10)])
    for a in (-1.9, -1.2, -1.45, 0.3, 2.7):
        candle(m, rng, (math.cos(a) * 1.3, math.sin(a) * 1.3, 0.42), rng.uniform(0.12, 0.28))
    greens(m, rng, [(-1.9, 0.9, 0.1), (1.9, 1.0, 0.1)])
    return m


def gen_shrine_monolith(rng, v):
    """Standing stones of the shrine: teal signs still clean, half taken, or lost to the blight."""
    m = M()
    k = len(m.faces)
    R.carved(m, rng, (0.55, 0.4, 1.55 + 0.2 * v), Vector((0, 0, -0.25)), rot(x=0.05, y=rng.uniform(-0.08, 0.08), z=rng.uniform(-0.1, 0.1)), 4, 0.6, 0.14)
    if v:
        infect(m, k if v == 2 else k + int((len(m.faces) - k) * 0.97))
        for j in range(1 + v * 2):
            a = j * math.tau / (1 + v * 2) + 0.9
            pts = []
            for i in range(9):
                t = i / 8
                aa = a + t * 2.2
                pts.append(Vector((math.cos(aa) * (0.68 - 0.16 * t), math.sin(aa) * (0.54 - 0.14 * t), -0.1 + 2.5 * t)))
            gnarl(m, rng, pts, 0.1, 0.02, "#54483e", 7, 0.1, 0.1)
            if v == 2:
                creep(m, rng, pts, 0.024, [Vector((p.x, p.y, 0)).normalized() * 0.085 * (1 - i / 10) for i, p in enumerate(pts)])
    for j in range(5):
        a = j * 1.3
        rock(m, rng, (0.28, 0.24, 0.2), (math.cos(a) * 0.75, math.sin(a) * 0.65, 0), 0.7, subdiv=2)
    grass_foot(m, rng, [(0, -0.5, 0), (0.5, 0.3, 0)], 8, 0.35)
    return m


def gen_shrine_dais(rng, v):
    """Floor of the arena, ten metres across: rings of worn stone, cracked by the blight under it."""
    m = M()
    for r0, r1, n in ((0.0, 1.0, 1), (1.05, 2.1, 10), (2.15, 3.3, 16), (3.35, 4.9, 22)):
        for k in range(n):
            if n == 1:
                drum(m, rng, (0, 0, 0.0), r1, 0.18, 0.3, sides=20)
                continue
            if rng.random() < (0.2 if r1 > 4 else 0.07):
                continue
            a = (k + r0 * 0.37) * math.tau / n
            r = (r0 + r1) / 2
            block(m, rng, (math.cos(a) * r, math.sin(a) * r, rng.uniform(-0.05, 0.015)), ((r1 - r0) / 2, r * math.pi / n * 0.95, 0.1), 0.55, a, rng.uniform(-0.02, 0.02))
    for k in range(12):
        a = k * math.tau / 12
        o = Vector((math.cos(a), math.sin(a), 0))
        sign(m, rng, o * 2.72 + UP * 0.1, UP, 0.3, up=o, blight=k % 3 == 0)
    for rr in (0.62, 0.84):
        tube(m, [Vector((math.cos(a) * rr, math.sin(a) * rr, 0.095)) for a in [k * math.tau / 24 for k in range(25)]], [0.02] * 25, "glow_blight", sides=5, colfn=lambda f, th, co: BLIGHT)
    sign(m, rng, (0, 0, 0.09), UP, 0.4, up=Y, blight=True)
    for k in range(7):  # cracks of the blight
        a = k * math.tau / 7 + 0.2
        pts = path((math.cos(a) * 0.95, math.sin(a) * 0.95, 0.09), (math.cos(a), math.sin(a), 0), rng.uniform(2.4, 3.8), 9, rng, 0.3)
        for p in pts:
            p.z = 0.1
        creep(m, rng, pts, 0.032, [Vector()] * 10)
    grass_foot(m, rng, [(math.cos(a) * 4.2, math.sin(a) * 4.2, 0.02) for a in range(7)], 26, 0.4)
    return m


def gen_shrine_roots(rng, v):
    """Corrupted roots breaking out of the ground."""
    m = M()
    for k in range(2 + v):
        a = k * 2.2 + v
        thorn_root(m, rng, (math.cos(a) * -0.9 * (k % 2), math.sin(a) * 0.7 - 0.3, 0), a, rng.uniform(2.2, 3.4), rng.uniform(0.8, 1.7) * (1 - 0.15 * k), 0.2 - 0.02 * k, thorns=9)
    if v == 2:  # a claw reaching up
        for k in range(4):
            a = k * math.tau / 4 + 0.3
            d = Vector((math.cos(a), math.sin(a), 0))
            gnarl(m, rng, [d * 0.5 - UP * 0.2, d * 0.75 + UP * 0.7, d * 0.7 + UP * 1.5, d * 0.25 + UP * 2.2, d * -0.05 + UP * 2.5], 0.18, 0.012, "#54483e", 8, 0.15)
    for k in range(5):
        a = rng.uniform(0, math.tau)
        rock(m, rng, (0.25, 0.2, 0.16), (math.cos(a) * 0.9, math.sin(a) * 0.8, 0), 0.4, subdiv=2)
    return m


def gen_shrine_pods(rng, v):
    """Blight pods: husks of dead wood swelling with light."""
    m = M()
    for i in range(5 + v * 2):
        a = i * 2.4
        r = 0.36 * math.sqrt(i)
        s = rng.uniform(0.13, 0.26) * (1.3 - 0.08 * i)
        lean = (UP + Vector((math.cos(a), math.sin(a), 0)) * 0.35 * min(1, i)).normalized()
        base = Vector((math.cos(a) * r, math.sin(a) * r, -0.04))
        c = base + lean * s * 1.7
        R.ball(m, c, s, BLIGHT, "glow_blight", 1.2, 2, C("#ff5a44"))
        sd = lean.orthogonal().normalized()
        b = lean.cross(sd)
        n = 6
        for j in range(n):
            t = j * math.tau / n
            d = sd * math.cos(t) + b * math.sin(t)
            tube(m, [base + d * s * 0.35, base + lean * s * 0.9 + d * s * 1.02, c + lean * s * 0.25 + d * s * 1.05, c + lean * s * 1.1 + d * s * rng.uniform(0.6, 1.0), c + lean * s * 1.7 + d * s * 1.1], [s * 0.35, s * 0.42, s * 0.3, s * 0.16, 0.003], "bark_dead", sides=5,
                 colfn=lambda f, th, co: mixc(C("#33261f"), C("#80624e"), f))
    for k in range(5):
        a = k * 1.3 + 0.4
        bp = path((0, 0, 0.04), (math.cos(a), math.sin(a), 0), rng.uniform(1.0, 1.6), 6, rng, 0.25)
        for p in bp:
            p.z = 0.03
        creep(m, rng, bp, 0.03, [Vector()] * 7)
    return m


def gen_shrine_lantern(rng, v):
    """Bent branch with a lamp: kept alive by someone (v1), or by the blight (v2)."""
    m = M()
    pts = [Vector(p) for p in ((0, 0, -0.3), (0.06, 0, 0.6), (-0.04, 0, 1.4), (0.08, 0, 2.15), (0.4, -0.05, 2.6), (0.82, -0.08, 2.62), (1.0, -0.08, 2.42))]
    gnarl(m, rng, pts, 0.11, 0.03, "#7a6c5e", 8, 0.4, 0.1)
    for p, d in ((pts[3], (-0.7, 0.1, 0.8)), (pts[4], (-0.1, 0.3, 1))):
        tube(m, path(p, d, 0.7, 4, rng, 0.2), taper(5, 0.045, 0.006), "bark_dead", sides=5, colfn=lambda f, th, co: C("#7a6c5e"))
    rope(m, (0.98, -0.08, 2.46), (0.98, -0.08, 2.1), 0.012, 0)
    lantern(m, rng, (0.98, -0.08, 1.85), 1.4, *(("glow_blight", "#ff5040") if v else ("glow_flame", "#ffcf80")))
    rag = [[Vector((0.02 + 0.05 * math.sin(t * 5), -0.12 - 0.02 * math.sin(u * 5), 1.62)) + Vector(((u - 0.5) * 0.2, 0, -0.75 * t)) for u in (0, 0.5, 1)] for t in (0, 0.3, 0.65, 1)]
    sheet(m, rag, "gob_cloth", lambda co, t: mulc(C("#7c8074") if v == 0 else C("#8c2c28"), 0.8), 0.8, back=C("#3c3c34"), skip=lambda i, j: i == 1 and j == 2)
    for k in range(6):
        a = k * math.tau / 6
        rock(m, rng, (0.2, 0.17, 0.15), (math.cos(a) * 0.28, math.sin(a) * 0.28, 0), 0.6, subdiv=2)
    grass_foot(m, rng, [(0, 0, 0)], 7, 0.4)
    return m


def gen_shrine_offering(rng, v):
    """What pilgrims left: bowls, candles, skulls and flowers on a flat stone."""
    m = M()
    rock(m, rng, (0.95, 0.65, 0.3), (0, 0, 0), 0.6, cuts=3)
    top = 0.2
    block(m, rng, (0, 0, top), (0.62, 0.4, 0.07), 0.5)
    top += 0.07
    for x, y, h in ((-0.48, 0.18, 0.26), (-0.36, 0.26, 0.15), (0.45, 0.2, 0.3), (0.52, 0.05, 0.12), (-0.5, -0.05, 0.1), (0.3, 0.28, 0.18)):
        candle(m, rng, (x, y, top), h)
    for x, y, c in ((-0.18, -0.12, "#6c2420"), (0.25, -0.16, "#3c5c34")):
        place(m, _bm_cyl(0.06, 0.07, 10, 0.12, 0.006), "bark_dead", (x, y, top + 0.04), col=C("#8c7458"))
        for k in range(6):
            R.ball(m, Vector((x + rng.uniform(-0.06, 0.06), y + rng.uniform(-0.06, 0.06), top + 0.085)), 0.028, C(c), sub=1)
    skull(m, rng, (0.02, 0.12, top + 0.1), 1.0, Vector((0, -1, 0)), horns=0.7 if v else 0.0)
    for k in range(4):
        shard(m, rng, Vector((rng.uniform(-0.5, 0.5), -0.28, top - 0.02)), UP * 0.5 + rand_unit(rng), 0.14, 0.025, "#3aa890" if v == 0 else "#8c3040")
    for x in (-0.95, 0.9):
        candle(m, rng, (x, -0.35, 0.0), 0.2, 0.045)
    greens(m, rng, [(-0.9, 0.4, 0), (0.95, 0.35, 0)])
    return m


SETS = [
    ("wolf_den", gen_wolf_den, 1), ("wolf_howl", gen_wolf_howl, 1), ("wolf_kill", gen_wolf_kill, 2), ("wolf_bones", gen_wolf_bones, 3),
    ("wolf_tree", gen_wolf_tree, 2), ("wolf_post", gen_wolf_post, 1), ("wolf_trap", gen_wolf_trap, 2), ("wolf_lair", gen_wolf_lair, 1),
    ("anc_gate", gen_anc_gate, 1), ("anc_colonnade", gen_anc_colonnade, 2), ("anc_statue", gen_anc_statue, 2), ("anc_obelisk", gen_anc_obelisk, 2),
    ("anc_altar", gen_anc_altar, 1), ("anc_brazier", gen_anc_brazier, 1), ("anc_floor", gen_anc_floor, 2), ("anc_tomb", gen_anc_tomb, 2),
    ("anc_stairs", gen_anc_stairs, 1), ("anc_rubble", gen_anc_rubble, 2),
    ("cave_entrance", gen_cave_entrance, 1), ("cave_wall", gen_cave_wall, 3), ("cave_arch", gen_cave_arch, 1), ("cave_spikes", gen_cave_spikes, 3),
    ("cave_frame", gen_cave_frame, 2), ("cave_rails", gen_cave_rails, 2), ("cave_cart", gen_cave_cart, 2), ("cave_web", gen_cave_web, 2),
    ("cave_eggs", gen_cave_eggs, 2), ("cave_dig", gen_cave_dig, 1),
    ("shrine_tree", gen_shrine_tree, 1), ("shrine_gate", gen_shrine_gate, 1), ("shrine_altar", gen_shrine_altar, 1), ("shrine_monolith", gen_shrine_monolith, 3),
    ("shrine_dais", gen_shrine_dais, 1), ("shrine_roots", gen_shrine_roots, 3), ("shrine_pods", gen_shrine_pods, 2), ("shrine_lantern", gen_shrine_lantern, 2),
    ("shrine_offering", gen_shrine_offering, 2),
]


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = next((a[5:].split(",") for a in argv if a.startswith("only=")), None)
    sets = [s for s in SETS if only is None or any(s[0].startswith(o) for o in only)]
    W.catalogue = lambda: [("%s_%02d" % (n, v + 1), "structure", f, v) for n, f, c in sets for v in range(c)]
    W.build([s[0] for s in sets])
    for n, _, c in sets:
        for v in range(c):
            R.refresh("%s_%02d" % (n, v + 1))


if __name__ == "__main__":
    main()
